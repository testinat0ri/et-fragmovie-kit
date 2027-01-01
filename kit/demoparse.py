"""ET / ET:Legacy .dm_84 demo parser (port of etlegacy v2.83.2 msg.c / huffman.c / cl_parse.c).
usage: demoparse.py <demo.dm_84> <out.pkl> [srcdir]
Output pickle: dict(clientNum, configstrings, snaps=[(serverTime, ps_dict, {entnum: es_dict})], events=[...], cmds=[...])
Only the fields needed for aim/position analysis are kept per snapshot to save memory.
"""
import pickle, re, struct, sys, os

SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'etlsrc')
CONST = {'GENTITYNUM_BITS': 10, 'ANIM_BITS': 10}
GENT_BITS, MAX_GENTITIES = 10, 1024
FLOAT_INT_BITS, FLOAT_INT_BIAS = 13, 1 << 12
svc_bad, svc_nop, svc_gamestate, svc_configstring, svc_baseline, svc_serverCommand, svc_download, svc_snapshot, svc_EOF = range(9)


# ---------------- netfield tables (parsed from msg.c so order/bits match exactly)
def fields(table):
    src = open(os.path.join(SRC, 'msg.c'), encoding='latin-1').read()
    body = re.search(r'netField_t ' + table + r'\[\] =\s*\{(.*?)\};', src, re.S).group(1)
    out = []
    for name, bits in re.findall(r'\{\s*\w+\(([\w\.\[\]]+)\),\s*([-\w]+)', body):
        out.append((name, int(CONST.get(bits, bits))))
    return out


ES_FIELDS = fields('entityStateFields')
PS_FIELDS = fields('playerStateFields')
ES_IDX = {n: i for i, (n, _) in enumerate(ES_FIELDS)}
PS_IDX = {n: i for i, (n, _) in enumerate(PS_FIELDS)}


# ---------------- huffman (adaptive tree built once from msg_hData, exactly as Huff_addRef)
class Node:
    __slots__ = ('left', 'right', 'parent', 'next', 'prev', 'head', 'weight', 'symbol')

    def __init__(self):
        self.left = self.right = self.parent = self.next = self.prev = self.head = None
        self.weight = 0
        self.symbol = 0


NYT, INTERNAL = 256, 257


class Huff:
    def __init__(self):
        self.freelist = []
        self.loc = [None] * 258
        t = Node(); t.symbol = NYT; t.weight = 0
        self.tree = self.lhead = t
        self.loc[NYT] = t

    def get_pp(self):
        return self.freelist.pop() if self.freelist else [None]

    def free_pp(self, cell):
        cell[0] = None
        self.freelist.append(cell)

    def swap(self, n1, n2):
        p1, p2 = n1.parent, n2.parent
        if p1:
            if p1.left is n1: p1.left = n2
            else: p1.right = n2
        else:
            self.tree = n2
        if p2:
            if p2.left is n2: p2.left = n1
            else: p2.right = n1
        else:
            self.tree = n1
        n1.parent, n2.parent = p2, p1

    @staticmethod
    def swaplist(n1, n2):
        par1 = n1.next
        n1.next = n2.next
        n2.next = par1
        par1 = n1.prev
        n1.prev = n2.prev
        n2.prev = par1
        if n1.next is n1: n1.next = n2
        if n2.next is n2: n2.next = n1
        if n1.next: n1.next.prev = n1
        if n2.next: n2.next.prev = n2
        if n1.prev: n1.prev.next = n1
        if n2.prev: n2.prev.next = n2

    def increment(self, node):
        while node:
            if node.next is not None and node.next.weight == node.weight:
                lnode = node.head[0]
                if lnode is not node.parent:
                    self.swap(lnode, node)
                self.swaplist(lnode, node)
            if node.prev and node.prev.weight == node.weight:
                node.head[0] = node.prev
            else:
                node.head[0] = None
                self.free_pp(node.head)
            node.weight += 1
            if node.next and node.next.weight == node.weight:
                node.head = node.next.head
            else:
                node.head = self.get_pp()
                node.head[0] = node
            if not node.parent:
                return
            # C recursion: increment(parent) then the prev==parent fixup; emulate by recursion depth
            self.increment(node.parent)
            if node.prev is node.parent:
                self.swaplist(node, node.parent)
                if node.head[0] is node:
                    node.head[0] = node.parent
            return

    def add_ref(self, ch):
        if self.loc[ch] is None:
            tnode, tnode2 = Node(), Node()
            lh = self.lhead
            tnode2.symbol = INTERNAL; tnode2.weight = 1
            tnode2.next = lh.next
            if lh.next:
                lh.next.prev = tnode2
                if lh.next.weight == 1:
                    tnode2.head = lh.next.head
                else:
                    tnode2.head = self.get_pp(); tnode2.head[0] = tnode2
            else:
                tnode2.head = self.get_pp(); tnode2.head[0] = tnode2
            lh.next = tnode2
            tnode2.prev = lh
            tnode.symbol = ch; tnode.weight = 1
            tnode.next = lh.next
            if lh.next:
                lh.next.prev = tnode
                if lh.next.weight == 1:
                    tnode.head = lh.next.head
                else:
                    tnode.head = self.get_pp(); tnode.head[0] = tnode2
            else:
                tnode.head = self.get_pp(); tnode.head[0] = tnode
            lh.next = tnode
            tnode.prev = lh
            tnode.left = tnode.right = None
            if lh.parent:
                if lh.parent.left is lh: lh.parent.left = tnode2
                else: lh.parent.right = tnode2
            else:
                self.tree = tnode2
            tnode2.right = tnode
            tnode2.left = lh
            tnode2.parent = lh.parent
            lh.parent = tnode.parent = tnode2
            self.loc[ch] = tnode
            self.increment(tnode2.parent)
        else:
            self.increment(self.loc[ch])


def build_table():
    src = open(os.path.join(SRC, 'msg.c'), encoding='latin-1').read()
    body = re.search(r'int msg_hData\[256\] =\s*\{(.*?)\};', src, re.S).group(1)
    body = re.sub(r'//[^\n]*', '', body)
    hdata = [int(x) for x in re.findall(r'\d+', body)]
    assert len(hdata) == 256, len(hdata)
    h = Huff()
    for i in range(256):
        for _ in range(hdata[i]):
            h.add_ref(i)
    codes = {}
    stack = [(h.tree, 0, 0)]
    while stack:
        n, code, ln = stack.pop()
        if n.symbol != INTERNAL:
            if n.symbol < 256:
                codes[n.symbol] = (code, ln)
            continue
        # bit read 1 -> right, 0 -> left; bit k of the peek value is the k-th bit read
        stack.append((n.left, code, ln + 1))
        stack.append((n.right, code | (1 << ln), ln + 1))
    maxlen = max(l for _, l in codes.values())
    table = [None] * (1 << maxlen)
    for sym, (code, ln) in codes.items():
        step = 1 << ln
        for hi in range(0, 1 << maxlen, step):
            table[hi | code] = (sym, ln)
    return table, maxlen


HTABLE, HMAX = build_table()
HMASK = (1 << HMAX) - 1


# ---------------- bit reader
class Msg:
    __slots__ = ('data', 'bit', 'size_bits', 'overflow')

    def __init__(self, data):
        self.data = data + b'\0' * 8
        self.bit = 0
        self.size_bits = len(data) * 8
        self.overflow = False

    def peek(self, n):
        o = self.bit
        return (int.from_bytes(self.data[o >> 3:(o >> 3) + 5], 'little') >> (o & 7)) & ((1 << n) - 1)

    def bits(self, bits):
        sgn = bits < 0
        if sgn:
            bits = -bits
        value = 0
        nbits = bits & 7
        if nbits:
            value = self.peek(nbits)
            self.bit += nbits
            bits -= nbits
        i = 0
        while i < bits:
            sym, ln = HTABLE[self.peek(HMAX)]
            self.bit += ln
            value |= sym << (i + nbits)
            i += 8
        if self.bit > self.size_bits:
            self.overflow = True
        tot = bits + nbits
        if sgn and 0 < tot < 32 and value & (1 << (tot - 1)):
            value -= 1 << tot
        return value

    def byte(self):
        v = self.bits(8) & 0xff
        return -1 if self.overflow else v

    def short(self):
        v = self.bits(16) & 0xffff
        return v - 0x10000 if v & 0x8000 else v

    def long(self):
        v = self.bits(32) & 0xffffffff
        return v - (1 << 32) if v & 0x80000000 else v

    def string(self):
        out = bytearray()
        while True:
            c = self.byte()
            if c in (-1, 0):
                break
            out.append(ord('.') if c == ord('%') else c)
        return out.decode('latin-1')


def f32(i):
    return struct.unpack('<f', struct.pack('<I', i & 0xffffffff))[0]


def read_delta_entity(m, frm, number):
    """returns None for remove, else new list"""
    if m.bits(1) == 1:
        return None
    if m.bits(1) == 0:
        return frm
    lc = m.byte()
    to = list(frm)
    for i in range(lc):
        if m.bits(1):
            bits = ES_FIELDS[i][1]
            if bits == 0:
                if m.bits(1) == 0:
                    to[i] = 0.0
                elif m.bits(1) == 0:
                    to[i] = float(m.bits(FLOAT_INT_BITS) - FLOAT_INT_BIAS)
                else:
                    to[i] = f32(m.bits(32))
            else:
                to[i] = 0 if m.bits(1) == 0 else m.bits(bits)
    return to


SH_BITS = [0, 0, 0, 0, 0, 0, 32, 0, 0, 0, 0, 0, 0, 8]  # ettventitySharedFields (master msg.c)


def read_shared(m):
    """ETTV entityShared_t delta; values unused, only consume the bits."""
    magic = m.bits(8) & 0xff
    if magic != 0x77:
        raise ValueError('ETTV shared magic 0x%x' % magic)
    if m.bits(1) == 1 or m.bits(1) == 0:
        return
    lc = m.byte()
    for i in range(lc):
        if m.bits(1):
            if m.bits(1) == 0:
                continue
            if SH_BITS[i] == 0:
                m.bits(FLOAT_INT_BITS if m.bits(1) == 0 else 32)
            else:
                m.bits(SH_BITS[i])


NULL_ES = [0] * len(ES_FIELDS)
for _i, (_n, _b) in enumerate(ES_FIELDS):
    if _b == 0:
        NULL_ES[_i] = 0.0


def new_ps():
    ps = [0.0 if b == 0 else 0 for _, b in PS_FIELDS]
    return {'f': ps, 'stats': [0] * 16, 'pers': [0] * 16, 'hold': [0] * 16, 'pow': [0] * 16, 'ammo': [0] * 64, 'clip': [0] * 64}


def read_delta_ps(m, frm):
    to = {'f': list(frm['f']), 'stats': list(frm['stats']), 'pers': list(frm['pers']), 'hold': frm['hold'],
          'pow': frm['pow'], 'ammo': frm['ammo'], 'clip': frm['clip']}
    lc = m.byte()
    f = to['f']
    for i in range(lc):
        if m.bits(1):
            bits = PS_FIELDS[i][1]
            if bits == 0:
                if m.bits(1) == 0:
                    f[i] = float(m.bits(FLOAT_INT_BITS) - FLOAT_INT_BIAS)
                else:
                    f[i] = f32(m.bits(32))
            else:
                f[i] = m.bits(bits)
    if m.bits(1):
        for key, longv in (('stats', False), ('pers', False), ('hold', False), ('pow', True)):
            if m.bits(1):
                mask = m.short() & 0xffff
                arr = list(to[key]); to[key] = arr
                for i in range(16):
                    if mask & (1 << i):
                        arr[i] = m.long() if longv else m.short()
    if m.bits(1):
        arr = list(to['ammo']); to['ammo'] = arr
        for j in range(4):
            if m.bits(1):
                mask = m.short() & 0xffff
                for i in range(16):
                    if mask & (1 << i):
                        arr[i + j * 16] = m.short()
    arr = None
    for j in range(4):
        if m.bits(1):
            if arr is None:
                arr = list(to['clip']); to['clip'] = arr
            mask = m.short() & 0xffff
            for i in range(16):
                if mask & (1 << i):
                    arr[i + j * 16] = m.short()
    return to


# fields kept per snapshot
KEEP_ES = ['eType', 'eFlags', 'pos.trBase[0]', 'pos.trBase[1]', 'pos.trBase[2]', 'apos.trBase[0]', 'apos.trBase[1]',
           'otherEntityNum', 'otherEntityNum2', 'clientNum', 'event', 'eventParm', 'weapon', 'teamNum', 'modelindex',
           'legsAnim', 'torsoAnim', 'pos.trDelta[0]', 'pos.trDelta[1]', 'pos.trDelta[2]', 'pos.trType', 'pos.trTime']
KEEP_ES_I = [ES_IDX[k] for k in KEEP_ES]
KEEP_ALL = False
KEEP_PS = ['commandTime', 'pm_type', 'pm_flags', 'origin[0]', 'origin[1]', 'origin[2]', 'velocity[0]', 'velocity[1]',
           'velocity[2]', 'weaponTime', 'eFlags', 'eventSequence', 'events[0]', 'events[1]', 'events[2]', 'events[3]',
           'eventParms[0]', 'eventParms[1]', 'eventParms[2]', 'eventParms[3]', 'clientNum', 'weapon', 'weaponstate',
           'viewangles[0]', 'viewangles[1]', 'viewheight', 'damageEvent', 'damageYaw', 'damagePitch', 'damageCount',
           'aimSpreadScale', 'teamNum', 'groundEntityNum', 'leanf', 'delta_angles[0]', 'delta_angles[1]', 'identifyClient']
KEEP_PS_I = [PS_IDX[k] for k in KEEP_PS]


def to_psd(ps):
    f = ps['f']
    psd = {k: f[i] for k, i in zip(KEEP_PS, KEEP_PS_I)}
    psd['health'] = ps['stats'][0]
    psd['pers'] = ps['pers']
    psd['clip'] = ps['clip'][psd['weapon']] if psd['weapon'] < 64 else 0
    return psd


def parse(path, cb=None, tv=None):
    """tv demos (.tv_84, ETTV server recordings) carry entityShared deltas and every client's playerstate;
    there cb is called once per client per snapshot with that client's playerstate."""
    if tv is None:
        tv = path.lower().endswith('.tv_84')
    last_snap = None  # (seq, deltaSeq, valid, server_time, esd)
    raw = open(path, 'rb').read()
    pos = 0
    cs = {}
    baselines = {}
    snaps_by_msg = {}
    out_snaps, cmds = [], []
    client_num = -1
    server_cmd_seq = 0
    nmsg = 0
    while pos + 8 <= len(raw):
        seq, ln = struct.unpack_from('<ii', raw, pos)
        pos += 8
        if ln == -1 or pos + ln > len(raw):
            break
        m = Msg(raw[pos:pos + ln])
        pos += ln
        nmsg += 1
        m.long()  # reliable ack
        while True:
            if m.overflow:
                break
            cmd = m.byte()
            if cmd == svc_EOF or cmd == -1:
                break
            if cmd == svc_nop:
                continue
            if cmd == svc_serverCommand:
                s_seq = m.long(); s = m.string()
                if s_seq > server_cmd_seq:
                    server_cmd_seq = s_seq
                    cmds.append(s) if not cb else None
                    mm = re.match(r'cs (\d+) "(.*)"$', s, re.S)
                    if mm:
                        cs[int(mm.group(1))] = mm.group(2)
            elif cmd == svc_gamestate:
                server_cmd_seq = m.long()
                while True:
                    c = m.byte()
                    if c == svc_EOF or c == -1:
                        break
                    if c == svc_configstring:
                        i = m.short(); cs[i] = m.string()
                    elif c == svc_baseline:
                        n = m.bits(GENT_BITS)
                        baselines[n] = read_delta_entity(m, NULL_ES, n) or NULL_ES
                        if tv:
                            read_shared(m)
                    elif c == 10 and tv:  # svc_ettv_currentstate
                        n = m.bits(GENT_BITS)
                        read_delta_entity(m, baselines.get(n, NULL_ES), n)
                        read_shared(m)
                    else:
                        raise ValueError('bad gamestate cmd %d' % c)
                client_num = m.long()
                m.long()
                snaps_by_msg.clear()
            elif cmd == svc_snapshot:
                server_time = m.long()
                delta = m.byte()
                m.byte()  # snapFlags
                old = None
                if delta:
                    old = snaps_by_msg.get(seq - delta)
                alen = m.byte()
                for _ in range(alen):
                    m.byte()
                ps = read_delta_ps(m, old['ps'] if old else new_ps())
                ents = {}
                old_ents = old['ents'] if old else {}
                while True:
                    n = m.bits(GENT_BITS)
                    if n >= MAX_GENTITIES - 1 or m.overflow:
                        break
                    if n in old_ents:
                        frm = old_ents[n]
                    else:
                        frm = baselines.get(n, NULL_ES)
                    st = read_delta_entity(m, frm, n)
                    if tv:
                        read_shared(m)
                    ents[n] = st
                # entities from old frame not mentioned = unchanged
                for n, st in old_ents.items():
                    if n not in ents:
                        ents[n] = st
                ents = {n: s for n, s in ents.items() if s is not None}
                valid = (delta == 0) or (old is not None)
                snaps_by_msg[seq] = {'ps': ps, 'ents': ents, 'pss': {}}
                last_snap = None
                for k in [k for k in snaps_by_msg if k < seq - 40]:
                    del snaps_by_msg[k]
                if valid:
                    psd = to_psd(ps)
                    esd = {n: tuple(s[i] for i in KEEP_ES_I) for n, s in ents.items()
                           if KEEP_ALL or n < 64 or s[0] >= 62}  # players + event entities only (KEEP_ALL: every entity, e.g. missiles)
                    last_snap = (seq, seq - delta if delta else None, server_time, esd)
                    if tv:
                        pass  # callbacks fire after svc_ettv_playerstates
                    elif cb:
                        cb(server_time, psd, esd, cs, client_num)
                    else:
                        out_snaps.append((server_time, psd, esd))
            elif cmd == 9 and tv:  # svc_ettv_playerstates
                cur = snaps_by_msg.get(last_snap[0]) if last_snap else None
                oldf = snaps_by_msg.get(last_snap[1]) if last_snap and last_snap[1] else None
                got = {}
                while True:
                    c = m.byte()
                    if c == 255 or c == -1 or m.overflow:
                        break
                    frm = oldf['pss'].get(c) if oldf else None
                    ps_c = read_delta_ps(m, frm or new_ps())
                    got[c] = ps_c
                    if cur is not None:
                        cur['pss'][c] = ps_c
                if cb and last_snap and cur is not None:
                    for c, ps_c in got.items():
                        cb(last_snap[2], to_psd(ps_c), last_snap[3], cs, c)
            elif cmd == svc_download:
                raise ValueError('download in demo')
            else:
                raise ValueError('bad cmd %d at msg %d' % (cmd, nmsg))
    return {'clientNum': client_num, 'cs': cs, 'snaps': out_snaps, 'cmds': cmds, 'KEEP_ES': KEEP_ES}


if __name__ == '__main__':
    import time
    t0 = time.time()
    d = parse(sys.argv[1])
    pickle.dump(d, open(sys.argv[2], 'wb'), protocol=4)
    print('client', d['clientNum'], 'snaps', len(d['snaps']), 'cmds', len(d['cmds']), 'secs %.1f' % (time.time() - t0))
    print('map', re.search(r'\\mapname\\([^\\]+)', d['cs'].get(0, '')))

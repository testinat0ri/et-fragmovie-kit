# gs.py: read only the gamestate (first message) of a .dm_84 -> configstrings 0 (serverinfo) and 1 (systeminfo)
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import demoparse as D

def gamestate(path):
    with open(path, 'rb') as f:
        hdr = f.read(8)
        seq, ln = struct.unpack('<ii', hdr)
        m = D.Msg(f.read(ln))
    m.long()
    cs = {}
    while not m.overflow:
        cmd = m.byte()
        if cmd in (D.svc_EOF, -1):
            break
        if cmd == D.svc_nop:
            continue
        if cmd == D.svc_serverCommand:
            m.long(); m.string(); continue
        if cmd == D.svc_gamestate:
            m.long()
            while True:
                c = m.byte()
                if c != D.svc_configstring:
                    return cs
                i = m.short(); cs[i] = m.string()
        break
    return cs

def info(s):
    p = s.split('\\')[1:]
    return dict(zip(p[0::2], p[1::2]))

if __name__ == '__main__':
    cs = gamestate(sys.argv[1])
    print(info(cs.get(0, '')))

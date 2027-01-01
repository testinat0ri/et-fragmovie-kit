# fmv2.py: "Testi - Bot tier", cut on three Pendulum tracks (Testi 12-31).
# Rules (RULES.md): fast pace; intro that builds; blasts on the drops, first kill of a shot on a snare, cuts on beats;
# freecams never through walls: replays of spam frags, bridges between two frags on one map, travel cams inside long sprees.
# usage: py -3.12 -P fmv2.py plan   -> prints the cut, writes clips\_cams.json (freecams to record)
#        py -3.12 -P fmv2.py        -> renders (every cam of the plan must be recorded)
import os, sys, json, glob, math, time, subprocess, concurrent.futures as cf
F = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(F, 'fm35.py'), encoding='utf-8').read()
exec(src[:src.index('PZ = 1946660')])   # ponytail: fm35's drawing, grading and segment(), without its showcase cut
import bspnav
ICON.update({'M7': 'm1_garand_gren', 'GPG40': 'kar98_gren', 'Axis Grenade': 'grenade', 'Allied Grenade': 'pineapple', 'Kar98': 'kar98', 'Carbine': 'm1_garand', 'Landmine': 'landmine',
             'Airstrike Marker': 'smokegrenade', 'Binoculars': 'binoculars', 'Bazooka': 'bazooka', 'Mobile MG42': 'mg42', 'None': 'grenade'})
from PIL import ImageFilter, ImageOps
# Testi 12-31: 'colourwise, it can be more golden'
GRADE = GRADE.replace('saturation=0.88', 'saturation=0.96').replace('colorbalance=rs=.04:bs=-.05:rm=.03:bm=-.03', 'colorbalance=rs=.07:gs=.01:bs=-.10:rm=.08:gm=.025:bm=-.10:rh=.05:gh=.02:bh=-.08'); assert 'bh=-.08' in GRADE
def gold(im, text, size, y, track=0.10, x=None):   # titles: Agency FB Bold, spaced, gold gradient, soft shadow (Testi 12-31: 'fonts are boring and just white')
    f = ImageFont.truetype(r'C:\Windows\Fonts\AGENCYB.TTF', size); dr = ImageDraw.Draw(im); ws = [dr.textlength(c, font=f) for c in text]; x = (1920 - sum(ws) - size * track * (len(text) - 1)) / 2 if x is None else x
    mask = Image.new('L', im.size, 0); md = ImageDraw.Draw(mask)
    for c, w in zip(text, ws): md.text((x, y), c, font=f, fill=255); x += w + size * track
    gr = Image.new('L', im.size, 255); gr.paste(Image.linear_gradient('L').resize((1920, int(size * 1.2))), (0, int(y + size * 0.1))); col = ImageOps.colorize(gr, (255, 246, 200), (206, 148, 36))
    sh = mask.filter(ImageFilter.GaussianBlur(size / 9)).point(lambda v: int(v * 0.85)); im.paste((0, 0, 0), (0, int(size / 16)), sh); im.paste(col, (0, 0), mask); return im
def note(name, lines):   # arrow at the engineer + punchline, in the title style
    im = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); dr.line((1010, 255, 800, 372), fill=(236, 196, 96, 255), width=5); dr.polygon([(782, 382), (822, 378), (808, 350)], fill=(236, 196, 96, 255))
    for j, s_ in enumerate(lines): gold(im, s_.upper(), 46, 205 + j * 56, x=1030)
    p = os.path.join(CL, name); im.save(p); return p
def cap(name, text):   # a line over a freecam scene, in the title style
    im = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0)); gold(im, text.upper(), 46, 860); p = os.path.join(CL, name); im.save(p); return p
N1 = note('_n1.png', ['4 man panzer.']); N2 = note('_n2.png', ['4 man panzer.', '4 useless kills.'])
TITLE = 'Testi - Bot tier'; OUT = os.path.join(CL, TITLE + '.mp4'); PLAN = 'plan' in sys.argv
MAN = [m for m in json.load(open(os.path.join(CL, '_rawman.json'), encoding='utf-8')) if m['t0'] not in (1374375,)]   # F076 supply bazooka vs agsor/frickface: out (Testi 12-31)
key = lambda m: (m['id'], m['t0']); mapof = lambda m: m['label'].split('  ')[3]; wpn = lambda m: m['label'].split('  ')[2]
q60 = lambda x: round(x * 60) / 60   # a segment is a whole number of frames: advance by that, or picture drifts off the music
GAP = 3500; PZ = 1946660; LAST = 'F001'
AIR = ('Airstrike Marker', 'Binoculars'); EXPL = ('GPG40', 'M7', 'Axis Grenade', 'Allied Grenade')

NFF_BARS = int(os.environ.get('NFF_BARS', 118)); HALO_BAR = os.environ.get('HALO_BAR', ''); JIN = int(os.environ.get('JIN', 0)); JOUT = int(os.environ.get('JOUT', 78)); HALO_SEC = float(os.environ.get('HALO_SEC', 95)); OUTRO = float(os.environ.get('OUTRO', 3.0))
# ---- music: track, from, to (seconds in the track). The next track takes over at the first cut after "to"; the last one is entered so that it ends with the movie
MUS = {n: json.load(open(os.path.join(F, 'music', 'yt', n + '.map.json'))) for n in ('nothing_for_free', 'journey', 'halo')}
J = MUS['journey']; jbar = lambda k: J['bar0'] + 4 * k * J['per']; J['drops'] = [jbar(11), jbar(19), jbar(44)]   # breathe. - Journey (99 bpm): full band in at bar 11, back in after one-bar breaks at 19 and 44, breakdown from bar 52
# 'to' = end of a phrase (where the drop part ends), so a track is left where it lets go by itself (Testi 12-31: no cut in the middle of a track)
SECT = [['nothing_for_free', 0.0, MUS['nothing_for_free']['bar0'] + NFF_BARS * 4 * MUS['nothing_for_free']['per']], ['journey', jbar(JIN), jbar(JOUT)], ['halo', None, float(os.environ.get('HALO_END', 175.5))]]
BT = []; DROPS = []; sections = []; PER = 0.4
def drops_of(M):
    out = []
    for d in M['drops']:
        if not out or d - out[-1] > 8 * M['per']: out.append(d)
    return out
def start_section(si, pos):
    global BT, PER, DROPS, HALFS
    name, frm, to = SECT[si]; M = MUS[name]; PER = M['per']; k0 = int((frm - M['bar0']) / PER) - 2
    BT = [x for x in BT if x[0] < pos - 1e-6] + [(pos + M['bar0'] + k * PER - frm, k % 4) for k in range(k0, k0 + 4000) if M['bar0'] + k * PER - frm >= -1e-6]
    HALFS = sorted([t for t, _ in BT] + [(a[0] + b[0]) / 2 for a, b in zip(BT, BT[1:])])
    DROPS = [pos + d - frm for d in drops_of(M) if frm + 1 < d < to]; sections.append([name, frm, pos])
def nb(t, kinds=(0, 1, 2, 3)): return next(x for x, k in BT if x >= t - 1e-6 and k in kinds)   # next beat; kinds: 0 = bar line, 1 and 3 = snare
def nr(grid, t): return min(grid, key=lambda x: abs(x - t))

# ---- tracks of the player (eye position, view) and the map check
TRK = {}
for f in glob.glob(os.path.join(CL, '_trk_*.json')):
    d = json.load(open(f)); TRK[(d['id'], d['t0'])] = d
def pose(m, t):
    d = TRK[key(m)]; i = min(range(len(d['T'])), key=lambda i: abs(d['T'][i] - t)); o = d['O'][i]; return [o[0], o[1], o[2] + 40] + d['A'][i]
NAV = {}; RCF = os.path.join(CL, '_routecache.json'); RC = json.load(open(RCF)) if os.path.exists(RCF) else {}
def route(mp, P0, P1):   # smooth curve inside the map (never through a wall; glass is allowed) -> (length, control point) or None
    k = mp + '|' + ','.join('%d' % round(v / 8) for v in list(P0[:3]) + list(P1[:3]))
    if k not in RC:
        if mp not in NAV: NAV[mp] = bspnav.BSP(mp)
        RC[k] = NAV[mp].route(P0, P1)
    return RC[k]
SKIPF = os.path.join(CL, '_cams_skip.json'); SKIP = set(json.load(open(SKIPF))) if os.path.exists(SKIPF) else set()   # cams that could not be recorded or looked bad

# ---- shots of one frag
FCM = [x for x in (json.load(open(f)) for f in glob.glob(os.path.join(CL, '_fcmeta_*.json'))) if os.path.exists(os.path.join(VID, x['avi'] + '.avi')) and x['avi'] != 'fc_adl_wing']   # adlernest panzer replay cam: 'a bit shit' (Testi 12-31), frag stays
hascam = lambda m: m['t0'] == PZ or any(x.get('t0', x['T']) == m['t0'] for x in FCM if x.get('id') != 'view' and not x.get('off'))   # the supply panzer has its rocket ride + caption: only on calm music (Testi 12-31: 'during other music')
TRAVEL = {'F001'}   # F009 (bank spree vs roox/zublik/garcha): fast-forward looked bad, hard cuts instead (Testi 12-31)
_OLD_TRAVEL = {'F001', 'F009'}   # Testi 12-31: not every gap needs a cam, pace first; only the two goldrush sprees   # long sprees: the walk between two kills is shown by a chase cam, sped up (Testi 12-31)
HSALL = {2942080: [2940640, 2941360, 2942080, 3016900, 3020900, 3021200, 3023140, 3027880, 3029800, 3034980, 3035280], 3066280: [3064680, 3066280, 3068500]}
KILLS = {}
def shots_of(m):
    if key(m) not in KILLS: KILLS[key(m)] = frag(m['tag'], m['t0'], m['t1'])
    kills = KILLS[key(m)]; endA = m['b']['S0'] + 3000 if m.get('b') else None; groups = [[kills[0]]]; out = []
    for k in kills[1:]:
        onB = endA and groups[-1][0]['t'] >= endA - 1500
        if k['t'] - groups[-1][-1]['t'] > GAP or (endA and not onB and k['t'] > endA - 1500): groups.append([k])
        else: groups[-1].append(k)
    for gi, g in enumerate(groups):
        useB = bool(endA) and g[0]['t'] >= endA - 1500
        s = dict(id=m['id'], avi=m['b']['avi'] if useB else m['avi'], S0=m['b']['S0'] if useB else m['S0'], grp=g, kk=[k for k in kills if k['t'] <= g[-1]['t']],
                 len=m['len'] - (m['b']['S0'] - m['S0']) / 1000 if useB else (m['b']['S0'] - m['S0']) / 1000 + 3 if endA else m['len'],
                 m=m, gi=gi, tail=1000 if gi == len(groups) - 1 else 450, lead=3.0 if wpn(m) in AIR else 1.6 if m['t1'] == m['t0'] else 1.1)
        if m['t0'] == PZ: s['tail'] = 350
        if g[0].get('w') in EXPL: s['lead'] = max(s['lead'], 2.6); s['minlead'] = 2.4   # nade / rifle nade: the throw must be seen (Testi 12-31)
        if m['t0'] == 7039375 and gi in (0, 1) and os.path.exists(os.path.join(VID, 'fc_rad_mines.avi')):   # the mines seen from above: he is 1000 units away, in his own view nothing happens (Testi 01-01)
            s.update(avi='fc_rad_mines', S0=7037400, len=7.0, pov=False, clamp=350, lead=1.6)
        hh = [h for h in HSALL.get(m['t0'], ()) if max(g[0]['t'] - 6000, groups[gi - 1][-1]['t'] if gi else 0) < h <= g[0]['t']]
        if hh: s['lead'] = max(s['lead'], (g[0]['t'] - min(hh)) / 1000 + 0.45)   # sten spree: every headshot is shown, also those that do not kill yet (Testi 01-01)
        out.append(s)
        if m['t0'] == 2942080 and gi == len(groups) - 1:   # after the spree: the blast in the courtyard (he remembers taking out the command post there)
            out.append(dict(s, fixed=3042500, tail=2700, lead=0))   # the jump off the balcony into the courtyard (Testi 01-01)
        for x in FCM:
            if x.get('t0', x['T']) == m['t0'] and x.get('gi', 0) == gi and not x.get('off'):   # replay of the blast from the freecam, half speed
                bk = [k for k in kills if k['t'] <= x.get('Te', x['T']) + 700]
                out.append(dict(id=x.get('id', 'cam'), avi=x['avi'], S0=x['S0'], len=x['nf'] / x.get('fps', 480), grp=bk, kk=bk, tail=x.get('tail', 900), speed=x.get('speed', 0.5), pov=False, fps=x.get('fps', 480), fixed=x.get('fixed', x['T'] - 850)))   # id 'view' (Testi 01-01): second views he asked for (bomb cam, panzer ride, bullet time), shown on loud music too
    if m['t0'] == PZ:   # ride behind the rocket, swing onto the bodies, arrow at the engineer who keeps building (Testi 12-30)
        out.append(dict(id='ride', avi='s_ride', S0=PZ - 760, len=1037 / 480, grp=kills, kk=[], tail=0, lead=2.3, speed=0.25, pov=False, fps=480, clamp=20, vol=0.0))
        out.append(dict(id='ride', avi='s_ride', S0=PZ - 760, len=1037 / 480, grp=kills, kk=kills, tail=1350, speed=0.5, pov=False, fps=480, fixed=PZ - 1, caption=True))
    return out
def maxlead(m): s = shots_of(m)[0]; return (s['grp'][0]['t'] - s['S0'] - 300) / 1000

SLOW = 0.4; SLOWMIN = int(os.environ.get('SLOWMIN', 2))   # finishing kill of a multikill; polarsoul has about 8 slow stretches a minute, 0.3-0.7 s each (measured 12-31)
SPAMW = EXPL + AIR + ('Landmine', 'Panzerfaust', 'Bazooka', 'Mortar', 'Dynamite', 'Satchel Charge', 'Artillery')
def lay_shot(s, pos, anc_at=None, floor=None):
    """one shot at movie time pos -> (job, length, source end b, kill times in the movie)"""
    g = s['grp']; sp = s.get('speed', 1.0); anc = g[0]['t']; last = g[-1]['t']; endT = s['S0'] + s['len'] * 1000 - 40
    lead = anc_at - pos if anc_at is not None else nb(pos + s.get('lead', 1.1), (1, 3)) - pos   # run-up: the first kill lands on a snare, or on the drop
    a = s['fixed'] if 'fixed' in s else max(s['S0'] + s.get('clamp', 300), anc - lead * 1000 * sp)
    force = None
    if s.get('minlead') and anc_at is not None and lead < s['minlead'] and sp == 1.0 and 'fixed' not in s:   # short run-up to a drop: show the throw anyway, sped up (at most 2x)
        a = max(s['S0'] + s.get('clamp', 300), anc - min(s['minlead'], 2.0 * lead) * 1000); force = lead
    if floor and 'fixed' not in s and s.get('pov', True): a = max(a, floor + 1)   # never show again what the shot before already showed (F001: a kill was in twice)
    hold, notes, warp, hits = 0.0, (), None, []; shk = []
    if sp == 1.0:
        warp = [(0.0, 0.0)]; kts = sorted(set(x['t'] for x in g if a < x['t'] <= last))
        # polarsoul pacing (Testi 12-31): the finishing kill of a multikill runs in slow motion (0.4x from 0.1 s before to 0.2 s after), the kill itself on a beat
        slow = kts[-1] if kts and kts[-1] + 300 < endT and ((len(kts) >= 3 and kts[-1] - kts[-2] >= 500 and g[-1].get('w') not in SPAMW) or (anc_at is not None and len(kts) == 1 and len(g) >= 3)) else None   # also: the blast on a drop
        for kt in kts:
            s1 = (kt - a) / 1000; ps, po = warp[-1]; zin = 0.1 if kt == slow else 0.0; nat = (s1 - ps - zin) + zin / SLOW; tgt = po + nat   # natural time, unless a beat is in reach
            if force is not None and kt == kts[0]: tgt = force
            jn = sections[-1][0] == 'journey'; lo, hi = (0.5, 1.9) if jn else (LO, HI)   # Journey (Testi 01-01): every kill hard on a whole beat, 3 beats 3 headshots; less smooth is fine
            for grid in () if force is not None and kt == kts[0] else ([t for t, _ in BT if pos - 1 < t < pos + 80],) if jn else ([t for t, _ in BT if pos - 1 < t < pos + 80], HALFS):
                q = nr(grid, pos + tgt) - pos
                if q > po + (0.25 if jn else 0) and lo <= (q - po) / nat <= hi: tgt = q; break
            if zin: warp.append((s1 - zin, po + (tgt - po) * (s1 - ps - zin) / nat))
            warp.append((s1, tgt)); hits.append(pos + tgt)
            if any(x['t'] == kt and x.get('w') in SPAMW for x in g): shk.append((tgt, 22))   # jolt: blasts, and the kill that ends a spree of 3+
            elif kt == kts[-1] and len(s['kk']) >= 3 and s.get('tail', 0) >= 1000: shk.append((tgt, 9))
        if slow: ps, po = warp[-1]; warp.append((ps + 0.2, po + 0.2 / SLOW))
        ps, po = warp[-1]; end = nb(pos + po + max(0.25, s['tail'] / 1000 - (0.2 if slow else 0)) - 0.15) - pos   # cut on a beat
        b = min(a + (ps + end - po) * 1000, endT)
        if s.get('fixb') and a + ps * 1000 + 250 < s['fixb'] <= endT: b = s['fixb']   # a fly-out cam was recorded from exactly this moment
        warp.append(((b - a) / 1000, po + (b - a) / 1000 - ps))
    else:
        b = min(last + s['tail'], endT); D0 = (b - a) / 1000 / sp
        if s['id'] != 'ride': shk = [((t_ - a) / 1000 / sp, amp) for t_, amp in {x['t']: 22 if x.get('w') in SPAMW else 9 for x in g}.items() if a < t_ <= b]
        if s.get('caption'):   # freeze, both caption lines and the cut on beats
            c1 = nb(pos + D0 + 0.1) - pos; c2 = c1 + 2 * PER; hold = nb(pos + c2 + 3 * PER - 0.05) - pos - D0; notes = ((N1, c1), (N2, c2)); hits += [pos, pos + c1, pos + c2]
        else: hold = max(0.0, nb(pos + D0 - 0.05) - pos - D0)   # short freeze so the cut still lands on a beat
    D = (warp[-1][1] if warp else (b - a) / 1000 / sp) + hold
    job = dict(avi=s['avi'], S0=s['S0'], a=a, b=b, kills=s['kk'], speed=sp, pov=s.get('pov', True), fps=s.get('fps', 240), hold=hold, notes=notes, warp=warp, vol=s.get('vol', 1.0), cutin=0.45, shake=tuple(shk), tilt=(3.0 if len(s['avi']) % 2 else -3.0) if s['id'] == 'cam' and not s.get('caption') else 0.0)
    lost = [x['name'] for x in g if not (a < x['t'] <= b)] if s['kk'] else []
    txt = '%-6s %-44s len %5.2f kills %d | off beat: %s%s' % (s['id'], s['avi'][:44], D, len(g) - len(lost) if s['kk'] else 0, ' '.join('%+.2f' % (h - nr(HALFS, h)) for h in hits), '  !! LOST %s' % lost if lost else '') + '  src %d-%d' % (a, b)
    return job, D, b, txt

META = {os.path.basename(f)[9:-5]: json.load(open(f)) for f in glob.glob(os.path.join(CL, '_cammeta_*.json'))}   # recorded cam takes: [T0, E, P0, C, mode]
have = lambda name: name in META and name not in SKIP and os.path.exists(os.path.join(VID, name + '.avi'))
def _fly(j):   # the camera starts/ends in his eyes, where his own head model fills the picture: keep only the part more than 36 units away
    P = j['frames']; ref = P[-1] if j['name'].startswith('fi_') else P[0]; far = [i for i, p in enumerate(P) if math.dist(p[:3], ref[:3]) >= 36]
    if not far: return None
    return (j['T0'], j['T0'] + max(far) * 1000.0 / j['fps']) if j['name'].startswith('fi_') else (j['T0'] + min(far) * 1000.0 / j['fps'], j['T1'])
FLY = {k: t for k, t in ((os.path.basename(f)[4:-5], _fly(json.load(open(f)))) for f in glob.glob(os.path.join(CL, '_cp_f[io]_*.json')) if os.path.exists(os.path.join(VID, os.path.basename(f)[4:-5] + '.avi'))) if t and t[1] - t[0] >= 900}   # Requiem-style cams (Testi 01-01): fi = flies along his own path towards his eyes, fo = leaves his eyes after the last kill
PRECAM = {(4115475, 2): ('fc_dec_prone', 4122500, 4122850, 4125250), (2698940, 0): ('px_v2698940', 2697440, 2697490, 2698880, 2698250)}   # adlernest: through the eyes of the man he kills with the colt, 170 units away
PRECAP = {'fc_dec_prone': ((cap('_c1.png', 'Where the hell is the rifle?'), 0.25, 1.2), (cap('_c2.png', 'Did he become invisible?'), 1.2))}   # Testi 01-01
def lay_frag(m, pos, anc_at=None, bridge=None, nocam=False):
    """all shots of a frag from movie time pos. bridge = (A, source time where A ended): a freecam flies from there into this frag. Pure: returns entries, new pos, source end."""
    ent = []; prevb = None; prevpov = None
    SH = [dict(x, tail=1000) if nocam and gi_ == 0 and m['t0'] == PZ else x for gi_, x in enumerate(shots_of(m)) if not (nocam and x['id'] in ('cam', 'ride'))]
    for idx, s in enumerate(SH):   # nocam: loud music, no replay (Testi 12-31)
        anc = s['grp'][0]['t']; pov = s.get('pov', True)
        def into(Dc):   # source time where this shot starts when a cam of Dc seconds runs first
            return max(s['S0'] + 300, anc - (nb(pos + Dc + s.get('lead', 1.1), (1, 3)) - pos - Dc) * 1000)
        if idx == 0 and bridge:
            A, bA = bridge; name = 'br_%s_%d' % key(m); P0 = pose(A, bA); mt = META.get(name)
            if have(name) and s['S0'] + 300 <= mt[1] < anc - 200:   # Testi 12-31: footage is footage. The recorded take is used as it is; only its length is fitted to the beat
                Ds = (mt[1] - mt[0]) / 1000; Dc = max(2, round(Ds / PER)) * PER
                ent.append(dict(pos=pos, D=q60(Dc), cam=dict(kind='bridge', name=name, id=m['id'], t0=m['t0'], demo=TRK[key(m)]['demo'], T0=mt[0], E=mt[1], P0=mt[2], C=mt[3], fps=240),
                                job=dict(avi=name, S0=mt[0] - 400, a=mt[0], b=mt[1], kills=(), speed=1.0, pov=False, fps=240, warp=[(0.0, 0.0), (Ds, Dc)]), txt='bridge %-44s len %5.2f  %s -> %s (take reused, %.2fx)' % (name, Dc, A['id'], m['id'], Ds / Dc)))
                pos += q60(Dc); s = dict(s, fixed=mt[1]); rt = None
            else: rt = None if name in SKIP else route(mapof(A), P0, pose(m, anc - 1400))
            if rt:
                Dc = max(3, round((1.0 + rt[0] / 1700) / PER)) * PER; E = into(Dc); r2 = route(mapof(A), P0, pose(m, E))
                if r2:
                    ent.append(dict(pos=pos, D=q60(Dc), cam=dict(kind='bridge', name=name, id=m['id'], t0=m['t0'], demo=TRK[key(m)]['demo'], T0=E - Dc * 1000, E=E, P0=P0, C=r2[1], fps=240),
                                    job=dict(avi=name, S0=E - Dc * 1000 - 400, a=E - Dc * 1000, b=E, kills=(), speed=1.0, pov=False, fps=240, vol=0.45), txt='bridge %-44s len %5.2f  %s -> %s' % (name, Dc, A['id'], m['id'])))
                    pos += q60(Dc); s = dict(s, fixed=E)
        if idx and pov and prevpov and m['id'] in TRAVEL and anc - prevb > 5000:
            name = 'tv_%s_%d_%d' % (m['id'], m['t0'], s['gi']); Dc = (6 if anc - prevb > 12000 else 4) * PER; mt = META.get(name)
            if have(name) and s['S0'] + 300 <= mt[1] < anc - 200:   # recorded take as it is, whole speed factor
                mt = [max(mt[0], prevb + 1)] + list(mt[1:]); Ds = (mt[1] - mt[0]) / 1000; sp = max(2, min(8, round(Ds / Dc))); Dc = Ds / sp
                ent.append(dict(pos=pos, D=q60(Dc), cam=dict(kind='travel', name=name, id=m['id'], t0=m['t0'], demo=TRK[key(m)]['demo'], T0=mt[0], E=mt[1], fps=120),
                                job=dict(avi=name, S0=mt[0] - 400, a=mt[0], b=mt[1], kills=s['kk'][:-len(s['grp'])] or (), allpre=True, speed=float(sp), pov=False, fps=120, vol=0.0), txt='travel %-44s len %5.2f  %dx (take reused)' % (name, Dc, sp)))
                pos += q60(Dc); s = dict(s, fixed=mt[1]); sp = 0
            else: E = into(Dc); sp = min(8, int((E - prevb) / 1000 / Dc))
            if name not in SKIP and sp >= 2:
                T0 = E - Dc * sp * 1000
                ent.append(dict(pos=pos, D=q60(Dc), cam=dict(kind='travel', name=name, id=m['id'], t0=m['t0'], demo=TRK[key(m)]['demo'], T0=T0, E=E, fps=120),
                                job=dict(avi=name, S0=T0 - 400, a=T0, b=E, kills=s['kk'][:-len(s['grp'])] or (), allpre=True, speed=float(sp), pov=False, fps=120, vol=0.0), txt='travel %-44s len %5.2f  %dx' % (name, Dc, sp)))
                pos += q60(Dc); s = dict(s, fixed=E)
        pc = PRECAM.get((m['t0'], s.get('gi'))) if pov else None
        if pc and os.path.exists(os.path.join(VID, pc[0] + '.avi')):   # a freecam scene before this shot (decay: two allies walk past him while he lies prone)
            Ds = (pc[3] - pc[2]) / 1000; Dc = max(2, round(Ds / PER)) * PER
            ent.append(dict(pos=pos, D=q60(Dc), cam=None, job=dict(avi=pc[0], S0=pc[1], a=pc[2], b=pc[3], kills=s['kk'][:-len(s['grp'])] or (), allpre=True, speed=1.0, pov=False, fps=240, warp=[(0.0, 0.0), (Ds, Dc)], vol=0.6, cutin=0.45, notes=PRECAP.get(pc[0], ())), txt='precam %-44s len %5.2f' % (pc[0], Dc)))
            pos += q60(Dc); s = dict(s, fixed=pc[4] if len(pc) > 4 else pc[3])
        fi = FLY.get('fi_' + m['id']); fin = False
        if idx == 0 and pov and not ent and anc_at is None and 'fixed' not in s and fi and s['S0'] + 300 <= fi[1] < anc - 200:   # fly-in: the take as recorded, its last 1.5 s, landing in his eyes where the shot starts
            Ds = min(1.5, (fi[1] - fi[0] - 60) / 1000); Dc = max(3, round(Ds / PER)) * PER; fin = True
            ent.append(dict(pos=pos, D=q60(Dc), cam=None, job=dict(avi='fi_' + m['id'], S0=fi[0], a=fi[1] - Ds * 1000, b=fi[1], kills=(), speed=1.0, pov=False, fps=240, warp=[(0.0, 0.0), (Ds, Dc)], vol=0.5, cutin=0.45), txt='flyin  %-44s len %5.2f' % ('fi_' + m['id'], Dc)))
            pos += q60(Dc); s = dict(s, fixed=fi[1])
        fo = FLY.get('fo_' + m['id']) if idx == len(SH) - 1 and pov else None
        if fo: s = dict(s, fixb=fo[0])
        job, D, b, txt = lay_shot(s, pos, anc_at if idx == 0 else None, floor=prevb if idx and prevpov else None)
        if fin: job['cutin'] = 0.0   # no flash on the landing: the cam IS the way in
        if fo and abs(b - fo[0]) < 1:   # fly-out: the camera leaves his eyes and falls back along the way he came
            ent.append(dict(pos=pos, D=q60(D), job=job, txt=txt, cam=None)); pos += q60(D)
            Ds = (fo[1] - fo[0] - 50) / 1000; Dc = nb(pos + Ds) - pos; Dc = Dc if 0.8 <= Ds / Dc <= 1.3 else Ds
            job = dict(avi='fo_' + m['id'], S0=fo[0], a=fo[0] + 50, b=fo[1], kills=s['kk'], allpre=True, speed=1.0, pov=False, fps=240, warp=[(0.0, 0.0), (Ds, Dc)], vol=0.5, cutin=0.0); D = Dc; txt = 'flyout %-44s len %5.2f' % ('fo_' + m['id'], Dc); pov = False
        ent.append(dict(pos=pos, D=q60(D), job=job, txt=txt, cam=None)); pos += q60(D)
        if pov: prevb = b
        prevpov = pov
    if ent and ent[-1]['job'] and not ent[-1]['job'].get('hold'): ent[-1]['job']['cutout'] = 0.8   # last shot of the frag flashes out into the next scene
    return ent, pos, prevb

# ---- order: heroes (one blast, several kills) are kept for the drops; the rest strong first, the best one last; pairs on one map get a bridge
def score(m):
    k, hs = [int(''.join(c for c in x if c.isdigit())) for x in m['label'].split('  ')[1].split('/')]; return k * 2 + hs * 0.7
FORCE = [(931420, 4007400), (7039375, 7082575), (2942080, 3066280)]   # radar vs knownz: 6-man and 4-man of one round, 43 s apart (he died in between: not one 10-man), shown back to back   # Testi 12-31: the cam from the adlernest 3-man vs nWs into the panzer vs '?' must stay
hero = lambda m: ((m['t1'] - m['t0'] < 700 and score(m) >= 6) or m['id'] == 'F031' or (wpn(m) in AIR and m['t1'] - m['t0'] < 1500)) and m['t0'] not in [b_ for _, b_ in FORCE]
HPRI = [PZ, 947675, 3987745, 445075, 701375, 1103150]   # those with a freecam replay first
heroes = sorted([m for m in MAN if hero(m)], key=lambda m: (HPRI.index(m['t0']) if m['t0'] in HPRI else 99, -score(m)))
rest = sorted([m for m in MAN if not hero(m)], key=score, reverse=True); rest = rest[1::2] + rest[0::2][::-1]
last = next(m for m in rest if m['id'] == LAST); rest.remove(last); units = []; used = set()
for a_, b_ in FORCE:
    A = next(m for m in rest if m['t0'] == a_); B = next(m for m in rest if m['t0'] == b_); used |= {key(A), key(B)}; units.append([A, B])
for i, A in enumerate(rest):
    if key(A) in used: continue
    used.add(key(A)); pair = None
    if len([u for u in units if len(u) == 2]) < 26 and wpn(A) not in AIR:
        pa = pose(A, A['t1'] + 900)
        c = sorted((math.dist(pa[:3], pose(B, B['t0'] - 1400)[:3]), j) for j, B in enumerate(rest) if key(B) not in used and mapof(B) == mapof(A) and wpn(B) not in AIR and 'br_%s_%d' % key(B) not in SKIP)
        for d_, j in c[:8]:
            if 200 < d_ < 4500 and route(mapof(A), pa, pose(rest[j], rest[j]['t0'] - 1400)): pair = rest[j]; break
    if pair: used.add(key(pair)); units.append([A, pair])
    else: units.append([A])
units.append([last])
CALM = {'nothing_for_free': [(60.5, 88.5), (114.5, 148.5)], 'journey': [(0.0, 999.0)], 'halo': [(0.0, 14.0), (78.2, 86.0)]}   # quiet parts of each track (rms per 4 bars)
pace = lambda u: sum(int(m['label'].split('  ')[1].split('k')[0]) for m in u) / sum((m['t1'] - m['t0']) / 1000 + 1.5 for m in u)   # kills per second
def lay_unit(u, pos):
    ent, p, b = lay_frag(u[0], pos)
    if len(u) == 2:
        e2, p, b = lay_frag(u[1], p, bridge=(u[0], b))
        if u[0]['tag'] == u[1]['tag'] and (u[0]['t0'], u[1]['t0']) in FORCE:   # radar: one round, shown as one 10-man with one feed (Testi 01-01)
            for x in e2:
                if x['job']: x['job']['kills'] = list(KILLS[key(u[0])]) + list(x['job']['kills'])
        ent += e2
    return ent, p

# ---- the cut
NFF = MUS['nothing_for_free']; SECT[0][1] = NFF['bar0'] + 48 * NFF['per']
timeline = []; pos = 0.0; start_section(0, 0.0); bar = lambda k: NFF['bar0'] + 4 * k * NFF['per']
def card(text, D, size=64, sub=None): timeline.append(dict(pos=pos, D=q60(D), card=(text, size, sub), txt='card   %-44s len %5.2f' % (text, D), cam=None, job=None))
# intro on the build-up of the first track: name, then runs seen from freecams that sit on his own path, cuts getting faster, title, first blast on the drop
def best_run(m, W):   # fastest stretch of W seconds before the frag
    d = TRK[key(m)]; T, O = d['T'], d['O']; best = (0, None)
    for i in range(0, len(T), 4):
        if T[i] < m['S0'] + 300 or T[i] + W * 1000 + 600 > T[-1] or any(T[i] - 600 < k['t'] < T[i] + W * 1000 + 600 for k in shots_of(m)[0]['kk'] + shots_of(m)[-1]['kk']): continue
        j = min(range(len(T)), key=lambda j: abs(T[j] - T[i] - W * 1000)); v = math.dist(O[i][:2], O[j][:2]) / W
        if v > best[0]: best = (v, T[i])
    return best
RUNS = {}
for m in MAN:
    v, t = best_run(m, 3.2)
    if t and mapof(m) in ('supply', 'sw_goldrush_te', 'etl_adlernest', 'decay_sw', 'radar') and v > RUNS.get(mapof(m), (0,))[0]: RUNS[mapof(m)] = (v, t, m)
R = [x for _, x in sorted(((v, (t, m)) for v, t, m in RUNS.values()), key=lambda x: -x[0])][:4]
# intro v3 (Testi 12-31: quicker, higher pace, more epic): the track starts 12 bars in, 42 beats to the run-up of the first blast.
# two slow-motion openers with the name, four runs at real speed, four blasts from the replay cams on half bars, two flash cuts, title over the panzer aim, blast on the drop.
# reuses the recorded intro takes (source times from _cammeta_in_*.json) and the replay cams.
h0 = next(h for h in heroes if h['t0'] == 445075); heroes.remove(h0); drop = DROPS[0];   # adlernest panzer on the first drop; the supply panzer with its meme goes to Journey
lead0 = 6 * PER; assert maxlead(h0) >= lead0
FC = {x['avi']: x for x in FCM}
# v4: the goldrush jump (in_0_front, in_4_low) is out: he runs into the wall there (Testi 12-31)
# v7 (Testi 01-01): the supply run where he jumps against the gate is out of the intro; trick jumps from gathers instead (adlernest hall, supply breach, goldrush, radar)
INTRO = [(8, 'in_3_low', 320175, 0.5, ('TESTINAT0R', 120, 440)), (8, 'in_tj3_chase', 1065325, 0.5, ('ENEMY TERRITORY: LEGACY', 56, 850)),   # match cuts (Testi 01-01): each jump is cut at the same point of its arc, so one jump runs on into the next
         (4, 'in_tj1_chase', 760125, 1.0, None), (4, 'in_tj4_chase', 1266950, 0.5, None), (4, 'in_2_chase', 1923210, 1.0, None), (4, 'in_6_front', 1923585, 0.5, None),
         (2, 'fc_op_dive', None, 1.0, None), (2, 'fc_sup_orbit', None, 1.0, None), (2, 'fc_gr_gpg', None, 1.0, None), (2, 'fc_sup_crane', None, 1.0, None),
         (1, 'in_tj5_chase', 3441200, 1.0, None), (1, 'in_3_low', 320900, 1.0, None)]
INTRO_T0 = {'in_0_front': 1214825, 'in_1_front': 702375, 'in_2_chase': 1922460, 'in_3_low': 320175, 'in_4_low': 1215675, 'in_5_chase': 703600, 'in_6_front': 1923585, 'in_tj1_chase': 759125, 'in_tj3_chase': 1065075, 'in_tj4_chase': 1266050, 'in_tj5_chase': 3439835}
assert sum(x[0] for x in INTRO) * PER <= drop - lead0 + 0.02, 'intro longer than the build-up'
cb = round((drop - lead0) / PER) - sum(x[0] for x in INTRO)   # beats left over go to the first shot
for n_, (beats, avi, a, sp, text) in enumerate(INTRO):
    if n_ == 0: beats += cb
    e = q60(drop - lead0) if n_ == len(INTRO) - 1 else q60(pos + beats * PER); D = e - pos
    if avi in FC: a = FC[avi]['T'] - 90; S0 = FC[avi]['S0']; vol = 0.6
    else: S0 = INTRO_T0[avi] - 400; vol = 0.0
    timeline.append(dict(pos=pos, D=q60(D), cam=None, job=dict(avi=avi, S0=S0, a=a, b=a + D * sp * 1000, kills=(), speed=sp, pov=False, fps=240 if avi.startswith('in_tj') else 480, vol=vol, flash0=avi not in ('in_tj1_chase', 'in_tj4_chase'), text=text),
                         txt='intro  %-44s len %5.2f  %sx' % (avi, D, sp)))
    pos = e
ent, pos, _ = lay_frag(h0, pos, anc_at=drop, nocam=True); ent[0]['job']['text'] = (TITLE.upper(), 110, 270); ent[0]['job']['text_end'] = drop - ent[0]['pos'] - 0.03; timeline += ent; hit = ['%s on drop %.1f' % (h0['id'], drop)]
si = 0; since = 0
# Testi 12-31: last track (Halo) gets the fastest frags, Journey the slow ones (sprees, replays), the loud parts of the first track fast ones
HRES = set(); acc = 0.0
for u in sorted([u for u in units if u[0]['id'] != LAST], key=pace, reverse=True):
    if acc >= HALO_SEC: break
    HRES.add(id(u)); acc += lay_unit(u, 20.0)[1] - 20.0
while units or heroes:
    name, frm, to = SECT[si]; final = si == len(SECT) - 1
    isrep = lambda p: name == 'journey' or any(a_ <= sections[-1][1] + p - sections[-1][2] < b_ for a_, b_ in CALM[name])
    rep = isrep(pos) and isrep(pos + 7)   # calm music now and for the length of a replay: slow frags, replay cams welcome
    hp = [h for h in heroes if hascam(h) == rep] or (heroes if final else [])
    repd = name == 'journey'; hpd = [h for h in heroes if hascam(h) == repd] or (heroes if final else [])   # a drop is loud, except in Journey
    cands = sorted([u for u in units if u[0]['id'] != LAST and (final or id(u) not in HRES)] or [u for u in units if u[0]['id'] != LAST], key=pace, reverse=not rep)
    Tend = sections[-1][2] + (to - frm) if si + 1 < len(SECT) else None
    if Tend and pos >= Tend - 1.6:   # next track
        si += 1
        if SECT[si][1] is None:   # last track: enter it so that it ends with the movie
            M = MUS[SECT[si][0]]; SECT[si][1] = M['bar0']; start_section(si, pos); sections.pop(); p = pos
            for u in units: p = lay_unit(u, p)[1]
            for h in heroes: p = lay_frag(h, p, nocam=True)[1]
            SECT[si][1] = max(M['bar0'], M['bar0'] + math.floor((SECT[si][2] - (p - pos) - OUTRO - M['bar0']) / (4 * M['per'])) * 4 * M['per'])   # whole bars; the end card takes the rest
            print('last track would enter at bar %.1f' % ((SECT[si][1] - M['bar0']) / (4 * M['per'])))
            if HALO_BAR: SECT[si][1] = M['bar0'] + int(HALO_BAR) * 4 * M['per']
        start_section(si, pos); continue
    if Tend and units:   # close to the end of this track's part: the unit that ends nearest to it
        c = [(u, lay_unit(u, pos)) for u in cands[:10]]
        if c and lay_unit(units[0], pos)[1] > Tend + 1.0:
            u, (e, p) = min(c, key=lambda x: abs(x[1][1] - Tend) + (3 if x[1][1] > Tend + 1.0 else 0)); units.remove(u); timeline += e; pos = p; since += 1; continue
    nd = next((d for d in DROPS if d > pos + 0.9), None)
    if hp and (nd is None or nd - pos > 12) and (since >= 2 or not units or (len(units) == 1 and units[0][0]['id'] == LAST)) and (len(hp) > sum(d > pos for d in DROPS) + (4 if si == 0 and not rep else 0) or len(units) < 3):   # no drop in reach: a blast on a bar line now and then; the four best wait for drops
        h = hp[-1]; heroes.remove(h); ent, pos, _ = lay_frag(h, pos, anc_at=nb(pos + min(1.6, maxlead(h)), (0,)), nocam=not rep); timeline += ent; since = 0; continue
    # Testi 12-31: the right frags on the right part of the song. Calm part (breakdown, build-up): the slow ones (sprees, long run-ups); loud part: the fast multikills
    if hpd and nd is not None:
        Rm = nd - pos; h = next((h for h in sorted(hpd, key=lambda h: wpn(h) not in AIR) if maxlead(h) >= Rm), None)   # airstrikes first: the bombs on the drop (Testi 01-01)
        cand = [(u, lay_unit(u, pos)) for u in cands[:8]] if Rm > 3.0 else []; fits = [(nd - p, u, e, p) for u, (e, p) in cand if nd - p >= 1.0]
        pick = min((x for x in fits if x[0] <= 2.6), key=lambda x: x[0], default=None) or max((x for x in fits if x[0] >= 4.5), key=lambda x: -x[0], default=None) or min(fits, key=lambda x: x[0], default=None)
        if h and (Rm <= 3.0 or not pick):   # the blast on the drop (a long run-up is fine for an airstrike)
            heroes.remove(h); ent, pos, _ = lay_frag(h, pos, anc_at=nd, nocam=not repd); timeline += ent; hit.append('%s on drop %.1f' % (h['id'], nd)); since = 0; continue
        if pick: _, u, e, pos = pick; units.remove(u); timeline += e; since += 1; continue
    u = cands[0] if cands else units[0]; units.remove(u); e, pos = lay_unit(u, pos); timeline += e; since += 1
Dout = sections[-1][2] + (SECT[-1][2] - sections[-1][1]) - pos; print('end card %.2f s (music ends with it)' % Dout); assert Dout >= 1.5, 'music runs out before the movie ends: HALO_BAR lower'
card(TITLE, Dout, 72); pos += q60(Dout)
def loud(p):
    name, frm, t0_ = [s_ for s_ in sections if s_[2] <= p + 1e-6][-1]; tt_ = frm + p - t0_
    return tt_ >= jbar(11) if name == 'journey' else not any(a_ <= tt_ < b_ for a_, b_ in CALM[name])
for x in timeline:   # more edits on the music (Testi 12-31): a small zoom pulse on every bar line while the music is loud
    if x['job'] and x['pos'] > 15: x['job']['pulse'] = [t - x['pos'] for t, k in BT if k == 0 and x['pos'] + 0.2 < t < x['pos'] + x['D'] - 0.2 and loud(t)]
for n_, x in enumerate(timeline): print('%3d %7.3f %s' % (n_ + 1, x['pos'], x['txt']))
cams = [x['cam'] for x in timeline if x['cam']]
print('TOTAL %.1f s = %d:%02d, %d shots | tracks: %s | %s | cams: %d bridge, %d travel, %d intro' % (pos, pos // 60, pos % 60, len(timeline), ['%s from %.1f at %.1f' % tuple(s) for s in sections], hit,
      sum(c['kind'] == 'bridge' for c in cams), sum(c['kind'] == 'travel' for c in cams), sum(c['kind'] == 'intro' for c in cams)))
json.dump(RC, open(RCF, 'w')); json.dump(cams, open(os.path.join(CL, '_cams.json'), 'w'))
if PLAN: sys.exit()

# ---- render
miss = [c['name'] for c in cams if not os.path.exists(os.path.join(VID, c['name'] + '.avi'))]
assert not miss, 'cams not recorded: %s' % miss
def text_png(name, text, size=40, y=860):
    if isinstance(text, tuple): text, size, y = text
    im = gold(Image.new('RGBA', (1920, 1080), (0, 0, 0, 0)), text, size, y); p = os.path.join(CL, name); im.save(p); return p
def run0(a):
    n_, x = a; out = os.path.join(CL, '_seg%02d.mp4' % n_)
    if os.environ.get('REUSE') and os.path.exists(out) and not x.get('card'): print('seg', n_, 'reused', flush=True); return out   # only the cards again
    if x.get('card'):
        text, size, sub = x['card']; tp = os.path.join(CL, '_card%02d.png' % n_); im = gold(Image.new('RGB', (1920, 1080), (0, 0, 0)), text.upper(), size * 2, 540 - size * 1.2); im.save(tp); D = x['D']
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '60', '-loop', '1', '-t', '%.4f' % D, '-i', tp, '-f', 'lavfi', '-t', '%.4f' % D, '-i', 'anullsrc=r=48000:cl=stereo',
                        '-vf', "scale=1920:1080,zoompan=z='1+0.06*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=60,fade=in:d=0.5,fade=out:st=%.3f:d=0.25" % (max(1, round(D * 60)), D - 0.25),
                        '-c:v', 'libx264', '-crf', '14', '-pix_fmt', 'yuv420p', '-r', '60', '-c:a', 'aac', out], check=True)
    else:
        j = dict(x['job']); text = j.pop('text', None); tend = j.pop('text_end', None)
        if text: j['notes'] = tuple(j.get('notes') or ()) + ((text_png('_txt%02d.png' % n_, text), 0.15) + ((tend,) if tend else ()),)
        f, d = segment(n_, **j); assert f == out
    print('seg', n_, flush=True); return out
def nframes(f): return int(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.split()[0].strip(','))
def run(a):   # every segment exactly as many frames as the plan counts on, or the picture creeps off the music one frame at a time
    out = run0(a); want = round(a[1]['D'] * 60)
    if nframes(out) > want:
        tmp = out[:-4] + '_t.mp4'
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', out, '-c', 'copy', '-frames:v', str(want), '-t', '%.4f' % (want / 60), tmp], check=True)
        for k_ in range(40):   # Windows: a scanner can hold the fresh file for a moment
            try: os.replace(tmp, out); break
            except PermissionError: time.sleep(0.5)
        else: raise PermissionError(out)
    return out
with cf.ThreadPoolExecutor(4) as ex: files = list(ex.map(run, enumerate(timeline, 1)))
bad = []   # every scene must run: no frozen picture except wanted freezes
for x, f in zip(timeline, files):
    if x['job'] and not x['job'].get('hold'):
        r = subprocess.run(['ffmpeg', '-v', 'info', '-i', f, '-vf', 'freezedetect=n=0.001:d=0.35', '-an', '-f', 'null', '-'], capture_output=True, text=True)
        if 'freeze_start' in r.stderr: bad.append(os.path.basename(f) + ' ' + x['job']['avi'])
print('FROZEN SCENES:', bad or 'none')
# real segment lengths against the plan: picture must stay on the music
def vdur(f): return float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.split()[0])
p = 0.0; worst = 0.0
for x, f in zip(timeline, files): worst = max(worst, abs(p - x['pos'])); p += vdur(f)
print('WORST DRIFT picture vs plan: %.3f s' % worst)
ends = [t for _, _, t in sections[1:]] + [pos]; mi = []; mf = []
for n_, ((name, frm, t), e) in enumerate(zip(sections, ends)):   # each track fades out over two bars under the start of the next one
    d = e - t; ov = 0.0 if n_ == len(sections) - 1 else 8 * MUS[name]['per']; mi += ['-i', os.path.join(F, 'music', 'yt', name + '.mp3')]
    mf.append('[%d:a]aresample=48000,atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=in:d=%.2f%s,adelay=%d:all=1[s%d]' % (n_, frm, frm + d + ov, 0.6 if n_ == 0 else 0.04, ',afade=out:st=%.4f:d=%.4f' % (d, ov) if ov else '', round(t * 1000), n_))
mw = os.path.join(CL, '_music.wav')
subprocess.run(['ffmpeg', '-y', '-v', 'error', *mi, '-filter_complex', ';'.join(mf) + ';' + ''.join('[s%d]' % k for k in range(len(sections))) + 'amix=inputs=%d:normalize=0:duration=longest[m]' % len(sections), '-map', '[m]', mw], check=True)
n = len(files); lst = os.path.join(CL, '_concat.txt'); open(lst, 'w').write(''.join("file '%s'\nduration %.6f\n" % (f.replace('\\', '/'), nframes(f) / 60) for f in files)); joined = os.path.join(CL, '_joined.mp4')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-an', '-c', 'copy', joined], check=True)   # same encoder settings in every segment: join without a second encode. Picture only, each file at exactly frames/60: with the sound streams in, every cut pushed the picture 1.7 ms later than the game sound and music (0.28 s by the end, Testi 01-01: out of sync from 5:49)
gw = game_wav(files, os.path.join(CL, '_game.wav'))
fc = '[2:a]volume=0.95[g];[1:a]volume=0.55,afade=out:st=%.3f:d=0.8[m];[g][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]' % (pos - 0.8)
r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', joined, '-i', mw, '-i', gw, '-filter_complex', fc, '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-movflags', 'faststart', OUT], capture_output=True, text=True)
print(r.returncode, r.stderr[-800:]); print('OUT', OUT)

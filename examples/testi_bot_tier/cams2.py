# cams2.py: proof cams (Testi 01-01): bomb cam, panzer ride 2.0, bullet time orbit, victim POV. Paths as frames [x,y,z,pitch,yaw], checked against the map.
import sys, json, math, os
import numpy as np
F = r'C:\Users\you\Documents\ETLegacy\_fragmovie'; sys.path.append(F)
import bspnav
A = lambda *v: np.array(v, float)
unit = lambda v: v / (np.linalg.norm(v) + 1e-9)
sm = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1.0, max(0.0, x)))
def look(P, T):
    d = np.asarray(T, float) - np.asarray(P, float)
    return [float(P[0]), float(P[1]), float(P[2]), float(-math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))), float(math.degrees(math.atan2(d[1], d[0])))]
def load(n):
    d = json.load(open(F + '/clips/_fy_%s.json' % n)); d['ix'] = {k: i for i, k in enumerate(d['KE'])}; return d
def epos(d, num, t):   # entity position at t (nearest snaps, linear)
    ix = d['ix']; pts = [(s[0], [s[2][str(num)][ix['pos.trBase[%d]' % i]] for i in range(3)], [s[2][str(num)][ix['apos.trBase[%d]' % i]] for i in range(2)]) for s in d['snaps'] if str(num) in s[2]]
    a = max([p for p in pts if p[0] <= t] or [pts[0]], key=lambda p: p[0]); b = min([p for p in pts if p[0] >= t] or [pts[-1]], key=lambda p: p[0])
    k = 0 if b[0] == a[0] else (t - a[0]) / (b[0] - a[0])
    dy = (b[2][1] - a[2][1] + 180) % 360 - 180
    return A(*a[1]) + k * (A(*b[1]) - A(*a[1])), (a[2][0] + k * (b[2][0] - a[2][0]), a[2][1] + k * dy)
def pspos(d, t):
    s = min(d['snaps'], key=lambda s: abs(s[0] - t)); p = s[1]
    return A(p['origin[0]'], p['origin[1]'], p['origin[2]']), p['viewheight'], (p['viewangles[0]'], p['viewangles[1]'])
def save(name, d, T0, T1, fps, fn, bsp, fix=None):
    n = round((T1 - T0) / 1000 * fps); fr = []; bad = 0
    for f in range(n):
        p = fn(T0 + f * 1000 / fps)
        if not bsp.free(p[:3]):
            bad += 1
        fr.append([round(x, 2) for x in p])
    demo = d['demo'].replace('\\', '/').split('/'); demo = demo[-2] + '/' + demo[-1][:-6]
    json.dump(dict(name=name, demo=demo, T0=T0, T1=T1, fps=fps, frames=fr), open(F + '/clips/_cp_%s.json' % name, 'w'))
    print('%-10s %s %d frames, in wall: %d  first %s last %s' % (name, demo, n, bad, fr[0], fr[-1]))
    return bad

# 1 bomb cam: under the plane, then down with a bomb, then over the blasts ---------------------------------------
d = load('air'); bsp = bspnav.BSP(d['map']); ix = d['ix']
PL0, PLV, PLT = A(3071, -632, 959), A(-152, -1492, 0), 1222675
plane = lambda t: PL0 + PLV * (t - PLT) / 1000
B0, BV, BT_ = A(3038, -795, 960), A(0, 0, -1893), 1222760; IMP = 1223500
bomb = lambda t: B0 + BV * (min(t, IMP) - BT_) / 1000
imp = bomb(IMP); vv_ = [epos(d, k[1], 1223400)[0] for k in d['kills'] if any(str(k[1]) in s[2] for s in d['snaps'])]; vic = np.mean(vv_, axis=0) if vv_ else imp; print('   victims seen', len(vv_))
fl = unit(PLV)
def bombcam(t, back=230, drop=75, up=120, off=25, zfl=270):
    p1 = plane(t) - fl * back + A(0, 0, -drop); l1 = plane(t) + fl * 260 + A(0, 0, -160)
    b = bomb(t); ev = unit((vic - imp) * A(1, 1, 0)); p2 = b - ev * off + A(0, 0, up); zf = imp[2] + zfl   # straight down the bomb's own column: the roof next to it is in the way of any other line
    if p2[2] < zf: p2[2] = zf
    p2[2] = min(p2[2], 885)   # under the sky
    k3 = sm((t - IMP) / 1100); p2 = p2 + k3 * A(0, 0, 140); l2 = b + (vic - b) * sm((t - IMP + 200) / 700)
    k = sm((t - BT_) / 260)
    return look(p1 + k * (p2 - p1), l1 + k * (l2 - l1))
for kw in [dict(off=o_, zfl=z_) for z_ in (270, 340, 420, 520) for o_ in (25, -25, 8, 60, -60)]:
    if save('bomb', d, 1222250, 1224750, 480, lambda t: bombcam(t, **kw), bsp) == 0: print('   bomb uses', kw); break
print('   plane z', PL0[2], 'impact', imp.round(), 'victims', vic.round())

# 2 panzer ride 2.0: over the shoulder, with the rocket, swing out to the side, brake before the blast, up over the bodies ---
d = load('pz'); bsp = bspnav.BSP(d['map'])
R0, RV, RT = A(-993, -1482, -13), A(2319, -827, -429), 444250; TI = 445062
dd = unit(RV); right = unit(np.cross(dd, A(0, 0, 1))); rock = lambda t: R0 + RV * (min(max(t, RT), TI) - RT) / 1000
impP = rock(TI); vv_ = [epos(d, k[1], 445000)[0] for k in d['kills'] if any(str(k[1]) in s[2] for s in d['snaps'])]; vic = np.mean(vv_, axis=0) if vv_ else impP; print('   victims seen', len(vv_))
def pz(t, side=70, sgn=1, sh=1):
    o, vh, _ = pspos(d, min(t, RT)); eye = o + A(0, 0, vh)
    pA = eye - dd * 62 + right * 22 * sh + A(0, 0, 12); lA = eye + dd * 900
    u = (t - RT) / (TI - RT)
    if t <= RT: return look(pA, lA)
    sw = math.sin(math.pi * min(1.0, u / 0.9)) ** 2
    pB = rock(t) - dd * (95 - 25 * sw) + right * sgn * side * sw + A(0, 0, 16 + 10 * sw); lB = rock(t) + dd * (70 + 500 * sm((u - 0.55) / 0.4))
    stop = impP - dd * 250 + right * sgn * 40 + A(0, 0, 60)
    kb = sm((u - 0.72) / 0.28)
    p = pB + kb * (stop - pB); l = lB + kb * (vic - lB)
    ka = sm((t - RT) / 140); p = pA + ka * (p - pA); l = lA + ka * (l - lA)
    if t > TI: p = p + sm((t - TI) / 900) * (A(0, 0, 70) - dd * 40)
    return look(p, l)
best = None
for kw in (dict(side=70, sgn=1), dict(side=70, sgn=-1), dict(side=40, sgn=1), dict(side=40, sgn=-1), dict(side=0)):
    for sh in (1, -1, 0):
        b_ = save('pz2', d, 443650, 445950, 480, lambda t: pz(t, sh=sh, **kw), bsp)
        if best is None or b_ < best[0]: best = (b_, kw, sh)
        if b_ == 0: break
    if best[0] == 0: break
save('pz2', d, 443650, 445950, 480, lambda t: pz(t, sh=best[2], **best[1]), bsp); print('   pz2 uses', best, 'impact', impP.round(), 'victims', vic.round())

# 3 bullet time: the world almost stands still at the kill, the camera swings round the victim toward the shooter ----------
d = load('f17'); bsp = bspnav.BSP(d['map']); KT = 3488675; vnum = [k[1] for k in d['kills'] if k[0] == KT][0]
V, _ = epos(d, vnum, KT); o, vh, _ = pspos(d, KT); S = o + A(0, 0, vh); a0 = math.atan2(S[1] - V[1], S[0] - V[0]); print('   bullet: victim', V.round(), 'shooter', S.round(), 'dist', round(float(np.linalg.norm(S - V))))
T0, T1 = KT - 90, KT + 230
def orbit(t, r, sg, arc):
    k = sm((t - T0) / (T1 - T0)); a = a0 + sg * math.radians(25 + arc * k)
    return look(V + A(math.cos(a) * r, math.sin(a) * r, 26 + 14 * k), V + A(0, 0, 14))
done = False
for arc in (150, 110, 80):
    for r in (125, 100, 80, 60):
        for sg in (1, -1):
            if not done and save('bullet', d, T0, T1, 960, lambda t: orbit(t, r, sg, arc), bsp) == 0: done = True; print('   bullet uses r', r, 'dir', sg, 'arc', arc)
# 5 victim POV: through the eyes of the man he is about to kill ---------------------------------------------------------
d = load('f12'); bsp = bspnav.BSP(d['map']); KT = 2218975; vnum = [k[1] for k in d['kills'] if k[0] == KT][0]
def vpov(t):
    p, (pi, ya) = epos(d, vnum, t); f = A(math.cos(math.radians(ya)), math.sin(math.radians(ya)), 0)
    q = p + A(0, 0, 41) + f * 27   # in front of the face: the head model is not in the lens
    return [float(q[0]), float(q[1]), float(q[2]), float(pi), float(ya)]
save('vpov', d, KT - 1500, KT + 60, 240, vpov, bsp)
o, vh, _ = pspos(d, KT); print('   vpov victim at', epos(d, vnum, KT)[0].round(), 'shooter', o.round(), 'angles', [round(x) for x in epos(d, vnum, KT - 400)[1]])

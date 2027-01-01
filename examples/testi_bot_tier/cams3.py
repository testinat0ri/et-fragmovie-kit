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


jobs = json.load(open(F + '/clips/_jobs3.json')); done = {}
# bullet time orbits ----------------------------------------------------------------------------------------------------------
for j in jobs['bul']:
    KT = j['kt']; d = load('b%d' % KT); bsp = bspnav.BSP(d['map']); vnum = d['kills'][0][1]
    if not any(str(vnum) in s[2] for s in d['snaps']): print('bullet', KT, 'victim not in the demo data'); continue
    V, _ = epos(d, vnum, KT); o, vh, _ = pspos(d, KT); S = o + A(0, 0, vh); a0 = math.atan2(S[1] - V[1], S[0] - V[0]); T0, T1 = KT - 90, KT + 230; ok = None
    for arc in (150, 110, 80):
        for r in (125, 100, 80, 60):
            for sg in (1, -1):
                def orbit(t, r=r, sg=sg, arc=arc):
                    k = sm((t - T0) / (T1 - T0)); a = a0 + sg * math.radians(25 + arc * k)
                    return look(V + A(math.cos(a) * r, math.sin(a) * r, 26 + 14 * k), V + A(0, 0, 14))
                if ok is None and all(bsp.free(orbit(T0 + f * 1000 / 96)[:3]) for f in range(31)): ok = (arc, r, sg); save('b%d' % KT, d, T0, T1, 960, orbit, bsp)
    print('bullet', KT, j['id'], d['map'], 'uses', ok); done['b%d' % KT] = bool(ok)
# victim POV ------------------------------------------------------------------------------------------------------------------
for j in jobs['vp']:
    KT = j['kt']; d = load('v%d' % KT); bsp = bspnav.BSP(d['map']); vnum = d['kills'][0][1]
    def vpov(t):
        p, (pi, ya) = epos(d, vnum, t); f = A(math.cos(math.radians(ya)), math.sin(math.radians(ya)), 0); q = p + A(0, 0, 41) + f * 27
        return [float(q[0]), float(q[1]), float(q[2]), float(pi), float(ya)]
    bad = save('v%d' % KT, d, KT - 1500, KT - 30, 240, vpov, bsp); done['v%d' % KT] = bad < 12; print('vpov', KT, j['id'], 'in wall', bad)
# bomb cam 2 (operation) ------------------------------------------------------------------------------------------------------
d = load('air2'); bsp = bspnav.BSP(d['map']); ix = d['ix']; K1 = d['kills'][0][0]
bombs = {}
for t, ps, en in d['snaps']:
    for n, e in en.items():
        if e[ix['eType']] == 3 and e[ix['pos.trDelta[2]']] < -500 and K1 - 2500 < e[ix['pos.trTime']] < K1 + 200:
            bombs.setdefault((n, e[ix['pos.trTime']]), dict(b=A(*[e[ix['pos.trBase[%d]' % i]] for i in range(3)]), v=A(*[e[ix['pos.trDelta[%d]' % i]] for i in range(3)]), t0=e[ix['pos.trTime']]))['last'] = t
vv_ = [epos(d, k[1], K1 - 200)[0] for k in d['kills'] if any(str(k[1]) in s[2] for s in d['snaps'])]
print('bomb2: bombs', len(bombs), 'victims seen', len(vv_))
ok2 = False
if bombs and vv_:
    vic = np.mean(vv_, axis=0)
    for B in sorted(bombs.values(), key=lambda B: np.linalg.norm((B['b'] - vic)[:2])):
        IMP = B['last'] + 25; imp = B['b'] + B['v'] * (IMP - B['t0']) / 1000; ev = unit((vic - imp) * A(1, 1, 0))
        if abs(IMP - K1) > 400 or ok2: continue
        for zfl in (270, 340, 420, 520):
            for off in (25, -25, 60, -60, 8):
                def cam(t, B=B, IMP=IMP, imp=imp, ev=ev, zfl=zfl, off=off):
                    b = B['b'] + B['v'] * (min(max(t, B['t0']), IMP) - B['t0']) / 1000; p = b - ev * off + A(0, 0, 120); p[2] = min(max(p[2], imp[2] + zfl), B['b'][2] - 75)
                    p = p + sm((t - IMP) / 1100) * A(0, 0, 140); return look(p, b + (vic - b) * sm((t - IMP + 200) / 700))
                T0, T1 = B['t0'] - 250, d['kills'][-1][0] + 900
                if not ok2 and all(bsp.free(cam(T0 + f * 20)[:3]) for f in range(int((T1 - T0) / 20))):
                    ok2 = True; save('bomb2', d, T0, T1, 480, cam, bsp); json.dump(dict(T0=T0, T1=T1, IMP=IMP), open(F + '/clips/_bomb2.json', 'w')); print('bomb2 uses', zfl, off, 'impact', imp.round(), IMP, 'kills', [k[0] for k in d['kills']])
done['bomb2'] = ok2; json.dump(done, open(F + '/clips/_done3.json', 'w')); print(done)

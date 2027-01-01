# flycams.py: Requiem-style cams (Testi 01-01: more and better cams, camera roll, wide lens, cams that fly into and out of his view)
#   in     the camera races along his own past path (free of walls by definition), banks in the turns and lands in his eyes at T
#   out    the camera leaves his eyes at T and falls back along the path he came by, looking at him
#   ground low camera next to a blast, side-on, slow push-in
# usage: py -3.12 -P flycams.py jobs.json   jobs: [{mode, name, tag, t0, T}]  ->  clips\_cp_<name>.json (record with the kit's record.py path)
import json, math, os, sys, glob
import numpy as np
F = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, F); sys.path.insert(0, os.path.join(F, '..', '_aimtools'))
import bspnav
import demoparse as dp
CL = os.path.join(F, 'clips'); DEM = os.path.join(F, '..', 'legacy', 'demos')
CACHE = [json.load(open(f, encoding='utf-8')) for f in glob.glob(F + '/cache/*.json')]
sm = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1.0, max(0.0, x)))

def dump(tag, a, b):
    d = next(x for x in CACHE if tag in x.get('path', '')); p = os.path.join(DEM, tag[:7], os.path.basename(d['path'].replace('\\', '/'))); S = []
    def cb(t, ps, ents, cs, me):
        if a <= t <= b: S.append((t, [ps['origin[0]'], ps['origin[1]'], ps['origin[2]'] + ps['viewheight']], [ps['viewangles[0]'], ps['viewangles[1]']], dict(ents)))
        if t > b: raise StopIteration
    try: dp.parse(p, cb)
    except StopIteration: pass
    return d, S

def track(S):
    t = np.array([s[0] for s in S], float); P = np.array([s[1] for s in S]); A = np.array([s[2] for s in S]); A[:, 1] = np.degrees(np.unwrap(np.radians(A[:, 1])))
    at = lambda arr, x: np.array([np.interp(x, t, arr[:, i]) for i in range(arr.shape[1])])
    avg = lambda arr, x, w: np.mean([at(arr, x + o) for o in np.linspace(-w, w, 9)], axis=0)
    return t, P, A, at, avg

def look(frm, to):
    dv = np.asarray(to) - np.asarray(frm); return np.array([-math.degrees(math.atan2(dv[2], math.hypot(dv[0], dv[1]))), math.degrees(math.atan2(dv[1], dv[0]))])

def bank(fr, fps, gain, cap, fade):
    yaw = np.degrees(np.unwrap(np.radians([x[4] for x in fr]))); k = 81; rate = np.convolve(np.pad(np.gradient(yaw) * fps, k // 2, mode='edge'), np.ones(k) / k, mode='valid'); n = len(fr)
    for i, x in enumerate(fr): x[5] = float(np.clip(-rate[i] * gain, -cap, cap) * fade(i / (n - 1)))

def fly_in(j, b):
    dur, fps, LAG = j.get('dur', 1800), 240, 1300.0; T = j['T']; d, S = dump(j['tag'], T - dur - LAG - 600, T + 300); t, P, A, at, avg = track(S)
    if t[0] > T - dur - LAG + 200: return None, 'demo starts too late'
    trav = float(np.linalg.norm(at(P, T) - at(P, T - dur - LAG)))
    if trav < 180: return None, 'he barely moves (%d units)' % trav
    n = round(dur / 1000 * fps); fr = []; bad = 0
    for f in range(n):
        s = f / (n - 1); tt = T - dur + s * dur; lag = LAG * (1 - sm(s)); w = 220 * (1 - sm(s)) + 15
        cp = avg(P, tt - lag, w); cp[2] = avg(P, tt - lag, w + 160)[2] + 20 * (1 - sm(s))       # height smoothed harder: stairs made the proof cam jerky
        if not b.free(tuple(cp)): cp = avg(P, tt - lag, 15); bad += not b.free(tuple(cp))
        me = avg(P, tt, 90 * (1 - s) + 10); pa = avg(A, tt, 40 * (1 - s) + 5); lk = look(cp, me) if np.linalg.norm(me - cp) > 24 else pa.copy()
        lk[1] += 360 * round((pa[1] - lk[1]) / 360); ww = sm((s - 0.55) / 0.45); ang = lk * (1 - ww) + pa * ww
        fr.append([float(cp[0]), float(cp[1]), float(cp[2]), float(ang[0]), float(ang[1]), 0.0, 100 + 16 * (1 - sm((s - 0.25) / 0.75))])
    bank(fr, fps, 0.07, 16, lambda s: 1 - sm((s - 0.75) / 0.25))
    return dict(T0=T - dur, T1=T, fps=fps, frames=fr), 'travel %d, in wall %d' % (trav, bad)

def fly_out(j, b):
    dur, fps, LAG = j.get('dur', 1500), 240, 1200.0; T = j['T']; d, S = dump(j['tag'], T - LAG - 800, T + dur + 300); t, P, A, at, avg = track(S)
    if t[-1] < T + dur: return None, 'demo ends too early'
    n = round(dur / 1000 * fps); fr = []; bad = 0
    for f in range(n):
        s = f / (n - 1); tt = T + s * dur; lag = 140 + LAG * sm(s); cp = avg(P, tt - lag, 60 + 160 * sm(s)); me = at(P, tt)
        cp[2] += 14 + 34 * sm(s); dist = float(np.linalg.norm(cp[:2] - me[:2]))
        if dist < 46: cp[2] += (46 - dist) * 0.8                                              # he stands still: rise above his head instead of sitting in it
        if not b.free(tuple(cp)): cp = avg(P, tt - lag, 15); cp[2] += 6; bad += not b.free(tuple(cp))
        pa = at(A, tt); lk = look(cp, me + np.array([0, 0, -8])); lk[1] += 360 * round((pa[1] - lk[1]) / 360); ww = sm(s / 0.45); ang = pa * (1 - ww) + lk * ww
        fr.append([float(cp[0]), float(cp[1]), float(cp[2]), float(ang[0]), float(ang[1]), float(11 * sm(s)), 100 + 14 * sm(s)])
    return dict(T0=T, T1=T + dur, fps=fps, frames=fr), 'in wall %d' % bad

def ground(j, b):
    fps = 480; T = j['T']; d, S = dump(j['tag'], T - 700, T + 1000); pov = d['pov']; ix = {n: i for i, n in enumerate(dp.KEEP_ES)}
    ks = [k for k in d['kills'] if k['attacker'] == pov and k['target'] != pov and abs(k['serverTimeMs'] - T) < 1500]; s0 = min(S, key=lambda s: abs(s[0] - (T - 250)))
    V = [[s0[3][k['target']][ix['pos.trBase[%d]' % i]] for i in range(3)] for k in ks if k['target'] in s0[3]]
    if not V: return None, 'no victim positions'
    print('   victims', [[round(c) for c in v] for v in V], 'free at victim', [b.free(tuple(v)) for v in V]); C = np.mean(V, axis=0); floor = min(v[2] for v in V) - 24; me = np.array(s0[1]); to = math.atan2(C[1] - me[1], C[0] - me[0]); best = None
    for r in (170, 210, 250, 130):
        for off in (90, -90, 60, -60, 120, -120, 35, -35, 150, -150):
            a = to + math.radians(off + 180)
            for h in (14, 24, 38):
              cp = np.array([C[0] + r * math.cos(a), C[1] + r * math.sin(a), floor + h]); tgt = C + np.array([0, 0, 10])
              if all(b.free(tuple(cp + (tgt - cp) * q)) for q in np.linspace(0, 0.9, 14)): best = (cp, tgt, off, r); break
            if best: break
        if best: break
    if not best: return None, 'no free spot near the blast'
    cp0, tgt, off, r = best; n = round(1.6 * fps); fr = []
    for f in range(n):
        s = f / (n - 1); cp = cp0 + (tgt - cp0) * 0.22 * sm(s); lk = look(cp, tgt)
        fr.append([float(cp[0]), float(cp[1]), float(cp[2]), float(lk[0]), float(lk[1]), float(-7 + 5 * s), 96.0])
    return dict(T0=T - 650, T1=T - 650 + 1600, fps=fps, frames=fr), 'victims %d, side %d deg, %d units away' % (len(V), off, r)

if __name__ == '__main__':
    bsps = {}
    for j in json.load(open(sys.argv[1])):
        d = next(x for x in CACHE if j['tag'] in x.get('path', '')); mp = d['map']; b = bsps.get(mp) or bsps.setdefault(mp, bspnav.BSP(mp))
        try: res, msg = dict(**{'in': fly_in, 'out': fly_out, 'ground': ground})[j['mode']](j, b)
        except Exception as e: res, msg = None, 'ERR ' + repr(e)[:120]
        if res: json.dump(dict(res, name=j['name'], demo=j['tag'][:7] + '/' + j['tag']), open(os.path.join(CL, '_cp_%s.json' % j['name']), 'w'))
        print('%-7s %-16s %-18s %s' % (j['mode'], j['name'], mp, ('ok: ' if res else 'SKIP: ') + msg), flush=True)

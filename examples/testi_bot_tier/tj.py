# trickjump scan: stretches where the POV player moves fast (strafe/trick jumps), flagged when he carries an objective
import sys, json, os, glob, math
sys.path.insert(0, r'C:\Users\you\Documents\ETLegacy\_aimtools')
import demoparse as dp
from multiprocessing import Pool
D = r'C:\Users\you\Documents\ETLegacy\legacy\demos'; OUT = r'C:\Users\you\Documents\ETLegacy\_fragmovie\clips\_tj.jsonl'
def one(p):
    runs = []; cur = None; st = {'n': 0}
    def cb(t, ps, ents, cs, me):
        st['n'] += 1
        if st['n'] == 1: st['map'] = (cs.get(0, '').split('\\mapname\\') + [''])[1].split('\\')[0] if isinstance(cs.get(0, ''), str) and '\\mapname\\' in cs.get(0, '') else ''
        v = math.hypot(ps.get('velocity[0]', 0), ps.get('velocity[1]', 0)); flag = bool(ps.get('powerups[5]', 0) or ps.get('powerups[6]', 0)); alive = ps.get('health', 1) > 0 and ps.get('pm_type', 0) == 0
        nonlocal cur
        if v >= 470 and alive:
            if cur is None: cur = dict(a=t, b=t, vs=0.0, n=0, mx=0.0, fl=0, air=0, z0=ps.get('origin[2]', 0), zmin=1e9, zmax=-1e9)
            cur['b'] = t; cur['vs'] += v; cur['n'] += 1; cur['mx'] = max(cur['mx'], v); cur['fl'] += flag; cur['air'] += ps.get('groundEntityNum', 0) == 1023
            z = ps.get('origin[2]', 0); cur['zmin'] = min(cur['zmin'], z); cur['zmax'] = max(cur['zmax'], z)
        elif cur is not None:
            if t - cur['b'] > 350:
                if cur['b'] - cur['a'] >= 1800: runs.append(cur)
                cur = None
    try: dp.parse(p, cb)
    except Exception as e: return p, 'ERR ' + str(e)[:80], []
    return p, st.get('map', ''), [dict(a=r['a'], b=r['b'], avg=round(r['vs'] / r['n']), mx=round(r['mx']), flag=round(r['fl'] / r['n'], 2), air=round(r['air'] / r['n'], 2), dz=round(r['zmax'] - r['zmin'])) for r in runs]
if __name__ == '__main__':
    if sys.argv[1] == 'keys':
        def cb(t, ps, ents, cs, me): print(sorted(k for k in ps if not k.startswith(('ammo', 'holdable', 'weapons', 'ammoclip')))); raise StopIteration
        try: dp.parse(sys.argv[2], cb)
        except StopIteration: pass
        sys.exit()
    fs = sorted(glob.glob(D + r'\20*\*.dm_84')); done = set()
    if os.path.exists(OUT): done = {json.loads(l)['p'] for l in open(OUT, encoding='utf-8')}
    fs = [f for f in fs if f not in done]; print(len(fs), 'demos', flush=True)
    with Pool(int(sys.argv[1])) as po, open(OUT, 'a', encoding='utf-8') as o:
        for i, (p, mp, runs) in enumerate(po.imap_unordered(one, fs)):
            o.write(json.dumps(dict(p=p, map=mp, runs=runs)) + '\n'); o.flush()
            if i % 50 == 0: print(i, flush=True)
    print('DONE', flush=True)

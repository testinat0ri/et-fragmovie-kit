"""trickjumps.py: find stretches where you move fast (strafe and trick jumps), for intro runs and bridges between frags.
usage: py trickjumps.py [workers]    scans every demo once (resumable) -> <work>/trickjumps.jsonl, then prints the best runs
A run = 1.8 s or longer at 470+ units/s while alive. flag = share of the run carrying the objective, air = share in the air, dz = height covered."""
import sys, json, os, math
from multiprocessing import Pool
from config import DEMOS, WORK
import demoparse as dp
OUT = os.path.join(WORK, 'trickjumps.jsonl')

def one(p):
    runs = []; st = {'cur': None, 'map': None}
    def cb(t, ps, ents, cs, me):
        if st['map'] is None: st['map'] = (str(cs.get(0, '')).split('\\mapname\\') + [''])[1].split('\\')[0]
        v = math.hypot(ps.get('velocity[0]', 0), ps.get('velocity[1]', 0)); cur = st['cur']
        if v >= 470 and ps.get('health', 1) > 0 and ps.get('pm_type', 0) == 0:
            if cur is None: cur = st['cur'] = dict(a=t, b=t, vs=0.0, n=0, mx=0.0, fl=0, air=0, zmin=1e9, zmax=-1e9)
            z = ps.get('origin[2]', 0); cur.update(b=t, vs=cur['vs'] + v, n=cur['n'] + 1, mx=max(cur['mx'], v), zmin=min(cur['zmin'], z), zmax=max(cur['zmax'], z))
            cur['fl'] += bool(ps.get('powerups[5]', 0) or ps.get('powerups[6]', 0)); cur['air'] += ps.get('groundEntityNum', 0) == 1023
        elif cur is not None and t - cur['b'] > 350:
            if cur['b'] - cur['a'] >= 1800: runs.append(cur)
            st['cur'] = None
    try: dp.parse(p, cb)
    except Exception as e: return p, 'ERR ' + str(e)[:80], []
    return p, st['map'] or '', [dict(a=r['a'], b=r['b'], avg=round(r['vs'] / r['n']), mx=round(r['mx']), flag=round(r['fl'] / r['n'], 2), air=round(r['air'] / r['n'], 2), dz=round(r['zmax'] - r['zmin'])) for r in runs]

if __name__ == '__main__':
    fs = sorted(os.path.join(d, f) for root in DEMOS for d, _, names in os.walk(root) for f in names if f.lower().endswith('.dm_84'))
    done = {json.loads(l)['p'] for l in open(OUT, encoding='utf-8')} if os.path.exists(OUT) else set()
    fs = [f for f in fs if f not in done][:int(sys.argv[2]) if len(sys.argv) > 2 else None]; print(len(fs), 'demos to scan', flush=True)
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else 4) as po, open(OUT, 'a', encoding='utf-8') as o:
        for p, mp, runs in po.imap_unordered(one, fs): o.write(json.dumps(dict(p=p, map=mp, runs=runs)) + '\n'); o.flush()
    rows = [dict(r, p=j['p'], map=j['map']) for j in map(json.loads, open(OUT, encoding='utf-8')) for r in j['runs']]
    for r in sorted(rows, key=lambda r: -(r['b'] - r['a']) * r['avg'])[:30]:
        print('%5.1fs avg %d max %d air %.2f dz %4d %s  %-16s %s @ %d' % ((r['b'] - r['a']) / 1000, r['avg'], r['mx'], r['air'], r['dz'], 'OBJ' if r['flag'] > 0.5 else '   ', r['map'], os.path.basename(r['p']), r['a']))
    print(len(rows), 'runs in', OUT)

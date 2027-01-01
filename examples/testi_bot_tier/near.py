# near.py: for every kill in the cut: distance to the victim, whether he faces me, so cams (victim POV, bullet time) go where they work
import sys, json, glob, os, math
sys.path.insert(0, r'C:\Users\you\Documents\ETLegacy\_aimtools')
import demoparse as dp
from multiprocessing import Pool
F = r'C:\Users\you\Documents\ETLegacy\_fragmovie'
def one(m):
    C = [json.load(open(f, encoding='utf-8')) for f in glob.glob(F + '/cache/*.json')]
    d = next(x for x in C if m['tag'] in x.get('path', '')); pov = d['pov']
    p = os.path.join(r'C:\Users\you\Documents\ETLegacy\legacy\demos', m['tag'][:7], os.path.basename(d['path'].replace('\\', '/')))
    ks = [k for k in d['kills'] if k['attacker'] == pov and k['target'] != pov and not k['teamKill'] and m['t0'] - 50 <= k['serverTimeMs'] <= m['t1'] + 50]
    hs = {h['t'] for h in d.get('hs', [])}; ix = {n: i for i, n in enumerate(dp.KEEP_ES)}; res = {}
    def cb(t, ps, ents, cs, me):
        for k in ks:
            kt = k['serverTimeMs']
            if kt - 450 <= t <= kt - 250 and k['target'] in ents and kt not in res:
                e = ents[k['target']]; v = [e[ix['pos.trBase[%d]' % i]] for i in range(3)]; o = [ps['origin[%d]' % i] for i in range(3)]
                dist = math.dist(v, o); yaw = e[ix['apos.trBase[1]']]; to = math.degrees(math.atan2(o[1] - v[1], o[0] - v[0])); off = abs((to - yaw + 180) % 360 - 180)
                res[kt] = dict(id=m['id'], t0=m['t0'], tag=m['tag'], kt=kt, vic=k['target'], name=k['targetName'], w=k['weaponName'], hs=kt in hs, dist=round(dist), face=round(off), map=d.get('map'), last=kt == ks[-1]['serverTimeMs'], n=len(ks), demo=p)
        if t > m['t1'] + 300: raise StopIteration
    try: dp.parse(p, cb)
    except StopIteration: pass
    except Exception as e: return [dict(id=m['id'], err=str(e)[:80])]
    return list(res.values())
if __name__ == '__main__':
    man = json.load(open(F + '/clips/_rawman.json', encoding='utf-8'))
    with Pool(6) as po: out = [x for r in po.map(one, man) for x in r]
    json.dump(out, open(F + '/clips/_near.json', 'w'))
    ok = [x for x in out if 'kt' in x]; print(len(ok), 'kills, errors', [x for x in out if 'err' in x][:5])
    print('VPOV (close, facing me):'); [print('  ', x['id'], x['kt'], x['name'], x['w'], 'dist', x['dist'], 'face', x['face'], x['map']) for x in sorted(ok, key=lambda x: x['dist']) if x['dist'] < 520 and x['face'] < 45][:14]
    print('BULLET (last kill of 3+, bullets):'); [print('  ', x['id'], x['kt'], x['name'], x['w'], 'hs' if x['hs'] else '', 'dist', x['dist'], x['map']) for x in ok if x['last'] and x['n'] >= 3 and x['w'] in ('MP40', 'Thompson', 'Sten', 'Luger', 'Colt', 'Kar98', 'Carbine', 'Silenced Colt')]

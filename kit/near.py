"""near.py: for every kill in the cut: how far away the victim was and whether he faced you. Tells where a special cam works.
usage: py near.py [cut.json]   (frags need id, demo, t0, t1)  ->  <work>/near.json + two shortlists
  through the victim's eyes: close (under 520 units) and looking at you (under 45 degrees off)
  bullet time orbit: the last kill of a 3+ frag made with bullets"""
import sys, json, os, math
from multiprocessing import Pool
from config import WORK
import demoparse as dp
import killfeed as kf
BULLET = ('MP40', 'Thompson', 'Sten', 'Luger', 'Colt', 'Kar98', 'Carbine', 'Silenced Colt')

def one(m):
    d = kf.entry(m['demo']); pov = d['pov']
    ks = [k for k in d['kills'] if k['attacker'] == pov and k['target'] != pov and not k.get('teamKill') and m['t0'] - 50 <= k['serverTimeMs'] <= m['t1'] + 50]
    hs = {h['t'] for h in d.get('hs', [])}; ix = {n: i for i, n in enumerate(dp.KEEP_ES)}; res = {}
    def cb(t, ps, ents, cs, me):
        for k in ks:
            kt = k['serverTimeMs']
            if kt - 450 <= t <= kt - 250 and k['target'] in ents and kt not in res:
                e = ents[k['target']]; v = [e[ix['pos.trBase[%d]' % i]] for i in range(3)]; o = [ps['origin[%d]' % i] for i in range(3)]
                to = math.degrees(math.atan2(o[1] - v[1], o[0] - v[0])); off = abs((to - e[ix['apos.trBase[1]']] + 180) % 360 - 180)
                res[kt] = dict(id=m['id'], t0=m['t0'], kt=kt, vic=k['target'], name=k['targetName'], w=k['weaponName'], hs=kt in hs, dist=round(math.dist(v, o)), face=round(off), map=d.get('map'), last=kt == ks[-1]['serverTimeMs'], n=len(ks), demo=m['demo'])
        if t > m['t1'] + 300: raise StopIteration
    try: dp.parse(m['demo'], cb)
    except StopIteration: pass
    except Exception as e: return [dict(id=m['id'], err=str(e)[:80])]
    return list(res.values())

if __name__ == '__main__':
    cut = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(WORK, 'cut.json'), encoding='utf-8'))
    with Pool(4) as po: out = [x for r in po.map(one, cut) for x in r]
    json.dump(out, open(os.path.join(WORK, 'near.json'), 'w')); ok = [x for x in out if 'kt' in x]; print(len(ok), 'kills, errors:', [x for x in out if 'err' in x][:5])
    print('through the victim\'s eyes (close, facing you):')
    for x in sorted(ok, key=lambda x: x['dist']):
        if x['dist'] < 520 and x['face'] < 45: print('  ', x['id'], x['kt'], x['name'], x['w'], 'dist', x['dist'], 'off', x['face'], x['map'])
    print('bullet time (last kill of a 3+ frag, bullets):')
    for x in ok:
        if x['last'] and x['n'] >= 3 and x['w'] in BULLET: print('  ', x['id'], x['kt'], x['name'], x['w'], 'hs' if x['hs'] else '', 'dist', x['dist'], x['map'])

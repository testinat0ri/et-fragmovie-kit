"""find.py: frag candidates from the scan cache: runs of your own kills with at most --gap seconds between two kills.
usage: py find.py [--min-kills 3] [--gap 5] [--min-hs 0] [--weapons "luger|colt"] [--private-only]   ->  <work>/candidates.json + a table
       py find.py --selftest"""
import argparse, glob, json, os, re

def groups(kills, gap_ms):
    out = []
    for k in sorted(kills, key=lambda k: k['serverTimeMs']):
        if out and k['serverTimeMs'] - out[-1][-1]['serverTimeMs'] <= gap_ms: out[-1].append(k)
        else: out.append([k])
    return out

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--min-kills', type=int, default=3); ap.add_argument('--gap', type=float, default=5); ap.add_argument('--min-hs', type=int, default=0)
    ap.add_argument('--weapons', default=''); ap.add_argument('--private-only', action='store_true', help='password servers only (matches, gathers): no public server frags'); ap.add_argument('--selftest', action='store_true'); a = ap.parse_args()
    if a.selftest:
        g = groups([{'serverTimeMs': t} for t in (9000, 1000, 2000, 20000)], 5000)
        assert [[k['serverTimeMs'] for k in x] for x in g] == [[1000, 2000], [9000], [20000]], g
        raise SystemExit('ok')
    from config import WORK
    rows = []
    for f in glob.glob(os.path.join(WORK, 'cache', '*.json')):
        d = json.load(open(f, encoding='utf-8'))
        if 'error' in d or (a.private_only and (d.get('si') or {}).get('g_needpass') != '1'): continue
        pov = d['pov']; mine = [k for k in d['kills'] if k['attacker'] == pov and k['target'] != pov and not k.get('teamKill') and not k.get('suicide')]
        for g in groups(mine, a.gap * 1000):
            t0, t1 = g[0]['serverTimeMs'], g[-1]['serverTimeMs']; hs = sum(1 for h in d.get('hs', []) if t0 - a.gap * 1000 <= h['t'] <= t1)
            w = ', '.join(dict.fromkeys(k['weaponName'] for k in g))
            if len(g) >= a.min_kills and hs >= a.min_hs and re.search(a.weapons, w, re.I):
                rows.append(dict(demo=d['path'], map=d.get('map'), t0=t0, t1=t1, kills=len(g), hs=hs, span=(t1 - t0) / 1000, weapons=w, victims=', '.join(k['targetName'] for k in g)))
    rows.sort(key=lambda r: (-r['kills'], -r['hs'], r['span']))
    for i, r in enumerate(rows, 1): r['id'] = 'F%03d' % i
    json.dump(rows, open(os.path.join(WORK, 'candidates.json'), 'w', encoding='utf-8'), indent=1)
    for r in rows: print('%s  %dk/%dhs  %4.1fs  %-28s %-16s %s  | %s' % (r['id'], r['kills'], r['hs'], r['span'], r['weapons'][:28], r['map'], os.path.basename(r['demo'])[:10], r['victims'][:70]))
    print(len(rows), 'candidates')

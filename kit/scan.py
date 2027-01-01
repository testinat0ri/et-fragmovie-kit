# scan.py: run etl-frag-cli --json on every demo, keep a compact per-demo cache (resumable).
import json, os, sys, subprocess, hashlib, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gs
from concurrent.futures import ThreadPoolExecutor
from config import C, DEMOS as ROOTS, WORK
CLI = C['frag_cli']   # ETL Frag Finder command line tool
OUT = os.path.join(WORK, 'cache')
os.makedirs(OUT, exist_ok=True)

def key(p):
    return hashlib.md5(p.lower().encode()).hexdigest()[:16]

def one(p):
    dst = os.path.join(OUT, key(p) + '.json')
    if os.path.exists(dst):
        return 'cached'
    fd, tmp = tempfile.mkstemp(suffix='.json'); os.close(fd)
    try:
        with open(tmp, 'wb') as f:
            r = subprocess.run([CLI, p, '--json'], stdout=f, stderr=subprocess.PIPE, timeout=300)
        d = json.load(open(tmp, encoding='utf-8', errors='replace'))
    except Exception as e:
        json.dump({'path': p, 'error': str(e)[:300]}, open(dst, 'w')); return 'error'
    finally:
        try: os.remove(tmp)
        except OSError: pass
    pov = d.get('povClientNum')
    keep = lambda e: e.get('phase') not in ('Warmup', 'WarmupCountdown', 'Intermission')
    kills = [k for k in d.get('kills', []) if keep(k) and (k['attacker'] == pov or k['target'] == pov)]
    hs = [h for h in d.get('headshotHits', []) if keep(h) and h['attacker'] == pov]
    try:
        cs = gs.gamestate(p); si = gs.info(cs.get(0, ''))
        si = {k: si.get(k) for k in ('sv_hostname', 'g_needpass', 'sv_maxclients', 'g_gametype', 'mod_version', 'omnibot_playing', 'sv_privateClients', 'timelimit')}
    except Exception as e:
        si = {'err': str(e)[:200]}
    out = {'si': si, 'path': p, 'size': os.path.getsize(p), 'map': d.get('map'), 'mod': d.get('modVersion'),
           'pov': pov, 'povName': d.get('povName'), 'first': d.get('firstServerTimeMs'), 'last': d.get('lastServerTimeMs'),
           'players': [{'c': x['clientNum'], 'n': x.get('cleanName') or x.get('name'), 't': x.get('team')} for x in d.get('players', [])],
           'nKillsAll': len(d.get('kills', [])),
           'kills': [{k2: k[k2] for k2 in ('serverTimeMs', 'demoTimeMs', 'attacker', 'attackerName', 'target', 'targetName', 'weaponName', 'teamKill', 'suicide', 'headshotKill', 'matchRemainingMs')} for k in kills],
           'hs': [{'t': h['serverTimeMs'], 'd': h['demoTimeMs'], 'target': h['target'], 'w': h['weaponName']} for h in hs]}
    json.dump(out, open(dst, 'w', encoding='utf-8'))
    return 'ok'

if __name__ == '__main__':
    demos = [os.path.join(dp, f) for root in ROOTS for dp, _, fs in os.walk(root) for f in fs if f.lower().endswith('.dm_84')]
    print(len(demos), 'demos', flush=True)
    t0 = time.time(); n = {'ok': 0, 'cached': 0, 'error': 0}
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 6) as ex:
        for i, res in enumerate(ex.map(one, demos), 1):
            n[res] += 1
            if i % 25 == 0: print(i, n, round(time.time() - t0), 's', flush=True)
    print('done', n, round(time.time() - t0), 's', flush=True)

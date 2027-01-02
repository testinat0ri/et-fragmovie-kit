"""gibhub.py: frags without demos of your own. gibhub.gg keeps a whole-match demo (.tv_84, every player in it) of recent gathers and cups,
and lists highlights per match. This tool finds a player's highlights, downloads the match demo and turns it into a normal demo from that player's view.
usage:
  py gibhub.py who <name>                          players matching a name (pick the player_id)
  py gibhub.py frags <name or player_id> [--since 2026-06-01] [--min-kills 3] [--min-hs 0] [--all]
                                                   -> <work>/candidates.json + a table, best first. --all keeps frags whose match has no demo
  py gibhub.py fetch [cut.json] [G001 G002 ...]    download + convert the frags of the cut -> demos in <et_home>/legacy/demos/gibhub, scan cache, cut.json updated
After fetch the frags are ordinary frags: record.py, killfeed.py, flycams.py and the rest work on them.
Needs UDT_converter (bin/UDT_converter.exe in this repo, built from github.com/Oksii/uberdemotools; or "udt" in fragmovie.json).
Limits: only matches gibhub kept a demo of (recent ones). A frag of somebody else is their play: ask before you publish a movie of it."""
import argparse, json, os, re, subprocess, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from config import C, ET, WORK, HERE
SITE = 'https://gibhub.gg'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
CACHE = os.path.join(WORK, 'cache_gibhub'); DEMOS = os.path.join(ET, 'legacy', 'demos', 'gibhub')
UDT = C.get('udt') or os.path.join(HERE, '..', 'bin', 'UDT_converter.exe')
clean = lambda s: re.sub(r'\^.', '', s or '').strip()

def get(path, keep=None):
    """json from the site; keep = file name in the cache (matches of the past do not change)"""
    f = os.path.join(CACHE, keep) if keep else None
    if f and os.path.exists(f): return json.load(open(f, encoding='utf-8'))
    for i in range(4):
        try:
            d = json.loads(urllib.request.urlopen(urllib.request.Request(SITE + path, headers={'User-Agent': UA, 'Accept': 'application/json'}), timeout=60).read().decode('utf-8'))
            if f: os.makedirs(CACHE, exist_ok=True); json.dump(d, open(f, 'w', encoding='utf-8'))
            return d
        except Exception as e: err = e; time.sleep(1.5 * (i + 1))
    raise SystemExit('gibhub: %s failed: %r' % (path, err))

def who(name):
    return get('/api/players/search?q=' + urllib.parse.quote(name)).get('data') or []

def score(kills, hs, span, weapons):
    """higher = better. Kills count most, headshots next, pistols get a bonus, a slow frag loses points."""
    return 10 * kills + 3 * hs + (6 if re.search('luger|colt|pistol', weapons, re.I) else 0) - min(span, 15)

def frag(h, m):
    """one highlight of kind 'run' -> candidate, or None"""
    ev = h.get('events') or []; ks = [e for e in ev if e['kind'] == 'kill']
    if not ks: return None
    rnd = next((r for r in m.get('rounds') or [] if r.get('round_index') == h['round_number'] - 1), None) or {}
    pl = {p['player_id']: p for p in (rnd.get('alpha') or []) + (rnd.get('beta') or [])}; me = pl.get(h['player_id']) or {}
    srv = lambda e: round((h.get('demo') or {}).get('seconds', 0) * 1000) + e['at_ms'] - h['at_ms']   # ms from the start of the match demo; fetch() turns it into server time
    dm = next((d for x in m.get('maps') or [] for d in x.get('demos') or [] if (h.get('demo') or {}).get('name', '#') in d['url']), None)
    w = ', '.join(dict.fromkeys(e.get('weapon') or '?' for e in ks)); hs = sum(e['kind'] == 'headshot' for e in ev); span = (srv(ks[-1]) - srv(ks[0])) / 1000
    return dict(map=h['map'], rel0=srv(ev[0]), rel1=srv(ks[-1]), kills=len(ks), hs=hs, span=span, weapons=w, rule=h.get('rule'), caption=h.get('caption'),
                victims=', '.join(clean((pl.get(e.get('victim_id')) or {}).get('player_name')) or '?' for e in ks), pov_name=clean(me.get('player_name')), slot=me.get('slot'),
                date=(m.get('start_time') or '')[:10], channel=m.get('channel_name'), match=m['match_id'], tv_url=dm and dm['url'], score=round(score(len(ks), hs, span, w), 1), demo='')

def frags(pid, since, min_kills, min_hs, every):
    pts = [p for p in get('/api/players/%s/timeline' % pid)['points'] if p['started_at'][:10] >= since]; print(len(pts), 'matches', flush=True)
    def one(p):
        mid = p['match_group_id']; hl = [h for h in get('/api/matches/%s/highlights' % mid, 'hl_%s.json' % mid).get('items') or [] if h.get('player_id') == pid and h['kind'] == 'run']
        return [f for f in (frag(h, get('/api/matches/' + mid, 'm_%s.json' % mid)) for h in hl) if f] if hl else []
    with ThreadPoolExecutor(4) as ex: rows = [f for r in ex.map(one, pts) for f in r]
    rows = [r for r in rows if r['kills'] >= min_kills and r['hs'] >= min_hs and (every or (r['tv_url'] and r['slot'] is not None))]
    rows.sort(key=lambda r: -r['score'])
    for i, r in enumerate(rows, 1): r['id'] = 'G%03d' % i
    return rows

def place(f, d):
    """d = scan cache entry of the converted demo. Sets t0, t1 in server time and checks the kills are really there."""
    t0, t1 = d['first'] + f['rel0'], d['first'] + f['rel1']
    ks = [k['serverTimeMs'] for k in d['kills'] if k['attacker'] == d['pov'] and k['target'] != d['pov'] and t0 - 1500 <= k['serverTimeMs'] <= t1 + 1500]
    f['t0'], f['t1'] = (min(t0, ks[0]), max(t1, ks[-1])) if ks else (t0, t1)
    return len(ks) == f['kills']

def fetch(f):
    """download the match demo once, convert it to the player's view once; returns the .dm_84 path"""
    os.makedirs(DEMOS, exist_ok=True); base = os.path.basename(urllib.parse.urlparse(f['tv_url']).path)[:-6]; out = os.path.join(DEMOS, '%s_cn%d.dm_84' % (base, f['slot']))
    if os.path.exists(out): return out
    tmp = os.path.join(CACHE, 'tv_%d' % f['slot']); os.makedirs(tmp, exist_ok=True); tv = os.path.join(tmp, base + '.tv_84')
    assert f['tv_url'].startswith('https://'), f['tv_url']
    with urllib.request.urlopen(urllib.request.Request(f['tv_url'], headers={'User-Agent': UA}), timeout=300) as r, open(tv, 'wb') as o:
        while True:
            b = r.read(1 << 20)
            if not b: break
            o.write(b)
    r = subprocess.run([UDT, '-q', '-p=84', '-cn=%d' % f['slot'], tv], capture_output=True, text=True); made = tv[:-6] + '.dm_84'
    assert os.path.exists(made) and os.path.getsize(made) > 10000, 'UDT_converter made no demo: ' + (r.stdout + r.stderr)[-300:]
    os.replace(made, out); os.remove(tv); return out

if __name__ == '__main__':
    _f = {'rel0': 1000, 'rel1': 3000, 'kills': 2}; assert place(_f, {'first': 50000, 'pov': 1, 'kills': [{'attacker': 1, 'target': 2, 'serverTimeMs': 51010}, {'attacker': 1, 'target': 3, 'serverTimeMs': 52990}, {'attacker': 2, 'target': 1, 'serverTimeMs': 52000}]}) and (_f['t0'], _f['t1']) == (51000, 53000)
    assert frag({'events': []}, {}) is None and score(4, 2, 3, 'MP 40') > score(3, 2, 3, 'MP 40') > score(3, 0, 3, 'MP 40') and score(3, 3, 2, 'Luger') > score(3, 3, 2, 'MP 40')
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    cmd = sys.argv[1]
    if cmd == 'who':
        for p in who(sys.argv[2]): print(p['player_id'], clean(p.get('nick')), '| discord', p.get('discord_nick'), '|', p.get('country'), '| maps', p.get('maps_played'))
    elif cmd == 'frags':
        ap = argparse.ArgumentParser(); ap.add_argument('name'); ap.add_argument('--since', default='2000-01-01'); ap.add_argument('--min-kills', type=int, default=3); ap.add_argument('--min-hs', type=int, default=0); ap.add_argument('--all', action='store_true')
        a = ap.parse_args(sys.argv[2:]); pid = a.name
        if not re.fullmatch(r'[0-9a-f-]{36}', pid):
            ps = who(a.name); exact = [p for p in ps if a.name.lower() in (clean(p.get('nick')).lower(), (p.get('discord_nick') or '').lower())]
            if len(exact) != 1: raise SystemExit('not one player for %r, use the player_id:\n' % a.name + '\n'.join('  %s %s (%s)' % (p['player_id'], clean(p.get('nick')), p.get('discord_nick')) for p in ps[:10]))
            pid = exact[0]['player_id']
        rows = frags(pid, a.since, a.min_kills, a.min_hs, a.all); json.dump(rows, open(os.path.join(WORK, 'candidates.json'), 'w', encoding='utf-8'), indent=1)
        for r in rows: print('%s %5.1f  %dk/%dhs %4.1fs  %-22s %-15s %s %-5s| %s' % (r['id'], r['score'], r['kills'], r['hs'], r['span'], r['weapons'][:22], r['map'], r['date'], '' if r['tv_url'] else 'NODEMO', r['victims'][:60]))
        print(len(rows), 'candidates ->', os.path.join(WORK, 'candidates.json'))
    elif cmd == 'fetch':
        import scan
        src = next((x for x in sys.argv[2:] if x.endswith('.json')), os.path.join(WORK, 'cut.json')); only = {x for x in sys.argv[2:] if not x.endswith('.json')}; cut = json.load(open(src, encoding='utf-8'))
        for f in cut:
            if not f.get('tv_url') or (only and f['id'] not in only): continue
            try:
                f['demo'] = fetch(f); st = scan.one(f['demo']); d = json.load(open(os.path.join(scan.OUT, scan.key(f['demo']) + '.json'), encoding='utf-8'))
                print(f['id'], 'ok' if place(f, d) else 'CHECK: kills in the demo do not match the highlight', os.path.basename(f['demo']), 't0', f['t0'], 't1', f['t1'], 'scan:', st, flush=True)
            except (AssertionError, OSError) as e: print(f['id'], 'FAILED', str(e)[:200], flush=True)
        json.dump(cut, open(src, 'w', encoding='utf-8'), indent=1)
    else: raise SystemExit(__doc__)

"""names.py: who really played? Looks up each frag's match on gibhub.gg (gathers) and pairs every victim's worn name with their account nick.
usage: py names.py [cut.json]     (default <work>/candidates.json; needs demo, map, victims per frag)  ->  <work>/names.json + a table
Rules: the name worn in the match is what the kill feed shows. Use the nick only to replace an obvious joke name, and let the user decide.
No match found = the player stays as worn. Never put a name on a kill from someone who was not in that match."""
import datetime, json, os, re, sys, time, urllib.request
API = 'https://gibhub.gg/api/matches'
UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36'
clean = lambda s: re.sub(r'\^.', '', s or '').strip().lower()
_c = {}

def get(url):
    if url not in _c:
        time.sleep(0.25); _c[url] = json.loads(urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA, 'Accept': 'application/json'}), timeout=30).read().decode('utf-8'))
    return _c[url]

def day_matches(a, b):      # every match from day a up to (not including) day b, all pages
    out, page = [], 1
    while True:
        d = get('%s?from=%s&to=%s&page=%d' % (API, a, b, page)); out += d.get('items') or []
        if page >= (d.get('total_pages') or 1): return out
        page += 1

def players(match_id, mp):  # {worn name: nick} of every round on this map
    out = {}
    for r in get(API + '/' + match_id).get('rounds') or []:
        if mp and r.get('map_name') and r['map_name'].lower() != mp.lower(): continue
        for p in (r.get('alpha') or []) + (r.get('beta') or []):
            if p.get('player_name'): out[clean(p['player_name'])] = p.get('nick')
    return out

def resolve(demo, mp, victims):
    m = re.search(r'(\d{4})-(\d\d)-(\d\d)-\d{6}', os.path.basename(demo))
    if not m: return None
    d0 = datetime.date(*map(int, m.groups())); one = datetime.timedelta(1); best = {}
    for mt in day_matches((d0 - one).isoformat(), (d0 + 2 * one).isoformat()):     # a day either side: demo names are local time, and "to" is exclusive
        if mp and not any((x.get('map') or '').lower() == mp.lower() for x in mt.get('maps') or []): continue
        pl = players(mt['match_id'], mp); hit = sum(clean(v) in pl for v in victims)
        if hit > sum(x is not None for x in best.values()): best = {v: pl.get(clean(v)) for v in victims}
    return best or None

if __name__ == '__main__':
    from config import WORK
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(WORK, 'candidates.json'); out = {}
    for f in json.load(open(src, encoding='utf-8')):
        vs = list(dict.fromkeys(v.strip() for v in f['victims'].split(', ')))
        try: r = resolve(f['demo'], f.get('map'), vs)
        except Exception as e: r = None; print('  lookup failed:', str(e)[:100])
        out['%s|%s' % (f['demo'], f['t0'])] = r
        print(f.get('id', ''), os.path.basename(f['demo'])[:34], '|', ', '.join('%s = %s' % (v, (r or {}).get(v) or '?') for v in vs))
    json.dump(out, open(os.path.join(WORK, 'names.json'), 'w', encoding='utf-8'), indent=1)
    print(sum(1 for r in out.values() if r and all(r.values())), 'of', len(out), 'frags fully resolved')

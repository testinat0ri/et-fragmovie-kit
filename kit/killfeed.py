"""killfeed.py: draw your kills as kill feed lines (you, weapon icon, victim) in the game's own name colours.
The recording has no HUD, so the feed is drawn in the edit. Names are read at the moment of the kill (players rename mid match).
usage: py killfeed.py <demo.dm_84> <from_ms> <to_ms>    -> png per kill in <work>/clips, printed as json
import: lines(demo, t0, t1, names=None, style='icon') -> [{t, png, W, mid, Wm, name, w}]   png = feed line, mid = victim only (for a pop-up in the middle)
Config (fragmovie.json, optional): "feed" ("icon" or "text", used by rawreel), "font", "mod_pk3" (pak with icons/iconw_*.tga; default newest legacy_v*.pk3), "player" (regex of your nick: stays white)."""
import glob, json, os, re, subprocess, sys, zipfile
from PIL import Image, ImageDraw, ImageFont
from config import C, BIN, WORK
import gs
import demoparse as dp
CL = os.path.join(WORK, 'clips')
FONT = ImageFont.truetype(C.get('font', r'C:\Windows\Fonts\consolab.ttf'), 26)
ICON = {'Thompson': 'thompson', 'MP40': 'MP40', 'Luger': 'luger', 'Colt': 'colt', 'Silenced Colt': 'colt', 'Panzerfaust': 'panzerfaust', 'Sten': 'sten', 'M7': 'm1_garand_gren', 'GPG40': 'kar98_gren',
        'Axis Grenade': 'grenade', 'Allied Grenade': 'pineapple', 'Kar98': 'kar98', 'Carbine': 'm1_garand', 'Landmine': 'landmine', 'Airstrike Marker': 'smokegrenade', 'Binoculars': 'binoculars',
        'Bazooka': 'bazooka', 'Mobile MG42': 'mg42'}
CT = [(0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1),(0,1,1),(1,0,1),(1,1,1),(1,.5,0),(.5,.5,.5),(.75,.75,.75),(.75,.75,.75),(0,.5,0),(.5,.5,0),(0,0,.5),(.5,0,0),
      (.5,.25,0),(1,.6,.1),(0,.5,.5),(.5,0,.5),(0,.5,1),(.5,0,1),(.2,.6,.8),(.8,1,.8),(0,.4,.2),(1,0,.2),(.7,.1,.1),(.6,.2,0),(.8,.6,.2),(.6,.6,.2),(1,1,.75),(1,1,.5)]   # ET colour codes ^0..^O
WHITE = (255, 255, 255); GREY = (170, 170, 170)
# kill messages exactly as the game writes them (ET: Legacy bg_misc.c modTable): weapon name from the demo scan -> (verb, what follows the killer's name)
_K = 'was killed by'
OBIT = {'MP40': (_K, "'s MP 40"), 'Thompson': (_K, "'s Thompson"), 'Sten': (_K, "'s Sten"), 'MP34': (_K, "'s MP 34"), 'Luger': (_K, "'s Luger 9mm"), 'Colt': (_K, "'s .45ACP 1911"), 'Silenced Colt': (_K, "'s .45ACP 1911"),
        'Silenced Luger': (_K, "'s Luger 9mm"), 'Akimbo Colt': (_K, "'s Akimbo .45ACP 1911s"), 'Akimbo Silenced Colt': (_K, "'s Akimbo .45ACP 1911s"), 'Akimbo Luger': (_K, "'s Akimbo Luger 9mms"), 'Akimbo Silenced Luger': (_K, "'s Akimbo Luger 9mms"),
        'Carbine': (_K, "'s Garand"), 'Garand': (_K, "'s Garand"), 'Kar98': (_K, "'s K43"), 'K43': (_K, "'s K43"), 'Scoped Garand': ('was silenced by', "'s Garand"), 'Scoped K43': ('was silenced by', "'s K43"),
        'FG42': (_K, "'s FG 42"), 'Scoped FG42': ('was sniped by', "'s FG 42"), 'GPG40': (_K, "'s rifle grenade"), 'M7': (_K, "'s rifle grenade"), 'Axis Grenade': ('was exploded by', "'s grenade"), 'Allied Grenade': ('was exploded by', "'s grenade"),
        'Panzerfaust': ('was blasted by', "'s Panzerfaust"), 'Bazooka': ('was blasted by', "'s Bazooka"), 'Airstrike Marker': ('was blasted by', "'s support fire"), 'Binoculars': ('was shelled by', "'s artillery support"),
        'Landmine': ('failed to spot', "'s Landmine"), 'Mobile MG42': ('was mown down by', "'s Mobile MG 42"), 'Mobile Browning': ('was mown down by', "'s Mobile Browning"), 'Axis Mortar': ('never saw', "'s mortar round coming"),
        'Allied Mortar': ('never saw', "'s mortar round coming"), 'Flamethrower': ('was cooked by', "'s flamethrower"), 'Dynamite': ('was blasted by', "'s dynamite"), 'Satchel Charge': ('was blasted by', "'s Satchel Charge"),
        'Knife': ('was stabbed by', "'s knife"), 'Kabar': ('was stabbed by', '')}

def vis(col):
    """ET colour as shown without an outline: black becomes light grey, dark colours are lifted until readable"""
    if sum(col) < 110: return (190, 190, 190)
    l = .3 * col[0] + .59 * col[1] + .11 * col[2]
    if l >= 105: return col
    t = (105 - l) / (255 - l)
    return tuple(int(c + (255 - c) * t) for c in col)

def runs(raw):
    """'^1ab^7c' -> [(char, colour), ...]"""
    out, col, i = [], WHITE, 0
    while i < len(raw):
        if raw[i] == '^' and i + 1 < len(raw) and raw[i + 1] != '^':
            col = tuple(int(v * 255) for v in CT[(ord(raw[i + 1]) - 48) & 31]); i += 2; continue
        out.append((raw[i], col)); i += 1
    return out

_cache = []
def entry(demo):
    if not _cache: _cache.extend(json.load(open(f, encoding='utf-8')) for f in glob.glob(os.path.join(WORK, 'cache', '*.json')))
    b = os.path.basename(demo.replace('\\', '/')).lower()
    return next(x for x in _cache if os.path.basename(x.get('path', '').replace('\\', '/')).lower() == b)

NC_P = os.path.join(CL, '_names.json'); NC = json.load(open(NC_P, encoding='utf-8')) if os.path.exists(NC_P) else {}
class _Done(Exception): pass
def live_names(path, want):
    """want {serverTime: [clientNum]} -> {(t, c): coloured name worn at that moment}"""
    key = lambda t, c: '%s|%d|%d' % (os.path.basename(path), t, c)
    if any(key(t, c) not in NC for t in want for c in want[t]):
        pend = sorted(want)
        def cb(st, ps, es, cs, me):
            while pend and st >= pend[0]:
                t = pend.pop(0)
                for c in want[t]: NC[key(t, c)] = gs.info('\\' + (cs.get(689 + c) or '')).get('n', '')
            if not pend: raise _Done
        try: dp.parse(path, cb)
        except _Done: pass
        json.dump(NC, open(NC_P, 'w', encoding='utf-8'))
    return {(t, c): NC.get(key(t, c), '') for t in want for c in want[t]}

_pk = []; _ic = {}
def icon(w):
    """weapon icon from the mod pak, 22 px high; None when there is none (the weapon name is written instead)"""
    if w not in _ic:
        try:
            if not _pk: _pk.append(zipfile.ZipFile(C.get('mod_pk3') or max(glob.glob(os.path.join(BIN, 'legacy', 'legacy_v*.pk3')), key=os.path.getmtime)))
            t = os.path.join(CL, '_icon%d.tga' % os.getpid()); open(t, 'wb').write(_pk[0].read('icons/iconw_%s.tga' % ICON[w]))   # Pillow chokes on these RLE tgas, ffmpeg reads them
            subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', t, t[:-4] + '.png'], check=True); im = Image.open(t[:-4] + '.png').convert('RGBA'); im.load()
            if im.getextrema()[3][0] == 255: im.putalpha(im.convert('L'))
            im = im.crop(im.getbbox()); _ic[w] = im.resize((max(1, im.width * 22 // im.height), 22), Image.LANCZOS)
        except Exception: _ic[w] = None
    return _ic[w]

def draw(parts, path):
    """parts: lists of (char, colour) and icon images, left to right -> png, returns its width"""
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    W = 24 + sum(p.width + 24 if isinstance(p, Image.Image) else int(sum(d0.textlength(c, font=FONT) for c, _ in p)) + 1 for p in parts)
    im = Image.new('RGBA', (W, 44), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); x = 8
    for p in parts:
        if isinstance(p, Image.Image): im.alpha_composite(p, (int(x) + 12, (44 - p.height) // 2 + 2)); x += p.width + 24
        else:
            for c, col in p: dr.text((x, 8), c, font=FONT, fill=col + (255,)); x += dr.textlength(c, font=FONT)
    im.save(path); return W

def named(worn, n):
    """coloured runs for the name n to show. worn = name in the match with colour codes. Same tag, other nick: the tag keeps its colours."""
    if '^' in n: return runs(n)
    try: worn = worn.encode('latin1').decode('utf-8')      # demos hold utf-8 names read as latin1
    except (UnicodeError, AttributeError): pass
    rs = runs(worn or '')
    while rs and rs[0][0] == ' ': rs.pop(0)
    w = ''.join(c for c, _ in rs)
    if w.strip() == n: return rs
    p = next((i for i, (a, b) in enumerate(zip(w, n)) if a != b), min(len(w), len(n)))
    if p >= 3 or (p and any(not ch.isalnum() for ch in n[:p])): return rs[:p] + [(c, WHITE) for c in n[p:]]
    return [(c, WHITE) for c in n]

def lines(demo, t0, t1, names=None, style='icon'):
    """your kills between t0 and t1 (server ms). names: one name per kill to show instead of the worn one (may hold ^ colour codes).
    Look: clan tag in its game colours, nick white, no outline.
    style 'icon': you, weapon icon, victim. style 'text': the game's own message word for word ("victim was killed by you's MP 40", "... was blasted by you's support fire") and "You killed victim" in the middle."""
    d = entry(demo); pov = d['pov']; base = os.path.basename(demo.replace('\\', '/')).rsplit('.', 1)[0]
    kills = sorted([k for k in d['kills'] if k['attacker'] == pov and k['target'] != pov and not k.get('teamKill') and t0 - 50 <= k['serverTimeMs'] <= t1 + 50], key=lambda k: k['serverTimeMs'])
    if not names or len(names) != len(kills): names = [k['targetName'].strip() for k in kills]
    want = {}
    for k in kills: want.setdefault(k['serverTimeMs'], [pov]).append(k['target'])
    ln = live_names(demo, want); out = []
    for i, (k, n) in enumerate(zip(kills, names)):
        t = k['serverTimeMs']; given = '^' in n
        rs = named(ln.get((t, k['target'])) or k['targetName'], n); nm = ''.join(c for c, _ in rs)
        cut = len(nm) if given else max(nm.rfind(s) for s in "'|.#~*/]}> -") + 1       # the tag ends at the last separator
        if not cut: cut = max([j for j in range(1, len(rs)) if rs[j][1] != rs[j - 1][1]] or [0])   # tag glued to the nick: it ends where the last colour starts
        rs = [(c, vis(col) if j < cut else WHITE) for j, (c, col) in enumerate(rs)]
        me = runs((ln.get((t, pov)) or k['attackerName']).strip()); mn = ''.join(c for c, _ in me); m = re.search(C['player'], mn, re.I) if C.get('player') else None
        me = [(c, WHITE if m and m.start() <= j < m.end() else vis(col)) for j, (c, col) in enumerate(me)]
        ic = icon(k['weaponName']) or [(c, GREY) for c in ' [%s] ' % k['weaponName']]
        p = os.path.join(CL, '_k_%s_%d_%d.png' % (base, t0, i)); q = os.path.join(CL, '_m_%s_%d_%d.png' % (base, t0, i)); txt = lambda s: [(c, WHITE) for c in s]
        if style == 'text':
            ob = OBIT.get(k['weaponName'], (_K, '')); W = draw([rs, txt(' %s ' % ob[0]), me, txt(ob[1])], p); Wm = draw([txt('You killed '), rs], q)
        else: W = draw([me, ic, rs], p); Wm = draw([rs], q)
        out.append({'t': t, 'png': p, 'W': W, 'mid': q, 'Wm': Wm, 'name': nm.strip(), 'w': k['weaponName']})
    return out

def crosshair():
    """small white dot, to overlay at 952:532 on 1920x1080 first person footage"""
    p = os.path.join(CL, '_xh.png'); a = Image.new('L', (128, 128), 0); ImageDraw.Draw(a).ellipse((40, 40, 87, 87), fill=235)   # drawn 8x too big and scaled down: a 6 px dot drawn directly comes out square
    xh = Image.new('RGBA', (16, 16), (255, 255, 255, 0)); xh.putalpha(a.resize((16, 16), Image.LANCZOS)); xh.save(p); return p

if __name__ == '__main__':
    assert OBIT['M7'][1] == "'s rifle grenade" and OBIT['Airstrike Marker'] == ('was blasted by', "'s support fire")
    assert [c for c, _ in runs('^1ab^7c')] == ['a', 'b', 'c'] and runs('^1a')[0][1] == (255, 0, 0) and vis((0, 0, 0)) == (190, 190, 190)
    if len(sys.argv) == 4: print(json.dumps(lines(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])), indent=1))
    else: print(__doc__)

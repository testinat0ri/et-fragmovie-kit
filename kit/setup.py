"""setup.py: first step for a new user. Finds the game, the demos and the tools, writes fragmovie.json, says what is missing and how to get it.
usage: py setup.py <nick> [--force]     run it in an empty project folder (that folder becomes "work")
Prints a short report the agent reads: which of the two frag sources are open.
  local   = the user's own demos (.dm_84) on this PC
  gibhub  = match demos gibhub.gg keeps of gathers and cups (no demos of your own needed)"""
import glob, importlib.util, json, os, re, shutil, sys, urllib.parse, urllib.request
HOME = os.path.expanduser('~'); KIT = os.path.dirname(os.path.abspath(__file__))

def first(paths, test):
    return next((p.replace('\\', '/') for pat in paths for p in sorted(glob.glob(pat, recursive=True)) if test(p)), None)

def find():
    docs = [os.path.join(HOME, 'Documents'), os.path.join(HOME, 'OneDrive', 'Documents'), os.path.join(HOME, 'OneDrive', 'Documenten')]
    home = first([os.path.join(d, 'ETLegacy') for d in docs], lambda p: os.path.isdir(os.path.join(p, 'legacy')))
    pf = [os.environ.get('ProgramFiles', r'C:\Program Files'), os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'), HOME, os.path.join(HOME, 'Games'), 'C:\\Games', 'D:\\Games', 'C:\\', 'D:\\']
    exe = first([os.path.join(d, '*ET*Legacy*', 'etl.exe') for d in pf] + [os.path.join(d, '*[Ee]nemy*', 'etl.exe') for d in pf], os.path.isfile)
    cli = first([os.path.join(HOME, 'Downloads', '**', 'etl-frag-cli.exe'), os.path.join(HOME, 'Desktop', '**', 'etl-frag-cli.exe'), 'C:\\tools\\**\\etl-frag-cli.exe'], os.path.isfile)
    return home, exe and os.path.dirname(exe), cli

def gibhub(nick):
    try:
        r = urllib.request.urlopen(urllib.request.Request('https://gibhub.gg/api/players/search?q=' + urllib.parse.quote(nick), headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}), timeout=30)
        return json.loads(r.read().decode('utf-8')).get('data') or []
    except Exception as e: return 'gibhub.gg not reachable: %r' % e

if __name__ == '__main__':
    assert first([os.path.join(KIT, 'set*.py')], os.path.isfile).endswith('setup.py') and first([os.path.join(KIT, 'nothing*')], os.path.isfile) is None
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args: raise SystemExit(__doc__)
    nick = args[0]; cfg = os.path.join(os.getcwd(), 'fragmovie.json'); home, binp, cli = find(); todo = []
    if os.path.exists(cfg) and '--force' not in sys.argv: c = json.load(open(cfg, encoding='utf-8')); print('fragmovie.json exists: kept (use --force to write it again)')
    else:
        c = {'et_home': home or 'FILL IN: folder that holds legacy/demos', 'et_bin': binp or 'FILL IN: folder with etl.exe', 'work': os.getcwd().replace('\\', '/'), 'width': 1920, 'height': 1080, 'player': re.escape(nick).lower()}
        if cli: c['frag_cli'] = cli
        json.dump(c, open(cfg, 'w', encoding='utf-8'), indent=1); print('wrote', cfg)
    if not home: todo.append('game folder not found: ask the user where ET: Legacy keeps its demos and put it in "et_home"')
    if not binp: todo.append('etl.exe not found: ask the user where ET: Legacy is installed (or install it from etlegacy.com) and put the folder in "et_bin"')
    for t in ('ffmpeg', 'ffprobe'):
        if not shutil.which(t): todo.append('%s is not on PATH: winget install Gyan.FFmpeg (then open a new terminal)' % t)
    miss = [m for m in ('librosa', 'PIL', 'numpy') if not importlib.util.find_spec(m)]
    if miss: todo.append('python modules missing (%s): py -m pip install librosa pillow numpy' % ', '.join(miss))
    if not os.path.exists(os.path.join(KIT, '..', 'bin', 'UDT_converter.exe')): todo.append('bin/UDT_converter.exe missing: build it with tools/build_udt.bat (needed for the gibhub source)')
    n = sum(1 for r in (c.get('demo_roots') or [os.path.join(c['et_home'], 'legacy', 'demos')]) for _, _, fs in os.walk(r) for f in fs if f.lower().endswith('.dm_84')) if home else 0
    ps = gibhub(nick)
    print('\nSOURCES')
    print('  local  : %d demos on this PC%s' % (n, '' if n else '  -> not usable'))
    if n and not c.get('frag_cli'): print('           ETL Frag Finder (etl-frag-cli.exe) not found: the scan then finds kills only, misses about 1 in 10 and knows no headshots. Ask the user for it or go on without.')
    if isinstance(ps, str): print('  gibhub :', ps)
    elif not ps: print('  gibhub : no player named %r' % nick)
    else:
        print('  gibhub : %d player(s) match, ask the user which one is theirs:' % len(ps))
        for p in ps[:8]: print('           %s  %s  (discord %s, %s, %s maps)' % (p['player_id'], re.sub(r'\^.', '', p.get('nick') or ''), p.get('discord_nick'), p.get('country'), p.get('maps_played')))
    print('\nTO DO' if todo else '\nREADY: nothing missing'); [print('  -', t) for t in todo]

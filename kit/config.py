"""config.py: paths for the kit, read from fragmovie.json (see fragmovie.example.json).
Looked up in: $FRAGMOVIE_CONFIG, then ./fragmovie.json, then next to the kit."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
_p = next((p for p in (os.environ.get('FRAGMOVIE_CONFIG'), os.path.join(os.getcwd(), 'fragmovie.json'), os.path.join(HERE, '..', 'fragmovie.json')) if p and os.path.exists(p)), None)
if not _p: raise SystemExit('fragmovie.json not found: copy fragmovie.example.json to fragmovie.json and fill in your paths')
C = json.load(open(_p, encoding='utf-8'))
ET = C['et_home']                                   # fs_homepath: the folder that holds legacy/demos and legacy/videos
BIN = C['et_bin']                                   # folder with etl.exe
WORK = C.get('work') or os.path.dirname(os.path.abspath(_p))   # project folder: cache/, clips/, music/
VID = os.path.join(ET, 'legacy', 'videos')
DEMOS = C.get('demo_roots') or [os.path.join(ET, 'legacy', 'demos')]
PK3_ROOTS = [os.path.join(r, s) for r in (ET, BIN) for s in ('etmain', 'legacy', os.path.join('etmain', 'dlcache'), os.path.join('legacy', 'dlcache'))]
for d in ('cache', 'clips', 'music'): os.makedirs(os.path.join(WORK, d), exist_ok=True)

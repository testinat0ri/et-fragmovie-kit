"""selftest.py: prove the whole chain works on this PC before hours go into a movie. Takes about two minutes.
usage:
  py selftest.py --tools     tools only: ffmpeg, Python modules, bundled programs, a test render and join (no game needed)
  py selftest.py             the above, then: config, a demo is read, the hidden game records 2 seconds of it, the picture is not black
Run the full test from the project folder (the one with fragmovie.json). Every line is PASS or FAIL with what to do about it.
Exit code 0 only when nothing failed."""
import glob, importlib, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); bad = []

def step(name, fn, fix):
    try: r = fn(); print('PASS  %s%s' % (name, ('  (%s)' % r) if r else ''), flush=True); return True
    except (Exception, SystemExit) as e: bad.append(name); print('FAIL  %s: %s\n      -> %s' % (name, str(e)[:300], fix), flush=True); return False

def t_ffmpeg():
    for t in ('ffmpeg', 'ffprobe'):
        assert shutil.which(t), t + ' is not on PATH'
    return subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True).stdout.split('\n')[0][:40]

def t_modules():
    for m in ('numpy', 'PIL', 'librosa'): importlib.import_module(m)
    return 'python %d.%d' % sys.version_info[:2]

def t_bin():
    for f in ('UDT_converter.exe', 'UDT_json.exe'):
        assert os.path.exists(os.path.join(HERE, '..', 'bin', f)), f + ' missing in bin/'

def t_render():   # two one-second clips with sound, joined: picture and sound must be 2.000 s
    import join
    d = tempfile.mkdtemp(); fs = []
    for i in (0, 1):
        f = os.path.join(d, 's%d.mp4' % i); fs.append(f)
        subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'lavfi', '-i', 'testsrc=s=640x360:r=60:d=1', '-f', 'lavfi', '-i', 'sine=f=440:d=1', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', f], check=True)
    got, want = join.join(fs, os.path.join(d, 'out.mp4')); shutil.rmtree(d, ignore_errors=True)
    assert abs(got - 2.0) < 0.02, 'joined clip is %.3f s, not 2.000' % got
    return '%.3f s' % got

def t_feed():   # the kill feed font and drawing
    import killfeed
    assert killfeed.OBIT['GPG40'][1] == "'s rifle grenade"

S = {}
def t_config():
    import config; S['c'] = config
    assert os.path.isdir(os.path.join(config.ET, 'legacy')), 'et_home %r has no legacy folder' % config.ET
    assert os.path.isfile(os.path.join(config.BIN, 'etl.exe')), 'no etl.exe in et_bin %r' % config.BIN
    return config.BIN

def load(p):
    import demoparse
    d = demoparse.parse(p); assert len(d['snaps']) > 600, 'demo has only %d snapshots' % len(d['snaps'])
    return os.path.relpath(p, S['root']).replace('\\', '/')[:-6], d['snaps'][0][0] + 15000, len(d['snaps'])

def t_demo():   # newest demos first: their maps and paks are the most likely to still be on this PC
    c = S['c']; S['root'] = root = os.path.join(c.ET, 'legacy', 'demos')
    S['ds'] = ds = [p for _, p in sorted(((os.path.getmtime(p), p) for p in glob.glob(os.path.join(root, '**', '*.dm_84'), recursive=True) if os.path.getsize(p) > 1 << 20), reverse=True)]
    assert ds, 'no demo (.dm_84) over 1 MB under ' + root
    import gs
    seen = {}   # one demo per server: a server on an old or custom version of the game can fail where the others work
    for p in ds[:80]:
        try: i = gs.info(gs.gamestate(p).get(0, '')); seen.setdefault((i.get('sv_hostname'), i.get('mod_version')), p)
        except Exception: pass
        if len(seen) >= 5: break
    S['ds'] = ds = list(seen.values()) or ds; S['srv'] = {p: k for k, p in seen.items()}
    S['demo'], S['t'], n = load(ds[0])
    return '%s, %d snapshots' % (S['demo'], n)

def t_record():
    import record
    from PIL import Image
    import numpy as np
    c = S['c']; avi = os.path.join(c.VID, 'kit_selftest.avi'); errs = []
    for i, p in enumerate(S['ds'][:4]):   # one demo can need a map or pak that is gone: that is that demo's problem, so try the next
        if i: S['demo'], S['t'], _ = load(p)
        r = record.pov('kit_selftest', S['demo'], S['t'], 2, 60)
        if r['got'] >= 100: break
        errs.append('%s (server %s, game version %s): %s' % ((S['demo'],) + tuple(re.sub(r'\^.', '', str(v)) for v in S['srv'].get(p, ('?', '?'))) + (r['err'] or 'the game quit without a picture',)))
    assert r['got'] >= 100, 'no demo recorded. ' + ' | '.join(errs)
    jpg = os.path.join(c.WORK, 'clips', 'selftest.jpg')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-ss', '1', '-i', avi, '-frames:v', '1', '-update', '1', jpg], check=True); os.remove(avi)
    m = float(np.asarray(Image.open(jpg).convert('L')).mean()); assert m > 8, 'the recorded picture is black (brightness %.1f)' % m
    return '%d frames from %s, look at %s%s' % (r['got'], S['demo'], jpg, ('\n      demos that did NOT record (skip demos of these servers, or get the missing files): ' + ' | '.join(errs)) if errs else '')

if __name__ == '__main__':
    step('ffmpeg and ffprobe', t_ffmpeg, 'run install.ps1 (or: winget install Gyan.FFmpeg), then open a new terminal')
    step('python modules', t_modules, 'run install.ps1; use a Python from 3.10 to 3.13 (the sound library has no build for newer ones)')
    step('bundled demo tools', t_bin, 'download the repository again, or build them with tools/build_udt.bat (only the gibhub source needs them)')
    step('render and join', t_render, 'ffmpeg is broken or too old: winget upgrade Gyan.FFmpeg')
    if '--tools' not in sys.argv:
        ok = step('config and game', t_config, 'run setup.py <nick> in the project folder; fill in et_home and et_bin in fragmovie.json')
        step('kill feed', t_feed, 'python module pillow is broken: pip install --force-reinstall pillow')
        ok = ok and step('read a demo', t_demo, 'no own demos is fine when the gibhub source is used: fetch one frag with gibhub.py first, then run this again')
        ok and step('record 2 seconds in the hidden game', t_record, 'read legacy/etconsole.log: a missing map or pak shows as ERROR there. Is ET: Legacy 2.83 or newer? Does the demo play when opened by hand?')
    print('\nALL GOOD' if not bad else '\nNOT READY: %d step(s) failed: %s' % (len(bad), ', '.join(bad)))
    sys.exit(1 if bad else 0)

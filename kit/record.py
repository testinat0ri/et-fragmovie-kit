"""record.py: record clips from ET: Legacy demos with a second, hidden game instance.
usage:
  py record.py pov  <name> <demo> <start_ms> <seconds> [fps]    first person, e.g. demo = 2025-01/2025-01-26-223934-sw_goldrush_te
  py record.py path <campath.json>                              freecam: {name, demo, T0, T1, fps, frames: [[x, y, z, pitch, yaw, roll, fov], ...]}   (roll and fov optional)
Output: <et_home>/legacy/videos/<name>.avi (motion JPEG; ET splits at 2 GB into .avi_, .avi__: join with ffmpeg concat).
Only the instance started here (command line holds fmtest.cfg) is ever moved or killed, never a normal game session."""
import json, os, re, shutil, subprocess, sys, time
from config import C, ET, BIN, VID, HERE

LEG = os.path.join(ET, 'legacy'); CFG = os.path.join(LEG, 'fmtest.cfg')
PS = lambda f: ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', os.path.join(HERE, f)]

def frames(name):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=nb_frames', '-select_streams', 'v', '-of', 'csv=p=0', os.path.join(VID, name + '.avi')], capture_output=True, text=True)
    s = r.stdout.strip().split('\n')[0].strip()
    return int(s) if s.isdigit() else 0

def kill():
    subprocess.run(PS('kill_render.ps1'))

def run(timeout_s):
    """Start the render instance on fmtest.cfg, wait until it quits. Returns '' or the error."""
    prof = os.path.join(LEG, 'profiles'); dflt = os.path.join(prof, 'defaultprofile.dat'); bak = dflt + '.fmkit.bak'
    if os.path.exists(dflt) and not os.path.exists(bak): shutil.copy(dflt, bak)       # cl_profile changes the default profile: put it back after
    if not os.path.exists(os.path.join(LEG, 'fragmovie.cfg')): shutil.copy(os.path.join(HERE, '..', 'cfg', 'fragmovie.cfg'), LEG)
    pid = os.path.join(prof, 'fragmovie', 'profile.pid'); log = os.path.join(LEG, 'etconsole.log'); stop = os.path.join(HERE, 'stop_bg')
    for f in (pid, stop):
        if os.path.exists(f): os.remove(f)        # a left-over profile.pid makes ET ask "did it crash?" and hang
    subprocess.Popen(PS('etl_background.ps1'))     # keeps the render window off screen until stop_bg exists
    sets = dict(fs_homepath=ET, fs_game='legacy', cl_profile='fragmovie', com_ignorecrash=1, cl_renderer='opengl1', r_fullscreen=0, r_mode=-1,
                r_customwidth=C.get('width', 1920), r_customheight=C.get('height', 1080), r_swapInterval=0, com_soundMegs=256, com_hunkMegs=1024,
                s_muteWhenUnfocused=0, s_muteWhenMinimized=0, logfile=2)
    args = [os.path.join(BIN, 'etl.exe')] + [a for k, v in sets.items() for a in ('+set', k, str(v))] + ['+exec', 'fmtest.cfg']
    p = subprocess.Popen(args, cwd=BIN); t0 = time.time(); err = ''
    try:
        while p.poll() is None:
            time.sleep(3); el = time.time() - t0
            if el > 25 and os.path.exists(log):       # missing map or pak: the game sits on an error screen forever
                m = re.search(r'^ERROR:.*', open(log, errors='replace').read(), re.M)
                if m: err = m.group(0); kill(); break
            if el > timeout_s: err = 'TIMEOUT'; kill(); break
    finally:
        open(stop, 'w').close()
        if os.path.exists(pid): os.remove(pid)
        if os.path.exists(bak): shutil.copy(bak, dflt)
    return err

HEAD = 'exec fragmovie.cfg\nset cl_aviFrameRate %d\nset cl_aviMotionJpeg 1\nset r_screenshotJpegQuality 90\n'

def pov(name, demo, start_ms, seconds, fps=240):
    n = round(seconds * fps)
    open(CFG, 'w').write('// fmtest.cfg: one first-person clip\n' + HEAD % fps + 'set activeAction "seekservertime %d; video %s; wait %d; stopvideo; wait 10; quit"\ndemo %s\n' % (start_ms, name, n * 2 + 40, demo))
    err = run(90 + n * 0.11)
    return dict(name=name, got=frames(name), want=n, err=err)

def path(name, demo, T0, T1, fps, fr):
    """fr: one [x, y, z, pitch, yaw] per frame. Check it with bspnav.BSP(map).free() first: the game lets a camera fly through walls."""
    fc = os.path.join(LEG, 'fc'); shutil.rmtree(fc, ignore_errors=True); os.makedirs(fc); per = 80   # a cfg file has a size limit: chain files of 80 frames
    line = lambda p: ('cg_fov %.1f\n' % p[6] if len(p) > 6 else '') + 'freecamsetpos %.1f %.1f %.1f %.2f %.2f %.2f\n' % (tuple(p[:5]) + (p[5] if len(p) > 5 else 0,))   # roll banks the camera, fov zooms
    for c in range(0, len(fr), per):
        s = ('video %s\n' % name if c == 0 else '') + ''.join(line(p) + 'wait 2\n' for p in fr[c:c + per])
        s += 'exec fc/p%d.cfg\n' % (c // per + 1) if c + per < len(fr) else 'stopvideo\nwait 10\nquit\n'
        open(os.path.join(fc, 'p%d.cfg' % (c // per)), 'w').write(s)
    open(CFG, 'w').write('// fmtest.cfg: moving freecam\n' + HEAD % fps + 'set activeAction "seekservertime %d; freecam; %s; exec fc/p0.cfg"\ndemo %s\n' % (round(T0), line(fr[0][:6]).strip(), demo))
    avi = os.path.join(VID, name + '.avi')
    if os.path.exists(avi): os.remove(avi)
    err = run(90 + len(fr) * 0.12)
    return dict(name=name, got=frames(name), want=len(fr), err=err)

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['pov'] and len(a) >= 5: print(pov(a[1], a[2], int(a[3]), float(a[4]), int(a[5]) if len(a) > 5 else 240))
    elif a[:1] == ['path'] and len(a) == 2:
        j = json.load(open(a[1])); print(path(j['name'], j['demo'], j['T0'], j['T1'], j['fps'], j['frames']))
    else: print(__doc__)

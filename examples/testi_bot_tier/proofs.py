# proofs.py: proof clip for Testi (01-01): Journey cut on the real accents of the audio (not a beat grid), speed ramps into every hit,
# music ducked on the hit, plus proof cams: victim POV, bullet time, panzer ride 2.0, bomb cam, a jump match cut, and drama effects.
# usage: py -3.12 -P proofs.py   -> clips\proef_epic_v1.mp4   (the movie itself is not touched)
import os, sys, json, subprocess, math, time, concurrent.futures as cf
F = os.path.dirname(os.path.abspath(__file__)); os.chdir(F); sys.argv = ['x', 'plan']; sys.path.insert(0, F)
src = open('fmv2.py', encoding='utf-8').read(); G = {'__file__': os.path.join(F, 'fmv2.py'), '__name__': 'look'}; exec(src[:src.index("def note(name, lines):")], G)
segment, frag, CL, VID = G['segment'], G['frag'], G['CL'], G['VID']
MAN = {m['id']: m for m in json.load(open(os.path.join(CL, '_rawman.json'), encoding='utf-8'))}
SONG0 = 23.0
acc = [(a['t'] - SONG0, a['s']) for a in json.load(open(os.path.join(CL, '_acc_journey.json'))) if a['t'] >= SONG0]
q60 = lambda t: round(t * 60) / 60
def pick(lo, hi, pref=None, mins=0.0):
    c = [(t, s) for t, s in acc if lo <= t <= hi and s >= mins] or [(t, s) for t, s in acc if lo <= t <= hi]   # no strong accent in reach: the best there is
    return max(c, key=lambda x: x[1] - (0.35 * abs(x[0] - pref) if pref is not None else 0))[0] if c else (pref if pref is not None else (lo + hi) / 2)
TL = []; FX = dict(shake=[], box=[], desat=[], ca=[], duck=[]); pos = [0.0]; LOG = []
def add(name, avi, S0, a, warp, kills, fps=240, pov=True, pulse=(), cutin=0.45, vol=1.0, hits=()):
    D = q60(warp[-1][1]); warp = warp[:-1] + [(warp[-1][0], D)]; b = a + warp[-1][0] * 1000
    TL.append(dict(pos=pos[0], D=D, args=(avi, S0, a, b, kills), kw=dict(pov=pov, fps=fps, warp=warp, pulse=tuple(pulse), cutin=cutin, vol=vol)))
    sp = ' '.join('%.2fx' % ((s1 - s0) / (o1 - o0)) for (s0, o0), (s1, o1) in zip(warp, warp[1:]))
    LOG.append('%6.2f %-9s len %5.2f | hits at %s | speeds %s' % (pos[0], name, D, ' '.join('%.2f(acc %.2f)' % (h, max([s for t, s in acc if abs(t - h) < 0.03] or [0])) for h in hits), sp))
    pos[0] = q60(pos[0] + D)
def povshot(fid, hits, lead=0.9, tail=0.5, stop=None):
    """hits: source ms (headshots and kills). Every hit lands on a real accent; fast into it, slow on it (ramp)."""
    m = MAN[fid]; ks = frag(m['tag'], m['t0'], m['t1']); kt = {k['t'] for k in ks}; a = hits[0] - lead * 1000; P = pos[0]
    warp = [(0.0, 0.0)]; ps = po = 0.0; outs = []
    for i, h in enumerate(hits):
        s1 = (h - a) / 1000; g = s1 - ps; nat = po + g
        q = pick(P + po + max(0.2, g / 1.45), P + po + g / 0.72, P + nat, mins=0.75 if h in kt else 0.5)   # v2 (Testi 01-01: it stuttered): one even speed between two hits, 0.72x..1.45x, sound never cut up
        tgt = q - P if q is not None else nat; Dd = tgt - po; zs, zo = 0.07, 0.17
        warp.append((s1, tgt)); outs.append(P + tgt)
        FX['shake'].append((P + tgt, 7 if h in kt else 3))
        nxt = (hits[i + 1] - h) / 1000 if i + 1 < len(hits) else 9
        if stop is None or i + 1 < len(hits):
            ps, po = s1, tgt
        else: ps, po = s1, tgt
    if stop is not None: end = po + (stop - hits[-1]) / 1000   # cut away mid-action (into a cam)
    else:
        qe = pick(P + po + 0.3, P + po + 1.0, P + po + tail); end = qe - P if qe is not None else po + tail
    warp.append((ps + (end - po), end))
    add(fid, m['avi'], m['S0'], a, warp, [k for k in ks], pulse=[o - P for o, h in zip(outs, hits) if h not in kt], hits=outs)
def camshot(name, avi, S0, fps, pts, kills=(), box=True, desat=False, cutin=0.45, hits=(), vol=1.0):
    """pts: [(source ms, output s from the shot start)]"""
    a = pts[0][0]; P = pos[0]; warp = [((t - a) / 1000, o) for t, o in pts]
    if box: FX['box'].append((P, P + q60(warp[-1][1])))
    if desat: FX['desat'].append((P, P + q60(warp[-1][1])))
    add(name, avi, S0, a, warp, list(kills), fps=fps, pov=False, cutin=cutin, vol=vol, hits=[P + h for h in hits])

# 1 quiet build: through the eyes of the man he is about to kill; the shot that kills him is the first loud accent ------------
drop = min(t for t, s in acc if s >= 1.05 and t >= 3.3)
camshot('vpov', 'px_vpov', 2217475, 240, [(2217475 + 50, 0.0), (2218975 - 60, drop)], desat=True, cutin=0.0)
povshot('F012', [2218815, 2218975], lead=0.55); povshot('F012', [2225715, 2226175, 2226475]); povshot('F012', [2229055], lead=0.7)
# 2 bullet time: POV up to the shot, then the world stands still and the camera swings round him --------------------------------
KT = 3488675; povshot('F017', [3486150, 3487800, 3488525], stop=KT - 85)
m = MAN['F017']; ks17 = frag(m['tag'], m['t0'], m['t1']); P = pos[0]
Q = pick(P + 0.45, P + 1.3, P + 0.8, mins=0.9) - P; E = pick(P + Q + 1.5, P + Q + 2.6, P + Q + 2.0) - P
camshot('bullet', 'px_bullet', KT - 90, 960, [(KT - 85, 0.0), (KT, Q), (KT + 225, E)], kills=[k for k in ks17 if k['t'] == KT], desat=True, cutin=0.0, hits=[Q])
FX['shake'].append((P + Q, 10)); FX['ca'].append(P + Q)
povshot('F014', [1920820, 1921720]); povshot('F014', [1932000, 1932160, 1933060, 1933520])
# 3 panzer ride 2.0: over the shoulder, with the rocket, out to the side, the blast on a big accent, up over the bodies -----------
m = MAN['F073']; ks73 = frag(m['tag'], m['t0'], m['t1']); P = pos[0]; FIRE, IMPT = 444250, 445062
Q = pick(P + 0.6 + 1.7, P + 0.6 + 3.3, P + 0.6 + 2.5, mins=1.0) - P; E = Q + 0.82 / 0.85
camshot('pz2', 'px_pz2', 443650, 480, [(443650 + 20, 0.0), (FIRE, 0.58), (IMPT, Q), (IMPT + 820, E)], kills=ks73, hits=[Q], box=False)   # no bars where the feed must be read
FX['shake'].append((P + Q, 26)); FX['ca'].append(P + Q)
# 4 bomb cam: down with the bomb, blast on an accent, the second stick of bombs on the next ---------------------------------------
m = MAN['F030']; ks30 = frag(m['tag'], m['t0'], m['t1']); P = pos[0]; I1, I2 = 1223500, 1224100
Q = pick(P + 1.9, P + 3.2, P + 2.4, mins=1.0) - P; Q2 = pick(P + Q + 0.5, P + Q + 0.85, P + Q + 0.65, mins=0.8) - P; E = Q2 + 0.6 / 0.85
camshot('bomb', 'px_bomb', 1222250, 480, [(1222640, 0.0), (I1, Q), (I2, Q2), (I2 + 600, E)], kills=ks30, hits=[Q, Q2], box=False)
for q_ in (Q, Q2): FX['shake'].append((P + q_, 26)); FX['ca'].append(P + q_)
# 5 match cut: one jump becomes another jump at the top of the arc ---------------------------------------------------------------
def apex(n, a, b):
    d = json.load(open(os.path.join(CL, [f for f in os.listdir(CL) if f.startswith('_trk_%s_' % n)][0])))
    return max((o[2], t) for t, o in zip(d['T'], d['O']) if a <= t <= b)[1]
A3 = apex('TJ3', 1065575, 1070000); A4 = apex('TJ4', 1266550, 1269600); P = pos[0]
L = pick(P + 0.9, P + 1.7, P + 1.2) - P
camshot('jumpA', 'in_tj3_chase', 1065075, 240, [(max(1065075 + 60, A3 - L * 1000), 0.0), (A3, L)], box=True)
P = pos[0]; L2 = pick(P + 0.9, P + 1.8, P + 1.3) - P
camshot('jumpB', 'in_tj4_chase', 1266050, 240, [(A4, 0.0), (min(A4 + L2 * 1000, 1266050 + 4300), L2)], box=True, cutin=0.0)
print('\n'.join(LOG)); print('TOTAL %.2f s, song %.1f-%.1f' % (pos[0], SONG0, SONG0 + pos[0]))
if len(sys.argv) > 2 or os.environ.get('PLAN'): sys.exit()
def run(a):
    i, x = a; out = os.path.join(CL, '_seg%02d.mp4' % (900 + i)); segment(900 + i, *x['args'], **x['kw']); want = round(x['D'] * 60)
    tmp = out[:-4] + '_t.mp4'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', out, '-c', 'copy', '-frames:v', str(want), '-t', '%.4f' % (want / 60), tmp], check=True)
    for k_ in range(40):
        try: os.replace(tmp, out); break
        except PermissionError: time.sleep(0.5)
    return out
with cf.ThreadPoolExecutor(3) as ex: files = list(ex.map(run, enumerate(TL)))
lst = os.path.join(CL, '_concat_p.txt'); open(lst, 'w').write(''.join("file '%s'\n" % f.replace('\\', '/') for f in files)); joined = os.path.join(CL, '_joined_p.mp4')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', joined], check=True)
T = pos[0]; bt = lambda w: '+'.join('between(t,%.3f,%.3f)' % (a, b) for a, b in w) or '0'
sh = lambda ph: '+'.join('%d*sin(%d*(t-%.3f)+%s)*exp(-8*(t-%.3f))*gte(t,%.3f)' % (amp, 95, t, ph, t, t) for t, amp in FX['shake'])
vf = ("crop=w=iw-64:h=ih-64:x='32+%s':y='32+%s',scale=1920:1080:flags=bicubic," % (sh('0'), sh('1.3'))
      + "rgbashift=rh=7:bh=-7:enable='%s'," % bt([(t, t + 0.16) for t in FX['ca']])
      + "hue=s='1-0.5*min(1,%s)'," % bt(FX['desat'])
      + "drawbox=x=0:y=0:w=iw:h=104:color=black:t=fill:enable='%s',drawbox=x=0:y=ih-104:w=iw:h=104:color=black:t=fill:enable='%s'," % (bt(FX['box']), bt(FX['box']))
      + "fade=t=out:st=%.3f:d=0.5" % (T - 0.5))
duck = '0' if not FX['duck'] else '+'.join('between(t,%.3f,%.3f)*(1-(t-%.3f)/0.24)' % (h - 0.015, h + 0.225, h - 0.015) for h in FX['duck'])
af = ("[0:a]volume=1.05[g];[1:a]aresample=48000,atrim=%.3f:%.3f,asetpts=PTS-STARTPTS,afade=in:d=0.5,volume='0.6*(1-0.55*min(1,%s))':eval=frame,afade=out:st=%.3f:d=0.6[m];"
      "[g][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]" % (SONG0, SONG0 + T, duck, T - 0.6))
OUT = os.path.join(CL, 'proef_epic_v2.mp4')
r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', joined, '-i', os.path.join(F, 'music', 'yt', 'journey.mp3'), '-filter_complex', '[0:v]' + vf + '[v];' + af, '-map', '[v]', '-map', '[a]',
                    '-c:v', 'libx264', '-preset', 'fast', '-crf', '17', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', 'faststart', OUT], capture_output=True, text=True)
print(r.returncode, r.stderr[-1500:]); print('OUT', OUT)

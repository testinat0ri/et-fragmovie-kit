# fm35.py: showcase cut. raw 240 fps clips -> graded 60 fps segments with killfeed -> one clip on music.
# Sync: every cut on a beat, every kill on a beat or half beat (footage between kills is stretched 0.8x-1.25x to get there).
# usage: py -3.12 -P fm35.py   (-P: this folder has a select.py that would shadow the stdlib module)
import json, glob, os, re, subprocess, sys, zipfile, io
import librosa
from PIL import Image, ImageDraw, ImageFont
F = os.path.dirname(os.path.abspath(__file__)); sys.path.append(F)
import gs
import demoparse as dp
VID = r'C:\Users\you\Documents\ETLegacy\legacy\videos'; CL = os.path.join(F, 'clips')
# Testi 12-30: a faster song, then a slower one (polarsoul dynamic). The slower one starts with the slow-motion rocket ride.
MUSIC = os.path.join(F, 'music', 'sample_B_build_dnb.mp3'); MUSIC2 = os.path.join(F, 'music', 'sample_A_bigbeat.mp3'); SWITCH = 's_ride'; OUT = os.path.join(CL, 'showcase_35s.mp4')
FONT = ImageFont.truetype(r'C:\Windows\Fonts\consolab.ttf', 26)
PK = zipfile.ZipFile(r'C:\Users\you\ETLegacy-vulkan\legacy\legacy_v2.86.2-175-g0c00b50.pk3')
ICON = {'Thompson': 'thompson', 'MP40': 'MP40', 'Luger': 'luger', 'Colt': 'colt', 'Silenced Colt': 'colt', 'Panzerfaust': 'panzerfaust', 'Sten': 'sten'}
LEN = {'s_decay': 1660 / 240, 's_adl': 2118 / 240, 's_86': 1544 / 240, 's_pz': 1124 / 240, 's_nwn': 1916 / 240, 's_f8': 3608 / 240, 's_ride': 1037 / 480}
CACHE = [json.load(open(f, encoding='utf-8')) for f in glob.glob(F + '/cache/*.json')]
KN = json.load(open(F + '/kill_names.json', encoding='utf-8')); RNJ = json.load(open(F + '/real_names.json', encoding='utf-8'))
CT = [(0,0,0),(1,0,0),(0,1,0),(1,1,0),(0,0,1),(0,1,1),(1,0,1),(1,1,1),(1,.5,0),(.5,.5,.5),(.75,.75,.75),(.75,.75,.75),(0,.5,0),(.5,.5,0),(0,0,.5),(.5,0,0),
      (.5,.25,0),(1,.6,.1),(0,.5,.5),(.5,0,.5),(0,.5,1),(.5,0,1),(.2,.6,.8),(.8,1,.8),(0,.4,.2),(1,0,.2),(.7,.1,.1),(.6,.2,0),(.8,.6,.2),(.6,.6,.2),(1,1,.75),(1,1,.5)]
cl = lambda s: re.sub(r'\^[^^]', '', s or '')
WHITE = (255, 255, 255)
def vis(col):
    """ET colour as shown: black would vanish without an outline (outlines are out) -> light grey; dark colours (dark red, navy) lifted until readable"""
    if sum(col) < 110: return (190, 190, 190)
    l = .3 * col[0] + .59 * col[1] + .11 * col[2]
    if l >= 105: return col
    t = (105 - l) / (255 - l)
    return tuple(int(c + (255 - c) * t) for c in col)

def runs(raw):
    out, col, i = [], WHITE, 0
    while i < len(raw):
        if raw[i] == '^' and i + 1 < len(raw) and raw[i + 1] != '^':
            col = tuple(int(v * 255) for v in CT[(ord(raw[i + 1]) - 48) & 31]); i += 2; continue
        out.append((raw[i], col)); i += 1
    return out

NC_P = os.path.join(CL, '_names.json'); NC = json.load(open(NC_P, encoding='utf-8')) if os.path.exists(NC_P) else {}
class _Done(Exception): pass
def live_names(path, want):
    """want {serverTime: [clientNum]} -> {(t, c): coloured name worn at that moment}. The gamestate only has the names at demo start."""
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

def icon(w):
    t = os.path.join(CL, '_icon%d.tga' % os.getpid());   # per process: fmraw runs several workers
    open(t, 'wb').write(PK.read('icons/iconw_%s.tga' % ICON[w]))   # Pillow chokes on these RLE tgas, ffmpeg reads them
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', t, t[:-4] + '.png'], check=True); im = Image.open(t[:-4] + '.png').convert('RGBA'); im.load()
    if im.getextrema()[3][0] == 255: im.putalpha(im.convert('L'))
    im = im.crop(im.getbbox()); h = 22
    return im.resize((max(1, im.width * h // im.height), h), Image.LANCZOS)

def draw(parts, path):
    """parts: lists of (char, colour) and icon images, left to right -> png, width"""
    d0 = ImageDraw.Draw(Image.new('RGBA', (1, 1)))
    W = 24 + sum(p.width + 24 if isinstance(p, Image.Image) else int(sum(d0.textlength(c, font=FONT) for c, _ in p)) + 1 for p in parts)
    im = Image.new('RGBA', (W, 44), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); x = 8
    for p in parts:
        if isinstance(p, Image.Image):
            im.alpha_composite(p, (int(x) + 12, (44 - p.height) // 2 + 2)); x += p.width + 24
        else:
            for c, col in p:
                dr.text((x, 8), c, font=FONT, fill=col + (255,)); x += dr.textlength(c, font=FONT)
    im.save(path); return W

def named(worn, n):
    """coloured runs for the approved name n. worn = name in the match, with colour codes"""
    if '^' in n: return runs(n)
    try: worn = worn.encode('latin1').decode('utf-8')      # demos hold utf-8 names read as latin1 (knÃ¶wn = knöwn)
    except (UnicodeError, AttributeError): pass
    rs = runs(worn or '')
    while rs and rs[0][0] == ' ': rs.pop(0)
    w = ''.join(c for c, _ in rs)
    if w.strip() == n: return rs
    p = next((i for i, (a, b) in enumerate(zip(w, n)) if a != b), min(len(w), len(n)))   # same tag, other nick: keep the tag's colours
    if p >= 3 or (p and any(not ch.isalnum() for ch in n[:p])): return rs[:p] + [(c, WHITE) for c in n[p:]]
    return [(c, WHITE) for c in n]

def frag(tag, t0, t1):
    """my kills of one frag: [{t, png (feed line: me, weapon, victim), W, mid (victim only), Wm}]
    victim = approved name (kill_names.json), tag in its ET colours, nick white, no outline (Testi 12-30)"""
    d = next(x for x in CACHE if tag in x.get('path', ''))
    kills = sorted([k for k in d['kills'] if k['attacker'] == d['pov'] and k['target'] != d['pov'] and not k['teamKill'] and t0 - 50 <= k['serverTimeMs'] <= t1 + 50], key=lambda k: k['serverTimeMs'])
    names = next((v for k, v in KN.items() if tag in k and k.endswith('|%d' % t0)), None)
    if not names or len(names) != len(kills): names = [k['targetName'].strip() for k in kills]
    rn = [r for k, v in RNJ.items() if tag in k for r in v['real'] if r]
    want = {}
    for k in kills: want.setdefault(k['serverTimeMs'], [d['pov']]).append(k['target'])
    ln = live_names(d['path'], want)
    out = []
    for i, (k, n) in enumerate(zip(kills, names)):
        t = k['serverTimeMs']
        given = '^' in n                                   # kill_names.json may carry ET colour codes: a tag given by hand, in its colours (Testi 12-30: everyone a tag, in colour)
        rs = named(ln.get((t, k['target'])) or k['targetName'], n); n = ''.join(c for c, _ in rs).strip()
        nm = ''.join(c for c, _ in rs); r = next((x for x in rn if nm.lower().endswith(x.lower())), None)
        cut = len(nm) if given or nm.endswith(' is a bot') else len(nm) - len(r) if r else max(nm.rfind(s) for s in "'|.#~*/]}> -") + 1
        if not cut:   # tag glued to the nick (RIP_ENDecstasY, nWoCupra): the tag ends where the last colour starts
            cut = max([j for j in range(1, len(rs)) if rs[j][1] != rs[j - 1][1]] or [0])
        rs = [(c, vis(col) if j < cut else WHITE) for j, (c, col) in enumerate(rs)]
        me = runs((ln.get((t, d['pov'])) or k['attackerName']).strip()); mn = ''.join(c for c, _ in me); m = re.search(r'testinat0r|tsti', mn, re.I)
        me = [(c, WHITE if m and m.start() <= j < m.end() else vis(col)) for j, (c, col) in enumerate(me)]
        p = os.path.join(CL, '_k_%s_%d_%d.png' % (tag, t0, i));   # t0 in the name: two frags of one demo overwrote each other's feed lines (radar 6-man showed the 4-man's kills)
        wn = {'Airstrike Marker': 'air strike', 'Binoculars': 'artillery', 'None': ''}.get(k['weaponName'], k['weaponName'])   # Testi 01-01: the original ET kill message, no weapon icon
        W = draw([rs, [(c, WHITE) for c in ' was killed by '], me, [(c, WHITE) for c in ("'s " + wn if wn else '') + '.']], p)
        q = os.path.join(CL, '_m_%s_%d_%d.png' % (tag, t0, i)); Wm = draw([[(c, WHITE) for c in 'You killed '], rs], q)
        out.append({'t': t, 'png': p, 'W': W, 'mid': q, 'Wm': Wm, 'name': n, 'w': k['weaponName']})
    return out

# white crosshair drawn in the edit (ET 2D is off while recording)
xh = Image.new('RGBA', (16, 16), (0, 0, 0, 0)); ImageDraw.Draw(xh).ellipse((5, 5, 10, 10), fill=(255, 255, 255, 235)); XH = os.path.join(CL, '_xh.png'); xh.save(XH)
GRADE = ('eq=contrast=1.06:saturation=0.88:gamma=1.22:brightness=0.02,colorbalance=rs=.04:bs=-.05:rm=.03:bm=-.03,split[a][b];'
         '[b]lutyuv=y=clip((val-175)*3\\,0\\,255),gblur=sigma=20[bl];[a][bl]blend=all_mode=screen:all_opacity=0.35,vignette=PI/7.5')
MID = 2.0
PUNCH = 0.045; FLASH = 0.07   # Testi 12-30 'i dont see too much of the syncing': every kill gets a short zoom punch + flash, so the beat is seen as well as heard

import math
def game_wav(files, out):
    """game sound of all segments as ONE pcm track: each segment's sound cut/padded to exactly its picture length.
    Joining the aac streams by copy left a 21 ms hole at every cut (Testi 01-01: 'mutes for 1 millisecond')."""
    import wave, numpy as np
    w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); t = 0.0; done = 0
    for f in files:
        t += float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.split()[0])
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vn', '-ac', '2', '-ar', '48000', '-f', 's16le', '-'], capture_output=True).stdout, dtype=np.int16).reshape(-1, 2)
        n = round(t * 48000) - done; x = x[:n] if len(x) >= n else np.concatenate([x, np.repeat(x[-1:] if len(x) else np.zeros((1, 2), np.int16), n - len(x), axis=0)])
        w.writeframes(x.tobytes()); done += n
    w.close(); return out

def segment(i, avi, S0, a, b, kills, speed=1.0, pov=True, allpre=False, fps=240, hold=0.0, notes=(), warp=None, carry=(), vol=1.0, flash0=False, cutin=0.0, cutout=0.0, pulse=(), shake=(), tilt=0.0):
    """source window [a, b] ms servertime of raw clip avi (which starts at S0) -> seg_i.mp4
    warp: [(source s, output s)] keypoints from the window start; footage and game sound are stretched piecewise between them"""
    out = os.path.join(CL, '_seg%02d.mp4' % i); n = max(1, round(fps / 60 * speed))   # blend n source frames -> 60 fps at this speed
    inputs = ['-ss', '%.4f' % ((a - S0) / 1000), '-t', '%.4f' % ((b - a) / 1000), '-i', os.path.join(VID, avi + '.avi')]
    def W(s):
        if not warp: return s / speed
        for (s0, o0), (s1, o1) in zip(warp, warp[1:]):
            if s <= s1: return o0 + (s - s0) * (o1 - o0) / (s1 - s0)
        return warp[-1][1]
    D = W((b - a) / 1000); pad = ',tpad=stop_mode=clone:stop_duration=%.3f' % hold if hold else ''   # hold = freeze on the last frame
    pre = ''
    if warp:
        e = '%.5f' % warp[-1][1]
        for (s0, o0), (s1, o1) in reversed(list(zip(warp, warp[1:]))):
            e = 'if(lt(T,%.5f),%.5f+(T-%.5f)*%.6f,%s)' % (s1, o0, s0, (o1 - o0) / (s1 - s0), e)
        pre = "setpts='(%s)/TB',fps=%d," % (e, fps)
    hit = sorted(set(W((k['t'] - a) / 1000) for k in kills if a <= k['t'] <= b)); punch = ''
    fx = ['gte(on/60,%.3f)*exp(-11*(on/60-%.3f))' % (t, t) for t in hit]
    fx += ['0.5*gte(on/60,%.3f)*exp(-9*(on/60-%.3f))' % (t, t) for t in pulse]   # bar lines of the music
    if cutin: fx.append('%.2f*exp(-13*on/60)' % cutin)                       # scene comes in with a small zoom pop and flash (cuts are on beats)
    if cutout: fx.append('%.2f*exp(-16*(%.3f-on/60))' % (cutout, D + hold))  # and goes out into the flash of the next one
    if fx:
        e = '+'.join(fx)
        punch = ",zoompan=z='1+%.3f*(%s)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1920x1080:fps=60,eq=brightness='%.3f*(%s)':eval=frame" % (PUNCH, e, FLASH, e.replace('on/60', 't'))
    if cutin or cutout:   # whip blur over the cut: the scenes smear into each other (Testi 01-01: smoother transitions)
        punch += ",avgblur=sizeX=34:sizeY=3:enable='%s'" % '+'.join((['lt(t,0.067)'] if cutin else []) + (['gte(t,%.3f)' % (D + hold - 0.085)] if cutout else []))
    if shake:   # the picture jolts on a blast, or on the kill that ends a spree (Testi 01-01: not on every kill, frags must stay readable)
        sx = lambda ph: '+'.join('%d*sin(95*(t-%.3f)+%s)*exp(-8*(t-%.3f))*gte(t,%.3f)' % (amp, t_, ph, t_, t_) for t_, amp in shake)
        punch += ",crop=w=iw-64:h=ih-64:x='32+%s':y='32+%s',scale=1920:1080:flags=bicubic" % (sx('0'), sx('1.3'))
    if tilt: punch += ",rotate='%.4f*(t/%.3f-0.5)':ow=iw:oh=ih,crop=iw*0.88:ih*0.88,scale=1920:1080:flags=bicubic" % (math.radians(2 * tilt), D + hold)   # slow dutch tilt over a cam shot (Testi 01-01, after Requiem)
    fc = ['[0:v]%stmix=frames=%d,framestep=%d,setpts=N/60/TB,%s%s%s[v0]' % (pre, n, n, GRADE, pad, punch)]; cur = 'v0'
    if flash0: fc[0] = fc[0][:-4] + ',fade=t=in:st=0:d=0.22:color=white[v0]'   # cut in with a white flash (intro)
    if pov:
        inputs += ['-i', XH]; fc.append('[%s][1:v]overlay=952:532[vx]' % cur); cur = 'vx'
    nin = [2 if pov else 1]
    def png(p):
        inputs.extend(['-loop', '1', '-t', '40', '-i', p]); nin[0] += 1; return '[%d:v]' % (nin[0] - 1)
    shown = [k for k in kills if k['t'] <= b]
    first = min([W((k['t'] - a) / 1000) for k in shown if k['t'] >= a] + [9.0]); tc = min(1.3, first - 0.15)
    for j, k in enumerate(carry if tc > 0.4 else ()):   # the feed of the frag before stays a moment over the run-up, so there is time to read it (Testi 12-30)
        fc.append('%sformat=rgba,fade=out:st=%.3f:d=0.25:alpha=1[c%d]' % (png(k['png']), tc - 0.25, j))
        fc.append("[%s][c%d]overlay=48:%d:enable='lt(t,%.3f)'[d%d]" % (cur, j, 40 + j * 34, tc, j)); cur = 'd%d' % j
    for j, k in enumerate(shown):
        t = 0.0 if (allpre or k['t'] < a) else W((k['t'] - a) / 1000)
        fc.append('%sformat=rgba,fade=in:st=%.3f:d=0.10:alpha=1[k%d]' % (png(k['png']), t, j))
        fc.append("[%s][k%d]overlay=48:%d:enable='gte(t,%.3f)'[p%d]" % (cur, j, 40 + j * 34, t, j)); cur = 'p%d' % j
        if t > 0 and sum(x['t'] == k['t'] for x in shown) == 1:   # victim name in the middle for a moment; not for several kills in one blast (Testi 12-30)
            later = [W((x['t'] - a) / 1000) for x in shown if x['t'] > k['t']]
            end = min([t + MID] + later)
            fc.append('%sformat=rgba,fade=in:st=%.3f:d=0.06:alpha=1,fade=out:st=%.3f:d=0.15:alpha=1[m%d]' % (png(k['mid']), t, end - 0.15, j))
            fc.append("[%s][m%d]overlay=%d:640:enable='between(t,%.3f,%.3f)'[q%d]" % (cur, j, (1920 - k['Wm']) // 2, t, end, j)); cur = 'q%d' % j
    for j, nt in enumerate(notes):   # caption/arrow pictures over the freeze: (png, from second, optional until second)
        p, at = nt[:2]; en = 'between(t,%.3f,%.3f)' % (at, nt[2]) if len(nt) > 2 else 'gte(t,%.3f)' % at
        fc.append('%sformat=rgba,fade=in:st=%.3f:d=0.12:alpha=1[n%d]' % (png(p), at, j))
        fc.append("[%s][n%d]overlay=0:0:enable='%s'[w%d]" % (cur, j, en, j)); cur = 'w%d' % j
    if warp:
        m = len(warp) - 1; ap = ['[0:a]asplit=%d%s' % (m, ''.join('[x%d]' % j for j in range(m)))]
        for j, ((s0, o0), (s1, o1)) in enumerate(zip(warp, warp[1:])):
            r_ = (s1 - s0) / (o1 - o0); L_ = o1 - o0; pr = min(0.08, s0)   # atempo swallows its first ~30 ms: feed it 80 ms extra on both sides and cut that off after (Testi 01-01: sound dropped out for a moment at every speed change)
            spam_ = any(any(w in k.get('w', '') for w in ('Panzer', 'Bazooka', 'GPG40', 'M7', 'Grenade', 'Airstrike', 'Binoc', 'Mortar', 'Artillery', 'Dynamite', 'Landmine', 'Satchel')) for k in kills)
            if r_ >= 0.7 or not spam_:   # bullet frags: the sound stretches with the picture, every hit on its frame. Only blasts are never stretched (Testi 01-01: "ik wilde alleen niet rekken met spam kills")
                tp_ = []; q_ = r_
                while q_ < 0.5: tp_.append('atempo=0.5'); q_ /= 0.5
                tp_.append('atempo=%.5f' % q_)
                ap.append('[x%d]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,%s,atrim=start=%.4f,asetpts=PTS-STARTPTS,apad=whole_dur=%.4f,atrim=0:%.4f[y%d]' % (j, s0 - pr, s1 + 0.08, ','.join(tp_), pr / r_, L_, L_, j))
            else:   # a blast slower than 0.7x: never stretched (it ruins the music) and never run on past s1 (the next piece plays that again: two hit sounds for one hit, Testi 01-01). First half of the real sound at the start (the hit that opens the piece), second half at the end (the shot into the next hit), quiet in between
                h_ = (s1 - s0) / 2
                ap.append('[x%d]asplit=2[xa%d][xb%d];[xa%d]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=out:st=%.4f:d=0.04,apad=whole_dur=%.4f,atrim=0:%.4f[ya%d];[xb%d]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=in:st=0:d=0.04[yb%d];[ya%d][yb%d]concat=n=2:v=0:a=1,apad=whole_dur=%.4f,atrim=0:%.4f[y%d]'
                          % (j, j, j, j, s0, s0 + h_, max(0.0, h_ - 0.04), L_ - h_, L_ - h_, j, j, s1 - h_, s1, j, j, j, L_, L_, j))
        afc = ';'.join(ap) + ';' + ''.join('[y%d]' % j for j in range(m)) + 'concat=n=%d:v=0:a=1,aresample=48000,apad[au]' % m
    else:
        tempo = {1.0: '', 0.5: 'atempo=0.5,', 0.25: 'atempo=0.5,atempo=0.5,'}.get(speed) if speed <= 1 else 'atempo=2.0,' * int(math.log2(speed)) + 'atempo=%.4f,' % (speed / 2 ** int(math.log2(speed)))
        if speed < 1:   # slow motion: game sound at real speed, delayed so the first blast is on its picture
            k0 = min([(k['t'] - a) / 1000 for k in kills if a <= k['t'] <= b] + [0.0]) if any(a <= k['t'] <= b for k in kills) else 0.0
            tempo = 'adelay=%d:all=1,' % round(k0 * (1 / speed - 1) * 1000) if k0 > 0.01 else ''
        afc = '[0:a]%svolume=%.2f,aresample=48000,apad[au]' % (tempo if tempo is not None else 'atempo=%.4f,' % speed, vol)
    cmd = ['ffmpeg', '-y', '-v', 'error', *inputs, '-filter_complex', ';'.join(fc) + ';' + afc, '-map', '[%s]' % cur, '-map', '[au]',
           '-t', '%.4f' % (D + hold), '-c:v', 'libx264', '-preset', 'medium', '-crf', '14', '-pix_fmt', 'yuv420p', '-r', '60', '-c:a', 'aac', '-b:a', '256k', out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-1500:]
    return out, D + hold

def note(name, lines):
    # arrow to the engineer who survived the 4-man panzer and keeps building, plus the punchline (Testi 12-30)
    im = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0)); dr = ImageDraw.Draw(im); f = ImageFont.truetype(r'C:\Windows\Fonts\consolab.ttf', 34)
    dr.line((1010, 255, 800, 372), fill=(255, 255, 255, 255), width=5); dr.polygon([(782, 382), (822, 378), (808, 350)], fill=(255, 255, 255, 255))
    for j, s in enumerate(lines): dr.text((1030, 215 + j * 46), s, font=f, fill=(255, 255, 255, 255))
    p = os.path.join(CL, name); im.save(p); return p
N1 = note('_n1.png', ['4 man panzer.']); N2 = note('_n2.png', ['4 man panzer.', '4 useless kills.'])

# beat grid, shifted so the music starts on its first beat at 0
def beatgrid(f):
    y, sr = librosa.load(f, sr=None); tempo, bt = librosa.beat.beat_track(y=y, sr=sr); B = list(librosa.frames_to_time(bt, sr=sr)); per = (B[-1] - B[0]) / (len(B) - 1)
    rms = librosa.feature.rms(y=y)[0]; loud = lambda t: rms[int(t * sr / 512):int((t + 1.0) * sr / 512)].mean()
    B = [t for t in B if t >= next(x for x in B if loud(x) > 0.5 * sorted(rms)[int(len(rms) * 0.8)])]   # skip a quiet intro: start on the first loud beat (sample B builds for 15 s, nothing to sync to)
    return [x - B[0] for x in B] + [B[-1] - B[0] + per * (j + 1) for j in range(60)], per, B[0]
halves = lambda bs: sorted(bs + [(p + q) / 2 for p, q in zip(bs, bs[1:])])
BEATS, PER, M0 = beatgrid(MUSIC); HALF = halves(BEATS); SW = None
def beat_after(t): return next(x for x in BEATS if x >= t - 1e-6)
def near(grid, t): return min(grid, key=lambda x: abs(x - t))
LO, HI = 0.8, 1.25   # how far footage between two kills may be stretched (output/source)

PZ = 1946660
shots = [  # raw clip, S0, frag kills, tail after the last kill, min run-up, extras
    dict(avi='s_decay', S0=792075 - 2300, k=frag('2026-10-23-222457', 792075, 795000), tail=1200),
    dict(avi='s_adl', S0=931420 - 2300, k=frag('2026-12-29-160522', 931420, 936260), tail=1200),
    dict(avi='s_pz', S0=PZ - 3000, k=frag('2026-11-10-212933', PZ, PZ), tail=350, lead=1.6),
    # freecam: ride behind the rocket in slow motion, through the window, then swing onto the bodies (Testi 12-30)
    dict(avi='s_ride', S0=PZ - 760, k=frag('2026-11-10-212933', PZ, PZ), tail=0, lead=2.3, speed=0.25, pov=False, fps=480, clamp=20, nokills=True, vol=0.0),   # no rocket sound on the ride; the blast after it stays (Testi 12-30)
    dict(avi='s_ride', S0=PZ - 760, k=frag('2026-11-10-212933', PZ, PZ), tail=1350, speed=0.5, pov=False, fps=480, fixed=PZ - 1, caption=True),
    dict(avi='s_nwn', S0=1469200 - 2300, k=frag('2026-12-28-200312', 1469200, 1473200), tail=1200),
    dict(avi='s_f8', S0=1205775 - 2300, k=frag('2026-12-17-175222', 1205775, 1216825), tail=700, upto=3),   # first three kills
    dict(avi='s_f8', S0=1205775 - 2300, k=frag('2026-12-17-175222', 1205775, 1216825), tail=1700, anchor=3),  # jump cut to the fourth (8 s of nothing between)
]
segs, pos, log, prev = [], 0.0, [], None
for i, s in enumerate(shots):
    if SW is None and s['avi'] == SWITCH:   # second song: its first beat sits on this cut
        b2, PER, M2 = beatgrid(MUSIC2); SW = pos; BEATS = [x for x in BEATS if x < pos - 0.01] + [pos + x for x in b2]; HALF = halves(BEATS)
    k = s['k']; sp = s.get('speed', 1.0); anc = k[s.get('anchor', 0)]['t']; last = k[s['upto'] - 1]['t'] if 'upto' in s else k[-1]['t']
    lead = beat_after(pos + s.get('lead', 1.1)) - pos                  # run-up = whole beats, so the first kill lands on a beat
    a = s['fixed'] if 'fixed' in s else max(s['S0'] + s.get('clamp', 300), anc - lead * 1000 * sp)
    kk = [] if s.get('nokills') else k[:s['upto']] if 'upto' in s else k
    hold, notes, warp, hits = 0.0, (), None, []
    if sp == 1.0:
        warp = [(0.0, 0.0)]
        for kt in sorted(set(x['t'] for x in kk if a < x['t'] <= last)):
            s1 = (kt - a) / 1000; ps, po = warp[-1]; tgt = po + (s1 - ps)          # natural time, unless a beat is in reach
            for grid in (BEATS, HALF):
                g = near(grid, pos + tgt) - pos
                if g > po and LO <= (g - po) / (s1 - ps) <= HI: tgt = g; break
            warp.append((s1, tgt)); hits.append(pos + tgt)
        ps, po = warp[-1]; end = beat_after(pos + po + s['tail'] / 1000 - 0.15) - pos   # cut on a beat
        b = min(a + (ps + end - po) * 1000, s['S0'] + LEN[s['avi']] * 1000 - 40)
        warp.append(((b - a) / 1000, po + (b - a) / 1000 - ps))
    else:
        b = last + s['tail']; D0 = (b - a) / 1000 / sp
        if s.get('caption'):   # freeze, both caption lines and the cut on beats
            c1 = beat_after(pos + D0 + 0.1) - pos; c2 = c1 + 2 * PER; hold = beat_after(pos + c2 + 3 * PER - 0.05) - pos - D0; notes = ((N1, c1), (N2, c2))
            hits += [pos, pos + c1, pos + c2]
    f, d = segment(i, s['avi'], s['S0'], a, b, kk, sp, s.get('pov', True), False, s.get('fps', 240), hold, notes, warp,
                   (), s.get('vol', 1.0))   # Testi 12-30: the feed ends with its own scene, no carry-over into the next frag
    prev = s
    log.append('%d %-8s cut %.2f (off beat %+.3f) len %.2f | hits: %s' % (i, s['avi'], pos, pos - near(BEATS, pos), d,
               '  '.join('%.2f (beat %+.3f, half %+.3f)' % (h, h - near(BEATS, h), h - near(HALF, h)) for h in hits)))
    if warp: log.append('     stretch: ' + ' '.join('%.2f' % ((o1 - o0) / (s1 - s0)) for (s0, o0), (s1, o1) in zip(warp, warp[1:])))
    segs.append(f); pos += d
n = len(segs); ins = []
for f in segs: ins += ['-i', f]
fc = ''.join('[%d:v][%d:a]' % (i, i) for i in range(n)) + 'concat=n=%d:v=1:a=1[v0][g0];' % n
fc += '[v0]fade=in:d=0.25,fade=out:st=%.3f:d=0.8[v];[g0]volume=0.95[g];[%d:a]atrim=%.4f:%.4f,asetpts=PTS-STARTPTS,afade=out:st=%.3f:d=0.05[m1];[%d:a]atrim=start=%.4f,asetpts=PTS-STARTPTS[m2];[m1][m2]concat=n=2:v=0:a=1,volume=0.6,afade=out:st=%.3f:d=1.2[m];[g][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]' % (pos - 0.8, n, M0, M0 + SW, SW - 0.05, n + 1, M2, pos - 1.2)
r = subprocess.run(['ffmpeg', '-y', '-v', 'error', *ins, '-i', MUSIC, '-i', MUSIC2, '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-t', '%.3f' % pos,
                    '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '256k', '-movflags', 'faststart', OUT], capture_output=True, text=True)
print(r.returncode, r.stderr[-600:]); print('music 1 starts at', round(M0, 2), 'music 2 at', round(M2, 2)); print('song switch at', round(SW, 2), 'total', round(pos, 2)); print('\n'.join(log))

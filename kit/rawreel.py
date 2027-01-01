"""rawreel.py: review reel. Every recorded frag back to back, untouched footage: no grade, no music, no speed changes.
Kill feed top left, victim name in the middle, game sound, frag id bottom left. Show this before any editing: picking is easier on video.
usage: py rawreel.py [cut.json] [F001 F002 ...]   ->  <work>/clips/raw_all_frags.mp4 + .txt with timecodes
Each frag in cut.json needs: id, demo, t0, t1 and, once recorded, take (avi name without .avi) and S0 (server ms where the take starts).
Optional per frag: fps (240), pre (ms shown before the first kill), names (list to show instead of the worn names),
tail {take, S0}: second take of a frag longer than one 2 GB file."""
import json, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
from config import C, VID, WORK
import killfeed as kf
CL = kf.CL; LAB = ImageFont.truetype(C.get('font', r'C:\Windows\Fonts\consolab.ttf'), 20); XH = kf.crosshair()
probe = lambda f, e: subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_entries', e, '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.strip().split('\n')[0].strip(',')

if __name__ == '__main__':
    args = sys.argv[1:]; src = next((a for a in args if a.endswith('.json')), os.path.join(WORK, 'cut.json')); only = {a for a in args if not a.endswith('.json')}
    segs, toc, pos = [], [], 0.0
    for m in json.load(open(src, encoding='utf-8')):
        if not m.get('take') or (only and m['id'] not in only): continue
        avi = os.path.join(VID, m['take'] + '.avi'); fps = m.get('fps', 240); length = int(probe(avi, 'stream=nb_frames') or 0) / fps
        out = os.path.join(CL, '_raw_%s_%d.mp4' % (m['id'], m['t0'])); kills = kf.lines(m['demo'], m['t0'], m['t1'], m.get('names'))
        pre = m.get('pre', 7000 if 'irstrike' in m.get('weapons', '') or 'inocular' in m.get('weapons', '') else 2500)
        a = max(m['S0'] + 300, (kills[0]['t'] if kills else m['t0']) - pre); b = (kills[-1]['t'] if kills else m['t1']) + 2500    # the first frames of a take are the limbo map
        tl = m.get('tail'); seam = tl['S0'] + 1500 if tl and b > tl['S0'] + 1500 else None
        if not seam: b = min(b, m['S0'] + length * 1000 - 100)
        D = (b - a) / 1000; label = '%s  %dk  %s  %s' % (m['id'], len(kills), m.get('weapons', ''), m.get('map', ''))
        if not (os.path.exists(out) and os.path.getsize(out) > 100000):
            lab = Image.new('RGBA', (1100, 30), (0, 0, 0, 0)); ImageDraw.Draw(lab).text((4, 3), label, font=LAB, fill=(255, 255, 255, 200)); lp = os.path.join(CL, '_lab_%s.png' % m['id']); lab.save(lp)
            inp = ['-ss', '%.4f' % ((a - m['S0']) / 1000), '-t', '%.4f' % (((seam or b) - a) / 1000), '-i', avi, '-i', XH, '-i', lp]
            fc = ['[%s]framestep=%d,setpts=N/60/TB[v0]' % ('vc' if seam else '0:v', max(1, fps // 60)), '[v0][1:v]overlay=952:532[vx]', '[vx][2:v]overlay=40:1030[vl]']; cur = 'vl'; nin = 3
            for j, k in enumerate(kills):                       # feed line stays from its kill to the end of the frag
                inp += ['-loop', '1', '-t', '%.3f' % (D + 1), '-i', k['png']]
                fc.append("[%s][%d:v]overlay=48:%d:enable='gte(t,%.3f)'[p%d]" % (cur, nin, 40 + j * 34, max(0.0, (k['t'] - a) / 1000), j)); cur = 'p%d' % j; nin += 1
            for j, k in enumerate(kills):                       # victim name in the middle for 2 s; not for several kills in one blast
                if sum(x['t'] == k['t'] for x in kills) > 1: continue
                t = max(0.0, (k['t'] - a) / 1000); end = min([t + 2.0] + [(x['t'] - a) / 1000 for x in kills if x['t'] > k['t']])
                inp += ['-loop', '1', '-t', '%.3f' % (D + 1), '-i', k['mid']]
                fc.append("[%s][%d:v]overlay=%d:640:enable='between(t,%.3f,%.3f)'[q%d]" % (cur, nin, (1920 - k['Wm']) // 2, t, end, j)); cur = 'q%d' % j; nin += 1
            if seam:                                            # switch to the second take halfway through the overlap
                inp += ['-ss', '%.4f' % ((seam - tl['S0']) / 1000), '-t', '%.4f' % ((b - seam) / 1000), '-i', os.path.join(VID, tl['take'] + '.avi')]
                fc.insert(0, '[0:v][0:a][%d:v][%d:a]concat=n=2:v=1:a=1[vc][ac]' % (nin, nin))
            r = subprocess.run(['ffmpeg', '-y', '-v', 'error', *inp, '-filter_complex', ';'.join(fc) + ';[%s]aresample=48000,apad[au]' % ('ac' if seam else '0:a'), '-map', '[%s]' % cur, '-map', '[au]', '-t', '%.4f' % D,
                                '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '60', '-c:a', 'aac', '-b:a', '192k', out + '.tmp.mp4'], capture_output=True, text=True)
            assert r.returncode == 0, (m['id'], r.stderr[-1200:])
            os.replace(out + '.tmp.mp4', out)
        D = float(probe(out, 'format=duration') or D)
        segs.append(out); toc.append('%d:%02d %s' % (pos // 60, pos % 60, label)); pos += D; print(toc[-1], '%.1fs' % D, flush=True)
    assert segs, 'no frag in %s has a take yet' % src
    lst = os.path.join(CL, '_raw_list.txt'); open(lst, 'w').write(''.join("file '%s'\n" % s.replace('\\', '/') for s in segs))
    reel = os.path.join(CL, 'raw_all_frags.mp4' if not only else 'raw_test.mp4')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', reel], check=True)
    open(reel[:-4] + '.txt', 'w', encoding='utf-8').write('\n'.join(toc) + '\n'); print('OUT', reel, '%.0f s' % pos)

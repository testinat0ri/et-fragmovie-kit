"""join.py: join rendered segments into one file without the picture creeping off the sound.
Two traps of 'ffmpeg -f concat -c copy' on segments that carry aac sound:
  - every cut pushes the picture about 1.7 ms later than a separate music track (0.28 s after 170 cuts);
  - the aac streams leave a 21 ms hole at every cut.
So: the picture is joined alone, each file at exactly its own length, and the game sound is rebuilt as ONE pcm track.
usage: py join.py <out.mp4> <seg1.mp4> <seg2.mp4> ...
import: join(files, out) -> (picture s, sound s);  game_wav(files, wav) for your own mix with music (see examples/)."""
import os, subprocess, sys, wave
import numpy as np

def vdur(f):
    return float(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout.split()[0].strip(','))

def game_wav(files, out):
    """sound of all segments as one 48 kHz track: each segment's sound cut or padded to exactly its picture length"""
    w = wave.open(out, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); t = 0.0; done = 0
    for f in files:
        t += vdur(f)
        x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-vn', '-ac', '2', '-ar', '48000', '-f', 's16le', '-'], capture_output=True).stdout, dtype=np.int16).reshape(-1, 2)
        n = round(t * 48000) - done; x = x[:n] if len(x) >= n else np.concatenate([x, np.repeat(x[-1:] if len(x) else np.zeros((1, 2), np.int16), n - len(x), axis=0)])
        w.writeframes(x.tobytes()); done += n
    w.close(); return out

def picture(files, out):
    """picture only, by copy (all segments need the same encoder settings)"""
    lst = out + '.txt'; open(lst, 'w').write(''.join("file '%s'\nduration %.6f\n" % (os.path.abspath(f).replace('\\', '/'), vdur(f)) for f in files))
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-an', '-c', 'copy', out], check=True); os.remove(lst); return out

def join(files, out):
    v = picture(files, out + '.v.mp4'); a = game_wav(files, out + '.a.wav')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', v, '-i', a, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-movflags', 'faststart', out], check=True)
    os.remove(v); os.remove(a); want = sum(vdur(f) for f in files); got = vdur(out)
    assert abs(got - want) < 0.02, 'picture %.3f s, segments add up to %.3f s' % (got, want)   # the check: fails when a cut shifts the picture
    return got, want

if __name__ == '__main__':
    if len(sys.argv) < 3: print(__doc__)
    else: print('OUT %s  picture %.3f s, segments %.3f s' % ((sys.argv[1],) + join(sys.argv[2:], sys.argv[1])))

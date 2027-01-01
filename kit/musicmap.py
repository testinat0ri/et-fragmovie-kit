# musicmap.py: beat grid + structure of a track: tempo, bar energy, drops (Testi 12-31: sync shots to the music like polarsoul)
# usage: py musicmap.py <track.mp3> [bpm_low bpm_high]   (default 150-185; give the range your track is in, a wide range finds half or double tempo)  -> <track>.map.json  {per, beats[], bars[{t, e, lo}], drops[t], builds[[t0,t1]]}
import sys, json, numpy as np, librosa
p = sys.argv[1]; y, sr = librosa.load(p, sr=22050, mono=True)
# these are electronic tracks with one fixed tempo: fit one grid (period + phase) to the onset envelope instead of trusting a beat tracker
H = 128; oe = librosa.onset.onset_strength(y=y, sr=sr, hop_length=H); ot = np.arange(len(oe)) * H / sr; oe = oe / oe.max()
def fit(per):   # best phase and score of a click grid with this beat period
    best = (-1, 0)
    for phs in np.arange(0, per, 0.004):
        idx = np.round((np.arange(phs, ot[-1], per)) * sr / H).astype(int); idx = idx[idx < len(oe)]; sc = float(oe[idx].mean())
        if sc > best[0]: best = (sc, phs)
    return best
cands = [(fit(60 / b), b) for b in np.arange(float(sys.argv[2]) if len(sys.argv) > 3 else 150, (float(sys.argv[3]) if len(sys.argv) > 3 else 185) + 0.01, 0.25)]; (sc, phs), bpm = max(cands)
for b in np.arange(bpm - 0.3, bpm + 0.3, 0.02):   # fine tune: a 0.1 bpm error is 0.1 s off after three minutes
    r = fit(60 / b)
    if r[0] > sc: (sc, phs), bpm = r, b
per = 60 / bpm; bt = np.arange(phs, len(y) / sr, per)
S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512)) ** 2; fr = librosa.fft_frequencies(sr=sr, n_fft=2048); ft = librosa.frames_to_time(np.arange(S.shape[1]), sr=sr, hop_length=512)
full = S.sum(0); low = S[fr < 150].sum(0)
# downbeat phase: the beat phase (0..3) whose beats carry most low energy (kick on 1)
def at(env, t0, t1): m = (ft >= t0) & (ft < t1); return float(env[m].mean()) if m.any() else 0.0
mid = S[(fr > 180) & (fr < 4000)].sum(0)
# bar phase: kick (low) on 1, snare (mid) on 2 and 4
ph = max(range(4), key=lambda k: sum(at(low, t, t + per * 0.3) for t in bt[k::4]) / (low.mean() * len(bt[k::4])) + sum(at(mid, t, t + per * 0.3) for t in list(bt[k + 1::4]) + list(bt[k + 3::4])) / (mid.mean() * 2 * len(bt[k + 1::4])))
bars = [dict(t=float(t), e=at(full, t, t + 4 * per), lo=at(low, t, t + 4 * per)) for t in bt[ph::4]]
E = np.array([b['e'] for b in bars]); L = np.array([b['lo'] for b in bars]); En = E / E.max(); Ln = L / (L.max() or 1)
drops = [bars[i]['t'] for i in range(2, len(bars) - 1) if Ln[i] > 0.45 and Ln[i] > 2.2 * max(1e-9, Ln[max(0, i - 2):i].mean()) and Ln[i + 1] > 0.35]
builds = []; i = 0
while i < len(bars):   # quiet stretches (low end gone) = build-up / breakdown
    if Ln[i] < 0.2:
        j = i
        while j < len(bars) and Ln[j] < 0.2: j += 1
        if j - i >= 4: builds.append([bars[i]['t'], bars[min(j, len(bars) - 1)]['t']])
        i = j
    else: i += 1
json.dump(dict(per=per, bpm=60 / per, fit=sc, bar0=float(bt[ph]), beats=[float(x) for x in bt], bars=bars, drops=drops, builds=builds, dur=float(len(y) / sr)), open(p.rsplit('.', 1)[0] + '.map.json', 'w'))
print(p.split('\\')[-1], 'bpm %.2f fit %.3f bar0 %.3f' % (60 / per, sc, bt[ph]), 'bars', len(bars), 'dur %.0f' % (len(y) / sr))
print(' energy per bar (0-9): ' + ''.join(str(min(9, int(x * 10))) for x in En))
print(' low end per bar     : ' + ''.join(str(min(9, int(x * 10))) for x in Ln))
print(' drops at', [round(d, 1) for d in drops]); print(' quiet/build', [[round(a), round(b)] for a, b in builds])

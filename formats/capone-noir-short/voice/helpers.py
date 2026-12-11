# Per-line cleanup helpers copied from earth-full/voice/assemble.py (chunk gate + fades).
import numpy as np
def chunks(a, sr):
    w = int(.01 * sr); env = np.sqrt(np.convolve(a ** 2, np.ones(w) / w, "same")); peak = env.max()
    on = env > max(peak * 10 ** (-42 / 20), 10 ** (-56 / 20)); pad = int(.09 * sr)
    on = np.convolve(on.astype(float), np.ones(2 * pad + 1), "same") > 0
    idx = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); out = list(zip(idx[::2], idx[1::2]))
    rms = lambda s, e: np.sqrt(np.mean(a[s:e] ** 2))
    def hf(s, e):
        X = np.abs(np.fft.rfft(a[s:e])); f = np.fft.rfftfreq(e - s, 1 / sr); return X[f > 2500].sum() / X.sum()
    ref = max(rms(*c) for c in out)
    return [c for c in out if not (rms(*c) < .15 * ref or (rms(*c) < .25 * ref and hf(*c) < .1)) and (c[1] - c[0]) / sr >= .06]
def fade(x, sr, ms=12):
    n = min(int(ms / 1000 * sr), len(x) // 2); r = np.linspace(0, 1, n); x = x.copy(); x[:n] *= r; x[-n:] *= r[::-1]; return x

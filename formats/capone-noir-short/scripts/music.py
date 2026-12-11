"""Re-cut the 1920s cue to the narration (TZ 5.4): the cue's own accents land on the anchors —
the hit on «50 000», the clock-tick section after it, the build that breaks off right before Lustig's line (only ticks
under it), the warm resolution on «5 000», the trumpet afterwards and the final chord on the last phrase.
Cuts follow the cue's accent grid (0.62 s + k*1.2 s) with 40 ms crossfades; any remainder is absorbed by at most ±3 %
tempo change (ffmpeg atempo); larger remainders fall back to a crossfaded off-grid cut."""
import subprocess, numpy as np, soundfile as sf

SR = 48000; GRID0, ACC = .62, 1.2; XF = int(.04 * SR)
SEC = dict(intro=(0., 21.03), hit=(21.03, 25.02), ticks=(25.02, 33.03), build=(33.03, 42.15), res=(42.23, 50.62), trumpet=(50.62, 58.03), chord=(58.03, 62.0))


def load(path):
    raw = subprocess.check_output(['ffmpeg', '-v', 'error', '-i', path, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'])
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def seg(m, a, b): return m[int(a * SR):int(b * SR)].copy()


def join(parts):
    out = parts[0]
    for p in parts[1:]:
        if len(out) < XF or len(p) < XF: out = np.concatenate([out, p]); continue
        r = np.linspace(0, 1, XF, dtype=np.float32)[:, None]
        out = np.concatenate([out[:-XF], out[-XF:] * (1 - r) + p[:XF] * r, p[XF:]])
    return out


def stretch(x, f):
    """Change length by factor f (0.97..1.03) with atempo (tempo = 1/f)."""
    if abs(f - 1) < 1e-3: return x
    p = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-i', '-', '-af', f'atempo={1 / f:.5f}', '-f', 'f32le', '-'],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True).stdout
    return np.frombuffer(p, np.float32).reshape(-1, 2).copy()


def fit(m, name, target, keep_head=2.4, keep_tail=2.4):
    """Section `name` re-cut to `target` seconds: drop or repeat whole accent cells in the middle, then <=3 % stretch."""
    a, b = SEC[name]; L = b - a
    if target <= .05: return np.zeros((0, 2), np.float32)
    n = round((L - target) / ACC)
    mid0 = GRID0 + ACC * np.ceil((a + keep_head - GRID0) / ACC)                # first grid point after the kept head
    if n > 0:                                                             # remove n cells from the middle
        n = min(n, int((b - keep_tail - mid0) // ACC)) if b - keep_tail > mid0 else 0
        parts = [seg(m, a, mid0), seg(m, mid0 + n * ACC, b)] if n > 0 else [seg(m, a, b)]
    elif n < 0:                                                           # repeat cells from the middle
        cell = seg(m, mid0, mid0 + 2 * ACC); parts = [seg(m, a, mid0)] + [cell] * ((-n + 1) // 2) + [seg(m, mid0, b)]
    else: parts = [seg(m, a, b)]
    x = join(parts); f = target / (len(x) / SR)
    if abs(f - 1) <= .03: x = stretch(x, f)
    if len(x) / SR > target: x = x[:int(target * SR)]; x[-XF:] *= np.linspace(1, 0, XF)[:, None]
    elif len(x) / SR < target: x = np.concatenate([x, np.zeros((int(target * SR) - len(x), 2), np.float32)])
    return x


def build(path, a50, a_line, a_after, a5k, a_final, end, out):
    """a50: «50 000»; a_line: Lustig's line starts (music breaks just before); a_after: line over; a5k: «5 000»;
    a_final: last phrase accent (final chord); end: film length."""
    m = load(path); pre = .25                                             # accents land slightly before the word
    parts = []
    t0 = a50 - pre; parts.append(fit(m, 'intro', t0, keep_tail=4.8))
    build_len = SEC['build'][1] - SEC['build'][0]
    hit_len = SEC['hit'][1] - SEC['hit'][0]
    b_start = a_line - .35 - build_len
    if b_start < t0 + hit_len:                                            # not enough room: shorten the build from its start
        build_len = max(3.6, a_line - .35 - (t0 + hit_len)); b_start = a_line - .35 - build_len
    parts.append(seg(m, *SEC['hit']))
    parts.append(fit(m, 'ticks', b_start - (t0 + hit_len)))
    bs = SEC['build'][1] - build_len; parts.append(seg(m, bs, SEC['build'][1]))
    gap = (a5k - pre) - (a_line - .35)
    parts.append(np.zeros((int(max(0, gap) * SR), 2), np.float32))      # silence under Lustig's line (ticks come from SFX)
    rt = a_final - pre - (a5k - pre); rlen = SEC['res'][1] - SEC['res'][0]; tlen = SEC['trumpet'][1] - SEC['trumpet'][0]
    k = rt / (rlen + tlen)
    parts.append(fit(m, 'res', rlen * k)); parts.append(fit(m, 'trumpet', rt - rlen * k))
    ch = seg(m, *SEC['chord']); parts.append(ch)
    x = join(parts); n = int(end * SR)
    x = x[:n] if len(x) >= n else np.concatenate([x, np.zeros((n - len(x), 2), np.float32)])
    fo = int(1.2 * SR); x[-fo:] *= np.linspace(1, 0, fo)[:, None] ** 1.5
    sf.write(out, x, SR, subtype='FLOAT')
    return dict(hit=a50 - pre, ticks_end=b_start, build=(b_start, a_line - .35), silence=(a_line - .35, a5k - pre), resolution=a5k - pre, chord=a_final - pre)

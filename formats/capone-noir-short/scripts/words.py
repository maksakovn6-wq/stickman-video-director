"""Word timing without a recogniser: the narration was synthesised line by line, so every line's start/end is known
exactly (voice/timing.json). Inside a line, speech segments are found from the waveform (pauses >= 90 ms) and matched
to the punctuation phrases; words share their segment by syllable weight. Display tokens use digits for the amounts
("пятьдесят тысяч" -> "50 000"). Output: build/words.json [{w, start, end, line}]."""
import json, re, numpy as np, soundfile as sf

NUMS = [('пятьдесят тысяч', '50 000'), ('пять тысяч', '5 000')]
QUOTE_OPEN, QUOTE_CLOSE = 9, 12          # line indices of Lustig's spoken line (shown in «…»)
V = 'аеёиоуыэюяАЕЁИОУЫЭЮЯ'


def syl(w): return max(1, sum(c in V for c in w))


def tokens(text, i):
    raw = text.split(); out = []; k = 0
    while k < len(raw):
        two = ' '.join(raw[k:k + 2]).lower().strip('.,:;!?«»')
        hit = next((d for s, d in NUMS if two == s), None)
        if hit:
            tail = re.sub(r'^[^.,:;!?«»]*', '', raw[k + 1]); out.append(dict(w=hit + tail, wt=syl(raw[k]) + syl(raw[k + 1]))); k += 2; continue
        out.append(dict(w=raw[k], wt=syl(raw[k]))); k += 1
    if i == QUOTE_OPEN: out[0]['w'] = '«' + out[0]['w']
    if i == QUOTE_CLOSE: out[-1]['w'] = re.sub(r'([.!?…]*)$', r'»\1', out[-1]['w'], count=1)
    return out


def segments(x, sr, a, b):
    seg = x[int(a * sr):int(b * sr)]; w = int(.01 * sr)
    if len(seg) < w * 3: return [(a, b)]
    e = np.sqrt(np.convolve(seg ** 2, np.ones(w) / w, 'same'))[::w]
    on = e > max(e.max() * 10 ** (-38 / 20), 1e-4)
    idx = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])); runs = list(zip(idx[::2], idx[1::2]))
    merged = []
    for s, t in runs:
        if merged and (s - merged[-1][1]) * .01 < .09: merged[-1] = (merged[-1][0], t)
        else: merged.append((s, t))
    return [(a + s * .01, a + t * .01) for s, t in merged if (t - s) * .01 > .05] or [(a, b)]


def main(voice='voice/voice.wav', timing='voice/timing.json', out='build/words.json'):
    """Per line: speech segments from the waveform; punctuation-phrase boundaries are placed on the detected pause whose
    voiced-time position best matches the phrase's syllable share; words share their phrase by syllable weight along
    voiced time (pauses skipped); every inner word boundary is snapped to the energy dip within ±100 ms."""
    x, sr = sf.read(voice); x = x if x.ndim == 1 else x.mean(1)
    w10 = int(.01 * sr); env_all = np.sqrt(np.convolve(x ** 2, np.ones(w10) / w10, 'same'))[::w10]
    lines = json.load(open(timing)); words = []
    for L in lines:
        toks = tokens(L['text'], L['i']); segs = segments(x, sr, L['start'], L['end'])
        V = sum(e - s for s, e in segs)
        def v2t(v):                                                   # voiced time -> real time
            for s, e in segs:
                if v <= e - s: return s + v
                v -= e - s
            return segs[-1][1]
        cum = np.cumsum([0.] + [e - s for s, e in segs])               # voiced time at each segment start
        gaps = [(cum[k + 1], segs[k][1], segs[k + 1][0]) for k in range(len(segs) - 1)]   # (voiced pos, gap start, gap end)
        groups, cur = [], []
        for t in toks:
            cur.append(t)
            if re.search(r'[,:;—.!?»]$', t['w']): groups.append(cur); cur = []
        if cur: groups.append(cur)
        wt = lambda g: sum(t['wt'] + .6 for t in g); TOT = sum(wt(g) for g in groups)
        bounds_v, acc, used = [0.], 0., set()
        for g in groups[:-1]:
            acc += wt(g); target = acc / TOT * V
            cand = [(abs(gv - target), j, gv) for j, (gv, a, b) in enumerate(gaps) if j not in used and gv > bounds_v[-1] + .1]
            if cand and min(cand)[0] < .35 * V / len(groups):
                _, j, gv = min(cand); used.add(j); bounds_v.append(gv)
            else: bounds_v.append(max(target, bounds_v[-1] + .05))
        bounds_v.append(V)
        for g, va, vb in zip(groups, bounds_v, bounds_v[1:]):
            tot = wt(g); c = va
            for t in g:
                d = (vb - va) * (t['wt'] + .6) / tot
                words.append(dict(w=t['w'], start=v2t(c + 1e-4), end=v2t(c + d - 1e-4), line=L['i'])); c += d
    # snap inner word starts to the local energy dip (word boundary) within +-100 ms, keeping order
    for k in range(1, len(words)):
        a, b = words[k - 1], words[k]
        if a['line'] != b['line'] or b['start'] - a['end'] > .05: continue
        i0, i1 = int((b['start'] - .1) * 100), int((b['start'] + .1) * 100)
        lo = max(i0, int((a['start'] + .06) * 100)); hi = min(i1, int((b['end'] - .06) * 100))
        if hi > lo + 1:
            j = lo + int(np.argmin(env_all[lo:hi])); t = j / 100.; a['end'] = t; b['start'] = t
    for w in words: w['start'] = round(w['start'], 3); w['end'] = round(w['end'], 3)
    json.dump(words, open(out, 'w'), ensure_ascii=False, indent=0)
    print(len(words), 'words ->', out)


if __name__ == '__main__':
    main()

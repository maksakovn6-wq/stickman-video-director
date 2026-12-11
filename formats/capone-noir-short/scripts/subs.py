"""Word-highlight subtitles (TZ 7): 2-5 words on screen, max 2 lines, centred low at y≈1470 (owner's request: titles take the 1245 band; lower than ~1550 collides with the YouTube UI),
Nunito Black 76 px (Montserrat / Oswald / Bebas are not reachable offline here), white with a 5 px black outline and a
soft shadow; the current word is gold #F2C14E with a 105 % -> 100 % pop over 4 frames. Writes .ass and .srt."""
import json, re

FONT = 'Nunito Black'; SIZE = 76; MAXW = 5; MAXC = 20


def ts(s):
    cs = max(0, round(s * 100)); h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); sec, cs = divmod(cs, 100)
    return f'{h}:{m:02}:{sec:02}.{cs:02}'


def st(s):
    ms = max(0, round(s * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); sec, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{sec:02},{ms:03}'


def chunks(words):
    out, cur = [], []
    for w in words:
        if cur and (len(cur) >= MAXW or w['line'] != cur[-1]['line'] or len(' '.join(x['w'] for x in cur + [w])) > 2 * MAXC): out.append(cur); cur = []
        cur.append(w)
        if re.search(r'[.,:;!?»…]$', w['w']) and len(cur) >= 2: out.append(cur); cur = []
    if cur: out.append(cur)
    merged = []                                                     # never leave a single short word alone
    for c in out:
        if merged and len(c) == 1 and len(merged[-1]) < MAXW and c[0]['line'] == merged[-1][-1]['line']: merged[-1] = merged[-1] + c
        else: merged.append(c)
    return merged


def wrap(ws):
    txt = ' '.join(ws)
    if len(txt) <= MAXC: return [ws]
    best = min(range(1, len(ws)), key=lambda k: abs(len(' '.join(ws[:k])) - len(' '.join(ws[k:]))))
    return [ws[:best], ws[best:]]


def build(words, out_ass, out_srt):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{FONT},{SIZE},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,0,0,0,0,100,100,1,0,1,5,3,5,90,160,0,204
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev, srt = [], []
    cs = chunks(words)
    for ci, c in enumerate(cs):
        c_end = cs[ci + 1][0]['start'] if ci + 1 < len(cs) and cs[ci + 1][0]['start'] - c[-1]['end'] < .45 else c[-1]['end'] + .25
        lines = wrap([w['w'] for w in c]); flat = [w for L in lines for w in L]
        for k, w in enumerate(c):
            a = w['start'] if k else min(w['start'], c[0]['start']); b = c[k + 1]['start'] if k + 1 < len(c) else c_end
            parts, idx = [], 0
            for L in lines:
                seg = []
                for word in L:
                    if idx == k: seg.append(r'{\c&H4EC1F2&\fscx105\fscy105\t(0,133,\fscx100\fscy100)}' + word + r'{\c&HFFFFFF&\fscx100\fscy100}')
                    else: seg.append(word)
                    idx += 1
                parts.append(' '.join(seg))
            ev.append(f'Dialogue: 0,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\an5\\pos(540,1470)}}' + r'\N'.join(parts))
        srt.append(f"{ci + 1}\n{st(c[0]['start'])} --> {st(c_end)}\n" + '\n'.join(' '.join(L) for L in lines) + '\n')
    open(out_ass, 'w').write(head + '\n'.join(ev) + '\n')
    open(out_srt, 'w').write('\n'.join(srt))
    return len(cs)


if __name__ == '__main__':
    print(build(json.load(open('build/words.json')), 'build/subtitles.ass', 'output/subtitles.srt'), 'chunks')

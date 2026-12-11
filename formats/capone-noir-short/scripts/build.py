"""One-command build for «Он обманул Аль Капоне, просто вернув ему деньги!» (TZ v2).
voice (already synthesised in voice/) -> words.json -> anchors -> shot timeline, titles, SFX cues -> music re-cut ->
mix (ducking, SFX, -14 LUFS / -1 dBTP) -> parallel shot renders -> concat -> subtitles burn-in -> outputs + QA.
Usage: python scripts/build.py [--only-audio] [--skip-render]"""
import json, math, os, re, subprocess, sys, shutil
from multiprocessing import Pool
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import words as WD, music as MU, subs as SB, sfx as FX, shots as SH

FPS = 30; SR = 48000; LEAD = 3 / FPS          # picture cuts 3 frames before the word


def sh(*a, **k): return subprocess.run(list(a), check=True, **k)


# ----------------------------------------------------------------------------- anchors
def find(words, line, phrase, nth=0):
    toks = [w for w in words if w['line'] == line]; p = phrase.lower().split(); hits = []
    norm = lambda s: re.sub(r'[^\w ]', '', s.lower())
    for i in range(len(toks) - len(p) + 1):
        if all(norm(toks[i + k]['w']).startswith(p[k]) for k in range(len(p))): hits.append(toks[i])
    if not hits: raise KeyError(f'anchor {phrase!r} not found in line {line}')
    return hits[nth]['start']


def timeline(words, lines, end):
    L = {l['i']: (l['start'], l['end']) for l in lines}; f = lambda ln, ph, n=0: find(words, ln, ph, n)
    A = dict(prosite=f(0, 'и просите'), name=f(1, 'виктор'), prib=f(2, 'в прибыльную'), two_l2=f(2, 'через'), soglas=f(3, 'согласился'),
             k50=f(4, '50'), safe=f(5, 'сейф'), two=f(6, 'два'), all50=f(8, 'все'), zayavil=f(8, 'и заявил'), k5=f(14, '5'),
             ne=f(16, 'не собирался'), prosto=f(18, 'просто'), last=f(18, 'америки'))
    starts = [('s1', 0.), ('s2', A['prosite']), ('s3a', L[1][0]), ('s3b', A['name']), ('s4a', L[2][0]), ('s4b', A['prib']), ('s4c', A['two_l2']),
              ('s5a', L[3][0]), ('s5b', A['soglas']), ('s6', L[4][0]), ('s7', L[5][0]), ('s8', L[6][0]), ('s9a', L[7][0]), ('s9b', L[8][0]),
              ('s9c', A['all50']), ('s9d', A['zayavil']), ('s9e', L[8][1] + .05), ('s9f', L[9][0]), ('s9g', L[11][0]), ('s9h', L[12][0]),
              ('s10', L[13][0]), ('s11a', L[15][0]), ('s11b', A['ne']), ('s11e', L[17][0]), ('s11c', L[18][0]), ('s11d', A['prosto'])]
    starts = [(i, 0. if k == 0 else max(0., t - LEAD)) for k, (i, t) in enumerate(starts)]
    frames = [round(t * FPS) for _, t in starts] + [round(end * FPS)]
    T = [dict(id=i, f0=frames[k], f1=frames[k + 1], start=frames[k] / FPS, end=frames[k + 1] / FPS) for k, (i, _) in enumerate(starts)]
    titles = [(('ВИКТОР ЛЮСТИГ', 'мошенник · 1920-е'), 'deco', A['name'], A['name'] + 2.2),
              ('50 000 ДОЛЛАРОВ', 'key', A['k50'] - .05, A['k50'] + 1.7), ('ДВА МЕСЯЦА', 'key', A['two'] - .05, A['two'] + 1.6),
              ('Я ВЕРНУЛ ВАМ ДЕНЬГИ', 'key', L[11][0] - .05, L[11][1] + .3), ('5 000 ДОЛЛАРОВ', 'key', A['k5'] - .05, A['k5'] + 1.8),
              ('ОН ОБМАНУЛ САМОГО КАПОНЕ', 'key', A['prosto'] - .05, end - .35), ('реконструкция диалога', 'note', L[9][0] - .2, L[12][1] + .2)]
    return A, L, T, titles


# ----------------------------------------------------------------------------- SFX cue list
def cues(A, L, T, end):
    t = {s['id']: s for s in T}; C = []
    add = lambda name, at, db, **k: C.append(dict(name=name, at=round(at, 3), db=db, **k))
    add('match_strike', .05, -16); add('exhale', 1.3, -20)
    s2 = t['s2']; add('rain_loop', s2['start'], -22, dur=s2['end'] - s2['start'] + .3)
    for k in range(4): add('step_wet', s2['start'] + .25 + k * .5, -24)
    add('car_horn', s2['start'] + 1.0, -28); add('whoosh', s2['end'] - .2, -16)
    for k in range(int((t['s3a']['end'] - t['s3a']['start']) / .55)): add('step_carpet', t['s3a']['start'] + .2 + k * .55, -24)
    add('room_tone', t['s4a']['start'], -34, dur=end - t['s4a']['start'])
    add('glass_clink', t['s4a']['start'] + .6, -22)
    for k in range(int((t['s5b']['end'] - t['s4a']['start']))): add('tick', t['s4a']['start'] + k * 1.0, -30 if k < 5 else -24)
    add('creak', t['s5a']['start'] + .8, -24)
    add('cash_thud', A['k50'] - .02, -14); add('rustle', A['k50'] + .15, -22)
    add('vault_door', A['safe'] - .05, -15); add('lock_click', A['safe'] + .45, -20); add('lock_click', A['safe'] + .62, -20)
    s8 = t['s8']; d8 = s8['end'] - s8['start']
    for k in range(6): add('page_flip', s8['start'] + .15 + k * (d8 - .9) / 6 + .05, -22)
    for k in range(int(d8 / .25)): add('tick', s8['start'] + k * .25, -27)
    add('step_carpet', L[7][0] + .1, -24); add('step_carpet', L[7][0] + .6, -24)
    add('cash_thud', A['all50'] - .02, -16); add('creak', t['s9b']['start'] + .1, -25); add('gun_cock', t['s9e']['start'] + .1, -30)
    k = 0
    while L[9][0] - .35 + k < A['k5'] - .3: add('tick', L[9][0] - .35 + k, -22); k += 1   # only ticks under the line and the reveal
    s10 = t['s10']
    for k in range(5): add('bill_snap', s10['start'] + k * .45 + .05, -20)
    add('rustle', A['k5'], -20); add('flash_hit', t['s11a']['start'], -16); add('whoosh', t['s11b']['start'] - .1, -20)
    add('rustle', A['prosto'] + .3, -20)
    return C


def render_sfx(C, n):
    bus = np.zeros(n, np.float32)
    lib = dict(match_strike=FX.match_strike, exhale=FX.exhale, car_horn=FX.car_horn, glass_clink=FX.glass_clink, tick=FX.tick, creak=FX.creak, cash_thud=FX.cash_thud,
               rustle=FX.rustle, vault_door=FX.vault_door, lock_click=FX.lock_click, page_flip=FX.page_flip, gun_cock=FX.gun_cock, whoosh=FX.whoosh,
               bill_snap=FX.bill_snap, flash_hit=FX.flash_hit, step_wet=lambda: FX.step(wet=True), step_carpet=lambda: FX.step(carpet=True))
    for c in C:
        if c['name'] in ('rain_loop', 'room_tone'):
            x = (FX.rain_loop if c['name'] == 'rain_loop' else FX.room_tone)(c['dur'] + .5); fd = int(.3 * SR)
            x[:fd] *= np.linspace(0, 1, fd); x[-fd:] *= np.linspace(1, 0, fd)
        else: x = lib[c['name']]()
        x = x * 10 ** (c['db'] / 20); a = int(c['at'] * SR)
        if a >= n: continue
        m = min(len(x), n - a); fd = min(m, int(.012 * SR))
        if fd > 1: x[m - fd:m] *= np.linspace(1, 0, fd)
        bus[a:a + m] += x[:m]
    return bus


# ----------------------------------------------------------------------------- audio
def audio(A, L, end, C):
    n = int(end * SR)
    v, sr = sf.read('assets/voice/voice.wav'); v = v if v.ndim == 1 else v.mean(1); assert sr == SR
    v = np.concatenate([v, np.zeros(max(0, n - len(v)))])[:n].astype(np.float32)
    sf.write('build/voice_n.wav', v, SR, subtype='FLOAT')
    marks = MU.build('assets/music/Lustig Capone music 1920s.mp3', A['k50'], L[9][0], L[12][1], A['k5'], A['last'], end, 'build/music_fit.wav')
    sf.write('build/sfx.wav', render_sfx(C, n), SR, subtype='FLOAT')
    fc = ("[0:a]highpass=f=70,acompressor=threshold=-20dB:ratio=2.5:attack=8:release=120,equalizer=f=3000:t=q:w=1.2:g=1,asplit=2[v][key];"
          "[1:a]volume=-3dB[m];[m][key]sidechaincompress=threshold=0.04:ratio=4:attack=30:release=400:knee=4[md];"
          "[2:a]aformat=channel_layouts=stereo[s];[v]aformat=channel_layouts=stereo[vs];"
          "[vs][md][s]amix=inputs=3:normalize=0:duration=first[mix]")
    sh('ffmpeg', '-v', 'error', '-y', '-i', 'build/voice_n.wav', '-i', 'build/music_fit.wav', '-i', 'build/sfx.wav', '-filter_complex', fc, '-map', '[mix]', '-c:a', 'pcm_f32le', 'build/mix_raw.wav')
    j = subprocess.run(['ffmpeg', '-nostats', '-i', 'build/mix_raw.wav', '-af', 'loudnorm=I=-14:TP=-1.2:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = json.loads(j[j.rfind('{'):j.rfind('}') + 1])
    ln = f"loudnorm=I=-14:TP=-1.2:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    sh('ffmpeg', '-v', 'error', '-y', '-i', 'build/mix_raw.wav', '-af', ln + ',aresample=48000', '-c:a', 'pcm_s24le', '-ar', '48000', 'build/mix.wav')
    return marks


# ----------------------------------------------------------------------------- picture
def render_one(args):
    s, titles = args
    import compose as CP
    out = f'build/scenes/{s["id"]}.mp4'
    if os.path.exists(out): return out
    p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', '1080x1920', '-r', str(FPS), '-i', '-',
                          '-c:v', 'libx264', '-preset', 'fast', '-crf', '12', '-pix_fmt', 'yuv420p', out + '.part.mp4'], stdin=subprocess.PIPE)
    for f in range(s['f0'], s['f1']):
        p.stdin.write(CP.compose(s, f / FPS - s['start'], f, gt=f / FPS, titles=titles).tobytes())
    p.stdin.close(); p.wait(); os.replace(out + '.part.mp4', out); return out


def main():
    only_audio = '--only-audio' in sys.argv; skip_render = '--skip-render' in sys.argv
    os.makedirs('build/scenes', exist_ok=True); os.makedirs('output', exist_ok=True)
    shutil.copy('voice/voice.wav', 'assets/voice/voice.wav')
    lines = json.load(open('voice/timing.json'))
    WD.main('assets/voice/voice.wav', 'voice/timing.json', 'build/words.json'); words = json.load(open('build/words.json'))
    vlen = sf.info('assets/voice/voice.wav').duration; end = round(vlen + 1.5, 2)                   # voice + hold on the final frame
    A, L, T, titles = timeline(words, lines, end)
    spec = {s['id']: s for s in SH.shots()}
    for s in T:
        base = spec[s['id']] if s['id'] in spec else None
        s.update({k: v for k, v in (base or {}).items() if k not in ('id',)}); s['dur'] = s['end'] - s['start']
        if s['id'] == 's6': s['punch'] = [A['k50'] - s['start']]
        if s['id'] == 's1': s['punch'] = [0.]
    C = cues(A, L, T, end)
    json.dump(dict(anchors=A, shots=[{k: v for k, v in s.items() if k in ('id', 'start', 'end', 'img')} for s in T], titles=[(str(a), b, c, d) for a, b, c, d in titles], sfx=C, end=end),
              open('build/timeline.json', 'w'), ensure_ascii=False, indent=1)
    marks = audio(A, L, end, C); json.dump(marks, open('build/music_marks.json', 'w'), indent=1)
    SB.build(words, 'build/subtitles.ass', 'output/subtitles.srt')
    if only_audio: print('audio done', end); return
    if not skip_render:
        with Pool(4) as pool:
            for o in pool.imap_unordered(render_one, [(s, titles) for s in T]): print('rendered', o, flush=True)
    with open('build/concat.txt', 'w') as f:
        for s in T: f.write("file '" + os.path.abspath('build/scenes/' + s['id'] + '.mp4') + "'\n")
    sh('ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'build/concat.txt', '-c', 'copy', 'build/video.mp4')
    sh('ffmpeg', '-v', 'error', '-y', '-i', 'build/video.mp4', '-i', 'build/mix.wav', '-vf', 'subtitles=build/subtitles.ass:fontsdir=fonts', '-map', '0:v:0', '-map', '1:a:0',
       '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', '30', '-c:a', 'aac', '-b:a', '320k', '-ar', '48000', '-ac', '2',
       '-t', f'{end:.3f}', '-movflags', '+faststart', 'output/lustig_capone_shorts.mp4')
    print('BUILD DONE', end)


if __name__ == '__main__':
    main()

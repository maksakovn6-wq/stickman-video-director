# Narration assembly for «Пари на 500 фунтов»: per-line cleanup (declip/declick, weak-chunk gate, inner-gap cap),
# per-line tempo, static per-line levelling, story pauses; mastering without spectral denoise or dynamic normaliser
# (gentle EQ, fast soft compressor, linear gain to -16 LUFS, transparent limiter).
import json, os, re, subprocess, numpy as np, soundfile as sf
from helpers import chunks, fade
H = os.path.dirname(os.path.abspath(__file__)); T = f"{H}/perf/tmp"; os.makedirs(T, exist_ok=True)
spec = json.load(open(f"{H}/spec.json")); sr = 24000; LEVEL = .05
def ff(i, a, af, tag):
    sf.write(f"{T}/a{i:02d}-{tag}.wav", a, sr, subtype="FLOAT")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{T}/a{i:02d}-{tag}.wav", "-af", af, "-c:a", "pcm_f32le", f"{T}/b{i:02d}-{tag}.wav"], check=True)
    return sf.read(f"{T}/b{i:02d}-{tag}.wav")[0]
out = [np.zeros(int(.3 * sr))]; t = .3; cues = []
for i, (txt, ex, cfg, sel, tempo, pause, gap) in enumerate(spec):
    a, r = sf.read(f"{H}/perf/{i:02d}.wav"); assert r == sr
    a = ff(i, a, "adeclip=w=55:o=75:a=8:t=8:hsize=1000,adeclick=w=55:o=75:t=3", "c")
    ch = chunks(a, sr); parts = []
    for j, (s, e) in enumerate(ch):
        parts.append(fade(a[s:e], sr))
        if j < len(ch) - 1: parts.append(np.zeros(int(min((ch[j + 1][0] - e) / sr, gap) * sr)))
    seg = ff(i, np.concatenate(parts), f"atempo={tempo}", "t")
    w = int(.02 * sr); fr = seg[:len(seg) // w * w].reshape(-1, w); e = np.sqrt((fr ** 2).mean(1)); act = e[e > e.max() * 10 ** (-30 / 20)]
    if len(act): seg = seg * 10 ** (np.clip(20 * np.log10(LEVEL / np.sqrt((act ** 2).mean())), -9, 9) / 20)
    d = len(seg) / sr; cues.append(dict(i=i, text=txt, start=round(t, 3), end=round(t + d, 3), tempo=tempo))
    out += [seg, np.zeros(int(pause * sr))]; t += d + pause
x = np.concatenate(out + [np.zeros(int(.4 * sr))]); sf.write(f"{H}/raw.wav", x, sr, subtype="FLOAT")
CH = ("highpass=f=75,lowpass=f=10500,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3000:t=q:w=1.2:g=2,"
      "equalizer=f=6500:t=q:w=1.5:g=-1.5,deesser=i=0.25,acompressor=threshold=-26dB:ratio=4:attack=1:release=100:knee=8")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{H}/raw.wav", "-af", CH, "-ar", "48000", "-c:a", "pcm_f32le", f"{T}/eq.wav"], check=True)
m = subprocess.run(["ffmpeg", "-nostats", "-i", f"{T}/eq.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
g = -16 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", m)[-1])
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{T}/eq.wav", "-af", f"volume={g:.2f}dB,alimiter=limit=0.84:attack=4:release=60:level=disabled", "-c:a", "pcm_s24le", f"{H}/voice.wav"], check=True)
json.dump(cues, open(f"{H}/timing.json", "w"), ensure_ascii=False, indent=1)
print("duration", round(len(x) / sr, 2), "gain %.1f dB" % g)

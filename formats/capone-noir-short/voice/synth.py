# Narration takes in the owner's cloned voice: 3 takes per line at moderate exaggeration (no rasp),
# reject babble/truncation by speaking rate, keep the least breathy take (voiced-frame flatness).
import json, os, warnings, numpy as np, torch, soundfile as sf
warnings.filterwarnings("ignore")
H = os.path.dirname(os.path.abspath(__file__)); os.makedirs(f"{H}/perf", exist_ok=True)
from flat import flatness
spec = json.load(open(f"{H}/spec.json"))
torch.set_num_threads(int(os.environ.get("W_THREADS", "4")))
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
m = ChatterboxMultilingualTTS.from_pretrained(device="cpu"); REF = f"{H}/../../voice-clone/rec4/ref4-A.wav"  # owner's new recording, variant A (approved 2026-12-10)
def span(a, sr):
    env = np.convolve(np.abs(a), np.ones(240) / 240, "same"); nz = np.flatnonzero(env > env.max() * .03)
    return (nz[-1] - nz[0]) / sr if len(nz) else .01
LOG = f"{H}/perf/log.json"; log = json.load(open(LOG)) if os.path.exists(LOG) else {}
for i, (t, ex, cfg, *_rest) in enumerate(spec):
    if os.path.exists(f"{H}/perf/{i:02d}.wav"): continue
    n = len(t); takes = []
    for k, exk in enumerate((ex, ex, min(ex + .05, .75))):
        torch.manual_seed(52000 + i * 10 + k)
        a = m.generate(t, language_id="ru", audio_prompt_path=REF, exaggeration=exk, cfg_weight=cfg).squeeze().numpy()
        d = span(a, m.sr); cps = n / d; fl = flatness(a, m.sr); clip = int((np.abs(a) > .97).sum())
        ok = bool((7 if n < 20 else 9) <= cps <= 19 and clip < 20 and fl is not None)
        takes.append(dict(k=k, ex=float(exk), cps=round(float(cps), 1), flat=round(fl, 4) if fl else None, ok=ok, a=a))
        print(i, k, exk, "cps %.1f flat %s" % (cps, fl and round(fl, 4)), "ok" if ok else "REJECT", flush=True)
    good = [x for x in takes if x["ok"]] or sorted(takes, key=lambda x: abs(x["cps"] - 13))[:1]
    best = min(good, key=lambda x: x["flat"] if x["flat"] is not None else 9)
    sf.write(f"{H}/perf/{i:02d}.wav", best["a"], m.sr, subtype="FLOAT")
    log[str(i)] = {kk: v for kk, v in best.items() if kk != "a"}; json.dump(log, open(LOG, "w"), indent=1)
    print("line", i, log[str(i)], flush=True)
print("SYNTHDONE", flush=True)

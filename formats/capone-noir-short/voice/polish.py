# Second pass for any line whose chosen take is still breathy (voiced flatness > 0.03): 4 calmer takes, keep the cleanest.
import json, os, warnings, numpy as np, torch, soundfile as sf
warnings.filterwarnings("ignore")
H = os.path.dirname(os.path.abspath(__file__))
from flat import flatness
spec = json.load(open(f"{H}/spec.json")); log = json.load(open(f"{H}/perf/log.json"))
todo = [int(k) for k, v in log.items() if (v.get("flat") or 1) > .06 and not v.get("from_test")]  # owner-approved test lines stay
print("polish lines:", todo, flush=True)
if todo:
    torch.set_num_threads(4)
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    m = ChatterboxMultilingualTTS.from_pretrained(device="cpu"); REF = f"{H}/../../voice-clone/rec4/ref4-A.wav"  # owner's new recording, variant A (approved 2026-12-10)
    def span(a, sr):
        env = np.convolve(np.abs(a), np.ones(240) / 240, "same"); nz = np.flatnonzero(env > env.max() * .03)
        return (nz[-1] - nz[0]) / sr if len(nz) else .01
    os.makedirs(f"{H}/perf/rejected", exist_ok=True)
    for i in todo:
        t = spec[i][0]; n = len(t); best = None
        for k, exk in enumerate((.5, .5, .55, .6, .6)):
            torch.manual_seed(61000 + i * 10 + k)
            a = m.generate(t, language_id="ru", audio_prompt_path=REF, exaggeration=exk, cfg_weight=.5).squeeze().numpy()
            cps = n / span(a, m.sr); fl = flatness(a, m.sr); ok = (7 if n < 20 else 9) <= cps <= 19 and fl is not None and int((np.abs(a) > .97).sum()) < 20
            print(i, k, exk, "cps %.1f flat %s" % (cps, fl and round(fl, 4)), "ok" if ok else "REJECT", flush=True)
            if ok and (best is None or fl < best[0]): best = (fl, exk, cps, a)
        if best and best[0] < log[str(i)]["flat"]:
            os.replace(f"{H}/perf/{i:02d}.wav", f"{H}/perf/rejected/{i:02d}.wav"); sf.write(f"{H}/perf/{i:02d}.wav", best[3], m.sr, subtype="FLOAT")
            log[str(i)].update(flat=round(float(best[0]), 4), ex=float(best[1]), cps=round(float(best[2]), 1), polished=True)
        print("line", i, log[str(i)], flush=True)
    # group pass: consecutive short lines that are still breathy are voiced together (steadier prosody), then split
    # at the longest pauses; a part replaces a line only if it is cleaner and its speaking rate is plausible.
    left = sorted(int(k) for k, v in log.items() if (v.get("flat") or 1) > .06 and len(spec[int(k)][0]) <= 45 and not v.get("from_test"))
    groups, cur = [], []
    for i in left:
        if cur and i == cur[-1] + 1: cur.append(i)
        else:
            if len(cur) >= 2: groups.append(cur)
            cur = [i]
    if len(cur) >= 2: groups.append(cur)
    print("groups:", groups, flush=True)
    def split_parts(a, sr, n):
        w = int(.01 * sr); e = np.sqrt(np.convolve(a ** 2, np.ones(w) / w, "same")); on = e > e.max() * 10 ** (-40 / 20)
        idx = np.flatnonzero(np.diff(np.r_[0, (~on).astype(int), 0])); runs = [(s_, e_) for s_, e_ in zip(idx[::2], idx[1::2])]
        nz = np.flatnonzero(on); first, last = nz[0], nz[-1]
        runs = [(s_, e_) for s_, e_ in runs if s_ > first and e_ < last and (e_ - s_) > .12 * sr]
        if len(runs) < n - 1: return None
        cuts = sorted(sorted(runs, key=lambda r: r[1] - r[0], reverse=True)[:n - 1])
        bounds = [first] + [(s_ + e_) // 2 for s_, e_ in cuts] + [last + int(.08 * sr)]
        return [a[max(0, bounds[j] - int(.05 * sr)):bounds[j + 1]] for j in range(n)]
    for g in groups:
        text = " ".join(spec[i][0] for i in g)
        for k, exk in enumerate((.55, .6, .6)):
            torch.manual_seed(71000 + g[0] * 10 + k)
            a = m.generate(text, language_id="ru", audio_prompt_path=REF, exaggeration=exk, cfg_weight=.5).squeeze().numpy()
            parts = split_parts(a, m.sr, len(g))
            if parts is None: print("group", g, k, "split failed", flush=True); continue
            for i, pa in zip(g, parts):
                n = len(spec[i][0]); cps = n / span(pa, m.sr); fl = flatness(pa, m.sr)
                ok = bool(fl is not None and 7 <= cps <= 19)
                print("group", g, k, i, "cps %.1f flat %s" % (cps, fl and round(fl, 4)), "ok" if ok else "REJECT", flush=True)
                if ok and fl < log[str(i)]["flat"]:
                    if not os.path.exists(f"{H}/perf/rejected/{i:02d}.wav"): os.replace(f"{H}/perf/{i:02d}.wav", f"{H}/perf/rejected/{i:02d}.wav")
                    sf.write(f"{H}/perf/{i:02d}.wav", pa, m.sr, subtype="FLOAT"); log[str(i)].update(flat=round(float(fl), 4), ex=float(exk), cps=round(float(cps), 1), grouped=True)
        for i in g: print("line", i, log[str(i)], flush=True)
    json.dump(log, open(f"{H}/perf/log.json", "w"), indent=1)
print("POLISHDONE", flush=True)

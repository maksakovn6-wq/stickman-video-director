# Adapter: chatterbox expects russian_text_stresser; we provide stresses via RUAccent (+ manual fixes).
import re, json, os
from ruaccent import RUAccent
V = "аеёиоуыэюя"
FIX = json.load(open(os.path.join(os.path.dirname(__file__), "..", "..", "stress-fixes.json"), encoding="utf-8")) \
    if os.path.exists(os.path.join(os.path.dirname(__file__), "..", "..", "stress-fixes.json")) else {}
class RussianTextStresser:
    def __init__(self):
        self.a = RUAccent(); self.a.load(omograph_model_size="turbo3.1", use_dictionary=True, tiny_mode=False)
    def plus(self, text):
        t = self.a.process_all(text)
        def word(m):
            w = m.group(0); bare = w.replace("+", "")
            if bare.lower() in FIX: return FIX[bare.lower()]
            if sum(c in V for c in bare.lower()) <= 1: return bare  # one-syllable: no mark
            return w
        t = re.sub(r"[\w+]+", word, t)
        t = re.sub(r"(?i)\bне был(о|а|и)\b", lambda m: "н+е был"+m.group(1), t)
        return t
    def stress_text(self, text):
        # NFKD may have split й/ё; recompose for the stresser, then mark stress as vowel + U+0301
        import unicodedata
        t = self.plus(unicodedata.normalize("NFC", text))
        t = re.sub(r"\+([" + V + V.upper() + "])", "\\1\u0301", t)
        return unicodedata.normalize("NFKD", t)

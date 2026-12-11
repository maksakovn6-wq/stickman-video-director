# Voiced-frame spectral flatness (1-5 kHz): a raspiness/breathiness proxy for a mono clip.
import numpy as np, librosa
def flatness(a, sr):
    f0, vf, _ = librosa.pyin(a, fmin=60, fmax=400, sr=sr, frame_length=1024, hop_length=256)
    S = np.abs(librosa.stft(a, n_fft=1024, hop_length=256)) ** 2; n = min(S.shape[1], len(vf)); S, v = S[:, :n], vf[:n]
    if v.sum() < 5: return None
    fr = librosa.fft_frequencies(sr=sr, n_fft=1024); band = (fr > 1000) & (fr < 5000)
    return float(librosa.feature.spectral_flatness(S=S[band][:, v]).mean())

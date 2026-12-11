"""Synthesised SFX (numpy / scipy only, no samples): every function returns mono float32 at 48 kHz, peak ~0.9.
Kept deliberately soft and short; levels are set in the mix (10-18 dB under the voice)."""
import numpy as np
from scipy import signal

SR = 48000
R = np.random.default_rng(42)


def _t(d): return np.arange(int(d * SR)) / SR


def _env(n, a=.005, d=.2, curve=3.):
    t = np.arange(n) / SR; e = np.minimum(1, t / max(a, 1e-4)) * np.exp(-np.maximum(0, t - a) / max(d, 1e-4) * curve / 3)
    return e.astype(np.float32)


def _bp(x, lo, hi, order=2):
    b, a = signal.butter(order, [lo / (SR / 2), min(hi / (SR / 2), .99)], 'band'); return signal.lfilter(b, a, x).astype(np.float32)


def _lp(x, f, order=2):
    b, a = signal.butter(order, f / (SR / 2), 'low'); return signal.lfilter(b, a, x).astype(np.float32)


def _hp(x, f, order=2):
    b, a = signal.butter(order, f / (SR / 2), 'high'); return signal.lfilter(b, a, x).astype(np.float32)


def norm(x, p=.9): return (x / (np.abs(x).max() + 1e-9) * p).astype(np.float32)


def noise(d): return R.standard_normal(int(d * SR)).astype(np.float32)


def match_strike():
    scr = _bp(noise(.18), 1500, 9000) * _env(int(.18 * SR), .01, .12); flare = _bp(noise(.6), 300, 3000) * _env(int(.6 * SR), .02, .45) * .6
    x = np.zeros(int(.7 * SR), np.float32); x[:len(scr)] += scr; x[int(.06 * SR):int(.06 * SR) + len(flare)] += flare[:len(x) - int(.06 * SR)]
    return norm(x)


def exhale(d=1.1):
    n = int(d * SR); e = np.sin(np.linspace(0, np.pi, n)) ** 1.5
    return norm(_bp(noise(d), 300, 2500) * e, .7)


def rain_loop(d=4.):
    x = _lp(_hp(noise(d), 400), 7000) * .5
    drops = np.zeros(int(d * SR), np.float32)
    for k in R.integers(0, len(drops) - 2000, int(d * 120)): drops[k:k + 600] += _bp(noise(600 / SR), 2000, 8000)[:600] * _env(600, .001, .004) * R.random()
    return norm(x + drops * .6, .6)


def car_horn(d=.7):
    t = _t(d); f = 370
    x = (signal.sawtooth(2 * np.pi * f * t) + .7 * signal.sawtooth(2 * np.pi * f * 1.26 * t)) * np.minimum(1, t / .03) * np.minimum(1, (d - t) / .1)
    return norm(_lp(_bp(x, 200, 3000), 2000), .5)


def step(wet=False, carpet=False):
    n = int(.25 * SR); thump = _lp(noise(.25), 220) * _env(n, .002, .06) * 2
    click = _bp(noise(.25), 1500, 6000) * _env(n, .0005, .02) * (.2 if carpet else .6)
    x = thump + click
    if wet: x += _bp(noise(.25), 1500, 7000) * _env(n, .01, .12) * .6
    return norm(x, .8)


def glass_clink():
    t = _t(1.2); x = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * dmp) * a for f, dmp, a in ((2640, 6, 1), (3960, 8, .6), (5300, 11, .4), (7100, 14, .25)))
    return norm(x * np.minimum(1, t / .001), .6)


def tick():
    n = int(.05 * SR); return norm(_bp(noise(.05), 2500, 9000) * _env(n, .0003, .006) + _bp(noise(.05), 800, 1800) * _env(n, .0005, .01) * .5, .8)


def creak(d=.6):
    t = _t(d); f = 140 + 60 * np.sin(2 * np.pi * 1.7 * t) + 30 * R.standard_normal(len(t)).cumsum() / len(t)
    ph = np.cumsum(2 * np.pi * f / SR); x = signal.sawtooth(ph) * (.5 + .5 * np.sin(2 * np.pi * 23 * t))
    return norm(_bp(x, 300, 2500) * np.sin(np.pi * t / d), .6)


def cash_thud():
    n = int(.4 * SR); x = _lp(noise(.4), 180) * _env(n, .002, .09) * 2 + _bp(noise(.4), 1000, 6000) * _env(n, .001, .05) * .5
    return norm(x, .9)


def rustle(d=.5):
    n = int(d * SR); e = np.abs(np.convolve(R.standard_normal(n), np.ones(400) / 400, 'same')) * 3
    return norm(_bp(noise(d), 2000, 9000) * e * np.sin(np.linspace(0, np.pi, n)), .6)


def bill_snap():
    n = int(.15 * SR); return norm(_bp(noise(.15), 1500, 8000) * _env(n, .001, .03) + _bp(noise(.15), 400, 1200) * _env(n, .002, .02) * .4, .7)


def vault_door():
    t = _t(2.2); body = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * dmp) for f, dmp in ((90, 1.6), (143, 2.2), (217, 3), (389, 4.5), (811, 7)))
    hit = _lp(noise(2.2), 300) * np.exp(-t * 12) * 3
    return norm((body + hit) * np.minimum(1, t / .002), .9)


def lock_click():
    n = int(.08 * SR); return norm(_bp(noise(.08), 1800, 8000) * _env(n, .0004, .008) + np.sin(2 * np.pi * 1200 * _t(.08)) * _env(n, .0005, .015) * .4, .8)


def page_flip():
    n = int(.35 * SR); e = np.sin(np.linspace(0, np.pi, n)) ** 2
    return norm(_bp(noise(.35), 1200, 8000) * e * (1 + .5 * np.sin(np.linspace(0, 40, n))), .6)


def gun_cock():
    a = lock_click(); b = lock_click() * .8; x = np.zeros(int(.25 * SR), np.float32); x[:len(a)] += a; x[int(.12 * SR):int(.12 * SR) + len(b)] += b
    return norm(x, .5)


def whoosh(d=.35):
    n = int(d * SR); t = np.linspace(0, 1, n); e = np.sin(np.pi * t) ** 2
    f = 400 + 3000 * t; x = np.zeros(n, np.float32); nz = noise(d)
    for i in range(0, n, 2400):                                       # swept band-pass in blocks
        seg = nz[i:i + 2400]; x[i:i + len(seg)] = _bp(seg, f[i] * .6, f[i] * 1.6)
    return norm(x * e, .7)


def room_tone(d=4.):
    return norm(_lp(noise(d), 400) * .3 + _lp(noise(d), 120), .15)


def impact():
    t = _t(1.4); x = np.sin(2 * np.pi * 48 * t) * np.exp(-t * 4) + _lp(noise(1.4), 400) * np.exp(-t * 9)
    return norm(x * np.minimum(1, t / .002), .9)


def flash_hit():
    t = _t(.9); x = _hp(noise(.9), 2000) * np.exp(-t * 6) * .6 + np.sin(2 * np.pi * 60 * t) * np.exp(-t * 5)
    return norm(x, .8)

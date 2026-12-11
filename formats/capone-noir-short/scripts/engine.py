"""Photo-animation engine (free, CPU, OpenCV + numpy): 2.5D depth-warp camera, breathing / head micro-motion,
depth of field with rack focus, procedural atmosphere (smoke, haze, dust in light, flicker, ember glow, rain, wet-street
ripple, steam, metal sheen, calendar pages, clock hands), single noir grade and film optics (grain, gate weave, bloom /
halation, vignette, edge chromatic aberration, exposure flicker). Output frames are 1080x1920 BGR uint8.
Coordinates in shot specs are in ORIGINAL image pixels; plates are upscaled by UP."""
import math, os, numpy as np, cv2

W, H = 1080, 1920
UP = 1.55
FPS = 30
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_RNG = np.random.default_rng(7)


def ease(u):
    u = min(1., max(0., u)); return u * u * (3 - 2 * u)


def ease_io(u):  # cubic in-out
    u = min(1., max(0., u)); return 4 * u ** 3 if u < .5 else 1 - (-2 * u + 2) ** 3 / 2


def keys(kf, u, f=ease_io):
    """kf: [(u, v...)]; eased interpolation between knots."""
    if u <= kf[0][0]: return np.array(kf[0][1:], float)
    for a, b in zip(kf, kf[1:]):
        if u <= b[0]:
            k = f((u - a[0]) / max(1e-9, b[0] - a[0])); return np.array(a[1:], float) * (1 - k) + np.array(b[1:], float) * k
    return np.array(kf[-1][1:], float)


def vnoise(t, seed, octaves=3):
    """Smooth 1D value noise in [-1, 1]."""
    v, amp, tot = 0., 1., 0.
    for o in range(octaves):
        x = t * (2 ** o) + seed * 13.17; i = math.floor(x); f = x - i; f = f * f * (3 - 2 * f)
        h = lambda n: math.sin(n * 127.1 + seed * 311.7 + o * 74.7) * 43758.5453 % 1.0
        v += amp * ((h(i) * (1 - f) + h(i + 1) * f) * 2 - 1); tot += amp; amp *= .5
    return v / tot


def fbm_tex(h, w, seed, scales=(64, 24, 9), weights=(.55, .3, .15)):
    rng = np.random.default_rng(seed); out = np.zeros((h, w), np.float32)
    for s, wt in zip(scales, weights):
        g = rng.random((h // s + 3, w // s + 3)).astype(np.float32)
        out += wt * cv2.resize(g, (w + 3 * s, h + 3 * s), interpolation=cv2.INTER_CUBIC)[s:s + h, s:s + w]
    return (out - out.min()) / (out.max() - out.min() + 1e-6)


# ----------------------------------------------------------------------------- plates
class Plate:
    cache = {}

    @classmethod
    def get(cls, name):
        if name not in cls.cache: cls.cache[name] = Plate(name)
        return cls.cache[name]

    def __init__(self, name):
        L = f'{ROOT}/build/layers/{name}'
        self.img = cv2.imread(f'{L}/plate.png'); self.h, self.w = self.img.shape[:2]
        d = np.load(f'{L}/depth.npy').astype(np.float32)
        # foreground-biased depth: dilate so object borders move with the object; smooth to avoid tearing
        d = cv2.dilate(d, np.ones((9, 9), np.uint8)); self.depth = cv2.GaussianBlur(d, (0, 0), 6)
        self.blur = cv2.GaussianBlur(self.img, (0, 0), 4.5)
        lum = cv2.cvtColor(self.img, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.
        self.bright = cv2.GaussianBlur(np.clip((lum - .62) / .3, 0, 1), (0, 0), 12)   # lamps / highlights for flicker
        self.lum = lum


def P(pt):
    """Original-image point -> plate point."""
    return (pt[0] * UP, pt[1] * UP)


# ----------------------------------------------------------------------------- camera warp
_GRID = None


def grid():
    global _GRID
    if _GRID is None:
        u, v = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32)); _GRID = (u, v)
    return _GRID


def base_map(plate, cx, cy, zoom, roll_deg, weave=(0., 0.)):
    """Output pixel -> plate pixel for a view centred on (cx, cy) [plate px]; zoom 1 = plate fills the frame."""
    s = max(W / plate.w, H / plate.h) * zoom
    u, v = grid(); a = math.radians(roll_deg); ca, sa = math.cos(a), math.sin(a)
    du, dv = (u - W / 2 + weave[0]) / s, (v - H / 2 + weave[1]) / s
    x = (cx + ca * du - sa * dv).astype(np.float32); y = (cy + sa * du + ca * dv).astype(np.float32)
    return x, y, s


def clamp_center(plate, cx, cy, zoom, margin=1.04):
    s = max(W / plate.w, H / plate.h) * zoom; hw, hh = W / 2 / s * margin, H / 2 / s * margin
    return min(max(cx, hw), plate.w - hw), min(max(cy, hh), plate.h - hh)


def render_shot(shot, lt, plate_override=None):
    """Render one frame of a shot at local time lt (s). Returns (BGR float32 0..1, depth at output, view info)."""
    pl = plate_override or Plate.get(shot['img']); dur = shot['dur']; u = lt / dur
    cx, cy, zoom = keys(shot['cam'], u)[:3]; cx, cy = P((cx, cy))
    roll = keys(shot.get('roll', [(0, 0.), (1, 0.)]), u)[0]
    # hand-held breathing of the operator (Perlin-like noise, 1-3 px, 0.1-0.3 deg)
    hh = shot.get('handheld', 1.)
    wx = 2.0 * hh * vnoise(lt * .35, 1); wy = 2.0 * hh * vnoise(lt * .3, 2); roll += .18 * hh * vnoise(lt * .25, 3)
    weave = (wx + .6 * vnoise(lt * 7, 9, 1), wy + .6 * vnoise(lt * 7, 10, 1))      # + gate weave
    cx, cy = clamp_center(pl, cx, cy, zoom)
    x, y, s = base_map(pl, cx, cy, zoom, roll, weave)
    d = cv2.remap(pl.depth, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    df = keys(shot.get('focus', [(0, .7), (1, .7)]), u)[0]
    # 2.5D parallax: camera offset o(t) (output px) shifts pixels proportionally to (depth - focal plane)
    ox, oy = keys(shot.get('par', [(0, 0., 0.), (1, 0., 0.)]), u)
    dz = keys(shot.get('dolly', [(0, 0.), (1, 0.)]), u)[0]          # depth-dependent zoom (near parts grow more)
    uu, vv = grid(); rel = d - df
    x = x - (ox * rel) / s - ((uu - W / 2) * dz * rel) / s
    y = y - (oy * rel) / s - ((vv - H / 2) * dz * rel) / s
    # breathing of the near subject: 0.3-0.6 % scale, period ~4 s, anchored low, weighted by nearness
    br = shot.get('breath')
    if br:
        ax, ay = P(br.get('anchor', (470, 1700))); amp = br.get('amp', .0045) * math.sin(2 * math.pi * lt / br.get('period', 4.))
        wgt = np.clip((d - br.get('frm', .45)) / .25, 0, 1)
        x = x - (x - ax) * amp * wgt * .8; y = y - (y - ay) * amp * wgt * 1.2
    # head micro-rotation around a pivot with gaussian falloff
    for hd in shot.get('heads', []):
        hx, hy = P(hd['pivot']); R = hd.get('r', 260) * UP; ang = math.radians(hd.get('deg', .6) * vnoise(lt * .3, hd.get('seed', 5)) + hd.get('nod', 0) * math.sin(min(1, max(0, (lt - hd.get('nod_t', 1e9)) / .6)) * math.pi))
        dx, dy = x - hx, y - hy; f = np.exp(-(dx * dx + dy * dy) / (2 * R * R)).astype(np.float32)
        ca, sa = math.cos(ang) - 1, math.sin(ang)
        x = x - (ca * dx - sa * dy) * f; y = y - (sa * dx + ca * dy) * f
    # local object motion (cash sliding, hand moves): region translates with easing
    for mv in shot.get('moves', []):
        k = ease_io((lt - mv['t0']) / max(1e-3, mv['t1'] - mv['t0'])); k = min(1, max(0, k))
        if k <= 0 and mv.get('from_start', True) is False: continue
        mx, my = P(mv['center']); R = mv['r'] * UP; ddx, ddy = mv['delta'][0] * UP, mv['delta'][1] * UP
        off = 1 - k  # region starts displaced and settles
        f = np.exp(-(((x - mx) ** 2 + (y - my) ** 2) / (2 * R * R))).astype(np.float32)
        x = x + ddx * off * f; y = y + ddy * off * f
    # wet-street ripple / water shimmer below a line
    rp = shot.get('ripple')
    if rp:
        y0 = rp['y'] * UP; wgt = np.clip((y - y0) / (60 * UP), 0, 1)
        x = x + wgt * rp.get('amp', 3) * UP * np.sin(y * .045 + lt * 3.1) * np.sin(x * .013 + lt * 1.3)
    x = x.astype(np.float32); y = y.astype(np.float32)
    img = cv2.remap(pl.img, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255.
    # depth of field: mix in a blurred plate by distance from the focal plane
    dof = shot.get('dof', .9)
    if dof > 0:
        bl = cv2.remap(pl.blur, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT).astype(np.float32) / 255.
        wgt = np.clip(np.abs(d - df) * dof * 2.2 - .08, 0, 1)[..., None]
        img = img * (1 - wgt) + bl * wgt
    info = dict(x=x, y=y, s=s, cx=cx, cy=cy, zoom=zoom, depth=d, plate=pl, lt=lt, u=u)
    return img, info


def to_screen(info, pt):
    """Plate point -> approximate output pixel (inverse of the base view, ignoring parallax)."""
    s = info['s']; return (W / 2 + (pt[0] - info['cx']) * s, H / 2 + (pt[1] - info['cy']) * s)


# ----------------------------------------------------------------------------- atmosphere
_TEX = {}


def tex(key, h, w, seed, **kw):
    if key not in _TEX: _TEX[key] = fbm_tex(h, w, seed, **kw)
    return _TEX[key]


def sample_scroll(t, ox, oy):
    h, w = t.shape; ix = int(ox) % w; iy = int(oy) % h
    return np.roll(np.roll(t, -iy, 0), -ix, 1)


def haze(img, info, amt=.08, color=(0.78, 0.72, 0.62), speed=(6., -4.)):
    lt = info['lt']; T = tex('haze', 480, 270, 11, scales=(96, 40, 14))
    n = sample_scroll(T, lt * speed[0], lt * speed[1]); n = cv2.resize(n, (W, H), interpolation=cv2.INTER_LINEAR)
    far = np.clip(1.15 - info['depth'], 0, 1) ** 1.3
    a = (amt * (.45 + .9 * n) * far)[..., None]
    return img * (1 - a) + np.array(color[::-1], np.float32) * a


def smoke(img, info, emitter, lt, strength=.5, rise=55., width=.22, height=900., lean=-.15, color=(0.86, 0.85, 0.82), seed=3):
    """Cigar-smoke plume from a plate-space emitter: advected fBm with domain warping, widening as it rises."""
    ex, ey = to_screen(info, P(emitter)); s = info['s']
    q = 4; hh, ww = H // q, W // q
    T1 = tex(f'smoke{seed}a', 512, 512, seed, scales=(48, 18, 7)); T2 = tex(f'smoke{seed}b', 512, 512, seed + 50, scales=(80, 30, 10))
    yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32); X = xx * q - ex; Y = ey - yy * q          # Y: height above emitter
    hgt = np.clip(Y / (height * s / UP), 0, 1.5)
    wv = (cv2.remap(T2, ((xx * 1.3 + lt * 4) % 511).astype(np.float32), ((yy * 1.3 + lt * 22) % 511).astype(np.float32), cv2.INTER_LINEAR) - .5)
    sx = (X - lean * Y - wv * 160 * hgt) / (W * width * (.15 + hgt))
    env = np.exp(-sx * sx * 2.5) * (Y > -8) * np.clip(1.2 - hgt, 0, 1) * np.clip(Y / 25 + .3, 0, 1)
    n = cv2.remap(T1, ((xx * 1.1 + wv * 40 + lt * 3) % 511).astype(np.float32), ((yy * 1.1 + lt * rise / q) % 511).astype(np.float32), cv2.INTER_LINEAR)
    dens = np.clip((n - .38) * 2.2, 0, 1) * env
    dens = cv2.GaussianBlur(dens, (0, 0), 1.2); dens = cv2.resize(dens, (W, H), interpolation=cv2.INTER_LINEAR)
    a = (strength * dens)[..., None]
    return img * (1 - a) + np.array(color[::-1], np.float32) * a


def ember(img, info, pt, lt, seed=1, r=26):
    ex, ey = to_screen(info, P(pt)); g = .75 + .25 * (.5 + .5 * vnoise(lt * 2.2, seed, 2))
    yy, xx = np.ogrid[0:H, 0:W]; rr = ((xx - ex) ** 2 + (yy - ey) ** 2) / (r * info['s'] * UP / 1.5) ** 2
    glow = (np.exp(-rr) * g + .35 * np.exp(-rr / 9) * g).astype(np.float32)[..., None]
    return img + glow * np.array([.10, .35, 1.0], np.float32) * .55


class Dust:
    def __init__(self, n, seed):
        r = np.random.default_rng(seed); self.p = r.random((n, 3)).astype(np.float32); self.v = (r.random((n, 2)) - .5).astype(np.float32) * .02

    def draw(self, img, lt, beam_mask, amt=.55):
        n = len(self.p); pos = (self.p[:, :2] + self.v * lt + .006 * np.stack([np.sin(lt * .7 + self.p[:, 2] * 20), np.cos(lt * .5 + self.p[:, 2] * 17)], 1)) % 1
        canvas = np.zeros((H // 2, W // 2), np.float32)
        for (px, py), z in zip(pos, self.p[:, 2]):
            r = 1 + int(z * z * 5); b = float(.35 + .65 * z)
            cv2.circle(canvas, (int(px * W / 2), int(py * H / 2)), r, b, -1, cv2.LINE_AA)
        canvas = cv2.GaussianBlur(canvas, (0, 0), 1.3); canvas = cv2.resize(canvas, (W, H)) * beam_mask
        return img + (canvas * amt)[..., None] * np.array([.75, .88, 1.0], np.float32)


def beam_mask_from(info, poly):
    """Polygon (original coords) -> soft output-space mask."""
    pts = np.array([to_screen(info, P(p)) for p in poly], np.int32)
    m = np.zeros((H // 4, W // 4), np.uint8); cv2.fillPoly(m, [pts // 4], 255)
    return cv2.resize(cv2.GaussianBlur(m.astype(np.float32) / 255., (0, 0), 18), (W, H))


def flicker(img, info, lt, amt=.045, seed=4):
    pl = info['plate']; b = cv2.remap(pl.bright, info['x'], info['y'], cv2.INTER_LINEAR)
    g = amt * (vnoise(lt * 3.3, seed, 3) + .4 * vnoise(lt * 11, seed + 1, 1))
    return img * (1 + g * b[..., None])


_RAIN = {}


def rain(img, lt, layers=((.55, 900, 2, .07), (.8, 1300, 1, .10), (1.0, 1900, 1, .13))):
    out = img
    for k, (z, speed, thick, a) in enumerate(layers):
        if k not in _RAIN:
            r = np.random.default_rng(30 + k); t = np.zeros((H, W), np.float32)
            for _ in range(int(900 * z)):
                x0, y0 = r.integers(0, W), r.integers(0, H); L = int(25 + 60 * z * r.random())
                cv2.line(t, (int(x0), int(y0)), (int(x0 - L * .18), int(y0 + L)), float(.5 + .5 * r.random()), thick, cv2.LINE_AA)
            _RAIN[k] = cv2.GaussianBlur(t, (0, 0), .6 + (1 - z))
        t = np.roll(np.roll(_RAIN[k], int(lt * speed) % H, 0), -int(lt * speed * .18) % W, 1)
        out = out + (t * a)[..., None] * np.array([.9, .92, 1.0], np.float32)
    return out


def sheen(img, info, lt, amt=.22, speed=.35):
    """Highlights that travel across bright cool metal."""
    pl = info['plate']; l = cv2.remap(pl.lum, info['x'], info['y'], cv2.INTER_LINEAR)
    metal = np.clip((l - .35) / .4, 0, 1)
    uu, vv = grid(); ph = (uu * .7 + vv * .5) / 900. - lt * speed
    band = np.exp(-((ph - np.round(ph)) ** 2) / .004).astype(np.float32)
    return img + (amt * band * metal)[..., None] * np.array([1., .95, .88], np.float32)


# ----------------------------------------------------------------------------- film look
_FX = {}


def _static():
    if _FX: return _FX
    uu, vv = grid(); r = np.sqrt(((uu - W / 2) / (W / 2)) ** 2 + ((vv - H / 2) / (H / 2)) ** 2)
    _FX['vig'] = (1 - .38 * np.clip(r - .35, 0, 1) ** 1.6)[..., None].astype(np.float32)
    k = (.0011 * np.clip(r - .45, 0, 1)).astype(np.float32)          # chromatic aberration only towards the edges
    _FX['ca_r'] = ((uu - W / 2) * (1 + k) + W / 2, (vv - H / 2) * (1 + k) + H / 2)
    _FX['ca_b'] = ((uu - W / 2) * (1 - k) + W / 2, (vv - H / 2) * (1 - k) + H / 2)
    rng = np.random.default_rng(5); _FX['grain'] = [cv2.resize(rng.normal(0, 1, (H // 2, W // 2)).astype(np.float32), (W, H)) for _ in range(12)]
    return _FX


def grade(img, cold=0.):
    """Noir grade: -35 % saturation, warm highlights / cool shadows, lifted matte black, S-curve; cold for vault/flashback."""
    g = img.mean(2, keepdims=True); img = g + (img - g) * (.65 - .35 * cold)
    l = g
    shadows = np.clip(1 - l * 2.2, 0, 1); hi = np.clip(l * 1.6 - .6, 0, 1)
    img = img + shadows * np.array([.035, .012, -.01], np.float32) * (1 + cold) + hi * np.array([-.03, .005, .045], np.float32) * (1 - cold)
    img = np.clip(img, 0, 1); img = img * img * (3 - 2 * img) * .55 + img * .45      # S-curve
    return .045 + img * .935                                                        # matte black


def film(img, lt, frame_idx, cold=0., exposure=0.):
    F = _static()
    img = np.clip(grade(np.clip(img, 0, 1.5), cold), 0, 1.4)
    # bloom + red-tinted halation around bright sources
    small = cv2.resize(img, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    br = np.clip(small.max(2, keepdims=True) - .72, 0, 1) * small / np.maximum(small.max(2, keepdims=True), 1e-3)
    bl = cv2.resize(cv2.GaussianBlur(br, (0, 0), 6), (W, H)); hal = cv2.resize(cv2.GaussianBlur(br, (0, 0), 14), (W, H))
    img = img + bl * .55 + hal * np.array([.05, .12, .38], np.float32)
    img = img * F['vig'] * (1 + exposure + .013 * vnoise(lt * 6, 21, 2))
    b, g, r = cv2.split(img.astype(np.float32))
    r = cv2.remap(r, *F['ca_r'], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); b = cv2.remap(b, *F['ca_b'], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    img = cv2.merge([b, g, r])
    gr = F['grain'][frame_idx % 12]; gr = np.roll(gr, (frame_idx * 37) % H, 0)
    lum = img.mean(2, keepdims=True); img = img + gr[..., None] * .035 * (.5 + .5 * (1 - lum))
    return (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)

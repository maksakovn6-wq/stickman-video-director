"""Per-shot frame composition: engine warp + shot effects + edit effects (punch-in, whip pans with motion blur, flash,
fade), titles and the permanent AI-reconstruction label. compose(shot, lt, frame_idx) -> BGR uint8 1080x1920."""
import math, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import engine as E

FONT_SANS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fonts', 'Nunito.ttf')
FONT_SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
_DUST, _OVER, _PLATES = {}, {}, {}


def font(path, size, weight=900):
    f = ImageFont.truetype(path, size)
    try: f.set_variation_by_axes([weight])
    except Exception: pass
    return f


# ----------------------------------------------------------------------------- plate variants (clock without hands)
class PlateView:
    def __init__(self, base, img, blur): self.__dict__.update(base.__dict__); self.img = img; self.blur = blur


def clock_plate(name, c, r_h, r_m):
    key = (name, 'clock')
    if key not in _PLATES:
        pl = E.Plate.get(name); img = pl.img.copy(); cx, cy = E.P(c)
        lum = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        m = np.zeros(lum.shape, np.uint8)
        for ang, rr in ((-60, r_h), (60, r_m)):                      # current hands: hour at 10, minute at 2
            a = math.radians(ang - 90); cv2.line(m, (int(cx), int(cy)), (int(cx + rr * E.UP * math.cos(a)), int(cy + rr * E.UP * math.sin(a))), 255, int(16 * E.UP))
        cv2.circle(m, (int(cx), int(cy)), int(12 * E.UP), 255, -1)
        m = (m > 0) & (lum < 120); m = cv2.dilate(m.astype(np.uint8) * 255, np.ones((7, 7), np.uint8))
        img = cv2.inpaint(img, m, 7, cv2.INPAINT_TELEA)
        _PLATES[key] = (pl, img, cv2.GaussianBlur(img, (0, 0), 4.5))
    return _PLATES[key]


def draw_hands(img, c, r_h, r_m, a_h, a_m):
    cx, cy = E.P(c)
    for ang, rr, w in ((a_h, r_h, 9), (a_m, r_m, 6)):
        a = math.radians(ang - 90); tip = (cx + rr * E.UP * math.cos(a), cy + rr * E.UP * math.sin(a))
        base = (cx - .15 * rr * E.UP * math.cos(a), cy - .15 * rr * E.UP * math.sin(a)); nx, ny = -math.sin(a), math.cos(a)
        poly = np.array([(base[0] + nx * w * E.UP / 2, base[1] + ny * w * E.UP / 2), (tip[0], tip[1]), (base[0] - nx * w * E.UP / 2, base[1] - ny * w * E.UP / 2)], np.int32)
        sh = poly + np.array([4, 5], np.int32)
        cv2.fillPoly(img, [sh], (40, 45, 50), cv2.LINE_AA)            # soft drop shadow first (blurred by the next fill)
        cv2.fillPoly(img, [poly], (28, 30, 34), cv2.LINE_AA)
    cv2.circle(img, (int(cx), int(cy)), int(7 * E.UP), (30, 32, 36), -1, cv2.LINE_AA)


# ----------------------------------------------------------------------------- overlays
def overlay_rgba(img, rgba, x, y, alpha=1.):
    """Alpha-composite an RGBA uint8 image (PIL) onto float BGR img at top-left x, y."""
    a = np.asarray(rgba).astype(np.float32) / 255.; h, w = a.shape[:2]
    x0, y0 = max(0, x), max(0, y); x1, y1 = min(E.W, x + w), min(E.H, y + h)
    if x1 <= x0 or y1 <= y0: return img
    sub = a[y0 - y:y1 - y, x0 - x:x1 - x]; al = sub[..., 3:4] * alpha
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - al) + sub[..., [2, 1, 0]] * al
    return img


def label_img():
    if 'label' not in _OVER:
        f = font(FONT_SANS, 26, 700); txt = 'Художественная реконструкция · ИИ'
        w = int(f.getlength(txt)) + 28; im = Image.new('RGBA', (w, 46), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, 45), 10, fill=(0, 0, 0, 110)); d.text((14, 8), txt, font=f, fill=(240, 236, 228, 255))
        _OVER['label'] = im
    return _OVER['label']


def deco_title(text, sub=None):
    """Art-deco title plate (1920s film title style)."""
    key = ('deco', text, sub)
    if key not in _OVER:
        f = font(FONT_SERIF, 74); fs = font(FONT_SANS, 30, 700)
        tw = int(f.getlength(text)); w = max(tw, 420) + 140; h = 200 if sub else 160
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); gold = (226, 190, 110, 255)
        d.rectangle((6, 6, w - 7, h - 7), fill=(12, 10, 8, 200), outline=gold, width=4); d.rectangle((18, 18, w - 19, h - 19), outline=gold, width=1)
        for sx in (1, -1):                                            # corner fans / steps
            for k in range(4):
                x = 18 + k * 9 if sx == 1 else w - 19 - k * 9
                d.line((x, 18 + k * 9, x + sx * 26, 18 + k * 9), fill=gold, width=2); d.line((x, h - 19 - k * 9, x + sx * 26, h - 19 - k * 9), fill=gold, width=2)
        d.text((w // 2, 58 if sub else h // 2), text, font=f, fill=(246, 228, 180, 255), anchor='mm')
        if sub: d.text((w // 2, 130), sub, font=fs, fill=(226, 200, 150, 255), anchor='mm')
        _OVER[key] = im
    return _OVER[key]


def key_title(text):
    key = ('key', text)
    if key not in _OVER:
        f = font(FONT_SANS, 128, 1000); tw = int(f.getlength(text)); w, h = tw + 60, 190
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text((w // 2 + 5, h // 2 + 7), text, font=f, fill=(0, 0, 0, 150), anchor='mm')
        d.text((w // 2, h // 2), text, font=f, fill=(242, 193, 78, 255), anchor='mm', stroke_width=6, stroke_fill=(20, 14, 8, 255))
        if w > 1000: im = im.resize((1000, int(h * 1000 / w)), Image.LANCZOS)
        _OVER[key] = im
    return _OVER[key]


# ----------------------------------------------------------------------------- shot effects
def apply_fx(img, info, shot, lt, fi):
    for fx in shot.get('fx', []):
        t = fx['type']
        if t == 'smoke':
            img = E.smoke(img, info, fx['at'], lt, strength=fx.get('strength', .5), rise=fx.get('rise', 55.), width=fx.get('width', .18), height=fx.get('height', 800),
                          lean=fx.get('lean', 0), color=fx.get('color', (.86, .85, .82)), seed=fx.get('seed', 3))
        elif t == 'ember': img = E.ember(img, info, fx['at'], lt)
        elif t == 'flicker': img = E.flicker(img, info, lt, fx.get('amt', .05), fx.get('seed', 4))
        elif t == 'haze': img = E.haze(img, info, fx.get('amt', .08), fx.get('color', (.78, .72, .62)))
        elif t == 'rain': img = E.rain(img, lt)
        elif t == 'sheen': img = E.sheen(img, info, lt, fx.get('amt', .2))
        elif t == 'dust':
            key = shot['id']
            if key not in _DUST: _DUST[key] = E.Dust(fx.get('n', 120), hash(key) % 1000)
            img = _DUST[key].draw(img, lt, E.beam_mask_from(info, fx['poly']), fx.get('amt', .5))
        elif t == 'shadow':
            uu, vv = E.grid(); a = math.radians(fx.get('angle', 20)); ph = (uu * math.cos(a) + vv * math.sin(a)) / E.W - (lt * fx.get('speed', .25) - .3)
            band = np.clip(1 - np.abs(ph - .5) * 2.2, 0, 1) ** 1.5
            img = img * (1 - fx.get('amt', .3) * band)[..., None]
        elif t == 'pages':
            img = pages(img, info, shot, fx, lt)
        elif t == 'daynight':
            u = info['u']; g = 1.1 - .32 * u; tint = np.array([1 + .25 * u, 1., 1 - .18 * u], np.float32)   # warm day -> cool night
            img = img * g * tint
        elif t == 'rim':
            d = info['depth']; gx = cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=5); gy = cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=5)
            edge = np.clip(np.sqrt(gx * gx + gy * gy) * 3, 0, 1) * (d > .5); edge = cv2.GaussianBlur(edge, (0, 0), 4)
            k = min(1., lt / 1.2) * (.8 + .2 * math.sin(lt * 3))
            img = img + (edge * .35 * k)[..., None] * np.array([.55, .8, 1.], np.float32)
            img = img * (1 - .35 * k * np.clip(.6 - d, 0, 1))[..., None]          # background sinks into darkness
    return img


def pages(img, info, shot, fx, lt):
    x0, y0, x1, y1 = fx['box']; pl = info['plate']; X0, Y0 = E.P((x0, y0)); X1, Y1 = E.P((x1, y1))
    key = (shot['img'], 'page')
    if key not in _OVER:
        patch = pl.img[int(Y0):int(Y1), int(X0):int(X1)]
        _OVER[key] = cv2.cvtColor(patch, cv2.COLOR_BGR2BGRA)
    patch = _OVER[key]; dur = shot['dur']; n = fx.get('n', 5)
    for k in range(n):
        t0 = .15 + k * (dur - .9) / n; p = (lt - t0) / .9
        if p <= 0 or p >= 1: continue
        ang = -35 * p - 8 * k % 3; sy = max(.15, math.cos(p * 1.6)); sc = info['s'] * (1 + .25 * p)
        ph, pw = patch.shape[:2]; w, h = max(2, int(pw * sc)), max(2, int(ph * sc * sy))
        im = cv2.resize(patch, (w, h), interpolation=cv2.INTER_AREA)
        M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1.)
        cos, sin = abs(M[0, 0]), abs(M[0, 1]); nw, nh = int(h * sin + w * cos), int(h * cos + w * sin); M[0, 2] += nw / 2 - w / 2; M[1, 2] += nh / 2 - h / 2
        im = cv2.warpAffine(im, M, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        cx, cy = E.to_screen(info, ((X0 + X1) / 2, (Y0 + Y1) / 2)); cx += -420 * p - 60 * k; cy += -520 * p + 600 * p * p
        al = (im[..., 3:4].astype(np.float32) / 255.) * (1 - p) ** .7
        rgb = im[..., :3].astype(np.float32) / 255.
        for (dx, dy, col, a_mul, blur) in ((14, 18, (0, 0, 0), .45, 9), (0, 0, None, 1., 0)):     # shadow, then the page
            xs, ys = int(cx - nw / 2 + dx), int(cy - nh / 2 + dy); xa, ya = max(0, xs), max(0, ys); xb, yb = min(E.W, xs + nw), min(E.H, ys + nh)
            if xb <= xa or yb <= ya: continue
            a = al[ya - ys:yb - ys, xa - xs:xb - xs] * a_mul
            if blur: a = cv2.GaussianBlur(a, (0, 0), blur)[..., None] if a.ndim == 3 else a
            src = np.zeros_like(img[ya:yb, xa:xb]) if col is not None else rgb[ya - ys:yb - ys, xa - xs:xb - xs]
            a = a if a.ndim == 3 else a[..., None]
            img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - a) + src * a
    return img


# ----------------------------------------------------------------------------- one frame
def render(shot, lt, plate=None):
    for fx in shot.get('fx', []):
        if fx['type'] == 'clock':
            base, cimg, cblur = clock_plate(shot['img'], fx['c'], fx['r_h'], fx['r_m'])
            img = cimg.copy(); bl = cblur.copy(); turns = fx.get('turns', 6) * lt / shot['dur']
            am = 60 + 360 * turns; ah = -60 + 30 * turns
            draw_hands(img, fx['c'], fx['r_h'], fx['r_m'], ah, am); draw_hands(bl, fx['c'], fx['r_h'], fx['r_m'], ah, am); bl = cv2.GaussianBlur(bl, (0, 0), 2)
            plate = PlateView(base, img, bl)
    return E.render_shot(shot, lt, plate)


def compose(shot, lt, fi, gt=None, titles=()):
    """lt: local time in the shot; fi: global frame index; gt: global time; titles: [(text, kind, t0, t1)] in global time."""
    lt_eff = lt * shot.get('slowmo', 1.)
    dur = shot['dur']; samples = [lt_eff]
    wo, wi = shot.get('whip_out', 0), shot.get('whip_in', 0)
    whip = 0.
    if wo and lt > dur - wo: whip = ((lt - (dur - wo)) / wo) ** 2 * 1.
    if wi and lt < wi: whip = -((wi - lt) / wi) ** 2 * 1.
    punch = sum(.03 * math.exp(-max(0, lt - p) * 9) * (lt >= p) for p in shot.get('punch', []))
    if whip or punch:
        sh = dict(shot); sh['cam'] = [(k[0], k[1] + (whip * 700 / (k[3])), k[2], k[3] * (1 + punch)) for k in shot['cam']]
        n = 5 if whip else 1; acc = None
        for j in range(n):                                            # motion blur by sub-frame accumulation along the whip
            s2 = dict(sh); dw = (j - n / 2) / n * .12 * abs(whip) * 700 if whip else 0
            s2['cam'] = [(k[0], k[1] + dw / k[3], k[2], k[3]) for k in sh['cam']]
            im, info = render(s2, lt_eff); acc = im if acc is None else acc + im
        img = acc / n
    else:
        img, info = render(shot, lt_eff)
    img = apply_fx(img, info, shot, lt_eff, fi)
    exposure = 0.
    if shot.get('flash_in') and lt < 3 / 30: exposure = 1.6 * (1 - lt * 10)
    out = E.film(img, gt if gt is not None else lt, fi, cold=shot.get('cold', 0.), exposure=exposure)
    fo = shot.get('fade_out', 0)
    if fo and lt > dur - fo: out = (out.astype(np.float32) * max(0, (dur - lt) / fo)).astype(np.uint8)
    # titles and label (after the grade, crisp)
    o = out.astype(np.float32) / 255.
    t_glob = gt if gt is not None else lt
    for text, kind, t0, t1 in titles:
        if not (t0 <= t_glob < t1): continue
        k = min(1, (t_glob - t0) / .12); alpha = min(1, (t1 - t_glob) / .15)
        if kind == 'note':
            if 'note' not in _OVER:
                f = font(FONT_SANS, 24, 700); w = int(f.getlength(text)) + 24; im = Image.new('RGBA', (w, 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
                d.rounded_rectangle((0, 0, w - 1, 39), 9, fill=(0, 0, 0, 110)); d.text((12, 6), text, font=f, fill=(236, 214, 170, 255)); _OVER['note'] = im
            o = overlay_rgba(o, _OVER['note'], 40, 114, .7 * alpha); continue
        if kind == 'deco':
            im = deco_title(*text) if isinstance(text, tuple) else deco_title(text)
            o = overlay_rgba(o, im, (E.W - im.width) // 2, 1245 - im.height // 2, alpha * k)   # titles sit where the subtitles were (below faces)
        else:
            im = key_title(text); sc = 1.25 - .25 * min(1, (t_glob - t0) / .2)
            im2 = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
            o = overlay_rgba(o, im2, (E.W - im2.width) // 2, 1245 - im2.height // 2, alpha)
    if shot.get('label') == 'reconstruction':
        pass
    o = overlay_rgba(o, label_img(), 40, 60, .6)
    return (np.clip(o, 0, 1) * 255 + .5).astype(np.uint8)

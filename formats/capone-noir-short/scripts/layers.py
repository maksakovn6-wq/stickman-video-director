"""Layer preparation for every source image (free tools only, CPU):
- upscale x1.55 (Lanczos + light unsharp; Real-ESRGAN is not reachable here) so the 1080x1920 frame can move inside
  a ~1.35x larger plate;
- hero / near-foreground mask from the depth map (Otsu split) refined with OpenCV GrabCut, edges feathered 3 px;
- background plate: the hero area is filled (cv2.inpaint Telea at half resolution + blur) so camera parallax never
  opens holes; background depth is filled the same way.
Outputs in build/layers/<name>/: plate.png, depth.npy, fg_alpha.png, bg_plate.png, bg_depth.npy, preview.jpg"""
import glob, os, sys, numpy as np, cv2

UP = 1.55


def unsharp(img, amount=.35, sigma=1.2):
    b = cv2.GaussianBlur(img, (0, 0), sigma)
    return cv2.addWeighted(img, 1 + amount, b, -amount, 0)


def hero_mask(img, d):
    small = cv2.resize(img, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); ds = cv2.resize(d, (small.shape[1], small.shape[0]))
    thr, _ = cv2.threshold((ds * 255).astype(np.uint8), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU); thr /= 255.
    m = np.full(ds.shape, cv2.GC_PR_BGD, np.uint8)
    m[ds > thr - .04] = cv2.GC_PR_FGD; m[ds > thr + .12] = cv2.GC_FGD; m[ds < thr - .15] = cv2.GC_BGD
    bgd, fgd = np.zeros((1, 65)), np.zeros((1, 65))
    try:
        cv2.grabCut(small, m, None, bgd, fgd, 4, cv2.GC_INIT_WITH_MASK)
        fg = np.isin(m, (cv2.GC_FGD, cv2.GC_PR_FGD)).astype(np.float32)
    except cv2.error:
        fg = (ds > thr).astype(np.float32)
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)); fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats((fg > .5).astype(np.uint8))   # keep the big components only
    keep = np.zeros_like(fg)
    for k in range(1, n):
        if st[k, cv2.CC_STAT_AREA] > .01 * fg.size: keep[lab == k] = 1
    a = cv2.resize(keep, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_LINEAR)
    a = cv2.GaussianBlur(a, (0, 0), 3)                                   # feather ~3 px
    return np.clip(a, 0, 1), thr


def fill(img, hole, scale=.5, blur=9):
    """Fill the hole region (bool) with Telea inpainting at reduced scale, then soften the fill."""
    h, w = hole.shape
    sm = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    hm = cv2.resize(hole.astype(np.uint8) * 255, (sm.shape[1], sm.shape[0]), interpolation=cv2.INTER_NEAREST)
    if sm.ndim == 2: sm = sm.astype(np.float32)
    f = cv2.inpaint(sm if sm.dtype == np.uint8 else (np.clip(sm, 0, 1) * 255).astype(np.uint8), hm, 9, cv2.INPAINT_TELEA)
    f = cv2.GaussianBlur(f, (0, 0), blur * scale)
    f = cv2.resize(f, (w, h), interpolation=cv2.INTER_CUBIC)
    if img.dtype != np.uint8: f = f.astype(np.float32) / 255.
    out = img.copy(); out[hole] = f[hole]; return out


def main():
    names = sys.argv[1:] or [os.path.splitext(os.path.basename(f))[0] for f in sorted(glob.glob('assets/images/*.png'))]
    for name in names:
        D = f'build/layers/{name}'; os.makedirs(D, exist_ok=True)
        src = cv2.imread(f'assets/images/{name}.png'); d0 = np.load(f'build/depth/{name}.npy')
        H, W = int(src.shape[0] * UP), int(src.shape[1] * UP)
        plate = unsharp(cv2.resize(src, (W, H), interpolation=cv2.INTER_LANCZOS4))
        d = cv2.resize(d0, (W, H), interpolation=cv2.INTER_CUBIC)
        d = cv2.bilateralFilter(d.astype(np.float32), 9, .08, 9)
        a, thr = hero_mask(plate, d)
        hole = cv2.dilate((a > .05).astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
        bg = fill(plate, hole); bd = fill((d * 255).astype(np.uint8), hole).astype(np.float32) / 255.
        bd = np.minimum(bd, thr)                                         # the background is never nearer than the hero split
        cv2.imwrite(f'{D}/plate.png', plate); np.save(f'{D}/depth.npy', d.astype(np.float32))
        cv2.imwrite(f'{D}/fg_alpha.png', (a * 255).astype(np.uint8)); cv2.imwrite(f'{D}/bg_plate.png', bg); np.save(f'{D}/bg_depth.npy', bd.astype(np.float32))
        prev = np.hstack([cv2.resize(plate, (300, 533)), cv2.resize(cv2.cvtColor((a * 255).astype(np.uint8), cv2.COLOR_GRAY2BGR), (300, 533)), cv2.resize(bg, (300, 533))])
        cv2.imwrite(f'{D}/preview.jpg', prev); print(name, (W, H), 'split %.2f' % thr, 'hero %.0f%%' % (100 * a.mean()), flush=True)


if __name__ == '__main__':
    main()

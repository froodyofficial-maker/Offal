"""Blood: pools that found their own edge, drops that flew and ran. Each image is colour + coverage, with the film's own
relief and gloss. Run: python blood.py <outdir with man_ref.npz> <assets dir>"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from surf_util import *
ref, OUT = sys.argv[1:3]
def film(name, t, size, dry=.35, seed=0, q=84, smear=None):
    """t: thickness (0..1+) of the blood lying there; size: metres across the image"""
    H, W = t.shape; px = W / size; t = np.clip(t, 0, 1.6); n = fbm((H, W), 7, int(7 * H / W), seed + 1); f = fbm((H, W), 60, int(60 * H / W), seed + 2, 3)
    a = ss(.02, .10, t); edge = a * (1 - ss(.10, .42, t)); th = ss(.1, .9, t + (n - .5) * .3)
    c = mix(np.broadcast_to(srgb(112, 14, 10), (H, W, 3)).astype(np.float32), srgb(26, 2, 3), th); c = mix(c, srgb(58, 14, 10), np.clip(edge * .8 + dry * ss(.45, .7, n), 0, 1) * .8) # thin and fresh is red; deep is nearly black; what has dried is brown
    al = np.clip(a * (.62 + .38 * ss(.05, .3, t)), 0, 1); h = ss(0, .5, t) * .0022 + (f - .5) * .0002 * dry
    if smear is not None: h = h + smear * .0004
    gx, gy = np.gradient(ndi.gaussian_filter(h, .8), axis=(1, 0)); N = np.stack([-gx * px, gy * px, np.ones_like(gx)], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    r = np.clip(.085 + dry * .5 * ss(.4, .75, n) + edge * .22 + f * .04, .05, 1); fill = ndi.distance_transform_edt(al < .02, return_distances=False, return_indices=True); c = c[fill[0], fill[1]]
    I = lambda x: Image.fromarray((np.clip(x, 0, 1) * 255 + .5).astype(np.uint8)); im = I(np.concatenate([np.clip(c, 0, 1) ** (1 / 2.2), al[..., None]], -1)); im.save(f'{OUT}/{name}_c.webp', quality=q, method=6, exact=True); I(N * .5 + .5).save(f'{OUT}/{name}_n.webp', quality=82, method=6); I(np.stack([np.ones_like(r), r, np.zeros_like(r)], -1)).save(f'{OUT}/{name}_o.webp', quality=70, method=6)

def spread(size, res, vol, seed, src=((0, 0, 1.),), rough=.6):
    """poured onto a floor that isn't level: the liquid fills upwards from its sources, lowest ground first"""
    import heapq
    s = 256; g = fbm((s, s), 5, 5, seed, 6) * rough + fbm((s, s), 19, 19, seed + 5, 3) * rough * .3; y, x = np.mgrid[0:s, 0:s] / s - .5; g = g + np.minimum.reduce([np.hypot(x - a, y - b) * 2.6 / w for a, b, w in src]); H = []; seen = np.zeros((s, s), bool); out = np.zeros((s, s)); n = 0; lvl = 0.
    for a, b, w in src: i, j = int((b + .5) * s), int((a + .5) * s); heapq.heappush(H, (g[i, j], i, j)); seen[i, j] = True
    lim = int(vol * s * s)
    while H and n < lim:
        v, i, j = heapq.heappop(H); lvl = max(lvl, v); out[i, j] = 1; n += 1
        for d, e in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p, q_ = i + d, j + e
            if 0 < p < s - 1 and 0 < q_ < s - 1 and not seen[p, q_]: seen[p, q_] = True; heapq.heappush(H, (g[p, q_], p, q_))
    m = ndi.zoom(ndi.gaussian_filter(out, 1.6), res / s, order=3); d = ndi.distance_transform_edt(m > .5) / (res / size); return ss(.42, .58, m) * (.1 + np.minimum(d / .05, 1) * .9)

def drops(shape, size, o, d, n, spd, seed, big=.012, gravity=3., tail=1.):
    """a burst from o (metres, image space, y down) along d: drops land as ellipses drawn out along their flight"""
    r = np.random.default_rng(seed); H, W = shape; px = W / size; t = np.zeros(shape, np.float32)
    for _ in range(n):
        a = np.arctan2(d[1], d[0]) + r.normal(0, .5 if d[2] else 3.2); v = spd * r.gamma(1.6, .6); rad = big * r.pareto(2.2) * .28 + .0012; rad = min(rad, big * 1.6); L = v * r.uniform(.2, 1); x = o[0] + np.cos(a) * L; y = o[1] + np.sin(a) * L + gravity * (L / max(v, .1)) ** 2 * .05; st = 1 + v * r.uniform(.4, 2.4) * tail; ell(t, x * px, y * px, rad * px * st, rad * px, a, r.uniform(.35, 1.)); 
        if st > 2 and rad > .004: ell(t, (x + np.cos(a) * rad * st * 1.5) * px, (y + np.sin(a) * rad * st * 1.5) * px, rad * px * .35, rad * px * .3, a, .6)
    return t
def ell(t, cx, cy, a, b, ang, k):
    R = int(max(a, b) + 3); x0, x1, y0, y1 = int(cx) - R, int(cx) + R + 1, int(cy) - R, int(cy) + R + 1; H, W = t.shape
    if x1 < 1 or y1 < 1 or x0 >= W or y0 >= H: return
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H); y, x = np.mgrid[y0:y1, x0:x1]; c, s = np.cos(ang), np.sin(ang); u, v = ((x - cx) * c + (y - cy) * s) / max(a, .7), (-(x - cx) * s + (y - cy) * c) / max(b, .7); w = 1 + .25 * u; q = u * u + (v * w) ** 2; t[y0:y1, x0:x1] = np.maximum(t[y0:y1, x0:x1], np.sqrt(np.clip(1.15 - q, 0, 1)) * k)
def runs(t, size, seed, n=30, thr=.45, long=.9):
    """wherever enough has landed on a wall it lets go and runs, thinning as it goes, a bead at its foot"""
    r = np.random.default_rng(seed); H, W = t.shape; px = W / size; ys, xs = np.nonzero(t > thr); base = t.copy()
    if not len(ys): return t
    for k in r.choice(len(ys), min(n, len(ys)), replace=False):
        x, y = float(xs[k]), float(ys[k]); w = r.uniform(.0022, .0062) * px; L = r.gamma(2., long / 3) * px; v = 0.; steps = int(L)
        for s_ in range(steps): u = s_ / max(steps, 1); v = v * .92 + r.normal(0, .035); x += v * .4; ww = w * (1 - .45 * u); ell(t, x, y + s_, ww, ww, 0, .5 * (1 - .35 * u) + .1)
        ell(t, x, y + steps, w * 1.15, w * 1.9, 0, .95)
    return t
def hand(seed, res_m=1 / 512):
    """a palm and five fingers pressed flat: the worker's own hand, seen square on"""
    z = np.load(ref + '/man_ref.npz'); import json; V, tri, W, B = z['V'], z['tri'], z['W'], z['B']; J = 9 + 1 - 0; j = 10; M = np.linalg.inv(B[j]); on = W[:, j] > .5; P = V @ M[:3, :3].T + M[:3, 3]; Q = P[on]; N = np.linalg.svd(Q - Q.mean(0), full_matrices=False)[2]; ax = N[2]; u, v = N[0], N[1]; d = (Q - Q.mean(0)) @ ax; X, Y = (Q - Q.mean(0)) @ u, (Q - Q.mean(0)) @ v
    s = 160; m = np.zeros((s, s), np.float32); idx = -np.ones(len(V), int); idx[np.nonzero(on)[0]] = np.arange(on.sum()); T = idx[tri]; T = T[(T >= 0).all(1)]; from PIL import ImageDraw; im = Image.new('L', (s, s)); D = ImageDraw.Draw(im); f = lambda i: ((X[i] * 600 + s / 2), (Y[i] * 600 + s / 2))
    for q in T: D.polygon([f(i) for i in q], fill=255)
    return ndi.gaussian_filter(np.asarray(im, np.float32) / 255, 1.2)

R = np.random.default_rng(5); P = 1024
for i, (v, src, sd) in enumerate((( .30, ((0, 0, 1.2),), 3), (.24, ((-.12, .02, 1.), (.16, -.05, .7)), 14), (.20, ((0, .05, 1.), (.05, -.2, .5)), 27))):
    t = spread(2.4, P, v, sd, src); t = np.maximum(t, drops((P, P), 2.4, (1.2, 1.2), (1, 0, 0), 60, .95, sd + 1, .010, 0, .6)); film(f'pool{i}', t, 2.4, .25, sd)
for i in range(4):
    sd = 40 + i * 9; a = R.uniform(0, 6.28); t = drops((P // 2, P // 2), 1., (.5 - np.cos(a) * .18, .5 - np.sin(a) * .18), (np.cos(a), np.sin(a), 1), 150, .34, sd, .016, 0, 1.); t = np.maximum(t, spread(1., P // 2, .035 + .02 * i, sd, ((-np.cos(a) * .12, -np.sin(a) * .12, .5),)) * 1.); film(f'splat{i}', t, 1., .45, sd)
def dragged(sd, wd, seed): # something heavy pulled along the floor, wet: streaked, skipping, hands trying to hold
    t = np.zeros((P, P), np.float32); y, x = np.mgrid[0:P, 0:P] / P * 2.; c = 1. + .05 * np.sin(y * np.pi * 2 + sd) ; u = np.abs(x - c) / wd; st = pn((P, P), 90, 2, seed) * .55 + pn((P, P), 31, 3, seed + 1) * .45; return ss(1.1, .75, u + (st - .5) * .5) * ss(.3, .62, st + .15 * pn((P, P), 3, 6, seed + 2)) * (.35 + .5 * st), st
for i in range(2): t, st = dragged(i, .30, 60 + i); film(f'drag{i}', np.maximum(t, drops((P, P), 2., (1., 1.), (1, 0, 0), 40, .9, 61 + i, .008, 0, .5) * .8), 2., .6, 62 + i, smear=st)
Hp, S = (1536, 1024), 2.; hd = hand(1); hp = lambda t, x, y, a, k, sl=0., sd=0: stamp(t, hd, x, y, a, k, sl, sd)
def stamp(t, m, x, y, ang, k, slide, sd):
    px = 512; r = ndi.rotate(m, np.degrees(ang), reshape=True, order=1); r = ndi.zoom(r, px / 600., order=1); h, w = r.shape; sk = pn((h, w), 9, 9, sd + 3) * .5 + pn((h, w), 33, 33, sd + 4) * .5; r = r * ss(.22, .55, sk) ; n = max(1, int(slide * px / 2)); Y, X = int(y * px - h / 2), int(x * px - w / 2)
    for s in range(n):
        q = r * k * (1 if s == 0 else .55 * (1 - s / n)); yy = Y + s * 2; a, b = max(yy, 0), min(yy + h, t.shape[0]); c, d = max(X, 0), min(X + w, t.shape[1])
        if a < b and c < d: t[a:b, c:d] = np.maximum(t[a:b, c:d], q[a - yy:b - yy, c - X:d - X])
Z = lambda: np.zeros(Hp, np.float32)
t = np.maximum(drops(Hp, S, (.4, 1.75), (1, -.55, 1), 420, .95, 101, .015, 3.), 0); film('wall0', runs(t, S, 102, 34), S, .4, 103)               # a cut throat, side on
t = drops(Hp, S, (1.05, 1.15), (1, 0, 0), 520, .62, 111, .020, 1.5); t = np.maximum(t, np.pad(spread(1., 512, .06, 112, ((0, 0, .6),)), ((330, 694), (290, 222)))); film('wall1', runs(t, S, 113, 60, .5, 1.2), S, .35, 114)  # a skull against the wall
t = Z(); [hp(t, .55 + i * .2, 1.42 + i * .16, .35 + i * .22, .8, .0 if i < 2 else .9, 120 + i) for i in range(3)]; film('wall2', runs(t, S, 124, 9, .6, .5), S, .55, 125)     # hands, sliding down
t = Z(); y, x = np.mgrid[0:1536, 0:1024] / 512.; st = pn(Hp, 70, 3, 131) * .6 + pn(Hp, 23, 4, 132) * .4; bnd = np.abs(y - 1.78 - .10 * np.sin(x * 2.2)); t = ss(.16, .09, bnd + (st - .5) * .12) * ss(.32, .6, pn(Hp, 2, 90, 133) * .6 + pn(Hp, 3, 34, 134) * .4) * ss(1.75, .5, x) * ss(.08, .2, x) * .7; film('wall3', runs(t, S, 135, 16, .5, .6), S, .6, 136)            # dragged along it
t = Z(); r_ = np.random.default_rng(141)
for _ in range(26): x_ = r_.uniform(0, 2); w_ = r_.uniform(.003, .012); ell(t, x_ * 512, 0, w_ * 900, r_.uniform(10, 60), 0, 1.)
film('wall4', runs(t, S, 142, 60, .4, 2.1), S, .45, 143)                                                                                        # from the floor above
t = np.maximum(drops(Hp, S, (.9, 1.9), (.25, -1, 1), 700, 1.35, 151, .019, 4.), 0); t = np.maximum(t, np.pad(spread(1.6, 819, .09, 152, ((0, .1, .7),)), ((717, 0), (90, 115)))); film('wall5', runs(t, S, 153, 80, .45, 1.), S, .3, 154)  # butchered here
print('ok')

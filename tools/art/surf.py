"""Walls, floors and ceilings: scanned CC0 materials (Poly Haven) layered by their own height maps, worn, stained and
soaked. Everything tiles. Run: python surf.py <scans dir> <outdir> [name ...]"""
import sys, os, glob, numpy as np
from PIL import Image
from scipy import ndimage as ndi
from concurrent.futures import ProcessPoolExecutor
SRC, OUT = sys.argv[1:3]; PX = 512
from surf_util import *
def norm01(x): return (x - x.min()) / max(x.max() - x.min(), 1e-6)

class L:
    """a layer: linear colour, height in metres, normal, ao, roughness, metal"""
    def __init__(s, name, shape, period, relief=.004, flip=False, rot=False, dx=0, dy=0):
        H, W = shape; n = round(period * PX)
        def im(k, mode):
            p = glob.glob(f'{SRC}/{name}_{k}.*')[0]; i = Image.open(p); a = np.asarray(i.convert('L') if mode == 'L' and i.mode not in ('I;16', 'I') else i.convert('RGB') if mode != 'L' else i).astype(np.float32); a = a / (65535 if a.max() > 255 else 255)
            if a.ndim == 3 and mode == 'L': a = a[..., 0]
            a = np.stack([np.asarray(Image.fromarray(c).resize((n, n), Image.LANCZOS)) for c in (a.transpose(2, 0, 1) if a.ndim == 3 else [a])], -1)
            if rot: a = np.rot90(a, 1, (0, 1))
            a = np.roll(a, (int(dy * n), int(dx * n)), (0, 1)); a = np.tile(a, (int(np.ceil(H / n)), int(np.ceil(W / n)), 1))[:H, :W]; return np.clip(a, 0, 1)
        s.c = lin(im('c', 'RGB')); s.h = norm01(im('h', 'L')[..., 0]) * relief; o = im('r', 'RGB'); s.a, s.r, s.m = o[..., 0], o[..., 1], o[..., 2]; m = im('n', 'RGB') * 2 - 1; s.n = m
        if rot: s.n = np.stack([-m[..., 1], m[..., 0], m[..., 2]], -1)
    def tint(s, col, k=1., sat=0., gain=1.):
        l = (s.c @ np.array([.2126, .7152, .0722], np.float32))[..., None]; base = l * (1 - sat) + s.c * sat; s.c = np.clip((s.c * (1 - k) + base * (np.asarray(col) / (np.asarray(col) @ [.2126, .7152, .0722])) * k) * gain, 0, 1); return s
def over(a, b, m, step=0.): # b laid over a where m; step: how far its face stands proud (m)
    r = L.__new__(L); r.c = mix(a.c, b.c, m); r.h = a.h * (1 - m) + (b.h + step) * m; r.r = mix(a.r, b.r, m); r.m = mix(a.m, b.m, m); r.a = mix(a.a, b.a, m); n = mix(a.n, b.n, m); e = m * step; gx = (np.roll(e, -1, 1) - np.roll(e, 1, 1)) / 2 * PX; gy = (np.roll(e, 1, 0) - np.roll(e, -1, 0)) / 2 * PX; r.n = np.stack([n[..., 0] - gx, n[..., 1] - gy, n[..., 2]], -1); sh = np.clip(ndi.gaussian_filter(e, 5, mode='wrap') - e, 0, 1) / max(abs(step), 1e-5) if step else 0; r.a = r.a * (1 - np.clip(sh, 0, 1) * .55); return r
def stain(s, col, m, rough=None, wet=0.): s.c = mix(s.c, s.c * .25 + np.asarray(col) * .75, m); s.r = s.r if rough is None else mix(s.r, rough, m); s.r = s.r * (1 - wet * m); return s
def crev(s, w=9): return np.clip((ndi.gaussian_filter(s.h, w, mode='wrap') - s.h) / .0012, 0, 1) # how deep in a crevice
def save(name, s):
    n = s.n / np.maximum(np.linalg.norm(s.n, axis=-1, keepdims=True), 1e-6); f = lambda a, k, q: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{OUT}/{name}_{k}.webp', quality=q, method=6)
    f(np.clip(s.c, 0, 1) ** (1 / 2.2), 'c', 82); f(n * .5 + .5, 'n', 84); f(np.stack([s.a, np.clip(s.r, .04, 1), s.m], -1), 'o', 74)

W3 = (3 * PX, 2 * PX); F2 = (2 * PX, 2 * PX); C2 = (PX, PX); Yw = (1 - (np.arange(W3[0]) + .5) / W3[0])[:, None] * 3 * np.ones((1, W3[1]), np.float32) # metres off the floor
GR, RU, SO, MO = srgb(38, 30, 20), srgb(96, 46, 16), srgb(12, 10, 9), srgb(34, 40, 18)
def runs(shape, s, n=26, top=1., wmin=.004, wmax=.016, lo=.3, hi=2.2):
    """water running down from the top (or from height top), wandering, fading"""
    H, W = shape; r = np.random.default_rng(s); m = np.zeros(shape, np.float32); y = np.arange(H) / PX; x = np.arange(W) / PX
    for _ in range(n):
        x0 = r.uniform(0, W / PX); y0 = r.uniform(0, top) if top > 0 else 0; ln = r.uniform(lo, hi); w = r.uniform(wmin, wmax); xc = x0 + np.cumsum(r.normal(0, .0009, H)); on = ss(y0 - .01, y0 + .02, y) * ss(y0 + ln, y0 + ln * .3, y) * r.uniform(.3, 1); d = np.abs((x[None] - xc[:, None] + W / PX / 2) % (W / PX) - W / PX / 2); m = np.maximum(m, np.exp(-(d / w) ** 2) * on[:, None])
    return m
def age(s, seed, dirt=.8, rust=.5, low=.8, damp=.5, top=.4): # the years, on a wall
    cr = crev(s); f = fbm(W3, 4, 6, seed); g = fbm(W3, 14, 21, seed + 1); s = stain(s, GR, np.clip(cr * .85 * dirt + ss(.52, .8, f) * .5 * dirt, 0, .95)); s = stain(s, GR * .7, np.clip(ss(.85, .0, Yw + (f - .5) * .9) * low, 0, .92)); s = stain(s, SO, np.clip(ss(2.45, 3.05, Yw + (f - .5) * .7) * top, 0, .85)); w = runs(W3, seed + 2); s = stain(s, GR * .55, w * .75 * dirt); w2 = runs(W3, seed + 3, 9, .8, .004, .022); s = stain(s, RU, w2 * rust, wet=.2); s = stain(s, MO * .6, ss(.55, .75, g * .6 + ss(.5, 0, Yw) * .35) * damp, wet=.45); s.c = s.c * (.72 + .5 * f[..., None]); return s
def band(lo, up, y, trim=None, seed=1, th=.012): # lower and upper finishes with a rail or a painted line where they meet
    m = ss(y - .003, y + .003, Yw + (0 if trim is not None else (fbm(W3, 6, 9, seed) - .5) * .02)); s = over(lo, up, m, 0)
    if trim is not None: q = (np.abs(Yw - y) < th).astype(np.float32); q = ndi.gaussian_filter(q, 1.2); b = L.__new__(L); b.c = np.ones_like(s.c) * trim; b.h = np.zeros_like(s.h); b.r = np.full_like(s.r, .45); b.m = np.zeros_like(s.m); b.a = np.ones_like(s.a); b.n = np.zeros_like(s.n) + [0, 0, 1]; s = over(s, b, q, .008)
    return s
def chip(s, under, seed, amt=.6, step=.0016, fx=7, bias=None): # finish gone in flakes, more where the surface stands proud
    n = fbm(W3 if s.h.shape == W3 else s.h.shape, fx, int(fx * s.h.shape[0] / s.h.shape[1]), seed, 6) + (norm01(s.h) - .5) * .12 + (0 if bias is None else bias); t = np.quantile(n, 1 - .22 * amt); m = ss(t, t + .012, n); return over(s, under, m, -step), m

def walls():
    def tiles(seed, tone, sat=.35, gain=1., miss=.05):
        t = L('long_white_tiles', W3, 1., .003).tint(srgb(*tone), .55, sat, gain); u = L('cracked_concrete_wall', W3, 2., .004).tint(srgb(120, 108, 92), .6, .3, .55); r = np.random.default_rng(seed); g = r.random((24, 8)) < miss; g = np.repeat(np.repeat(g, W3[0] // 24, 0), W3[1] // 8, 1).astype(np.float32); g = ndi.gaussian_filter(g, 1.) * 1.; edge = fbm(W3, 24, 36, seed + 9, 4); g = ss(.42, .5, g * .85 + edge * .15); return over(t, u, g, -.007)
    def paint(seed, col, gain=1., per=2.): p = L('peeling_painted_wall', W3, per, .003); p.tint(srgb(*col), 1., 0., gain); return p
    def plant(k, tone, low): s = band(paint(k, low, .42), tiles(k * 7 + 3, tone, gain=.72), 1.06, srgb(20, 18, 16), k); s, m = chip(s, L('rough_concrete', W3, 1., .003).tint(srgb(104, 92, 78), .7, .2, .34), k + 40, .45, bias=ss(1.1, .2, Yw) * .12 - .06); return age(s, k * 13 + 5)
    yield 'plant0', lambda: plant(1, (196, 190, 166), (58, 78, 62))
    yield 'plant1', lambda: plant(2, (166, 182, 180), (62, 82, 88))
    yield 'plant2', lambda: plant(3, (196, 172, 132), (86, 68, 50))
    yield 'ward', lambda: age(band(tiles(31, (120, 148, 130), .2, .5, .03), tiles(37, (190, 204, 190), .2, .78, .035), 1.2, srgb(26, 40, 32), 5), 61, .7, .35, .7)
    def sewer(): s = L('worn_brick_wall', W3, 2., .012).tint(srgb(118, 96, 78), .5, .5, .42); s = age(s, 71, .9, .3, .5, .6); wl = ss(1.12, .98, Yw + (fbm(W3, 8, 12, 72) - .5) * .18); s = stain(s, srgb(22, 26, 10), wl * .93, .3); s.r = mix(s.r, .16, wl * .8); sl = ss(.5, .62, fbm(W3, 10, 5, 73)) * wl; s.c = mix(s.c, srgb(44, 58, 20), sl * .5); salt = ss(.6, .75, fbm(W3, 9, 12, 74)) * (1 - wl); s.c = mix(s.c, srgb(170, 164, 146), salt * .35); return s
    yield 'sewer', sewer
    yield 'factory', lambda: age(chip(band(paint(8, (52, 74, 58), .4), L('worn_plaster_wall', W3, 2., .005).tint(srgb(176, 164, 132), .5, .5, .62), 1.45, srgb(160, 118, 26), 8, .035), L('rough_concrete', W3, 1., .003).tint(srgb(96, 86, 74), .7, .2, .34), 81, .5)[0], 82, .95, .75, .9)
    def freezer(): s = L('corrugated_iron', W3, 1., .006).tint(srgb(150, 168, 180), .6, .3, .62); s = age(s, 91, .35, .55, .5, 0, 0); fr = ss(.42, .75, fbm(W3, 9, 13, 92, 6) + ss(1.4, 3., Yw) * .3 + crev(s) * .15); s.c = mix(s.c, srgb(206, 220, 230), fr * .85); s.r = mix(s.r, .55, fr); s.m = s.m * (1 - fr); s.h = s.h + fr * .002 * fbm(W3, 80, 120, 93, 3); g = fbm(W3, 70, 105, 94, 3) * fr * .004; s.n = s.n + np.stack([-(np.roll(g, -1, 1) - np.roll(g, 1, 1)) * PX / 2, -(np.roll(g, 1, 0) - np.roll(g, -1, 0)) * PX / 2, g * 0], -1); return s
    yield 'freezer', freezer
    def smoke(): s = L('broken_brick_wall', W3, 2., .012).tint(srgb(104, 84, 68), .85, .25, .4); s = age(s, 101, 1., .1, .7, 0, 1.); so = ss(.38, .7, fbm(W3, 4, 6, 102) + ss(.6, 2.8, Yw) * .35); s = stain(s, SO, so * .9, .7); ta = ss(.55, .7, fbm(W3, 7, 4, 103)) * ss(1.7, .3, Yw); s.c = mix(s.c, srgb(96, 70, 34), ta * .5); s.r = mix(s.r, .28, ta * .8); return s
    yield 'smoke', smoke
    yield 'hall', lambda: age(band(L('concrete_wall_001', W3, 2., .003).tint(srgb(110, 108, 102), .6, .3, .3), L('rusty_painted_metal', W3, 2., .006).tint(srgb(92, 98, 100), 1., .06, .42), .9, srgb(150, 112, 20), 11, .03), 111, .8, .8, .8)
    def hallup(): s = L('rusty_painted_metal', W3, 2., .006).tint(srgb(92, 98, 100), 1., .06, .36); return age(s, 113, .7, .9, 0, 0, 0)
    yield 'hallup', hallup
    yield 'boiler', lambda: age(band(paint(12, (44, 66, 50), .34), L('damaged_plaster', W3, 2., .006).tint(srgb(150, 140, 118), .5, .6, .5), 1.5, srgb(18, 24, 18), 12), 121, 1., .8, .9, .7)
    yield 'stair', lambda: age(L('cracked_concrete_wall', W3, 2., .005).tint(srgb(128, 122, 110), .7, .3, .42), 131, .9, .4, .8, .4)
    def clock(): t = L('square_tiles_03', W3, 1., .003).tint(srgb(112, 122, 104), .8, .1, .5); s = band(t, L('worn_plaster_wall', W3, 2., .005).tint(srgb(170, 172, 140), .6, .4, .62), 1.35, srgb(24, 30, 22), 14); return age(s, 141, .8, .4, .7)
    yield 'clock', clock
    # the farm: paper her mother hung, gone brown; tongue and groove below. The kitchen's boards; the cellar's
    def paper(k, col, ink): p = L('floral_jacquard', W3, 1., .001); m = norm01(p.c.mean(-1)); m = ss(.35, .65, m); b = L('white_plaster_02', W3, 2., .002); b.c = mix(srgb(*col) * (.7 + .5 * norm01(b.c.mean(-1))[..., None]), srgb(*ink), (1 - m) * .75); b.r = np.full_like(b.r, .82); st = np.abs((np.arange(W3[1]) / W3[1] * 4) % 1 - .5) < .012; b.h = b.h * 0; b.c = b.c * (1 - .25 * st[None, :, None]); u = L('cracked_concrete_wall', W3, 2., .004).tint(srgb(140, 120, 92), .7, .3, .42); s, m2 = chip(b, u, k + 3, .75, .0014, 3); return s
    def farm(k, col, ink, wood): s = band(L('distressed_painted_planks', W3, 1., .004).tint(srgb(*wood), .8, .4, .52), paper(k, col, ink), 1.0, srgb(*[int(x * .55) for x in wood]), k, .028); return age(s, k + 5, .75, .15, .55, .25, .7)
    yield 'farm0', lambda: farm(151, (150, 134, 88), (84, 62, 38), (134, 128, 104)); yield 'farm1', lambda: farm(161, (122, 136, 116), (62, 74, 60), (140, 130, 108))
    yield 'farm2', lambda: age(L('green_rough_planks', W3, 2., .006).tint(srgb(122, 138, 108), .55, .5, .5), 171, .85, .1, .7, .25, .6)
    yield 'cellar', lambda: age(L('weathered_planks', W3, 2., .008).tint(srgb(96, 80, 62), .4, .6, .5), 181, .9, 0, .9, .4, .8)

def wear(s, seed, dirt=.6, wet=.35, shape=F2): f = fbm(shape, 3, 3, seed); g = fbm(shape, 9, 9, seed + 1); s = stain(s, GR * .8, np.clip(crev(s) * .9 * dirt + ss(.5, .8, f) * .6 * dirt, 0, .95)); p = ss(.56, .62, f + (.5 - norm01(s.h)) * .10); s.c = s.c * (1 - .45 * p * wet * 2)[..., None]; s.r = mix(s.r, .07, np.clip(p * wet * 2.2, 0, .97)); fl = np.clip(p * wet * 2.2, 0, 1); s.n = mix(s.n, np.array([0, 0, 1.], np.float32), fl * .92); s.a = mix(s.a, 1., fl * .7); s.c = s.c * (.7 + .5 * g[..., None]); return s
def floors():
    yield 'fplant', lambda: wear(L('damaged_concrete_floor', F2, 2., .004).tint(srgb(112, 104, 92), .5, .4, 1.0), 201, .6, .42)
    yield 'fward', lambda: wear(L('floor_tiles_06', F2, 2., .002).tint(srgb(150, 156, 146), .7, .2, .42), 211, .8, .3)
    yield 'fsewer', lambda: wear(L('gravel_concrete_03', F2, 2., .006).tint(srgb(84, 80, 62), .6, .3, .5), 221, .7, .6)
    yield 'ffactory', lambda: wear(L('worn_tile_floor', F2, 1., .006).tint(srgb(108, 92, 80), .4, .6, .85), 231, .6, .5)
    def ff(): s = L('metal_plate', F2, 1., .004).tint(srgb(120, 130, 138), .85, .1, 1.1); s = wear(s, 241, .4, .1); fr = ss(.4, .66, fbm(F2, 6, 6, 242, 6)); s.c = mix(s.c, srgb(200, 214, 224), fr * .8); s.r = mix(s.r, .5, fr); s.m = s.m * (1 - fr); return s
    yield 'ffreezer', ff
    def fs(): s = wear(L('grey_tiles', F2, 2., .004).tint(srgb(104, 80, 50), .4, .7, .6), 251, .9, .5); return s
    yield 'fsmoke', fs
    yield 'fhall', lambda: wear(L('hangar_concrete_floor', F2, 2., .002).tint(srgb(120, 120, 116), .6, .3, 2.6), 261, .55, .32)
    yield 'fboiler', lambda: wear(L('concrete_floor_damaged_01', F2, 2., .004).tint(srgb(94, 90, 78), .5, .4, .9), 271, .7, .6)
    yield 'fclock', lambda: wear(L('square_tiles_03', F2, 1., .003).tint(srgb(120, 112, 96), .5, .5, .5), 281, .8, .3)
    yield 'ffarm', lambda: wear(L('old_wood_floor', F2, 2., .004, rot=True).tint(srgb(92, 66, 42), .4, .7, .8), 291, .6, .06)
    yield 'fkitchen', lambda: wear(L('floor_tiles_06', F2, 1., .002).tint(srgb(150, 132, 100), .55, .4, .5), 301, .7, .1)
    yield 'fcellar', lambda: wear(L('brown_mud_dry', F2, 2., .008).tint(srgb(86, 68, 48), .4, .6, .7), 311, .4, .2)
    yield 's1', lambda: wear(L('metal_grate_rusty', F2, .5, .01).tint(srgb(96, 84, 74), .6, .5, .7), 321, .5, .1)
    yield 's2', lambda: wear(L('terracotta_floor_tiles', F2, 2., .003).tint(srgb(120, 62, 44), .3, .8, .8), 331, .7, .45)
    yield 's3', lambda: wear(L('brown_mud_dry', F2, 1., .008).tint(srgb(140, 112, 66), .7, .4, .9), 341, .4, .1)
    yield 's4', lambda: wear(L('metal_plate', F2, 1., .004).tint(srgb(110, 108, 102), .8, .2, 1.), 351, .5, .15)
def ceils():
    def c(n, per, col, gain, seed, relief=.004, sat=.3, damp=.5): s = L(n, F2, per, relief).tint(srgb(*col), .7, sat, gain); f = fbm(F2, 3, 3, seed); ring = np.exp(-((f - .56) / .012) ** 2); s = stain(s, srgb(74, 48, 20), np.clip(ring * .8 + ss(.56, .66, f) * .35, 0, 1) * damp); s = stain(s, SO, ss(.5, .8, fbm(F2, 7, 7, seed + 1)) * .6); return s
    yield 'cplant', lambda: c('concrete_wall_001', 2., (112, 104, 92), .26, 401)
    yield 'cward', lambda: c('white_plaster_02', 2., (150, 152, 138), .42, 411)
    yield 'csewer', lambda: c('worn_brick_wall', 2., (92, 82, 66), .26, 421, .01)
    yield 'cfactory', lambda: c('rusty_metal_sheet', 2., (104, 92, 78), .3, 431, .003, .6)
    yield 'cfreezer', lambda: c('corrugated_iron', 1., (150, 166, 178), .42, 441, .005, .3, .1)
    yield 'csmoke', lambda: c('weathered_planks', 2., (62, 46, 34), .3, 451, .008, .6, .2)
    yield 'chall', lambda: c('corrugated_iron_02', 1., (96, 100, 102), .5, 461, .006, .2, .4)
    yield 'cboiler', lambda: c('rough_concrete', 1., (92, 90, 80), .16, 471)
    yield 'cclock', lambda: c('white_plaster_02', 2., (150, 148, 124), .4, 481)
    yield 'cfarm', lambda: c('distressed_painted_planks', 1., (140, 130, 104), .34, 491, .004, .4, .8)
ALL = [(n, k) for k in ('walls', 'floors', 'ceils') for n in dict(globals()[k]())]
TARGET = dict(walls=.17, floors=.105, ceils=.13); SPECIAL = dict(plant0=.21, plant1=.2, plant2=.18, ward=.24, freezer=.3, smoke=.075, hall=.12, hallup=.1, cellar=.09, sewer=.12, ffreezer=.2, fsmoke=.09, ffarm=.09, csmoke=.06, cfreezer=.17)
def one(a):
    n, k = a; s = dict(globals()[k]())[n](); l = (np.clip(s.c, 0, 1) @ [.2126, .7152, .0722]).mean(); s.c = np.clip(s.c * (SPECIAL.get(n, TARGET[k]) / l), 0, .82); save(n, s); return n, float((np.clip(s.c, 0, 1) @ [.2126, .7152, .0722]).mean()), float(s.r.mean())
if __name__ == '__main__':
    want = sys.argv[3:]; todo = [a for a in ALL if not want or a[0] in want]
    with ProcessPoolExecutor(4) as ex:
        for r in ex.map(one, todo): print('%-9s albedo %.3f rough %.2f' % r)

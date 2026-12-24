"""The scans the machines' finishes are layered from in the shader (hard.js), packed. Run: python finish.py <pbr dir> <ambientCG dir> <outdir>
hard_a: paint detail, paint roughness, where it chips | hard_b: steel detail, steel roughness, dirt | hard_rc/_rn: rust | hard_pn: paint and steel relief
Sources (CC0): Poly Haven green_metal_rust, rusty_metal_04, rust_coarse_01, blue_metal_plate; ambientCG Metal012, Metal032"""
import sys, numpy as np
from PIL import Image
from scipy import ndimage as ndi
A, G, O = sys.argv[1:4]; N = 1024
L = lambda p, m='L': np.asarray(Image.open(p).convert(m).resize((N, N), Image.LANCZOS), np.float32) / 255
def flat(a, s=90): return a - ndi.gaussian_filter(a, s, mode='wrap') # its large light and dark out, so it never shows as a repeat
def norm(a): lo, hi = np.percentile(a, [1, 99]); return np.clip((a - lo) / (hi - lo), 0, 1)
def eq(a): r = np.argsort(np.argsort(a.ravel())).reshape(a.shape) / a.size; return r.astype(np.float32) # every threshold t covers a share t of the surface
def save(n, a, q=88): Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{O}/{n}.webp', quality=q, method=5)
gm = L(f'{A}/green_metal_rust_c.jpg'); gr = L(f'{A}/green_metal_rust_r.jpg', 'RGB')[..., 1]; r4 = L(f'{A}/rusty_metal_04_c.jpg', 'RGB'); bl = L(f'{A}/blue_metal_plate_r.jpg', 'RGB')[..., 1]
redness = r4[..., 0] - r4[..., 2]; chip = eq(ndi.gaussian_filter(redness, .8) + .35 * ndi.gaussian_filter(redness, 14, mode='wrap'))
save('hard_a', np.stack([.5 + flat(gm) * 1.6, norm(flat(gr, 60)) * .5 + .25 + norm(flat(bl, 60)) * .25, chip], -1))
m12 = L(f'{G}/Metal012/Metal012_1K-JPG_Roughness.jpg'); m32 = L(f'{G}/Metal032/Metal032_1K-JPG_Roughness.jpg'); m12c = L(f'{G}/Metal012/Metal012_1K-JPG_Color.jpg')
rng = np.random.default_rng(3); sc = np.zeros((N, N), np.float32) # years of being wiped, knocked and dragged across: fine scratches, mostly one way
from PIL import ImageDraw
im = Image.new('F', (N, N)); d = ImageDraw.Draw(im)
for i in range(1500):
    x, y = rng.uniform(0, N, 2); a = rng.normal(0, .22) if rng.random() < .75 else rng.uniform(0, 3.14); l = rng.exponential(70) + 8; v = float(rng.uniform(.15, 1) ** 2)
    for ox in (0, -N, N): d.line([x + ox, y, x + ox + np.cos(a) * l, y + np.sin(a) * l], fill=v, width=1)
sc = ndi.gaussian_filter(np.asarray(im), .55); dirt = eq(ndi.gaussian_filter(flat(L(f'{A}/rust_coarse_01_c.jpg'), 120), 2) + .5 * flat(gm, 200) + .02 * rng.standard_normal((N, N)))
save('hard_b', np.stack([.5 + flat(m12c) * 3 + sc * .16, norm(m12) * .4 + norm(m32) * .25 + .15 + sc * .5, dirt], -1))
rc = L(f'{A}/rust_coarse_01_c.jpg', 'RGB'); rc = np.clip(rc + (rc.mean((0, 1)) - ndi.gaussian_filter(rc, (120, 120, 0), mode='wrap')) * .7, 0, 1); save('hard_rc', rc * np.array([.62, .55, .52]))
def nrm(h, k): gy, gx = np.gradient(h, axis=(0, 1)); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2; gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2; return np.clip(.5 - gx * k, 0, 1), np.clip(.5 + gy * k, 0, 1)
pn = L(f'{A}/green_metal_rust_n.jpg', 'RGB'); sx, sy = nrm(-sc, .9); save('hard_pn', np.stack([pn[..., 0], pn[..., 1], (sx + sy) / 2], -1), 92)
save('hard_rn', L(f'{A}/rust_coarse_01_n.jpg', 'RGB'), 90)

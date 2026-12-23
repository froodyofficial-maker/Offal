"""His apron: a scanned hide, years of blood in it. Run: python apron.py <scans> <outdir>"""
import sys, numpy as np
import surf as S
from surf_util import *
H, W = 1536, 640; sh = (H, W); s = S.L('brown_leather', sh, 640 / 512, .0012); s.tint(srgb(74, 50, 32), .5, .7, .55); y = np.arange(H)[:, None] / H * np.ones((1, W)); x = np.arange(W)[None] / W * np.ones((H, 1))
f = fbm(sh, 3, 7, 1); g = fbm(sh, 11, 26, 2); cr = 1 - np.abs(fbm(sh, 14, 34, 3, 4) * 2 - 1); crk = ss(.90, .985, cr) * ss(.35, .6, f); s.h = s.h - crk * .0014 + fbm(sh, 5, 9, 4, 3) * .004; s = S.stain(s, srgb(18, 12, 9), crk * .8); s.c = mix(s.c, srgb(118, 88, 60), ss(.6, .85, g) * .35)
e = np.minimum(np.minimum(x, 1 - x) * W, np.minimum(y, 1 - y) * H); hem = ss(9, 7, np.abs(e - 14)); st = (np.abs(e - 14) < 2.2) & (((np.where(np.minimum(x, 1 - x) * W < np.minimum(y, 1 - y) * H, y * H, x * W)) % 14) < 9); s.h = s.h + ss(20, 16, e) * .0016; s.c = mix(s.c, srgb(150, 126, 92), st * .8)
import types; soak = np.clip(ss(.28, .72, y + (f - .5) * .5) * .9, 0, 1); rn = S.runs(sh, 6, 40, 1.6, .004, .013, .5, 1.6); spl = ss(.6, .68, fbm(sh, 7, 17, 7, 6)); hand = 0; b = np.clip(np.maximum(np.maximum(soak, rn * .95), spl * .9), 0, 1); fresh = fbm(sh, 6, 14, 8); col = mix(srgb(34, 5, 4), srgb(104, 10, 7), ss(.45, .75, fresh)[..., None] if False else ss(.45, .75, fresh)); s.c = mix(s.c, col, b * .9); s.r = mix(np.clip(s.r, .45, .8), .16 + .4 * ss(.65, .4, fresh), b); s.h = s.h + b * .0006; s.m = s.m * 0
hh = s.h; gx = (np.roll(hh, -1, 1) - np.roll(hh, 1, 1)) / 2 * 1100; gy = (np.roll(hh, 1, 0) - np.roll(hh, -1, 0)) / 2 * 1100; s.n = np.stack([s.n[..., 0] * .6 - gx, s.n[..., 1] * .6 - gy, s.n[..., 2]], -1); s.a = np.clip(s.a * (1 - crk * .5), 0, 1); S.OUT = sys.argv[2]; S.save('apron', s)

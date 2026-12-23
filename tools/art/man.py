"""The workers, living and dead: one man, his coveralls and boots. Run: python man.py <outdir> [--proof] [--fast]"""
import sys, numpy as np, mh, bl, glb, bpy
import garment as gm
from body import *
from skimage import measure
out = sys.argv[1]; proof = '--proof' in sys.argv; RES = 1024 if '--fast' in sys.argv else 2048; J = mh.JOINTS
h = mh.Human({'expression/units/caucasian/eye-left-closure': .5, 'expression/units/caucasian/eye-right-closure': .38, 'expression/units/caucasian/mouth-parling': .35, 'head/head-fat-incr': .15, 'nose/nose-hump-incr': .3, 'cheek/LR-cheek-bones-incr': .3, 'chin/chin-width-incr': .3},
             macro=(('old', .45), ('young', .55)), blend=[('average', 'average', .6), ('max', 'average', .4)]); mh.fit(h, mh.RIG_MAN)
b = Body(h, mh.RIG_MAN, RES).maps(); V, P, N, L = b.V, b.P, b.Nm, b.L; jt = h.joint; bt = np.unique(b.tri[b.part == 0]); rootY = b.B[0][1, 3]; neckY = b.B[2][1, 3]; hc = jt('head'); hand = b.w('handL', 'handR'); face = b.w('head', 'jaw')
# ---- the skin ----
c, ht, r = skin(b, s=21, old=.75); n1 = fbm(P, 30, 4, 80); up = b.w('elL', 'elR', 'handL', 'handR')
c = mix(c, rgb(150, 92, 84), np.clip(ss(.4, .7, fbm(P, 40, 3, 33)) * (face * (N[..., 2] > .2) * .28 + hand * .3), 0, 1)) # what colour is left in the nose, the cheeks, the knuckles
liv = ss(.1, -.5, N[..., 2] + (n1 - .5) * .9) * (.75 + .5 * (fbm(P, 9, 3, 90) - .5)); c = mix(c, rgb(112, 62, 74), np.clip(liv, 0, 1) * .5 * (1 - face * .4)) # lividity: the blood settled where he lay
br = ss(.64, .74, fbm(P, 8, 4, 95)); c = mix(c, mix(rgb(84, 48, 66), rgb(120, 104, 60), n1), br * .6 * (b.pm == 0))
# hair: a cropped head, stubble
eyeY = V[np.unique(b.tri[b.part == 1])].mean(0)[1]; line = eyeY + .052 + (n1 - .5) * .018 - np.clip((.05 - (P[..., 2] - hc[2])) * 1.1, 0, .085); scalp = ss(0, .009, P[..., 1] - line) * (face > .5) * (b.pm == 0) * ss(.105, .085, np.abs(P[..., 0]) + (P[..., 1] < eyeY + .02) * .04)
hs = vnoise(P, [1500, 500, 1500], 41) * .5 + vnoise(P, [800, 300, 800], 42) * .5; c = mix(c, mix(rgb(22, 17, 14), rgb(58, 46, 36), hs), np.clip(scalp * (.62 + .5 * hs), 0, .96)); ht = ht + scalp * hs * .0011; r = r + scalp * .2
beard = ss(eyeY - .062, eyeY - .085, P[..., 1]) * ss(neckY + .035, neckY + .07, P[..., 1]) * (face > .4) * ss(-.03, .02, P[..., 2] - hc[2]) * (b.pm == 0); c = mix(c, rgb(66, 58, 52), beard * (.22 + .5 * ss(.55, .8, hs)))
brow = np.zeros_like(ht)
for k in (1, 2):
    e0 = V[np.unique(b.tri[b.part == k])].mean(0); d = P - e0; x = d[..., 0] * np.sign(e0[0]); brow = np.maximum(brow, np.exp(-((d[..., 1] - .0265 + x ** 2 * 4 - x * .08) / .0042) ** 2) * ss(-.02, -.012, x) * ss(.032, .02, x) * (d[..., 2] > 0)); k2 = np.exp(-(np.linalg.norm(d * [1, 1.2, .8], axis=-1) / .024) ** 2) * (b.pm == 0); c = mix(c, rgb(86, 50, 62), k2 * .55); r -= k2 * .06
c = mix(c, rgb(34, 26, 21), brow * (.4 + .6 * hs)); ht = ht + brow * hs * .0008
mth = V[np.unique(b.tri[np.isin(b.part, (3, 4))])].mean(0); lips = np.exp(-(np.linalg.norm((P - mth - [0, -.004, .018]) * [.62, 1.7, 1], axis=-1) / .0165) ** 2) * (b.pm == 0); c = mix(c, rgb(112, 74, 80), np.clip(lips, 0, 1) * .75)
# a beaten temple, blood from the nose and mouth, on the hands
bl_ = ss(.6, .68, fbm(P, 17, 5, 101) + np.exp(-(np.linalg.norm(P - (hc + [.075, .09, .06]), axis=-1) / .06) ** 2) * .55) * face; bl_ = np.maximum(bl_, ss(.63, .68, fbm(P, [20, 8, 20], 4, 107)) * (hand * .9 + up * .4))
rng = np.random.default_rng(4)
def drip(o, w, l, k):
    d = P - o; wv = (vnoise(P, [0, 48, 0], k) - .5) * .014; return np.exp(-((d[..., 0] + wv + d[..., 1] * .25) / w) ** 2) * ss(0, -.006, d[..., 1]) * ss(-l, -l * .4, d[..., 1]) * (d[..., 2] > -.07)
for q in range(6): bl_ = np.maximum(bl_, drip(mth + [.012 + rng.uniform(-.006, .02), 0, 0], rng.uniform(.0018, .0045), rng.uniform(.04, .13), 60 + q) * face)
for q in range(4): bl_ = np.maximum(bl_, drip(hc + [.06 + rng.uniform(-.02, .02), .10, .07], rng.uniform(.0018, .004), rng.uniform(.06, .14), 70 + q) * face)
bl_ = np.where(b.pm == 0, np.clip(bl_, 0, 1), 0); fr = fbm(P, 30, 3, 140); c = mix(c, mix(rgb(36, 6, 5), rgb(96, 9, 7), fr), bl_ * .92); r = r * (1 - bl_) + (.2 + .4 * fr) * bl_; ht += bl_ * .0004
c = mix(c, rgb(48, 40, 34), ss(.55, .8, fbm(P, 26, 4, 150)) * (.25 + hand * .3) * (b.pm == 0))
eyes_teeth(b, c, ht, r, cloud=.72, iris=(98, 86, 64), blood=.5, tooth=(182, 164, 126))
hole = slash(P, rootY + .03, neckY - .045); alpha = np.where((b.pm == 0) & (hole < 0) & (face < .3) & (up < .1), 0., 1.)
# ---- the coveralls ----
ank = jt('foot.L')[1] + .055; wrist = 'handL', 'handR'
def sel(w, p, nn): return w[J.index('handL')] + w[J.index('handR')] < .5 and w[J.index('neck')] + w[J.index('head')] + w[J.index('jaw')] < .42 and p[1] > ank
bl.reset(); g = gm.make(b, sel, 'coverall', RES, loose=.017, frames=36, pin=lambda X: ss(neckY - .075, neckY - .03, X[:, 1]) * .9, relax=9, stiff=5.)
M = g['map']; gP, gL, gN, gW = M['P'], M['L'], M['N'], M['W']; ga = gW[..., [J.index(q) for q in ('shL', 'shR', 'elL', 'elR')]].sum(-1); gl = gW[..., [J.index(q) for q in ('hipL', 'hipR', 'kneeL', 'kneeR')]].sum(-1)
fo = folds(gP, gL, 400); f1 = fbm(gP, 8, 4, 410); f2 = fbm(gP, 60, 3, 415); wv = vnoise(gL, [1100, 300, 1100], 5) * .5 + vnoise(gL, [300, 1100, 300], 6) * .5
gc = mix(rgb(66, 74, 84), rgb(98, 106, 112), f1 * .7 + f2 * .3) * (.8 + .34 * wv[..., None]); gh = fo + wv * .00035 + f2 * .0008; gr = .84 + .1 * f2; met = np.zeros_like(gr)
def line(d, w=.0016): return np.exp(-(d / w) ** 2)
def seam(d, on): # a flat-felled seam: a ridge with a row of stitches each side
    global gc, gh
    e = np.exp(-(d / .006) ** 2) * on; gh = gh + e * .0014 - line(d, .0012) * on * .001; st = (line(np.abs(d) - .0045, .0008) * on) * (np.sin((gP[..., 1] + gP[..., 0] + gP[..., 2]) * 2 * np.pi / .0065) > 0); gc = mix(gc, rgb(142, 140, 128), st * .75); gc = mix(gc, rgb(40, 44, 50), line(d, .0012) * on * .7)
x, y, z = gP[..., 0], gP[..., 1], gP[..., 2]; front = gN[..., 2] > .15; trunk = (ga + gl) < .45
seam(x - .022, front * trunk); seam(gL[..., 2] + .0, (np.abs(gN[..., 0]) > .55) * (ga + gl > .5)); waistY = rootY + .1; seam(y - waistY, trunk * 1.); seam(y - waistY - .035, trunk * 1.); seam(np.abs(np.abs(x) - .175), trunk * (y > neckY - .2))
for k in range(8): # brass snaps down the front
    d = np.hypot(x - .006, y - (waistY + .06 + k * .062)); on = front * trunk; s = ss(.0068, .0055, d) * on; gc = mix(gc, rgb(150, 122, 70), s); met = np.maximum(met, s); gr = gr * (1 - s) + .38 * s; gh = gh + s * .0018 * (1 - ss(0, .0065, d) * .5)
for sx in (-1, 1): # chest pockets with flaps, thigh pockets
    for (cx, cy, w2, h2) in ((sx * .092, neckY - .21, .052, .058),):
        dx, dy = np.abs(x - cx) - w2, np.abs(y - cy) - h2; d = np.maximum(dx, dy); on = front * trunk; gh = gh + ss(.002, -.002, d) * on * .0016; st = line(d + .004, .0009) * on * (np.sin((x + y) * 2 * np.pi / .0065) > 0); gc = mix(gc, rgb(142, 140, 128), st * .7); gc = mix(gc, rgb(38, 42, 48), line(d, .0014) * on * .8); fl = line(y - cy - h2 + .03, .0014) * (dx < 0) * on; gc = mix(gc, rgb(38, 42, 48), fl * .8); gh = gh + ss(0, .003, y - cy - h2 + .03) * (d < 0) * on * .0012
nx, ny = x + .092, y - (neckY - .21); nt = (np.abs(nx) < .036) & (np.abs(ny - .012) < .012) & front & trunk; gc = mix(gc, rgb(176, 168, 146), nt * .85); gc = mix(gc, rgb(60, 16, 14), nt * (np.abs(ny - .012) < .005) * (np.sin(nx * 700) + np.sin(nx * 431 + 1) > .1) * .85) # a name tape
kn = np.exp(-(np.linalg.norm(np.stack([np.abs(x) - abs(jt('lowerleg01.L')[0]), y - jt('lowerleg01.L')[1]], -1), axis=-1) / .06) ** 2) * front; gc = mix(gc, rgb(128, 128, 120), kn * .35)
gr2 = ss(.45, .75, fbm(gP, 14, 5, 430)); gc = mix(gc, rgb(44, 38, 30), gr2 * .5); gc = mix(gc, rgb(30, 26, 22), ss(rootY - .55, rootY - .85, y) * .6 * (.5 + f1))
bl_c = ss(.61, .67, fbm(gP, 12, 5, 440)); cut = slash(gP, rootY + .03, neckY - .045, wide=1.12); soak = np.clip(ss(.10, .0, cut + (f1 - .5) * .16) + ss(.0, -.4, y - (rootY + .28)) * ss(.16, .02, np.abs(x) + (f1 - .5) * .2) * trunk * front, 0, 1)
np.save('/tmp/soak.npy', soak.astype(np.float16)); bc = mix(rgb(26, 4, 4), rgb(78, 8, 6), ss(.4, .7, fbm(gP, 18, 3, 450))); k = np.clip(bl_c * .9, 0, 1); gc = mix(gc, bc, k); gr = gr * (1 - k) + .5 * k
gc2 = mix(gc, bc, soak * .95); gr2_ = gr * (1 - soak) + (.24 + .3 * ss(.5, .7, f2)) * soak
galpha = np.where((cut < 0) & trunk, 0., 1.); fray = np.exp(-np.clip(cut, 0, 1) / .006); hem = np.minimum(y - ank, 1); gA, gNn, gO, _ = gm.finish_cloth(g, gc2, gh, gr2_, met); n = f'{out}/man'
gB, _, gO2, _ = gm.finish_cloth(g, gc, gh, gr, met)
save(n + 'c_c.webp', np.concatenate([gA, fill(galpha, M['mask'])[..., None]], -1), 84); save(n + 'c_n.webp', gNn, 86); save(n + 'c_o.webp', gO, 78)
save(n + 'w_c.webp', ndi.zoom(gB, (.5, .5, 1), order=1), 84); save(n + 'w_o.webp', ndi.zoom(gO2, (.5, .5, 1), order=1), 78) # the same coveralls before
# ---- skin maps ----
ob = bl.add('him', V, b.tri, h.T, b.tuv); ao = ndi.zoom(bl.bake_ao([], ob, 1024, 16, .2), RES / 1024, order=1); A, Nn, O = finish(b, c * (1 - .3 * (1 - ao) * (b.pm == 0))[..., None], ht, r, ao)
save(n + '_c.webp', np.concatenate([A, alpha[..., None]], -1), 86); save(n + '_n.webp', Nn, 88); save(n + '_o.webp', O, 78)
# ---- a boot: grown from a distance field round the foot ----
a0 = jt('foot.L'); to = jt('toe2-1.L'); ball = V[bt][:, 1].min(); bm = b.B[J.index('kneeL')]; res = .0045; lo = np.array([a0[0] - .11, ball - .03, a0[2] - .13]); G = np.stack(np.meshgrid(*[np.arange(lo[k], lo[k] + s_, res) for k, s_ in enumerate((.24, .29, .40))], indexing='ij'), -1).astype(np.float32)
fwd = (to - a0) * [1, 0, 1]; fwd /= np.linalg.norm(fwd); sd_ = np.cross([0, 1., 0], fwd)
def cap(p, q, r1, r2): d = q - p; t = np.clip(((G - p) @ d) / (d @ d), 0, 1); return np.linalg.norm(G - p - t[..., None] * d, axis=-1) - (r1 + (r2 - r1) * t)
def sm(x_, y_, k_): h_ = np.maximum(k_ - np.abs(x_ - y_), 0) / k_; return np.minimum(x_, y_) - h_ * h_ * k_ * .25
fl = np.array([a0[0], ball, a0[2]]); D = cap(fl + fwd * .02 + [0, .055, 0], fl + fwd * .165 + [0, .034, 0], .049, .041); D = sm(D, cap(fl - fwd * .035 + [0, .045, 0], fl - fwd * .03 + [0, .10, 0], .044, .043), .05); D = sm(D, cap(fl - fwd * .012 + [0, .08, 0], fl - fwd * .018 + [0, .225, 0], .050, .055), .05); D = sm(D, cap(fl + fwd * .13 + sd_ * .02 + [0, .03, 0], fl + fwd * .15 - sd_ * .016 + [0, .03, 0], .036, .036), .03)
sole = np.maximum(np.minimum(cap(fl + fwd * .01, fl + fwd * .165, .050, .049), cap(fl - fwd * .035, fl, .046, .049)), np.maximum(G[..., 1] - (ball + .006), (ball - .022) - G[..., 1])); D = np.maximum(D, ball + .002 - G[..., 1]); D = np.minimum(D, sole); D = np.maximum(D, G[..., 1] - (ball + .222))
bv, bf, bn, _ = measure.marching_cubes(D, 0, spacing=(res,) * 3); bv += lo; o = bl.add('boot', bv, bf); bl.modify(o, 'SMOOTH', factor=.5, iterations=4); bl.modify(o, 'DECIMATE', ratio=1300 / len(bf)); bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.1, island_margin=.01); bpy.ops.object.mode_set(mode='OBJECT')
bV, bT, bU = bl.get(o); buv = bU.reshape(-1, 2); btu = np.arange(len(buv)).reshape(-1, 3); (bP, bN, bs), bk = raster(buv, btu, 512, [(bV, bT), (vnormals(bV, bT), bT), (tangent_scale(bV, bT, buv, btu, 512), btu)])
q = bP - fl; u = q @ fwd; w_ = q @ sd_; hh = q[..., 1]; gr_ = fbm(bP, 30, 4, 7); cr = worley(bP, 260, 5, True); bh = ss(0, .15, cr) * .0004 + (ridge(bP, [40, 40, 40], 8) ** 4) * .0012 * ss(.12, .06, np.abs(u - .1)); bcx = mix(rgb(30, 24, 20), rgb(62, 48, 36), gr_); so = hh < .004; bcx = np.where(so[..., None], rgb(24, 23, 22) * (.8 + .5 * gr_[..., None]), bcx); tread = so * (np.sin(u * 2 * np.pi / .016) > 0); bh = bh - tread * .002
ton = (np.abs(w_) < .024) & (bN @ fwd + bN[..., 1] > .3) & (hh > .06) & ~so; bcx = np.where(ton[..., None], bcx * .55, bcx); lc = ton & ((hh / .021) % 1 < .3); bcx = np.where(lc[..., None], rgb(96, 86, 68) * (.7 + .5 * vnoise(bP, 900, 3)[..., None]), bcx); bh = bh + lc * .003; ey = (np.abs(np.abs(w_) - .028) < .0045) & ((hh / .021) % 1 < .42) & (hh > .06) & ~so; met = ey * 1.; bcx = np.where(ey[..., None], rgb(120, 104, 76), bcx); wl = np.exp(-((hh - .012) / .003) ** 2); bcx = mix(bcx, rgb(120, 104, 74), wl * .45 * (np.sin((u + w_) * 900) > 0)); bb = ss(.58, .66, fbm(bP, 24, 4, 12)); bcx = mix(bcx, rgb(52, 7, 6), bb * .85); mudd = ss(.05, -.02, hh + (gr_ - .5) * .06); bcx = mix(bcx, rgb(52, 42, 32), mudd * .55)
bnm = normal_map(bh, fill(bs[..., 0], bk), fill(bs[..., 1], bk), bk); save(n + 'b_c.webp', fill(bcx, bk), 84); save(n + 'b_n.webp', fill(bnm, bk) * .5 + .5, 86); save(n + 'b_o.webp', fill(np.stack([np.ones_like(gr_), .5 + gr_ * .25 - bb * .2, met], -1), bk), 78)
binv = np.linalg.inv(bm); toj = lambda X, w=1: X @ binv[:3, :3].T + binv[:3, 3] * w
# ---- the files ----
W8 = b.W; body_t = b.tri; vis = b.W[:, [J.index(q) for q in ('head', 'jaw', 'neck', 'handL', 'handR')]].sum(1)[b.tri].mean(1) > .3; vis |= b.part > 0; low = V[b.tri][..., 1].mean(1) < ank + .05
full = lighten(V, b.tri, (h.T, b.tuv), b.W, .5, b.N); seen = lighten(V, b.tri[vis], (h.T, b.tuv[vis]), b.W, .62, b.N); tb = b.tri; front = (V[tb][..., 2].mean(1) > -.02) & (b.W[:, [J.index('torso'), J.index('root')]].sum(1)[tb].mean(1) > .5) & (V[tb][..., 1].mean(1) > rootY - .02); opn = lighten(V, tb[vis | front], (h.T, b.tuv[vis | front]), b.W, .62, b.N); cl = lighten(g['V'], g['T'], (h.T, g['TU']), b.W[g['used']], .75)
LO = {'skin_lo': attrs(lighten(V, b.tri, (h.T, b.tuv), b.W, .13, b.N)), 'seen_lo': attrs(lighten(V, b.tri[vis], (h.T, b.tuv[vis]), b.W, .11, b.N)), 'open_lo': attrs(lighten(V, tb[vis | front], (h.T, b.tuv[vis | front]), b.W, .12, b.N)), 'cloth_lo': attrs(lighten(g['V'], g['T'], (h.T, g['TU']), b.W[g['used']], .2))} # from across a room
bo = {'POSITION': toj(bV[bT].reshape(-1, 3)), 'NORMAL': toj(vnormals(bV, bT)[bT].reshape(-1, 3), 0), 'TEXCOORD_0': np.stack([buv[:, 0], 1 - buv[:, 1]], 1)}
kk, first, inv = np.unique(np.concatenate([np.round(v_ * 1e5) for v_ in (bo['POSITION'], bo['TEXCOORD_0'])], 1), axis=0, return_index=True, return_inverse=True); bo = {a: v_[first] for a, v_ in bo.items()}; bo['index'] = inv.reshape(-1, 3)
glb.write(n + '.glb', {'skin': attrs(full), 'seen': attrs(seen), 'open': attrs(opn), 'cloth': attrs(cl), 'boot': bo, **LO}, extras={'joints': J, 'bind': [m.T.ravel().round(6).tolist() for m in b.B]})
np.savez(out + '/man_ref.npz', V=V, tri=b.tri[b.part == 0], B=b.B, N=b.N, W=b.W)
print('tris: whole', len(full['tri']), 'head+hands', len(seen['tri']), 'coveralls', len(cl['tri']), 'boot', len(bT))
if proof:
    ob.data.materials.clear(); ob.data.materials.append(bl.image_mat('m', n + '_c.webp', n + '_n.webp', n + '_o.webp', sss=.1, alpha=True)); bl.add('co', cl['V'], cl['tri'], cl['uv'], cl['tri'], mat=bl.image_mat('t', n + 'c_c.webp', n + 'c_n.webp', n + 'c_o.webp', alpha=True)); o.data.materials.append(bl.image_mat('bm', n + 'b_c.webp', n + 'b_n.webp', n + 'b_o.webp'))
    f = bl.studio((0, 0, .1), ((1.2, -3.5, .3),), '/tmp/ma.png', (560, 800), 50, 16, key=120, rim=80) + bl.studio((0, -hc[2] - .02, hc[1] + .04), ((.24, -.72, hc[1] + .07),), '/tmp/mb.png', (800, 800), 60, 20, key=80, rim=50)
    from PIL import Image
    A_, B_ = [Image.open(q).convert('RGB') for q in f]; S = Image.new('RGB', (1360, 800)); S.paste(A_, (0, 0)); S.paste(B_, (560, 0)); S.save('/tmp/m.jpg', quality=85)

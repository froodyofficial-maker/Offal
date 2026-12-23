"""A side of pork on the hook: rind and back fat outside, sawn face, ribs and pleura inside. +Z is the sawn face, +X the
back, hung from y = 0 down. Run: python carcass.py <outdir> [--proof]"""
import sys, numpy as np, bl, glb, bpy
sys.argv_ = sys.argv; out = sys.argv[1]; proof = '--proof' in sys.argv; RES = 1024 if '--fast' in sys.argv else 2048
from paint import *
from skimage import measure
def grid(lo, hi, h): return np.stack(np.meshgrid(*[np.arange(lo[k], hi[k] + h, h) for k in range(3)], indexing='ij'), -1).astype(np.float32)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def cap(G, a, b, r1, r2): a, b = np.asarray(a, np.float32), np.asarray(b, np.float32); d = b - a; t = np.clip(((G - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(G - a - t[..., None] * d, axis=-1) - (r1 + (r2 - r1) * t)
Y = [0, -.12, -.25, -.40, -.52, -.66, -.85, -1.02, -1.16, -1.28, -1.38, -1.46]
BACK = [.05, .09, .14, .165, .16, .165, .17, .165, .155, .13, .105, .08]; BELLY = [-.02, -.07, -.135, -.14, -.125, -.165, -.21, -.215, -.185, -.13, -.095, -.06]; WID = [.045, .09, .145, .15, .125, .15, .175, .175, .16, .125, .095, .05]
from scipy.interpolate import PchipInterpolator as PC
yk = np.array(Y)[::-1]; fb, fe, fw = [PC(yk, np.array(q)[::-1]) for q in (BACK, BELLY, WID)]
def outer(G):
    y = np.clip(G[..., 1], -1.46, 0); b, e, w = fb(y), fe(y), fw(y); cx, rx = (b + e) / 2, (b - e) / 2; q = np.hypot((G[..., 0] - cx) / rx, G[..., 2] / w); d = (q - 1) * np.minimum(rx, w) * .92; d = np.maximum(d, np.maximum(G[..., 1] - .0, -1.46 - G[..., 1]))
    z = G - [0, 0, 0]; d = smin(d, cap(z, (.02, -.08, -.045), (.028, .13, -.035), .052, .030), .05); d = smin(d, cap(z, (.028, .13, -.035), (.0, .26, -.034), .028, .024), .02)
    d = smin(d, cap(z, (-.10, -1.10, -.085), (-.17, -1.33, -.075), .058, .034), .05); d = smin(d, cap(z, (-.17, -1.33, -.075), (-.20, -1.50, -.07), .031, .024), .02); return d + (vnoise(G, 9, 1) - .5) * .02 + (vnoise(G, 28, 2) - .5) * .006
yc = [-.40, -.48, -.62, -.85, -1.05, -1.16, -1.21]; CB = [.02, .07, .085, .085, .078, .05, .0]; CE = [-.06, -.10, -.125, -.17, -.165, -.12, -.04]; CW = [.02, .075, .105, .135, .13, .09, .02]
gk = np.array(yc)[::-1]; cb, ce, cw = [PC(gk, np.array(q)[::-1]) for q in (CB, CE, CW)]
def pit(G): y = np.clip(G[..., 1], -1.21, -.40); b, e, w = cb(y), ce(y), cw(y); q = np.hypot((G[..., 0] - (b + e) / 2) / np.maximum((b - e) / 2, .01), G[..., 2] / np.maximum(w, .01)); d = (q - 1) * np.minimum((b - e) / 2, w); return np.maximum(d, np.maximum(G[..., 1] + .40, -1.21 - G[..., 1]))
rib_c = lambda G: (G[..., 1] + G[..., 0] * -.55 + .60) / .052
h = .0072; lo, hi = np.array((-.27, -1.56, -.21)), np.array((.21, .30, .04)); G = grid(lo, hi, h); D0 = outer(G); pd = pit(G); rg = np.cos(rib_c(G) * 2 * np.pi) * .5 + .5; ribz = (G[..., 1] < -.56) & (G[..., 1] > -1.17)
D = np.maximum(D0, -(pd + np.where(ribz, ss(.55, .95, rg) * .0095, 0))); flap = np.maximum(G[..., 0] - .02, 0); D = np.maximum(D, G[..., 2] - .0 + (vnoise(G, 26, 5) - .5) * .004)
vert = (G[..., 1] + .2) / .046; D = np.maximum(D, -np.maximum(np.abs(G[..., 0] - (fb(np.clip(G[..., 1], -1.4, 0)) - .062)) - .006, np.maximum(-G[..., 2] - .009, np.maximum(G[..., 1] + .28, -1.36 - G[..., 1])))) # the marrow's groove
bl.reset(); v, f, _, _ = measure.marching_cubes(np.pad(D, 1, constant_values=1.), 0, spacing=(h,) * 3); v = v - h + lo;  o = bl.add('side', v, f); bl.modify(o, 'SMOOTH', factor=.5, iterations=2); bl.modify(o, 'DECIMATE', ratio=9000 / len(f))
bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.002); bpy.ops.object.mode_set(mode='OBJECT')
V, T, U = bl.get(o); uv = U.reshape(-1, 2); tu = np.arange(len(uv)).reshape(-1, 3); N_ = vnormals(V, T); (P, N, sc), M = raster(uv, tu, RES, [(V, T), (N_, T), (tangent_scale(V, T, uv, tu, RES), tu)]); p, n = P[M], N[M]
dep = -outer(p[None])[0]; inp = pit(p[None])[0]; cut = ss(-.0085, -.004, p[:, 2]) * ss(.45, .8, n[:, 2]) * (inp > .004); ins = ss(.006, .0015, inp) * (1 - cut)
# rind
b = fbm(p, 14, 4, 11); c = mix(rgb(214, 176, 150), rgb(186, 138, 112), b); c = mix(c, rgb(150, 86, 74), ss(.5, .8, fbm(p, 6, 3, 12)) * .5); c = mix(c, rgb(196, 160, 96), ss(.6, .8, fbm(p, 20, 3, 13)) * .4); wr = ridge(p + (vnoise(p, 12, 14)[:, None] - .5) * .05, [16, 40, 16], 15, 2); br = ss(.90, .99, vnoise(p, [620, 160, 620], 16)); c = mix(c, rgb(70, 50, 40), br * .45); H = -ss(.7, 1, wr) * .0022 + worley(p, 300, 17) * .0004; r = .38 + b * .2
s0 = p - [.13, -.44, -.1]; st = np.linalg.norm(s0 * [1, 1, .6], axis=1); ink = (np.abs(st - .042) < .003) | (np.abs(st - .034) < .0014) | ((st < .029) & (np.abs(s0[:, 1]) < .012) & (np.sin(s0[:, 0] * 900 + s0[:, 2] * 500) > .1)); c = mix(c, rgb(60, 40, 96), ink * (vnoise(p, 160, 18) > .3) * .75)
# sawn face: rind, back fat, lean in its seams, chine bone
fibre = vnoise(p, [200, 90, 200], 21) * .5 + vnoise(p, [90, 420, 90], 22) * .5; lean = mix(rgb(126, 26, 24), rgb(176, 58, 46), fibre * .6 + fbm(p, 20, 3, 23) * .5); lean = mix(lean, rgb(214, 170, 140), ss(.62, .72, fbm(p, [30, 60, 30], 4, 24)) * .85); seams = worley(p + (vnoise(p, 20, 25)[:, None] - .5) * .02, 15, 26, True); lean = mix(lean, rgb(220, 188, 158), ss(.04, .008, seams) * ss(.35, .65, fbm(p, 26, 3, 41)) * .7)
fatw = np.interp(p[:, 0], [-.2, .0, .08, .16], [.012, .014, .026, .034]) + (vnoise(p, 18, 27) - .5) * .008; fat = mix(rgb(232, 210, 178), rgb(214, 170, 142), fbm(p, 40, 3, 28)); cf = mix(lean, fat, ss(fatw + .002, fatw - .002, dep)); cf = mix(cf, rgb(180, 126, 102), ss(.0035, .0015, dep))
bx = fb(np.clip(p[:, 1], -1.4, 0)) - .062; vb = np.cos((p[:, 1] + .2) / .046 * 2 * np.pi); chine = ss(.027, .022, np.abs(p[:, 0] - bx)) * (p[:, 1] < -.27) * (p[:, 1] > -1.37); cb_ = mix(rgb(206, 182, 148), rgb(150, 60, 50), ss(.35, .7, fbm(p, 90, 3, 29)) * .7); cb_ = mix(cb_, rgb(224, 216, 206), ss(-.72, -.86, vb)); cf = mix(cf, cb_, chine); fem = np.hypot(p[:, 0] - .02, (p[:, 1] + .21)); cf = mix(cf, rgb(214, 192, 156), ss(.026, .022, fem)); cf = mix(cf, rgb(150, 50, 44), ss(.015, .011, fem))
# inside: ribs under the pleura, leaf fat, blood lying at the bottom
rr = ss(.45, .85, np.cos(rib_c(p) * 2 * np.pi) * .5 + .5) * (p[:, 1] < -.56) * (p[:, 1] > -1.17); ci = mix(rgb(142, 40, 36), rgb(178, 84, 72), fbm(p, 26, 3, 31)); ci = mix(ci, rgb(216, 186, 160), rr * .78); q = p + (vnoise(p, 30, 32)[:, None] - .5) * .02; vn = ss(.92, .99, ridge(q, 26, 33)); ci = mix(ci, rgb(90, 10, 16), vn * .6); lf = ss(.54, .62, fbm(p, 17, 3, 34) + ss(-.62, -.45, p[:, 1]) * .3); ci = mix(ci, rgb(228, 206, 174), lf * .85); ci = mix(ci, rgb(74, 6, 8), ss(-1.0, -1.18, p[:, 1]) * .7 + ss(.62, .75, fbm(p, 12, 4, 35)) * .5)
c = mix(mix(c, cf, cut), ci, ins); H = H * (1 - np.maximum(cut, ins)) + cut * (fibre * .0009) + ins * (lf * .0015 + vn * .0006); r = r * (1 - np.maximum(cut, ins)) + (.24 + fibre * .16) * cut + .17 * ins; dr = ss(.93, .99, ridge(p + (vnoise(p, [6, 7, 6], 36)[:, None] - .5) * .016, [30, .12, 30], 37)) * ss(.5, .62, vnoise(p, [14, 1.6, 14], 38)); c = mix(c, rgb(86, 9, 8), dr * .85); r = r * (1 - dr) + .15 * dr
C = np.zeros((RES, RES, 3), np.float32); HH = np.zeros((RES, RES), np.float32); R_ = np.full((RES, RES), .4, np.float32); C[M] = c; HH[M] = H; R_[M] = r; ao = ndi.zoom(bl.bake_ao([], o, 1024, 24, .3), RES / 1024, order=1); C = mix(C * rgb(190, 110, 100), C, ao); nm = normal_map(HH, np.maximum(fill(sc[..., 0], M), 1e-5), np.maximum(fill(sc[..., 1], M), 1e-5), M); nn = f'{out}/carcass'
save(nn + '_c.webp', fill(C, M), 86); save(nn + '_n.webp', fill(nm, M) * .5 + .5, 86); save(nn + '_o.webp', fill(np.stack([ao, np.clip(R_, .05, 1), np.zeros_like(ao)], -1), M), 78)
key = np.concatenate([T.reshape(-1, 1), np.round(uv * 32768)], 1); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = T.ravel()[fi]; side = {'POSITION': V[vi], 'NORMAL': N_[vi], 'TEXCOORD_0': np.stack([uv[fi][:, 0], 1 - uv[fi][:, 1]], 1), 'index': inv.reshape(-1, 3)}
from scipy.spatial import cKDTree
q = bl.add('lo', side['POSITION'], side['index'], side['TEXCOORD_0'], side['index']); m_ = q.modifiers.new('d', 'DECIMATE'); m_.ratio = .16; m_.use_collapse_triangulate = True; dV, dT, dU = bl.get(q); bpy.data.objects.remove(q); key = np.concatenate([dT.reshape(-1, 1), np.round(dU.reshape(-1, 2) * 32768)], 1); _, fj, inv2 = np.unique(key, axis=0, return_index=True, return_inverse=True); vj = dT.ravel()[fj]
glb.write(nn + '.glb', {'side': side, 'side_lo': {'POSITION': dV[vj], 'NORMAL': side['NORMAL'][cKDTree(side['POSITION']).query(dV)[1]][vj], 'TEXCOORD_0': dU.reshape(-1, 2)[fj], 'index': inv2.reshape(-1, 3)}}); print('tris', len(T))
if proof:
    o.data.materials.clear(); o.data.materials.append(bl.image_mat('m', nn + '_c.webp', nn + '_n.webp', nn + '_o.webp', sss=.08)); f = bl.studio((0, 0, -.62), ((-.9, -3.1, -.4), (1.4, 2.8, -.4)), '/tmp/ca.png', (560, 820), 50, 20, key=110, rim=80); bl.sheet(f, '/tmp/c.jpg')

"""Everything that belongs inside. Shapes grown from distance fields, bowel laid by simulating a slack rope, colour painted
from depth and noise, light baked in. One texture for all of it. Run: python gore.py <outdir with man_ref.npz> [--proof]"""
import sys, numpy as np, bl, glb, bpy
from paint import *
from skimage import measure
from scipy.spatial import cKDTree
out = sys.argv[1]; proof = '--proof' in sys.argv; RES = 1024 if '--fast' in sys.argv else 2048
R = np.random.default_rng(8)

# ---------- distance fields ----------
def grid(lo, hi, h): return np.stack(np.meshgrid(*[np.arange(lo[k], hi[k] + h, h) for k in range(3)], indexing='ij'), -1).astype(np.float32)
def smin(a, b, k): h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k * .25
def ell(G, c, r, rot=None): q = G - np.asarray(c, np.float32); q = q if rot is None else q @ rot; r = np.asarray(r, np.float32); k0 = np.linalg.norm(q / r, axis=-1); k1 = np.linalg.norm(q / (r * r), axis=-1); return k0 * (k0 - 1) / np.maximum(k1, 1e-6)
def cap(G, a, b, r1, r2=None): a, b = np.asarray(a, np.float32), np.asarray(b, np.float32); d = b - a; t = np.clip(((G - a) @ d) / (d @ d + 1e-12), 0, 1); return np.linalg.norm(G - a - t[..., None] * d, axis=-1) - (r1 + ((r2 if r2 is not None else r1) - r1) * t)
def rz(a): c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float32)
def mesh_of(D, lo, h, n, name='m', smooth=2):
    v, f, _, _ = measure.marching_cubes(np.pad(D, 1, constant_values=1.), 0, spacing=(h,) * 3); v = v - h + lo;  o = bl.add(name, v, f)
    if smooth: bl.modify(o, 'SMOOTH', factor=.5, iterations=smooth)
    if len(f) > n: bl.modify(o, 'DECIMATE', ratio=n / len(f))
    V, T, _ = bl.get(o); bpy.data.objects.remove(o); return V, T
def solid(fn, lo, hi, h, n, **k): G = grid(lo, hi, h); return mesh_of(fn(G), np.asarray(lo), h, n, **k)

# ---------- bowel: a slack tube, dropped and left to settle against itself ----------
def rope(n, r, start, box=None, floor=None, steps=700, seed=0, pull=None, wander=.5, init=None):
    rg = np.random.default_rng(seed); seg = r * .95; P = np.zeros((n, 3)); P[0] = (0, 0, 0) if start is None else start; d = rg.normal(size=3)
    for i in range(1, n): d = d * wander + rg.normal(size=3) * (1 - wander); d /= np.linalg.norm(d); P[i] = P[i - 1] + d * seg * .7 + (0 if pull is None else np.asarray(pull) * seg * .15)
    if box is not None: c, e = map(np.asarray, box); P = c + (P - P.mean(0)) * np.minimum(1, e / np.maximum(np.abs(P - P.mean(0)).max(0), 1e-6)) * .9
    P = P if init is None else init.copy(); Q = P.copy(); ij = np.abs(np.arange(n)[:, None] - np.arange(n)[None]); far = ij > 3; D2 = r * 1.98
    for s in range(steps):
        a = (P - Q) * .86; Q = P.copy(); P = P + np.clip(a, -.01, .01) + [0, -.00035 if floor is not None else 0, 0]
        for _ in range(2):
            e = P[1:] - P[:-1]; l = np.linalg.norm(e, axis=1, keepdims=True) + 1e-9; c = e * (1 - seg / l) * .5; P[:-1] += c; P[1:] -= c
            b = P[2:] - 2 * P[1:-1] + P[:-2]; P[1:-1] += b * .10 # it won't kink
            t = cKDTree(P); pr = t.query_pairs(D2, output_type='ndarray'); pr = pr[far[pr[:, 0], pr[:, 1]]] if len(pr) else pr
            if len(pr): dv = P[pr[:, 0]] - P[pr[:, 1]]; L = np.linalg.norm(dv, axis=1, keepdims=True) + 1e-9; k = dv / L * (D2 - L) * .4; np.add.at(P, pr[:, 0], k); np.add.at(P, pr[:, 1], -k)
            if floor is not None: P[:, 1] = np.maximum(P[:, 1], floor + r * .82)
            if box is not None: q = (P - c0) / e0 if False else (P - box[0]) / box[1]; m = np.linalg.norm(q, axis=1); o = m > 1; P[o] = box[0] + (P[o] - box[0]) / m[o, None]
    return P
def tube(P, r, sides=9, seed=0, sag=None):
    """a tube along P, its wall gathered every few centimetres the way bowel is, with (u around, v along)"""
    from scipy.interpolate import CubicSpline
    n = len(P); cs = CubicSpline(np.arange(n), P); m = int(n * 1.5); t = np.linspace(0, n - 1, m); C = cs(t); T = cs(t, 1); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.zeros_like(T); N[0] = np.cross(T[0], [.3, .9, .2]); N[0] /= np.linalg.norm(N[0])
    for i in range(1, m): N[i] = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] /= np.linalg.norm(N[i])
    B = np.cross(T, N); a = np.arange(sides) / sides * 2 * np.pi; rg = np.random.default_rng(seed); ph = np.cumsum(rg.uniform(.55, 1.25, m)); rr = r * (1 + .10 * np.sin(ph) + .07 * np.sin(np.linspace(0, m * .11, m) + 1)); rr[0] *= .3; rr[-1] *= .3
    V = C[:, None] + rr[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None]); V = V.reshape(-1, 3); I = np.arange(m - 1)[:, None] * sides + np.arange(sides)[None]; J = np.arange(m - 1)[:, None] * sides + (np.arange(sides)[None] + 1) % sides
    F = np.concatenate([np.stack([I, J, I + sides], -1).reshape(-1, 3), np.stack([J, J + sides, I + sides], -1).reshape(-1, 3)]); return V, F

PARTS, KIND = {}, {} # file mesh -> list of (V, T, kind)
def put(m, V, T, kind): PARTS.setdefault(m, []).append((np.asarray(V, np.float32), np.asarray(T), kind))

# ---------- the organs, each about its own middle ----------
def heart_d(G): d = ell(G, (0, -.012, 0), (.041, .056, .036), rz(.35)); d = smin(d, ell(G, (-.018, .026, .004), (.026, .024, .024)), .02); d = smin(d, ell(G, (.02, .03, -.004), (.024, .022, .022)), .02); d = np.minimum(d, np.maximum(cap(G, (.004, .03, 0), (.012, .078, -.002), .0135, .012), -cap(G, (.004, .05, 0), (.013, .09, -.002), .0088))); d = np.minimum(d, np.maximum(cap(G, (-.016, .03, .012), (-.03, .07, .012), .011, .010), -cap(G, (-.02, .05, .012), (-.034, .09, .012), .0072))); d = smin(d, cap(G, (.026, .03, -.012), (.04, .055, -.014), .008, .006), .01); return d - (vnoise(G, 60, 1) - .5) * .004
def liver_d(G): d = ell(G, (-.02, 0, 0), (.095, .05, .062), rz(-.1)); d = smin(d, ell(G, (.075, .008, .008), (.06, .03, .045), rz(.15)), .035); d = np.maximum(d, -ell(G, (.02, -.055, -.01), (.045, .03, .06))); return d - (vnoise(G, 25, 2) - .5) * .008
def lung_d(G): d = ell(G, (0, -.01, 0), (.052, .108, .058)); d = smin(d, ell(G, (0, .06, 0), (.036, .06, .042)), .03); f1 = np.abs(G[..., 1] + .01 + G[..., 2] * .8) - .0022; d = np.maximum(d, -np.maximum(f1, -(d + .022))); return d - (fbm(G, 40, 2, 3) - .5) * .009
def stom_d(G): d = cap(G, (.03, .05, 0), (.012, -.01, 0), .040, .040); d = smin(d, cap(G, (.012, -.01, 0), (-.045, -.03, 0), .036, .019), .03); d = smin(d, cap(G, (.022, .07, 0), (.014, .115, 0), .012, .010), .015); return d - (ridge(G, [40, 70, 40], 4) - .5) * .005
def kid_d(G): return smin(np.maximum(ell(G, (0, 0, 0), (.030, .052, .024)), -ell(G, (.032, 0, 0), (.018, .022, .03))), cap(G, (.012, 0, 0), (.035, -.01, 0), .006, .005), .01)
bl.reset()
b_ = .125
ORG = {'heart': (heart_d, (-.06, -.08, -.05), (.06, .1, .05), .0032, 1500, 'heart'), 'liver': (liver_d, (-.13, -.07, -.08), (.15, .07, .08), .0055, 1500, 'liver'), 'lung': (lung_d, (-.07, -.13, -.075), (.07, .135, .075), .005, 1700, 'lung'), 'stomach': (stom_d, (-.08, -.08, -.055), (.08, .13, .055), .0045, 1200, 'stomach'), 'kidney': (kid_d, (-.045, -.065, -.035), (.05, .065, .035), .0035, 700, 'kidney')}
OM = {k: solid(f, lo, hi, h, n) for k, (f, lo, hi, h, n, _) in ORG.items()}
for k, (V, T) in OM.items(): put(k, V, T, ORG[k][5])
# bowel on the floor: three heaps, a length run out from each; a small knot for the films
for i, (n, r, w) in enumerate(((210, .0195, .55), (250, .018, .62), (150, .021, .5))):
    P = rope(n, r, (0, .1, 0), box=(np.array([0, .13, 0]), np.array([.15, .1, .13])), seed=20 + i, steps=160, wander=w); P = rope(n, r, None, floor=0., seed=20 + i, steps=260, init=P); P -= [P[:, 0].mean(), 0, P[:, 2].mean()]; V, F = tube(P, r, 8, i); V[:, 1] = np.maximum(V[:, 1], .0015); put(f'guts{i}', V, F, 'gut')
P = rope(110, .018, (0, 0, 0), box=(np.zeros(3), np.array([.085, .07, .075])), seed=31, steps=260); V, F = tube(P, .018, 8, 5); put('knot', V, F, 'gut')

# ---------- the opened chest: built inside the body it goes in, in the torso's own frame ----------
ref = np.load(out + '/man_ref.npz'); B = ref['B']; o0 = B[1][:3, 3]; sk = ref['V'] - o0; st = ref['tri']; SN = vnormals(sk, st); rootY, neckY = -.07, B[2][1, 3] - o0[1]
tr = cKDTree(sk[np.unique(st)]); ui = np.unique(st)
def depth(G): # how far under the skin (positive inside), from the skin's own points and normals
    s = G.shape; d, i = tr.query(G.reshape(-1, 3), k=4); q = G.reshape(-1, 1, 3) - sk[ui[i]]; w = 1 / (d + 1e-3); w /= w.sum(1, keepdims=True); return (-(q * SN[ui[i]]).sum(-1) * w).sum(1).reshape(s[:-1]).astype(np.float32)
t = lambda y: (y - rootY - .0) / (neckY - rootY)
def half(y, k=1.): return np.interp(t(y), [.02, .10, .28, .52, .74, .9, 1.0], [0, .05, .1, .112, .092, .042, 0]) * k
G = grid((-.19, rootY - .02, -.14), (.19, neckY + .01, .17), .0052); dp = depth(G); wall = .021 + (fbm(G, 22, 3, 7) - .5) * .008
# the hollow: everything deeper than the wall; open at the front where the slash is
hollow = -(dp - wall); hollow = np.maximum(hollow, (rootY + .035) - G[..., 1]); hollow = np.maximum(hollow, G[..., 1] - (neckY - .035)); hollow = np.maximum(hollow, -G[..., 2] - .075 + np.abs(G[..., 0]) * .12)
n0 = (fbm(G, 24, 4, 300) - .5) * .035; mouth = np.maximum(np.abs(G[..., 0] + .012) - half(G[..., 1], .93) + n0, .015 - G[..., 2]); hollow = np.minimum(hollow, mouth)
shell = np.maximum(-(dp - .0025), -hollow); shell = np.maximum(shell, -(G[..., 2] + .078)) # skin to hollow, the front of him only
lipd = np.abs(np.abs(G[..., 0] + .012) - half(G[..., 1], .93) + n0); keep = np.minimum(1, 1); shell = np.maximum(shell, np.where((dp < .02) & (G[..., 2] > 0), lipd - .02, -1)) # of the wall, only its torn edge shows outside
V, T = mesh_of(shell, np.array((-.19, rootY - .02, -.14)), .0052, 4200, smooth=2); put('cavity', V, T, 'wall')
# ribs: hoops from the spine to their sawn ends at the edge of the hole
def ribline(y0, s, drop, n=20):
    pts = []
    for u in np.linspace(0, 1, n):
        a = np.pi * (.98 - u * .86); y = y0 - drop * np.sin(u * 1.45); x, z = np.sin(a), -np.cos(a) * -1; dirv = np.array([s * np.sin(a), 0, np.cos(a)]); r_ = np.linspace(.02, .2, 60); L_ = np.array([0, y, -.012]) + dirv * r_[:, None]; dd = depth(L_[None])[0]; k = np.nonzero(dd < .0165)[0]; q = L_[k[0]] if len(k) else L_[-1]; pts.append(q)
        if s * q[0] < half(y, .97) + .006 and q[2] > .03 and u > .3: break
    return np.array(pts)
ribs = []
for i in range(9):
    y0 = neckY - .055 - i * .0335
    for s in (-1, 1):
        L_ = ribline(y0, s, .055 + i * .006)
        if len(L_) > 5: ribs.append(L_)
def ribs_d(G):
    d = np.full(G.shape[:-1], 1., np.float32)
    for L_ in ribs:
        lo, hi = L_.min(0) - .02, L_.max(0) + .02; m = ((G > lo) & (G < hi)).all(-1); g = G[m]; e = np.full(len(g), 1., np.float32); q = g * [1, .62, 1]
        for a, b in zip(L_[:-1], L_[1:]): e = np.minimum(e, cap(q, a * [1, .62, 1], b * [1, .62, 1], .0044))
        d[m] = np.minimum(d[m], e)
    return d
V, T = mesh_of(ribs_d(grid((-.17, rootY, -.11), (.17, neckY, .16), .0033)), np.array((-.17, rootY, -.11)), .0033, 3000, smooth=1); put('cavity', V, T, 'bone')
sp = lambda G: np.minimum.reduce([smin(ell(G, (0, neckY - .05 - k * .034, -.066), (.02, .0135, .016)), ell(G, (0, neckY - .067 - k * .034, -.066), (.0165, .007, .013)), .006) for k in range(13)]); V, T = solid(sp, (-.03, rootY, -.09), (.03, neckY, -.04), .004, 500); put('cavity', V, T, 'bone')
OL = {k: solid(f, lo, hi, h * 1.3, n // 2) for k, (f, lo, hi, h, n, _) in ORG.items()}
def place(k, p, s=1., r=None, flip=1): V, T = OL[k]; V = V * s * [flip, 1, 1]; V = V if r is None else V @ rz(r).T; put('cavity', V + np.asarray(p), T if flip > 0 else T[:, ::-1], ORG[k][5])
cy = neckY
place('lung', (-.078, cy - .165, .006), .84, -.05); place('lung', (.08, cy - .165, .004), .84, .05, -1); place('heart', (.014, cy - .175, .052), .92, .1); place('liver', (-.045, cy - .30, .034), .84, .12); place('stomach', (.062, cy - .315, .044), .8, .2)
ce = np.array([0, rootY + .105, .036]); P = rope(120, .0175, ce, box=(ce, np.array([.108, .078, .058])), seed=41, steps=320); V, F = tube(P, .0175, 7, 9); put('cavity', V, F, 'gut')

# ---------- cut ends: skin, fat, muscle in its bundles, the bone and its marrow (radius 1, looking up +Y) ----------
def stump(bones, seed, n=1500):
    G_ = grid((-1.25, -.5, -1.25), (1.25, .9, 1.25), .052); rr = np.hypot(G_[..., 0], G_[..., 2]); a = np.arctan2(G_[..., 0], G_[..., 2]); q = np.stack([np.cos(a), np.sin(a), 0 * a], -1); edge = 1 + (vnoise(q * 1.6, 1., seed) - .5) * .12
    rot = G_[..., [0, 2, 1]] * [1, 1, 0] @ np.array([[.8, .6, 0], [-.6, .8, 0], [0, 0, 1]], np.float32); bw = worley(rot, 2.3, seed + 2); top = .24 * (1 - ss(.0, .75, bw)) + .16 * (1 - rr ** 2) + .22 * (fbm(rot + 3, 1.7, 2, seed + 3) - .5) - .12 * ss(.84, 1., rr) + .1 * (vnoise(q * 3.5, 1., seed + 1) - .4)
    d = np.maximum(np.maximum(rr - edge, G_[..., 1] - top), -.42 - G_[..., 1])
    for (x, z, r_, h_) in bones: tip = h_ + (vnoise(G_ * [1, 0, 1], 9, seed + 5) - .5) * .28; bd = np.maximum(np.hypot(G_[..., 0] - x, G_[..., 2] - z) - r_, G_[..., 1] - tip); bd = np.maximum(bd, -np.maximum(np.hypot(G_[..., 0] - x, G_[..., 2] - z) - r_ * .5, h_ * .55 - G_[..., 1])); d = np.minimum(d, np.maximum(bd, -.4 - G_[..., 1]))
    for k in range(3): a_ = R.uniform(0, 6.28); d = np.minimum(d, cap(G_, (np.cos(a_) * .5, .0, np.sin(a_) * .5), (np.cos(a_) * .95, .42, np.sin(a_) * .95), .055, .025)) # a tendon, loose
    return mesh_of(d, np.array((-1.25, -.5, -1.25)), .052, n, smooth=1)
SB = {'stump1': [(.08, -.05, .26, .5)], 'stump2': [(-.3, .05, .18, .42), (.34, -.05, .16, .34)], 'stumpN': [(0, -.42, .3, .30)]}
for i, (k, v) in enumerate(SB.items()): V, T = stump(v, 50 + i * 10); put(k, V, T, 'stump' + k[-1])
# torn lumps
for i in range(4):
    c = R.uniform(-.03, .03, (5, 3)); rad = R.uniform(.02, .04, (5, 3))
    def f(G_, c=c, rad=rad, i=i):
        d = ell(G_, (0, 0, 0), (.05, .03, .042))
        for p, r_ in zip(c, rad): d = smin(d, ell(G_, p, r_), .025)
        return d - (ridge(G_ * [1, .5, 1], 42, 70 + i) - .5) * .014 - (vnoise(G_, 90, 80 + i) - .5) * .008
    V, T = solid(f, (-.095,) * 3, (.095,) * 3, .0052, 700, smooth=1); V = V * [1, .72, 1]; V[:, 1] -= V[:, 1].min(); put(f'chunk{i}', V, T, 'meat')
def brain_d(G_): q = G_ * [1, 1, 1]; w = q + (np.stack([vnoise(q, 38, k) for k in (1, 2, 3)], -1) - .5) * .02; f = np.abs(np.sin(w[..., 0] * 330) * np.cos(w[..., 1] * 260 + 1) + np.sin(w[..., 2] * 300) * np.cos(w[..., 0] * 210)); d = smin(ell(G_, (.031, 0, 0), (.036, .05, .078)), ell(G_, (-.031, 0, 0), (.036, .05, .078)), .004); d = np.maximum(d, -(G_[..., 1] + .036)); d = d + .0042 * (1 - ss(0, .55, f)); return smin(d, ell(G_, (0, -.03, -.048), (.046, .02, .026)) + .001 * np.sin(G_[..., 1] * 1800), .004)
V, T = solid(brain_d, (-.08, -.06, -.09), (.08, .06, .09), .0025, 5000, smooth=1); put('brain', V, T, 'brain')

# ---------- one atlas ----------
names = list(PARTS); allV, allT, meta, n0 = [], [], [], 0
for nme in names:
    for V, T, k in PARTS[nme]: allV.append(V); allT.append(T + n0); meta.append((nme, k, n0, len(V), len(T))); n0 += len(V)
AV, AT = np.vstack(allV), np.vstack(allT); tri_part = np.repeat(np.arange(len(meta)), [m[4] for m in meta])
# laid out in a row so the pieces don't shade each other; the pieces of the chest stay together
off = np.zeros_like(AV); x = 0
for i, (nme, k, a, n, _) in enumerate(meta): off[a:a + n, 0] = names.index(nme) * 4.
scale = np.ones(len(meta)); 
o = bl.add('atlas', AV + off, AT); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; big = [i for i, m in enumerate(meta) if m[0].startswith('stump')]
sv = np.ones(len(AV)); 
for i in big: a, n = meta[i][2:4]; sv[a:a + n] = .07
co = bl.to_bl((AV * sv[:, None] + off).astype(np.float32)); o.data.vertices.foreach_set('co', co.ravel()); o.data.update()
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=1.25, island_margin=.0015, area_weight=.4, correct_aspect=True); bpy.ops.object.mode_set(mode='OBJECT')
V2, T2, U2 = bl.get(o); assert len(T2) == len(AT); uv = U2.reshape(-1, 2); tu = np.arange(len(uv)).reshape(-1, 3); W2 = V2 - off
Nn = vnormals(V2, T2); pt = np.repeat(tri_part[:, None], 3, 1).reshape(-1, 1).astype(float)
(P, N, sc, PI), M = raster(uv, tu, RES, [(W2, T2), (Nn, T2), (tangent_scale(V2, T2, uv, tu, RES), tu), (pt, tu)]); PI = np.round(PI[..., 0]).astype(int); su, sv_ = np.maximum(fill(sc[..., 0], M), 1e-5), np.maximum(fill(sc[..., 1], M), 1e-5)
kinds = np.array([m[1] for m in meta]); C = np.zeros((RES, RES, 3), np.float32); H = np.zeros((RES, RES), np.float32); Rr = np.full((RES, RES), .3, np.float32)
def paint(kind, fn):
    m = M & np.isin(PI, np.nonzero(kinds == kind)[0])
    if m.any(): c, h, r = fn(P[m], N[m]); C[m] = c; H[m] = h; Rr[m] = r
def veins(p, f, s, w=.04): q = p + (np.stack([vnoise(p, f * 1.7, s + k) for k in range(3)], -1) - .5) * (.6 / f); a = ss(1 - w, 1 - w * .2, ridge(q, f, s + 5)); b = ss(1 - w * .8, 1 - w * .1, ridge(q + 1, f * 2.3, s + 6)); return np.maximum(a, b * .8)
def meat(p, n, s=0): f = vnoise(p, [90, 90, 640], s) * .6 + vnoise(p, [500, 200, 200], s + 1) * .4; b = fbm(p, 24, 3, s + 2); c = mix(rgb(78, 9, 9), rgb(146, 30, 24), f * .7 + b * .4); c = mix(c, rgb(44, 4, 6), ss(.55, .8, fbm(p, 40, 3, s + 3)) * .7); fat = ss(.66, .73, fbm(p, 34, 3, s + 4)); c = mix(c, rgb(206, 172, 116), fat * .85); fa = ss(.7, .85, fbm(p, [30, 80, 30], 3, s + 5)); c = mix(c, rgb(198, 160, 152), fa * .5); return c, f * .0009 + fat * .0012, .2 + f * .14 + fat * .1
def gut(p, n): b = fbm(p, 16, 3, 11); v = veins(p, 34, 12, .09); c = mix(rgb(176, 118, 102), rgb(150, 82, 78), b); c = mix(c, rgb(124, 116, 96), ss(.5, .75, fbm(p, 9, 3, 15)) * .6); c = mix(c, rgb(104, 18, 24), v * .75); c = mix(c, rgb(196, 164, 104), ss(.66, .74, fbm(p, 30, 3, 17)) * .75); bl_ = ss(.52, .68, fbm(p, 20, 4, 19)); c = mix(c, rgb(92, 10, 10), bl_ * .7); return c * (.9 + .16 * vnoise(p, 220, 3)[:, None]), v * .0006 + vnoise(p, 260, 5) * .0004, .17 + .1 * b
def liver(p, n): b = fbm(p, 30, 4, 21); return mix(rgb(66, 16, 14), rgb(104, 34, 26), b) * (.9 + .2 * worley(p, 420, 22)[:, None]), worley(p, 420, 22) * .00025 + b * .0008, .13 + b * .1
def lung(p, n): c0 = worley(p, 120, 25, True); b = fbm(p, 18, 3, 26); c = mix(rgb(176, 106, 98), rgb(128, 56, 58), b); c = mix(c, rgb(70, 34, 40), ss(.09, .0, c0) * .55); c = mix(c, rgb(46, 36, 40), ss(.6, .75, fbm(p, 34, 3, 27)) * .6); return c, ss(0, .25, c0) * .0011, .24 + b * .12
def heart(p, n): b = fbm(p, 34, 3, 31); c = mix(rgb(96, 14, 14), rgb(138, 38, 32), vnoise(p, [160, 420, 160], 32) * .6 + b * .4); f = ss(.5, .62, fbm(p, 26, 3, 33) + ss(.0, .03, p[:, 1]) * .1); c = mix(c, rgb(208, 170, 96), f * .85); v = veins(p, 26, 34, .08); c = mix(c, rgb(60, 6, 14), v * .8); return c, f * .001 + v * .0008, .16 + f * .12
def stom(p, n): v = veins(p, 24, 41, .07); b = fbm(p, 14, 3, 42); c = mix(rgb(186, 128, 112), rgb(150, 92, 82), b); return mix(c, rgb(112, 24, 30), v * .7), v * .0006, .16 + b * .1
def kid(p, n): b = fbm(p, 40, 3, 45); c = mix(rgb(98, 30, 26), rgb(132, 52, 42), b); return mix(c, rgb(214, 180, 110), ss(.012, .03, p[:, 0]) * .8), b * .0005, .14 + b * .1
def bone(p, n): b = fbm(p, 60, 3, 51); c = mix(rgb(206, 186, 150), rgb(176, 140, 108), b); s_ = ss(.42, .62, fbm(p, 26, 4, 52)); c = mix(c, rgb(120, 22, 18), s_ * .8); return c, b * .0005, .34 - s_ * .16
def wall_(p, n):
    dd = depth(p[None])[0]; c, h, r = meat(p, n, 60); inr = ss(.012, .02, dd); pl = mix(rgb(118, 26, 26), rgb(166, 84, 78), fbm(p, 18, 3, 61)); rb = ss(.5, .9, np.sin((p[:, 1] + np.abs(p[:, 0]) * .5) * 2 * np.pi / .0335) * .5 + .5); pl = mix(pl, rgb(196, 160, 142), rb * .35); v = veins(p, 30, 63, .06); pl = mix(pl, rgb(70, 6, 12), v * .7); c = mix(c, pl, inr * .75); fat = ss(.0015, .004, dd + (vnoise(p, 60, 64) - .5) * .003) * ss(.0135, .0095, dd + (vnoise(p, 45, 65) - .5) * .004); c = mix(c, mix(rgb(214, 176, 98), rgb(188, 120, 72), vnoise(p, 150, 66)), fat * .92); h = h + fat * worley(p, 230, 67) * .0014; ed = ss(.0045, .0015, dd); c = mix(c, rgb(168, 120, 102), ed * .85); low = ss(.02, -.03, p[:, 2]) ; pool = ss(.2, .75, low * .7 + fbm(p, 20, 3, 68) * .6); c = mix(c, rgb(44, 3, 5), pool * inr * .85); return c, h, np.where(inr > .5, .14, .24) - pool * .06
def stp(k):
    bs = SB['stump' + k]
    def f(p, n):
        q = p / .07; rr = np.hypot(q[:, 0], q[:, 2]); w = worley(q[:, [0, 2, 1]] * [1, 1, 0] @ np.array([[.8, .6, 0], [-.6, .8, 0], [0, 0, 1]], np.float32), 2.3, 71, True); c, h, r = meat(p, n, 70); c = mix(c, rgb(196, 160, 150), ss(.1, .02, w) * .55); fat = ss(.80, .86, rr + (vnoise(q, 3, 72) - .5) * .1); c = mix(c, mix(rgb(216, 178, 100), rgb(190, 126, 80), vnoise(q, 9, 73)), fat * .9); c = mix(c, rgb(176, 132, 112), ss(.955, .975, rr) * (n[:, 1] < .75))
        for (x, z, r_, hh) in bs: d = np.hypot(q[:, 0] - x, q[:, 2] - z); on = ss(r_ * 1.12, r_ * 1.02, d); c = mix(c, rgb(212, 190, 152), on); c = mix(c, rgb(110, 20, 22), ss(r_ * .62, r_ * .5, d)); r = r * (1 - on) + .3 * on
        c = mix(c, rgb(70, 6, 6), ss(.55, .75, fbm(q, 2.2, 4, 75)) * .6); return c, h, r
    return f
def brain(p, n): b = fbm(p, 50, 3, 81); v = veins(p, 40, 82, .06); c = mix(rgb(190, 142, 132), rgb(160, 96, 92), b); return mix(c, rgb(110, 14, 20), np.maximum(v * .85, ss(.55, .7, fbm(p, 30, 3, 83)) * .6)), v * .0004, .2
for k, f in dict(meat=meat, gut=gut, liver=liver, lung=lung, heart=heart, stomach=stom, kidney=kid, bone=bone, wall=wall_, stump1=stp('1'), stump2=stp('2'), stumpN=stp('N'), brain=brain).items(): paint(k, f)
ao = ndi.zoom(bl.bake_ao([], o, 1024, 24, .12), RES / 1024, order=1); C = np.clip(C, 0, 1) ** .82; C = mix(C * rgb(176, 84, 78), C, ao ** .9) # light that reaches the bottom has been through blood
nm = normal_map(H, su, sv_, M); occ = np.clip(ao, 0, 1); n = f'{out}/gore'
save(n + '_c.webp', fill(C, M), 88); save(n + '_n.webp', fill(nm, M) * .5 + .5, 88); save(n + '_o.webp', fill(np.stack([occ, np.clip(Rr, .05, 1), np.zeros_like(occ)], -1), M), 80)
files = {}
for nme in names:
    tm = np.isin(tri_part, [i for i, m in enumerate(meta) if m[0] == nme]); t_, u_ = T2[tm], tu[tm]; key = np.concatenate([t_.reshape(-1, 1), np.round(uv[u_.ravel()] * 32768)], 1); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = t_.ravel()[fi]; pos = AV[vi] if len(V2) == len(AV) else W2[vi]
    files[nme] = {'POSITION': pos, 'NORMAL': Nn[vi], 'TEXCOORD_0': np.stack([uv[u_.ravel()][fi][:, 0], 1 - uv[u_.ravel()][fi][:, 1]], 1), 'index': inv.reshape(-1, 3)}
for nme, ratio in (('cavity', .16), ('guts0', .3), ('guts1', .3), ('guts2', .3)): # from across a room
    f_ = files[nme]; q = bl.add('lo', f_['POSITION'], f_['index'], f_['TEXCOORD_0'], f_['index']); m_ = q.modifiers.new('d', 'DECIMATE'); m_.ratio = ratio; m_.use_collapse_triangulate = True; dV, dT, dU = bl.get(q); bpy.data.objects.remove(q); key = np.concatenate([dT.reshape(-1, 1), np.round(dU.reshape(-1, 2) * 32768)], 1); _, fi, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = dT.ravel()[fi]
    files[nme + '_lo'] = {'POSITION': dV[vi], 'NORMAL': f_['NORMAL'][cKDTree(f_['POSITION']).query(dV)[1]][vi], 'TEXCOORD_0': dU.reshape(-1, 2)[fi], 'index': inv.reshape(-1, 3)}
glb.write(n + '.glb', files); print({k: len(v['index']) for k, v in files.items()})
if proof:
    m = bl.image_mat('g', n + '_c.webp', n + '_n.webp', n + '_o.webp', sss=.08); bpy.data.objects.remove(o); xs = {'cavity': (0, 0), 'guts0': (.55, -.2), 'heart': (.95, .1), 'liver': (1.2, .1), 'lung': (1.45, .1), 'stomach': (1.65, .1), 'kidney': (.95, -.15), 'knot': (1.25, -.15), 'brain': (1.5, -.15), 'chunk0': (1.7, -.15), 'chunk1': (.95, .32), 'stump1': (1.25, .32), 'stump2': (1.5, .32), 'stumpN': (1.7, .32)}
    for k, (x_, y_) in xs.items():
        f_ = files[k]; V = f_['POSITION'] * (.07 if k.startswith('stump') else 1); V = V if not k.startswith(('stump', 'guts')) else np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1); uvv = f_['TEXCOORD_0'] * [1, -1] + [0, 1]; bl.add(k, V + [x_, y_, 0], f_['index'], uvv, f_['index'], mat=m)
    f = bl.studio((.85, 0, .1), ((.85, -2.6, .55),), '/tmp/ga.png', (1500, 720), 50, 24, key=60, rim=40); bl.sheet(f, '/tmp/g.jpg')

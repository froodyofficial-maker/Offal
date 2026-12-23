"""Bodies: a morphed MakeHuman mesh, its texture maps painted from anatomy, and the arrays the game loads."""
import numpy as np, mh
from paint import *
from scipy.spatial import cKDTree

PARTS = ('body', 'helper-l-eye', 'helper-r-eye', 'helper-upper-teeth', 'helper-lower-teeth', 'helper-tongue')

class Body:
    def __init__(self, h, rig, res, drop=None):
        self.h = h; self.rig = rig; self.res = res
        keep = [i for i, g in enumerate(h.G) if g in PARTS and not (drop and drop(g))]
        F = [h.F[i] for i in keep]; FT = [h.FT[i] for i in keep]; g = [h.G[i] for i in keep]
        self.part = np.array([PARTS.index(k) for f, k in zip(F, g) for _ in range(len(f) - 2)]); self.tri = mh.tris(F); self.tuv = mh.tris(FT)
        W = mh.game_weights(h)
        # eyes, teeth and tongue ride on the head and the jaw
        for i, k in zip(keep, g):
            if k == 'body': continue
            j = mh.JOINTS.index('jaw' if k in ('helper-lower-teeth', 'helper-tongue') else 'head')
            for v in h.F[i]: W[v] = 0; W[v, j] = 1
        self.W = W; self.V = h.V; self.N = vnormals(h.V, self.tri[self.part == 0]); n2 = vnormals(h.V, self.tri); o = self.part != 0; self.N[np.unique(self.tri[o])] = n2[np.unique(self.tri[o])]
        self.B = mh.bind(h, rig)

    def maps(self):
        res = self.res; uv = self.h.T; ts = tangent_scale(self.V, self.tri, uv, self.tuv, res)
        # where each point lies in the frame of the joint it follows (y runs along the limb)
        loc = np.zeros_like(self.V)
        for j in range(len(mh.JOINTS)): loc += self.W[:, j:j + 1] * ((self.V - self.B[j][:3, 3]) @ self.B[j][:3, :3])
        pid = np.repeat(self.part[:, None], 3, 1).reshape(-1, 1).astype(float); ptri = np.arange(len(self.tri) * 3).reshape(-1, 3)
        (self.P, self.Nm, sc, self.L, self.Wm, pm), self.mask = raster(uv, self.tuv, res, [(self.V, self.tri), (self.N, self.tri), (ts, self.tuv), (loc, self.tri), (self.W, self.tri), (pid, ptri)])
        self.su, self.sv = np.maximum(fill(sc[..., 0], self.mask), 1e-5), np.maximum(fill(sc[..., 1], self.mask), 1e-5); self.pm = np.round(pm[..., 0]).astype(int)
        return self

    def w(self, *names): return sum(self.Wm[..., mh.JOINTS.index(n)] for n in names)
    def at(self, bone, end='head'): return self.h.joint(bone, end)

    def export(self, tri_keep=None, tangent=False):
        """unique (position, uv) vertices with four weights each"""
        t, tu = (self.tri, self.tuv) if tri_keep is None else (self.tri[tri_keep], self.tuv[tri_keep])
        key = np.stack([t.ravel(), tu.ravel()], 1); u, inv = np.unique(key, axis=0, return_inverse=True)
        return dict(V=self.V[u[:, 0]], N=self.N[u[:, 0]], uv=self.h.T[u[:, 1]], W=self.W[u[:, 0]], tri=inv.reshape(-1, 3), src=u[:, 0])


def weights4(W):
    i = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, i, 1); w = w / w.sum(1, keepdims=True); q = np.round(w * 255).astype(int); q[:, 0] += 255 - q.sum(1)
    return i.astype(np.uint8), q.astype(np.uint8)


def patches(P, N, pts):
    """nearest-seed patches over a surface: patch number, distance to the seam, a coordinate running along the seam"""
    t = cKDTree(pts); d, i = t.query(P.reshape(-1, 3), k=2); p1, p2 = pts[i[:, 0]], pts[i[:, 1]]; L = np.linalg.norm(p2 - p1, axis=1)
    wall = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * L); n = (p2 - p1) / L[:, None]; n *= np.where(i[:, 0] < i[:, 1], 1, -1)[:, None]
    along = np.cross(N.reshape(-1, 3), n); along /= np.maximum(np.linalg.norm(along, axis=1, keepdims=True), 1e-6); s = (P.reshape(-1, 3) * along).sum(1)
    sh = P.shape[:-1]; return i[:, 0].reshape(sh), wall.reshape(sh).astype(np.float32), s.reshape(sh).astype(np.float32), np.where(i[:, 0] < i[:, 1], 1, -1).reshape(sh)


def muscle(P, L, s=0):
    """raw muscle: bundles of fibre along the limb, pale fascia between them, fat, wet. colour, height (m), roughness"""
    q = L + (np.stack([vnoise(L, 14, s + k) for k in range(3)], -1) - .5) * [.03, .02, .03]
    bundle = ridge(q, [55, 5, 55], s + 3); fib = vnoise(q, [420, 14, 420], s + 5); fib2 = vnoise(q, [900, 40, 900], s + 6); f = fib * .6 + fib2 * .4
    big = fbm(P, 9, 3, s + 9)
    c = mix(rgb(74, 10, 8), rgb(140, 26, 20), f * .8 + big * .3); c = mix(c, rgb(38, 3, 4), ss(.75, .98, bundle) * .75)
    fasc = ss(.62, .8, fbm(q, [60, 12, 60], 3, s + 11)) * ss(.35, .7, fib); c = mix(c, rgb(196, 160, 148), fasc * .55)
    fat = ss(.66, .74, fbm(P, 26, 3, s + 15)); c = mix(c, rgb(202, 168, 104), fat * .7)
    h = f * .0009 - ss(.7, 1, bundle) * .0035 + fat * .0012 + big * .003
    return c, h, .22 + f * .18 + fat * .1 - big * .08


def skin(b, tone=0., s=0, dirt=1., old=.5):
    """dead skin: pallor, mottling, veins, creases, pores"""
    P, N = b.P, b.Nm; m1 = fbm(P, 14, 4, s); m2 = fbm(P, 60, 3, s + 20); m3 = vnoise(P, 260, s + 30)
    c = mix(rgb(172, 146, 124), rgb(196, 176, 152), m1); c = mix(c, rgb(150, 96, 82), ss(.45, .75, m2) * .35 + .06)
    c = mix(c, rgb(136, 128, 128), ss(.5, .8, fbm(P, 7, 3, s + 40)) * .45); c = mix(c, rgb(170, 150, 96), ss(.55, .85, fbm(P, 10, 3, s + 44)) * .3)
    q = P + (np.stack([vnoise(P, 18, s + 50 + k) for k in range(3)], -1) - .5) * .05; v = ridge(q, 13, s + 55); v2 = ridge(q + 3, 27, s + 57)
    vein = np.maximum(ss(.93, .985, v), ss(.94, .99, v2) * .7) * ss(.35, .6, vnoise(P, 5, s + 58)); c = mix(c, rgb(92, 92, 112), vein * .42)
    por = worley(P, 520, s + 60); cre = worley(P + (m2[..., None] - .5) * .01, 210, s + 63, True); wr = ridge(P + (m1[..., None] - .5) * .04, [40, 95, 40], s + 65, 2)
    c = c * (0.93 + .1 * m3[..., None]) * (1 - .1 * (1 - ss(0, .25, por)))[..., None] * (1 - .13 * old * ss(.8, 1, wr))[..., None]
    h = ss(0, .35, por) * .00016 + ss(0, .12, cre) * .00016 - ss(.72, 1, wr) * .0007 * old + vein * .0008 + m2 * .0009
    r = .50 + m2 * .16 - m1 * .06
    return c, h, r


def eyes_teeth(b, c, h, r, cloud=.75, iris=(96, 92, 80), blood=.6, tooth=(168, 142, 96)):
    P = b.P
    for k in (1, 2):
        m = b.pm == k
        if not (m & b.mask).any(): continue
        t = np.unique(b.tri[b.part == k]); o = b.V[t].mean(0); R = np.linalg.norm(b.V[t] - o, axis=1).mean(); d = (P[m] - o) / R
        a = np.arccos(np.clip(d[:, 2] / np.maximum(np.linalg.norm(d, axis=1), 1e-6), -1, 1)); ph = np.arctan2(d[:, 1], d[:, 0])
        e = mix(rgb(176, 166, 150), rgb(150, 60, 48), ss(.55, .95, ridge(P[m], 420, 5)) * blood + ss(.7, 1.6, a) * .35 * blood)
        ir = mix(rgb(*iris) * .5, rgb(*iris), vnoise(np.stack([np.cos(ph) * 9, np.sin(ph) * 9, a * 3], 1), 1, 3)); e = mix(e, ir, 1 - ss(.36, .41, a)); e = mix(e, rgb(8, 7, 7), 1 - ss(.15, .18, a)); e = mix(e, rgb(150, 152, 150), (1 - ss(.3, .55, a)) * cloud)
        c[m] = e; h[m] = 0; r[m] = .07
    for k in (3, 4):
        m = b.pm == k; Pm = P[m]
        if not (m & b.mask).any(): continue
        n = fbm(Pm, 160, 3, 9); tc = mix(rgb(*tooth), rgb(96, 62, 34), ss(.4, .8, n)); tc = mix(tc, rgb(50, 14, 8), ss(.55, .8, fbm(Pm, 90, 2, 12)) * .7); c[m] = tc; r[m] = .24; h[m] = n * .0004
    m = b.pm == 5; c[m] = mix(rgb(96, 34, 32), rgb(140, 70, 64), vnoise(P[m], 300, 3)); r[m] = .2; h[m] = vnoise(P[m], 700, 4) * .0004


def finish(b, c, h, r, ao=None, metal=None, amount=1.):
    """colour, normal and occlusion/roughness/metal images, their charts bled outwards"""
    n = normal_map(h, b.su, b.sv, b.mask, strength=amount); H = fill(h, b.mask); cav = np.clip((H - ndi.gaussian_filter(H, b.res / 340)) / .0012, -1, 1)
    a = np.ones_like(h) if ao is None else ao; occ = np.clip(a * (1 + np.minimum(cav, 0) * .45), 0, 1)
    c = c * (1 + cav * .1)[..., None]
    orm = np.stack([occ, np.clip(r - cav * .05, .04, 1), np.zeros_like(h) if metal is None else metal], -1)
    return fill(c, b.mask), fill(n, b.mask) * .5 + .5, fill(orm, b.mask)


def lighten(V, tri, uvc, W, ratio, N=None):
    """fewer triangles, same texture layout: Blender's collapse, then weights and normals taken back from the full mesh"""
    import bl, bpy
    o = bl.add('dec', V, tri, uvc[0], uvc[1]); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = True; D, T, uv = bl.get(o); bpy.data.objects.remove(o)
    real = np.unique(tri); i = real[cKDTree(V[real]).query(D)[1]]; key = np.concatenate([T.reshape(-1, 1), np.round(uv.reshape(-1, 2) * 16384)], 1); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); vi = T.ravel()[first]
    n = (vnormals(V, tri) if N is None else N)[i][vi]
    return dict(V=D[vi], N=n, uv=uv.reshape(-1, 2)[first], W=W[i][vi], tri=inv.reshape(-1, 3))

def attrs(e):
    ji, jw = weights4(e['W']); return {'POSITION': e['V'], 'NORMAL': e['N'], 'TEXCOORD_0': np.stack([e['uv'][:, 0], 1 - e['uv'][:, 1]], 1), 'JOINTS_0': ji, 'WEIGHTS_0': jw, 'index': e['tri']}

def folds(P, L, s=0):
    """creases in slack cloth: long soft ones across the limb, short sharp ones where it bunches"""
    q = L + (np.stack([vnoise(L, 9, s + k) for k in range(3)], -1) - .5) * .09
    a = ridge(q, [9, 15, 9], s + 3); b = ridge(q + 5, [21, 34, 21], s + 5); return (a ** 3) * .010 + (b ** 4) * .0045

def slash(P, rootY, neckY, s=0, wide=1.):
    """where a chest has been torn open: < 0 inside the hole (metres), jagged"""
    t = (P[..., 1] - rootY) / (neckY - rootY); half = np.interp(t, [-.02, .06, .25, .5, .72, .9, 1.0], [0, .045, .098, .108, .088, .038, 0]) * wide
    n = (fbm(P, 24, 4, s + 300) - .5) * .05 + (ridge(P, [70, 25, 70], s + 310) - .5) * .012
    d = np.abs(P[..., 0] + .012) - half + n; return np.where((t < -.03) | (t > 1.02) | (P[..., 2] < .0), .2, np.where(half < .004, .05, d))

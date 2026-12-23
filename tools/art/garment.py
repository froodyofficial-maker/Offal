"""Clothes cut from the body's own mesh, let out, draped with Blender's cloth solver, and turned into a light mesh whose
normal map carries the folds. They share the body's texture layout and weights, so they move with the same joints."""
import bpy, numpy as np, mh, bl
from paint import *


def drape(b, faces, name, loose=.016, frames=45, pin=None, subdiv=1, shrink=0., stiff=8., gravity=1., mass=.35, relax=6):
    """faces: which of the body's quads the garment covers. Returns the cage (same vertices as the body) and the folded surface"""
    h = b.h; F = [h.F[i] for i in faces]; FT = [h.FT[i] for i in faces]; used = np.unique(np.concatenate([np.array(f) for f in F])); m = -np.ones(len(h.V), int); m[used] = np.arange(len(used))
    V = b.V[used].copy(); N = b.N[used]; E = {}
    for f in F:
        for x, y in zip(f, f[1:] + f[:1]): E.setdefault(m[x], set()).add(m[y]); E.setdefault(m[y], set()).add(m[x])
    nb = [np.fromiter(E[i], int) for i in range(len(used))]; V = V + N * loose
    for _ in range(relax): # cloth doesn't follow every hollow
        A = np.array([V[k].mean(0) for k in nb]); D = A - V; out = (D * N).sum(1, keepdims=True); V = V + np.where(out > 0, D * .6, D * .15)
    body = bl.add('collider', b.V, [f for f, g in zip(h.F, h.G) if g == 'body']); body.modifiers.new('c', 'COLLISION'); body.collision.thickness_outer = .004; body.collision.cloth_friction = 12
    o = bl.add(name, V, [m[np.array(f)] for f in F], h.T, FT); o.modifiers.new('s', 'SUBSURF').levels = subdiv; o.modifiers['s'].subdivision_type = 'SIMPLE'; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='s')
    X = np.array([v.co[:] for v in o.data.vertices]); X = bl.from_bl(X); g = o.vertex_groups.new(name='pin')
    w = pin(X) if pin else np.zeros(len(X))
    for i in np.nonzero(w > .01)[0]: g.add([int(i)], float(w[i]), 'REPLACE')
    c = o.modifiers.new('cloth', 'CLOTH'); s = c.settings; s.quality = 6; s.mass = mass; s.tension_stiffness = s.compression_stiffness = stiff; s.shear_stiffness = stiff * .5; s.bending_stiffness = .25; s.vertex_group_mass = 'pin'; s.shrink_min = shrink; s.effector_weights.gravity = gravity
    cs = c.collision_settings; cs.distance_min = .004; cs.collision_quality = 3; cs.use_self_collision = False
    sc = bpy.context.scene; sc.frame_start = 1; sc.frame_end = frames; c.point_cache.frame_end = frames
    for f in range(1, frames + 1): sc.frame_set(f)
    hi, ht, huv = bl.get(o); lo = hi[:len(used)]; bpy.data.objects.remove(o); bpy.data.objects.remove(body)
    return dict(used=used, V=lo, F=F, FT=FT, hi=hi, htri=ht, huv=huv, m=m)


def thicken(g, b, wall=.004):
    """the garment as arrays the game loads: the folded cage, and a hem turned inside at every open edge"""
    T = mh.tris([list(g['m'][np.array(f)]) for f in g['F']]); TU = mh.tris(g['FT']); return T, TU


def fold_normals(g, T, TU, b, res, clean=0.):
    """the folded surface seen from the cage, as a tangent-space normal image, with the maps painting needs"""
    uv = b.h.T; Nlo = vnormals(g['V'], T); hv = g['huv'].reshape(-1, 2); ht = np.arange(len(hv)).reshape(-1, 3); Nhi = vnormals(g['hi'], g['htri'])
    p0, p1, p2 = [g['V'][T[:, k]] for k in range(3)]; a, bb, c = [uv[TU[:, k]] for k in range(3)]; d1, d2 = bb - a, c - a; r = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; r = np.where(np.abs(r) < 1e-12, 1e-12, r)
    tu = ((p1 - p0) * d2[:, 1:2] - (p2 - p0) * d1[:, 1:2]) / r[:, None]; Tn = np.zeros((len(uv), 3))
    for k in range(3): np.add.at(Tn, TU[:, k], tu / np.linalg.norm(tu, axis=1, keepdims=True))
    sg = np.sign(r)
    (P, Nl, Tg, W, L, sc, sgm), mask = raster(uv, TU, res, [(g['V'], T), (Nlo, T), (Tn, TU), (b.W[g['used']], T), (g['L'], T), (tangent_scale(g['V'], T, uv, TU, res), TU), (np.repeat(sg, 3)[:, None], np.arange(len(T) * 3).reshape(-1, 3))])
    (Nh, Ph), m2 = raster(hv, ht, res, [(Nhi, g['htri']), (g['hi'], g['htri'])]); Nh = np.where(m2[..., None], Nh, Nl)
    un = lambda x: x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-6); Nl, Nh = un(Nl), un(Nh); Tg = un(Tg - Nl * (Tg * Nl).sum(-1, keepdims=True)); Bt = np.cross(Nl, Tg) * np.where(sgm > 0, 1, -1)
    base = np.stack([(Nh * Tg).sum(-1), (Nh * Bt).sum(-1), np.maximum((Nh * Nl).sum(-1), .15)], -1); base[~mask] = [0, 0, 1]
    disp = ((Ph - P) * Nl).sum(-1) * m2
    return dict(P=P, N=Nl, W=W, L=L, mask=mask, su=np.maximum(fill(sc[..., 0], mask), 1e-5), sv=np.maximum(fill(sc[..., 1], mask), 1e-5), base=base, disp=disp)


def make(b, sel, name, res, **k):
    """sel(face centre weights, face centre position) -> bool: which faces are covered"""
    h = b.h; faces = []
    for i, (f, g) in enumerate(zip(h.F, h.G)):
        if g == 'body' and sel(b.W[f].mean(0), b.V[f].mean(0), b.N[f].mean(0)): faces.append(i)
    g = drape(b, faces, name, **k); loc = np.zeros_like(b.V)
    for j in range(len(mh.JOINTS)): loc += b.W[:, j:j + 1] * ((b.V - b.B[j][:3, 3]) @ b.B[j][:3, :3])
    g['L'] = loc[g['used']]; T, TU = thicken(g, b); g['T'], g['TU'] = T, TU; g['map'] = fold_normals(g, T, TU, b, res); g['faces'] = faces
    return g


def arrays(g, b, extra_inside=True):
    key = np.stack([g['T'].ravel(), g['TU'].ravel()], 1); u, inv = np.unique(key, axis=0, return_inverse=True); N = vnormals(g['V'], g['T']); W = b.W[g['used']][u[:, 0]]
    return dict(V=g['V'][u[:, 0]], N=N[u[:, 0]], uv=b.h.T[u[:, 1]], W=W, tri=inv.reshape(-1, 3))


def finish_cloth(g, c, h, r, metal=None, ao=None, amount=1.):
    m = g['map']; n = normal_map(h, m['su'], m['sv'], m['mask'], base=fill(m['base'], m['mask']), strength=amount); d = fill(m['disp'], m['mask']); lowd = ndi.gaussian_filter(d, len(d) / 90); cav = np.clip((d - lowd) / .006, -1, 1)
    hh = fill(h, m['mask']); cav2 = np.clip((hh - ndi.gaussian_filter(hh, len(d) / 340)) / .0012, -1, 1); occ = np.clip((1 if ao is None else ao) * (1 + np.minimum(cav, 0) * .45 + np.minimum(cav2, 0) * .25), 0, 1)
    c = c * (1 + cav * .12 + cav2 * .08)[..., None]; orm = np.stack([occ, np.clip(r, .04, 1), np.zeros_like(r) if metal is None else metal], -1)
    return fill(c, m['mask']), fill(n, m['mask']) * .5 + .5, fill(orm, m['mask']), cav

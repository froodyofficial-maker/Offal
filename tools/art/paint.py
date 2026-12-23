"""Painting in texture space: every texel knows where on the body it is, so skin, veins and wounds follow the anatomy."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def raster(uv, tri_uv, res, attrs):
    """uv: (n,2); tri_uv: (t,3) into uv; attrs: list of (values (m,k), tri (t,3)). Returns maps (res,res,k) and a coverage mask. Row 0 is v=1."""
    out = [np.zeros((res, res, a.shape[1]), np.float32) for a, _ in attrs]; mask = np.zeros((res, res), bool)
    P = uv[tri_uv] * res; P[..., 1] = res - P[..., 1]
    lo = np.clip(np.floor(P.min(1) - 1).astype(int), 0, res - 1); hi = np.clip(np.ceil(P.max(1) + 1).astype(int), 0, res - 1)
    for t in range(len(P)):
        x0, y0 = lo[t]; x1, y1 = hi[t]; a, b, c = P[t]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        w1 = ((X - a[0]) * (c[1] - a[1]) - (Y - a[1]) * (c[0] - a[0])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (b[1] - a[1]) * (X - a[0])) / d; w0 = 1 - w1 - w2
        e = .02; m = (w0 > -e) & (w1 > -e) & (w2 > -e)
        if not m.any(): continue
        yy, xx = np.nonzero(m); yy += y0; xx += x0; W = np.stack([w0[m], w1[m], w2[m]], 1)
        for o, (v, tr) in zip(out, attrs): o[yy, xx] = W @ v[tr[t]]
        mask[yy, xx] = True
    return out, mask


def _h(i, j, k, s):
    n = (i * 374761393 + j * 668265263 + k * 2147483647 + s * 974634777) & 0xffffffff
    n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
    return ((n ^ (n >> 16)) & 0xffffff).astype(np.float32) / 0xffffff

def vnoise(P, f, s=0):
    """smooth value noise 0..1 at points P (...,3), frequency f (scalar or per axis)"""
    Q = P * np.asarray(f, np.float32) + 100.; I = np.floor(Q).astype(np.int64); F = (Q - I).astype(np.float32); U = F * F * F * (F * (F * 6 - 15) + 10)
    r = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                w = (U[..., 0] if a else 1 - U[..., 0]) * (U[..., 1] if b else 1 - U[..., 1]) * (U[..., 2] if c else 1 - U[..., 2])
                r = r + w * _h(I[..., 0] + a, I[..., 1] + b, I[..., 2] + c, s)
    return r

def fbm(P, f, o=4, s=0, g=.5):
    r = 0; a = 1; t = 0
    for i in range(o): r = r + vnoise(P, np.asarray(f) * 2 ** i, s + i * 7) * a; t += a; a *= g
    return r / t

def ridge(P, f, s=0, o=1):
    r = 0; a = 1; t = 0
    for i in range(o): r = r + (1 - np.abs(vnoise(P, np.asarray(f) * 2 ** i, s + i * 5) * 2 - 1)) * a; t += a; a *= .5
    return r / t

def worley(P, f, s=0, second=False):
    """distance to the nearest scattered point (in cells); second: the difference to the next nearest (cell walls)"""
    Q = P * f + 100.; I = np.floor(Q).astype(np.int64); F = (Q - I).astype(np.float32)
    d1 = np.full(P.shape[:-1], 9., np.float32); d2 = d1.copy()
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                i, j, k = I[..., 0] + a, I[..., 1] + b, I[..., 2] + c
                d = (a + _h(i, j, k, s) - F[..., 0]) ** 2 + (b + _h(i, j, k, s + 1) - F[..., 1]) ** 2 + (c + _h(i, j, k, s + 2) - F[..., 2]) ** 2
                n = d < d1; d2 = np.where(n, d1, np.minimum(d2, d)); d1 = np.where(n, d, d1)
    return np.sqrt(d2) - np.sqrt(d1) if second else np.sqrt(d1)


ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def mix(a, b, t):
    t = np.asarray(t, np.float32)
    if np.ndim(a) and np.shape(a)[-1:] == (3,) or np.ndim(b) and np.shape(b)[-1:] == (3,): t = t[..., None] if t.ndim and t.shape[-1:] != (1,) else t
    return np.asarray(a, np.float32) * (1 - t) + np.asarray(b, np.float32) * t
rgb = lambda *c: np.array(c, np.float32) / 255


def fill(img, mask, px=12):
    """bleed the charts' edges outwards so mip levels never pick up the background"""
    i = ndi.distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return img[i[0], i[1]]


def normal_map(h, su, sv, mask, base=None, strength=1.):
    """h: height in metres; su, sv: metres per texel along u and v. base: an optional tangent-space normal to add to"""
    h = fill(h, mask); gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2 / np.maximum(su, 1e-6); gy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) / 2 / np.maximum(sv, 1e-6)
    n = np.stack([-gx * strength, -gy * strength, np.ones_like(gx)], -1)
    if base is not None: n[..., :2] += base[..., :2] / np.maximum(base[..., 2:], .2)
    n = np.clip(n, -3, 3); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n


def save(path, img, q=88):
    a = (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8); Image.fromarray(a).save(path, quality=q, method=6, exact=True)

def tangent_scale(V, tri, uv, tri_uv, res):
    """per vertex-of-uv metres per texel along u and v (averaged)"""
    p0, p1, p2 = V[tri[:, 0]], V[tri[:, 1]], V[tri[:, 2]]; a, b, c = uv[tri_uv[:, 0]], uv[tri_uv[:, 1]], uv[tri_uv[:, 2]]
    d1, d2 = b - a, c - a; r = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]; r = np.where(np.abs(r) < 1e-12, 1e-12, r)
    du = ((p1 - p0) * d2[:, 1:2] - (p2 - p0) * d1[:, 1:2]) / r[:, None]; dv = ((p2 - p0) * d1[:, 0:1] - (p1 - p0) * d2[:, 0:1]) / r[:, None]
    s = np.zeros((len(uv), 2)); n = np.zeros(len(uv))
    for k in range(3): np.add.at(s[:, 0], tri_uv[:, k], np.linalg.norm(du, axis=1)); np.add.at(s[:, 1], tri_uv[:, k], np.linalg.norm(dv, axis=1)); np.add.at(n, tri_uv[:, k], 1)
    return s / np.maximum(n, 1)[:, None] / res


def vnormals(V, tri):
    n = np.cross(V[tri[:, 1]] - V[tri[:, 0]], V[tri[:, 2]] - V[tri[:, 0]]); N = np.zeros_like(V)
    for k in range(3): np.add.at(N, tri[:, k], n)
    l = np.linalg.norm(N, axis=1); bad = l < 1e-10 # a vertex whose faces cancel takes the side of one of them
    if bad.any(): m = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20); F = np.zeros_like(V); F[tri[:, 0]] = m; F[tri[:, 1]] = m; F[tri[:, 2]] = m; F[np.linalg.norm(F, axis=1) < .5] = [0, 1, 0]; N[bad] = F[bad]; l = np.linalg.norm(N, axis=1)
    return N / np.maximum(l, 1e-20)[:, None]

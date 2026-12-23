"""Shared by surf.py and blood.py: colours in linear light, noise that tiles."""
import numpy as np
ss = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
def lin(c): return c ** 2.2
def srgb(*c): return lin(np.array(c, np.float32) / 255)
def mix(a, b, t): t = t[..., None] if np.ndim(t) == 2 and (np.ndim(a) == 3 or np.shape(b)[-1:] == (3,)) else t; return a * (1 - t) + b * t

def pn(shape, fx, fy, s): # value noise with whole periods across the image
    h, w = shape; r = np.random.default_rng(s); g = r.random((fy, fx)).astype(np.float32); y, x = np.arange(h) / h * fy, np.arange(w) / w * fx; yi, xi = y.astype(int), x.astype(int); q = lambda t: t * t * t * (t * (t * 6 - 15) + 10); a, b = q(y - yi)[:, None], q(x - xi)[None]
    G = lambda i, j: g[np.ix_((yi + i) % fy, (xi + j) % fx)]; return ((G(0, 0) * (1 - b) + G(0, 1) * b) * (1 - a) + (G(1, 0) * (1 - b) + G(1, 1) * b) * a).astype(np.float32)
def fbm(shape, fx, fy, s, o=5):
    r, a, t = 0, 1., 0
    for i in range(o): r = r + pn(shape, fx * 2 ** i, fy * 2 ** i, s * 31 + i) * a; t += a; a *= .55
    return r / t

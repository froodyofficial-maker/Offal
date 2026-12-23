"""The Foreman: an over-tall, starved, powerful man in other people's skin. Run: python foreman.py <outdir> [--proof]"""
import sys, numpy as np, mh, bl, glb
from body import *
out = sys.argv[1]; proof = '--proof' in sys.argv; RES = 1024 if '--fast' in sys.argv else 2048
T = {'head/head-fat-decr': 1., 'head/head-age-incr': 1., 'head/head-rectangular': .5, 'head/head-scale-vert-incr': .55, 'chin/chin-prominent-incr': .5, 'chin/chin-width-incr': .7, 'chin/chin-bones-incr': 1.,
     'cheek/LR-cheek-bones-incr': 1., 'cheek/LR-cheek-inner-decr': 1., 'cheek/LR-cheek-volume-decr': 1., 'eyes/LR-eye-push1-in': 1., 'eyes/LR-eye-push2-in': .6, 'eyes/LR-eye-bag-incr': 1., 'nose/nose-scale-vert-incr': .3, 'nose/nose-hump-incr': .8, 'nose/nose-volume-decr': .5,
     'neck/neck-scale-vert-incr': .5, 'armslegs/LR-hand-fingers-length-incr': 1.4, 'armslegs/LR-hand-scale-incr': .6, 'armslegs/LR-upperarm-shoulder-muscle-incr': .8, 'expression/units/caucasian/mouth-parling': .5,
     'expression/units/caucasian/eyebrows-left-inner-up': .6, 'expression/units/caucasian/eyebrows-right-down': .8, 'expression/units/caucasian/eye-left-opened-up': 1.0, 'expression/units/caucasian/eye-right-slit': .45, 'mouth/mouth-scale-horiz-incr': 2.2, 'head/head-scale-vert-incr': 1.0, 'head/head-oval': 1.0, 'asym/asym-nose-1-l': 0}
import os
T = {k: v for k, v in T.items() if v and (os.path.exists(f'{mh.MH}/targets/{k}.target') or 'LR-' in k and os.path.exists(f"{mh.MH}/targets/{k.replace('LR-', 'l-')}.target") or print('no target', k))}
h = mh.Human(T, macro=(('old', .55), ('young', .45)), blend=[('max', 'min', .8), ('min', 'min', .2)]); mh.fit(h, mh.RIG_FOREMAN)

# sculpting on the mesh itself: starved over the ribs, the spine standing out, the head a little too large
V = h.V; Wg = mh.game_weights(h); N0 = vnormals(V, mh.tris([f for f, g in zip(h.F, h.G) if g == 'body']))
j = lambda n, e='head': h.joint(n, e)
hw = Wg[:, 3] + Wg[:, 4]; hc = j('head'); V += (hw[:, None] * (V - hc)) * np.array([.02, .2, .06]) # stretched: the skull is longer than a skull should be
tw = Wg[:, 1] + Wg[:, 0] * .5; y0, y1 = j('spine03')[1], j('neck01')[1]
u = (V[:, 1] - y0) / (y1 - y0); side = np.clip(np.abs(N0[:, 0]) * 1.2 + np.clip(N0[:, 2], 0, 1) * .5, 0, 1) * tw * ss(.05, .2, u) * ss(.95, .75, u); th = np.abs(V[:, 0])
rib = np.sin((V[:, 1] + th * .55 + np.where(V[:, 2] > 0, .0, V[:, 2] * -.35)) * 2 * np.pi / .062); V += N0 * (side * (rib * .5 - .35) * .011)[:, None]
sp = np.exp(-(V[:, 0] / .022) ** 2) * (N0[:, 2] < -.2) * tw; V += N0 * (sp * (.012 + .012 * np.sin(V[:, 1] * 2 * np.pi / .066)))[:, None]
belly = np.exp(-((V[:, 1] - j('spine04')[1] + .03) / .1) ** 2) * np.clip(N0[:, 2], 0, 1) * tw; V -= N0 * (belly * .03)[:, None] # hollow under the ribs

b = Body(h, mh.RIG_FOREMAN, RES).maps(); P, N, L = b.P, b.Nm, b.L
rng = np.random.default_rng(12); bt = np.unique(b.tri[b.part == 0]); hd = Wg[bt, 3] + Wg[bt, 4] > .6
# the patches: bigger on the body, small and careful on the face
def seeds(ix, r):
    q = rng.permutation(ix); keep = []
    for i in q:
        if all(np.linalg.norm(V[i] - V[k]) > r for k in keep): keep.append(i)
    return keep
hands = Wg[bt, 7] + Wg[bt, 10] > .5
sd = seeds(bt[~hd & ~hands], .25) + seeds(bt[hd], .115); pts = V[sd]
wob = (np.stack([vnoise(P, 30, 70 + k) for k in range(3)], -1) - .5) * .022
pid, wall, along, sgn = patches(P + wob, N, pts); wall = np.where(b.pm == 0, wall, 9); face = b.w('head', 'jaw')
hand = b.w('handL', 'handR')
c, ht, r = skin(b, s=1, old=1.); tones = rng.random((len(pts), 3)).astype(np.float32); t = tones[pid]
pal = np.array([rgb(188, 172, 146), rgb(166, 134, 108), rgb(146, 132, 126), rgb(176, 150, 118), rgb(128, 98, 78), rgb(186, 178, 164)]); own = pal[(t[..., 0] * 5.99).astype(int)] / rgb(182, 158, 136)
c = mix(c, rgb(206, 194, 172), .55) * mix(np.ones(3, np.float32), own, .45) * (.86 + .2 * t[..., 1:2])
# some patches never got their skin: raw muscle; and round every wound the skin is inflamed
rawp = (face < .5); n1 = fbm(P, 30, 4, 80); tear = fbm(P, 6, 4, 90)
ny = b.B[2][1, 3]; collar = P[..., 1] - (ny + .115 + (n1 - .5) * .07 + .04 * np.sin(np.arctan2(P[..., 0], P[..., 2]) * 5)); edge = np.where(face + b.w('neck') > .02, -collar, 1.) # the face ends in rags round the throat
strip = fbm(L, [24, 3.2, 24], 3, 88); left = ss(.655, .665, strip + (n1 - .5) * .05) * (1 - ss(.1, .4, face)); edge = np.where((left > 0) & (edge > 0), -(strip - .655) * .1, edge); raw = ss(-.0005, .0008, edge)
hole = np.zeros_like(raw); raw = np.maximum(raw, hole); rim = np.maximum(ss(-.02, 0, edge) * (edge < 0), 0.)
mc, mhh, mr = muscle(P, L, 4)
c = mix(c, rgb(122, 40, 34), rim * .75); c = mix(c, mc, raw); ht = ht + rim * .0022 * (1 - raw); ht = ht * (1 - raw) + (mhh - .0045) * raw; r = r * (1 - raw) + mr * raw; r = r - rim * .2 * (1 - raw)
# the seams: a sunk, crusted cut with cord pulled across it
pullk = np.where(face > .5, .0105, .02); wd = np.where(face > .5, .0045, .0085); sw = wall; near = np.exp(-(sw / (wd * 1.6)) ** 2)
c = mix(c, rgb(118, 46, 40), near * .6 * (1 - raw)); cut = 1 - ss(.0008, .0022, sw); c = mix(c, rgb(30, 6, 5), cut * .92); ht = ht - cut * .0028 + near * .0022; r = r * (1 - cut * .5)
fr = np.abs(((along + (vnoise(P, 40, 97) - .5) * .008) / pullk) % 1 - .5) * pullk; tw_ = .0009 + (face < .5) * .0007; thr = (1 - ss(tw_ * .8, tw_ * 1.15, fr)) * (1 - ss(wd * .9, wd, sw)) * (b.pm == 0)
hol = np.exp(-((fr / (tw_ * 2)) ** 2 + ((sw - wd) / (tw_ * 2)) ** 2)); c = mix(c, rgb(48, 8, 6), hol * .9); ht = ht - hol * .0012
prof = np.sqrt(np.clip(1 - (fr / (tw_ * 1.15)) ** 2, 0, 1)); c = mix(c, mix(rgb(16, 12, 9), rgb(62, 46, 32), ss(.3, .9, vnoise(P, [900, 900, 900], 5))), thr); ht = ht * (1 - thr) + thr * (.0014 + prof * tw_ * 1.3); r = r * (1 - thr) + .7 * thr
# old grime and blood: in the hollows, down the front, up to the elbows, round the mouth
eyeL, eyeR = [V[np.unique(b.tri[b.part == k])].mean(0) for k in (1, 2)]; mouth = V[np.unique(b.tri[np.isin(b.part, (3, 4))])].mean(0) + [0, -.01, .03]
def drip(o, w, l, k): # a run of blood downwards from a point
    d = P - o; wv = (vnoise(P, [0, 38, 0], k) - .5) * .02; return np.exp(-((d[..., 0] + wv) / w) ** 2) * ss(.0, -.01, d[..., 1]) * ss(-l, -l * .4, d[..., 1]) * (d[..., 2] > -.09)
bl_ = np.zeros_like(ht)
for e, k in ((eyeL, 3), (eyeR, 7)):
    for q in range(5): bl_ = np.maximum(bl_, drip(e + [rng.uniform(-.017, .017), -.012, 0], rng.uniform(.0022, .005), rng.uniform(.06, .17), k + q) * .9)
    sk = np.exp(-(np.linalg.norm((P - e) * [.95, 1.0, .7], axis=-1) / .034) ** 4) * (b.pm == 0); c = mix(c, rgb(14, 4, 4), np.clip(sk * 1.3, 0, .97)); r = r - sk * .2
dm = np.linalg.norm((P - mouth) * [.75, 1, .8], axis=-1); bl_ = np.maximum(bl_, ss(.075, .035, dm + (n1 - .5) * .07) * .95)
for q in range(9): bl_ = np.maximum(bl_, drip(mouth + [rng.uniform(-.05, .05), -.02, 0], rng.uniform(.003, .007), rng.uniform(.1, .34), 30 + q))
splash = ss(.6, .66, fbm(P, 20, 5, 120)); arm = b.w('elL', 'elR', 'handL', 'handR'); bl_ = np.maximum(bl_, ss(.5, .62, fbm(P, [16, 6, 16], 4, 130) * .75 + arm * .3) * (arm > .05)); bl_ = np.maximum(bl_, splash * .8); bl_ = np.where(b.pm == 0, bl_, 0)
fresh = fbm(P, 11, 3, 140); bc = mix(rgb(34, 5, 4), rgb(92, 8, 6), ss(.4, .7, fresh)); k = np.clip(bl_, 0, 1) * .93; c = mix(c, bc, k); r = r * (1 - k) + (.16 + .45 * ss(.65, .35, fresh)) * k; ht = ht + k * .0004
grime = fbm(P, 24, 4, 150); c = c * (1 - .32 * ss(.45, .75, grime) * (1 - raw))[..., None]
# the nails: long, black
# the mouth, cut back through both cheeks: raw edges, the teeth and gums showing in the gap
mc0 = V[np.unique(b.tri[np.isin(b.part, (3, 4))])].mean(0); lipY = mc0[1] - .004
gx = np.abs(P[..., 0]); cutY = lipY + np.clip(gx - .03, 0, 1) * .36; jag = (n1 - .5) * .012
gapd = np.abs(P[..., 1] - cutY + jag) - np.interp(gx, [0, .02, .04, .07, .1], [.013, .014, .0145, .010, 0]); inface = (face > .4) & (P[..., 2] > hc[2] - .01) & (b.pm == 0) & (N[..., 2] > -.5)
gash = inface & (gx < .1); alpha = np.where(gash & (gapd < 0), 0., 1.); lip = np.exp(-np.clip(gapd, 0, 1) / .004) * inface * (gx < .108)
c = mix(c, mix(rgb(96, 14, 10), rgb(168, 60, 48), n1), np.clip(lip * 1.2, 0, 1)); r = r - lip * .22; ht = ht + lip * .0016
eyes_teeth(b, c, ht, r, cloud=0, iris=(20, 8, 7), blood=1., tooth=(150, 122, 70)); em = (b.pm == 1) | (b.pm == 2); c[em] = rgb(9, 3, 3); r[em] = .12
bl.reset(); ob = bl.add('him', V, b.tri, h.T, b.tuv); ao = bl.bake_ao([], ob, 1024, 20, .3); ao = ndi.zoom(ao, RES / 1024, order=1)
c = c * (1 - .35 * (1 - ao) * (b.pm == 0))[..., None]
A, Nn, O = finish(b, c, ht, r, ao); n = f'{out}/foreman'; A = np.concatenate([A, alpha[..., None]], -1)
save(n + '_c.webp', A, 88); save(n + '_n.webp', Nn, 90); save(n + '_o.webp', O, 82)
# work trousers, stiff with old blood, torn off at the shin
import garment as gm
J = mh.JOINTS; hipy = h.joint('upperleg01.L')[1]
def sel(w, p, nn): return (w[J.index('hipL')] + w[J.index('hipR')] + w[J.index('kneeL')] + w[J.index('kneeR')] > .3 or p[1] < hipy + .13) and p[1] > h.joint('foot.L')[1] + .1 and w[J.index('handL')] + w[J.index('handR')] + w[J.index('elL')] + w[J.index('elR')] < .1
g = gm.make(b, sel, 'trousers', RES // 2, loose=.026, frames=40, pin=lambda X: ss(hipy + .06, hipy + .12, X[:, 1]), relax=14, stiff=5.)
M = g['map']; gP, gL = M['P'], M['L']; f1 = fbm(gP, 9, 4, 200); f2 = fbm(gP, 70, 3, 210); wv = vnoise(gL, [900, 260, 900], 5) * .5 + vnoise(gL, [260, 900, 260], 6) * .5
gc = mix(rgb(58, 54, 46), rgb(86, 80, 66), f1) * (.8 + .35 * wv[..., None]); gh = wv * .0004 + f2 * .0006
seam_ = np.exp(-(np.abs(np.abs(gP[..., 2] - .0)) / .004) ** 2) * (np.abs(M['N'][..., 0]) > .7); gc = mix(gc, rgb(34, 30, 26), seam_ * .6); gh = gh + seam_ * .0012
low = ss(hipy - .1, hipy - .75, gP[..., 1]); soak = ss(.42, .6, fbm(gP, [13, 5, 13], 5, 220) * .8 + low * .22 + .06); gk = mix(rgb(24, 4, 3), rgb(74, 8, 6), ss(.45, .7, fbm(gP, 12, 3, 230))); gc = mix(gc, gk, soak * .92); gr = .86 - soak * .42 * ss(.35, .7, fbm(gP, 16, 3, 240)); mud = ss(.5, .75, fbm(gP, 15, 4, 250)) * low; gc = mix(gc, rgb(40, 32, 24), mud * .6)
kx = np.abs(np.abs(gP[..., 0]) - abs(h.joint('lowerleg01.L')[0])); worn = np.exp(-(np.linalg.norm(np.stack([kx, gP[..., 1] - h.joint('lowerleg01.L')[1]], -1), axis=-1) / .07) ** 2); gc = mix(gc, rgb(112, 104, 88), worn * .4 * (1 - soak))
hem = h.joint('foot.L')[1] + .1; rag = hem + .02 + fbm(gP, [22, 5, 22], 3, 260) * .12; ga = np.where(gP[..., 1] < rag, 0., 1.); hole2 = ss(.735, .74, fbm(gP, 9, 4, 270)); ga = ga * (hole2 < .5); fray = np.exp(-np.clip(gP[..., 1] - rag, 0, 1) / .012); gc = gc * (1 - .5 * fray)[..., None]
gA, gN, gO, _ = gm.finish_cloth(g, gc, gh, gr); gA = np.concatenate([gA, fill(ga, M['mask'])[..., None]], -1); save(n + 't_c.webp', gA, 86); save(n + 't_n.webp', gN, 88); save(n + 't_o.webp', gO, 80); ge = gm.arrays(g, b); gi, gw = weights4(ge['W'])
rt = np.random.default_rng(3); TV, TT, TU2, TW = [], [], [], []; upper = b.B[3][:3, 3]; fb = bt[hd]; ftree = cKDTree(V[fb][:, :2]); fz = V[fb][:, 2]
def zf(x, y): i = ftree.query([x, y], k=14)[1]; return np.sort(fz[i])[-5:].mean() - .0125 # just inside the skin of the face, wherever that is
ivory = h.T[np.unique(b.tuv[b.part == 3])]
for up_ in (1, 0):
    for k in range(17):
        x = (k - 8) / 8 * .088 + rt.uniform(-.003, .003); ln = rt.uniform(.018, .044) * (1 - .35 * abs(x) / .09); rr = rt.uniform(.0042, .0068); y = lipY + max(abs(x) - .03, 0) * .36 + (.019 if up_ else -.021); z = zf(x, y); d = -1 if up_ else 1; lean = rt.uniform(-.25, .25); n0 = len(TV); sg = 7
        for ring, (f_, w2) in enumerate(((0, 1.), (.45, .86), (.8, .45), (1., .06))):
            for q in range(sg): a = q / sg * 2 * np.pi; TV.append([x + np.cos(a) * rr * w2 + lean * f_ * ln, y + d * f_ * ln, z + np.sin(a) * rr * w2 * .8 - f_ * f_ * ln * .12]); TU2.append(ivory[(k * 37 + ring * 5 + q) % len(ivory)]); TW.append(3 if up_ else 4)
        for ring in range(3):
            for q in range(sg):
                A0, B0, C0, D0 = n0 + ring * sg + q, n0 + ring * sg + (q + 1) % sg, n0 + (ring + 1) * sg + q, n0 + (ring + 1) * sg + (q + 1) % sg; TT += ([[A0, C0, B0], [B0, C0, D0]] if d < 0 else [[A0, B0, C0], [B0, D0, C0]])
TV, TT, TU2 = np.array(TV), np.array(TT), np.array(TU2); tw4 = np.zeros((len(TV), len(mh.JOINTS))); tw4[np.arange(len(TV)), TW] = 1
fg = dict(V=TV, N=vnormals(TV, TT), uv=TU2, W=tw4, tri=TT)
e = b.export(tri_keep=~np.isin(b.part, (3, 4))); src = e['src']; e = dict(V=np.vstack([e['V'], TV]), N=np.vstack([e['N'], fg['N']]), uv=np.vstack([e['uv'], TU2]), W=np.vstack([e['W'], tw4]), tri=np.vstack([e['tri'], TT + len(e['V'])])); ji, jw = weights4(e['W'])
fist = np.zeros_like(V)
for S_ in 'LR': d_ = mh.curl(h, S_) - V; fist += d_
fd = np.zeros((len(e['V']), 3)); fd[:len(src)] = fist[src]
glb.write(n + '.glb', {'foreman': {'_FIST': fd, 'POSITION': e['V'], 'NORMAL': e['N'], 'TEXCOORD_0': np.stack([e['uv'][:, 0], 1 - e['uv'][:, 1]], 1), 'JOINTS_0': ji, 'WEIGHTS_0': jw, 'index': e['tri']},
  'trousers': {'POSITION': ge['V'], 'NORMAL': ge['N'], 'TEXCOORD_0': np.stack([ge['uv'][:, 0], 1 - ge['uv'][:, 1]], 1), 'JOINTS_0': gi, 'WEIGHTS_0': gw, 'index': ge['tri']}}, extras={'eyes': [((V[np.unique(b.tri[b.part == k])].mean(0) + [0, 0, .0125]) - b.B[3][:3, 3]).round(4).tolist() for k in (2, 1)], 'joints': mh.JOINTS, 'bind': [m.T.ravel().round(6).tolist() for m in b.B]})
print('tris', len(e['tri']), len(ge['tri']), 'verts', len(e['V']), 'height', V[bt, 1].max() - V[bt, 1].min())
if proof:
    bpy_ = __import__('bpy'); bpy_.data.objects.remove(ob); ob = bl.add('him2', e['V'], e['tri'], e['uv'], e['tri']); ob.data.materials.append(bl.image_mat('m', n + '_c.webp', n + '_n.webp', n + '_o.webp', sss=.1, alpha=True))
    to = bl.add('tr', g['V'], g['T'], h.T, g['TU'], mat=bl.image_mat('t', n + 't_c.webp', n + 't_n.webp', n + 't_o.webp', alpha=True))
    top = V[bt, 1].max(); hz = hc[1] + .06; mid = (V[bt, 1].max() + V[bt, 1].min()) / 2
    f = bl.studio((0, 0, mid), ((1.9, -4.9, mid + .1),), '/tmp/fa.png', (640, 900), 50, 24, key=230, rim=160) + bl.studio((0, -hc[2] - .02, hz), ((.28, -.95, hz + .03),), '/tmp/fb.png', (900, 900), 60, 32, key=150, rim=90)
    bl.sheet([f[0]], '/tmp/f0.jpg'); bl.sheet([f[1]], '/tmp/f1.jpg')

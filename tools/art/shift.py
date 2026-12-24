"""The shift: the dead who still work here. The worker's body with what's left of a face. Run: python shift.py <outdir> [--proof] [--fast]"""
import sys, numpy as np, mh, bl, glb
from body import *
out = sys.argv[1]; proof = '--proof' in sys.argv; RES = 1024 if '--fast' in sys.argv else 2048; J = mh.JOINTS; U = 'expression/units/caucasian/'
h = mh.Human({U + 'eye-left-opened-up': .9, U + 'eye-right-opened-up': .75, U + 'mouth-open': .85, U + 'mouth-retraction': .5, U + 'mouth-upward-retraction': .35, U + 'neck-platysma': .6, U + 'eyebrows-left-inner-up': .5, U + 'eyebrows-right-down': .5, 'head/head-fat-decr': .9, 'cheek/LR-cheek-volume-decr': .9, 'cheek/LR-cheek-bones-incr': .5, 'nose/nose-hump-incr': .3, 'chin/chin-width-incr': .2},
             macro=(('old', .75), ('young', .25)), blend=[('average', 'average', .6), ('max', 'average', .4)]); mh.fit(h, mh.RIG_MAN)
b = Body(h, mh.RIG_MAN, RES).maps(); V, P, N, L = b.V, b.P, b.Nm, b.L; jt = h.joint; rootY = b.B[0][1, 3]; neckY = b.B[2][1, 3]; hc = jt('head'); hand = b.w('handL', 'handR'); face = b.w('head', 'jaw'); sk = b.pm == 0
c, ht, r = skin(b, s=77, old=1.1); n1 = fbm(P, 30, 4, 80); n2 = fbm(P, 9, 4, 81); mc, mh_, mr = muscle(P, L, 9)
g = c.mean(-1, keepdims=True); c = np.where(sk[..., None], mix(c, g * np.array([.93, .97, .95]), .62) * .82, c) # weeks dead: the red gone out of it, grey-green coming
c = mix(c, rgb(74, 80, 62), ss(.5, .75, n2) * .45 * sk); c = mix(c, rgb(66, 44, 66), ss(.56, .72, fbm(P, 11, 4, 84)) * .6 * sk)
eyes = [V[np.unique(b.tri[b.part == k])].mean(0) for k in (1, 2)]; eyeY = eyes[0][1]; mth = V[np.unique(b.tri[np.isin(b.part, (3, 4))])].mean(0)
# black veins, crawling out from the eyes, the mouth, up the neck
dE = np.min([np.linalg.norm((P - e) * [1, 1, .8], axis=-1) for e in eyes], 0); dM = np.linalg.norm((P - mth) * [.8, 1, .8], axis=-1); near = np.maximum.reduce([ss(.085, .018, dE), ss(.10, .03, dM), ss(neckY + .11, neckY - .02, P[..., 1]) * ss(neckY - .16, neckY - .03, P[..., 1]) * (face + b.w('neck') > .3) * .9, hand])
q = P + (np.stack([vnoise(P, 26, 50 + k) for k in range(3)], -1) - .5) * .035; v = np.maximum(ss(.90, .985, ridge(q, 24, 55)), ss(.91, .99, ridge(q + 3, 48, 57)) * .8) * near * sk; c = mix(c, rgb(16, 13, 22), np.clip(v, 0, 1) * .85); ht = ht + v * .0009
# hair in patches, fallen out
line = eyeY + .056 + (n1 - .5) * .03 - np.clip((.05 - (P[..., 2] - hc[2])) * 1.1, 0, .085); hs = vnoise(P, [1500, 500, 1500], 41) * .5 + vnoise(P, [800, 300, 800], 42) * .5; sc = ss(0, .012, P[..., 1] - line) * (face > .5) * sk * ss(.42, .54, fbm(P, 16, 4, 88)); c = mix(c, mix(rgb(16, 13, 11), rgb(44, 36, 30), hs), np.clip(sc * (.5 + .5 * hs), 0, .92)); ht = ht + sc * hs * .001
# the sockets: sunk, black, wet at the rims
for e in eyes:
    d = P - e; k = np.exp(-(np.linalg.norm(d * [.85, 1.0, .7], axis=-1) / .0225) ** 2) * sk; k3 = np.exp(-(np.linalg.norm(d * [.8, 1.15, .7], axis=-1) / .034) ** 2) * sk; c = mix(c, rgb(34, 18, 26), np.clip(k3 * .8, 0, 1)); c = mix(c, rgb(9, 5, 7), np.clip(k * 1.35 - .12, 0, 1)); r = r * (1 - k * .6)
    for q_ in range(5): # and what has run out of them
        o = e + [(q_ - 2) * .006, -.012, .02]; dd = P - o; wv = (vnoise(P, [0, 60, 0], 70 + q_) - .5) * .012; s_ = np.exp(-((dd[..., 0] + wv) / (.0016 + .0008 * (q_ % 3))) ** 2) * ss(.002, -.004, dd[..., 1]) * ss(-.03 - .018 * q_, -.01, dd[..., 1]) * (dd[..., 2] > -.03) * sk; c = mix(c, rgb(14, 6, 7), s_ * .9); r = r * (1 - s_) + .25 * s_
# the skin gone from round the mouth and off one cheek, back to the muscle; an ear; the scalp split
w = fbm(P, 34, 4, 120) - .5; tear = lambda o, R, sq=(1, 1, 1): R - np.linalg.norm((P - o) * sq, axis=-1) + w * R * .9
T = np.maximum.reduce([tear(mth + [0, -.002, .02], .027, (.72, 1.15, .8)), tear(mth + [.043, .006, -.006], .026, (.9, 1, .5)), tear(hc + [.055, .135, .03], .024, (1, 1, 1.6)), tear(jt('head') + [-.075, .03, .0], .02)]) * 1.
T = np.where(sk & (face > .4), T, -1); T = np.maximum(T, np.where(sk & (hand > .5), (fbm(P, 26, 4, 130) - .60) * .05, -1)); raw = ss(-.0004, .0012, T); lip = np.exp(-(T / .0018) ** 2) * sk
old = mix(mc * .5, rgb(24, 7, 8), ss(.4, .7, n1) * .6); c = mix(c, old, raw); ht = np.where(raw > .5, mh_ - .0022, ht) + lip * .0013; c = mix(c, rgb(52, 26, 24), lip * (1 - raw) * .8); r = r * (1 - raw) + (.2 + .2 * n1) * raw
# down the chin, the neck, the front of him: black, dried, and some of it isn't
dn = ss(.034, .012, np.abs(P[..., 0] - mth[0] + (vnoise(P, [0, 30, 0], 91) - .5) * .02) - ss(mth[1], neckY - .1, P[..., 1]) * .012) * ss(mth[1] + .01, mth[1] - .012, P[..., 1]) * (N[..., 2] > -.15) * ss(rootY + .12, neckY - .08, P[..., 1]); dn = np.clip(dn * ss(.30, .52, fbm(P, [60, 12, 60], 4, 93)) * 1.2, 0, 1) * sk; hb = ss(.5, .6, fbm(P, [22, 9, 22], 4, 107)) * (hand + b.w('elL', 'elR') * .5) * sk; bd = np.clip(np.maximum(dn, hb), 0, 1); fr = fbm(P, 30, 3, 140)
c = mix(c, mix(rgb(16, 4, 4), rgb(74, 8, 7), ss(.45, .7, fr)), bd * .93); r = r * (1 - bd) + (.18 + .45 * fr) * bd; ht = ht + bd * .0006
c = mix(c, rgb(30, 26, 22), ss(.5, .8, fbm(P, 26, 4, 150)) * (.35 + hand * .3) * sk)
eyes_teeth(b, c, ht, r, cloud=1., iris=(168, 172, 166), blood=1., tooth=(120, 92, 54))
for k in (1, 2): m = b.pm == k; c[m] = mix(c[m], rgb(178, 178, 166), .35) # blind: clouded right over
m = b.pm == 5; c[m] = c[m] * .3
hole = slash(P, rootY + .03, neckY - .045); up = b.w('elL', 'elR', 'handL', 'handR'); alpha = np.where(sk & (hole < 0) & (face < .3) & (up < .1), 0., 1.); n = f'{out}/shift'
bl.reset(); ob = bl.add('him', V, b.tri, h.T, b.tuv); ao = ndi.zoom(bl.bake_ao([], ob, 1024, 16, .2), RES / 1024, order=1); A, Nn, O = finish(b, c * (1 - .4 * (1 - ao) * sk)[..., None], ht, r, ao)
save(n + '_c.webp', np.concatenate([A, alpha[..., None]], -1), 86); save(n + '_n.webp', Nn, 88); save(n + '_o.webp', O, 78)
tb = b.tri; ank = jt('foot.L')[1] + .055; vis = b.W[:, [J.index(q) for q in ('head', 'jaw', 'neck', 'handL', 'handR')]].sum(1)[tb].mean(1) > .3; vis |= b.part > 0; front = (V[tb][..., 2].mean(1) > -.02) & (b.W[:, [J.index('torso'), J.index('root')]].sum(1)[tb].mean(1) > .5) & (V[tb][..., 1].mean(1) > rootY - .02)
mk = lambda s_, k: attrs(lighten(V, tb[s_], (h.T, b.tuv[s_]), b.W, k, b.N))
glb.write(n + '.glb', {'seen': mk(vis, .66), 'open': mk(vis | front, .64), 'seen_lo': mk(vis, .13), 'open_lo': mk(vis | front, .13)}, extras={'joints': J, 'bind': [m.T.ravel().round(6).tolist() for m in b.B]}); print('ok', len(tb))
if proof:
    ob.data.materials.clear(); ob.data.materials.append(bl.image_mat('m', n + '_c.webp', n + '_n.webp', n + '_o.webp', sss=.05, alpha=True)); f = bl.studio((0, -hc[2] - .02, hc[1] + .02), ((.26, -.72, hc[1] + .05), (-.45, -.55, hc[1] + .02)), '/tmp/sh.png', (700, 760), 60, 20, key=80, rim=50); bl.sheet(f, '/tmp/sh.jpg', 2)

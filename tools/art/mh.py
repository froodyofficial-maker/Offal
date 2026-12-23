"""MakeHuman's CC0 base human, morphed and fitted to the game's joints.

The mesh (base.obj), its 1280 morph targets, skeleton and weights were made by the MakeHuman team and released as CC0
(LICENSE.ASSETS.md in github.com/makehumancommunity/makehuman). Point MH at a checkout of that repository.
Units: metres, +Y up, facing +Z. The mesh stays in MakeHuman's own A-pose; the game's joints are bound to it there
(bind()), so the shoulders and elbows deform the way the weights were painted for.
"""
import json, os, re
import numpy as np

MH = os.environ.get('MH', '/tmp/claude-0/-home-user/ab8cbf36-cae7-5f4c-ab77-2e7509cebb85/scratchpad/src3p/makehuman/makehuman/data')


def load_base():
    V, T, F, FT, G, cur = [], [], [], [], [], None
    for l in open(MH + '/3dobjs/base.obj'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '): T.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '): cur = l.split()[1]
        elif l.startswith('f '):
            p = [q.split('/') for q in l.split()[1:]]
            F.append([int(q[0]) - 1 for q in p]); FT.append([int(q[1]) - 1 if len(q) > 1 and q[1] else 0 for q in p]); G.append(cur)
    return np.array(V), np.array(T), F, FT, np.array(G)


_t = {}
def target(name):
    if name not in _t:
        ix, d = [], []
        for l in open(f'{MH}/targets/{name}.target'):
            if l[0] in '#\n': continue
            a = l.split(); ix.append(int(a[0])); d.append([float(x) for x in a[1:4]])
        _t[name] = (np.array(ix, int), np.array(d).reshape(-1, 3))
    return _t[name]


class Human:
    """targets: {name: weight}. A male adult is mixed from the macro targets, then the detail targets are added."""
    def __init__(self, targets, macro=(('old', .5), ('young', .5)), muscle='average', weight='average', blend=None):
        V, self.T, self.F, self.FT, self.G = load_base()
        def add(n, w):
            i, d = target(n); V[i] += d * w
        for age, w in macro:
            add(f'macrodetails/caucasian-male-{age}', w)
            for (mu, we, k) in (blend or [(muscle, weight, 1.0)]): add(f'macrodetails/universal-male-{age}-{mu}muscle-{we}weight', w * k)
        for n, w in targets.items():
            for m in ([n.replace('LR-', 'l-'), n.replace('LR-', 'r-')] if 'LR-' in n else [n]): add(m, w)
        self.V = V * 0.1
        sk = json.load(open(MH + '/rigs/default.mhskel')); self.bones = sk['bones']; self.jv = sk['joints']
        ww = json.load(open(MH + '/rigs/default_weights.mhw'))['weights']
        self.W = {k: np.array(v) for k, v in ww.items()}

    def joint(self, bone, end='head'): return self.V[self.jv[self.bones[bone][end]]].mean(0)

    def weight(self, pred):
        w = np.zeros(len(self.V)); tot = np.zeros(len(self.V))
        for b, a in self.W.items():
            if not len(a): continue
            i = a[:, 0].astype(int); tot[i] += a[:, 1]
            if pred(b): w[i] += a[:, 1]
        return w / np.maximum(tot, 1e-6)

    def scale(self, k): self.V = self.V * k

    def stretch(self, a, b, L, w):
        """lengthen the segment between points a and b to L; w: how much each vertex belongs to it or lies beyond it"""
        d = b - a; l = np.linalg.norm(d); d = d / l
        t = np.clip(((self.V - a) @ d) / l, 0, 1)
        self.V = self.V + (t * w * (L - l))[:, None] * d


# which MakeHuman bones follow which of the game's joints
def group_of(b):
    s = b[-1] if b[-2:-1] == '.' else ''
    n = b[:-2] if s else b
    if re.match(r'(wrist|metacarpal|finger)', n): return 'hand' + s
    if n.startswith('lowerarm'): return 'el' + s
    if n.startswith('upperarm'): return 'sh' + s
    if n.startswith('shoulder01'): return 'shT' + s   # the deltoid: half chest, half arm
    if n.startswith('clavicle') or n.startswith('breast') or n in ('spine01', 'spine02', 'spine03'): return 'torso'
    if n == 'spine04': return 'waist'
    if n in ('spine05', 'root') or n.startswith('pelvis'): return 'root'
    if n.startswith('upperleg'): return 'hip' + s
    if n.startswith('lowerleg'): return 'knee' + s
    if n.startswith('foot') or n.startswith('toe'): return 'foot' + s
    if n in ('neck01',): return 'neckT'
    if n.startswith('neck'): return 'neck'
    if n == 'jaw' or n.startswith('tongue') or n in ('oris06', 'oris05') or n.startswith('oris06') or n.startswith('oris07'): return 'jaw'
    if n in ('special03',) or n.startswith('levator06'): return 'jawT'
    return 'head'


# joint order in the files: the game hands its own groups over in this order (bodies.js)
JOINTS = ['root', 'torso', 'neck', 'head', 'jaw', 'shR', 'elR', 'handR', 'shL', 'elL', 'handL', 'hipR', 'kneeR', 'hipL', 'kneeL']
SPLIT = {'waist': {'root': .5, 'torso': .5}, 'neckT': {'torso': .5, 'neck': .5}, 'jawT': {'head': .5, 'jaw': .5},
         'shTL': {'torso': .5, 'shL': .5}, 'shTR': {'torso': .5, 'shR': .5}, 'footL': {'kneeL': 1}, 'footR': {'kneeR': 1}}


def game_weights(h):
    W = np.zeros((len(h.V), len(JOINTS)))
    for b, a in h.W.items():
        if not len(a): continue
        g = group_of(b)
        for j, k in SPLIT.get(g, {g: 1}).items(): np.add.at(W[:, JOINTS.index(j)], a[:, 0].astype(int), a[:, 1] * k)
    s = W.sum(1, keepdims=True)
    W[s[:, 0] < 1e-6, 0] = 1
    return W / np.maximum(W.sum(1, keepdims=True), 1e-6)


def fit(h, rig):
    """scale and stretch the human so its joints are as far apart as the game's (rig: see RIG_*)"""
    neck = h.joint('neck01'); hip = (h.joint('upperleg01.L') + h.joint('upperleg01.R')) / 2
    h.scale(rig['trunk'] / np.linalg.norm(neck - hip))
    for S in 'LR':
        arm = h.weight(lambda b: re.match(r'(upperarm|lowerarm|wrist|metacarpal|finger)', b) and b.endswith(S))
        fore = h.weight(lambda b: re.match(r'(lowerarm|wrist|metacarpal|finger)', b) and b.endswith(S))
        leg = h.weight(lambda b: re.match(r'(upperleg|lowerleg|foot|toe)', b) and b.endswith(S))
        calf = h.weight(lambda b: re.match(r'(lowerleg|foot|toe)', b) and b.endswith(S))
        # the helper geometry (eyes, teeth, joint markers) carries no weights of its own: the joint cubes move with their limb
        for w, bs in ((arm, 'upperarm01 upperarm02 lowerarm01 lowerarm02 wrist'), (fore, 'lowerarm01 lowerarm02 wrist'), (leg, 'upperleg01 upperleg02 lowerleg01 lowerleg02 foot'), (calf, 'lowerleg01 lowerleg02 foot')):
            for b in bs.split():
                for e in ('head', 'tail'):
                    for v in h.jv[h.bones[f'{b}.{S}'][e]]: w[v] = 1
        fingers = [b for b in h.bones if re.match(r'(finger|metacarpal|toe)', b) and b.endswith(S)]
        for b in fingers:
            for e in ('head', 'tail'):
                for v in h.jv[h.bones[b][e]]: (calf if b.startswith('toe') else fore)[v] = 1; (leg if b.startswith('toe') else arm)[v] = 1
        h.stretch(h.joint(f'upperarm01.{S}'), h.joint(f'lowerarm01.{S}'), rig['uarm'], arm)
        h.stretch(h.joint(f'lowerarm01.{S}'), h.joint(f'wrist.{S}'), rig['farm'], fore)
        h.stretch(h.joint(f'upperleg01.{S}'), h.joint(f'lowerleg01.{S}'), rig['thigh'], leg)
        h.stretch(h.joint(f'lowerleg01.{S}'), h.joint(f'foot.{S}'), rig['calf'], calf)


def quat_from(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); w = 1 + a @ b; v = np.cross(a, b); q = np.array([*v, w]); return q / np.linalg.norm(q)

def mat(q, p):
    x, y, z, w = q
    m = np.eye(4); m[:3, :3] = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]; m[:3, 3] = p
    return m


def bind(h, rig):
    """the world matrix of each of the game's joints in the pose the mesh is modelled in (A-pose), by JOINTS order"""
    j = h.joint; hip = (j('upperleg01.L') + j('upperleg01.R')) / 2; I = np.array([0, 0, 0, 1.]); down = np.array([0, -1., 0])
    rootp = hip - np.array([0, rig['hipY'], 0]); rootp[0] = 0
    neck = j('neck01'); neck[0] = 0
    head = j('head'); head[0] = 0
    M = {'root': mat(I, rootp), 'torso': mat(I, rootp + [0, rig['torsoY'], 0]), 'neck': mat(I, neck), 'head': mat(I, head), 'jaw': mat(I, j('jaw') * [0, 1, 1])}
    for S in 'LR':
        s, e, w = j(f'upperarm01.{S}'), j(f'lowerarm01.{S}'), j(f'wrist.{S}'); f = j(f'finger3-1.{S}')
        M['sh' + S] = mat(quat_from(down, e - s), s); M['el' + S] = mat(quat_from(down, w - e), e); M['hand' + S] = mat(quat_from(down, f - w), w)
        a, k, t = j(f'upperleg01.{S}'), j(f'lowerleg01.{S}'), j(f'foot.{S}')
        M['hip' + S] = mat(quat_from(down, k - a), a); M['knee' + S] = mat(quat_from(down, t - k), k)
    return np.array([M[n] for n in JOINTS])


RIG_MAN = dict(trunk=.61, uarm=.29, farm=.27, thigh=.42, calf=.40, hipY=-.04, torsoY=.07)
RIG_FOREMAN = dict(trunk=.86, uarm=.66, farm=.68, thigh=.62, calf=.57, hipY=0., torsoY=.05)

def tris(F):
    return np.array([t for f in F for t in ([f[:3]] if len(f) == 3 else [[f[0], f[1], f[2]], [f[0], f[2], f[3]]])])


def curl(h, S, amount=1.):
    """the vertices with this hand closed to a fist (round a handle); the finger joints turn towards the palm"""
    P = h.V.copy(); jp = lambda b, e='head': P[h.jv[h.bones[f'{b}.{S}'][e]]].mean(0); j2, j5, w = jp('finger2-1'), jp('finger5-1'), jp('wrist')
    ax = j5 - j2; ax /= np.linalg.norm(ax); f = jp('finger3-1') - w; n = np.cross(ax, f); mid = jp('finger3-3') - jp('finger3-1'); tip = jp('finger3-3', 'tail') - jp('finger3-3')
    bend = np.cross(mid, tip); ax = ax if ax @ bend > 0 else -ax # the way the relaxed fingers already bend
    for k, ang in ((2, (62, 88, 52)), (3, (68, 92, 54)), (4, (74, 92, 54)), (5, (80, 90, 52)), (1, (18, 34, 42))):
        for i in range(3):
            c = jp(f'finger{k}-{i + 1}'); d = jp(f'finger{k}-{i + 1}', 'tail') - c; d /= np.linalg.norm(d)
            a = np.cross(d, np.cross(ax, d)) if k > 1 else np.cross(d, jp('finger3-2') - c); a = a / np.linalg.norm(a)
            ws = h.weight(lambda b, k=k, i=i: any(b == f'finger{k}-{q + 1}.{S}' for q in range(i, 3)))
            for q in range(i, 3):
                for e in ('head', 'tail'):
                    if q == i and e == 'head': continue
                    ws[h.jv[h.bones[f'finger{k}-{q + 1}.{S}'][e]]] = 1
            t = np.radians(ang[i]) * amount * ws; m = ws > 0; r = P[m] - c; ct, st = np.cos(t[m])[:, None], np.sin(t[m])[:, None]; P[m] = c + r * ct + np.cross(a, r) * st + a * (r @ a)[:, None] * (1 - ct)
    return P

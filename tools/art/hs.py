"""Hard-surface modelling: parts with a finish, edges broken, wear and shut-in-ness worked out per vertex (hard.js reads them).
Everything in metres, y up, z towards you. m = Model('name'); m.box('ss', w, h, d, x, y, z); ... ; write(out, [models])"""
import numpy as np, bpy, bmesh, math
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
import glb
R = math.radians
def catmull(P, n=8):
    P = [np.array(p, float) for p in P]; Q = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False): a, b, c, d = Q[i - 1:i + 3]; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]
class Model:
    def __init__(s, name, floor=True): s.name = name; s.parts = []; s.floor = floor; s.gore = None; s.M = Matrix()
    # ---- parts: (finish, bmesh, bevel) ----
    def add(s, f, bm, b, x=0, y=0, z=0, rx=0, ry=0, rz=0):
        bmesh.ops.transform(bm, matrix=s.M @ Matrix.Translation((x, y, z)) @ Euler((R(rx), R(ry), R(rz)), 'YXZ').to_matrix().to_4x4(), verts=bm.verts); p = [f, bm, b]; s.parts.append(p); return p
    def box(s, f, w, h, d, x=0, y=0, z=0, b=.006, taper=None, **r):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, h, d), verts=bm.verts)
        if taper:
            for v in bm.verts:
                if v.co.y > 0: v.co.x *= taper[0]; v.co.z *= taper[1]
        return s.add(f, bm, b, x, y, z, **r)
    def cyl(s, f, r, h, x=0, y=0, z=0, axis='y', r2=None, n=24, b=.003, **k):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h); bmesh.ops.rotate(bm, matrix=Euler((R(-90), 0, 0)).to_matrix(), verts=bm.verts)
        if axis == 'x': bmesh.ops.rotate(bm, matrix=Euler((0, 0, R(-90))).to_matrix(), verts=bm.verts)
        if axis == 'z': bmesh.ops.rotate(bm, matrix=Euler((R(90), 0, 0)).to_matrix(), verts=bm.verts)
        return s.add(f, bm, b, x, y, z, **k)
    def poly(s, f, pts, d, x=0, y=0, z=0, b=.004, **r): # an outline in x,y pushed out along z
        bm = bmesh.new(); vs = [bm.verts.new((px, py, -d / 2)) for px, py in pts]; fc = bm.faces.new(vs); e = bmesh.ops.extrude_face_region(bm, geom=[fc]); bmesh.ops.translate(bm, vec=(0, 0, d), verts=[v for v in e['geom'] if isinstance(v, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return s.add(f, bm, b, x, y, z, **r)
    def lathe(s, f, prof, x=0, y=0, z=0, axis='y', n=32, b=0, **k): # (r, y) from one end to the other; closed profile if it comes back to where it began
        bm = bmesh.new(); rows = []
        for r, h in prof: rows.append([bm.verts.new((0, h, 0))] if r < 1e-5 else [bm.verts.new((r * math.sin(a), h, r * math.cos(a))) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
        for A, B in zip(rows, rows[1:]):
            for i in range(n):
                q = [A[i % len(A)], A[(i + 1) % n % len(A)], B[(i + 1) % n % len(B)], B[i % len(B)]]; q = list(dict.fromkeys(q))
                if len(q) > 2: bm.faces.new(q)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if axis == 'x': bmesh.ops.rotate(bm, matrix=Euler((0, 0, R(-90))).to_matrix(), verts=bm.verts)
        if axis == 'z': bmesh.ops.rotate(bm, matrix=Euler((R(90), 0, 0)).to_matrix(), verts=bm.verts)
        return s.add(f, bm, b, x, y, z, **k)
    def tube(s, f, pts, r, n=10, smooth=6, wall=0, **k):
        P = catmull(pts, smooth) if smooth and len(pts) > 2 else [np.array(p, float) for p in pts]; bm = bmesh.new(); rows = []; T = [P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)] for i in range(len(P))]; T = [t / max(np.linalg.norm(t), 1e-9) for t in T]; u = np.cross(T[0], [0, 1, 0]); u = np.cross(T[0], [1, 0, 0]) if np.linalg.norm(u) < .1 else u; u /= np.linalg.norm(u)
        for p, t in zip(P, T): u = u - t * (u @ t); u /= np.linalg.norm(u); v = np.cross(t, u); rows.append([bm.verts.new(p + (u * math.cos(a) + v * math.sin(a)) * r) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)])
        for A, B in zip(rows, rows[1:]):
            for i in range(n): bm.faces.new((A[i], A[(i + 1) % n], B[(i + 1) % n], B[i]))
        bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return s.add(f, bm, 0, **k)
    def ring(s, f, Ra, r, x=0, y=0, z=0, axis='y', n=32, m=10, **k): a = np.linspace(0, 2 * math.pi, m + 1); return s.lathe(f, [(Ra + r * math.cos(t), r * math.sin(t)) for t in a], x, y, z, axis, n, **k)
    def bolts(s, f, P, axis='z', r=.011, h=.009):
        for p in P: s.cyl(f, r, h, *p, axis=axis, n=6, b=.0015); s.cyl(f, r * 1.5, h * .35, *p, axis=axis, n=14, b=0)
    def cut(s, p, *cutters): # take the later parts out of an earlier one
        for c in cutters:
            s.parts.remove(c); A, B = [s._ob(q[1]) for q in (p, c)]; mod = A.modifiers.new('b', 'BOOLEAN'); mod.object = B; mod.solver = 'EXACT'; mod.operation = 'DIFFERENCE'; bm = bmesh.new(); bm.from_object(A, bpy.context.evaluated_depsgraph_get()); p[1].free(); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges); p[1] = bm
            for o in (A, B): bpy.data.objects.remove(o)
        return p
    def _ob(s, bm): me = bpy.data.meshes.new('t'); bm.to_mesh(me); o = bpy.data.objects.new('t', me); bpy.context.collection.objects.link(o); bpy.context.view_layer.update(); return o
    def at(s, x=0, y=0, z=0, ry=0): s.M = Matrix.Translation((x, y, z)) @ Euler((0, R(ry), 0)).to_matrix().to_4x4(); return s
    # ---- finishing ----
    def build(s, rays=36, reach=.45, lo=False):
        if lo: # from across the room: no broken edges, no bolts, round things with fewer sides
            keep = []
            for f, bm, b in s.parts:
                P = np.array([v.co for v in bm.verts]); d = np.sort(P.max(0) - P.min(0))
                if d[2] < .05 or (d[1] < .022 and d[2] < .3): bm.free(); continue
                if len(bm.faces) > 40: o = s._ob(bm); mod = o.modifiers.new('d', 'DECIMATE'); mod.ratio = max(.12, min(.6, 60 / len(bm.faces))); n = bmesh.new(); bpy.context.view_layer.update(); n.from_object(o, bpy.context.evaluated_depsgraph_get()); bpy.data.objects.remove(o); bm.free(); bm = n
                keep.append([f, bm, 0])
            s.parts = keep; rays = 14
        by = {}
        for f, bm, b in s.parts:
            E = bm.verts.layers.float.new('e'); bm.normal_update(); sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > R(28)]; new = set()
            if b and sharp:
                size = min(v for v in (max(q.co[i] for q in bm.verts) - min(q.co[i] for q in bm.verts) for i in range(3))); b = min(b, size * .22)
                r = bmesh.ops.bevel(bm, geom=sharp, offset=b, offset_type='OFFSET', segments=2 if size > .07 else 1, profile=.5, affect='EDGES', clamp_overlap=True); new = set(r['faces'])
                for v in bm.verts:
                    k = [q in new for q in v.link_faces]; v[E] = 1. if k and all(k) else (.72 if size > .07 else .9) if any(k) else 0.
                big = [q for q in bm.faces if q not in new and len(q.verts) <= 40 and q.calc_area() > (.0035 if size > .03 else .009)]
                for q in big:
                    c = q.calc_center_median(); w = min((v.co - c).length for v in q.verts); L = [e.calc_length() for e in q.edges]; t = min(.03, w * .3, (min(L) if len(L) <= 6 else w) * .3)
                    if t < .003: continue
                    before = set(q.verts); bmesh.ops.inset_individual(bm, faces=[q], thickness=t, use_even_offset=True)
                    for v in q.verts:
                        if v not in before: v[E] = 0.
            elif sharp:
                bmesh.ops.split_edges(bm, edges=sharp)
            # long plain faces get enough points for the shade in the corners to land on
            for _ in range(0 if lo else 2):
                lg = [e for e in bm.edges if e.calc_length() > .6 and all(len(q.verts) <= 4 for q in e.link_faces)]
                if lg and len(bm.verts) < 1500: bmesh.ops.subdivide_edges(bm, edges=lg, cuts=1, use_grid_fill=True)
            bmesh.ops.triangulate(bm, faces=bm.faces, quad_method='BEAUTY'); bm.normal_update(); bm.verts.ensure_lookup_table(); bm.verts.index_update()
            V = np.array([v.co for v in bm.verts]); T = np.array([[v.index for v in q.verts] for q in bm.faces]); e = np.array([v[E] for v in bm.verts]) if not lo else np.full(len(bm.verts), .22); fn = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
            for i in range(3): np.add.at(N, T[:, i], fn)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12); g = by.setdefault(f, [[], [], [], [], 0]); g[0].append(V); g[1].append(N); g[2].append(e); g[3].append(T + g[4]); g[4] += len(V); bm.free()
        allV = []; allT = []; o = 0
        for g in by.values(): v = np.concatenate(g[0]); allV.append(v); allT.append(np.concatenate(g[3]) + o); o += len(v)
        allV = np.concatenate(allV); allT = np.concatenate(allT)
        if s.floor: q = len(allV); allV = np.concatenate([allV, [[-9, 0, -9], [9, 0, -9], [9, 0, 9], [-9, 0, 9]]]); allT = np.concatenate([allT, [[q, q + 1, q + 2], [q, q + 2, q + 3]]])
        tree = BVHTree.FromPolygons(allV.tolist(), allT.tolist()); rng = np.random.default_rng(1); u = rng.random((rays, 2)); r = np.sqrt((np.arange(rays) + .5) / rays); a = np.arange(rays) * 2.39996; D = np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - r * r)], 1); out = {}
        for f, g in by.items():
            V, N, e = [np.concatenate(g[i]) for i in range(3)]; key = np.round(np.concatenate([V, N * .5], 1) * 400); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); sh = np.zeros(len(first))
            for k, i in enumerate(first):
                n = N[i]; t = np.cross(n, [0, 1, 0] if abs(n[1]) < .9 else [1, 0, 0]); t /= np.linalg.norm(t) + 1e-12; bt = np.cross(n, t); p = Vector(V[i] + n * .004); h = 0.
                for d in D:
                    q = tree.ray_cast(p, Vector(t * d[0] + bt * d[1] + n * d[2]), reach)[3]
                    if q is not None: h += 1 - q / reach * .8
                sh[k] = h / rays
            shut = np.clip(sh[inv.ravel()] * 1.15, 0, 1); gore = np.zeros(len(V)) if s.gore is None else np.clip(s.gore(V), 0, 1); T = np.concatenate(g[3])
            out[f] = {'POSITION': V.astype(np.float32), 'NORMAL': N.astype(np.float32), 'TEXCOORD_0': np.zeros((len(V), 2), np.float32), 'COLOR_0': np.stack([e, shut, gore], 1).astype(np.float32), 'index': T}
        return out
def write(path, models, info=None):
    M = {}; tot = 0
    for m in models:
        for lo in (False, True):
            if lo: m = m.again()
            q = m.build(lo=lo)
            for f, g in q.items(): M[f'{m.name}{"_lo" if lo else ""}.{f}'] = g
            print(m.name, 'lo' if lo else 'hi', sum(len(g['index']) for g in q.values()))
    glb.write(path, M, extras=info or {}); print('total', tot)

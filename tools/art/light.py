"""The scans' light copies (offalr/assets/models/_light.glb), for across a room. python light.py <dir of full models> <out.glb>"""
import sys, os, numpy as np, bpy, bmesh, glb
D, O = sys.argv[1:3]
T = dict(potted_plant_02=1200, old_military_compressor=900, wheelchair_01=800, Lantern_01=400, old_bed_frame=500, cardboard_box_01=36, metal_tool_chest=260, wooden_military_crate=180, old_drill_press=600, power_box_01=120, tool_cart=450, hanging_industrial_lamp=260, caged_hanging_light=240, exterior_aircon_unit=250, metal_office_desk=250, barrel_stove=400, Rockingchair_01=600, SchoolChair_01=350, wooden_bookshelf_worn=280, wooden_ladder=260, wooden_bucket_01=220, worn_metal_rack=320, barrel_03=200, vintage_wooden_drawer_01=180, jug_01=180, ceramic_pot=180)
M = {}
for n, t in T.items():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{D}/{n}.glb', merge_vertices=True); obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']; tot = sum(len(o.data.polygons) for o in obs); s = 0
    # the parts in the order the game meets them: the file's own (one object per mesh, a part per material)
    import json, struct
    b = open(f'{D}/{n}.glb', 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L]); mats = [m.get('name') for m in j.get('materials', [])]; order = []
    def walk(i):
        nd = j['nodes'][i]
        if 'mesh' in nd: order.extend((nd.get('name'), p.get('material', 0)) for p in j['meshes'][nd['mesh']]['primitives'])
        for c in nd.get('children', []): walk(c)
    for r in j['scenes'][0]['nodes']: walk(r)
    got = {}
    for o in obs:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=.0004); bm.to_mesh(o.data); bm.free(); mod = o.modifiers.new('d', 'DECIMATE'); mod.ratio = min(1, t / tot); mod.use_collapse_triangulate = True
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles(); uv = me.uv_layers.active.data; W = np.array(o.matrix_world); V = np.array([v.co for v in me.vertices]) @ W[:3, :3].T + W[:3, 3]; V = np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1); N3 = np.linalg.inv(W[:3, :3]).T
        for lt in me.loop_triangles:
            k = me.materials[lt.material_index].name if len(me.materials) else ''
            q = got.setdefault((o.name, k), []); nr = [N3 @ np.array(x) for x in lt.split_normals]; q.append([(V[v], (lambda a: (a[0], a[2], -a[1]))(x / max(np.linalg.norm(x), 1e-9)), uv[l].uv[:]) for v, l, x in zip(lt.vertices, lt.loops, nr)])
    keys = list(got)
    for i, (nm, mi) in enumerate(order):
        k = next((k for k in keys if k[0] == nm and (not mats or k[1] == mats[mi])), None) or next((k for k in keys if not mats or k[1] == mats[mi]), keys[min(i, len(keys) - 1)]); F = got[k]; keys = [q for q in keys if q != k] or keys
        P = np.array([[c[0] for c in f] for f in F], np.float32).reshape(-1, 3); Nn = np.array([[c[1] for c in f] for f in F], np.float32).reshape(-1, 3); U = np.array([[c[2] for c in f] for f in F], np.float32).reshape(-1, 2); U[:, 1] = 1 - U[:, 1]
        key = np.round(np.concatenate([P * 2e4, Nn * 60, U * 4e3], 1)); _, a, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); M[f'{n}__{i}'] = {'POSITION': P[a], 'NORMAL': Nn[a], 'TEXCOORD_0': U[a], 'index': inv.reshape(-1, 3)}; s += len(F)
    print(n, tot, '->', s, len(order), 'parts')
glb.write(O, M)

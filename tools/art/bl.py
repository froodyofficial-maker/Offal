"""Blender (the bpy module) helpers: meshes in and out as arrays, Cycles on the CPU for bakes and proof renders."""
import bpy, numpy as np, os, math
from mathutils import Matrix, Vector

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.use_denoising = False; s.render.threads_mode = 'AUTO'; return s

# the files are +Y up; Blender is +Z up: x, -z, y
def to_bl(V): return np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
def from_bl(V): return np.stack([V[:, 0], V[:, 2], -V[:, 1]], 1)

def add(name, V, F, uv=None, fuv=None, mat=None, smooth=True, yup=True):
    me = bpy.data.meshes.new(name); me.from_pydata((to_bl(V) if yup else V).tolist(), [], [list(map(int, f)) for f in F])
    if uv is not None:
        l = me.uv_layers.new(name='uv'); l.data.foreach_set('uv', np.asarray(uv, np.float32)[np.concatenate([np.asarray(f) for f in fuv]).astype(int)].ravel())
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o

def get(o, evaluated=True):
    """triangulated arrays: positions, tris, loop uvs (t,3,2)"""
    ob = o.evaluated_get(bpy.context.evaluated_depsgraph_get()) if evaluated else o; me = ob.to_mesh(); me.calc_loop_triangles()
    V = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
    M = np.array(o.matrix_world); V = V @ M[:3, :3].T + M[:3, 3]
    T = np.zeros(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('vertices', T); L = np.zeros_like(T); me.loop_triangles.foreach_get('loops', L)
    uv = None
    if me.uv_layers: uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)[L].reshape(-1, 3, 2)
    ob.to_mesh_clear(); return from_bl(V), T.reshape(-1, 3), uv

def modify(o, kind, **k):
    m = o.modifiers.new(kind, kind)
    for a, v in k.items(): setattr(m, a, v)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier=m.name); return o

def image_mat(name, albedo=None, normal=None, orm=None, color=(.8, .8, .8), rough=.5, sss=0., nstr=1., emit=False, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree; b = n.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    def img(p, data):
        t = n.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p, check_existing=False); t.image.colorspace_settings.name = 'Non-Color' if data else 'sRGB'; return t
    if albedo:
        ai = img(albedo, False); n.links.new(ai.outputs[0], b.inputs['Base Color'])
        if alpha: n.links.new(ai.outputs[1], b.inputs['Alpha'])
    if normal: k = n.nodes.new('ShaderNodeNormalMap'); k.inputs[0].default_value = nstr; n.links.new(img(normal, True).outputs[0], k.inputs['Color']); n.links.new(k.outputs[0], b.inputs['Normal'])
    if orm: s = n.nodes.new('ShaderNodeSeparateColor'); n.links.new(img(orm, True).outputs[0], s.inputs[0]); n.links.new(s.outputs[1], b.inputs['Roughness']); n.links.new(s.outputs[2], b.inputs['Metallic'])
    if sss: b.inputs['Subsurface Weight'].default_value = sss; b.inputs['Subsurface Radius'].default_value = (.012, .004, .002); b.inputs['Subsurface Scale'].default_value = 1.
    return m

def bake_ao(objs, target, res, samples=24, dist=.25):
    """ambient occlusion of target (with everything in objs in the way) into its UVs"""
    s = bpy.context.scene; s.cycles.samples = samples; s.world = s.world or bpy.data.worlds.new('w'); s.world.light_settings.distance = dist
    im = bpy.data.images.new('ao', res, res, float_buffer=True); mats = []
    m = bpy.data.materials.new('aobake'); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = im; m.node_tree.nodes.active = t
    old = list(target.data.materials); target.data.materials.clear(); target.data.materials.append(m)
    bpy.ops.object.select_all(action='DESELECT'); target.select_set(True); bpy.context.view_layer.objects.active = target
    bpy.ops.object.bake(type='AO', margin=8)
    a = np.array(im.pixels[:], np.float32).reshape(res, res, 4)[::-1, :, 0]; bpy.data.images.remove(im); target.data.materials.clear()
    for x in old: target.data.materials.append(x)
    return a

def studio(target=(0, 0, 1), cams=((2.2, -2.6, 1.5),), out='/tmp/r.png', res=(700, 900), lens=50, samples=48, key=60, rim=50, amb=.06, key_at=None):
    s = bpy.context.scene; s.cycles.samples = samples; s.cycles.use_denoising = True; s.render.resolution_x, s.render.resolution_y = res; s.view_settings.view_transform = 'AgX'
    w = s.world or bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (amb, amb, amb, 1)
    for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]: bpy.data.objects.remove(o)
    def light(p, e, size):
        l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = size; o = bpy.data.objects.new('l', l); o.location = p; o.rotation_euler = (Vector(target) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o)
    files = []
    for i, c in enumerate(cams):
        for o in [o for o in bpy.data.objects if o.type in ('LIGHT', 'CAMERA')]: bpy.data.objects.remove(o)
        d = Vector(c) - Vector(target); r = d.length; side = Vector((-d.y, d.x, 0)).normalized()
        light(Vector(target) + d * .8 + side * r * .5 + Vector((0, 0, r * .5)), key * r * r / 9, .3 * r / 3); light(Vector(target) - d * .7 - side * r * .6 + Vector((0, 0, r * .4)), rim * r * r / 9, .3)
        cd = bpy.data.cameras.new('c'); cd.lens = lens; o = bpy.data.objects.new('c', cd); o.location = c; o.rotation_euler = (Vector(target) - Vector(c)).to_track_quat('-Z', 'Y').to_euler(); bpy.context.collection.objects.link(o); s.camera = o
        f = out.replace('.png', f'_{i}.png'); s.render.filepath = f; bpy.ops.render.render(write_still=True); files.append(f)
    return files

def sheet(files, out, cols=None, q=85):
    from PIL import Image
    ims = [Image.open(f).convert('RGB') for f in files]; cols = cols or len(ims); w, h = ims[0].size; S = Image.new('RGB', (w * cols, h * math.ceil(len(ims) / cols)))
    for i, im in enumerate(ims): S.paste(im, ((i % cols) * w, (i // cols) * h))
    S.save(out, quality=q)

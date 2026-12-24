"""A small GLB writer: one file, any number of named meshes, attributes as the game wants them, extras in the asset."""
import json, struct
import numpy as np
CT = {np.dtype('float32'): 5126, np.dtype('uint16'): 5123, np.dtype('uint32'): 5125, np.dtype('uint8'): 5121, np.dtype('int16'): 5122, np.dtype('int8'): 5120}
def write(path, meshes, extras=None):
    """meshes: {name: {attr: array, 'index': array}} with glTF attribute names"""
    bv, ac, ms, nodes, blob = [], [], [], [], b''
    def acc(a, target, norm=False, mm=False):
        nonlocal blob
        a = np.ascontiguousarray(a); pad = (-len(blob)) % 4; blob += b'\0' * pad
        stride = a.itemsize * (a.shape[1] if a.ndim > 1 else 1)
        if target == 34962 and stride % 4: raise ValueError('stride %d' % stride)
        bv.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target}); blob += a.tobytes()
        d = {'bufferView': len(bv) - 1, 'componentType': CT[a.dtype], 'count': len(a), 'type': {1: 'SCALAR', 2: 'VEC2', 3: 'VEC3', 4: 'VEC4'}[a.shape[1] if a.ndim > 1 else 1]}
        if norm: d['normalized'] = True
        if mm: d['min'] = a.min(0).tolist(); d['max'] = a.max(0).tolist()
        ac.append(d); return len(ac) - 1
    for n, m in meshes.items():
        at = {}
        for k, v in m.items():
            if k == 'index': continue
            v = np.asarray(v)
            if k == 'NORMAL': v = np.concatenate([np.clip(np.round(v * 127), -127, 127), np.zeros((len(v), 1))], 1).astype(np.int8)[:, :4]
            at[k] = (v if v.dtype in (np.uint8, np.uint16, np.int8) else v.astype(np.float32))
        A = {}
        for k, v in at.items():
            if k == 'NORMAL': # VEC3 of bytes in a 4 byte stride
                pad = (-len(blob)) % 4; blob += b'\0' * pad
                bv.append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': v.nbytes, 'byteStride': 4, 'target': 34962}); blob += np.ascontiguousarray(v).tobytes()
                ac.append({'bufferView': len(bv) - 1, 'componentType': 5120, 'normalized': True, 'count': len(v), 'type': 'VEC3'}); A[k] = len(ac) - 1
            else: A[k] = acc(v, 34962, norm=(k.startswith('WEIGHTS') or k.startswith('COLOR')) and v.dtype != np.float32, mm=k == 'POSITION')
        idx = np.asarray(m['index']).ravel(); idx = idx.astype(np.uint16 if idx.max() < 65535 else np.uint32)
        ms.append({'name': n, 'primitives': [{'attributes': A, 'indices': acc(idx, 34963)}]}); nodes.append({'mesh': len(ms) - 1, 'name': n})
    j = {'asset': {'version': '2.0', 'generator': 'offal tools/art'}, 'scene': 0, 'scenes': [{'nodes': list(range(len(nodes))), 'extras': extras or {}}], 'nodes': nodes, 'meshes': ms, 'accessors': ac, 'bufferViews': bv, 'buffers': [{'byteLength': len(blob)}]}
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4); blob += b'\0' * ((-len(blob)) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + len(blob)) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(blob), 0x004E4942) + blob)

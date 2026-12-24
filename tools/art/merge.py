"""Joins machine files into one. python merge.py <out.glb> <in.glb>..."""
import sys, json, struct, numpy as np, glb
CT = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5120: np.int8, 5121: np.uint8}; M = {}
for f in sys.argv[2:]:
    b = open(f, 'rb').read(); L = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + L]); B = b[28 + L:]
    def rd(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; t = np.dtype(CT[a['componentType']]); st = v.get('byteStride', t.itemsize * n); raw = np.frombuffer(B, np.uint8, v['byteLength'], v['byteOffset'])
        q = np.lib.stride_tricks.as_strided(raw, (a['count'], n * t.itemsize), (st, 1)).copy().view(t).reshape(a['count'], n); return q / 127. if t == np.int8 else q
    for m in j['meshes']: p = m['primitives'][0]; M[m['name']] = {**{k: rd(i).astype(np.float32) for k, i in p['attributes'].items()}, 'index': rd(p['indices']).reshape(-1, 3)}
for m in M.values(): m.pop('TEXCOORD_0'); m['COLOR_0'] = np.concatenate([np.round(m['COLOR_0'][:, :3] * 255), np.zeros((len(m['COLOR_0']), 1))], 1).astype(np.uint8) # nothing is unwrapped, and a byte is enough for wear
glb.write(sys.argv[1], M); print(len(M), 'meshes')

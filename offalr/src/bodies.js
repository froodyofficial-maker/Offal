// Real bodies. The meshes and their maps are made offline (tools/art: MakeHuman's CC0 anatomy, sculpted, draped and
// baked in Blender) and bound here to the joints the game already poses: every group makeBody and createForemanMesh hand
// out is a bone. So the AI, the death films and the puzzles move these bodies exactly as they moved the old ones.
// A dead body is worked out once in its pose and becomes a plain mesh (freeze): it costs nothing per frame and welds
// with the rest of the floor.
import * as THREE from 'three';
import { small } from './surf.js';
import { GLTFLoader } from '../../vendor/three/examples/jsm/loaders/GLTFLoader.js';
import { patchFlesh } from './flesh.js';

const url = (f) => (globalThis.OFFAL_ASSETS && globalThis.OFFAL_ASSETS[f]) || 'assets/' + f;
export const ART = { geo: {}, tex: {}, info: {} };
const FILES = ['foreman', 'man', 'gore', 'carcass', 'mother', 'shift'];
export const TEXTURES = ['foreman_c', 'foreman_n', 'foreman_o', 'foremant_c', 'foremant_n', 'foremant_o', 'man_c', 'man_n', 'man_o', 'manc_c', 'manc_n', 'manc_o', 'manw_c', 'manw_o', 'manb_c', 'manb_n', 'manb_o', 'gore_c', 'gore_n', 'gore_o', 'carcass_c', 'carcass_n', 'carcass_o', 'shift_c', 'shift_n', 'shift_o', ...['', 'd', 's', 'h'].flatMap((k) => ['c', 'n', 'o'].map((q) => `mother${k}_${q}`))];
export const hasArt = (n) => !!ART.geo[n];
export const LOWER = new WeakMap(); // a shape -> the light copy of it drawn from across a room (vis.js)

export function loadBodies() {
  const L = new GLTFLoader(), T = new THREE.TextureLoader(), jobs = [];
  for (const f of FILES) jobs.push(L.loadAsync(url(`art/${f}.glb`)).then((g) => {
    ART.info[f] = g.scene.userData;
    g.scene.traverse((o) => { if (o.isMesh) { const q = o.geometry; q.userData.shared = true; q.setAttribute('normal', plain(q.attributes.normal)); if (q.attributes._fist) fistMorph(q); ART.geo[f === 'gore' || f === 'carcass' ? o.name : f + '.' + o.name] = q; } });
    if (ART.info[f].joints) ART.info[f].inv = ART.info[f].bind.map((m) => new THREE.Matrix4().fromArray(m).invert());
  }, (e) => globalThis.console.warn('art', f, e)));
  for (const n of TEXTURES) jobs.push(T.loadAsync(url(`art/${n}.webp`)).then(async (t) => { t.image = await small(t.image);
    t.flipY = false; t.anisotropy = 8; t.wrapS = t.wrapT = THREE.RepeatWrapping; if (n.endsWith('_c')) t.colorSpace = THREE.SRGBColorSpace; t.userData.floorOnly = false; ART.tex[n] = t;
  }, () => globalThis.console.warn('art', n)));
  return Promise.all(jobs).then(() => { for (const n of Object.keys(ART.geo)) if (ART.geo[n + '_lo'] && !n.startsWith('man.')) LOWER.set(ART.geo[n], ART.geo[n + '_lo']); });
}

// normals come as bytes (small files); in memory they are plain floats, which the baker can weld
function plain(a) { const d = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { d[i * 3] = a.getX(i); d[i * 3 + 1] = a.getY(i); d[i * 3 + 2] = a.getZ(i); } return new THREE.BufferAttribute(d, 3); }

// the two hands closing are two morphs of one attribute (each hand is one side of the body)
function fistMorph(g) {
  const p = g.attributes.position, d = g.attributes._fist, a = [0, 1].map(() => new Float32Array(p.count * 3));
  for (let i = 0; i < p.count; i++) { const k = p.getX(i) < 0 ? 0 : 1; a[k][i * 3] = d.getX(i); a[k][i * 3 + 1] = d.getY(i); a[k][i * 3 + 2] = d.getZ(i); }
  g.morphAttributes.position = a.map((x) => new THREE.BufferAttribute(x, 3)); g.morphTargetsRelative = true; g.deleteAttribute('_fist');
}

// one set of maps as a material. k: { flesh, wet, alpha, color, rough }
export function artMaterial(set, k = {}) {
  const t = ART.tex, n = k.normal || set;
  const m = new THREE.MeshStandardMaterial({ map: t[set + '_c'], normalMap: t[n + '_n'], roughnessMap: t[(k.orm || set) + '_o'], aoMap: t[(k.orm || set) + '_o'], metalnessMap: k.metal ? t[(k.orm || set) + '_o'] : null, metalness: k.metal ? 1 : 0, roughness: k.rough ?? 1, color: k.color ?? 0xffffff, envMapIntensity: k.env ?? 0.7 });
  if (k.alpha) m.alphaTest = 0.5;
  if (k.side) m.side = k.side;
  if (k.nstr) m.normalScale.set(k.nstr, k.nstr);
  if (k.flesh) patchFlesh(m, { wrap: k.flesh, amount: 0.55, tint: [1, 0.5, 0.4] });
  m.userData.shared = true;
  return m;
}
export function manMats(mats) {
  return (mats.man ||= THREE.ownRandom(() => {
    const skin = (color, alpha) => artMaterial('man', { flesh: 0.35, color, alpha });
    return { dead: skin(0xc8bfb4), grey: skin(0xaaaaa4), live: skin(0xffe9da), deadOpen: skin(0xc8bfb4, 1), greyOpen: skin(0xaaaaa4, 1), liveOpen: skin(0xffe9da, 1),
      work: artMaterial('manw', { normal: 'manc', metal: 1 }), work2: artMaterial('manw', { normal: 'manc', metal: 1, color: 0xc2ae92 }),
      torn: artMaterial('manc', { metal: 1, alpha: 1, side: THREE.DoubleSide }), torn2: artMaterial('manc', { metal: 1, alpha: 1, side: THREE.DoubleSide, color: 0xc2ae92 }), boot: artMaterial('manb', { metal: 1 }) };
  }));
}

// one of the gore kit's pieces on its own (a heart on a plate)
export function goreAt(mats, n, s = 1) { if (!hasArt(n)) return null; mats.gore ||= artMaterial('gore', { flesh: 0.45, env: 1.1 }); const m = new THREE.Mesh(ART.geo[n], mats.gore); m.scale.setScalar(s); m.castShadow = m.receiveShadow = true; return m; }

// ---------- skin on joints ----------
const _z = new THREE.Matrix4(), _o = new THREE.Matrix4(), _p = new THREE.Vector3();
// a joint the game has hidden (a head cut off, an arm taken) takes its flesh with it: everything on it folds into the joint
class Bones extends THREE.Skeleton {
  update() {
    const b = this.bones, m = this.boneMatrices;
    for (let i = 0; i < b.length; i++) {
      let hid = null; for (let q = b[i]; q && q !== b[0]; q = q.parent) if (!q.visible) hid = q;
      if (hid) { _p.setFromMatrixPosition(hid.matrixWorld); _z.makeScale(1e-4, 1e-4, 1e-4).setPosition(_p); _z.toArray(m, i * 16); } else { _o.multiplyMatrices(b[i].matrixWorld, this.boneInverses[i]); _o.toArray(m, i * 16); }
    }
    if (this.boneTexture !== null) this.boneTexture.needsUpdate = true;
  }
}
export function skinOn(geo, mat, joints, inv, sphere) {
  const m = new THREE.SkinnedMesh(geo, mat);
  m.bind(joints instanceof Bones ? joints : new Bones(joints, inv), new THREE.Matrix4());
  m.castShadow = m.receiveShadow = true; m.boundingSphere = sphere; m.boundingBox = new THREE.Box3().setFromCenterAndSize(sphere.center, new THREE.Vector3(2, 2, 2).multiplyScalar(sphere.radius));
  return m;
}

// a copy of a posed body with its own joints (Object3D.clone leaves a skinned copy hanging on the first body's bones)
export function cloneBody(root) {
  const c = root.clone(true), a = [], b = []; root.traverse((o) => a.push(o)); c.traverse((o) => b.push(o));
  const map = new Map(a.map((o, i) => [o, b[i]])), sk = new Map();
  a.forEach((o, i) => { if (!o.isSkinnedMesh) return; if (!sk.has(o.skeleton)) sk.set(o.skeleton, new Bones(o.skeleton.bones.map((q) => map.get(q)), o.skeleton.boneInverses)); b[i].bind(sk.get(o.skeleton), o.bindMatrix); b[i].boundingSphere = o.boundingSphere; });
  return c;
}
// the same shape in another material, laid over a mesh (skinned or not)
export function twin(o, mat) {
  if (!o.isSkinnedMesh) return new THREE.Mesh(o.geometry, mat);
  const m = new THREE.SkinnedMesh(o.geometry, mat); m.bind(o.skeleton, o.bindMatrix); m.boundingSphere = o.boundingSphere; return m;
}

// ---------- freezing ----------
const _v = new THREE.Vector3(), _n = new THREE.Vector3(), _q = new THREE.Vector3(), _w = new THREE.Vector3();
// the mesh as it stands now, in root's space; flesh on hidden joints is left out
function frozen(o, rootInv, g = o.geometry) {
  const  S = o.skeleton, B = S.bones, p = g.attributes.position, n = g.attributes.normal, uv = g.attributes.uv, si = g.attributes.skinIndex, sw = g.attributes.skinWeight;
  const M = B.map((b, i) => new THREE.Matrix4().multiplyMatrices(b.matrixWorld, S.boneInverses[i]).premultiply(rootInv)), hid = B.map((b) => { for (let q = b; q && q !== B[0]; q = q.parent) if (!q.visible) return true; return false; });
  const N = p.count, P = new Float32Array(N * 3), Q = new Float32Array(N * 3), gone = new Uint8Array(N);
  for (let i = 0; i < N; i++) {
    _v.fromBufferAttribute(p, i); _n.fromBufferAttribute(n, i); let x = 0, y = 0, z = 0, a = 0, b = 0, c = 0, h = 0;
    for (let k = 0; k < 4; k++) { const w = sw.getComponent(i, k); if (!w) continue; const j = si.getComponent(i, k), e = M[j].elements; if (hid[j]) h += w; _q.copy(_v).applyMatrix4(M[j]); x += _q.x * w; y += _q.y * w; z += _q.z * w; a += (e[0] * _n.x + e[4] * _n.y + e[8] * _n.z) * w; b += (e[1] * _n.x + e[5] * _n.y + e[9] * _n.z) * w; c += (e[2] * _n.x + e[6] * _n.y + e[10] * _n.z) * w; }
    const l = Math.hypot(a, b, c) || 1; P.set([x, y, z], i * 3); Q.set([a / l, b / l, c / l], i * 3); gone[i] = h > 0.5 ? 1 : 0;
  }
  let idx = g.index.array; if (hid.some(Boolean)) { const r = []; for (let i = 0; i < idx.length; i += 3) if (gone[idx[i]] + gone[idx[i + 1]] + gone[idx[i + 2]] < 2) r.push(idx[i], idx[i + 1], idx[i + 2]); idx = r; } else idx = Array.from(idx);
  const out = new THREE.BufferGeometry(); out.setAttribute('position', new THREE.BufferAttribute(P, 3)); out.setAttribute('normal', new THREE.BufferAttribute(Q, 3)); out.setAttribute('uv', uv.isInterleavedBufferAttribute ? uv.clone() : uv); out.setIndex(idx); out.computeBoundingSphere(); out.computeBoundingBox();
  return out;
}
export function freeze(b) {
  const root = b.root; if (root.userData.fused) return; root.userData.fused = true; root.updateMatrixWorld(true);
  const inv = new THREE.Matrix4().copy(root.matrixWorld).invert(), list = []; root.traverse((o) => { if (o.isSkinnedMesh) list.push(o); });
  for (const o of list) {
    const m = new THREE.Mesh(frozen(o, inv), o.material), n = Object.keys(ART.geo).find((k) => ART.geo[k] === o.geometry);
    if (n && ART.geo[n + '_lo']) { const lo = frozen(o, inv, ART.geo[n + '_lo']); LOWER.set(m.geometry, lo); }
    m.castShadow = m.receiveShadow = true; o.parent.remove(o); root.add(m); }
}
export const FROZEN = new WeakMap(); // bodies waiting to be frozen once the floor has posed them: root -> body

// ---------- a man ----------
const MAN_SPHERE = new THREE.Sphere(new THREE.Vector3(0, 0, 0), 1.35);
const G0 = (parent, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); if (parent) parent.add(g); return g; };
// skin: 'dead' | 'grey' | 'live'; cloth: null (naked) or 'work' | 'work2'
export function man(mats, { skin = 'dead', cloth = 'work' } = {}) {
  const M = manMats(mats), I = ART.info.man, root = new THREE.Group();
  const torso = G0(root, 0, 0.07, 0), neck = G0(torso, 0, 0.5, 0), head = G0(neck, 0, 0.11, 0), jaw = G0(head, 0, 0.06, 0.01);
  const arms = [-1, 1].map((s) => { const sh = G0(torso, s * 0.2, 0.44, 0), el = G0(sh, 0, -0.29, 0), hand = G0(el, 0, -0.27, 0); sh.userData = { el, hand }; return sh; });
  const legs = [-1, 1].map((s) => { const hip = G0(root, s * 0.09, -0.04, 0), knee = G0(hip, 0, -0.42, 0), boot = G0(knee, 0, 0, 0); hip.userData = { knee, boot }; if (cloth) { const b = new THREE.Mesh(ART.geo['man.boot'], M.boot); b.castShadow = b.receiveShadow = true; b.scale.x = s; boot.add(b); } else boot.visible = false; return hip; });
  const at = { root, torso, neck, head, jaw, shR: arms[0], elR: arms[0].userData.el, handR: arms[0].userData.hand, shL: arms[1], elL: arms[1].userData.el, handL: arms[1].userData.hand, hipR: legs[0], kneeR: legs[0].userData.knee, hipL: legs[1], kneeL: legs[1].userData.knee };
  const joints = I.joints.map((n) => at[n]), sk = new Bones(joints, I.inv), out = { root, torso, neck, head, jaw, arms, legs };
  if (skin === 'shift') { M.shift ||= artMaterial('shift', { flesh: 0.2, env: 1.2 }); M.shiftOpen ||= artMaterial('shift', { flesh: 0.2, alpha: 1, env: 1.2 }); out.body = skinOn(ART.geo['shift.seen'], M.shift, new Bones(joints, ART.info.shift.inv), null, MAN_SPHERE); } // (the dead who still work: workers.js)
  else out.body = skinOn(ART.geo[cloth ? 'man.seen' : 'man.skin'], M[skin], sk, null, MAN_SPHERE); root.add(out.body); out.skinName = skin; out.clothName = cloth;
  if (cloth) { out.suit = skinOn(ART.geo['man.cloth'], M[cloth], sk, null, MAN_SPHERE); root.add(out.suit); }
  // the parts the old body had by name, for whatever looks for them (BodyFire sets the pelvis alight): there, never drawn
  const ghost = (g, y) => { const m = new THREE.Mesh(g, (mats.ghost ||= Object.assign(new THREE.MeshBasicMaterial(), { visible: false }))); m.position.y = y; m.castShadow = false; root.add(m); return m; };
  out.pelvis = ghost((mats.ghostGeo ||= Object.assign(new THREE.SphereGeometry(0.15, 10, 8), { userData: { shared: true } })), 0.02); out.chest = out.belly = out.pelvis;
  out.skin = out.body.material; out.cloth = out.suit ? out.suit.material : out.skin;
  return out;
}
// torn open: the hole is cut out of the skin and the coveralls by their own maps, the cavity set in behind it
export function openMan(b, mats) {
  const M = manMats(mats); if (!b.body || b.opened) return; b.opened = true;
  b.body.material = M[b.skinName + 'Open']; b.body.geometry = ART.geo[b.skinName === 'shift' ? 'shift.open' : b.suit && hasArt('man.open') ? 'man.open' : 'man.skin'];
  if (b.suit) b.suit.material = M[b.clothName === 'work2' ? 'torn2' : 'torn'];
}
// the head (and jaw) as rigid pieces of their own on the head's joints, taken off the skin: for a film that saws it
export function looseHead(b) {
  const g = b.body.geometry, si = g.attributes.skinIndex, sw = g.attributes.skinWeight, I = ART.info.man, H = I.joints.indexOf('head'), J = I.joints.indexOf('jaw'), own = (v) => { let h = 0, j = 0; for (let k = 0; k < 4; k++) { const q = si.getComponent(v, k), w = sw.getComponent(v, k); if (q === H) h += w; else if (q === J) j += w; } return h + j < 0.6 ? 0 : j > h ? 2 : 1; };
  const idx = g.index.array, parts = [[], [], []]; for (let i = 0; i < idx.length; i += 3) { const a = own(idx[i]), c = own(idx[i + 1]), d = own(idx[i + 2]); parts[a && c && d ? (a + c + d > 4 ? 2 : 1) : 0].push(idx[i], idx[i + 1], idx[i + 2]); }
  const rest = new THREE.BufferGeometry(); for (const k in g.attributes) rest.setAttribute(k, g.attributes[k]); rest.setIndex(parts[0]); b.body.geometry = rest; b.body.boundingSphere = MAN_SPHERE;
  return [[1, b.head, H], [2, b.jaw, J]].map(([k, at, j]) => { const q = new THREE.BufferGeometry(), M = I.inv[j]; q.setAttribute('position', g.attributes.position.clone().applyMatrix4(M)); q.setAttribute('normal', g.attributes.normal.clone().transformDirection(M)); q.setAttribute('uv', g.attributes.uv); q.setIndex(parts[k]); compact(q); q.computeBoundingSphere(); const m = new THREE.Mesh(q, b.body.material); m.castShadow = m.receiveShadow = true; at.add(m); return m; });
}
function compact(g) { // only the vertices its triangles use
  const idx = g.index.array, map = new Map(), out = []; for (const i of idx) { if (!map.has(i)) map.set(i, map.size); out.push(map.get(i)); }
  for (const k of Object.keys(g.attributes)) { const a = g.attributes[k], s = a.itemSize, d = new Float32Array(map.size * s); for (const [i, j] of map) for (let c = 0; c < s; c++) d[j * s + c] = a.getComponent(i, c); g.setAttribute(k, new THREE.BufferAttribute(d, s)); } g.setIndex(out); return g;
}
// pieces cut from the same body, rigid, in the frame of the joint they hung from: 'head' | 'arm' | 'forearm' | 'leg'
const pieces = {};
export function piece(kind) {
  if (pieces[kind]) return pieces[kind];
  const g = ART.geo['man.skin'], I = ART.info.man, set = { head: ['head', 'jaw', 'neck'], arm: ['shL', 'elL', 'handL'], forearm: ['elL', 'handL'], leg: ['hipL', 'kneeL'], hand: ['handL'] }[kind].map((n) => I.joints.indexOf(n)), J0 = I.joints.indexOf({ head: 'head', arm: 'shL', forearm: 'elL', leg: 'hipL', hand: 'handL' }[kind]);
  const si = g.attributes.skinIndex, sw = g.attributes.skinWeight, on = (v) => { let s = 0; for (let k = 0; k < 4; k++) if (set.includes(si.getComponent(v, k))) s += sw.getComponent(v, k); return s > 0.55; }, idx = g.index.array, r = [];
  for (let i = 0; i < idx.length; i += 3) if (on(idx[i]) && on(idx[i + 1]) && on(idx[i + 2])) r.push(idx[i], idx[i + 1], idx[i + 2]);
  const q = new THREE.BufferGeometry(); q.setAttribute('position', g.attributes.position.clone().applyMatrix4(I.inv[J0])); q.setAttribute('normal', g.attributes.normal.clone().transformDirection(I.inv[J0])); q.setAttribute('uv', g.attributes.uv); q.setIndex(r); compact(q); q.computeBoundingSphere(); q.userData.shared = true;
  return (pieces[kind] = q);
}
void _w;

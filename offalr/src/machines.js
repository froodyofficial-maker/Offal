// The plant's machines and fittings, modelled in tools/art/machines.py: a mesh per finish, the wear and the shade in the
// corners already worked out (hard.js lays the finishes on).
import * as THREE from 'three';
import { GLTFLoader } from '../../vendor/three/examples/jsm/loaders/GLTFLoader.js';
import { finish } from './hard.js';
import { LOWER } from './lower.js';

const url = (f) => (globalThis.OFFAL_ASSETS && globalThis.OFFAL_ASSETS[f]) || 'assets/' + f, G = {};
const own = (a) => { if (!a.isInterleavedBufferAttribute && !a.normalized) return a; const o = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) for (let k = 0; k < 3; k++) o[i * 3 + k] = k === 0 ? a.getX(i) : k === 1 ? a.getY(i) : a.getZ(i); return new THREE.BufferAttribute(o, 3); }; // (three plain floats each: what the baker welds)
export function loadMachines() {
  if (!THREE.REMASTERED) return Promise.resolve();
  return new GLTFLoader().loadAsync(url('art/machines.glb')).then((g) => g.scene.traverse((o) => {
    if (!o.isMesh) return; const q = new THREE.BufferGeometry(), a = o.geometry.attributes; q.setAttribute('position', own(a.position)); q.setAttribute('normal', own(a.normal)); q.setAttribute('uv', new THREE.BufferAttribute(new Float32Array(a.position.count * 2), 2)); q.setAttribute('color', own(a.color)); q.setIndex(o.geometry.index); q.computeBoundingSphere(); q.computeBoundingBox(); q.userData.shared = true;
    const n = (o.userData.name || o.name); const m = /^([a-z_0-9]+?)[.]?(ss|green|iron|yellow|red|black|greenlit|rubber|belt|water|galv|chrome|copper|brass|enamel|glass|soot|fat|pipe|white|cream|blue|wood|orange|lead|lamp|grey)$/.exec(n); if (m) (G[m[1]] ||= {})[m[2]] = q;
  }), (e) => globalThis.console.warn('machines', e)).then(() => { // each one's light copy, for across the room (what the light one doesn't have at all, a row of bolts, becomes nothing)
    const none = new THREE.BufferGeometry(); for (const [n, s] of [['position', 3], ['normal', 3], ['uv', 2], ['color', 3]]) none.setAttribute(n, new THREE.BufferAttribute(new Float32Array(3 * s), s)); none.setIndex([0, 1, 2]); none.userData.shared = true; none.computeBoundingSphere();
    for (const n of Object.keys(G)) if (G[n + '_lo']) for (const f in G[n]) LOWER.set(G[n][f], G[n + '_lo'][f] || none);
  });
}
export const hasMachine = (n) => !!G[n];
const std = (o) => new THREE.MeshStandardMaterial(o);
const MAKE = {
  ss: () => finish('steel', 0x8a8e8d, { gore: 0.04 }), chrome: () => finish('steel', 0xa4a8a8, { rough: 0.17, rust: 0.2, gore: 0.02 }), iron: () => finish('iron', 0x2c2a28), galv: () => finish('galv', 0x6e7472), pipe: () => finish('iron', 0x33332d, { rust: 0.75 }), soot: () => finish('iron', 0x1b1713, { rust: 0.5, rough: 0.78 }), brass: () => finish('brass', 0x96732f), copper: () => finish('brass', 0x8a4c2c, { dirt: 1 }), lead: () => finish('iron', 0x55565a, { rust: 0.05 }),
  green: () => finish('paint', 0x2c4636), yellow: () => finish('paint', 0xa27814, { wear: 1.1 }), red: () => finish('paint', 0x7a120d, { wear: 0.95 }), cream: () => finish('paint', 0x8f886e), blue: () => finish('paint', 0x24405c), orange: () => finish('paint', 0x8a3c12), grey: () => finish('paint', 0x4a5054), white: () => finish('plastic', 0xa8a392), enamel: () => finish('enamel', 0xaaa697, { gore: 0.04 }), black: () => finish('plastic', 0x171615), rubber: () => finish('rubber', 0x151413), belt: () => finish('rubber', 0x1c1c1a, { gore: 0.25, rough: 0.6 }), wood: () => finish('wood', 0x3e2c1c),
  bluep: () => finish('plastic', 0x1c3654, { gore: 0.05 }), redp: () => finish('plastic', 0x6e130e, { gore: 0.05 }), greyp: () => finish('plastic', 0x6e6c62, { gore: 0.1 }),
  water: () => std({ color: 0x120202, roughness: 0.06, metalness: 0, envMapIntensity: 1.6 }), fat: () => std({ color: 0x8a7a52, roughness: 0.34 }), glass: () => std({ color: 0x8a9a92, roughness: 0.06, transparent: true, opacity: 0.16, envMapIntensity: 1.8, depthWrite: false }), greenlit: () => std({ color: 0x0c3a16, roughness: 0.3, emissive: 0x06200c }), lamp: () => new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffe0b0).multiplyScalar(5) }),
};
export const machMat = (mats, f) => ((mats.mach ||= {})[f] ||= THREE.ownRandom(() => { const m = MAKE[f](); m.userData.shared = true; return m; }));
// a machine as a Group. swap: { green: 'red' } to have it in other colours
export function machine(mats, name, swap = null) {
  const src = G[name], g = new THREE.Group(); if (!src) return g;
  return THREE.ownRandom(() => { for (const f in src) { const m = new THREE.Mesh(src[f], machMat(mats, (swap && swap[f]) || f)); m.castShadow = f !== 'glass' && f !== 'water'; m.receiveShadow = true; g.add(m); } return g; });
}

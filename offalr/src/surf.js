// The surfaces: scanned materials layered and worn offline (tools/art/surf.py), blood laid and run offline
// (tools/art/blood.py). A material is there at once and its images arrive decoded off the main thread; surfReady() is
// what the lift card waits on, so nothing is ever seen without them. Walls no longer carry blood in their paint: it is
// a film of its own over them (level.js), so no two walls repeat the same stain.
import * as THREE from 'three';
import { patchWet } from './wet.js';

const url = (f) => (globalThis.OFFAL_ASSETS && globalThis.OFFAL_ASSETS[f]) || 'assets/' + f;
const tex = new Map(), pending = new Set();
let aniso = 8;
export const setSurfAniso = (n) => { aniso = n; };
// phones: every picture at half size (a quarter of the memory; they can't show the rest anyway)
export const PHONE = !!globalThis.OFFAL_ANDROID || (!!globalThis.matchMedia && globalThis.matchMedia('(pointer: coarse)').matches);
export const small = (im) => (PHONE && im.width > 512 ? globalThis.createImageBitmap(im, { premultiplyAlpha: 'none', colorSpaceConversion: 'none', resizeWidth: im.width >> 1, resizeHeight: im.height >> 1, resizeQuality: 'high' }) : im);
export function surfTex(name) {
  if (tex.has(name)) return tex.get(name);
  const t = new THREE.Texture(); tex.set(name, t);
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; t.flipY = false; t.userData.floorOnly = false; if (name.endsWith('_c') || name === 'hard_rc') t.colorSpace = THREE.SRGBColorSpace;
  const job = globalThis.fetch(url(`surf/${name}.webp`)).then((r) => r.blob()).then((b) => globalThis.createImageBitmap(b, { imageOrientation: 'flipY', premultiplyAlpha: 'none', colorSpaceConversion: 'none' }))
    .then(small).then((im) => { t.image = im; t.needsUpdate = true; }, (e) => globalThis.console.warn('surf', name, e)).then(() => pending.delete(job));
  pending.add(job); return t;
}
export const surfReady = () => Promise.all([...pending]);

// large, slow variation over a whole floor (so a 2 m panel never reads as repeated), and the dark where walls meet the ground
function patchSurf(m, kind) {
  const prev = m.onBeforeCompile, pk = m.customProgramCacheKey ? m.customProgramCacheKey() : '';
  m.onBeforeCompile = (sh, r) => {
    if (prev) prev(sh, r);
    if (!/varying vec3 vWPos/.test(sh.vertexShader)) sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWPos;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;');
    if (!/varying vec3 vWPos/.test(sh.fragmentShader)) sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWPos;');
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', `#include <common>
float sfH(vec2 p){ vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float sfN(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(sfH(i), sfH(i + vec2(1.0, 0.0)), f.x), mix(sfH(i + vec2(0.0, 1.0)), sfH(i + vec2(1.0, 1.0)), f.x), f.y); }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
      { vec2 q = ${kind === 'w' ? 'vec2(vWPos.x + vWPos.z, vWPos.y * 0.8 + vWPos.x * 0.31)' : 'vWPos.xz'};
        float a = sfN(q * 0.33) * 0.65 + sfN(q * 1.13 + 7.0) * 0.35; diffuseColor.rgb *= mix(0.58, 1.3, a);${kind === 'w' ? ' diffuseColor.rgb *= mix(0.62, 1.0, smoothstep(0.0, 0.4, vWPos.y));' : ''} }`);
  };
  m.customProgramCacheKey = () => pk + 'surf' + kind; return m;
}
const made = new Map();
export function surface(name, kind = 'w', o = {}) {
  if (made.has(name)) return made.get(name);
  const m = THREE.ownRandom(() => new THREE.MeshStandardMaterial({ map: surfTex(name + '_c'), normalMap: surfTex(name + '_n'), roughnessMap: surfTex(name + '_o'), aoMap: surfTex(name + '_o'), metalnessMap: surfTex(name + '_o'), metalness: o.metal ?? 0.6, roughness: 1, envMapIntensity: o.env ?? 0.8 }));
  if (kind === 'f') patchWet(m); patchSurf(m, kind); m.userData.shared = true; made.set(name, m); return m;
}
// blood: a glossy film with its own relief, over whatever it fell on
export function bloodFilm(name, floor = false) {
  if (made.has('b' + name)) return made.get('b' + name);
  const m = THREE.ownRandom(() => new THREE.MeshStandardMaterial({ map: surfTex(name + '_c'), normalMap: surfTex(name + '_n'), roughnessMap: surfTex(name + '_o'), metalness: 0, roughness: 1, envMapIntensity: 1.4, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -3, polygonOffsetUnits: -3 }));
  for (const t of [m.map, m.normalMap, m.roughnessMap]) t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  if (floor) { patchWet(m, { gain: 1.2 }); m.normalScale.set(0.5, 0.5); } /* (the lip of a pool shouldn't draw a white line round it) */ m.userData.shared = true; made.set('b' + name, m); return m;
}
const SETS = {
  plant: [['plant0', 'plant1', 'plant2'], 'fplant', 'cplant'], morgue: [['ward'], 'fward', 'cward'], sewer: [['sewer'], 'fsewer', 'csewer'], processing: [['factory'], 'ffactory', 'cfactory'],
  freezer: [['freezer'], 'ffreezer', 'cfreezer'], smokehouse: [['smoke'], 'fsmoke', 'csmoke'], plant98: [['hall'], 'fhall', 'chall', 'hallup'], boiler: [['boiler'], 'fboiler', 'cboiler'], hiring: [['clock'], 'fclock', 'cclock'],
  canteen: [['clock', 'plant0', 'factory', 'smoke'], 'fclock', 'cclock'], kitchen: [['farm2'], 'fkitchen', 'cfarm'], cellar: [['cellar'], 'fcellar', 'csmoke'],
};
SETS.offices = SETS.mgmt = SETS.canteen;
export function surfSet(theme) {
  const S = SETS[theme] || SETS.plant, st = S[0].map((n) => surface(n)), f = surface(S[1], 'f');
  return { surf: true, styles: st, walls: [st[0], st[0], st[0], st[0]], floors: [f, f, f, f], ceil: surface(S[2], 'c'), upper: S[3] ? surface(S[3]) : null };
}

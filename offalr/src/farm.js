// The farmhouse (B6, and the storey he has made his own on B10): the house on Route 9 where John and Eddie grew up,
// grown back inside the factory. And the changing room upstairs of it all, where the night shift hangs up its clothes.
// Scanned furniture (assets/CREDITS.md); what is written on the walls is written here.
import * as THREE from 'three';
import { model } from './assets.js';
import { ART, hasArt, manMats, goreAt } from './bodies.js';
import { surface } from './surf.js';
import { makeCarcass, hangingChain, bucket, meatChunk } from './props.js';
import { WALL_H } from './config.js';

const mesh = (g, m, cast = true) => { const o = new THREE.Mesh(g, m); o.castShadow = cast; o.receiveShadow = true; return o; };
const at = (o, x, y, z, ry = 0) => { o.position.set(x, y, z); o.rotation.y = ry; return o; };
const G = () => new THREE.Group();
const shared = {}; const geo = (k, f) => (shared[k] ||= Object.assign(f(), { userData: { shared: true } }));
const box = (w, h, d) => geo(`b${w}_${h}_${d}`, () => new THREE.BoxGeometry(w, h, d));
const piece = (n, size, o) => model(n, size, o) || G();
const std = (o) => new THREE.MeshStandardMaterial(o);
function M(mats) {
  return (mats.farm ||= THREE.ownRandom(() => ({
    glaze: std({ color: 0x3a2012, roughness: 0.16, envMapIntensity: 1.6 }), wax: std({ color: 0x6a1a12, roughness: 0.55 }), glass: std({ color: 0x8a9a88, roughness: 0.08, transparent: true, opacity: 0.34, envMapIntensity: 2, depthWrite: false }), brine: std({ color: 0x5a3018, roughness: 0.2 }), brine2: std({ color: 0x4a1210, roughness: 0.2 }), tin: std({ color: 0x6a6660, metalness: 0.8, roughness: 0.5 }),
    china: std({ color: 0xb8b0a0, roughness: 0.25 }), linen: std({ color: 0x8a8272, roughness: 0.95, side: THREE.DoubleSide }), hay: std({ color: 0x8a7038, roughness: 1 }), flame: new THREE.MeshBasicMaterial({ color: new THREE.Color(0xffb060).multiplyScalar(6) }), board: std({ color: 0x4a3c2c, roughness: 0.9 }), cord: std({ color: 0x7a6440, roughness: 1 }), iron: std({ color: 0x2a2826, metalness: 0.8, roughness: 0.55 }),
  })));
}
// writing straight on a surface: pencil, a nail, paint, a finger
export function writing(w, h, draw, px = 420) {
  const c = document.createElement('canvas'); c.width = Math.round(w * px); c.height = Math.round(h * px); draw(c.getContext('2d'), c.width, c.height);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; t.userData.floorOnly = true;
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), std({ map: t, transparent: true, roughness: 0.95, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 })); m.receiveShadow = true; return m;
}
const hand = (g, s, x, y, size, col, tilt = 0) => { g.save(); g.translate(x, y); g.rotate(tilt); g.font = `${size}px "Bradley Hand", "Segoe Print", "Comic Sans MS", cursive`; g.fillStyle = col; g.fillText(s, 0, 0); g.restore(); };

// the jar. Brown glaze, a lid tied down and waxed over; k scales it. broken: only the foot of it, and the pieces
const PROF = [[0, 0], [0.09, 0], [0.105, 0.02], [0.13, 0.09], [0.135, 0.15], [0.115, 0.215], [0.078, 0.25], [0.078, 0.27], [0.09, 0.28]];
export function theJar(mats, broken = false) {
  const m = M(mats), g = G();
  if (broken) {
    const foot = mesh(geo('jarfoot', () => new THREE.LatheGeometry(PROF.slice(0, 4).map(([r, y]) => new THREE.Vector2(r, y * 0.8)), 22, 0, 4.4)), Object.assign(m.glaze.clone(), { side: THREE.DoubleSide })); g.add(foot);
    for (let i = 0; i < 9; i++) { const s = mesh(geo('shard' + (i % 3), () => new THREE.LatheGeometry(PROF.slice(3 + (i % 3), 6 + (i % 3)).map(([r, y]) => new THREE.Vector2(r, y - 0.12)), 5, 0, 0.5 + (i % 3) * 0.25)), foot.material); const a = i * 2.4; s.position.set(Math.cos(a) * (0.16 + (i % 4) * 0.07) , 0.012, Math.sin(a) * (0.15 + (i % 3) * 0.08)); s.rotation.set(1.4 + i * 0.3, a * 3, 0.2 * i); g.add(s); }
    return g;
  }
  g.add(mesh(geo('jar', () => new THREE.LatheGeometry(PROF.map(([r, y]) => new THREE.Vector2(r, y)), 28)), m.glaze)); g.add(at(mesh(geo('jarlid', () => new THREE.CylinderGeometry(0.086, 0.094, 0.03, 24)), m.wax), 0, 0.29, 0));
  for (let i = 0; i < 4; i++) { const c = mesh(geo('jarcord', () => new THREE.TorusGeometry(0.083, 0.004, 5, 24)), m.cord, false); c.rotation.x = Math.PI / 2; g.add(at(c, 0, 0.255 + i * 0.006, 0)); c.rotation.x = Math.PI / 2; }
  return g;
}
const preserve = (mats, rng) => { const m = M(mats), g = G(), h = 0.15 + rng() * 0.05; g.add(at(mesh(geo('pj', () => new THREE.CylinderGeometry(0.052, 0.052, 1, 14)), m.glass, false), 0, h / 2, 0)); g.children[0].scale.y = h; const f = mesh(geo('pf', () => new THREE.CylinderGeometry(0.046, 0.046, 1, 12)), rng() < 0.5 ? m.brine : m.brine2, false); f.scale.y = h * 0.8; g.add(at(f, 0, h * 0.42, 0)); g.add(at(mesh(geo('pl', () => new THREE.CylinderGeometry(0.054, 0.054, 0.016, 14)), m.tin, false), 0, h, 0)); return g; };
// against a wall: origin at the wall, facing +Z
export function jarShelf(mats, rng, gap = false) {
  const g = G(); g.add(at(piece('wooden_bookshelf_worn', { w: 1.5, h: 2.05, d: 0.45 }, { tint: 0x5a4632 }), 0, 0, 0.24));
  [0.14, 0.42, 0.7, 0.99, 1.3, 1.64].forEach((y, r) => { for (let x = -0.56; x <= 0.57; x += 0.14) { if (gap && r === 4 && Math.abs(x) < 0.22) continue; if (rng() < 0.16) continue; const k = rng(); if (r < 5 && k < 0.8) g.add(at(preserve(mats, rng), x + (rng() - 0.5) * 0.03, y, 0.24 + (rng() - 0.5) * 0.08)); } });
  if (gap) g.add(at(writing(0.5, 0.12, (c, w, h) => { c.fillStyle = 'rgba(190,176,140,.9)'; c.fillRect(w * 0.2, h * 0.1, w * 0.6, h * 0.8); hand(c, 'NOT THIS ONE', w * 0.24, h * 0.66, h * 0.42, '#3a1410', -0.02); }), 0, 1.255, 0.475)); // (what stood there is gone. There's a ring in the dust)
  return g;
}
export const drawers = (mats) => { const g = G(); g.add(at(piece('vintage_wooden_drawer_01', { w: 1.25, h: 0.92, d: 0.58 }, { tint: 0x3e2e20 }), 0, 0, 0.3)); return g; };
export function lampOil(mats, lit = true) { const g = G(), m = M(mats); g.add(piece('vintage_oil_lamp', { h: 0.5 }, { uniform: true, cast: false })); if (lit) g.add(at(mesh(geo('fl', () => new THREE.SphereGeometry(0.012, 8, 6)), m.flame, false), 0, 0.31, 0)); return g; }

// the table, laid for four. DAD, EDDIE, JOHN: and hers, at the end by the stove
export function laidTable(mats, rng, len) {
  const g = G(), m = M(mats), n = Math.max(1, Math.round(len / 1.15));
  for (let i = 0; i < n; i++) g.add(at(piece('wooden_table_02', { w: len / n, h: 0.78, d: 1.0 }, { tint: 0x4a3624 }), -len / 2 + (i + 0.5) * (len / n), 0, 0));
  const seats = [[-len / 2 - 0.35, 0, Math.PI / 2, 'DAD'], [-len * 0.12, 0.72, Math.PI, 'EDDIE'], [-len * 0.12, -0.72, 0, 'JOHN'], [len / 2 + 0.35, 0, -Math.PI / 2, 'MOTHER']];
  seats.forEach(([x, z, ry, who], i) => {
    g.add(at(piece('painted_wooden_chair_01', { h: 0.95 }, { uniform: true, tint: 0x54422e }), x, 0, z, ry + (rng() - 0.5) * 0.3)); const px = x - Math.sin(ry) * -0.62 * 1, pz = z + Math.cos(ry) * 0.42 * (Math.abs(z) > 0.1 ? 1 : 0), qx = Math.abs(z) > 0.1 ? x : x + Math.sin(ry) * 0.6; void px; void pz;
    const plate = mesh(geo('plate', () => new THREE.LatheGeometry([[0, 0.004], [0.07, 0.004], [0.115, 0.016], [0.12, 0.018]].map(([r, y]) => new THREE.Vector2(r, y)), 24)), m.china, false), tz = Math.abs(z) > 0.1 ? Math.sign(z) * 0.3 : 0; g.add(at(plate, qx, 0.785, tz));
    if (i > 0 && !(THREE.gore && THREE.gore.less)) { const c = goreAt(mats, ['', 'kidney', 'heart', 'liver'][i], i === 3 ? 0.62 : 0.9); if (c) { c.rotation.x = Math.PI / 2; g.add(at(c, qx, 0.815, tz, rng() * 6)); c.rotation.x = Math.PI / 2; } }
    const nm = writing(0.3, 0.09, (c, w, h) => hand(c, who, w * 0.08, h * 0.72, h * 0.72, 'rgba(24,12,6,.92)')); nm.rotation.set(-Math.PI / 2, 0, Math.abs(z) > 0.1 && z < 0 ? Math.PI : 0); nm.position.set(qx, 0.786, tz ? tz * 0.45 : 0.2); g.add(nm);
  });
  g.add(at(piece('ceramic_pot', { h: 0.26 }, { uniform: true }), len * 0.14, 0.78, 0.02, 0.4)); g.add(at(piece('jug_01', { h: 0.2 }, { uniform: true }), len * 0.02, 0.78, -0.12, 2));
  return g;
}
// her chair: it has just been got up from (rocks: moved by mother.js)
export function rocker(mats) { const g = G(), r = G(); r.add(at(piece('Rockingchair_01', { h: 1.05 }, { uniform: true, tint: 0x4a3222 }), 0, 0, 0)); g.add(r); g.userData.rock = r; return g; }
export const sofa = () => { const g = G(); g.add(at(piece('sofa_02', { w: 1.75 }, { uniform: true }), 0, 0, 0.42)); return g; };
export const clock = () => { const g = G(); g.add(at(piece('mantel_clock_01', { w: 0.42 }, { uniform: true }), 0, 0, 0.14)); return g; };
export function range(mats) { // the stove she cooked on
  const g = G(), m = M(mats); g.add(at(piece('barrel_stove', { h: 0.86 }, { uniform: true }), 0, 0, 0.42)); g.add(at(mesh(geo('flue', () => new THREE.CylinderGeometry(0.075, 0.075, 2.2, 12)), m.iron), 0, 1.92, 0.3)); g.add(at(piece('ceramic_pot', { h: 0.3 }, { uniform: true }), 0.05, 0.86, 0.42)); return g;
}
export function kidBed(mats, who) {
  const g = G(), m = M(mats), f = piece('old_bed_frame', { w: 0.9, d: 1.9 }); g.add(f); g.add(at(mesh(box(0.8, 0.13, 1.76), m.linen), 0, 0.53, 0.01)); const q = mesh(box(0.84, 0.05, 1.05), surfaceCloth(mats)); g.add(at(q, 0.02, 0.61, 0.34, 0.03)); g.add(at(mesh(box(0.5, 0.09, 0.3), m.linen), 0, 0.63, -0.68, 0.06));
  const nm = writing(0.5, 0.16, (c, w, h) => hand(c, who, w * 0.08, h * 0.75, h * 0.8, 'rgba(210,196,160,.75)')); g.add(at(nm, 0, 0.3, 0.985)); return g;
}
const surfaceCloth = (mats) => (mats.quilt ||= std({ color: 0x5a4030, roughness: 1 }));
// pencil marks on the door frame. Eddie's stop at fourteen. John's never did
export function heightChart() {
  return writing(0.62, 2.9, (c, w, h) => {
    const y = (m) => h - (m / 2.9) * h, ln = (m, x, l, s, a = 0.8) => { c.strokeStyle = `rgba(22,18,14,${a})`; c.lineWidth = 3; c.beginPath(); c.moveTo(x, y(m)); c.lineTo(x + l, y(m) + (Math.sin(m * 40) * 3)); c.stroke(); hand(c, s, x + 6, y(m) - 7, 24, `rgba(22,18,14,${a})`, -0.03); };
    [[1.02, "Eddie '46"], [1.14, "'47"], [1.25, "'48"], [1.38, "'50"], [1.52, "'52"], [1.6, "'53"]].forEach(([m, s]) => ln(m, w * 0.06, w * 0.36, s)); hand(c, 'JOHN', w * 0.58, y(0.86), 34, 'rgba(22,18,14,.85)');
    [[0.98, "'46"], [1.1, "'47"], [1.21, "'48"], [1.33, "'50"], [1.49, "'52"], [1.58, "'53"], [1.8, "'60"]].forEach(([m, s]) => ln(m, w * 0.55, w * 0.34, s));
    [1.96, 2.04, 2.11, 2.17, 2.22, 2.27, 2.31, 2.35, 2.39, 2.43, 2.47, 2.51, 2.55, 2.59, 2.63, 2.67, 2.71, 2.75, 2.79, 2.83].forEach((m, i) => { c.strokeStyle = `rgba(${70 + i * 3},10,8,.9)`; c.lineWidth = 4; c.beginPath(); c.moveTo(w * 0.5, y(m) + Math.sin(i * 9) * 4); c.lineTo(w * (0.92 + Math.sin(i * 5) * 0.05), y(m)); c.stroke(); }); hand(c, "'98", w * 0.3, y(2.02), 34, 'rgba(92,10,8,.95)', -0.08);
  });
}
export const scrawl = (s, w = 1.7, col = 'rgba(70,8,6,.92)', size = 0.62) => writing(w, 0.34, (c, W, H) => { const n = Math.min(H * size, (W * 1.65) / s.length); hand(c, s, W * 0.03, H * 0.66, n, col, -0.015); }, 300);
export function bale(mats, rng) { const g = G(), m = surface('s3', 'f'); for (let i = 0; i < 1 + rng() * 2.4; i++) g.add(at(mesh(box(1.05, 0.44, 0.5), m), (rng() - 0.5) * 0.12, 0.22 + i * 0.44, (rng() - 0.5) * 0.1, (rng() - 0.5) * 0.25)); return g; }
export const bull = () => { const g = G(); g.add(at(piece('bull_head', { h: 0.8 }, { uniform: true }), 0, 1.45, 0.24)); return g; };

// ---------- the changing room ----------
// the shift before yours hung these up. Nobody has been back for them
export function suitOnHook(mats, rng) {
  const g = G(), m = M(mats), h = 1.98; g.add(at(mesh(geo('peg', () => new THREE.CylinderGeometry(0.012, 0.012, 0.12, 8).rotateX(Math.PI / 2)), m.iron, false), 0, h, 0.06));
  if (!hasArt('man.cloth')) return g;
  const I = ART.info.man, A = manMats(mats), src = ART.geo['man.cloth_lo'] || ART.geo['man.cloth'], k = rng() < 0.5; mats.emptySuit ||= {}; const q = (mats.emptySuit[k] ||= hang(src, I, k)); const s = mesh(q, k ? A.work : A.work2); s.position.set(0, h - 0.6, 0.1); s.rotation.set(0.02, (rng() - 0.5) * 0.5, (rng() - 0.5) * 0.05); g.add(s); return g;
}
function hang(src, I, k) { // an empty suit: the arms let fall, everything slack and flat
  const p = src.attributes.position, si = src.attributes.skinIndex, sw = src.attributes.skinWeight, P = new Float32Array(p.count * 3), v = new THREE.Vector3(), a = new THREE.Vector3(), o = new THREE.Vector3(), Mx = I.joints.map((n, j) => { const B = I.inv[j].clone().invert(), pos = new THREE.Vector3().setFromMatrixPosition(B), s = n.endsWith('L') ? 1 : -1; const t = new THREE.Matrix4(); if (n.startsWith('sh')) t.makeRotationZ(s * 0.06).setPosition(s * 0.14, 0.46, 0); else if (n.startsWith('el')) t.makeRotationZ(s * 0.03).setPosition(s * 0.155, 0.17, 0); else if (n.startsWith('hand')) t.makeTranslation(s * 0.16, -0.1, 0); else if (n.startsWith('hip')) t.makeTranslation(s * 0.075, -0.06, 0); else if (n.startsWith('knee')) t.makeTranslation(s * 0.08, -0.48, 0); else return new THREE.Matrix4(); void pos; return t.multiply(I.inv[j]); });
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); a.set(0, 0, 0); for (let c = 0; c < 4; c++) { const w = sw.getComponent(i, c); if (w) a.addScaledVector(o.copy(v).applyMatrix4(Mx[si.getComponent(i, c)]), w); } const f = Math.sin(a.y * 9 + (k ? 1 : 3)) * 0.018; P.set([a.x * 0.94 + f, a.y, a.z * 0.34 + Math.cos(a.y * 7) * 0.012], i * 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('uv', src.attributes.uv.isInterleavedBufferAttribute ? src.attributes.uv.clone() : src.attributes.uv); g.setIndex(Array.from(src.index.array)); g.computeVertexNormals(); g.userData.shared = true; return g;
}
export function bench(mats) { const g = G(), m = M(mats); g.add(at(mesh(box(1.7, 0.045, 0.32), surface('cellar')), 0, 0.45, 0)); for (const s of [-0.7, 0.7]) { g.add(at(mesh(box(0.05, 0.43, 0.28), m.iron), s, 0.215, 0)); } return g; }
export function shiftBoard() {
  const g = G(), b = writing(1.5, 1.0, (c, w, h) => {
    c.fillStyle = '#16201a'; c.fillRect(0, 0, w, h); c.strokeStyle = '#6a6250'; c.lineWidth = 10; c.strokeRect(5, 5, w - 10, h - 10); c.textAlign = 'center'; c.fillStyle = '#d8d0b8'; c.font = 'bold 40px "Courier New", monospace'; c.fillText('HOLLOW PINES MEATWORKS', w / 2, 62); c.font = 'bold 32px "Courier New", monospace'; c.fillText('NIGHT SHIFT', w / 2, 108); c.textAlign = 'left'; c.font = '30px "Courier New", monospace';
    ['HOLT', 'MARSH', 'KEANE', 'ODDIE', 'PRYCE', 'VOSS'].forEach((n, i) => { const y = 166 + i * 34; c.fillStyle = '#b8b098'; c.fillText(n, 60, y); c.fillText('CLOCKED IN', w * 0.42, y); c.strokeStyle = 'rgba(160,20,14,.9)'; c.lineWidth = 4; c.beginPath(); c.moveTo(52, y - 9 + Math.sin(i * 7) * 4); c.lineTo(w * 0.36, y - 11); c.stroke(); }); hand(c, 'YOU', 60, 166 + 6 * 34, 34, '#e8e0c8');
  }); g.add(at(b, 0, 1.75, 0.02)); return g;
}
export { makeCarcass, hangingChain, bucket, meatChunk, WALL_H };

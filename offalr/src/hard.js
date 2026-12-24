// Everything that isn't flesh, cloth or wall: painted steel, stainless, cast iron, enamel, plastic, rubber, timber.
// One shader lays the finish on in the order it happened: the metal, the paint, the paint knocked off the corners and
// rusting there, dirt in the angles and up from the floor, and blood. Nothing is unwrapped: the scans (tools/art/
// finish.py) are thrown on along whichever way a face looks, at real size, so a bolt and a boiler are equally sharp.
// A vertex carries (in `color`, which the baker keeps) how near an edge it is, how shut in it is, and extra blood.
import * as THREE from 'three';
import { surfTex } from './surf.js';

const HEAD = `
uniform sampler2D hA, hB, hRC, hPN, hRN;
#ifdef HARD_WELD
flat varying vec3 hTint; flat varying vec4 hK; flat varying vec4 hK2;
#else
uniform vec3 hTint; uniform vec4 hK; uniform vec4 hK2;
#endif
varying vec3 vHP; varying vec3 vHN; varying vec3 vHC; varying float vHY;
// one read along the way the face looks, not three blended: where two ways meet the choice is dithered, so nothing shows
vec2 hUV, hGX, hGY; vec3 hAX, hAY; float hLod;
void hPick(vec3 n){ vec3 a = abs(n); float d = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715)))) - 0.5; a.x += d * 0.22; a.z -= d * 0.22; 
  if (a.y > a.x && a.y > a.z) { hAX = vec3(1.0, 0.0, 0.0); hAY = vec3(0.0, 0.0, 1.0); } else if (a.x > a.z) { hAX = vec3(0.0, 0.0, 1.0); hAY = vec3(0.0, 1.0, 0.0); } else { hAX = vec3(1.0, 0.0, 0.0); hAY = vec3(0.0, 1.0, 0.0); }
  hUV = vec2(dot(vHP, hAX), dot(vHP, hAY)); vec3 gx = dFdx(vHP), gy = dFdy(vHP); hGX = vec2(dot(gx, hAX), dot(gx, hAY)); hGY = vec2(dot(gy, hAX), dot(gy, hAY)); hLod = 0.5 * log2(max(min(dot(hGX, hGX), dot(hGY, hGY)) * 4.0, max(dot(hGX, hGX), dot(hGY, hGY)) * 0.6) + 1e-12) + 9.4; } // (1024 across; sharper than strictly right when it runs away from you)
vec4 h2(sampler2D t, float k, float o){ return textureLod(t, hUV * k + o, hLod + log2(k)); }
float hRough, hMetal, hOcc; vec3 hCol; vec2 hBump;`;
const LAYERS = `
{ hPick(vHN); vec4 a = h2(hA, 0.9, 0.0), b = h2(hB, 1.17, 0.31); float big = h2(hB, 0.21, 0.7).b, fine = a.b;
  float edge = vHC.r, shut = vHC.g, low = smoothstep(0.55, 0.0, vHY);
  float wear = hK.x, rusty = hK.y, dirt = hK.z, gore = hK.w, metalBase = hK2.x, roughBase = hK2.y, detail = hK2.z, under = hK2.w;
  vec3 col = hTint * (1.0 + (mix(a.r, b.r, metalBase) - 0.5) * detail); float ro = roughBase + (mix(a.g, b.g, metalBase) - 0.45) * mix(0.45, 0.62, metalBase), me = metalBase; vec3 rust = h2(hRC, 1.0, 0.0).rgb;
  float worn = edge * 0.52 + shut * 0.10 + low * 0.10 + (big - 0.5) * 0.30 + fine * 0.62, cut = 1.12 - wear * 0.36; // 1: gone; the pattern is a real sheet's
  float chip = smoothstep(cut, cut + 0.035, worn), halo = smoothstep(cut - 0.13, cut, worn) * (1.0 - chip), bare = smoothstep(cut + 0.05, cut + 0.12, worn) * edge; 
  if (metalBase < 0.5) { col = mix(col, col * mix(vec3(0.62, 0.45, 0.34), vec3(1.0), 0.25), halo * under); vec3 un = mix(rust, vec3(0.34, 0.33, 0.32), bare * (1.0 - rusty)); col = mix(col, mix(hTint * 0.32, un, under), chip); ro = mix(ro, mix(0.86, 0.42, bare * (1.0 - rusty)), chip * under); me = mix(me, bare * (1.0 - rusty) * 0.85, chip * under); }
  else { float r = smoothstep(1.02 - rusty * 0.72, 1.12 - rusty * 0.72, fine * 0.6 + shut * 0.45 + low * 0.18 + (big - 0.5) * 0.7); col = mix(col, rust, r); ro = mix(ro, 0.88, r); me = mix(me, 0.05, r); col *= 1.0 + edge * 0.22 * (1.0 - r); ro -= edge * 0.1 * (1.0 - r); chip = r; }
  float up = max(vHN.y, 0.0), g = smoothstep(0.30, 1.0, shut * 0.95 + low * 0.45 + up * 0.10 + b.b * 0.26 + (big - 0.5) * 0.34) * dirt; vec3 mud = vec3(0.034, 0.026, 0.018) * (0.7 + b.b); col = mix(col * mix(vec3(1.0), vec3(0.72, 0.66, 0.56), min(1.0, g * 2.2)), mud, g * 0.86); ro = mix(ro + g * 0.18, 0.80, g); me *= 1.0 - g * 0.8;
  float G = hK.w + vHC.b; if (G > 0.001) { // blood: thrown, then run: soft pools of it with a thin stained edge, and long drips below
    float bn = texture2D(hB, vec2((vHP.x + vHP.z) * 0.52 + 0.2, vHP.y * 0.41)).b, bn2 = h2(hB, 0.81, 0.11).b, run = texture2D(hB, vec2((vHP.x + vHP.z) * 3.1, vHP.y * 0.10 + 0.13)).b, k = bn * 0.50 + bn2 * 0.28 + mix(run, 0.6, up) * 0.34, t = 1.06 - G * 0.62;
    float film = smoothstep(t - 0.10, t + 0.02, k), thick = smoothstep(t, t + 0.16, k); vec3 stain = col * vec3(0.42, 0.075, 0.06) + vec3(0.02, 0.001, 0.001), deep = mix(vec3(0.115, 0.006, 0.005), vec3(0.035, 0.002, 0.002), thick);
    col = mix(col, mix(stain, deep, smoothstep(0.15, 0.7, film)), film * 0.94); ro = mix(ro, mix(0.55, 0.24 + 0.25 * b.b, thick), film); me *= 1.0 - film; chip *= 1.0 - film; }
  hCol = col; hRough = clamp(ro, 0.06, 1.0); hMetal = clamp(me, 0.0, 1.0) * 0.84; /* some dirt in the metal: it never goes quite black in the dark */ hOcc = 1.0 - shut * 0.8;
  vec4 pn = h2(hPN, 0.9, 0.0), rn = chip > 0.01 ? h2(hRN, 1.0, 0.0) : vec4(0.5); hBump = mix(mix(pn.rg - 0.5, vec2(pn.b - 0.5), metalBase * 0.8) * mix(0.55, 0.8, metalBase), (rn.rg - 0.5) * 1.5, chip);
}`;
let shared = null;
const low = (n) => { const t = surfTex(n); t.anisotropy = 4; return t; };
const maps = () => (shared ||= { hA: { value: low('hard_a') }, hB: { value: low('hard_b') }, hRC: { value: low('hard_rc') }, hPN: { value: low('hard_pn') }, hRN: { value: low('hard_rn') } });
// kind: what it is made of. o: { color, wear, rust, dirt, gore, rough }
const KIND = { // metal, roughness, detail, what's under the finish (1: steel that rusts; 0: more of the same), and the usual wear, rust, dirt
  paint: [0, 0.46, 1.1, 1, 1.0, 0.75, 0.8], enamel: [0, 0.16, 0.5, 1, 0.55, 0.9, 0.7], steel: [1, 0.30, 0.5, 1, 0.6, 0.12, 0.75], iron: [1, 0.52, 0.9, 1, 0.8, 0.45, 0.85], galv: [1, 0.44, 0.9, 1, 0.8, 0.3, 0.8], brass: [1, 0.30, 0.8, 1, 0.5, 0.05, 0.9], plastic: [0, 0.42, 0.35, 0, 0.5, 0, 0.8], rubber: [0, 0.78, 0.6, 0, 0.6, 0, 0.7], wood: [0, 0.62, 1.4, 0, 0.9, 0, 0.9],
};
export function finish(kind, color, o = {}) {
  return THREE.ownRandom(() => {
    const [metal, rough, detail, under, wear, rust, dirt] = KIND[kind], m = new THREE.MeshStandardMaterial({ color, roughness: 1, metalness: 1, envMapIntensity: metal ? 2.1 : 1.0, side: o.side ?? THREE.FrontSide });
    const u = { hTint: { value: m.color }, hK: { value: new THREE.Vector4(o.wear ?? wear, o.rust ?? rust, o.dirt ?? dirt, THREE.gore && THREE.gore.less ? 0 : o.gore ?? 0) }, hK2: { value: new THREE.Vector4(metal, o.rough ?? rough, detail, under) } };
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, maps(), u);
      sh.vertexShader = sh.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 color;\nvarying vec3 vHP; varying vec3 vHN; varying vec3 vHC; varying float vHY;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvHP = position * vec3(length(modelMatrix[0].xyz), length(modelMatrix[1].xyz), length(modelMatrix[2].xyz)); vHN = normal; vHC = color; vHY = (modelMatrix * vec4(position, 1.0)).y;');
      sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\n' + HEAD).replace('#include <map_fragment>', LAYERS + '\ndiffuseColor.rgb = hCol;').replace('#include <roughnessmap_fragment>', 'float roughnessFactor = hRough;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = hMetal;')
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{ vec3 q0 = dFdx(-vViewPosition), q1 = dFdy(-vViewPosition); // the two ways the scan runs across this face, in view space
  vec3 r1 = cross(q1, normal), r2 = cross(normal, q0); float det = dot(q0, r1), sg = sign(det); vec2 uv0 = hGX, uv1 = hGY;
  vec3 T = r1 * uv0.x + r2 * uv1.x, B = r1 * uv0.y + r2 * uv1.y; float im = max(dot(T, T), dot(B, B)); if (im > 0.0) { float k = sg * inversesqrt(im); normal = normalize(normal + (T * hBump.x + B * hBump.y) * k * 1.4); } }`)
        .replace('#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse *= hOcc; reflectedLight.indirectSpecular *= hOcc;');
    };
    m.customProgramCacheKey = () => 'hard'; m.userData.shared = true; m.userData.hard = kind; m.userData.hv = () => { const k = u.hK.value, j = u.hK2.value, q = (v, r) => Math.max(0, Math.min(255, Math.round((v / r) * 255))); return [[Math.sqrt(m.color.r), Math.sqrt(m.color.g), Math.sqrt(m.color.b), 0].map((v) => q(v, 1)), [q(k.x, 2), q(k.y, 2), q(k.z, 2), q(k.w, 1)], [q(j.x, 1), q(j.y, 1), q(j.z, 2), q(j.w, 1)]]; }; m.shininess = 30; m.specular = new THREE.Color(0x111111); m.clone = () => { const q = finish(kind, color, o); q.color.copy(m.color); q.userData.shared = false; return q; }; return m;
  });
}

// all the finishes in one: what each part is made of is carried by its own vertices (the baker writes it), so a block of
// machinery is a single draw whatever colours it's painted
const welded = {};
export function weldedHard(side) {
  return (welded[side] ||= THREE.ownRandom(() => { const m = finish('steel', 0xffffff, { side }), was = m.onBeforeCompile; m.defines = { ...m.defines, HARD_WELD: '' }; m.envMapIntensity = 1.6;
    m.onBeforeCompile = (sh) => { was(sh); sh.vertexShader = sh.vertexShader.replace('attribute vec3 color;', 'attribute vec3 color; attribute vec4 hvT, hvA, hvB;\nflat varying vec3 hTint; flat varying vec4 hK; flat varying vec4 hK2;').replace('vHC = color;', 'vHC = color; hTint = hvT.rgb * hvT.rgb; hK = hvA * vec4(2.0, 2.0, 2.0, 1.0); hK2 = hvB * vec4(1.0, 1.0, 2.0, 1.0);'); };
    m.customProgramCacheKey = () => 'hardweld'; m.userData.weld = true; return m; }));
}

// the remaster's finish, or the classic look's own material
export const hard = (kind, color, o, old) => (THREE.REMASTERED ? finish(kind, color, o) : old());

// ---------- plain shapes, made properly ----------
// a box with its edges broken: same size, same place; `color` says how near an edge each vertex is
const ring = (h) => { const r = Math.min(0.014, h * 0.22), e = Math.min(0.035, h * 0.55); return [[-h, 1, 1], [-h + r, 0, 0.72], [-h + Math.max(e, r * 1.6), 0, 0], [h - Math.max(e, r * 1.6), 0, 0], [h - r, 0, 0.72], [h, -1, 1]]; };
export function hardBox(w, h, d) {
  const S = [w / 2, h / 2, d / 2], R = Math.min(0.014, Math.min(...S) * 0.3), P = [], N = [], C = [], U = [], I = [], v = [0, 0, 0], n = [0, 0, 0];
  for (const [a, b, c, s] of [[2, 1, 0, 1], [2, 1, 0, -1], [0, 2, 1, 1], [0, 2, 1, -1], [0, 1, 2, 1], [0, 1, 2, -1]]) {
    const A = ring(S[a]), B = ring(S[b]), o = P.length / 3;
    B.forEach(([y, , ey]) => A.forEach(([x, , ex]) => {
      v[a] = x; v[b] = y; v[c] = s * S[c]; for (let k = 0; k < 3; k++) { const q = S[k] - R; n[k] = Math.max(-q, Math.min(q, v[k])); } let dx = v[0] - n[0], dy = v[1] - n[1], dz = v[2] - n[2]; const l = Math.hypot(dx, dy, dz) || 1; dx /= l; dy /= l; dz /= l;
      P.push(n[0] + dx * R, n[1] + dy * R, n[2] + dz * R); N.push(dx, dy, dz); C.push(Math.max(ex, ey), 0, 0); U.push((x / S[a]) * 0.5 + 0.5, (y / S[b]) * 0.5 + 0.5);
    }));
    const f = (a === 0 && c === 2 ? 1 : a === 2 ? -1 : -1) * s; for (let j = 0; j < 5; j++) for (let i = 0; i < 5; i++) { const q = o + j * 6 + i; if (f > 0) I.push(q, q + 1, q + 7, q, q + 7, q + 6); else I.push(q, q + 7, q + 1, q, q + 6, q + 7); }
    // the pictures some boxes carry read the same way round as on three's own box
    if ((c === 0 && s > 0) || (c === 2 && s < 0)) for (let k = o; k < o + 36; k++) U[k * 2] = 1 - U[k * 2]; if (c === 1 && s > 0) for (let k = o; k < o + 36; k++) U[k * 2 + 1] = 1 - U[k * 2 + 1];
  }
  return pack(P, N, U, C, I);
}
const pack = (P, N, U, C, I) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3)); g.setIndex(I); return g; };
// a cylinder or a cone with its rims broken
export function hardCyl(r0, r1, h, seg) {
  const b = Math.min(0.01, h * 0.2, Math.max(r0, r1) * 0.18), e = Math.min(0.04, h * 0.3), P = [], N = [], U = [], C = [], I = [], H = h / 2, sl = (r1 - r0) / h, nl = Math.hypot(1, sl);
  const rows = []; const cap = (r, y, s) => { if (r < 1e-4) return []; const i = Math.min(0.035, r * 0.5); return [[0, y, 0, s, 0], [r - i, y, 0, s, 0], [r - b, y, 0, s, 0.75], [r - b * 0.3, y - s * b * 0.3, 0.7, 0.7 * s, 1]]; };
  const top = cap(r0, H, 1), bot = cap(r1, -H, -1).reverse(), side = [[r0 + sl * b, H - b, 1 / nl, sl / nl, 0.75], [r0 + sl * e, H - e, 1 / nl, sl / nl, 0], [r1 - sl * e, -H + e, 1 / nl, sl / nl, 0], [r1 - sl * b, -H + b, 1 / nl, sl / nl, 0.75]]; rows.push(...top, ...side, ...bot);
  rows.forEach(([r, y, nr, ny, ed], j) => { const c = j < top.length - 1 || j >= top.length + side.length + (bot.length ? 1 : 0); for (let i = 0; i <= seg; i++) { const a = (i / seg) * Math.PI * 2, s = Math.sin(a), k = Math.cos(a), R = Math.max(r0, r1); P.push(r * s, y, r * k); N.push(nr * s, ny, nr * k); C.push(ed, 0, 0); if (c) U.push((k * r) / R * 0.5 + 0.5, (s * r) / R * 0.5 * Math.sign(y) + 0.5); else U.push(i / seg, y / h + 0.5); } });
  for (let j = 0; j < rows.length - 1; j++) for (let i = 0; i < seg; i++) { const q = j * (seg + 1) + i, t = q + seg + 1; if (rows[j][0] > 1e-6) I.push(q, t, q + 1); if (rows[j + 1][0] > 1e-6) I.push(t, t + 1, q + 1); }
  return pack(P, N, U, C, I);
}

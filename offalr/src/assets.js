// Bought-in art: free CC0 models and photo textures from Poly Haven (polyhaven.com), made by the artists named in
// offalr/assets/CREDITS.md. Everything here is loaded once, before the game starts (boot.js), so the props and the
// surface painters can use it synchronously. The single-file build carries the files inline (window.OFFAL_ASSETS);
// the dev server reads them from offalr/assets/.
import * as THREE from 'three';
import { LOWER } from './lower.js';
import { GLTFLoader } from '../../vendor/three/examples/jsm/loaders/GLTFLoader.js';

export const MODELS = ['metal_office_desk', 'SchoolChair_01', 'wheelchair_01', 'metal_tool_chest', 'barrel_03', 'cardboard_box_01',
  'hanging_industrial_lamp', 'bolt_cutters_01', 'old_bed_frame', 'tool_cart', 'potted_plant_02', 'wooden_table_02', 'wooden_ladder',
  'worn_metal_rack', 'old_drill_press', 'barrel_stove', 'wooden_military_crate', 'power_box_01', 'wooden_bucket_01',
  'old_military_compressor', 'caged_hanging_light', 'exterior_aircon_unit', 'brass_candleholders',
  'vintage_wooden_drawer_01', 'Rockingchair_01', 'wooden_bookshelf_worn', 'ceramic_pot', 'jug_01', 'Lantern_01', 'painted_wooden_chair_01'];
export const PHOTOS = ['concrete_floor_damaged_01', 'rough_concrete', 'dirty_tiles', 'dark_brick_wall', 'damaged_concrete_floor',
  'dirty_carpet', 'decrepit_wallpaper', 'painted_worn_brick', 'hangar_concrete_floor', 'herringbone_parquet',
  'long_white_tiles', 'painted_concrete', 'old_linoleum_flooring_01', 'concrete_block_wall', 'red_brick', 'concrete_wall_004',
  'box_profile_metal_sheet', 'corrugated_iron', 'corrugated_iron_02', 'rusty_corrugated_iron', 'dark_paneled_wood',
  'white_plaster_rough_01', 'wood_textured_concrete', 'terracotta_floor_tiles', 'dirty_concrete', 'concrete_wall_008',
  'anti_slip_concrete', 'acg_Tiles107', 'acg_Tiles074', 'acg_OfficeCeiling001', 'acg_Wallpaper001A', 'acg_MetalWalkway014',
  'acg_ThatchedRoof002A', 'acg_DiamondPlate009'];

const url = (f) => (globalThis.OFFAL_ASSETS && globalThis.OFFAL_ASSETS[f]) || 'assets/' + f;
const models = {}, photos = {};
const KEEP = ['position', 'normal', 'uv']; // what the baker can weld (bake.js)

const flat = (a) => { if (!a.isInterleavedBufferAttribute && !a.normalized && a.array instanceof Float32Array) return a; const s = a.itemSize, o = new Float32Array(a.count * s); for (let i = 0; i < a.count; i++) { o[i * s] = a.getX(i); if (s > 1) o[i * s + 1] = a.getY(i); if (s > 2) o[i * s + 2] = a.getZ(i); } return new THREE.BufferAttribute(o, s); };

// one model: every mesh in it baked into its own space, its materials made the kind this look uses
function prepare(scene) {
  scene.updateMatrixWorld(true);
  const parts = [], mats = new Map();
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const g = o.geometry.clone().applyMatrix4(o.matrixWorld);
    for (const n of Object.keys(g.attributes)) if (!KEEP.includes(n)) g.deleteAttribute(n); else g.setAttribute(n, flat(g.attributes[n])); // (the baker only welds plain arrays: left as they come, every carton on B10 was a draw of its own)
    if (!g.attributes.normal) g.computeVertexNormals();
    g.userData.shared = true; // (kept from floor to floor: the level teardown leaves it alone)
    const src = o.material;
    let m = mats.get(src);
    if (!m) {
      const tex = [src.map, src.normalMap, src.roughnessMap, src.metalnessMap, src.aoMap].filter(Boolean);
      for (const t of tex) { t.anisotropy = 4; t.userData.floorOnly = false; }
      if (THREE.REMASTERED) {
        m = src;
        m.envMapIntensity = 0.6;
      } else { // Classic: the same shading model as everything else on the floor, pixels kept sharp like its paint
        for (const t of tex) { t.magFilter = THREE.NearestFilter; t.needsUpdate = true; }
        m = new THREE.MeshPhongMaterial({ map: src.map || null, normalMap: src.normalMap || null, color: src.color, shininess: 18, specular: 0x1a1a1a, side: src.side, transparent: src.transparent, alphaTest: src.alphaTest });
      }
      m.userData.shared = true;
      mats.set(src, m);
    }
    parts.push({ geo: g, mat: m, name: o.name });
  });
  const box = new THREE.Box3();
  for (const p of parts) { p.geo.computeBoundingBox(); box.union(p.geo.boundingBox); }
  return { parts, box };
}

export function loadAssets() {
  const loader = new GLTFLoader();
  const jobs = MODELS.map((n) => loader.loadAsync(url(`models/${n}.glb`)).then((g) => { models[n] = prepare(g.scene); }, (e) => globalThis.console.warn('asset', n, e)));
  if (!THREE.REMASTERED) for (const n of PHOTOS) jobs.push(new Promise((ok) => {
    const img = new globalThis.Image();
    img.onload = () => { photos[n] = img; ok(); };
    img.onerror = () => { globalThis.console.warn('asset', n); ok(); };
    img.src = url(`textures/${n}.jpg`);
  }));
  if (THREE.REMASTERED) jobs.push(loader.loadAsync(url('models/_light.glb')).then((g) => prepare(g.scene), () => null)); // the same scans, light, for across the room
  return Promise.all(jobs).then((r) => { const l = r[r.length - 1]; if (THREE.REMASTERED && l) for (const p of l.parts) { const [n, k] = p.name.split('__'); if (models[n] && models[n].parts[+k]) LOWER.set(models[n].parts[+k].geo, p.geo); } });
}

export const hasModel = (n) => !!models[n];
export const photo = (n) => photos[n] || null;

// a copy of a model as a Group, origin at the middle of its footprint on the floor. size {w, h, d}: stretched to fit
// those (any left out follow the others); uniform: scaled evenly to the tightest of them. Ids from the remaster's own stream
export function model(n, size = null, { uniform = false, cast = true, ground = true, tint = null } = {}) {
  const M = models[n];
  if (!M) return null;
  const mat = (m) => (tint === null ? m : tinted(m, tint));
  return THREE.ownRandom(() => {
    const g = new THREE.Group(), s = M.box.getSize(new THREE.Vector3()), c = M.box.getCenter(new THREE.Vector3());
    const k = new THREE.Vector3(1, 1, 1);
    if (size) {
      const r = { x: size.w && size.w / s.x, y: size.h && size.h / s.y, z: size.d && size.d / s.z };
      const given = Object.values(r).filter(Boolean);
      const fill = uniform ? Math.min(...given) : given.reduce((a, b) => a + b, 0) / given.length;
      k.set(uniform ? fill : r.x || fill, uniform ? fill : r.y || fill, uniform ? fill : r.z || fill);
    }
    for (const p of M.parts) {
      const o = new THREE.Mesh(p.geo, mat(p.mat));
      o.castShadow = cast; o.receiveShadow = true;
      o.scale.copy(k);
      o.position.set(-c.x * k.x, ground ? -M.box.min.y * k.y : -c.y * k.y, -c.z * k.z);
      g.add(o);
    }
    g.userData.asset = n;
    return g;
  });
}

// the same material with its colour map turned to grey and dyed (a red drum from a blue one); made once per colour
const dyed = new Map();
function tinted(m, hex) {
  const key = m.uuid + hex.toString(16);
  if (dyed.has(key)) return dyed.get(key);
  let out = m;
  const img = m.map && m.map.image;
  if (img && img.width) {
    const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
    const g = c.getContext('2d'); g.drawImage(img, 0, 0);
    const id = g.getImageData(0, 0, c.width, c.height), d = id.data, col = new THREE.Color(hex);
    const r = col.r * 255, gg = col.g * 255, b = col.b * 255;
    for (let i = 0; i < d.length; i += 4) {
      const l = Math.min(1, (d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11) / 255 * 2.2);
      d[i] = r * l; d[i + 1] = gg * l; d[i + 2] = b * l;
    }
    g.putImageData(id, 0, 0);
    THREE.ownRandom(() => {
      const t = new THREE.CanvasTexture(c);
      t.colorSpace = THREE.SRGBColorSpace; t.flipY = m.map.flipY; t.wrapS = m.map.wrapS; t.wrapT = m.map.wrapT;
      t.magFilter = m.map.magFilter; t.anisotropy = m.map.anisotropy; t.userData.floorOnly = false;
      out = m.clone(); out.map = t; out.userData.shared = true;
    });
  }
  dyed.set(key, out);
  return out;
}

// a photo texture drawn into one of the surface painters' canvases: tiled every `tile` units across x0..x0+w,
// y0..y0+h, then shaded towards rgb by `tint` (0 none .. 1 all) and lightened/darkened by `light` (1 as is)
export function paintPhoto(g, n, x0, y0, w, h, { tile = 256, tint = 0, rgb = '0,0,0', light = 1, alpha = 1, gray = 0 } = {}) {
  const img = photos[n];
  if (!img) return false;
  g.save();
  g.beginPath(); g.rect(x0, y0, w, h); g.clip();
  g.globalAlpha = alpha;
  if (gray) g.filter = `grayscale(${gray})`;
  for (let y = y0; y < y0 + h; y += tile) for (let x = x0; x < x0 + w; x += tile) g.drawImage(img, x, y, tile, tile);
  g.filter = 'none';
  g.globalAlpha = 1;
  if (light < 1) { g.fillStyle = `rgba(0,0,0,${1 - light})`; g.fillRect(x0, y0, w, h); }
  else if (light > 1) { g.fillStyle = `rgba(255,255,255,${Math.min(1, light - 1)})`; g.fillRect(x0, y0, w, h); }
  if (tint > 0) { g.globalCompositeOperation = 'multiply'; g.fillStyle = `rgba(${rgb},${tint})`; g.fillRect(x0, y0, w, h); g.globalCompositeOperation = 'source-over'; }
  g.restore();
  return true;
}

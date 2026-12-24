// What can be seen from where you stand. The floors are grids, so a fan of rays from your eye finds every tile in
// sight; whatever stands wholly on tiles that aren't is taken out of every pass (the picture, the mirror, the torch's
// shadows) and out of the matrix updates until you come round the corner. And what is across the room is drawn from
// its light copy (LOWER: bodies.js, props.js). The walls, floors and ceilings themselves are left alone: they are cheap.
import * as THREE from 'three';
import { LOWER } from './lower.js';

const T = 2, REACH = 21, RAYS = 540, NEAR = 5.5;
const _b = new THREE.Box3(), _c = new THREE.Vector3();
export class Vis {
  constructor(L, group, lodOnly = false) { // (B10's hall is open: nothing there hides anything, but far things still go light)
    this.lodOnly = lodOnly;
    this.L = L; this.items = []; this.heavy = []; this.seen = new Uint8Array(L.W * L.H); this.at = null; this.on = true; this.stats = [0, 0];
    const add = (o) => {
      if (o.isLight || o.isPoints) return;
      if (!o.isMesh && o.children.length > 60) { for (const c of o.children) add(c); return; }
      _b.setFromObject(o); if (_b.isEmpty()) return;
      const x0 = Math.floor((_b.min.x + 0.05) / T), x1 = Math.floor((_b.max.x - 0.05) / T), z0 = Math.floor((_b.min.z + 0.05) / T), z1 = Math.floor((_b.max.z - 0.05) / T);
      if ((x1 - x0) * (z1 - z0) > 150 || x1 - x0 > 16 || z1 - z0 > 16) return;
      const meshes = []; o.traverse((m) => { if (m.isMesh || m.isPoints || m.isSprite) meshes.push(m); });
      this.items.push({ o, meshes, x0: Math.max(0, x0), x1: Math.min(L.W - 1, x1), z0: Math.max(0, z0), z1: Math.min(L.H - 1, z1), hid: false, mask: null });
    };
    group.updateMatrixWorld(true);
    if (!lodOnly) for (const o of group.children) add(o);
    group.traverse((m) => { if (!m.isMesh || !LOWER.has(m.geometry)) return; const box = new THREE.Box3().setFromObject(m); this.heavy.push({ m, hi: m.geometry, lo: LOWER.get(m.geometry), box, p: box.getCenter(new THREE.Vector3()), body: !m.material.userData.hard, far: false }); });
  }
  look(x, z) {
    const { grid, W, H } = this.L, s = this.seen; s.fill(0);
    for (let i = 0; i < RAYS; i++) {
      const a = (i / RAYS) * Math.PI * 2, dx = Math.cos(a) * 0.5, dz = Math.sin(a) * 0.5; let px = x, pz = z;
      for (let k = 0; k < REACH * 4; k++) { const tx = (px / T) | 0, tz = (pz / T) | 0; if (px < 0 || pz < 0 || tx >= W || tz >= H) break; const j = tz * W + tx; s[j] = 1; if (!grid[j]) break; px += dx; pz += dz; }
    }
    // one tile more all round: what leans round a corner, what stands in a doorway
    const d = this.wide || (this.wide = new Uint8Array(W * H)); d.fill(0);
    for (let z1 = 0; z1 < H; z1++) for (let x1 = 0; x1 < W; x1++) if (s[z1 * W + x1]) for (let b = -1; b <= 1; b++) for (let c = -1; c <= 1; c++) { const u = x1 + c, v = z1 + b; if (u >= 0 && v >= 0 && u < W && v < H) d[v * W + u] = 1; }
  }
  update(cam) {
    cam.getWorldPosition(_c);
    if (this.at && Math.hypot(this.at.x - _c.x, this.at.z - _c.z) < 0.3) return;
    this.at = { x: _c.x, z: _c.z }; if (!this.lodOnly) this.look(_c.x, _c.z);
    const { W } = this.L, d = this.wide; let hid = 0;
    for (const it of this.items) {
      let v = !this.on; for (let z = it.z0; z <= it.z1 && !v; z++) for (let x = it.x0; x <= it.x1; x++) if (d[z * W + x]) { v = true; break; }
      if (!v) hid++; if (v !== it.hid) continue;
      this.set(it, !v);
    }
    for (const h of this.heavy) { const b = h.box, r = Math.hypot(Math.max(b.min.x - _c.x, 0, _c.x - b.max.x), Math.max(b.min.z - _c.z, 0, _c.z - b.max.z)), far = h.far ? r > NEAR - 0.6 : r > NEAR; if (far !== h.far) { h.far = far; h.m.geometry = far ? h.lo : h.hi; } }
    this.stats = [this.items.length - hid, this.items.length];
  }
  set(it, hide) {
    it.hid = hide; it.o.matrixWorldAutoUpdate = !hide;
    if (hide) it.mask = it.meshes.map((m) => { const k = m.layers.mask; m.layers.mask = 0; return k; }); else { it.meshes.forEach((m, i) => { m.layers.mask = it.mask[i] || 1; }); it.mask = null; }
  }
  showAll() { for (const it of this.items) if (it.hid) this.set(it, false); this.at = null; }
}

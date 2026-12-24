// What a plant collects on its walls and in its corners over fifty years. Laid out once the floor and its puzzles are in,
// on wall nobody else wanted, from its own dice (the floor's never move). Everything here keeps within a hand of the
// wall or is overhead, so there is nothing to walk into, and all of it is welded into the floor by the baker.
import * as THREE from 'three';
import { tileCenter } from './level.js';
import { TILE, WALL_H } from './config.js';
import { machine, hasMachine } from './machines.js';
import { makeRng } from './rng.js';

// what hangs where, and how often. [name, weight, width in m, colours]
const POOL = {
  plant: [['conduit', 5, 0.3], ['extinguisher', 2, 0.4], ['wallfan', 2, 0.8], ['cratestack', 4, 0.7], ['mopbucket', 2, 0.6], ['knifeboard', 3, 1.1], ['wallshelf', 3, 1.1], ['noticeframe', 1, 0.8]],
  processing: [['conduit', 4, 0.3], ['extinguisher', 2, 0.4], ['wallfan', 2, 0.8], ['cratestack', 6, 0.7], ['mopbucket', 2, 0.6], ['knifeboard', 4, 1.1], ['wallshelf', 2, 1.1]],
  freezer: [['conduit', 3, 0.3], ['cratestack', 6, 0.7], ['wallfan', 4, 0.8], ['extinguisher', 1, 0.4]],
  morgue: [['radiator', 5, 0.9], ['conduit', 4, 0.3], ['extinguisher', 2, 0.4], ['mopbucket', 3, 0.6], ['wallshelf', 2, 1.1], ['noticeframe', 2, 0.8]],
  offices: [['radiator', 4, 0.9], ['conduit', 4, 0.3], ['cratestack', 3, 0.7], ['mopbucket', 2, 0.6], ['wallshelf', 4, 1.1], ['extinguisher', 2, 0.4]],
  sewer: [['conduit', 5, 0.3], ['extinguisher', 1, 0.4]],
};
const DUCTS = new Set(['plant', 'processing', 'freezer', 'morgue', 'offices']);
export function dressFloor(L, B, mats, D) {
  if (!THREE.REMASTERED || !hasMachine('conduit') || !B.freeWalls) return;
  const rng = makeRng(((L.seed ^ 0x3c6ef372) >>> 0) + L.depth), pool = POOL[L.theme] || POOL.plant, total = pool.reduce((a, p) => a + p[1], 0), byRoom = new Map(), low = (x, y) => (L.crawl && L.crawl[y * L.W + x]) || (L.hall && !(L.region && L.region[y * L.W + x])); // (the big hall has its own dressing)
  for (const s of B.freeWalls()) { const k = s[3] ?? -1; if (low(s[0], s[1])) continue; if (!byRoom.has(k)) byRoom.set(k, []); byRoom.get(k).push(s); }
  const put = (name, x, y, [dx, dy], off = 0, swap = null) => { const m = machine(mats, name, swap); m.position.set(tileCenter(x) + dx * (TILE / 2 - 0.012) - dy * off, 0, tileCenter(y) + dy * (TILE / 2 - 0.012) + dx * off); m.rotation.y = Math.atan2(-dx, -dy); B.group.add(m); return m; };
  const pick = () => { let r = rng() * total; for (const p of pool) if ((r -= p[1]) <= 0) return p; return pool[0]; };
  for (const [ri, walls] of byRoom) {
    const room = L.rooms[ri], n = Math.min(room ? 7 : 9, Math.round(walls.length / (room ? 2.3 : 5))), seen = {}, list = rng.shuffle(walls.slice()); let k = 0;
    for (const [x, y, d] of list) { if (k >= n) break; const p = pick(); if ((seen[p[0]] || 0) >= (p[0] === 'conduit' || p[0] === 'cratestack' ? 3 : 1)) continue; if (!room && ['cratestack', 'mopbucket', 'knifeboard', 'wallshelf'].includes(p[0]) && rng() < 0.75) continue; seen[p[0]] = (seen[p[0]] || 0) + 1; k++; put(p[0], x, y, d, (rng() - 0.5) * (TILE - p[2] - 0.3), p[0] === 'cratestack' ? (rng() < 0.4 ? { blue: 'greyp', red: 'bluep' } : { blue: 'bluep', red: 'redp' }) : null); }
    if (!room || ri === 0) continue;
    // air: a duct down the long side of anything bigger than a cupboard
    if (DUCTS.has(L.theme) && room.w * room.h >= 12 && !(L.low && L.low[room.y * L.W + room.x])) { const along = room.w >= room.h, len = (along ? room.w : room.h) * TILE - 0.1, m = Math.round(len / 1.2), side = rng() < 0.5, c = (along ? room.x : room.y) * TILE + 0.05; for (let i = 0; i < m; i++) for (const q of i % 3 === 1 ? ['duct', 'ductgrille'] : ['duct']) { const g = machine(mats, q), a = c + (i + 0.5) * (len / m), b = side ? (along ? room.y : room.x) * TILE + 0.55 : (along ? room.y + room.h : room.x + room.w) * TILE - 0.55; g.position.set(along ? a : b, WALL_H - 0.34, along ? b : a); if (!along) g.rotation.y = Math.PI / 2; g.scale.x = q === 'duct' ? len / m / 1.2 : 1; g.traverse((o) => { o.castShadow = false; }); B.group.add(g); } }
    if (room.w * room.h >= 9 && L.theme !== 'sewer' && rng() < 0.7) { const g = machine(mats, 'floordrain'); g.position.set((room.x + 1 + Math.floor(rng() * (room.w - 2)) + 0.5) * TILE, -0.003, (room.y + 1 + Math.floor(rng() * (room.h - 2)) + 0.5) * TILE); g.traverse((o) => { o.castShadow = false; }); B.group.add(g); }
  }
}

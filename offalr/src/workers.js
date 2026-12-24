// THE SHIFT. The dead still work here. They walk the halls and go through the motions at whatever wall they've stopped
// at, and mostly they don't mind you. But a light in the face, running past, a hand on them, cutting one of their own
// open where they can see it: they stop, and turn, and look. Leave off, and they go back to it. Don't, and one comes at
// you, screaming, and the screaming is what brings him. They can kill you, if you stand there and let them. Some of
// them (the ones that twitch) need very little. When he walks by, they put their heads down.
// Walk among them, slowly, with your torch off, and he takes you for one of them for a while.
import * as THREE from 'three';
import { findPathNav, lineOfSight, collide, randomFloorNear, groundAt } from './level.js';
import { ART, hasArt, man, openMan, goreAt } from './bodies.js';
import { mic } from './mic.js';

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), HIP = 0.93, SHOVES = 5;
export const shiftSize = (D) => (D.intro || !THREE.REMASTERED || !hasArt('man.skin') ? 0 : D.hall ? 7 : Math.min(6, 2 + Math.floor((D.depth || 1) / 2)));

class Worker {
  constructor(w, mats, pos, i, hot) {
    Object.assign(this, { w, i, hot, pos: pos.clone(), yaw: Math.random() * 6, state: 'work', t: Math.random() * 5, for: 4 + Math.random() * 8, a: 0, speed: 0, gait: Math.random() * 6, path: null, pathT: 0, seed: Math.random() * 100, down: 0, say: 4 + Math.random() * 20, far: null, pace: 0.55 + Math.random() * 0.3, limp: 0.35 + Math.random() * 0.5, lean: (Math.random() - 0.5) * 0.3 });
    const b = (this.b = man(mats, { skin: hasArt('shift.seen') ? 'shift' : 'grey', cloth: Math.random() < 0.6 ? 'work' : 'work2' })), less = THREE.gore && THREE.gore.less; this.obj = new THREE.Group(); this.obj.add(b.root); this.body = b;
    if (!less && Math.random() < 0.4) openMan(b, mats);
    if (!less && Math.random() < 0.35) { const s = (Math.random() * 2) | 0, el = b.arms[s].userData.el, k = goreAt(mats, 'stump1', 0.052); el.scale.setScalar(0.001); this.lost = s; if (k) { k.position.set(0, -0.27, 0); k.rotation.x = Math.PI; b.arms[s].add(k); } } // an arm the line had
    this.skins = [b.body, b.suit].filter(Boolean).map((m) => { const n = Object.keys(ART.geo).find((q) => ART.geo[q] === m.geometry); return { m, hi: m.geometry, lo: ART.geo[n + '_lo'] || m.geometry }; });
  }
  setState(s, secs = 0) { this.state = s; this.t = 0; this.for = secs; this.path = null; }
  goTo(p) { this.path = findPathNav(this.w.L, this.w.B, this.pos.x, this.pos.z, p.x, p.z); this.pathT = 0; }
  posed(t, jitter, jaw) { this.pose(t, 'rush'); this.b.jaw.rotation.x = 0.1 + jaw * 0.5; }
  pose(t, m) {
    const b = this.b, g = this.gait, s = Math.sin(g), k = Math.min(1, this.speed / 0.9), rush = m === 'rush' || m === 'cling', q = this.hot || this.a > 0.3 ? Math.sin(t * 27 + this.seed) * Math.max(0, Math.sin(t * 2.3 + this.seed) - 0.55) : 0, st = this.stare || 0, dn = this.down, bow = this.bow || 0;
    b.root.position.set(0, HIP - (rush ? 0.07 : 0.02) + Math.abs(Math.cos(g)) * 0.025 * k - dn * 0.78, -dn * 0.3); b.root.rotation.set(-dn * 1.42, 0, this.lean * 0.5 * (1 - dn) + s * 0.05 * k);
    const amp = rush ? 0.95 : 0.4; b.legs.forEach((l, i) => { const p = g + i * Math.PI, drag = !rush && i ? this.limp : 1, sw = Math.sin(p) * amp * k * drag; l.rotation.x = -sw - (rush ? 0.25 : 0.03); l.rotation.z = (i ? 1 : -1) * 0.04; l.userData.knee.rotation.x = Math.max(0, Math.cos(p)) * (rush ? 1.3 : 0.55) * k * drag + (rush ? 0.3 : 0.07) + dn * 0.5; });
    b.torso.rotation.set(rush ? 0.45 : 0.16 + bow * 0.25 - st * 0.1, s * 0.09 * k, this.lean + q * 0.12); b.neck.rotation.x = rush ? -0.35 : 0.18 + bow * 0.4 - st * 0.25;
    b.head.rotation.set((rush ? -0.25 : 0.2) + bow * 0.35 - st * 0.35 + q * 0.3, q * 0.5, this.lean * 1.6 * (1 - st * 0.5) + q * 0.6); b.jaw.rotation.x = rush ? 0.62 + Math.sin(t * 19) * 0.08 : 0.12 + st * 0.35 + this.a * 0.15;
    b.arms.forEach((a, i) => { const d = i ? 1 : -1, el = a.userData.el, w2 = Math.sin(g + (i ? 0 : Math.PI)); if (rush) { const c = Math.sin(t * (m === 'cling' ? 15 : 9) + i * 2.2); a.rotation.set(-1.5 + c * 0.35, 0, d * (0.16 + c * 0.08)); el.rotation.x = -0.5 - c * 0.35; } else if (m === 'work') { const c = Math.sin(t * (1.6 + this.pace) + this.seed), h = i ? 0 : Math.max(0, c); a.rotation.set(-0.75 - h * 0.7, 0, d * 0.1); el.rotation.x = -0.95 + h * 0.6; } else { a.rotation.set(-0.06 + w2 * 0.16 * k - st * 0.12, 0, d * 0.09); el.rotation.x = -0.14 - st * 0.1; } if (dn) { a.rotation.x += (-0.5 - a.rotation.x) * dn; a.rotation.z += d * 0.6 * dn; } });
  }
}

export class Shift {
  constructor(G) { this.G = G; this.list = []; this.cling = null; this.scream = 0; this.hurtT = 9; }
  build(D, mats, scene) {
    const G = this.G; this.clear(scene); const n = shiftSize(D), L = G.L, rooms = L.rooms.slice(1), lp = G.B.lift.pos;
    for (let i = 0; i < n; i++) { let p = null; for (let k = 0; k < 30 && !p; k++) { const r = rooms[(Math.random() * rooms.length) | 0], q = randomFloorNear(L, (r.cx + 0.5) * 2, (r.cy + 0.5) * 2, 2); if (q && Math.hypot(q.x - lp.x, q.z - lp.z) > 11 && !this.list.some((w) => w.pos.distanceTo(q) < 5) && !(L.crawl && L.crawl[Math.floor(q.z / 2) * L.W + Math.floor(q.x / 2)])) p = q; } if (!p) continue; const w = new Worker(G, mats, p, i, i % 3 === 1); w.obj.position.copy(p); scene.add(w.obj); this.list.push(w); }
  }
  clear(scene) { for (const w of this.list) { scene.remove(w.obj); w.b.root.traverse((o) => { if (o.isSkinnedMesh) o.skeleton.dispose(); }); } this.list = []; this.cling = null; }
  // the Foreman, taking you for one of them
  hides() { const p = this.G.player; return !p.lightOn && !p.hidden && Math.hypot(p.vel.x, p.vel.z) < 3 && !p.lying && this.list.some((w) => (w.state === 'walk' || w.state === 'work' || w.state === 'bow') && w.pos.distanceTo(p.pos) < 2.6); }
  upset(pos, r, by) { for (const w of this.list) if (w.pos.distanceTo(pos) < r && lineOfSight(this.G.L, w.pos.x, w.pos.z, pos.x, pos.z)) w.a += by * (w.hot ? 1.8 : 1); }
  attack(w) { const G = this.G; w.setState('rush'); w.a = 1; w.lostT = 0; G.audio.shriek(w.pos); G.audio.scream(); G.scare = Math.max(G.scare, 0.9); if (G.shouted) G.shouted(w); setTimeout(() => { if (G.state === 'play') G.noise(w.pos, 60, true, 'scream'); }, 700); for (const o of this.list) if (o !== w && o.pos.distanceTo(w.pos) < 9) o.a += 0.3; }
  update(dt, t, tapped) {
    const G = this.G, pl = G.player, L = G.L, ghost = G.dev && G.dev.ghost, run = Math.hypot(pl.vel.x, pl.vel.z) > 3.4, rushing = this.list.filter((w) => w.state === 'rush' || w.state === 'cling').length;
    this.hurtT += dt; if (this.hurtT > 6 && pl.hp > 0 && pl.hp < 100) pl.hp = Math.min(100, pl.hp + dt * 5);
    for (const w of this.list) {
      const dx = pl.pos.x - w.pos.x, dz = pl.pos.z - w.pos.z, d = Math.hypot(dx, dz), other = L.stairs && Math.abs(dx) > 40; w.t += dt; w.pathT += dt; let sp = 0, mode = 'walk';
      const sees = d < 11 && !other && !ghost && !pl.hidden && !pl.lying && !pl.inCrawl && !(pl.inLift && G.liftSealed) && lineOfSight(L, w.pos.x, w.pos.z, pl.pos.x, pl.pos.z), him = G.hunters.find((h) => !h.mother && h.pos.distanceTo(w.pos) < 3.4 && h.state !== 'grab');
      const calm = w.state === 'walk' || w.state === 'work' || w.state === 'stare' || w.state === 'bow';
      if (calm) {
        if (sees) { const f = pl.forward(this.f || (this.f = new THREE.Vector3())), lit = pl.lightOn && d < 6.5 && (f.x * -dx + f.z * -dz) / (d || 1) > 0.93, k = w.hot ? 2.2 : 1; if (lit) w.a += dt * 0.34 * k * (d < 3 ? 1.5 : 1); if (run && d < 6) w.a += dt * 0.55 * k; if (d < 0.75) w.a += dt * 1.1 * k; if (mic.on && mic.level > 0.35) w.a += dt * 0.8 * k; if (w.hot && d < 2.4) w.a += dt * 0.35; }
        w.a = Math.max(0, w.a - dt * 0.13);
        if (him && !him.speedless) { if (w.state !== 'bow') { w.setState('bow', 2.5); } w.a = Math.min(w.a, 0.6); }
        else if (w.a > 0.36 && w.state !== 'stare') { w.setState('stare', 2.2); if (d < 9) G.audio.moan(w.pos); }
        if (w.a >= 1 && sees && rushing < 2) { this.attack(w); continue; }
      }
      if (w.state === 'work') { mode = 'work'; if (w.t > w.for) { w.setState('walk'); const r = L.rooms[1 + ((Math.random() * (L.rooms.length - 1)) | 0)], near = w.pos.distanceTo(new THREE.Vector3((r.cx + 0.5) * 2, 0, (r.cy + 0.5) * 2)) < 34, q = near ? randomFloorNear(L, (r.cx + 0.5) * 2, (r.cy + 0.5) * 2, 2) : randomFloorNear(L, w.pos.x, w.pos.z, 5); if (q) w.goTo(q); } }
      else if (w.state === 'walk') { sp = w.pace; if (!w.path || !w.path.length || w.t > 45) { w.setState('work', 6 + Math.random() * 14); w.yawTo = Math.round(w.yaw / (Math.PI / 2)) * (Math.PI / 2); } }
      else if (w.state === 'stare') { w.yaw += wrap(Math.atan2(dx, dz) - w.yaw) * Math.min(1, dt * 1.7); if (w.a < 0.22 && w.t > w.for) w.setState('walk'); }
      else if (w.state === 'bow') { if (!him && w.t > w.for) w.setState('walk'); }
      else if (w.state === 'rush') {
        mode = 'rush'; sp = 4.35; w.lostT = sees ? 0 : (w.lostT || 0) + dt; if (w.t < 0.55) sp = 0; if (d < 12 && sees) { w.path = null; w.aim = pl.pos; } else { w.aim = null; if (!w.path || w.pathT > 0.6) w.goTo(pl.pos); }
        if (w.t > 13 || w.lostT > 3 || pl.lying || ghost) { w.a = 0.1; w.setState('walk'); } else if (d < 0.95 && sees) { if (!this.cling) { this.cling = w; w.setState('cling'); w.hit = 0.35; this.shoves = 0; G.audio.growl(w.pos, 1); pl.shake = 1; } else sp = 0; }
      } else if (w.state === 'cling') {
        mode = 'cling'; w.pos.set(pl.pos.x - Math.sin(pl.yaw) * 0.62, 0, pl.pos.z - Math.cos(pl.yaw) * 0.62); w.yaw = pl.yaw; G.slowT = 0.2; pl.shake = Math.max(pl.shake, 0.35); w.hit -= dt; this.hurtT = 0; pl.pitch += (0.08 - pl.pitch) * dt * 3;
        if (w.hit < 0) { w.hit = 0.62; if (!ghost) pl.hp -= G.diff === 'easy' ? 5 : G.diff === 'hard' ? 10 : G.diff === 'extreme' ? 13 : 8; G.damage = Math.max(G.damage, 0.7); G.audio.punch(0.6, 0.7); G.audio.tear(); if (G.spatter) G.spatter(); if (pl.hp <= 0) { this.cling = null; G.onHit(w); return; } }
        if (tapped('KeyE') || tapped('Space') || tapped('Mouse0')) { this.shoves++; pl.shake = 0.8; G.audio.thud(pl.pos, 0.4); }
        if (this.shoves >= SHOVES || pl.hidden) { this.cling = null; this.shoves = 0; G.audio.punch(1, 0.4); G.audio.bodyDrop(w.pos); w.pos.x -= Math.sin(pl.yaw) * 0.5; w.pos.z -= Math.cos(pl.yaw) * 0.5; w.setState('down', 5 + Math.random() * 3); w.a = 0; }
      } else if (w.state === 'down') { mode = 'down'; if (w.t > w.for) { w.a = 0.15; w.setState('walk'); } }
      // where that puts him
      const q = w.aim || (w.path && w.path[0]); if (sp && q) { while (!w.aim && w.path && w.path.length > 1 && Math.hypot(w.path[0].x - w.pos.x, w.path[0].z - w.pos.z) < 0.4) w.path.shift(); const p = w.aim || w.path[0], ax = p.x - w.pos.x, az = p.z - w.pos.z, l = Math.hypot(ax, az) || 1; if (!w.aim && l < 0.4) w.path.shift(); w.yaw += wrap(Math.atan2(ax, az) - w.yaw) * Math.min(1, dt * (sp > 2 ? 9 : 2.2)); w.speed += (sp - w.speed) * Math.min(1, dt * 4); const s = Math.min(l, w.speed * dt * (sp > 2 ? 1 : 0.75 + 0.45 * Math.abs(Math.sin(w.gait)))); w.pos.x += (ax / l) * s; w.pos.z += (az / l) * s; collide(L, G.B, w.pos, 0.3, true); if (d < 0.6 && w.state === 'walk') { w.pos.x -= (dx / (d || 1)) * (0.6 - d); w.pos.z -= (dz / (d || 1)) * (0.6 - d); } } else w.speed *= 1 - Math.min(1, dt * 6);
      if (w.state !== 'rush') w.aim = null; if (w.yawTo !== undefined && w.state === 'work') w.yaw += wrap(w.yawTo - w.yaw) * dt * 2;
      const e = (v, to, k) => v + (to - v) * Math.min(1, dt * k); w.stare = e(w.stare || 0, w.state === 'stare' ? 1 : 0, 2.5); w.bow = e(w.bow || 0, w.state === 'bow' ? 1 : 0, 3); w.down = e(w.down, w.state === 'down' && w.t < w.for - 1.2 ? 1 : 0, w.state === 'down' && w.t < 1 ? 9 : 2.6);
      w.gait += w.speed * dt * (sp > 2 ? 2.6 : 4.4); w.say -= dt; if (w.say < 0) { w.say = 14 + Math.random() * 26; if (d < 13 && calm) G.audio.moan(w.pos); } w.step = (w.step || 0) + w.speed * dt; if (w.step > 0.7) { w.step = 0; if (d < 12) G.audio.burst(G.audio.pan(w.pos, 1.2, 1.3), { type: 'lowpass', f: 420, dur: 0.22, vol: sp > 2 ? 0.5 : 0.16, a: 0.03, brown: true }); }
      // drawn only when there's a line to him, and light when he's across the room
      const tile = Math.floor(w.pos.z / 2) * L.W + Math.floor(w.pos.x / 2), vis = d < 24 && (!G.vis || !G.vis.wide || !!G.vis.wide[tile] || !!G.eye); w.obj.visible = vis; if (!vis) continue; const far = w.far ? d > 4.6 : d > 5.4; if (far !== w.far) { w.far = far; for (const k of w.skins) k.m.geometry = far ? k.lo : k.hi; }
      w.obj.position.set(w.pos.x, L.stairs ? groundAt(L, w.pos.x, w.pos.z) : 0, w.pos.z); w.obj.rotation.y = w.yaw; w.pose(t, mode);
    }
  }
}

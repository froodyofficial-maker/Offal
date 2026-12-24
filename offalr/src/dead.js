// PLAY DEAD. He collects bodies; what he hunts is what's still alive. Lose him, get down in the blood beside one of his
// (X), and he'll come and look. Then nothing of you may move: not your feet, not your head, not your breath when the hook
// goes in. If he believes it he may take you by the ankle and drag you off to where he keeps the others. If he saw you
// lie down, he knows. Every time you do it on a floor he looks longer: he's started counting.
import * as THREE from 'three';
import { pathClear, lineOfSight, randomFloorNear, travelDist, groundAt } from './level.js';
import { bloodFilm } from './surf.js';
import { mic } from './mic.js';

const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a)), ease = (x) => { x = Math.max(0, Math.min(1, x)); return x * x * (3 - 2 * x); };
const LIMIT = 1; // how much of you may move before he's sure
export class PlayDead {
  constructor(G) { this.G = G; this.now = null; this.uses = 0; this.smear = []; }
  reset(B) {
    this.now = null; this.uses = 0; this.G.player.lying = null; this.smear = [];
    if (!THREE.REMASTERED || (THREE.gore && THREE.gore.less)) return;
    const g = new THREE.PlaneGeometry(0.62, 1.5); g.rotateX(-Math.PI / 2); // what you leave behind you when you're dragged
    for (let i = 0; i < 14; i++) { const m = new THREE.Mesh(g, bloodFilm('drag' + (i % 2), true)); m.receiveShadow = true; m.position.set(0, -5, 0); m.frustumCulled = true; m.userData.keep = true; B.group.add(m); this.smear.push(m); }
  }
  near() { const G = this.G, p = G.player.pos; if (this.now || G.player.hidden || G.player.inLift || G.player.inCrawl) return null; return G.B.corpses.find((c) => Math.hypot(c.pos.x - p.x, c.pos.z - p.z) < 1.9) || null; }
  start(c) {
    const G = this.G, pl = G.player, seen = G.hunters.find((h) => !h.mother && (h.state === 'attack' || (h.seesPlayer && h.awareness > 0.5 && h.pos.distanceTo(pl.pos) < 18)));
    // face the longest clear way along the floor, so you see his boots coming
    let yaw = pl.yaw, best = -1; for (let i = 0; i < 16; i++) { const a = (i / 16) * Math.PI * 2, dx = -Math.sin(a), dz = -Math.cos(a); let k = 0; while (k < 9 && lineOfSight(G.L, pl.pos.x, pl.pos.z, pl.pos.x + dx * (k + 1), pl.pos.z + dz * (k + 1))) k++; if (k >= 2 && !pathClear(G.L, G.B, pl.pos.x, pl.pos.z, pl.pos.x + dx * 1.6, pl.pos.z + dz * 1.6)) k *= 0.3; const away = Math.cos(wrap(a - Math.atan2(c.pos.x - pl.pos.x, c.pos.z - pl.pos.z) - Math.PI)); const v = k - away * 2; if (v > best) { best = v; yaw = a; } }
    this.uses++; this.now = { c, t: 0, yaw, twitch: 0, warned: 0, boss: null, phase: 'wait', pt: 0, hooks: this.uses > 1 ? Math.min(3, this.uses - 1) : (G.D.ai || 0) >= 1 || Math.random() < 0.35 ? 1 : 0, exposed: 0 };
    pl.lying = { seen: !!seen, k: 0, side: Math.random() < 0.5 ? 1 : -1, yaw, from: pl.yaw, y: 0.17, roll: 1.12, pitch: 0.06, ox: 0, oy: 0 }; pl.crouch = false; pl.vel.set(0, 0, 0);
    G.audio.bodyDrop(pl.pos); G.audio.squelch(0.9); if (G.spatter) G.spatter(); if (!G.seenDead) { G.seenDead = true; G.say('Don’t move. Not even your head.', 4); }
  }
  // the mouse. On the floor it only turns your eyes a little; and if he's looking, he sees it
  look(dx, dy) {
    const n = this.now, l = this.G.player.lying; if (!n || !l) return; const m = Math.hypot(dx, dy) * 0.0022 * (this.G.player.sens || 1); l.ox = Math.max(-0.42, Math.min(0.42, l.ox - dx * 0.0009)); l.oy = Math.max(-0.3, Math.min(0.3, l.oy - dy * 0.0009));
    if (this.watched()) n.twitch += m * (n.phase === 'drag' ? 0.45 : 1);
  }
  watched() { const n = this.now, h = n && n.boss; return !!h && (n.phase !== 'come' || h.pos.distanceTo(this.G.player.pos) < 5); }
  up(quiet) { const G = this.G, pl = G.player, n = this.now; if (!n) return; this.now = null; const l = pl.lying; pl.lying = null; pl.yaw = l.yaw + l.ox; pl.pitch = 0; pl.lockerMove = { from: pl.cam.position.clone(), t: 0 }; pl.rollFrom = l.roll * l.side; if (!quiet) { G.audio.squelch(0.5); G.noise(pl.pos, 5, false, 'other'); } if (n.boss) { n.boss.deadCalm = 6; } }
  caught(h) { this.up(true); this.G.onHit(h); }
  // true while you're down
  update(dt, tapped, keys) {
    const n = this.now, G = this.G, pl = G.player; if (!n) { const c = tapped('KeyX') && this.near(); if (c) this.start(c); return !!this.now; }
    const l = pl.lying; n.t += dt; l.k = Math.min(1, l.k + dt / 0.55); n.twitch = Math.max(0, n.twitch - dt * 0.22); l.dim = n.boss ? 0.62 : 0.5;
    if (l.seen && !n.boss) { /* he comes on as he was: monster.js */ }
    const move = ['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].some((k) => keys.has(k)), h = n.boss;
    if (n.t > 0.7 && (move || tapped('KeyX') || tapped('KeyC'))) {
      if (n.phase === 'drag') { G.audio.thud(pl.pos, 0.8); G.audio.growl(h.pos, 1); this.up(); h.setState('stunned'); h.stunFor = 1.7; G.say('You kick loose.', 2); return false; } // out of his hand: a second and a half's start
      if (this.watched() && h.pos.distanceTo(pl.pos) < 2.4) { this.caught(h); return false; }
      this.up(); if (h && h.pos.distanceTo(pl.pos) < 14 && lineOfSight(G.L, h.pos.x, h.pos.z, pl.pos.x, pl.pos.z)) { h.setState('chase'); h.lastSeen = pl.pos.clone(); G.audio.roar(h.pos); } return false;
    }
    if (h && mic.on && mic.level > 0.35 && this.watched()) n.twitch += dt * 3; // (he can hear you)
    if (this.watched()) { if (n.twitch > 0.5 && n.warned < n.t - 1.2) { n.warned = n.t; G.audio.growl(h.pos, 0.7); G.scare = Math.max(G.scare, 0.7); n.jolt = 1; } if (n.twitch >= LIMIT) { this.caught(h); return false; } }
    n.jolt = Math.max(0, (n.jolt || 0) - dt * 1.3);
    // your breath: the same lungs as in a locker. Needed when the hook comes
    if (!keys.has('Space')) n.spent = false; pl.holding = keys.has('Space') && !n.spent; if (pl.holding) { pl.breath = Math.max(0, pl.breath - dt * (G.D.breathDrain || 13) * 1.5); if (pl.breath <= 0) { pl.holding = false; n.spent = true; G.gasp(); if (this.watched()) n.twitch += 0.6; } } else pl.breath = Math.min(100, pl.breath + dt * 22);
    // your eyes go to him by themselves: his boots, then up, then his face as it comes down to yours
    if (h && n.phase !== 'drag' && n.phase !== 'drop' && h.pos.distanceTo(pl.pos) < 9) { const q = h.body.head.getWorldPosition(this.v || (this.v = new THREE.Vector3())), dx = q.x - pl.pos.x, dz = q.z - pl.pos.z, k = Math.min(1, dt * 1.6), dd = h.pos.distanceTo(pl.pos), up = Math.atan2(q.y - 0.17, Math.hypot(dx, dz)); l.yaw += wrap(Math.atan2(-dx, -dz) - l.yaw) * k; l.pitch += (up * (dd > 3 ? 0.35 : 0.97) - l.pitch) * k; l.roll += (0.72 - l.roll) * k; }
    l.near = h && h.pos.distanceTo(pl.pos) < 4 ? 1 : 0;
    if (h && this.watched()) G.scare = Math.max(G.scare, 0.45);
    return true;
  }
  // his half of it. True: he's dealt with here this frame (monster.js asks first)
  brain(h, dt, t, pose) {
    if (h.deadCalm > 0) { h.deadCalm -= dt; } const n = this.now, G = this.G, pl = G.player; if (!n || h.mother || h.state === 'stunned' || h.state === 'grab') return false; const l = pl.lying; if (l.seen) return false;
    if (!n.boss) { if (n.t < 0.8 || h.deadCalm > 0) return false; const d = h.pos.distanceTo(pl.pos); if (!((['chase', 'search', 'listen', 'investigate', 'heard', 'alert', 'stalk'].includes(h.state) && d < 22) || d < 6)) return false; n.boss = h; n.phase = 'come'; n.pt = 0; h.setState('inspect'); h.struck = false; h.swing = 0; h.opening = false; h.awareness = 0; h.path = null; const f = l.yaw; n.spot = new THREE.Vector3(pl.pos.x - Math.sin(f) * 1.18, 0, pl.pos.z - Math.cos(f) * 1.18); }
    if (n.boss !== h) return false; h.stateT += dt; h.pathT += dt; n.pt += dt; const A = G.audio; let speed = 0, crouch = 0, hook = 0, jaw = 0.12 + Math.max(0, Math.sin(t * 1.7)) * 0.1; const face = Math.atan2(pl.pos.x - h.pos.x, pl.pos.z - h.pos.z), turn = (y, k) => { h.yaw += wrap(y - h.yaw) * Math.min(1, dt * k); };
    const go = (to, sp, near) => { const D = Math.hypot(to.x - h.pos.x, to.z - h.pos.z); if (D < near) return true; if (!h.path || h.pathT > 1.2) { h.pathTo(to); } const p = h.path; while (p && p.length > 1 && Math.hypot(p[0].x - h.pos.x, p[0].z - h.pos.z) < 0.4) p.shift(); const q = p && p[0] && D > 1.2 ? p[0] : to, ax = q.x - h.pos.x, az = q.z - h.pos.z, L = Math.hypot(ax, az) || 1; speed = sp; const s = Math.min(L, h.speed * dt); h.pos.x += (ax / L) * s; h.pos.z += (az / L) * s; turn(Math.atan2(ax, az), 5); return false; };
    const next = (ph) => { n.phase = ph; n.pt = 0; };
    if (n.phase === 'come') { const D = h.pos.distanceTo(n.spot); if (go(n.spot, D > 6 ? 2.7 : 1.35, 0.22) || (D < 0.8 && n.pt > 25)) { next('stand'); A.growl(h.pos, 0.35); } }
    else if (n.phase === 'stand') { turn(face, 4); if (n.pt > 1.5 + this.uses * 0.4) { next('lean'); A.sniff(h.pos); } }
    else if (n.phase === 'lean') { turn(face, 5); { const D = h.pos.distanceTo(pl.pos); if (D > 0.98) { const m = Math.min(D - 0.98, dt * 0.35); h.pos.x += Math.sin(face) * m; h.pos.z += Math.cos(face) * m; } } crouch = ease(n.pt / 1.3); jaw = 0.15 + ease((n.pt - 1.2) / 1.2) * 0.45; if (n.pt > 1.9 && !n.s1) { n.s1 = true; A.sniff(h.pos); A.drip(pl.pos); G.blood && G.blood.splash(0.05, false); } if (n.pt > 3.4 + this.uses * 0.5) { n.s1 = false; if (n.hooks > 0) { n.hooks--; next('hook'); A.clank(h.pos, 0.35); A.creak(h.pos); if (!G.seenHook) { G.seenHook = true; } G.say('Hold your breath. <b>SPACE</b>', 1.6); } else next('decide'); } }
    else if (n.phase === 'hook') { // the point goes up where you can see it; then in
      turn(face, 5); crouch = 1 - ease(n.pt / 0.5) * 0.35; hook = ease(n.pt / 1.1); if (n.pt > 1.75 && !n.in) { n.in = true; A.tear(); A.squelch(1); pl.shake = 0.9; G.damage = 0.8; G.flash = 0.12; if (!pl.holding && !(G.dev && G.dev.ghost)) { A.scream(); this.caught(h); return true; } A.heartbeat(1, true); } if (n.pt > 1.75) hook = 1 - ease((n.pt - 2.3) / 0.6) * 1; if (n.pt > 3.2) { n.in = false; next(n.hooks > 0 ? 'lean' : 'decide'); } }
    else if (n.phase === 'decide') {
      crouch = 1 - ease(n.pt / 0.9); turn(face, 4); if (n.pt > 1.1) {
        const L = G.L, rooms = Math.random() < 0.6 || n.force ? L.rooms.slice(1).map((r) => ({ r, p: new THREE.Vector3((r.cx + 0.5) * 2, 0, (r.cy + 0.5) * 2) })).map((q) => ({ ...q, d: travelDist(L, pl.pos, q.p) })).filter((q) => q.d > 12 && q.d < 60 && !(G.B.inWing && G.B.inWing(q.r.cx, q.r.cy) && !G.puzzles.ready)) : [];
        const meat = rooms.filter((q) => ['butcher', 'cold', 'hanging', 'racks', 'freezer', 'smoke', 'pit', 'mincer', 'line', 'autopsy', 'morgue', 'blast', 'vats'].includes(q.r.type)), from = meat.length ? meat : rooms; let to = null; for (let k = 0; k < 8 && !to && from.length; k++) { const pick = from[(Math.random() * from.length) | 0]; to = randomFloorNear(L, pick.p.x, pick.p.z, 1); }
        if (to) { n.to = new THREE.Vector3(to.x, 0, to.z); h.path = null; next('drag'); A.squelch(0.8); A.thud(pl.pos, 0.6); pl.shake = 0.7; l.yaw0 = l.yaw; G.say('He has you by the ankle.  <b>W</b> — KICK LOOSE', 3.4); } else { next('leave'); }
      }
    } else if (n.phase === 'drag') {
      const there = go(n.to, 1.75, 0.7); n.dragT = (n.dragT || 0) - dt; const back = 1.28, tx = h.pos.x - Math.sin(h.yaw) * back, tz = h.pos.z - Math.cos(h.yaw) * back, k = Math.min(1, dt * 5); const ox = pl.pos.x, oz = pl.pos.z, dd = Math.hypot(h.pos.x - ox, h.pos.z - oz) || 1;
      if (dd > back) { pl.pos.x = h.pos.x + ((ox - h.pos.x) / dd) * back; pl.pos.z = h.pos.z + ((oz - h.pos.z) / dd) * back; } else { pl.pos.x += (tx - ox) * k * 0.2; pl.pos.z += (tz - oz) * k * 0.2; } // on the end of his arm: you take the corners wide
      const fy = Math.atan2(-(h.pos.x - pl.pos.x), -(h.pos.z - pl.pos.z)); l.yaw += wrap(fy - l.yaw) * Math.min(1, dt * 3.5); l.roll += (0.2 + Math.sin(n.pt * 2.3) * 0.16 - l.roll) * Math.min(1, dt * 3); l.pitch += (0.42 - l.pitch) * Math.min(1, dt * 2); l.y = 0.2 + Math.abs(Math.sin(n.pt * 3.4)) * 0.03 * Math.min(1, h.speed);
      if (n.dragT < 0) { n.dragT = 0.62; A.burst(A.sfx, { type: 'lowpass', f: 520 + Math.random() * 300, dur: 0.5, vol: 0.42, a: 0.08, brown: true }); if (Math.random() < 0.4) A.squelch(0.35); pl.shake = Math.max(pl.shake, 0.16); }
      if (this.smear.length && (!n.last || n.last.distanceTo(pl.pos) > 1.15)) { const m = this.smear[(n.si = ((n.si ?? -1) + 1)) % this.smear.length]; m.position.set(pl.pos.x, 0.012 + (n.si % 3) * 0.0015, pl.pos.z); m.rotation.y = h.yaw; n.last = pl.pos.clone(); }
      jaw = 0.1; if (there || n.pt > 45) { next('drop'); A.bodyDrop(pl.pos); pl.shake = 0.9; G.dragged = true; }
    } else if (n.phase === 'drop') { turn(face, 4); l.roll += (1.0 - l.roll) * dt * 3; l.pitch += (0.1 - l.pitch) * dt * 3; jaw = 0.4; if (n.pt > 2.2) { next('leave'); G.say('He leaves you with the others.', 3); if (G.onFooled) G.onFooled(); } }
    else if (n.phase === 'leave') { n.boss = null; n.phase = 'wait'; n.t = 0; h.deadCalm = 14; h.awareness = 0; h.lastSeen = null; h.hunch = null; h.avoidT = 14; h.setState('patrol'); h.path = null; h.pickPatrol(); if (!G.dragged && G.onFooled) G.onFooled(); G.dragged = false; return true; }
    h.speed += (speed - h.speed) * Math.min(1, dt * 5); h.gait += h.speed * dt * 2.6; const j = n.jolt || 0, b = h.body;
    pose(b, { gait: h.gait, speed: h.speed, mode: 'walk', t, jawOpen: jaw + j * 0.4, twitch: { x: crouch * 0.2 + j * 0.25, y: Math.sin(t * 0.9) * 0.1, z: Math.sin(t * 0.43) * 0.2 + j * Math.sin(t * 38) * 0.25, r: Math.sin(t * 0.6) * 0.15 } });
    if (crouch > 0.01) { b.hips.position.y += (0.6 - b.hips.position.y) * crouch; b.legs.forEach((g, i) => { g.thigh.rotation.x += (-1.32 + i * 0.12 - g.thigh.rotation.x) * crouch; g.knee.rotation.x += (2.12 - g.knee.rotation.x) * crouch; }); b.torso.rotation.x += (0.98 - b.torso.rotation.x) * crouch; b.neck.rotation.x += (-0.16 - b.neck.rotation.x) * crouch; b.head.rotation.x += (0.06 + j * 0.2 - b.head.rotation.x) * crouch; }
    if (hook > 0.01 && b.arms) { const a = b.arms[0]; a.sh.rotation.x += (-2.25 - a.sh.rotation.x) * hook; a.el.rotation.x += (-1.0 + (n.in ? 0.95 : 0) - a.el.rotation.x) * hook; }
    if (n.phase === 'drag' && b.arms) { const a = b.arms[1]; a.sh.rotation.set(0.62, 0, 0.16); a.el.rotation.x = -0.12; b.torso.rotation.x += 0.16; }
    h.stepAcc = (h.stepAcc || 0) + h.speed * dt; if (h.stepAcc > 0.85) { h.stepAcc = 0; A.thud(h.pos, 0.7); }
    h.obj.position.copy(h.pos); if (G.L.stairs) h.obj.position.y = groundAt(G.L, h.pos.x, h.pos.z); h.obj.rotation.y = h.yaw; h.seesPlayer = false; h.voice.update({ x: h.pos.x, y: crouch > 0.5 ? 0.9 : 2, z: h.pos.z }, { scrape: h.speed > 0.4 && n.phase !== 'drag' ? 0.7 : 0, breath: 1, growl: j, occluded: n.phase === 'come' && !lineOfSight(G.L, h.pos.x, h.pos.z, pl.pos.x, pl.pos.z) }); return true;
  }
}

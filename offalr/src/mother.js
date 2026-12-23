// Mother. B6 is her house, and he won't set foot in it. She can't see for her hair; she walks the rooms humming the tune
// she used to hum the boys to sleep with, and while she hums she can't hear you. When she stops in the middle of it she
// is listening. Then: don't move. Or hum her the rest of it (H; or, with the microphone on, hum it yourself).
import * as THREE from 'three';
import { findPathNav, lineOfSight } from './level.js';
import { ART, skinOn, artMaterial } from './bodies.js';
import { mic } from './mic.js';

const G0 = (p, x, y, z) => { const g = new THREE.Group(); g.position.set(x, y, z); if (p) p.add(g); return g; };
const LEG = 0.96;
export function motherBody(mats) {
  const M = (mats.mother ||= { skin: artMaterial('mother', { flesh: 0.25 }), dress: artMaterial('motherd', { side: THREE.DoubleSide, color: 0x8a8278 }), skirt: artMaterial('mothers', { color: 0x8a8278, alpha: 1, side: THREE.DoubleSide }), hair: artMaterial('motherh', { alpha: 1, side: THREE.DoubleSide, env: 1.2 }) });
  const root = new THREE.Group(), hips = G0(root, 0, LEG, 0), torso = G0(hips, 0, 0.07, 0), neck = G0(torso, 0, 0.49, 0), head = G0(neck, 0, 0.13, 0), jaw = G0(head, 0, 0.02, 0.02);
  const arms = [-1, 1].map((s) => { const sh = G0(torso, s * 0.165, 0.40, 0), el = G0(sh, 0, -0.36, 0), hand = G0(el, 0, -0.37, 0); return { sh, el, hand }; }), legs = [-1, 1].map((s) => { const thigh = G0(hips, s * 0.09, -0.04, 0), knee = G0(thigh, 0, -0.43, 0); return { thigh, knee }; });
  const at = { root: hips, torso, neck, head, jaw, shR: arms[0].sh, elR: arms[0].el, handR: arms[0].hand, shL: arms[1].sh, elL: arms[1].el, handL: arms[1].hand, hipR: legs[0].thigh, kneeR: legs[0].knee, hipL: legs[1].thigh, kneeL: legs[1].knee }, I = ART.info.mother, ball = new THREE.Sphere(new THREE.Vector3(0, 1, 0), 1.6);
  const a = skinOn(ART.geo['mother.skin'], M.skin, I.joints.map((n) => at[n]), I.inv, ball); root.add(a);
  for (const [n, m] of [['bodice', M.dress], ['skirt', M.skirt], ['hair', M.hair]]) root.add(skinOn(ART.geo['mother.' + n], m, a.skeleton, null, ball));
  return { root, hips, torso, neck, head, jaw, arms, legs };
}
// mode: walk (small dragging steps, one hand along the wall), listen, chase (thrown forward, arms out, head lolling), grab
export function poseMother(b, { gait = 0, speed = 0, mode = 'walk', t = 0, jawOpen = 0.05, cock = 0, twitch = null }) {
  const k = Math.min(1, speed / 1.2), run = mode === 'chase', g = mode === 'grab', s = Math.sin(gait), sh = Math.sin(t * 31) * Math.sin(t * 7.3);
  b.hips.position.y = LEG - (run ? 0.13 : 0.02) + Math.abs(Math.cos(gait)) * 0.03 * k; b.hips.rotation.set(0, s * 0.12 * k, s * 0.05 * k);
  b.legs.forEach((l, i) => { const p = gait + i * Math.PI, a = run ? 0.85 : 0.3; l.thigh.rotation.set(Math.sin(p) * a * k - (run ? 0.35 : 0.05), 0, 0); l.knee.rotation.x = Math.max(0, Math.cos(p)) * (run ? 1.5 : 0.5) * k + (run ? 0.35 : 0.08); });
  b.torso.rotation.set(run ? 0.62 : g ? 0.2 : 0.16, -s * 0.1 * k, Math.sin(t * 0.9) * 0.03 + (run ? sh * 0.07 : 0)); b.neck.rotation.set(run ? -0.45 : g ? -0.1 : 0.2, 0, 0);
  b.head.rotation.set((run ? -0.15 : g ? 0 : 0.16) + (twitch ? twitch.x : 0), twitch ? twitch.y : Math.sin(t * 0.7) * 0.12, cock + (run ? 0.5 + sh * 0.2 : 0) + (twitch ? twitch.z : 0)); b.jaw.rotation.x = 0.04 + jawOpen * 0.95;
  b.arms.forEach((a, i) => { const q = i ? 1 : -1, w = Math.sin(gait + i * Math.PI); if (run || g) { a.sh.rotation.set(-1.45 - (run ? 0.62 : 0.2) + w * 0.25 * k, 0, q * 0.2); a.el.rotation.x = -0.25 + w * 0.2 * k; } else if (mode === 'listen') { a.sh.rotation.set(-0.12, 0, q * 0.1); a.el.rotation.x = -0.5; } else { a.sh.rotation.set(i ? -0.95 + Math.sin(t * 1.1) * 0.05 : w * 0.18 * k, 0, q * (i ? 0.42 : 0.1)); a.el.rotation.x = i ? -0.3 : -0.12; } a.hand.rotation.x = run || g ? 0.4 : 0; });
}

// the tune. Eight bars in three, in a minor key; she never gets to the end of it
const TUNE = [[9, 1], [12, 1], [16, 1], [14, 2], [12, 1], [11, 1], [12, 1], [14, 1], [9, 3], [9, 1], [12, 1], [17, 1], [16, 2], [14, 1], [12, 1], [11, 1], [8, 1], [9, 3]];
export class Hum {
  constructor(audio, near = false) {
    this.a = audio; const c = audio.ctx; this.near = near; if (!c) return;
    this.p = near ? audio.gain(0.5, audio.sfx) : audio.pan({ x: 0, z: 0 }, 2.4, 0.95); this.g = audio.gain(0, this.p); const f1 = audio.filter('bandpass', near ? 330 : 520, 1.4, this.g), f2 = audio.filter('lowpass', near ? 700 : 1150, 0.8, this.g); this.o = audio.osc('triangle', 220, f1); this.o2 = audio.osc('sawtooth', 220, audio.gain(0.16, f2)); const v = audio.osc('sine', 5.1), vg = audio.gain(2.6); v.connect(vg); vg.connect(this.o.frequency); vg.connect(this.o2.frequency); this.n = audio.noise(false, audio.gain(0.05, f1)); this.all = [this.o, this.o2, v, this.n]; this.all.forEach((q) => q.start());
    this.i = 0; this.t = 0; this.vol = 0;
  }
  // on: 0..1; the tune picks up where it was left
  update(dt, on, pos) {
    if (!this.o) return; const T = this.a.t; if (!this.near && pos) this.a.place(this.p, pos); if (on > 0) { this.t -= dt; if (this.t <= 0) { const [n, d] = TUNE[this.i % TUNE.length]; this.i++; this.t += d * 0.62; const f = (this.near ? 110 : 220) * 2 ** ((n - 9) / 12); this.o.frequency.setTargetAtTime(f, T, 0.05); this.o2.frequency.setTargetAtTime(f * 1.003, T, 0.06); } }
    const v = on * (this.t < 0.08 ? 0.35 : 1); if (Math.abs(v - this.vol) > 0.01) { this.vol = v; this.g.gain.setTargetAtTime(v * (this.near ? 0.5 : 0.85), T, v ? 0.05 : 0.02); }
  }
  stop() { if (this.all) this.all.forEach((q) => { try { q.stop(); } catch {} }); if (this.p) this.p.disconnect(); }
}

export class Mother {
  constructor(world, mats, pos, id) {
    Object.assign(this, { w: world, id, mother: true, pos: pos.clone(), spawn: pos.clone(), yaw: 0, state: 'patrol', stateT: 0, path: null, pathT: 0, speed: 0, gait: 0, seesPlayer: false, awareness: 0, until: 12, moved: 0, given: 0, stepAcc: 0, cock: 0, jaw: 0.05, times: 0 });
    this.body = motherBody(mats); this.obj = this.body.root; this.obj.position.copy(pos); this.hum = new Hum(world.audio); this.mine = new Hum(world.audio, true); this.voice = world.audio.monsterVoice();
  }
  dispose() { this.hum.stop(); this.mine.stop(); this.voice.stop(); }
  setState(s) { if (s === 'locker' || this.state === s) return; this.state = s; this.stateT = 0; this.path = null; this.pathT = 0; } // (she doesn't open wardrobes: the boys always hid in there)
  stun(secs) { this.setState('stunned'); this.stunFor = Math.min(6, secs); this.w.audio.shriek(this.pos); }
  hear(n) { if (this.w.dev && this.w.dev.ghost) return; if (this.state === 'listen' && this.stateT > 0.7 && this.pos.distanceTo(n.pos) < Math.max(5, n.radius)) this.moved += 1; else if (this.state === 'patrol' && n.loud && this.pos.distanceTo(n.pos) < Math.min(26, n.radius)) this.until = Math.min(this.until, this.stateT + 0.6); }
  pathTo(p) { this.path = findPathNav(this.w.L, this.w.B, this.pos.x, this.pos.z, p.x, p.z); this.pathT = 0; }
  wander() { // from room to room, never far from you for long
    const L = this.w.L, pl = this.w.player.pos, rs = L.rooms.slice(1).map((r) => ({ x: (r.cx + 0.5) * 2, z: (r.cy + 0.5) * 2 })).filter((p) => Math.hypot(p.x - this.pos.x, p.z - this.pos.z) > 5).sort((a, b) => Math.hypot(a.x - pl.x, a.z - pl.z) - Math.hypot(b.x - pl.x, b.z - pl.z));
    const p = rs[Math.min(rs.length - 1, (Math.random() * (Math.random() < 0.55 ? 3 : rs.length)) | 0)]; if (p) this.pathTo(p);
  }
  go(dt, sp) {
    const p = this.path; while (p && p.length && Math.hypot(p[0].x - this.pos.x, p[0].z - this.pos.z) < 0.35) p.shift();
    if (!p || !p.length) { this.speed += (0 - this.speed) * Math.min(1, dt * 6); return false; }
    const dx = p[0].x - this.pos.x, dz = p[0].z - this.pos.z, d = Math.hypot(dx, dz) || 1, y = Math.atan2(dx, dz); let e = y - this.yaw; e = Math.atan2(Math.sin(e), Math.cos(e)); this.yaw += e * Math.min(1, dt * (sp > 2 ? 9 : 3.2)); this.speed += (sp - this.speed) * Math.min(1, dt * (sp > 2 ? 5 : 2)); const s = Math.min(d, this.speed * dt); this.pos.x += (dx / d) * s; this.pos.z += (dz / d) * s; return true;
  }
  update(dt, t) {
    const w = this.w, pl = w.player, a = w.audio, d = this.pos.distanceTo(pl.pos), ghost = w.dev && w.dev.ghost; this.stateT += dt; this.pathT += dt; let humming = 0, mode = 'walk';
    const sing = this.state === 'listen' && (w.humKey || mic.hum > 0.5); this.mine.update(dt, w.humKey && this.state !== 'chase' ? 1 : 0);
    if (this.state === 'patrol') {
      humming = 1; if (!this.path || !this.path.length || this.pathT > 20) this.wander(); this.go(dt, 1.05); this.jaw = 0.05;
      if (this.stateT > this.until && d < 24) { this.setState('listen'); this.times++; this.moved = 0; this.given = 0; this.need = 3.4 + Math.random() * 1.6; if (this.times <= 2 && w.motherStops) w.motherStops(); }
      else if (this.stateT > this.until) this.until = this.stateT + 3;
    } else if (this.state === 'listen') { // dead still, the head going over to one side; and turning to where you are
      mode = 'listen'; this.speed = 0; this.cock += (0.6 - this.cock) * Math.min(1, dt * 1.6); const y = Math.atan2(pl.pos.x - this.pos.x, pl.pos.z - this.pos.z); if (this.moved > 0.25 || this.given > 0) { let e = y - this.yaw; e = Math.atan2(Math.sin(e), Math.cos(e)); this.yaw += e * dt * 1.4; }
      if (sing) { this.given += dt; if (this.given > 1.5) { this.setState('patrol'); this.until = 24 + Math.random() * 8; const L = w.L.rooms.slice(1).map((r) => new THREE.Vector3((r.cx + 0.5) * 2, 0, (r.cy + 0.5) * 2)).sort((p, q) => q.distanceTo(pl.pos) - p.distanceTo(pl.pos)); this.pathTo(L[0]); if (w.motherSoothed) w.motherSoothed(); } }
      else if (!ghost && this.stateT > 0.75 && !pl.hidden) { const v = pl.moving ? (pl.crouch ? 0.6 : 1.6) : 0; this.moved += v * dt * (d < 6 ? 1.7 : d < 14 ? 1 : 0.5); if (mic.on && mic.level > 0.25 && mic.hum < 0.4) this.moved += dt * 2; }
      if (this.moved > 0.62) { this.setState('chase'); a.shriek(this.pos); a.scream(); w.scare = 1; this.lost = 0; }
      else if (this.state === 'listen' && this.stateT > this.need) { this.setState('patrol'); this.until = 8 + Math.random() * 7; }
    } else if (this.state === 'chase') {
      mode = 'chase'; this.cock = 0; const sees = lineOfSight(w.L, this.pos.x, this.pos.z, pl.pos.x, pl.pos.z); this.lost = pl.hidden || (!sees && !pl.moving) ? this.lost + dt : 0; this.jaw += (1 - this.jaw) * dt * 4;
      if (this.stateT > 0.85) { if (this.pathT > 0.3 || !this.path) this.pathTo(pl.pos); this.go(dt, 5.0 + Math.min(0.9, this.stateT * 0.12)); } else this.speed = 0;
      if (this.lost > 2.6 || ghost || this.stateT > 22) { this.setState('listen'); this.moved = 0; this.given = 0; this.need = 5; }
    } else if (this.state === 'stunned') { mode = 'listen'; this.speed = 0; if (this.stateT > this.stunFor) this.setState('chase'); }
    if (this.state === 'patrol') this.cock += (Math.sin(t * 0.4) * 0.14 - this.cock) * dt;
    if (!ghost && !pl.hidden && this.state !== 'stunned' && this.state !== 'grab' && d < (this.state === 'chase' ? 1.15 : 0.95)) { w.onHit(this); return; } // (blind she may be; walk into her and she has you)
    this.gait += this.speed * dt * (mode === 'chase' ? 2.7 : 4.2); this.obj.position.copy(this.pos); this.obj.rotation.y = this.yaw; poseMother(this.body, { gait: this.gait, speed: this.speed, mode, t, jawOpen: this.jaw, cock: this.cock });
    this.hum.update(dt, humming, { x: this.pos.x, y: 1.5, z: this.pos.z }); this.voice.update({ x: this.pos.x, y: 1.4, z: this.pos.z }, { scrape: 0, breath: this.state === 'listen' ? 0.5 : mode === 'chase' ? 1 : 0, growl: 0, occluded: !lineOfSight(w.L, this.pos.x, this.pos.z, pl.pos.x, pl.pos.z) });
    for (const r of w.B.rockers || []) r.userData.rock.rotation.x = Math.sin(t * 2.1) * 0.13 * Math.max(0.25, 1 - Math.hypot(r.position.x - this.pos.x, r.position.z - this.pos.z) / 14); // her chair keeps time
  }
  posed(t, jitter, jaw) { poseMother(this.body, { mode: 'grab', t, jawOpen: jaw, twitch: jitter }); }
}

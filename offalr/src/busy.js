// LOOK BUSY. He's a foreman before he's anything else. Get to a work station, pick up the cleaver and do the job, and he
// won't touch you: he'll come and stand behind you and watch you do it. Cut on the mark, in his time. Miss once and he
// leans in. Miss twice and you're the next side on the block. Each station fools him once a shift.
import * as THREE from 'three';
import { model } from './assets.js';
import { ART, hasArt, artMaterial, goreAt } from './bodies.js';
import { cleaver, bucket } from './props.js';
import { writing } from './farm.js';

const mesh = (g, m) => { const o = new THREE.Mesh(g, m); o.castShadow = o.receiveShadow = true; return o; };
export function stationProp(mats, n) { // against a wall, facing +Z
  const g = new THREE.Group(), t = model('wooden_table_02', { w: 1.7, h: 0.9, d: 0.74 }, { tint: 0x4a443c }); if (t) { t.position.z = 0.4; g.add(t); }
  if (hasArt('side')) { mats.side ||= artMaterial('carcass', { flesh: 0.3, color: 0xc4b8b0 }); const s = mesh(ART.geo.side, mats.side); s.scale.set(0.8, 0.8, 0.8); s.rotation.set(-Math.PI / 2, 0, Math.PI / 2, 'YXZ'); s.rotation.set(-Math.PI / 2, 0, -Math.PI / 2); s.position.set(-0.5, 1.03, 0.42); g.add(s); }
  const c = cleaver(mats); c.position.set(0.55, 0.95, 0.6); c.rotation.set(0, 0.5, 0); g.add(c); const b = bucket(mats); b.position.set(0.95, 0, 0.5); g.add(b); const k = goreAt(mats, 'chunk1', 1); if (k) { k.position.set(0.3, 0.91, 0.2); g.add(k); }
  const s = writing(0.5, 0.2, (x, w, h) => { x.fillStyle = '#b8b09a'; x.fillRect(0, 0, w, h); x.strokeStyle = '#2a2018'; x.lineWidth = 5; x.strokeRect(4, 4, w - 8, h - 8); x.fillStyle = '#2a1a12'; x.textAlign = 'center'; x.font = 'bold 40px "Courier New", monospace'; x.fillText('STATION ' + n, w / 2, h * 0.64); }); s.position.set(0, 1.85, 0.02); g.add(s);
  const l = new THREE.Mesh(new THREE.SphereGeometry(0.035, 12, 8), new THREE.MeshBasicMaterial({ color: new THREE.Color(0.3, 4, 0.6) })); l.position.set(0.36, 1.85, 0.04); g.add(l); g.userData = { light: l, clv: c }; return g;
}
const NEED = 6;
export class Busy {
  constructor(G) { this.G = G; this.list = []; this.now = null; this.el = null; }
  place(B, mats, n, onWall, nav) {
    for (let i = 0; i < n; i++) {
      const s = B.takeWall(([x, y]) => !B.inWing(x, y)); if (!s) break; const [x, y, [dx, dy]] = s, cx = (x + 0.5) * 2, cz = (y + 0.5) * 2, o = stationProp(mats, i + 1), px = cx + dx * 0.98, pz = cz + dy * 0.98; o.position.set(px, 0, pz); o.rotation.y = Math.atan2(-dx, -dy); B.group.add(o);
      B.colliders.push({ x0: px - Math.abs(dy) * 0.88 - (dx > 0 ? 0.76 : dx < 0 ? 0 : 0), z0: pz - Math.abs(dx) * 0.88 - (dy > 0 ? 0.76 : 0), x1: px + Math.abs(dy) * 0.88 + (dx < 0 ? 0.76 : 0), z1: pz + Math.abs(dx) * 0.88 + (dy < 0 ? 0.76 : 0), hunters: true });
      this.list.push({ o, pos: new THREE.Vector3(px - dx * 0.4, 1, pz - dy * 0.4), stand: new THREE.Vector3(px - dx * 1.12, 0, pz - dy * 1.12), back: new THREE.Vector3(px - dx * 2.05, 0, pz - dy * 2.05), yaw: Math.atan2(-dx, -dy), used: false });
    } void onWall; void nav;
  }
  interactables() { return this.now ? [] : this.list.filter((s) => !s.used).map((s) => ({ pos: s.pos, range: 1.75, minFacing: 0.3, label: 'E — LOOK BUSY', use: () => this.start(s) })); }
  start(s) {
    const G = this.G, near = G.hunters.find((h) => !h.mother && h.state === 'chase' && h.pos.distanceTo(G.player.pos) < 3.2); this.now = { s, t: 0, k: 0, dir: 1, zone: 0.5, w: 0.17, cuts: 0, miss: 0, idle: 0, boss: null, watched: 0, fooled: !near, jolt: 0 }; this.roll();
    G.player.pos.copy(s.stand); G.player.yaw = s.yaw; G.player.pitch = -0.42; G.player.crouch = false; G.audio.clank(s.pos, 0.25); this.ui(true); if (!G.seenBusy) { G.seenBusy = true; G.say('Do the job. Cut on the mark. Don’t stop while he’s watching.', 4.5); }
  }
  roll() { const b = this.now; b.zone = 0.2 + Math.random() * 0.6; b.w = Math.max(0.085, 0.17 - b.cuts * 0.008 - (this.G.D.ai || 0) * 0.012); b.sp = 0.62 + b.cuts * 0.035 + (this.G.D.ai || 0) * 0.07; b.cut = false; }
  ui(on) {
    if (!this.el) { const e = (this.el = document.createElement('div')); e.id = 'busy'; e.style.cssText = 'position:absolute;left:50%;bottom:24%;width:min(420px,70vw);height:54px;transform:translateX(-50%);pointer-events:none;opacity:0;transition:opacity .2s'; e.innerHTML = '<svg viewBox="0 0 420 54" style="width:100%;overflow:visible"><path d="M10 27H410" stroke="#b9ad95" stroke-width="1.5" stroke-dasharray="7 6" opacity=".55"/><rect class="z" y="12" height="30" fill="#8c1410" opacity=".78"/><path class="m" d="M0 2L7 14L2.5 14L2.5 52L-2.5 52L-2.5 14L-7 14Z" fill="#e8dfca"/></svg>'; document.getElementById('hud').appendChild(e); this.z = e.querySelector('.z'); this.m = e.querySelector('.m'); }
    this.el.style.opacity = on ? 1 : 0;
  }
  stop() { this.now = null; this.ui(false); }
  chop(press) {
    const b = this.now, G = this.G, hit = Math.abs(b.k - b.zone) < b.w / 2; b.idle = 0;
    if (hit) { b.cuts++; if (b.boss) b.watched++; G.audio.crunch(0.7); G.audio.squelch(0.8); G.player.shake = Math.max(G.player.shake, 0.18); b.swing = 1; this.m.setAttribute('fill', '#ffffff'); if (Math.random() < 0.6 && G.spatter) G.spatter(); G.noise(G.player.pos, 7, false, 'work'); this.roll(); }
    else { if (press) { G.audio.clank(b.s.pos, 0.6); b.swing = 1; } if (b.boss) { b.miss++; if (b.miss >= 2) { const h = b.boss; this.stop(); G.onHit(h); return; } b.jolt = 1; G.damage = 0.55; G.scare = 1; G.player.shake = 1.1; G.audio.clank(G.player.pos, 1); G.audio.growl(b.boss.pos, 1); G.say('He leans in.', 2.2); } this.roll(); }
  }
  // true while it has hold of you
  update(dt, tapped, keys) {
    const b = this.now, G = this.G; if (!b) return false; const pl = G.player; b.t += dt; b.idle += dt; b.jolt = Math.max(0, b.jolt - dt * 1.4); b.k += b.dir * b.sp * dt; if (b.k > 1) { b.k = 1; b.dir = -1; } else if (b.k < 0) { b.k = 0; b.dir = 1; }
    b.swing = Math.max(0, (b.swing || 0) - dt * 4); const c = b.s.o.userData.clv; c.position.set(0.12 + b.k * 0.1, 0.98 + Math.sin(Math.min(1, b.swing * 1.3) * Math.PI) * 0.32, 0.52); c.rotation.set(0, 1.45, -Math.sin(b.swing * Math.PI) * 0.7);
    this.z.setAttribute('x', 10 + (b.zone - b.w / 2) * 400); this.z.setAttribute('width', b.w * 400); this.m.setAttribute('transform', `translate(${10 + b.k * 400} ${b.swing > 0.5 ? 6 : 0})`); if (b.swing < 0.4) this.m.setAttribute('fill', '#e8dfca');
    if (b.t > 0.25 && (tapped('KeyE') || tapped('Space') || tapped('Mouse0'))) { this.chop(true); if (!this.now) return true; }
    else if (b.boss && b.idle > 2.7) this.chop(false);
    if (!this.now) return true;
    let e = pl.yaw - b.s.yaw; e = Math.atan2(Math.sin(e), Math.cos(e)); if (Math.abs(e) > 2.3) e = Math.sign(e) * 2.3; pl.yaw = b.s.yaw + e * (1 - Math.min(1, dt * 0.9)); pl.pos.x = b.s.stand.x; pl.pos.z = b.s.stand.z; // (you can look round. You'll wish you hadn't)
    if (b.boss && b.watched >= NEED) { const h = b.boss; b.s.used = true; b.s.o.userData.light.material.color.setRGB(3, 0.1, 0.05); G.audio.sniff(h.pos); h.busyCalm = 12; h.awareness = 0; h.setState('patrol'); h.path = null; this.stop(); G.say('He moves on.', 2.5); if (G.onFooled) G.onFooled(); return false; }
    if (['KeyW', 'KeyA', 'KeyS', 'KeyD'].some((k) => keys.has(k)) && b.t > 0.5) { const h = b.boss; this.stop(); if (h) { h.setState('chase'); h.lastSeen = pl.pos.clone(); } return false; }
    return true;
  }
  // what he does about it. true: he's dealt with here this frame (monster.js asks first)
  brain(h, dt, t, pose) {
    const b = this.now; if (h.busyCalm > 0) h.busyCalm -= dt; if (!b || h.mother || h.state === 'stunned' || h.state === 'grab') return false;
    if (!b.boss) { const d = h.pos.distanceTo(this.G.player.pos); if (b.t < 0.9 || !b.fooled) return false; if (!(['chase', 'alert', 'heard', 'investigate', 'stalk', 'search', 'listen', 'attack'].includes(h.state) || d < 9)) return false; b.boss = h; h.setState('inspect'); h.struck = false; h.swing = 0; h.awareness = 0; b.idle = 0; }
    if (b.boss !== h) return false; const to = b.s.back, dx = to.x - h.pos.x, dz = to.z - h.pos.z, d = Math.hypot(dx, dz); h.stateT += dt; h.pathT += dt;
    if (d > 0.25) { if (!h.path || h.pathT > 1) h.pathTo(to); const p = h.path; while (p && p.length > 1 && Math.hypot(p[0].x - h.pos.x, p[0].z - h.pos.z) < 0.35) p.shift(); const q = p && p[0] ? p[0] : to, ax = q.x - h.pos.x, az = q.z - h.pos.z, l = Math.hypot(ax, az) || 1, sp = d > 6 ? 3 : 1.5; h.speed += (sp - h.speed) * Math.min(1, dt * 4); h.pos.x += (ax / l) * Math.min(l, h.speed * dt); h.pos.z += (az / l) * Math.min(l, h.speed * dt); let e = Math.atan2(ax, az) - h.yaw; e = Math.atan2(Math.sin(e), Math.cos(e)); h.yaw += e * Math.min(1, dt * 6); b.idle = d > 3 ? 0 : b.idle; }
    else { h.speed *= 1 - Math.min(1, dt * 8); let e = b.s.yaw + Math.PI - Math.PI - h.yaw; e = Math.atan2(Math.sin(e), Math.cos(e)); h.yaw += e * Math.min(1, dt * 5); }
    h.gait += h.speed * dt * 2.6; const sway = Math.sin(t * 0.8) * 0.06, lean = b.jolt; pose(h.body, { gait: h.gait, speed: h.speed, mode: 'walk', t, jawOpen: 0.15 + lean * 0.7 + Math.max(0, Math.sin(t * 1.7)) * 0.12, twitch: { x: 0.25 + lean * 0.5, y: sway, z: sway * 2 + Math.sin(t * 0.37) * 0.25, r: Math.sin(t * 0.6) * 0.2 + lean * Math.sin(t * 40) * 0.3 } });
    h.obj.position.copy(h.pos); h.obj.position.x += Math.sin(b.s.yaw + Math.PI) * -0.0 ; h.obj.rotation.y = h.yaw; h.voice.update({ x: h.pos.x, y: 2, z: h.pos.z }, { scrape: h.speed > 0.4 ? 0.7 : 0, breath: 1, growl: lean, occluded: false }); return true;
  }
}

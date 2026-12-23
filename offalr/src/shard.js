// The shard: a curved piece of brown glaze, always warm. Hold it up (V) and look, and you're looking out of him: where he
// is, where he's going, and, if he's that close, you, standing there with your torch. He feels it. Too long, and he
// knows where you are. (What it's a piece of is in a pantry on B6.)
import * as THREE from 'three';
import { makeBody } from './props.js';

export class Shard {
  constructor(G, mats) { this.G = G; this.mats = mats; this.cam = new THREE.PerspectiveCamera(88, 1, 0.12, 60); this.on = false; this.k = 0; this.heat = 0; this.cool = 0; this.me = null; }
  // you, as he sees you: made at floor load so nothing is built the first time
  ready() { if (this.me || !THREE.REMASTERED) return; THREE.ownRandom(() => { const b = (this.me = makeBody(this.mats, Math.random, { dead: false, cloth: this.mats.coverall, skin: this.mats.skin })); b.arms[0].rotation.set(-0.9, 0, -0.1); b.arms[0].userData.el.rotation.x = -0.5; b.arms[1].rotation.z = 0.12; b.root.visible = false; }); }
  who() { const p = this.G.player.pos; return this.G.hunters.slice().sort((a, b) => a.pos.distanceTo(p) - b.pos.distanceTo(p))[0]; }
  update(dt, held, aspect) {
    const G = this.G, pl = G.player, h = this.who(); this.cool -= dt;
    const want = held && G.inv.shard && h && h.state !== 'grab' && this.cool <= 0 && !G.frozen && !(G.busy && G.busy.now); this.k += ((want ? 1 : 0) - this.k) * Math.min(1, dt * 7); if (held && G.inv.shard && !h && this.cool <= 0) { G.say('Nothing looks back.', 2); this.cool = 3; }
    if (want && !this.on) { this.on = true; G.audio.whisper(pl.pos); G.audio.setMuffle(true); } else if (!want && this.on) this.off();
    this.heat = Math.max(0, this.heat + (this.on ? dt / 7.5 : -dt / 12)); if (this.on && this.heat >= 1) { this.off(); this.cool = 18; G.scare = 1; G.flash = 0.35; G.audio.stinger(); G.say('He felt that.', 2.6); h.hear({ pos: pl.pos.clone(), radius: 9999, loud: true, rush: true }); }
    if (!this.on) return null; const c = this.cam; c.aspect = aspect; h.obj.updateMatrixWorld(true); const e = h.body.head; e.getWorldPosition(c.position); const y = h.yaw + Math.sin(performance.now() / 900) * 0.06; c.position.x += Math.sin(y) * 0.26; c.position.z += Math.cos(y) * 0.26; c.position.y = Math.max(1.5, c.position.y); c.rotation.set(-0.1 + Math.sin(performance.now() / 1300) * 0.03, y + Math.PI, Math.sin(performance.now() / 1700) * 0.07, 'YXZ'); c.fov = 88 - this.k * 6; c.updateProjectionMatrix(); c.updateMatrixWorld(true);
    h.obj.visible = false; this.hid = h; if (this.me) { const m = this.me.root; m.visible = !pl.hidden; m.position.set(pl.pos.x, pl.crouch ? 0.72 : 0.95, pl.pos.z); m.rotation.y = pl.yaw + Math.PI; this.me.legs.forEach((l) => { l.rotation.x = pl.crouch ? -1.1 : 0; l.userData.knee.rotation.x = pl.crouch ? 1.7 : 0; }); this.me.torso.rotation.x = pl.crouch ? 0.5 : 0; }
    return c;
  }
  off() { this.on = false; this.G.audio.setMuffle(false); if (this.hid) this.hid.obj.visible = true; this.hid = null; if (this.me) this.me.root.visible = false; }
}

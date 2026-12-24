// Gameplay photographs for judging the picture: node tools/look.mjs out.jpg '<floor>:<view>[,<view>...]' ... [--gfx=high] [--w=1280 --h=720] [--classic]
// views: a room type (stands in its corner looking across), 'corpse', 'foreman', 'lift', 'r3' (room index), or 'x/z/yaw/pitch'
// Prints draw calls / triangles for each. Headless Chromium is SwiftShader: frame times mean nothing, counts do.
import { chromium } from '/opt/node22/lib/node_modules/playwright/index.mjs';
import { writeFileSync } from 'node:fs';
const args = process.argv.slice(2), opt = (k, d) => (args.find((a) => a.startsWith('--' + k + '=')) || '').split('=')[1] || d;
const [out, ...jobs] = args.filter((a) => !a.startsWith('--'));
const W = +opt('w', 1280), H = +opt('h', 720), gfx = opt('gfx', 'high');
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
const p = await b.newPage({ viewport: { width: W, height: H } });
p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => m.type() === 'error' && console.log('CON', m.text().slice(0, 400)));
await p.goto(`http://localhost:8090/offalr/?gfx=${gfx}&dyn=0`); await p.waitForFunction(() => window.__offal, null, { timeout: 60000 });
await p.evaluate(() => { document.querySelector('#warn')?.click(); });
// (the game's own loop is stopped: only the frames asked for are drawn)
await p.evaluate(() => { window.__raf = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = () => 0; });
const shots = [];
for (const j of jobs) {
  const [f, vs] = j.split(':');
  await p.evaluate((f) => { const o = window.__offal; o.G.state = 'menu'; o.startRun('story', true, 'normal', { floor: +f }); let k = 0; while (o.G.state === 'transition' && k++ < 900) { o.G.warming = false; o.updateTransition(0.05); } if (o.G.state === 'letter') o.G.state = 'play'; o.G.dev = { ghost: true }; o.player.inLift = false; o.step(1 / 30, 60); return o.surfReady(); }, f);
  await p.evaluate(() => window.__offal.surfReady().then(() => 0));
  for (const v of vs.split(',')) {
    const info = await p.evaluate(async (v) => {
      const o = window.__offal, G = o.G, T = 2, pl = o.player;
      let x, z, yaw = 0, pitch = -0.08;
      const at = (tx, tz, d, h) => { let best = null; for (let i = 0; i < 24; i++) { const a = i / 24 * 6.283, px = tx + Math.sin(a) * d, pz = tz + Math.cos(a) * d, t = G.L.grid[Math.floor(pz / T) * G.L.W + Math.floor(px / T)]; if (t && !G.L.block[Math.floor(pz / T) * G.L.W + Math.floor(px / T)]) { best = [px, pz]; break; } } if (!best) best = [tx, tz + d]; x = best[0]; z = best[1]; yaw = Math.atan2(-(tx - x), -(tz - z)); pitch = Math.atan2(h - 1.6, Math.hypot(tx - x, tz - z)); };
      G.hunters.forEach((h) => { h.pos.set(-50, 0, -50); h.setState && h.setState('patrol'); });
      if (v.includes('/')) [x, z, yaw, pitch] = v.split('/').map(Number);
      else if (v === 'corpse') { const c = G.B.corpses[0]; const q = c.pos || c.obj.position; at(q.x, q.z, 1.5, 0.15); }
      else if (v === 'foreman') { const h = G.hunters[0]; const r = G.L.rooms[1]; h.pos.set((r.x + r.w / 2) * T, 0, (r.y + r.h / 2) * T); at(h.pos.x, h.pos.z, 2.2, 1.5); h.yaw = Math.atan2(x - h.pos.x, z - h.pos.z); }
      else { const r = /^r\d+$/.test(v) ? G.L.rooms[+v.slice(1)] : G.L.rooms.find((q) => q.type === v); if (!r) return { miss: G.L.rooms.map((q) => q.type).join(' ') };
        x = (r.x + 0.6) * T; z = (r.y + 0.6) * T; const cx = (r.x + r.w - 0.8) * T, cz = (r.y + r.h - 0.8) * T; yaw = Math.atan2(-(cx - x), -(cz - z)); }
      pl.pos.x = x; pl.pos.z = z; pl.yaw = yaw; pl.pitch = pitch; pl.vel && pl.vel.set && pl.vel.set(0, 0, 0);
      for (const id of ['hud', 'blood', 'touch', 'osd']) { const e = document.getElementById(id); if (e) e.style.opacity = 0; }
      o.step(1 / 60, 3); pl.pos.x = x; pl.pos.z = z; pl.yaw = yaw; pl.pitch = pitch; o.post.snap();
      for (let i = 0; i < 3; i++) { o.renderer.info.reset(); o.post.render(o.scene, o.player.cam); } await new Promise((r) => window.__raf(r));
      const i = o.renderer.info.render; return { calls: i.calls, tris: i.triangles, vis: G.vis && G.vis.stats.join("/") };
    }, v);
    const buf = await p.screenshot({ type: 'jpeg', quality: 82, timeout: 90000 }); shots.push([`${f}:${v}`, buf]); console.log(f, v, JSON.stringify(info));
  }
}
const cols = +opt('cols', shots.length > 1 ? 2 : 1), cw = +opt('cw', cols > 1 ? 800 : W);
const q = await b.newPage({ viewport: { width: cols * cw, height: 100 } });
await q.setContent('<body style="margin:0;background:#000;display:flex;flex-wrap:wrap;color:#fff;font:14px monospace">' + shots.map(([n, d]) => `<div style="position:relative;width:${cw}px"><img style="width:100%;display:block" src="data:image/jpeg;base64,${d.toString('base64')}"><b style="position:absolute;left:4px;top:4px;background:#000a">${n}</b></div>`).join(''));
await q.screenshot({ path: out, fullPage: true, type: 'jpeg', quality: 82 });
await b.close();

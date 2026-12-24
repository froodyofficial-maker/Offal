// Contact sheet of death films: node tools/films.mjs out.jpg id[,id...] [--n=8] [--w=400]   (dev server on 8090)
import { chromium } from '/opt/node22/lib/node_modules/playwright/index.mjs';
import { writeFileSync } from 'node:fs';
const args = process.argv.slice(2), opt = (k, d) => (args.find((a) => a.startsWith('--' + k + '=')) || '').split('=')[1] || d, [out, ids] = args.filter((a) => !a.startsWith('--')), N = +opt('n', 8), W = +opt('w', 400), H = Math.round(W * 9 / 16);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: W, height: H } }); p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => m.type() === 'error' && console.log('CON', m.text().slice(0, 300)));
await p.goto('http://localhost:8090/offalr/?gfx=medium&dyn=0'); await p.waitForFunction(() => window.__offal, null, { timeout: 60000 }); await p.evaluate(() => { document.querySelector('#warn')?.click(); });
const shots = [];
await p.evaluate(() => { window.__raf = window.requestAnimationFrame.bind(window); window.requestAnimationFrame = () => 0; });
for (const id of ids.split(',')) {
  const dur = await p.evaluate((id) => { const o = window.__offal; if (o.G.replay) { o.G.replay.dispose(); o.G.replay = null; } o.G.state = 'menu'; o.startReplay(id); return o.G.replay.dur; }, id);
  await p.evaluate(() => window.__offal.surfReady().then(() => 0));
  for (let i = 0; i < N; i++) {
    const t = await p.evaluate(async (T) => { const o = window.__offal, c = o.G.replay; if (!c) return -1; while (c.t < T && !c.update(1 / 30)); for (const q of document.querySelectorAll('#hud,#osd,.replay,#replay')) q.style.opacity = 0; o.post.snap(); for (let i = 0; i < 2; i++) { const u = o.post.u; u.fear.value = c.fear; u.flash.value = c.flash; u.blackout.value = c.blackout; o.post.render(c.scene, c.cam); } await new Promise((r) => window.__raf(r)); return c.t; }, dur * (i + 0.6) / N);
    shots.push([`${id} ${t.toFixed(1)}`, await p.screenshot({ type: 'jpeg', quality: 80 })]);
  }
  console.log(id, dur);
}
const q = await b.newPage({ viewport: { width: 4 * W, height: 100 } });
await q.setContent('<body style="margin:0;background:#000;display:flex;flex-wrap:wrap;color:#fff;font:12px monospace">' + shots.map(([n, d]) => `<div style="position:relative;width:${W}px"><img style="width:100%;display:block" src="data:image/jpeg;base64,${d.toString('base64')}"><b style="position:absolute;left:3px;top:2px">${n}</b></div>`).join(''));
writeFileSync(out, await q.screenshot({ fullPage: true, type: 'jpeg', quality: 80 })); await b.close();

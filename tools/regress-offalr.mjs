// OFFAL: REMASTERED regression pass (same checks as regress-offal.mjs): pass/fail lines only, no screenshots
import { chromium } from '/opt/node22/lib/node_modules/playwright/index.mjs';
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const p = await b.newPage({ viewport: { width: 480, height: 300 } });
const errs = []; p.on('pageerror', (e) => errs.push(e.message)); p.on('console', (m) => m.type() === 'error' && errs.push('console: ' + m.text()));
await p.goto('http://localhost:8090/offalr/'); await p.evaluate(() => localStorage.clear()); await p.reload(); await p.waitForTimeout(600); await p.click('#warn');
// --part=1/4: every fourth check, so four of these can run side by side
const [part, parts] = ((process.argv.find((a) => a.startsWith('--part=')) || '--part=1/1').slice(7)).split('/').map(Number); let nth = 0;
const res = [];
const check = async (name, fn, arg) => {
  if (nth++ % parts !== part - 1) return;
  const n = errs.length;
  let r;
  try { r = await p.evaluate(fn, arg); } catch (e) { r = { ok: false, why: e.message.split('\n')[0] }; }
  const ok = r && r.ok && errs.length === n;
  const line = (`${ok ? 'PASS' : 'FAIL'}  ${name}${r && r.info ? '  ' + r.info : ''}${!ok ? '  ' + ((r && r.why) || '') + ' ' + errs.slice(n).join(' | ').slice(0, 300) : ''}`); res.push(line); console.log(line);
};
// a run up to play, ghosted so nothing kills the pass mid-check
const enter = `(mode, floor, diff) => { const o = window.__offal; o.G.state = 'menu'; o.startRun(mode, true, diff || 'normal', { floor }); let k = 0; while (o.G.state === 'transition' && k++ < 900) (o.G.warming = false, o.updateTransition(0.05)); o.G.dev = { ghost: true }; o.player.inLift = false; return o.G.state; }`;
await check('menu: no Crew, no Play as the Foreman', () => ({ ok: !document.getElementById('lobby') && !document.querySelector('[data-act=lobby]') && !document.getElementById('btnHunt') && !document.querySelector('[data-act=hunt]') }));
for (let f = 0; f <= 10; f++) {
  await check(`story floor ${f}`, new Function('f', `const enter = ${enter}; const st = enter('story', f); const o = window.__offal; if (st !== 'play' && st !== 'letter') return { ok: false, why: 'state ' + st };
    if (o.G.state === 'letter') o.G.state = 'play';
    const s2 = o.step(1 / 30, 150); o.findInteract && o.findInteract();
    return { ok: o.G.depth === f && ['play', 'letter'].includes(s2), info: o.G.info.name + ' tags ' + o.G.D.tags + ' lockers ' + o.G.B.lockers.length + ' filled ' + o.G.B.lockers.filter((l) => l.filled).length };`), f);
}
// a floor's teardown must only free what was painted for it: a shared texture freed and then drawn again re-uploads
// from its canvas, and on real GPUs that canvas may be gone (blank walls)
await check('floor teardown keeps shared textures', new Function(`const enter = ${enter}; const o = window.__offal; let T = null;
  o.scene.traverse((x) => { if (!T && x.material && x.material.map) T = x.material.map; }); if (!T) enter('story', 1), o.scene.traverse((x) => { if (!T && x.material && x.material.map) T = x.material.map; });
  let P = Object.getPrototypeOf(T); while (P && !Object.prototype.hasOwnProperty.call(P, 'dispose')) P = Object.getPrototypeOf(P);
  const gone = new WeakSet(), orig = P.dispose; P.dispose = function () { gone.add(this); return orig.call(this); };
  let bad = 0;
  try { for (const f of [3, 3, 4, 6, 8, 3, 7, 1]) { enter('story', f); o.scene.traverse((x) => { for (const m of [].concat(x.material || [])) for (const k in m) if (m[k] && m[k].isTexture && gone.has(m[k])) bad++; }); } } finally { P.dispose = orig; }
  return { ok: bad === 0, info: bad + ' freed textures back in use' };`));
await check('next floor via the lift', new Function(`const enter = ${enter}; enter('story', 2); const o = window.__offal; o.nextFloor(); let k = 0; while (o.G.state === 'transition' && k++ < 900) (o.G.warming = false, o.updateTransition(0.05)); return { ok: o.G.depth === 3 && o.G.state === 'play' };`));
await check('overtime, hard', new Function(`return (${enter})('overtime', 3, 'hard') === 'play' && window.__offal.step(1 / 30, 200) === 'play' ? { ok: true } : { ok: false };`));
await check('save + resume mid-floor', new Function(`const enter = ${enter}; enter('story', 4); const o = window.__offal; o.step(1 / 30, 60); o.player.pos.x += 1.5; const x = o.player.pos.x;
  o.G.saveT = -1; o.step(1 / 30, 2); const snap = o.save.snap; if (!snap) return { ok: false, why: 'no snapshot' };
  o.G.state = 'menu'; o.startRun('story', false, null, { resume: snap }); let k = 0; while (o.G.state === 'transition' && k++ < 900) (o.G.warming = false, o.updateTransition(0.05));
  return { ok: o.G.depth === 4 && Math.abs(o.player.pos.x - x) < 0.6, info: 'dx ' + Math.abs(o.player.pos.x - x).toFixed(2) };`));
await check('lockers: first is the scare, then hide/unhide works', new Function(`const enter = ${enter}; enter('overtime', 3); const o = window.__offal, B = o.G.B;
  const first = o.G.lockerScare; const lk = B.lockers[0]; o.openFilled(lk); const free = B.lockers.find((l) => !l.filled);
  o.hide(free); const hid = o.player.hidden === free; o.step(1 / 30, 30);
  return { ok: first && !o.G.lockerScare && lk.filled === 'open' && !!lk.slump && hid };`));
await check('scale: over the target opens it', new Function(`const enter = ${enter}; enter('story', 7); const o = window.__offal; const sc = o.G.puzzles.list ? o.G.puzzles.list.find((q) => q.cuts) : null;
  const all = sc || Object.values(o.G.puzzles).flat().find((q) => q && q.cuts); if (!all) return { ok: false, why: 'no scale on B7' };
  const heavy = all.cuts.slice().sort((a, b) => b.w - a.w); all.carry = heavy.slice(0, 2); all.put(); while (!all.done && heavy.length > 2) { all.carry = heavy.splice(2, 2); all.put(); }
  return { ok: all.done && all.total >= all.target, info: all.total + '/' + all.target };`));
for (const id of ['rope', 'exit', 'grinder', 'fan', 'eaten', 'rack', 'torn', 'minced', 'packed', 'beaten', 'brains', 'smoke', 'forklift', 'mother', 'process']) {
  await check(`cutscene ${id}`, new Function('id', `const o = window.__offal; if (o.G.replay) { o.G.replay.dispose(); o.G.replay = null; } o.G.state = 'menu'; o.startReplay(id); const cs = o.G.replay; let k = 0, done = false;
    while (!done && k++ < 1200) done = cs.update(1 / 30); const t = cs.t; cs.dispose(); o.G.replay = null; o.G.state = 'menu'; return { ok: done, info: t.toFixed(1) + 's' };`), id);
}
// ---- the farmhouse, the work stations, the shard ----
await check('B6: Mother hears you move when she listens, and only then', new Function(`const enter = ${enter}; enter('story', 6); const o = window.__offal, G = o.G, h = G.hunters[0]; if (!h || !h.mother) return { ok: false, why: 'no Mother' }; G.dev = null; G.lockerScare = false;
  const pl = o.player, r = G.L.rooms[1]; const put = () => { pl.pos.set((r.cx + 0.5) * 2, 0, (r.cy + 0.5) * 2); h.pos.copy(pl.pos); h.pos.x += 7; };
  put(); h.setState('patrol'); h.until = 99; pl.moving = true; h.update(1 / 30, 0); const deaf = h.state === 'patrol';
  put(); h.setState('listen'); h.need = 4; h.moved = 0; h.given = 0; pl.moving = false; for (let i = 0; i < 60; i++) h.update(1 / 30, i / 30); const still = h.state === 'listen';
  h.setState('patrol'); h.setState('listen'); h.moved = 0; h.given = 0; h.need = 4; G.humKey = true; for (let i = 0; i < 60 && h.state === 'listen'; i++) h.update(1 / 30, i / 30); const hummed = h.state === 'patrol'; G.humKey = false;
  put(); h.setState('listen'); h.moved = 0; h.given = 0; h.need = 4; pl.moving = true; for (let i = 0; i < 60 && h.state === 'listen'; i++) h.update(1 / 30, i / 30); const heard = h.state === 'chase'; pl.moving = false;
  return { ok: deaf && still && hummed && heard, info: [deaf, still, hummed, heard].join() };`));
await check('Look Busy: six good cuts and he moves on; two misses and he has you', new Function(`const enter = ${enter}; enter('story', 3); const o = window.__offal, G = o.G, b = G.busy, h = G.hunters[0]; if (!b.list.length) return { ok: false, why: 'no stations' }; G.dev = null; const none = () => false, no = new Set();
  const go = (s) => { h.setState('patrol'); h.busyCalm = 0; b.start(s); b.now.t = 1; h.pos.copy(s.back); h.setState('chase'); h.update(1 / 30, 0); return b.now.boss === h; };
  const s = b.list[0], came = go(s); let k = 0; while (b.now && k++ < 3000) { b.update(1 / 60, none, no); if (b.now && Math.abs(b.now.k - b.now.zone) < 0.02) b.chop(true); if (b.now) h.update(1 / 60, k / 60); } const fooled = s.used && h.state === 'patrol' && G.state === 'play';
  const s2 = b.list[1] || Object.assign(s, { used: false }); go(s2); k = 0; while (b.now && k++ < 3000) { b.update(1 / 60, none, no); if (b.now && Math.abs(b.now.k - b.now.zone) > 0.3) b.chop(true); }
  const caught = G.state !== 'play'; G.state = 'menu'; return { ok: came && fooled && caught, info: [came, fooled, caught].join() + ' stations ' + b.list.length };`));
// (Play as the Foreman is gone from the game)
await check('B10: jobs unlock one after another', new Function(`const enter = ${enter}; enter('story', 10); const o = window.__offal, pz = o.G.puzzles;
  const order = pz.list.map((x) => x.kind).join(','), br = pz.get('breakers');
  const early = pz.interactables().filter((i) => br.switches.some((s) => s.pos === i.pos) && i.use).length;
  const seq = []; for (const p of pz.list) { if (!p.gates) continue; seq.push(pz.step === p); p.solve(); }
  return { ok: order === 'parts,fuses,chained,keypad,breakers,valves,hooks,override' && early === 0 && seq.every(Boolean) && pz.ready && !!o.G.L.wing, info: order };`));
await check('B10: storeys, stairs and parts', new Function(`const enter = ${enter}; enter('story', 10); const o = window.__offal, L = o.G.L, pz = o.G.puzzles, parts = pz.get('parts');
  const unreached = L.dist.filter((d, i) => L.grid[i] && d < 0).length, regs = new Set(L.region.filter((r) => r !== 255));
  // up the stairs: the hall's stairwell carries you over into the offices' twin, and the floor under you climbs
  const s = L.stairs[0], p = new o.THREE.Vector3((s.a.x + 2.5) * 2, 0, (s.a.y + 0.5) * 2); const crossed = !!o.crossPortal(L, p);
  const hp = parts && parts.items.length === 4 && parts.boxes.length >= 10;
  return { ok: unreached === 0 && regs.size === 3 && crossed && Math.abs(p.x - (s.b.x + 2.5) * 2) < 0.01 && hp, info: 'unreached ' + unreached + ' storeys ' + regs.size + ' parts ' + (parts && parts.items.length) + '/' + (parts && parts.boxes.length) };`));
await check('floor card ends on its own (real timers)', () => new Promise((res) => { const o = window.__offal; o.G.state = 'menu'; o.startRun('story', true, 'normal', { floor: 2 }); const t0 = performance.now();
  const iv = setInterval(() => { if (o.G.state !== 'transition' || performance.now() - t0 > 150000) { clearInterval(iv); res({ ok: o.G.state === 'play', info: Math.round((performance.now() - t0) / 1000) + 's' }); } }, 200); }));
await check('story ending plays through', new Function(`const enter = ${enter}; enter('story', 10); const o = window.__offal; o.G.dev = null; o.startEnding();
  return new Promise((r) => setTimeout(r, 1700)).then(() => { if (!o.G.cutscene) return { ok: false, why: 'no ending film' }; let k = 0; while (o.G.state === 'endcine' && k++ < 3000) o.updateEndCine(1 / 30);
  return { ok: o.G.state === 'ending' && o.save.story.done >= 1, info: 'state ' + o.G.state }; });`));
await p.waitForTimeout(500);
console.log(res.filter((l) => l.startsWith('FAIL')).length + ' FAIL of ' + res.length);
console.log(errs.length ? 'ERRORS:\n' + [...new Set(errs)].slice(0, 8).join('\n') : 'no page errors');
await b.close();

// One or more of the game's own objects under plain light: node tools/view.mjs out.jpg '<js expression giving Object3D or array>' [--w --h --d=distance --y=lookat --az=deg]
// In scope: THREE, P (props), P2, P3, B (bodies), F (foreman), K (cutkit), mats, rng, o (the game), and helpers row(...objects), frozen(body)
import { chromium } from '/opt/node22/lib/node_modules/playwright/index.mjs';
const a = process.argv.slice(2), opt = (k, d) => +((a.find((x) => x.startsWith('--' + k + '=')) || '').split('=')[1] ?? d), [out, code] = a.filter((x) => !x.startsWith('--'));
const W = opt('w', 1200), H = opt('h', 700);
const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage({ viewport: { width: W, height: H } });
p.on('pageerror', (e) => console.log('ERR', e.message)); p.on('console', (m) => (m.type() === 'error' || /^>/.test(m.text())) && console.log(m.text().slice(0, 500)));
await p.goto('http://localhost:8090/offalr/?gfx=high&dyn=0'); await p.waitForFunction(() => window.__offal, null, { timeout: 60000 });
await p.evaluate(async ({ code, W, H, d, y, az, amb }) => {
  const I = (n) => import('/offalr/src/' + n + '.js'), [THREE, P, P2, P3, B, F, K, R, S, X] = await Promise.all(['three-r', 'props', 'props2', 'props3', 'bodies', 'foreman', 'cutkit', 'rng', 'surf', 'machines'].map(I)), o = window.__offal, mats = o.mats, rng = R.makeRng(5);
  window.requestAnimationFrame = () => 0;
  const row = (...l) => { const g = new THREE.Group(); l.forEach((x, i) => { const h = new THREE.Group(); h.add(x); h.position.x = (i - (l.length - 1) / 2) * 1.3; g.add(h); }); return g; }, frozen = (b) => { B.freeze(b); return b.root; };
  let obj = await new Function('THREE', 'P', 'P2', 'P3', 'B', 'F', 'K', 'S', 'X', 'o', 'mats', 'rng', 'row', 'frozen', 'return (async () => (' + code + '))()')(THREE, P, P2, P3, B, F, K, S, X, o, mats, rng, row, frozen);
  if (Array.isArray(obj)) obj = row(...obj);
  (await I('detail')).upgradeTree(obj); await S.surfReady();
  const r = new THREE.WebGLRenderer({ antialias: true }); r.setSize(W, H); r.toneMapping = THREE.ACESFilmicToneMapping; r.shadowMap.enabled = true; r.domElement.style.cssText = 'position:fixed;left:0;top:0;z-index:99999'; document.body.appendChild(r.domElement);
  const s = new THREE.Scene(); s.background = new THREE.Color(0x303030); s.add(new THREE.HemisphereLight(0xffffff, 0x554433, amb)); const l = new THREE.SpotLight(0xffffff, 60, 0, 0.7, 0.5, 1.6); l.position.set(2, 3.2, 3.4); l.castShadow = true; l.shadow.mapSize.set(2048, 2048); l.shadow.bias = -0.0004; s.add(l, l.target); const k = new THREE.PointLight(0xbfd0ff, 14); k.position.set(-2.5, 2, -2.5); s.add(k); s.add(obj);
  const c = new THREE.PerspectiveCamera(38, W / H, 0.02, 60); const t = az * Math.PI / 180; c.position.set(Math.sin(t) * d, y + d * 0.18, Math.cos(t) * d); c.lookAt(0, y, 0); l.target.position.set(0, y, 0);
  r.render(s, c); r.render(s, c);
}, { code, W, H, d: opt('d', 4), y: opt('y', 0), az: opt('az', 15), amb: opt('amb', 0.8) });
await p.screenshot({ path: out, type: 'jpeg', quality: 86 }); await b.close();

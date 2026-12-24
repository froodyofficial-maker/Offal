// A trailing // comment that has swallowed the code after it: node tools/check-comments.mjs  (prints suspects, exit 1)
import { readFileSync, readdirSync } from 'node:fs';
let bad = 0; const D = 'offalr/src/';
for (const f of readdirSync(D).filter((x) => x.endsWith('.js'))) readFileSync(D + f, 'utf8').split('\n').forEach((l, i) => {
  const m = /^(.*?\S.*?)(?<!:)\/\/(.*)$/.exec(l); if (!m || /^\s*(\/\/|\*)/.test(l) || (m[1].match(/[`'"]/g) || []).length % 2) return;
  if (/\)\s+(return\b|const |let |if \(|for \(|[\w.]+\s*=[^=]|[\w.]+\([^)]*\);)|;\s*(return\b[^.]*;|const \w+ =|[\w.]+\s*[-+*]?=[^=>])/.test(m[2])) { bad++; console.log(`${f}:${i + 1} ${m[2].slice(0, 140)}`); }
});
process.exit(bad ? 1 : 0);

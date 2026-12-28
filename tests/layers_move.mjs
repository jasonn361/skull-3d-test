// Release check (person 2026-12-19, 2026-12-22: "all layers should animate when they are turned on. The ligaments on
// fingers are static when playing animation"): during a muscle's Play, every part of every other layer that is on
// (ligaments, nerves, and any later layer: whatever is not a bone, cartilage, tooth or muscle) goes with the bones.
// For each muscle played to its full action: every point of such a part that lies on a bone that moved as a whole
// (within 2.5 mm at rest) must end within 5 mm of where that bone carried it.
// usage: NODE_PATH=$(npm root -g) node tests/layers_move.mjs "URL?section=ID" [muscle ids]  -> "LAYERS MOVE: PASS|FAIL"
//        (AT=0.5: halfway through every Play instead of at its end)
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { noDraw, share, at, byEngine } from './motion_opts.mjs';
import { carriedCheck } from './ipad/layers_fn.mjs';
const [url, ...only] = process.argv.slice(2);
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 810, height: 1080 } });
const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto(byEngine(url)); await p.waitForFunction(() => [...(window.skullApp?.viewer?.parts?.keys() || [])].some(k => k.startsWith('muscle.')) && window.skullApp.viewer.level, null, { timeout: 240000 });
await p.waitForTimeout(2500); await noDraw(p);
const ids = share(only.length ? only : await p.evaluate(() => [...window.skullApp.viewer.parts.keys()].filter(k => k.startsWith('muscle.'))));
let bad = 0, n = 0, seen = 0;
for (const id of ids) {
  const r = await p.evaluate(carriedCheck, [id, at]);
  if (r.norow) continue; n++; seen += r.points;
  if (r.left || r.lost) { bad++; console.log(JSON.stringify(r)); }
}
await b.close();
if (errs.length) console.log('page errors:', errs.slice(0, 3));
console.log(`LAYERS MOVE: ${bad || errs.length || !seen ? 'FAIL' : 'PASS'} (${bad} of ${n} motions leave a part behind; ${seen} carried points looked at${at < 1 ? ', at ' + at + ' of the way' : ''})`);
process.exit(bad || errs.length || !seen ? 1 : 0);

// Release check (2026-12-23): at every button on a joint's card every shown muscle, tendon sheet and cartilage goes with its bones.
// In 11.4.0 the biceps' sheet and the palmaris longus stayed where they were while the elbow bent, up to 48 cm off: the joints did
// not know what the muscles' own files say of them, and the checks of the muscles' Plays do not press these buttons.
// What is measured, the limits and what is known to stay behind: tests/ipad/joints_fn.mjs (the iPad check "jointbuttons" looks at
// a part of the buttons).
// usage: NODE_PATH=$(npm root -g) node tests/joint_buttons.mjs "URL?section=ID&level=medium" [motion ids]  -> "JOINT BUTTONS: PASS|FAIL"
//        (AT=0.5: every movement held halfway; PART=1/4: every fourth button, so that four can run side by side; KNOWN=0: what is
//        known counts as a fault too)
// The views that between them have every joint and muscle, 581 buttons, 10 to 40 s each:
//   mix-upper_limb--bone-muscle  mix-pelvis-lower_limb--bone-muscle  mix-vertebral_column-thorax-pelvis--bone-muscle
//   mix-skull-vertebral_column--bone-muscle
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { noDraw, part, at, byEngine } from './motion_opts.mjs';
import { jointButtons, LIMITS, KNOWN } from './ipad/joints_fn.mjs';
const [url, ...only] = process.argv.slice(2);
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 810, height: 1080 } });
const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto(byEngine(url)); await p.waitForFunction(() => [...(window.skullApp?.viewer?.parts?.keys() || [])].some(k => k.startsWith('muscle.')) && window.skullApp.viewer.level, null, { timeout: 240000 });
await p.waitForTimeout(2500); await noDraw(p);
const r = await p.evaluate(jointButtons, { at, part, only: only.length ? only : null, limits: LIMITS });
await b.close();
const bad = new Set(), known = new Set(), pass = process.env.KNOWN === '0' ? {} : KNOWN;
for (const [what, l] of [['its end is off its bone by', r.ends || []], ['is away from where its bones go by', r.away || []]]) {
  const by = new Map(); for (const [m, id, mm, bone, place] of l) by.set(id, [...(by.get(id) || []), [mm, m, bone, place]]);
  for (const [id, x] of by) {
    x.sort((a, c) => c[0] - a[0]); (pass[id] ? known : bad).add(id);
    console.log(`${pass[id] ? 'known: ' : ''}${id} ${what} ${x[0][0]} mm (${x[0][2]}; at rest at ${x[0][3]}) with ${x.slice(0, 4).map((y) => y[1] + (y === x[0] ? '' : ' ' + y[0])).join(', ')}${x.length > 4 ? ' and ' + (x.length - 4) + ' other buttons' : ''}${pass[id] ? ': ' + pass[id] : ''}`);
  }
}
if (errs.length) console.log('page errors:', errs.slice(0, 3));
const ok = r.buttons > 0 && r.held > 0 && ! bad.size && ! errs.length;
console.log(`JOINT BUTTONS: ${ok ? 'PASS' : 'FAIL'} (${bad.size} of ${r.parts || 0} parts off${known.size ? ', ' + known.size + ' known' : ''}; ${r.buttons || 0} of ${r.of || 0} buttons, ${r.looked || 0} points looked at, ${r.level} model${at < 1 ? ', at ' + at + ' of the way' : ''})`);
process.exit(ok ? 0 : 1);

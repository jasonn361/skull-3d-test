// Release check (person 2026-12-19: "all landmarks should move with the animation"): for every muscle with a Play row
// and landmarks, its painted landmark areas, their names' spots and its pins sit on the bent muscle where they sat at
// rest (each within 2 mm of where its nearest resting point went), not left in the air; and so do the same landmarks'
// areas on the muscle's other side (js/twins.js; 2026-12-22: those stayed behind). Looked at in the full action
// and at the Play's start (a Play that starts away from rest, the jaw open, ends where the muscle rests).
// usage: NODE_PATH=$(npm root -g) [PART=1/3] node tests/landmarks_follow.mjs "URL?section=ID" [muscle ids]
//        -> one line per muscle, then "LANDMARKS FOLLOW: PASS|FAIL (...)"; PART as in tests/motion_opts.mjs
//
// 2026-12-22, two faults of this check itself (found on the skull's muscles), corrected here:
// 1. Since 10.1.0 the landmark colours step back while their muscle plays in red (js/feat_landmarks.js, quiet), and the
//    painted areas take up the muscle's shape only when they are drawn (js/regions.js, follow). The check read them
//    while they were hidden, so every muscle that moves over 2 mm failed (26 of 63 on the skull). It now looks at them
//    where they ARE drawn during a Play: with the Play row's own switch "colour the muscles" off the colours stay.
//    There they are measured as strictly as before; and should they not be drawn even so, the muscle fails.
// 2. With no muscle ids it listed the muscles before the landmarks were in, found none and said PASS (0 of 0). It waits
//    for them now; a run that checked nothing fails, and so does an id that is not a part of the view. What was left
//    out (no Play row, no landmarks) is named in the last lines.
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { share } from './motion_opts.mjs';
const [url, ...only] = process.argv.slice(2);
const LIMIT = 2;                 // (mm)
const AT = ['1', '0'];        // (where on the Play's slider: the full action, and the start)
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
const errs = []; p.on('pageerror', (e) => errs.push(e.message));
await p.goto(url);
const any = await p.waitForFunction(() => [...(window.skullApp?.viewer?.parts?.keys() || [])].some(k => k.startsWith('muscle.')), null, { timeout: 240000 }).then(() => true, () => false);
if (!any) { console.log('LANDMARKS FOLLOW: FAIL (no muscle came in with this view: nothing was checked)'); await b.close(); process.exit(1); }
// (the landmarks and the Play rows come in after the model)
await p.waitForFunction(() => window.skullApp.landmarks?.pins?.byPart && window.skullApp.landmarks?.regions?.byPart && window.__motion, null, { timeout: 120000 }).catch(() => {});
await p.waitForTimeout(1500);
// (the ink outlines have no part in this, and in software drawing they are six sevenths of every frame)
await p.evaluate(() => window.skullApp.viewer.setOutlines?.(false));
// (the Play that runs, to wait for its late steps and to see whose it is. The browser keeps the names of the first 250
// files only: should the engine's not be among them, it is asked for under a sister file's name, version and all)
await p.evaluate(async () => { const names = performance.getEntriesByType('resource').map(e => e.name), js = /\/js\/[\w-]+\.js/;
  const src = names.find(n => n.includes('muscle_motion.js')) || names.find(n => js.test(n))?.replace(js, '/js/muscle_motion.js');
  if (!src) return;
  const M = await import(src); const C = Object.values(M).find(f => f?.prototype?.relevel); const o = C.prototype.set; C.prototype.set = function () { window.__mm = this; return o.apply(this, arguments); }; });
const all = await p.evaluate(() => [...window.skullApp.viewer.parts.keys()].filter(k => k.startsWith('muscle.')));
const unknown = only.filter((id) => !all.includes(id));
const ids = share(only.length ? only.filter((id) => all.includes(id)) : all);

// one muscle. { norow } no Play row on its card, { bare } no landmarks, { again } the model changed its level of detail
// while it was measured (the first Play's turn of the view can bring the detailed one in), { error } or the numbers
const one = (id, other) => p.evaluate(async ([id, other, LIMIT, AT]) => {
  const app = window.skullApp, v = app.viewer, L = app.landmarks, wait = (ms) => new Promise(r => setTimeout(r, ms));
  const busy = () => window.__mm?._job || window.__mm?._late, row = () => document.getElementById('motion-range');
  if (!L?.pins?.byPart || !L?.regions?.byPart) return { id, error: 'the landmarks are not loaded' };
  // (a second go: from another part, so that the areas are painted anew, at rest, on the level that came in)
  if (other) { app.pickFromList(other); await wait(400); }
  const old = row();
  app.pickFromList(id);
  for (let w = 0; w < 30 && !(v.selected === id && row() && row() !== old); w++) await wait(100);
  await wait(200);
  if (!row() || v.selected !== id) return { id, norow: true };
  const mesh = v.parts.get(id).mesh;
  for (let w = 0; w < 30 && mesh.geometry.userData.bent; w++) await wait(100);
  if (mesh.geometry.userData.bent) return { id, error: 'still bent after the pick' };
  // (the areas are painted a moment after the pick)
  const lay = () => mesh.children.find(c => c.userData?.landmarkRegions === id);
  for (let w = 0; w < 25 && L.regions.byPart.has(id) && !lay(); w++) await wait(100);
  v.renderNow?.();
  const g = mesh.geometry, rest = g.getAttribute('position').array.slice(), paint = lay(), P0 = paint?.geometry.getAttribute('position').array.slice();
  const V = v.camera.position.constructor, inv = mesh.matrixWorld.clone().invert();
  const nearest = (q) => { let bd = Infinity, bi = 0; for (let i = 0; i < rest.length; i += 3) { const d = (rest[i] - q.x) ** 2 + (rest[i + 1] - q.y) ** 2 + (rest[i + 2] - q.z) ** 2; if (d < bd) { bd = d; bi = i; } } return bi; };
  // at rest: each point's nearest mesh point and offset
  const pts = [];
  for (const pin of L.pins.byPart.get(id) || []) { const w = L.pins.worldPoint(pin.record.id); if (!w) continue; const l = w.clone().applyMatrix4(inv); pts.push({ kind: 'pin', id: pin.record.id, vi: nearest(l), l }); }
  for (const rec of L.regions.byPart.get(id) || []) { const w = L.regions.worldAnchor(rec.id); if (!w) continue; const l = w.clone().applyMatrix4(inv); pts.push({ kind: 'name', id: rec.id, vi: nearest(l), l }); }
  if (!pts.length && !paint) return { id, bare: true };
  // (the areas on its other side, every 20th point: the nearest point of that side's mesh carries it)
  const twins = [...v.parts.values()].flatMap((q) => (q.mesh?.children || []).filter((c) => c.userData?.landmarkTwin && c.geometry).map((c) => {
    const at = c.geometry.getAttribute('position'), at0 = at.array.slice(), of = q.mesh.geometry.getAttribute('position'), was = of.array.slice(), spots = [];
    for (let i = 0; i < at0.length; i += 60) { let bd = Infinity, vi = 0; for (let k = 0; k < was.length; k += 3) { const d = (was[k] - at0[i]) ** 2 + (was[k + 1] - at0[i + 1]) ** 2 + (was[k + 2] - at0[i + 2]) ** 2; if (d < bd) { bd = d; vi = k; } } spots.push([i, vi]); }
    return { name: c.userData.landmarkTwin, at, at0, of, was, spots };
  }));
  // the Play row's switch "colour the muscles": off, the landmark colours stay while the muscle moves
  const colour = () => document.getElementById('motion-highlight'), was = !!colour()?.checked;
  const out = { id, points: pts.length, paint: !!paint, moved_mm: 0, worst_mm: 0, what: '', paint_mm: 0, other_sides: twins.length, other_side_mm: 0 };
  let again = false;
  for (const t of AT) {
    const rng = row(); if (!rng) { out.error = 'the Play row went away'; break; }
    rng.value = t; rng.dispatchEvent(new Event('input')); await wait(150);
    if (![...(window.__mm?.acting || [])].includes(id)) { out.error = 'the Play that ran is not this muscle\'s'; break; }
    if (was && colour()?.checked) { colour().click(); await wait(50); }
    for (let w = 0; w < 300 && busy(); w++) await wait(50);
    v.renderNow?.(); await wait(100);
    for (let w = 0; w < 300 && busy(); w++) await wait(50);
    v.renderNow?.();
    const live = lay();
    if (mesh.geometry !== g || live !== paint) { again = true; break; }
    v._motionFresh?.();   // (a Play the graphics chip puts together: the parts' points as this picture has them)
    const now = g.getAttribute('position').array, M = mesh.matrixWorld;
    let moved = 0;
    for (let i = 0; i < rest.length; i += 3) moved = Math.max(moved, (now[i] - rest[i]) ** 2 + (now[i + 1] - rest[i + 1]) ** 2 + (now[i + 2] - rest[i + 2]) ** 2);
    moved = Math.sqrt(moved) * 1000; out.moved_mm = Math.max(out.moved_mm, +moved.toFixed(1));
    for (const q of pts) {
      const want = new V(now[q.vi] + q.l.x - rest[q.vi], now[q.vi + 1] + q.l.y - rest[q.vi + 1], now[q.vi + 2] + q.l.z - rest[q.vi + 2]).applyMatrix4(M);
      const got = q.kind === 'pin' ? L.pins.worldPoint(q.id) : L.regions.worldAnchor(q.id);
      const d = got ? +(got.distanceTo(want) * 1000).toFixed(1) : 1000; if (d > out.worst_mm) { out.worst_mm = d; out.what = q.kind + ' ' + q.id + ' at ' + t; }
    }
    if (paint) {
      let worst = 0; const P = paint.geometry.getAttribute('position').array, src = paint.userData.src;
      // (not drawn although the muscles are not coloured: the landmarks would be missing while it moves)
      if (!paint.visible) { worst = 1; out.hidden = true; }
      else if (src) for (let i = 0; i < src.length; i++) { const vi = src[i] * 3; for (let k = 0; k < 3; k++) worst = Math.max(worst, Math.abs(P[i * 3 + k] - (now[vi + k] + P0[i * 3 + k] - rest[vi + k]))); }
      else if (moved > LIMIT) worst = 1;
      worst = +(worst * 1000).toFixed(1); if (worst > out.paint_mm) { out.paint_mm = worst; out.paint_at = t; }
    }
    for (const q of twins) for (const [i, k] of q.spots) {
      const d = +(Math.hypot(...[0, 1, 2].map((c) => q.at.array[i + c] - q.at0[i + c] - q.of.array[k + c] + q.was[k + c])) * 1000).toFixed(1);
      if (d > out.other_side_mm) { out.other_side_mm = d; out.other_side_at = q.name + ' at ' + t; }
    }
  }
  if (was && colour() && !colour().checked) { colour().click(); await wait(50); }
  return again ? { id, again: true } : out;
}, [id, other, LIMIT, AT]);

let bad = 0, n = 0, painted = 0;
const norow = [], bare = [], rows = new Map();
const judge = (r) => {
  console.log(JSON.stringify(r));
  if (r.norow) return norow.push(r.id);
  if (r.bare) return bare.push(r.id);
  n++; if (r.paint) painted++;
  if (r.error || r.again || r.worst_mm > LIMIT || r.paint_mm > LIMIT || r.other_side_mm > LIMIT) bad++;
};
const go = async (id) => {
  const other = all.find((x) => x !== id);
  let r = await one(id, null), tries = 1;
  for (; r.again && tries < 3; tries++) r = await one(id, other);
  if (tries > 1) r.tries = tries;
  return r;
};
for (const id of ids) { const r = await go(id); if (r.norow) rows.set(id, r); else judge(r); }
// (a card opened before the Plays' data were in has no Play row either: those once more, now that the rest is through)
for (const id of rows.keys()) judge(await go(id));
await b.close();
if (errs.length) console.log('page errors:', errs.slice(0, 3));
if (unknown.length) console.log('not a part of this view: ' + unknown.join(' '));
if (norow.length) console.log('left out, no Play row: ' + norow.join(' '));
if (bare.length) console.log('left out, no landmarks: ' + bare.join(' '));
if (!n) console.log('nothing was checked: no muscle here has a Play row and landmarks');
const fail = bad || errs.length || unknown.length || !n;
console.log(`LANDMARKS FOLLOW: ${fail ? 'FAIL' : 'PASS'} (${bad} of ${n} fail, painted areas on ${painted}; left out: ${norow.length} without a Play row, ${bare.length} without landmarks)`);
process.exit(fail ? 1 : 0);

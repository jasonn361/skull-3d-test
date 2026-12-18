// Motion check (2026-12-18, the person: "not all muscles have animations", "some animations just show the muscles
// moving but not the body moving"): in a section with muscles, every muscle has a Play row, and every muscle whose
// action turns a joint moves bones in that view (from the start of its action to its end).
// usage: node tests/motion_visible.mjs URL_WITH_?section=ID [muscle ids...]   (NODE_PATH = where playwright is)
// Last line: "MOTION VISIBLE: PASS|FAIL". Run it with tests/motion_attach.mjs for every muscle section before a merge:
//   leg_muscles_view, arm_muscles_view, mix-skull--bone-muscle, mix-vertebral_column--bone-muscle (+ the trunk's)
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
const url = process.argv[2], only = process.argv.slice(3);
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
await p.addInitScript(() => localStorage.setItem('install_hint', JSON.stringify({ ok: true })));
p.on('pageerror', e => console.log('ERR', e.message));
await p.goto(url); await p.waitForFunction(() => [...(window.skullApp?.viewer?.parts?.keys() || [])].some(k => k.startsWith('muscle.')), null, { timeout: 240000 });
await p.waitForTimeout(2500);
const ids = only.length ? only : await p.evaluate(() => [...window.skullApp.viewer.parts].filter(([k, q]) => q.def.layer === 'muscle').map(([k]) => k));
let bad = 0;
for (const id of ids) {
  const r = await p.evaluate(async (id) => {
    const app = window.skullApp, v = app.viewer;
    app.pickFromList(id); await new Promise(r => setTimeout(r, 700));
    const rng = document.getElementById('motion-range');
    if (!rng) return { id, row: false };
    const set = async (t) => { rng.value = String(t); rng.dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 250)); };
    const snap = () => new Map([...v.parts].filter(([k, q]) => q.mesh && q.def.layer !== 'muscle').map(([k, q]) => [k, q.mesh.matrix.elements.slice()]));
    await set(0); const a = snap(); await set(1); const c = snap(); await set(0);
    const moved = [...c].filter(([k, e]) => e.some((x, i) => Math.abs(x - a.get(k)[i]) > 1e-4)).map(([k]) => k);
    return { id, row: true, moved: moved.length, why: !!document.getElementById('motion-why') };
  }, id);
  const st = await p.evaluate((id) => { const d = window.skullApp.viewer; return null; }, id);
  r.joint = await p.evaluate(async (id) => {
    // does the muscle's action turn a joint (not only shorten in place)? read the section's motions files
    const reg = window.__skull.registry.regions.find((x) => x.id === window.__skull.section) || {};
    const urls = [].concat(reg.motions || []);
    const all = await Promise.all(urls.map((u) => fetch(u).then((x) => x.json())));
    return all.some((d) => (d.muscles?.[id] || []).some((m) => d.motions?.[m] && !m.startsWith('contract.')));
  }, id);
  const static_ = await p.evaluate(async (id) => {
    const reg = window.__skull.registry.regions.find((x) => x.id === window.__skull.section) || {};
    const all = await Promise.all([].concat(reg.motions || []).map((u) => fetch(u).then((x) => x.json())));
    return all.some((d) => (d.static || []).includes(id));
  }, id);
  let why = '';
  if (static_) continue;
  if (!r.row) why = 'no Play row';
  else if (r.joint && !r.moved) why = 'its action turns a joint but no bone moves in this view';
  if (why) { bad++; console.log('FAIL', id, why); }
  else console.log('ok  ', id, r.joint ? r.moved + ' bones move' : 'shortens in place', r.why ? '' : '(no "why it matters")');
}
console.log(`${ids.length} muscles, ${bad} failing`);
console.log('MOTION VISIBLE: ' + (bad ? 'FAIL' : 'PASS'));
await b.close(); process.exit(bad ? 1 : 0);

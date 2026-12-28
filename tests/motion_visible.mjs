// Motion check (2026-12-18, the person: "not all muscles have animations", "some animations just show the muscles
// moving but not the body moving"): in a section with muscles, every muscle has a Play row, every muscle whose
// action turns a joint moves bones in that view (from the start of its action to its end), no bone spins, and no Play moves the whole model: each joint turned keeps one of its own bones shown and still (2026-12-19).
// usage: node tests/motion_visible.mjs URL_WITH_?section=ID [muscle ids...]   (NODE_PATH = where playwright is)
// Last line: "MOTION VISIBLE: PASS|FAIL". Run it with tests/motion_attach.mjs for every muscle section before a merge:
//   leg_muscles_view, arm_muscles_view, mix-skull--bone-muscle, mix-vertebral_column--bone-muscle (+ the trunk's)
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { noDraw, share, byEngine } from './motion_opts.mjs';
const url = process.argv[2], only = process.argv.slice(3);
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
await p.addInitScript(() => localStorage.setItem('install_hint', JSON.stringify({ ok: true })));
let errs = 0; p.on('pageerror', e => { errs++; console.log('ERR', e.message); });
await p.goto(byEngine(url)); await p.waitForFunction(() => [...(window.skullApp?.viewer?.parts?.keys() || [])].some(k => k.startsWith('muscle.')), null, { timeout: 240000 });
await p.waitForTimeout(2500); await noDraw(p);
const ids = share(only.length ? only : await p.evaluate(() => [...window.skullApp.viewer.parts].filter(([k, q]) => q.def.layer === 'muscle').map(([k]) => k)));
let bad = 0;
for (const id of ids) {
  const r = await p.evaluate(async (id) => {
    const app = window.skullApp, v = app.viewer;
    app.pickFromList(id); await new Promise(r => setTimeout(r, 700));
    const rng = document.getElementById('motion-range');
    if (!rng) return { id, row: false };
    const set = async (t) => { rng.value = String(t); rng.dispatchEvent(new Event('input')); await new Promise(r => setTimeout(r, 250)); };
    const snap = () => new Map([...v.parts].filter(([k, q]) => q.mesh && q.def.layer !== 'muscle').map(([k, q]) => [k, q.mesh.matrix.elements.slice()]));
    await set(0); const a = snap(); await set(1); const c = snap();
    const moved = [...c].filter(([k, e]) => e.some((x, i) => Math.abs(x - a.get(k)[i]) > 1e-4)).map(([k]) => k);
    // (2026-12-19, the person: fingers spun a full turn) every moved bone's turn, in steps of a tenth of the action:
    // never more than 180 degrees from rest, never a jump of more than 30 degrees between two steps
    const ang = (e) => Math.acos(Math.max(-1, Math.min(1, (e[0] + e[5] + e[10] - 1) / 2))) * 180 / Math.PI;
    let spin = null, prev = new Map();
    for (let k = 0; k <= 10 && moved.length; k++) {
      await set(k / 10); const sn = snap();
      for (const b of moved) { const e = sn.get(b), g = ang(e); const sc = Math.hypot(e[0], e[1], e[2]);
        if (g > 180.5 || Math.abs(sc - 1) > 0.01 || (prev.has(b) && Math.abs(g - prev.get(b)) > 30)) spin = spin || b + ' turns ' + g.toFixed(0) + ' deg at ' + k / 10;
        prev.set(b, g); }
    }
    await set(0);
    // (2026-12-19, the person: "the thorax muscles move the entire model") the bone a joint turns on must be in the
    // view and stay put: a Play that moves nearly every bone shown moves the model, not a body part
    // every joint it turns: one of the joint's own bones that the turn does not carry is shown and stays still
    const reg = window.__skull.registry.regions.find((x) => x.id === window.__skull.section) || {};
    const files = await Promise.all([].concat(reg.motions || []).map((u) => fetch(u).then((x) => x.json())));
    const J = await fetch('content/joints.json').then((x) => x.json());
    // (a chain of joints, the spine's segments: the bone the whole chain rests on, the sacrum, is enough)
    let whole = null, base = [], rests = false;
    for (const d of files) for (const mid of d.muscles?.[id] || []) {
      const m = d.motions?.[mid]; if (!m || m.kind === 'contract' || !m.joint) continue;
      // (the left shoulder's joints are only in the back's own file: they are the right ones' mirror images)
      const own = J.joints?.[m.joint]?.bones || d.joints?.[m.joint]?.bones; if (!own) continue;
      const carried = m.moving || d.joints?.[m.joint]?.moving || J.joints[m.joint]?.moving || [];
      const fixed = own.filter((b) => !carried.includes(b));
      base.push(...fixed);
      if (fixed.some((b) => a.has(b) && !moved.includes(b))) rests = true;
    }
    if (base.length && !rests) whole = 'its joints turn on ' + [...new Set(base)].slice(0, 4).join('/') + ', none of which is shown and still';
    if (moved.length && moved.length === a.size) whole = whole || 'every bone shown moves';
    return { id, row: true, moved: moved.length, whole, spin, why: !!document.getElementById('motion-why') };
  }, id);
  const st = await p.evaluate((id) => { const d = window.skullApp.viewer; return null; }, id);
  r.joint = await p.evaluate(async (id) => {
    // does the muscle's action turn a joint (not only shorten in place)? read the section's motions files
    const reg = window.__skull.registry.regions.find((x) => x.id === window.__skull.section) || {};
    const urls = [].concat(reg.motions || []);
    const all = await Promise.all(urls.map((u) => fetch(u).then((x) => x.json())));
    return all.some((d) => (d.muscles?.[id] || []).some((m) => d.motions?.[m] && d.motions[m].kind !== 'contract'));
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
  else if (r.whole) why = 'moves the whole model: ' + r.whole;
  else if (r.spin) why = 'a bone spins: ' + r.spin;
  if (why) { bad++; console.log('FAIL', id, why); }
  else console.log('ok  ', id, r.joint ? r.moved + ' bones move' : 'shortens in place', r.why ? '' : '(no "why it matters")');
}
console.log(`${ids.length} muscles, ${bad} failing, ${errs} page errors`);
console.log('MOTION VISIBLE: ' + (bad || errs ? 'FAIL' : 'PASS'));
await b.close(); process.exit(bad || errs ? 1 : 0);

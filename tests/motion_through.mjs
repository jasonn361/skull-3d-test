// Muscles that show through others while something moves (2026-12-23): in the full action of each Play the muscles are drawn from six
// sides, every part in a colour of its own, and holes are looked for in the picture of each muscle through which others are seen: deeper
// ones that have come through (the latissimus dorsi through the trapezius as the arm rose, the sternocleidomastoid through the platysma
// as the head bent). What shows like that at rest, from any side, does not count.
// usage: NODE_PATH=$(npm root -g) node tests/motion_through.mjs URL_WITH_?section=ID [ids...]
//   JOINTS=1  the joints' own movement buttons (ids: movements) instead of the muscles' Plays; all those the view's own bones have
//   MOST=2.5  FAIL from this many square centimetres on, of one muscle through another, seen from one side
//   OFF=trapezius,deltoid  the picture without these muscles: does what lies under them hold, too, when one has taken them off?
//   PART=1/3  every third of them, starting with the first: three can run at once
//   POSES=1   as the graphics chip puts the pictures together, out of the poses worked out ahead (js/play_poses.js), not as the engine does
//   AT=0.94   at this place on the way instead of at the end (between two of the poses: 0.94, 0.31)
// Last lines: the sum over all of them, to hold against the live site's, and "MOTION THROUGH: PASS|FAIL".
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { noDraw, share, byEngine, at, POSES, posesIn, fromPoses } from './motion_opts.mjs';
const url = new URL(process.argv[2]), only = process.argv.slice(3), MOST = +(process.env.MOST || 2.5), JOINTS = !!process.env.JOINTS, OFF = (process.env.OFF || '').split(',').filter(Boolean);
url.searchParams.set('level', 'full');
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
await p.addInitScript(() => localStorage.setItem('install_hint', JSON.stringify({ ok: true })));
let errs = 0; p.on('pageerror', e => { errs++; console.log('ERR', e.message); });
// (the worked-out shapes some movements have come as a file of their own, js/muscle_drape.js: how many are on their way)
let shapes = 0; const shape = (d) => (r) => { if (r.url().includes('/content/drape/')) shapes += d; }; p.on('request', shape(1)); p.on('requestfinished', shape(-1)); p.on('requestfailed', shape(-1));
await p.goto(byEngine(url.href)); await p.waitForFunction(() => window.skullApp?.joints && window.skullApp.viewer?.level && [...window.skullApp.viewer.parts.keys()].some(k => k.startsWith('muscle.')), null, { timeout: 240000 });
await p.waitForTimeout(3000);
const all = await p.evaluate(async ([JOINTS, OFF]) => {
  const THREE = await import('three'), app = window.skullApp, v = app.viewer, R = v.renderer, draw = R.render.bind(R), wait = (ms) => new Promise(r => setTimeout(r, ms));
  const parts = [...v.parts].filter(([, q]) => q.mesh), scene = new THREE.Scene(), S = 640, px = new Uint8Array(S * S * 4);
  const target = new THREE.WebGLRenderTarget(S, S, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }), cam = new THREE.PerspectiveCamera(30, 1, 0.01, 50);
  const twins = parts.map(([, q], i) => { const m = new THREE.Mesh(q.mesh.geometry, new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB((i + 1 & 255) / 255, (i + 1 >> 8) / 255, 0, THREE.LinearSRGBColorSpace), side: THREE.DoubleSide, toneMapped: false })); m.matrixAutoUpdate = m.frustumCulled = false; scene.add(m); return m; });
  const off = new Set(OFF.map(k => 'muscle.' + k)); parts.forEach(([k], i) => { twins[i].visible = !off.has(k.replace(/_[rl]$/, '')); });
  const src = performance.getEntriesByType('resource').map(e => e.name).find(n => n.includes('muscle_motion.js')), C = (await import(src)).MuscleMotion, o = C.prototype.set; C.prototype.set = function () { window.__mm = this; return o.apply(this, arguments); };
  const box = new THREE.Box3(); for (const [k, q] of parts) if (k.startsWith('muscle.')) box.union(new THREE.Box3(new THREE.Vector3(...q.def.bbox.min), new THREE.Vector3(...q.def.bbox.max)));
  const mid = box.getCenter(new THREE.Vector3()), far = box.getSize(new THREE.Vector3()).length() / 2 / Math.sin(Math.PI / 12) * 0.92, cm2 = (2 * far * Math.tan(Math.PI / 12) / S * 100) ** 2;
  // "a>b": how many pixels of part a lie in holes of muscle b's picture (what cannot be reached from outside b without crossing it)
  const spots = (side) => {
    parts.forEach(([, q], i) => { twins[i].geometry = q.mesh.geometry; twins[i].matrix.copy(q.mesh.matrix); }); scene.updateMatrixWorld(true);
    cam.position.copy(mid).addScaledVector(new THREE.Vector3(...side).normalize(), far); cam.lookAt(mid); cam.updateMatrixWorld();
    const was = R.getRenderTarget(), colour = R.getClearColor(new THREE.Color()), alpha = R.getClearAlpha(), auto = R.autoClear;
    R.autoClear = true; R.setClearColor(0, 0); R.setRenderTarget(target); draw(scene, cam); R.readRenderTargetPixels(target, 0, 0, S, S, px); R.setRenderTarget(was); R.setClearColor(colour, alpha); R.autoClear = auto;
    const id = (i) => px[4 * i] + 256 * px[4 * i + 1], round = new Map(), out = new Map();
    for (let i = 0; i < S * S; i++) { const k = id(i); if (!k) continue; const x = i % S, y = (i / S) | 0, b = round.get(k); if (!b) round.set(k, [x, x, y, y]); else { if (x < b[0]) b[0] = x; if (x > b[1]) b[1] = x; b[3] = y; } }
    for (const [k, [x0, x1, y0, y1]] of round) if (parts[k - 1][0].startsWith('muscle.')) {
      const w = x1 - x0 + 3, h = y1 - y0 + 3, seen = new Uint8Array(w * h), todo = [0]; seen[0] = 1;   // (its box and one pixel more on each side)
      const at = (i) => { const x = x0 - 1 + i % w, y = y0 - 1 + ((i / w) | 0); return x < 0 || y < 0 || x >= S || y >= S ? 0 : id(y * S + x); };
      while (todo.length) { const i = todo.pop(), x = i % w; for (const j of [x > 0 ? i - 1 : -1, x < w - 1 ? i + 1 : -1, i - w, i + w]) if (j >= 0 && j < w * h && !seen[j] && at(j) !== k) { seen[j] = 1; todo.push(j); } }
      for (let i = 0; i < w * h; i++) if (!seen[i]) { const a = at(i); if (a && a !== k) out.set(a + '>' + k, (out.get(a + '>' + k) || 0) + 1); } }
    return out; };
  const SIDES = { front: [0, 0, 1], back: [0, 0, -1], right: [-1, 0, 0.15], left: [1, 0, 0.15], 'back right': [-0.8, 0.1, -0.6], 'front right': [-0.8, 0.1, 0.6] };
  // what is seen through a muscle's own gaps at rest, from whichever of 26 sides the most: a foot that is only carried along shows the short
  // extensor of the toes between the tendons of the long one from another side than before
  let rest = null; const atRest = () => { if (rest) return; rest = new Map(); for (const x of [-1, 0, 1]) for (const y of [-1, 0, 1]) for (const z of [-1, 0, 1]) if (x || y || z) for (const [k, c] of spots([x || 0.01, y, z || 0.01])) rest.set(k, Math.max(c, rest.get(k) || 0)); };
  window.__go = async (id, end, place) => {
    if (JOINTS) { app.joints.stop(); await wait(50); atRest(); app.joints.hold([id], place); }
    else {
      if (!end && !window.__mm?.motions.some(m => m.from)) return null;   // (most Plays start at rest)
      if (end) { app.pickFromList(id); await wait(700); } const bar = document.getElementById('motion-range'); if (!bar) return null;
      if (v.apartPending) v.cancelApartSoon(); if (v.apart?.on) v.setApart(false, 0); await wait(100); atRest();
      bar.value = String(place); bar.dispatchEvent(new Event('input')); }
    return true; };
  window.__through = () => {
    const list = [];
    for (const [n, s] of Object.entries(SIDES)) for (const [k, c] of spots(s)) { const more = (c - (rest.get(k) || 0)) * cm2, [a, o] = k.split('>').map(i => parts[i - 1][0]); if (more > 0.1 && a.startsWith('muscle.') && o.startsWith('muscle.')) list.push([a.slice(7), o.slice(7), n, +more.toFixed(1)]); }
    if (JOINTS) app.joints.stop(); return list.sort((x, y) => y[3] - x[3]); };
  if (!JOINTS) return [...v.parts.keys()].filter(k => k.startsWith('muscle.'));
  app.joints.load(); for (let i = 0; i < 300 && !app.joints.data; i++) await wait(100);
  const d = app.joints.data, ids = []; for (const j of Object.values(d.joints)) if ((j.moving || []).some(x => v.parts.get(x)?.mesh) && j.bones.some(x => v.parts.get(x)?.mesh && !v.parts.get(x).aux)) for (const m of j.motions || []) if (!['follow', 'posture'].includes(d.motions[m].kind)) ids.push(m); return ids;
}, [JOINTS, OFF]);
await noDraw(p); await posesIn(p);
let fails = 0, n = 0, sum = 0, chip = 0;
for (const id of share(only.length ? only : all)) {
  // (each of the two ends that is not the rest position: a shoulder is drawn back from in front)
  const ends = JOINTS ? await p.evaluate((id) => { const m = window.skullApp.joints.data.motions[id]; return [0, 1].filter((t) => m[t ? 'to' : 'from']); }, id) : [1, 0];
  let bad = 0, done = 0;
  for (const end of ends) {
    if (!await p.evaluate((a) => window.__go(...a), [id, end, end ? at : 1 - at])) continue;
    await p.waitForTimeout(JOINTS ? 60 : 400); while (shapes > 0) { await p.waitForTimeout(100); if (!shapes) await p.waitForTimeout(400); }
    if (POSES && await fromPoses(p)) chip++;
    const r = await p.evaluate(() => window.__through()), worst = r.filter(x => x[3] >= MOST).length;
    done = 1; bad += worst; for (const x of r) sum += x[3];
    if (r.length) console.log(`${worst ? 'FAIL ' : ''}${id}${end ? '' : ' (its start)'}: ${r.slice(0, 4).map(([a, o, side, c]) => `${a} through ${o}, ${side}, ${c} cm2`).join('; ')}`);
  }
  n += done; if (bad) fails++;
}
console.log(`sum of ${n} motions: ${sum.toFixed(1)} cm2 of muscles showing through others, from six sides${POSES ? `, ${chip} pictures from the graphics chip's poses` : ''}`);
console.log(`MOTION THROUGH: ${fails || errs || !n ? `FAIL (${fails} of ${n} motions${errs ? ', ' + errs + ' errors' : ''})` : `PASS (${n} motions)`}`);
await b.close(); process.exit(fails || errs || !n ? 1 : 0);

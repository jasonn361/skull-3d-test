// Muscles that show through others while something moves (2026-12-23): in the full action of each Play the muscles are drawn from six
// sides, every part in a colour of its own, and spots of one muscle are looked for that lie wholly inside another one: a deeper muscle
// that has come through (the latissimus dorsi through the trapezius as the arm rose, the sternocleidomastoid through the platysma as
// the head bent). What shows like that at rest does not count.
// usage: NODE_PATH=$(npm root -g) node tests/motion_through.mjs URL_WITH_?section=ID [ids...]
//   JOINTS=1  the joints' own movement buttons (ids: movements) instead of the muscles' Plays; all those the view's own bones have
//   MOST=2.5  FAIL from this many square centimetres on, of one muscle through another, seen from one side
//   PART=1/3  every third of them, starting with the first: three can run at once
// Last lines: the sum over all of them, to hold against the live site's, and "MOTION THROUGH: PASS|FAIL".
import { createRequire } from 'node:module'; const { chromium } = createRequire(import.meta.url)('playwright');
import { noDraw, share } from './motion_opts.mjs';
const url = new URL(process.argv[2]), only = process.argv.slice(3), MOST = +(process.env.MOST || 2.5), JOINTS = !!process.env.JOINTS;
url.searchParams.set('level', 'full');
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1080, height: 810 } });
await p.addInitScript(() => localStorage.setItem('install_hint', JSON.stringify({ ok: true })));
let errs = 0; p.on('pageerror', e => { errs++; console.log('ERR', e.message); });
// (the worked-out shapes some movements have come as a file of their own, js/muscle_drape.js: how many are on their way)
let shapes = 0; const shape = (d) => (r) => { if (r.url().includes('/content/drape/')) shapes += d; }; p.on('request', shape(1)); p.on('requestfinished', shape(-1)); p.on('requestfailed', shape(-1));
await p.goto(url.href); await p.waitForFunction(() => window.skullApp?.joints && window.skullApp.viewer?.level && [...window.skullApp.viewer.parts.keys()].some(k => k.startsWith('muscle.')), null, { timeout: 240000 });
await p.waitForTimeout(3000);
const all = await p.evaluate(async (JOINTS) => {
  const THREE = await import('three'), app = window.skullApp, v = app.viewer, R = v.renderer, draw = R.render.bind(R), wait = (ms) => new Promise(r => setTimeout(r, ms));
  const parts = [...v.parts].filter(([, q]) => q.mesh), scene = new THREE.Scene(), S = 640, px = new Uint8Array(S * S * 4), seen = new Uint8Array(S * S);
  const target = new THREE.WebGLRenderTarget(S, S, { minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }), cam = new THREE.PerspectiveCamera(30, 1, 0.01, 50);
  const twins = parts.map(([, q], i) => { const m = new THREE.Mesh(q.mesh.geometry, new THREE.MeshBasicMaterial({ color: new THREE.Color().setRGB((i + 1 & 255) / 255, (i + 1 >> 8) / 255, 0, THREE.LinearSRGBColorSpace), side: THREE.DoubleSide, toneMapped: false })); m.matrixAutoUpdate = m.frustumCulled = false; scene.add(m); return m; });
  const box = new THREE.Box3(); for (const [k, q] of parts) if (k.startsWith('muscle.')) box.union(new THREE.Box3(new THREE.Vector3(...q.def.bbox.min), new THREE.Vector3(...q.def.bbox.max)));
  const mid = box.getCenter(new THREE.Vector3()), far = box.getSize(new THREE.Vector3()).length() / 2 / Math.sin(Math.PI / 12) * 0.92, cm2 = (2 * far * Math.tan(Math.PI / 12) / S * 100) ** 2;
  // "a>b": how many pixels of part a lie in spots with nothing but part b round them
  const spots = (side) => {
    parts.forEach(([, q], i) => { twins[i].geometry = q.mesh.geometry; twins[i].matrix.copy(q.mesh.matrix); }); scene.updateMatrixWorld(true);
    cam.position.copy(mid).addScaledVector(new THREE.Vector3(...side).normalize(), far); cam.lookAt(mid); cam.updateMatrixWorld();
    const was = R.getRenderTarget(), colour = R.getClearColor(new THREE.Color()), alpha = R.getClearAlpha(), auto = R.autoClear;
    R.autoClear = true; R.setClearColor(0, 0); R.setRenderTarget(target); draw(scene, cam); R.readRenderTargetPixels(target, 0, 0, S, S, px); R.setRenderTarget(was); R.setClearColor(colour, alpha); R.autoClear = auto;
    const id = (i) => px[4 * i] + 256 * px[4 * i + 1], out = new Map(), todo = []; seen.fill(0);
    for (let s = 0; s < S * S; s++) {
      const me = id(s); if (seen[s] || !me) continue;
      let n = 0, round = 0, open = false; seen[s] = 1; todo.push(s);
      while (todo.length) { const i = todo.pop(), x = i % S, y = (i / S) | 0; n++; if (!x || !y || x === S - 1 || y === S - 1) { open = true; }
        for (const j of [x > 0 ? i - 1 : -1, x < S - 1 ? i + 1 : -1, y > 0 ? i - S : -1, y < S - 1 ? i + S : -1]) { if (j < 0) continue; const o = id(j); if (o === me) { if (!seen[j]) { seen[j] = 1; todo.push(j); } } else if (!o || round && round !== o) open = true; else round = o; } }
      if (!open && round) { const k = me + '>' + round; out.set(k, (out.get(k) || 0) + n); } }
    return out; };
  const SIDES = { front: [0, 0, 1], back: [0, 0, -1], right: [-1, 0, 0.15], left: [1, 0, 0.15], 'back right': [-0.8, 0.1, -0.6], 'front right': [-0.8, 0.1, 0.6] };
  let rest = null; const atRest = () => { rest ||= Object.fromEntries(Object.entries(SIDES).map(([n, s]) => [n, spots(s)])); };
  window.__go = async (id) => {
    if (JOINTS) { app.joints.stop(); await wait(50); atRest(); const m = app.joints.data.motions[id]; app.joints.hold([id], Math.abs(m.to) >= Math.abs(m.from) ? 1 : 0); }
    else {
      app.pickFromList(id); await wait(700); const bar = document.getElementById('motion-range'); if (!bar) return null;
      if (v.apartPending) v.cancelApartSoon(); if (v.apart?.on) v.setApart(false, 0); await wait(100); atRest();
      bar.value = '1'; bar.dispatchEvent(new Event('input')); }
    return true; };
  window.__through = () => {
    const list = [];
    for (const [n, s] of Object.entries(SIDES)) for (const [k, c] of spots(s)) { const more = (c - (rest[n].get(k) || 0)) * cm2, [a, o] = k.split('>').map(i => parts[i - 1][0]); if (more > 0.1 && a.startsWith('muscle.') && o.startsWith('muscle.')) list.push([a.slice(7), o.slice(7), n, +more.toFixed(1)]); }
    if (JOINTS) app.joints.stop(); return list.sort((x, y) => y[3] - x[3]); };
  if (!JOINTS) return [...v.parts.keys()].filter(k => k.startsWith('muscle.'));
  app.joints.load(); for (let i = 0; i < 300 && !app.joints.data; i++) await wait(100);
  const d = app.joints.data, ids = []; for (const j of Object.values(d.joints)) if ((j.moving || []).some(x => v.parts.get(x)?.mesh) && j.bones.some(x => v.parts.get(x)?.mesh && !v.parts.get(x).aux)) for (const m of j.motions || []) if (!['follow', 'posture'].includes(d.motions[m].kind)) ids.push(m); return ids;
}, JOINTS);
await noDraw(p);
let fails = 0, n = 0, sum = 0;
for (const id of share(only.length ? only : all)) {
  if (!await p.evaluate((id) => window.__go(id), id)) continue;
  await p.waitForTimeout(JOINTS ? 60 : 400); while (shapes > 0) { await p.waitForTimeout(100); if (!shapes) await p.waitForTimeout(400); }
  const r = await p.evaluate(() => window.__through());
  n++; for (const x of r) sum += x[3];
  const bad = r.filter(x => x[3] >= MOST); if (bad.length) fails++;
  if (r.length) console.log(`${bad.length ? 'FAIL ' : ''}${id}: ${r.slice(0, 4).map(([a, o, side, c]) => `${a} through ${o}, ${side}, ${c} cm2`).join('; ')}`);
}
console.log(`sum of ${n} motions: ${sum.toFixed(1)} cm2 of muscles showing through others, from six sides`);
console.log(`MOTION THROUGH: ${fails || errs || !n ? `FAIL (${fails} of ${n} motions${errs ? ', ' + errs + ' errors' : ''})` : `PASS (${n} motions)`}`);
await b.close(); process.exit(fails || errs || !n ? 1 : 0);

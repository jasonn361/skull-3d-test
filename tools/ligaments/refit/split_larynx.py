"""Split the larynx's ligaments off the spine's ligament build.
Run (from the repo root, after write_glb.mjs and check.py of REGION=vertebral_column):
     GT_NODE_MODULES=/tmp/gt/node_modules python3 -I tools/ligaments/refit/split_larynx.py
In:  models/vertebral_column_ligaments/{ligaments_*.glb, build_report.json} with all 57 parts (spine and larynx)
Out: the same files with the 38 parts of the spine, and those of models/larynx_ligaments with the 19 of the larynx
Why: the two layers come out of one build (tools/ligaments/larynx.py), and the larynx is a region layer of its own since
the split by textbook region (tools/regions/split_pack.py, which also split the texts; those are not touched here).
The parts of each layer are the ones its content names (content/<layer>/tree.json's parts, in models/<layer>/manifest.json)."""
import json, os, shutil, subprocess, sys, tempfile
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
SRC, LEVELS = 'vertebral_column_ligaments', ('full', 'medium', 'low')
M = lambda r, n: os.path.join(ROOT, 'models', r, n)
rep = json.load(open(M(SRC, 'build_report.json'), encoding='utf-8')); built = [p['id'] for p in rep['parts']]
ids = {r: [p['id'] for p in json.load(open(M(r, 'manifest.json'), encoding='utf-8'))['parts']] for r in (SRC, 'larynx_ligaments')}
lost = sorted(set(ids[SRC] + ids['larynx_ligaments']) - set(built))
if lost: sys.exit('the build lacks parts of the two layers: ' + str(lost))
new = [p for p in built if p not in set(ids[SRC] + ids['larynx_ligaments'])]; ids[SRC] += new   # (a new part belongs to the spine; a new one of the larynx goes into that layer's manifest first)
if new: print('new parts of the spine, now run tools/ligaments/build_region.py vertebral_column:', new)
tmp = tempfile.mkdtemp()
for lv in LEVELS: shutil.copy(M(SRC, f'ligaments_{lv}.glb'), tmp)
for r, keep in ids.items():
    json.dump(sorted(keep), open(os.path.join(tmp, 'ids.json'), 'w')); out = json.loads(json.dumps(rep)); out['parts'] = [p for p in out['parts'] if p['id'] in set(keep)]
    lo = [min(p['bbox']['min'][i] for p in out['parts']) for i in range(3)]; hi = [max(p['bbox']['max'][i] for p in out['parts']) for i in range(3)]
    for lv in LEVELS:
        name = f'ligaments_{lv}.glb'; run = subprocess.run(['node', os.path.join(ROOT, 'tools/regions/glb_subset.mjs'), os.path.join(tmp, name), M(r, name), os.path.join(tmp, 'ids.json')], capture_output=True, text=True)
        if run.returncode: sys.exit(run.stderr)
        info = json.loads(run.stdout.strip().splitlines()[-1]); out['levels'][lv].update(file=f'models/{r}/{name}', triangles=sum(p['triangles'][lv] for p in out['parts']), vertices=info['vertices'], bytes=info['bytes'])
        if 'bbox' in out['levels'][lv]: out['levels'][lv]['bbox'] = {'min': lo, 'max': hi}
    with open(M(r, 'build_report.json'), 'w', encoding='utf-8') as f: f.write(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
    print(r, len(keep), 'parts', {lv: out['levels'][lv]['triangles'] for lv in LEVELS})
shutil.rmtree(tmp)

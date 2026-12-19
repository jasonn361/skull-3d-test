"""Release check (person 2026-12-19: "the muscles are poorly modeled with stray lines everywhere"): every region
with its own detailed model (bones, muscles, ligaments, nerves, cartilage, later vessels) has baked inner lines
(models/<region>/baked_lines.json, flagged "baked_lines": true in index.html), baked for the parts it has now and
with the soft-tissue rule for soft parts. A region left unbaked draws stray strokes from its light models.
usage (repo root): python3 -I tools/baked_lines/check.py   -> "BAKED LINES: PASS|FAIL"; rerun bake.py to fix."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake
bad = []
html = open('index.html').read()
for rid, glb, man in bake.regions():
    f = f'models/{rid}/baked_lines.json'
    if not os.path.exists(f): bad.append(f'{rid}: no {f}'); continue
    if '"id":"%s","baked_lines":true' % rid not in html: bad.append(f'{rid}: not flagged "baked_lines" in index.html')
    d = json.load(open(f))
    want = {p['id'] for p in json.load(open(man))['parts']}
    have = {p['id'] for p in d['parts']}
    if want - have: bad.append(f'{rid}: {len(want - have)} parts not baked: ' + ', '.join(sorted(want - have)[:6]))
    soft = any(p.get('material') in bake.SOFT for p in json.load(open(man))['parts'])
    if soft and d.get('soft_rule') != list(bake.SOFT_RULE): bad.append(f'{rid}: soft parts not baked with the soft-tissue rule')
for b in bad: print(b)
print('BAKED LINES: ' + ('FAIL' if bad else 'PASS'))
sys.exit(1 if bad else 0)

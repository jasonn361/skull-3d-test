"""Detailed ethmoid, step 4: refresh models/manifest.json for the new skull files (level sizes, counts, boxes; the
ethmoid's triangle counts, box and centre). Run: python3 -I tools/ethmoid_model/manifest.py"""
import json, os, sys
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'baked_lines'))
from glbio import read_glb  # noqa
os.chdir(ROOT)
r6 = lambda a: [round(float(x), 6) for x in a]
m = json.load(open('models/manifest.json'))
e = next(p for p in m['parts'] if p['id'] == 'ethmoid_bone')
for lv, L in m['levels'].items():
    _, P = read_glb(L['file'])
    L['triangles'] = int(sum(len(p['indices']) // 3 for p in P.values())); L['vertices'] = int(sum(len(p['POSITION']) for p in P.values()))
    L['bytes'] = os.path.getsize(L['file'])
    allv = np.vstack([p['POSITION'] for p in P.values()]); L['bbox'] = {'min': r6(allv.min(0)), 'max': r6(allv.max(0))}
    e['triangles'][lv] = len(P['ethmoid_bone']['indices']) // 3
    if lv == 'full':
        v = P['ethmoid_bone']['POSITION']; e['bbox'] = {'min': r6(v.min(0)), 'max': r6(v.max(0))}; e['center'] = r6((v.min(0) + v.max(0)) / 2)
open('models/manifest.json', 'w').write(json.dumps(m, ensure_ascii=False, indent=1) + '\n')
print({lv: (L['triangles'], L['bytes']) for lv, L in m['levels'].items()}, e['triangles'])

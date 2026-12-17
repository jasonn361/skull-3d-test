"""The combined view "Chi dưới + khung chậu" (person, 2026-12-17: "like the trunk"): a region made of the pelvis and
the lower limb (js/joined.js joins their files in the page; the pelvis first, so the shared right hip bone, its
cards and landmarks are the pelvis view's, named "(phải)"). It stores only:
- content/leg_pelvis_view/tree.json: the pelvis region (both hip bones, sacrum, coccyx), then the leg's regions
  without "hip" (it holds only the hip bone, already in the pelvis region);
- models/leg_pelvis_view/leg_pelvis_view_ghost.glb (tools/leg_pelvis_view/build_ghost.mjs): the faint left leg;
- its registry entry in index.html (on the PC: content/registry.json + tools/make_registry_block.py).
Idempotent.   python3 tools/leg_pelvis_view/build.py
"""
import json, os, re
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
ID = 'leg_pelvis_view'


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


pel, leg = read('content/pelvis/tree.json'), read('content/lower_limb/tree.json')
tree = {'version': pel['version'], 'section': {'id': ID}, 'label': {'vi': 'Chi dưới + khung chậu', 'en': 'Lower limb + pelvis'},
        'nodes': pel['nodes'] + [n for n in leg['nodes'] if n.get('id') != 'hip']}
os.makedirs(os.path.join(ROOT, 'content', ID), exist_ok=True)
with open(os.path.join(ROOT, 'content', ID, 'tree.json'), 'w', encoding='utf-8') as f:
    json.dump(tree, f, ensure_ascii=False, indent=1)

# the combined view reads each member's typical-area patches (the leg's nutrient foramina): the pelvis has none, so
# an empty file stands there (no failed request on the page)
with open(os.path.join(ROOT, 'models/pelvis/typical_area_patches.json'), 'w', encoding='utf-8') as f:
    json.dump({'version': 1, 'section': 'pelvis', 'rings': 4, 'segs': 32,
               'about': 'none in the pelvis view; read by the combined view (tools/leg_pelvis_view/build.py)', 'marks': {}}, f, separators=(',', ':'))

ghost = os.path.join(ROOT, 'models', ID, ID + '_ghost.glb')
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
m = re.search(r'var REG = (\{.*?\}); // registry', s)
reg = json.loads(m.group(1))
legr = next(r for r in reg['regions'] if r['id'] == 'lower_limb')
entry = {"id": ID, "status": "ready", "label": tree['label'], "vi_draft": True, "group": "limbs",
         "members": ["pelvis", "lower_limb"], "tree": f"content/{ID}/tree.json", "layers": ["bone"],
         "ghost_model": {"file": f"models/{ID}/{ID}_ghost.glb", "triangles": 8304, "bytes": os.path.getsize(ghost)},
         "features": ["landmarks", "review"], "cases": ["landmarks", "relations", "review"],
         "view": {**legr['view'], "framingCases": ["hip_bone_r", "femur_r", "sacrum"]},
         "review": {"skip_kinds": list(legr['review']['skip_kinds']), "skip_ids": list(legr['review']['skip_ids'])}}
regions = [r for r in reg['regions'] if r['id'] != ID]
at = next(i for i, r in enumerate(regions) if r['id'] == 'lower_limb') + 1
reg['regions'] = regions[:at] + [entry] + regions[at:]
s = s[:m.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
open(p, 'w', encoding='utf-8').write(s)
print('tree nodes', [n['id'] for n in tree['nodes']], '| registry', [r['id'] for r in reg['regions']])

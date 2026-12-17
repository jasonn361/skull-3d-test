# Pelvis view: marks the pelvis "ready" in the registry block of index.html (tools/make_registry_block.py's output on
# the PC; there, put the same entry in content/registry.json and run that tool instead).
import json, os, re
ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
m = re.search(r'var REG = (\{.*?\}); // registry', s)
reg = json.loads(m.group(1))
leg = next(r for r in reg['regions'] if r['id'] == 'lower_limb')
entry = {"id": "pelvis", "status": "ready", "label": {"vi": "Khung chậu", "en": "Pelvis"}, "vi_draft": True, "group": "trunk", "map": "pelvis",
         "layers": ["bone"], "pack": "content/pelvis/pack.json", "read": ["tree", "tips", "cards", "facts", "questions"], "spread": True,
         "landmarks": True, "named_lines": True, "features": ["landmarks", "review"], "cases": ["landmarks", "relations", "review"],
         "view": {"focusFit": "sphere", "focusSphereFill": 0.6, "focusMinRadius": 0.04, "focusMinDistance": 0.24, "focusMaxDistance": 2.4,
                  "framingCases": ["hip_bone_r", "sacrum", "coccyx"]},
         "review": {"skip_kinds": ["mcq.attachment", "fill.attachment"], "skip_ids": [i for i in leg['review']['skip_ids'] if ':hip_bone.' in i]}}
reg['regions'] = [entry if r['id'] == 'pelvis' else r for r in reg['regions']]
s = s[:m.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
open(p, 'w', encoding='utf-8').write(s)
print('pelvis entry:', json.dumps(entry, ensure_ascii=False)[:200])

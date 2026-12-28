"""Which layer and region the tools/muscles steps build (2026-12-18: shared by every soft-tissue layer).

  LAYER=muscle|ligament|nerve|vessel|organ|cartilage   (default muscle)
  REGION=lower_limb|upper_limb|trunk|head_neck|...   (default lower_limb)

The part list comes from:
  lower_limb + muscle    tools/muscles/parts.py (the leg muscles, the first layer built)
  lower_limb + ligament  tools/ligaments/lig_parts.py
  anything else          tools/muscles/regions/<REGION>_<LAYER>.py

A region file defines PARTS = [(part id, [Z-Anatomy object names]), ...] (the node order in every GLB) and may define
  BONES   the bone models used as occluders when baking and for the checks, format strings with {level},
          e.g. ['models/upper_limb/upper_limb_{level}.glb'] (default: the region's own bone model); an entry may be
          (file, [part ids]): only these parts of that file (the heart's vessels lie on its chambers, not on the ribs)
  BUDGET, MIN   triangle budgets per level {'full','medium','low'} (default: the muscle budgets)
  SHEETS  part ids (without _r, _l) of wide thin sheets: their narrow rim does not count in the shading normals (bake.py)
  SOURCE  the manifest's source line (default: Z-Anatomy Startup.blend, the layer's collection)
  NO_SHADE  part ids that cast no contact shade on the other parts when baking (thin sacs wrapped round organs:
          the pleura, the pericardium); default none
  MEMBERS  {folder: [part ids]}: the parts are built together (each shades the others) and written into several member
          regions, a model and a build_report for each folder under models/ (the chest's organs, one member for each body
          system); default: all of them into models/<REGION>_<plural>
  FINE_NORMALS  True: the two lighter levels take the direction their surface is lit from the finest one (large smooth
          surfaces, such as the lungs and the pleura, where a folded sliver shows as a patch); default False

Output: models/<REGION>_<plural>/<plural>_{level}.glb (+ manifest, build_report; MEMBERS: a folder for each), material
name = LAYER.
Work folder (default): /tmp/<REGION>_<plural>_build (the leg muscles and ligaments keep their old folders).
`python3 tools/muscles/config.py` prints the settings as JSON (write_glb.mjs reads them that way)."""
import importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LAYER = os.environ.get('LAYER') or 'muscle'
REGION = os.environ.get('REGION') or 'lower_limb'
PLURAL = {'muscle': 'muscles', 'ligament': 'ligaments', 'nerve': 'nerves', 'vessel': 'vessels', 'organ': 'organs', 'cartilage': 'cartilages'}[LAYER]
DIR = f'{REGION}_{PLURAL}'
STEM = PLURAL
MAT = LAYER
COLLECTION = {'muscle': '4: Muscular system', 'ligament': '3: Joints', 'nerve': '7: Nervous system & Sense organs',
              'vessel': '5: Cardiovascular system', 'organ': 'organs',
              'cartilage': '3: Joints'}[LAYER]


def _load(path):
    spec = importlib.util.spec_from_file_location('_parts_' + os.path.basename(path)[:-3], path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


if (REGION, LAYER) == ('lower_limb', 'muscle'):
    _src = os.path.join(HERE, 'leg_muscle_parts.py')
elif (REGION, LAYER) == ('lower_limb', 'ligament'):
    _src = os.path.join(HERE, '..', 'ligaments', 'lig_parts.py')
else:
    _src = os.path.join(HERE, 'regions', f'{REGION}_{LAYER}.py')
_m = _load(_src)
PARTS = _m.PARTS
# (2026-12-22, the joint-surface cartilage: parts of the ligament layer that are a member region of their own) a
# region file may name its own output folder and file stem: DIR, STEM
DIR = getattr(_m, 'DIR', DIR)
STEM = getattr(_m, 'STEM', STEM)
BONES = getattr(_m, 'BONES', [f'models/{REGION}/{REGION}_{{level}}.glb'])
BUDGET = getattr(_m, 'BUDGET', {'full': 68000, 'medium': 34000, 'low': 13600})
MIN = getattr(_m, 'MIN', {'full': 420, 'medium': 260, 'low': 150})
if LAYER == 'ligament' and not hasattr(_m, 'BUDGET'):   # (thin, small parts: a smaller budget)
    BUDGET, MIN = {'full': 30000, 'medium': 15000, 'low': 6000}, {'full': 160, 'medium': 100, 'low': 60}
NO_SHADE = getattr(_m, 'NO_SHADE', [])
MEMBERS = getattr(_m, 'MEMBERS', None) or {DIR: [p for p, _ in PARTS]}


def bone_file(entry, level):
    """an entry of BONES as (path, the part ids wanted or None for all)"""
    path, ids = (entry, None) if isinstance(entry, str) else entry
    return path.format(level=level), ids


FINE_NORMALS = getattr(_m, 'FINE_NORMALS', False)
SHEETS = getattr(_m, 'SHEETS', ())
SOURCE = getattr(_m, 'SOURCE', f'Z-Anatomy Startup.blend, collection "{COLLECTION}" (CC BY-SA 4.0)')
WORK = {('lower_limb', 'muscle'): '/tmp/muscles_build', ('lower_limb', 'ligament'): '/tmp/ligaments_build'}.get(
    (REGION, LAYER), f'/tmp/{DIR}_build')

if __name__ == '__main__':
    json.dump({'layer': LAYER, 'region': REGION, 'dir': DIR, 'stem': STEM, 'mat': MAT, 'work': WORK, 'bones': BONES,
               'source': SOURCE, 'parts': [p for p, _ in PARTS], 'members': MEMBERS}, sys.stdout)

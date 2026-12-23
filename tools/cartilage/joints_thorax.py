"""The joint-surface (articular) cartilage of the ribcage: member region thorax_joint_cartilages, shown with the ligament
layer, listed in the joints' own groups of the ligament tree.

Which parts: the ribs' side of their joints with the vertebrae (the heads of all twelve ribs, the tubercles of the first
ten; book page 54: the last two have no tubercle), and the breastbone's costal notches 2 to 7 and clavicular notches
(book page 55). The vertebrae's side of the ribs' joints is the vertebral column's member, the clavicle's sternal end the
arm's.

What gets no sheet: the first costal notch, because the first rib's cartilage is one with the breastbone there (a
synchondrosis); the ribs' front ends, because the costal cartilage itself sits in them; the joints between the
manubrium, the body of the breastbone and the xiphoid process, because the model's bones touch each other there and
leave no room for one.

Where the source marks no joint surface: the clavicular notches of the manubrium, taken from the app's own landmark of
them (painted), and the manubrium's half of the left second costal notch, taken from its right side (mirrored)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surface_rules import comp, drop, face, mirrored, painted  # noqa: E402

MEMBER = 'thorax_joint_cartilages'
REGION = 'thorax'
T = [f'vertebra_t{i}' for i in range(1, 13)]
BONES = ['models/thorax/thorax_{level}.glb', ('models/vertebral_column/vertebral_column_{level}.glb', ['vertebra_c7'] + T),
         ('models/upper_limb/upper_limb_{level}.glb', ['clavicle_r'])]
BONE_MANIFESTS = ['models/thorax/manifest.json', 'models/vertebral_column/manifest.json', 'models/upper_limb/manifest.json']
SOFT = ['models/thorax_ligaments/ligaments_{level}.glb', 'models/vertebral_column_ligaments/ligaments_{level}.glb',
        'models/upper_limb_ligaments/ligaments_{level}.glb']
CONFORM = []
PAINTED = 'models/thorax/landmark_regions.json'
SOURCE = 'Z-Anatomy Startup.blend: the faces of each bone that carry its "Cartilage" material (CC BY-SA 4.0), and on the manubrium the app\'s own landmark of the clavicular notches; the shell on them is made by tools/cartilage/articular.py'

REACH = {'default': 0.012}

THICKNESS_SOURCES = {
    'ribs and vertebrae': 'no measurement found: the room the bones of the model leave, at most 1 mm',
    'costal notches': 'no measurement found: the room the costal cartilages of the model leave, at most 1 mm',
    'clavicular notches': '0.5 mm (0.5 +/- 0.1 mm on both sides of the sternoclavicular joint, by ultrasound; PMC8982694)',
}

# (the first costal notch, marked by the source on the right: the first rib's cartilage is one with the manubrium there, a
#  synchondrosis; Kenhub "Sternocostal joints", Gray's Anatomy "Sternocostal articulations", Wikipedia "Sternocostal joints")
EDITS = {'manubrium': [drop((-0.0249, 1.3853, 0.0464))]}
ADDED = {'manubrium': [painted('manubrium.clavicular_notch'), mirrored()]}

HEAD, TUBERCLE = (0.005, 0.026), (0.026, 0.045)       # how far out from the midline (m) the middle of a rib's facet lies
VERTEBRAE = ('vertebra_c7', *T, None)                 # (None: on the rough level a facet may look past its vertebra)

PARTS = []
for _s in 'rl':
    PARTS += [
        # (names: "sụn khớp" + the surface in the words of the app's own landmark; pattern names: draft)
        {'id': f'cart.heads_of_ribs_{_s}', 'group': 'lgg_costovertebral', 't': 1.0,
         'pieces': [comp(f'rib_{i}_{_s}', VERTEBRAE, out=HEAD) for i in range(1, 13)],
         'vi': 'sụn khớp đầu sườn', 'en': 'articular cartilage of the heads of the ribs'},
        {'id': f'cart.tubercles_of_ribs_{_s}', 'group': 'lgg_costotransverse', 't': 1.0,
         'pieces': [comp(f'rib_{i}_{_s}', VERTEBRAE, out=TUBERCLE) for i in range(1, 11)],
         'vi': 'sụn khớp củ sườn', 'en': 'articular cartilage of the tubercles of the ribs'},
        {'id': f'cart.costal_notches_{_s}', 'group': 'lgg_sternocostal', 't': 1.0,
         'pieces': [comp('manubrium', f'cartilage.costal_2_{_s}', half=_s)] +
                   [comp('sternum_body', f'cartilage.costal_{i}_{_s}', half=_s) for i in range(3, 7)] +
                   [face('sternum_body', (f'cartilage.costal_2_{_s}', f'cartilage.costal_7_{_s}'), half=_s, out=(0, 0.005))],
         'vi': 'sụn khớp khuyết sườn xương ức', 'en': 'articular cartilage of the costal notches of the sternum'},
        {'id': f'cart.clavicular_notch_{_s}', 'group': 'lgg_sternoclavicular', 't': 0.5,
         'pieces': [comp('manubrium', ('clavicle_r', f'cartilage.costal_1_{_s}', None), half=_s, out=(0.005, 1))],      # (the model has no left clavicle)
         'vi': 'sụn khớp khuyết đòn', 'en': 'articular cartilage of the clavicular notch'},
    ]

# joint surfaces of these bones that make no part (each with the reason)
SKIP = [
    ('the joints between the parts of the breastbone: the model\'s bones touch, no room for a sheet', [face(b, (), invert=True) for b in ('manubrium', 'sternum_body', 'xiphoid_process')]),
    ('the ribs\' front ends: the costal cartilage itself', [face(f'rib_{i}_{s}', (), invert=True) for s in 'rl' for i in range(1, 11)]),
    ('the vertebrae\'s side of the ribs\' joints is the vertebral column\'s member', [face(b, (), invert=True) for b in ['vertebra_c7'] + T]),
    ('the clavicle\'s sternal end is the arm\'s member', [face('clavicle_r', (), invert=True)]),
]

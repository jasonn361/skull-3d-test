"""The joint-surface (articular) cartilage of the skull: member region skull_joint_cartilages, shown with the ligament
layer, listed in the joints' own groups of the ligament tree.

The jaw joint (khớp thái dương - hàm dưới) as the VTT book lists it under "Mặt khớp" (2.2.2, book pages 26 and 27): the
surface of the temporal bone is the mandibular fossa with the articular tubercle in front of it, that of the mandible
is its condyle. The layer on both is fibrocartilage, not hyaline cartilage as in most joints.

The source marks the condyles and nothing on the temporal bones. There the joint surface is worked out from the model's
own capsule (MARKED): the book has it fixed along the border of the joint surface ("bám vào chu vi mặt khớp của xương
thái dương"). The tympanic part of the bone behind the fissure is no part of it (the book: the fossa belongs to the
squamous part).

The joint between the skull and the first vertebra (Terminologia Anatomica A03.1.08.001, among the joints of the skull):
the skull's side of it, the two occipital condyles. The atlas's side is the vertebral column's member."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surface_rules import alike, comp, face, graded, inside  # noqa: E402

MEMBER = 'skull_joint_cartilages'
REGION = 'skull'
BONES = ['models/skull_{level}.glb', ('models/vertebral_column/vertebral_column_{level}.glb', ['atlas'])]
BONE_MANIFESTS = ['models/manifest.json', 'models/vertebral_column/manifest.json']
SOFT = ['models/skull_ligaments/ligaments_{level}.glb', 'models/vertebral_column_ligaments/ligaments_{level}.glb']
CONFORM = ['lig.tmj_disc_r', 'lig.tmj_disc_l']
PAINTED = 'models/skull/landmark_regions_full.json'
SOURCE = 'Z-Anatomy Startup.blend: the faces of the mandible and the occipital bone that carry its "Cartilage" material (CC BY-SA 4.0); on the temporal bones the surface inside the joint\'s capsule; the shell on them is made by tools/cartilage/articular.py'

REACH = {'default': 0.012}

THICKNESS_SOURCES = {
    'condyle': '0.48 mm above, 0.25 mm behind (Hansson et al. 1977, Acta Odontol Scand 35:77); 0.34-0.55 mm above, 0.33-0.44 mm in front, 0.23-0.32 mm behind (Flygare et al. 1993, Acta Odontol Scand 51:183)',
    'temporal bone': '0.07 mm in the roof of the fossa, 0.45 mm on the slope of the tubercle (Hansson et al. 1977); 0.14-0.20 mm in the fossa, 0.36-0.43 mm on the slope, 0.60-0.71 mm at the foot of the tubercle (Flygare et al. 1993)',
    'occipital condyle': 'no measurement found: 0.9 mm, as in the joints of the first two vertebrae (Yoganandan et al. 2003, Spine 28:2317, men)',
}

# from behind to the top of the condyle; from the roof of the fossa to the crest of the tubercle (right side; the left is its mirror image)
_BACK, _TOP = (-0.0422, 1.5737, 0.0019), (-0.0435, 1.5784, 0.0075)
_ROOF, _CREST = (-0.0480, 1.5812, 0.0055), (-0.0455, 1.5768, 0.0148)
_flip = lambda p: (-p[0], p[1], p[2])      # noqa: E731

MARKED = {f'temporal_bone_{s}': inside(f'lig.tmj_capsule_{s}', f'lig.tmj_disc_{s}', without=[f'temporal_bone.tympanic_part@temporal_bone_{s}'])
          for s in 'rl'}

# The source marks each occipital condyle 26 by 15 mm (355 mm2), far up its outer side. Measured on dry skulls it is 21.5 by
# 11.2 mm (Tsiouris et al. 2025, Diagnostics 15:1359: 61 studies, 5503 skulls) and 23 by 13 mm (Verma et al. 2016,
# J Craniovertebr Junction Spine 7:243), and it is of one size with the atlas's surface under it (12 joints of 6 bodies,
# PMC2647103), which here has 156 to 165 mm2, as measured (157 and 159 mm2, 50 bones: Motagi and Ranganath 2013,
# J Clin Diagn Res 7:2674).
EDITS = {'occipital_bone': [alike('atlas', (x, 1.5520, -0.0140), 0.0028) for x in (-0.0180, 0.0180)]}

# (names: "sụn khớp" + the surface in the words of the app's own landmarks: hố hàm dưới, củ khớp, chỏm xương hàm dưới; draft)
PARTS = []
for _s, _m in (('r', lambda p: p), ('l', _flip)):
    PARTS += [
        {'id': f'cart.mandibular_fossa_{_s}', 'group': 'lgg_temporomandibular', 't': 0.4,
         'pieces': [comp(f'temporal_bone_{_s}', ('mandible', None), t=graded(_m(_ROOF), 0.12, _m(_CREST), 0.62))],
         'vi': 'sụn khớp hố hàm dưới và củ khớp', 'en': 'articular cartilage of the mandibular fossa and articular tubercle'},
        {'id': f'cart.head_of_mandible_{_s}', 'group': 'lgg_temporomandibular', 't': 0.4,
         'pieces': [comp('mandible', f'temporal_bone_{_s}', t=graded(_m(_BACK), 0.26, _m(_TOP), 0.46))],
         'vi': 'sụn khớp chỏm xương hàm dưới', 'en': 'articular cartilage of the head of the mandible'},
        {'id': f'cart.occipital_condyle_{_s}', 'group': 'lgg_atlanto_occipital', 't': 0.9,
         'pieces': [comp('occipital_bone', 'atlas', half=_s)],
         'vi': 'sụn khớp lồi cầu chẩm', 'en': 'articular cartilage of the occipital condyle'},
    ]

# joint surfaces of these bones that belong to another member (with the reason)
SKIP = [('the atlas\'s joint surfaces are the vertebral column\'s member', [face('atlas', (), invert=True)])]

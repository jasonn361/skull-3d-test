"""The joint-surface (articular) cartilage of the pelvis: member region pelvis_joint_cartilages, shown with the ligament
layer, listed in the joints' own groups of the ligament tree (Khớp cùng chậu, Khớp mu). The VTT book names both joints
(book page 56) and lists no surfaces for them; the surfaces are the ones the source marks, in the words of the app's
own landmarks (diện nhĩ, mặt khớp mu). "sụn khớp ..." is a pattern name, so vi_draft."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from surface_rules import against, comp, drop  # noqa: E402

MEMBER = 'pelvis_joint_cartilages'
REGION = 'pelvis'
BONES = ['models/pelvis/pelvis_{level}.glb']
BONE_MANIFESTS = ['models/pelvis/manifest.json']
SOFT = ['models/pelvis_ligaments/ligaments_{level}.glb']
CONFORM = []
FITTED = ['lig.interpubic_disc', 'lig.superior_pubic', 'lig.inferior_pubic']     # shaped on the finished sheets (tools/ligaments): they hold nothing down
SOURCE = 'Z-Anatomy Startup.blend: the faces of each bone that carry its "Cartilage" material (CC BY-SA 4.0); the shell on them is made by tools/cartilage/articular.py'

REACH = {'default': 0.025}

# The pubic symphysis (2026-12-22): the source's mark lies partly on the front of the pubic bone's body and leaves the
# lower half of the inner face bare (20 x 12 mm, its long axis 25 degrees off the upright). The living surface is the
# inner face: an elongated oval, slightly convex, that runs down and back in the midline plane (Becker et al. 2010,
# J Anat 217:475, a review; Elsevier's anatomy pages; Radiopaedia, pubis), 30 to 35 mm long and 10 to 12 mm wide (Testut and
# Latarjet, in that review). On this model the bone that faces the other hip bone from no more than 10 mm away is just
# that: 33 x 11.5 mm, 43 degrees off the upright. The joint space is 5 mm wide in its middle and 12 mm at its front edge in
# men (CT of 542 people, Alicioglu et al. 2008, in that review). The disc and the two pubic ligaments of the app were shaped
# on these sheets afterwards (the source has them as far forward as its mark).
MARK = {'hip_bone_r': (-0.0095, 0.8465, 0.0480), 'hip_bone_l': (0.0095, 0.8465, 0.0480)}
EDITS = {b: [drop(at)] for b, at in MARK.items()}
ADDED = {'hip_bone_r': [against('hip_bone_l', 0.010)], 'hip_bone_l': [against('hip_bone_r', 0.010)]}
# (the landmark of this surface and the joint painted on it are painted from the finished sheet: joint_areas.py, repaint.py)

THICKNESS_SOURCES = {
    'sacroiliac': 'mean 1.81 mm on the sacrum, 0.80 mm on the hip bone (McLauchlan & Gardner 2002, Rheumatology 41:375); up to 4 mm and 1 to 2 mm (Kampen & Tillmann 1998, Anat Embryol 198:505)',
    'pubic symphysis': '1 to 3 mm in most descriptions, 0.2 to 0.4 mm in one of adults (Becker et al. 2010, J Anat 217:475, a review): 1 mm asked',
}

PARTS = []
for _s, _o in (('r', 'l'), ('l', 'r')):
    PARTS += [
        {'id': f'cart.auricular_surface_of_sacrum_{_s}', 'group': 'lgg_sacroiliac', 't': 1.8, 'pieces': [comp('sacrum', f'hip_bone_{_s}')],
         'vi': 'sụn khớp diện nhĩ xương cùng', 'en': 'articular cartilage of the auricular surface of the sacrum'},
        {'id': f'cart.auricular_surface_of_hip_bone_{_s}', 'group': 'lgg_sacroiliac', 't': 0.8, 'pieces': [comp(f'hip_bone_{_s}', 'sacrum')],
         'vi': 'sụn khớp diện nhĩ xương chậu', 'en': 'articular cartilage of the auricular surface of the hip bone'},
        {'id': f'cart.symphysial_surface_{_s}', 'group': 'lgg_pubic_symphysis', 't': 1.0, 'pieces': [comp(f'hip_bone_{_s}', f'hip_bone_{_o}')],
         'vi': 'sụn mặt khớp mu', 'en': 'cartilage of the symphysial surface'},
    ]

# joint surfaces of these bones that belong to another member (each with the reason)
SKIP = [
    ('the acetabulum is the leg\'s', [comp(f'hip_bone_{s}', None) for s in 'rl']),
    ('the joints between the sacrum and the last lumbar vertebra, and between the sacrum and the coccyx, are the vertebral column\'s', [comp('sacrum', None), comp('sacrum', 'coccyx')]),
]

"""What is said about the joint-surface (articular) cartilage of the vertebral column (member region
vertebral_column_joint_cartilages): the joints of the first two vertebrae, the zygapophysial joints and the vertebrae's
side of the ribs' joints. The shapes, the Vietnamese and English names and the joint groups are in
joints_vertebral_column.py (the rules tools/cartilage/articular.py builds from); this file adds the cards, as
data_joints_lower_limb.py does for the leg (where the person's choice, the colour, the names and the rule for landmarks
are explained; the same here). Listed inside the joints' own groups of the ligament trees, before their ligaments: those
of the vertebrae in the spine's tree, those of the ribs' joints in the ribcage's (Terminologia Anatomica has them among
the joints of the thorax, and the VTT book names "khớp giữa xương sườn với ... đốt sống" beside the joints between the
vertebrae, page 56). The lateral atlanto-axial joint has no ligament of its own in the app, so its group is made here,
with the name the app's joint mark has (joint.atlanto_axial_lateral; Terminologia Anatomica A03.2.05.001).

Every fact: two sources or more that say it (the pages were read on 2026-12-22; what each one says is noted beside the
source list below).

What the cards leave out on purpose: the kind of cartilage on the facets for the ribs. Physiopedia and Radiopaedia call
the one on a rib's tubercle hyaline in the same words, so one of them has it from the other, and neither they nor the
other pages say it of the vertebrae."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import joints_vertebral_column as J  # noqa: E402
from data_joints_lower_limb import PART, CLASSES, CARD_TYPE, ENTITY_LAYER, INDEX_LAYER, REL_TYPE, covers, does  # noqa: E402,F401

MEMBER = J.MEMBER
MODEL_STEM = 'cartilages'                 # models/vertebral_column_joint_cartilages/cartilages_{level}.glb
BASE = 'vertebral_column'
LAYER_OF = ['vertebral_column']
REG_LAYER = 'ligament'                    # registry "layers": shown with the ligament layer
AFTER = 'vertebral_column_ligaments'      # registry place: the tree join needs the ligaments' trees before this one
TREE_LAYER = 'ligament'
TREE_JOIN = True                          # js/joined.js: listed inside the ligament members' joint groups
LABEL = {'vi': 'Sụn khớp cột sống', 'en': 'Joint cartilage of the vertebral column'}
TEXTBOOK = ('VTT chương 3, 3.2.2 Khớp của thân (trang 56): khớp giữa các mỏm khớp là khớp động; khớp giữa xương sườn với '
            'đốt sống được gọi tên ở cùng mục; khớp đội – chẩm và các khớp đội – trục theo Terminologia Anatomica')
SHELLS = True                             # models/<member>/shells.json (articular.py): the bone each run of points lies on
NO_LANDMARKS = 'no textbook names a part of a joint cartilage; the surfaces under it are the bones\' own landmarks'

# ---- sources (id, title, publisher, url, language, licence); the others are in content/sources.json already
_CITE = 'All rights reserved; read and cited, not copied'
SOURCES = [
    ('tma-synovial-joint', 'Synovial Joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/the-basics/joints-basic/synovial-joint/', 'en', _CITE),
    ('kh-atlantoaxial-joint', 'Atlantoaxial joint (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/atlantoaxial-joint', 'en', _CITE),
    ('kh-atlanto-occipital-joint', 'Atlantooccipital joint (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/atlanto-occipital-joint', 'en', _CITE),
    ('wp-atlanto-axial-joint', 'Atlanto-axial joint (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Atlanto-axial_joint', 'en', 'CC BY-SA 4.0; read and cite'),
    ('wp-atlanto-occipital-joint', 'Atlanto-occipital joint (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Atlanto-occipital_joint', 'en', 'CC BY-SA 4.0; read and cite'),
    ('els-median-atlantoaxial', 'Median atlantoaxial joint (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/median-atlantoaxial-joint/20308', 'en', _CITE),
    ('els-lateral-atlantoaxial', 'Lateral atlantoaxial joint (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/lateral-atlantoaxial-joint/17421', 'en', _CITE),
    ('els-atlantooccipital', 'Atlantooccipital joint (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/atlantooccipital-joint/17719', 'en', _CITE),
    ('anatomyapp-atlanto-axial', 'Atlanto-axial joint (anatomy.app encyclopedia)', 'anatomy.app', 'https://anatomy.app/encyclopedia/atlanto-axial-joint', 'en', _CITE),
    ('anatomyapp-atlanto-occipital', 'Atlanto-occipital joint (anatomy.app encyclopedia)', 'anatomy.app', 'https://anatomy.app/encyclopedia/atlanto-occipital-joint', 'en', _CITE),
    ('anatomyapp-facet-joints', 'Facet joints (anatomy.app encyclopedia)', 'anatomy.app', 'https://anatomy.app/encyclopedia/facet-joints', 'en', _CITE),
    ('physiopedia-costovertebral-joints', 'Costovertebral Joints (Physiopedia)', 'physiopedia', 'https://www.physio-pedia.com/Costovertebral_Joints', 'en', 'read and cite only'),
]
TYH_G = 'tyh-dai-cuong-khop'              # joint cartilage makes the surface smooth, so that it glides easily
TMA_SYN = 'tma-synovial-joint'            # "minimising friction upon joint movement, absorbing shock"
KH_AA = 'kh-atlantoaxial-joint'           # the dens's anterior facet with the anterior arch, its posterior one with the transverse ligament; the
#                                           inferior surface of the atlas's lateral mass with the superior one of the axis; "All the articulating
#                                           surfaces of the median atlantoaxial joint are covered with hyaline cartilage"; the lateral masses glide
#                                           in opposite directions as the head turns
WP_AA = 'wp-atlanto-axial-joint'          # "one between the posterior surface of the anterior arch of atlas and the front of the odontoid process",
#                                           "between the anterior surface of the ligament and the back of the odontoid process"; a pivot joint
ELS_M = 'els-median-atlantoaxial'         # the dens in front with the anterior arch, behind with the transverse ligament
ELS_L = 'els-lateral-atlantoaxial'        # the lateral masses of the atlas and the superior facets of the axis; a gliding movement
AP_AA = 'anatomyapp-atlanto-axial'        # "the articulating surfaces of the atlanto-axial joints are covered by hyaline cartilage"
KH_AO = 'kh-atlanto-occipital-joint'      # the occipital condyles and the superior facets of the atlas; "lined with hyaline cartilage"; nodding
WP_AO = 'wp-atlanto-occipital-joint'      # "the ordinary forward and backward nodding of the head"
ELS_AO = 'els-atlantooccipital'           # the occipital condyles and the "superior articular surfaces of the lateral masses of the atlas"
AP_AO = 'anatomyapp-atlanto-occipital'    # lined by "hyaline cartilage"; bends the head backward and forward
KH_Z = 'kh-zygapophyseal-joints'          # from the axis to the first sacral vertebra; the facets "are covered in hyaline cartilage"
AP_Z = 'anatomyapp-facet-joints'          # the first pair at C2/C3, the last between L5 and the sacrum; "lined by hyaline cartilage"
TMA_VC = 'tma-vertebral-column'           # the articular facets with the vertebra above and below; "some gliding motions between the vertebrae"
KH_CV = 'kh-costovertebral-joints'        # the rib's head with the superior facet of its own vertebra and the inferior one of the vertebra
#                                           above; the tubercle with the transverse costal facet, ribs 1 to 10 only
GRAY = 'gray-costovertebral'              # the same; "slight gliding" at both joints
PP_CV = 'physiopedia-costovertebral-joints'   # the same; a small gliding and turning of the rib's head as the ribs rise in breathing
TMA_T = 'tma-thoracic-spine'              # the superior, inferior and transverse costal facets

HYALINE = ('hyaline', 'composition', 'extra', 'Đây là sụn trong.', 'It is hyaline cartilage.')

CARDS = {
    # ---------------------------------------------------------------- the first two vertebrae
    'cart.dens': {
        'facts': [
            covers('diện khớp trước của răng đốt trục, nơi răng tiếp khớp với cung trước đốt đội, và diện khớp sau, nơi dây chằng ngang đốt đội áp vào.',
                   'the anterior articular facet of the dens, where it articulates with the anterior arch of the atlas, and the posterior articular facet, against which the transverse ligament of the atlas lies.',
                   [KH_AA, WP_AA, ELS_M]),
            does('làm răng đốt trục trơn nhẵn, giảm ma sát khi đốt đội và đầu xoay quanh răng.',
                 'keeps the dens smooth and reduces friction as the atlas and the head rotate around it.', [TYH_G, TMA_SYN, KH_AA, WP_AA]),
            (*HYALINE, [KH_AA, AP_AA])],
    },
    'cart.facet_for_dens': {
        'facts': [
            covers('hố răng ở mặt sau cung trước đốt đội, nơi răng đốt trục tiếp khớp.',
                   'the facet on the posterior surface of the anterior arch of the atlas, with which the dens of the axis articulates.', [KH_AA, WP_AA, ELS_M]),
            does('làm hố răng trơn nhẵn, giảm ma sát khi đốt đội và đầu xoay quanh răng đốt trục.',
                 'keeps the facet smooth and reduces friction as the atlas and the head rotate around the dens.', [TYH_G, TMA_SYN, KH_AA, WP_AA]),
            (*HYALINE, [KH_AA, AP_AA])],
        'also': ['f.atlas.facet_for_dens.pivot'],
    },
    'cart.superior_articular_surface_of_atlas': {
        'facts': [
            covers('hố khớp trên của khối bên đốt đội, nơi lồi cầu chẩm tiếp khớp.',
                   'the superior articular surface on the lateral mass of the atlas, with which the occipital condyle articulates.', [KH_AO, ELS_AO, 'wp-atlas']),
            does('làm hố khớp trên trơn nhẵn, giảm ma sát khi đầu gật ra trước và ngửa ra sau.',
                 'keeps the socket smooth and reduces friction as the head nods forwards and backwards.', [TYH_G, TMA_SYN, KH_AO, WP_AO]),
            (*HYALINE, [KH_AO, AP_AO])],
    },
    'cart.lateral_atlanto_axial': {
        'facts': [
            covers('mặt khớp dưới của đốt đội và diện khớp trên của đốt trục.',
                   'the inferior articular surface of the atlas and the superior articular facet of the axis.', [KH_AA, ELS_L]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi hai khối bên đốt đội trượt trên đốt trục lúc đầu xoay.',
                 'keeps the surfaces smooth and reduces friction as the lateral masses of the atlas glide on the axis when the head rotates.',
                 [TYH_G, TMA_SYN, KH_AA, ELS_L]),
            (*HYALINE, [KH_AA, AP_AA])],
    },
    # ---------------------------------------------------------------- between the articular processes
    'cart.zygapophysial': {
        'facts': [
            covers('diện khớp của các mỏm khớp trên và dưới, từ đốt trục xuống đến xương cùng.',
                   'the facets of the superior and inferior articular processes, from the axis down to the sacrum.', [KH_Z, AP_Z]),
            does('làm các diện khớp trơn nhẵn, giảm ma sát khi các đốt sống trượt lên nhau.',
                 'keeps the facets smooth and reduces friction as the vertebrae glide on each other.', [TYH_G, TMA_SYN, TMA_VC]),
            (*HYALINE, [KH_Z, AP_Z])],
        'also': ['f.vertebra_l3.inferior_articular_facet.facet_joint'],
        'rel': ['axis.inferior_articular_process', 'vertebra_c4.superior_articular_process', 'vertebra_c4.inferior_articular_process',
                'vertebra_t8.superior_articular_process', 'vertebra_t8.inferior_articular_process',
                'vertebra_l3.superior_articular_process', 'vertebra_l3.inferior_articular_process', 'sacrum.superior_articular_process'],
    },
    # ---------------------------------------------------------------- the vertebrae's side of the ribs' joints
    'cart.costal_facets': {
        'facts': [
            covers('các hố sườn ở hai bên thân đốt sống ngực, nơi đầu các xương sườn tiếp khớp.',
                   'the costal facets on the sides of the thoracic vertebral bodies, with which the heads of the ribs articulate.', [KH_CV, GRAY, TMA_T]),
            does('làm các hố sườn trơn nhẵn, giảm ma sát khi đầu xương sườn trượt nhẹ lúc thở.',
                 'keeps the facets smooth and reduces friction as the heads of the ribs glide slightly during breathing.', [TYH_G, TMA_SYN, GRAY, PP_CV])],
        'also': ['f.vertebra_t8.superior_costal_facet.identity', 'f.vertebra_t8.inferior_costal_facet.identity'],
        'rel': ['vertebra_t8.superior_costal_facet', 'vertebra_t8.inferior_costal_facet'],
    },
    'cart.transverse_costal_facets': {
        'facts': [
            covers('hố sườn ngang ở mỏm ngang các đốt sống ngực, nơi củ sườn tiếp khớp.',
                   'the transverse costal facets on the transverse processes of the thoracic vertebrae, with which the tubercles of the ribs articulate.', [KH_CV, GRAY, TMA_T]),
            does('làm hố sườn ngang trơn nhẵn, giảm ma sát khi củ sườn trượt nhẹ lúc thở.',
                 'keeps the facets smooth and reduces friction as the tubercles of the ribs glide slightly during breathing.', [TYH_G, TMA_SYN, GRAY, PP_CV])],
        'also': ['f.vertebra_t8.transverse_costal_facet.t1_t10'],
        'rel': ['vertebra_t8.transverse_costal_facet'],
    },
}

# ---- the joint group that no ligament of the app has made yet
GROUP = {'id': 'lgg.atlanto_axial_lateral', 'vi': 'Khớp đội – trục bên', 'en': 'Lateral atlanto-axial joint',
         'la': 'articulatio atlantoaxialis lateralis', 'draft': True, 'facts': []}
_NEW = {'kind': 'group', 'id': 'lgg_atlanto_axial_lateral', 'label': {'vi': GROUP['vi'], 'en': GROUP['en']}, 'card': GROUP['id']}

# ---- the parts: names and joint group from the model's rules, the bones (or their named surfaces) each lies on
_trees = [json.load(open(os.path.join(ROOT, 'content', m, 'tree.json'), encoding='utf-8')) for m in ('vertebral_column_ligaments', 'thorax_ligaments')]
_heads = [(h, [g for l in h['children'] for g in l['children'] if isinstance(g, dict) and g.get('kind') == 'group'])
          for t in _trees for h in t['nodes']]
for _h, _gs in _heads:                    # (Terminologia Anatomica's order: after the median joint)
    if any(g['id'] == 'lgg_atlanto_axial_median' for g in _gs):
        _gs.insert(1 + next(i for i, g in enumerate(_gs) if g['id'] == 'lgg_atlanto_axial_median'), _NEW)
_bare = lambda b: b[:-2] if b[-2:] in ('_r', '_l') else b      # noqa: E731

PARTS, HOME, _by_group = {}, {GROUP['id']: 'vertebrae'}, {}
for _p in J.PARTS:
    _cid = _bare(_p['id'])
    if _cid in PARTS:
        continue
    _c = CARDS[_cid]
    PARTS[_cid] = {'vi': _p['vi'], 'en': _p['en'], 'la': None, 'draft': True, 'alt_vi': _c.get('alt_vi', []),
                   'facts': _c['facts'], 'bone_facts': _c.get('also', []),
                   'rel': [(b, 'o') for b in _c.get('rel') or dict.fromkeys(_bare(s['bone']) for s in _p['pieces'])]}
    HOME[_cid] = 'vertebrae'
    _by_group.setdefault(_p['group'], []).append(_cid)
assert set(CARDS) == set(PARTS), sorted(set(CARDS) ^ set(PARTS))

# the Parts panel: the ligament trees' own headings and joint groups, holding only these parts (js/joined.js puts them in
# front of the joint's ligaments where the page shows those too)
TREE = []
for _h, _all in _heads:
    _gs = [{'id': g['id'], 'label': g['label'], **({'card': g['card']} if g is _NEW else {}), 'children': _by_group[g['id']]} for g in _all if g['id'] in _by_group]
    if _gs:
        TREE.append({'id': _h['id'], 'label': _h['label'], 'groups': _gs})

TIPS = {}
TIPS_SEARCHED = [TMA_SYN, KH_AA, WP_AA, KH_AO, WP_AO, KH_Z, AP_Z, TMA_VC, KH_CV, GRAY, PP_CV, TYH_G]

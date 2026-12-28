"""What is said about the joint-surface (articular) cartilage of the pelvis (member region pelvis_joint_cartilages): the
sacroiliac joints and the pubic symphysis. The shapes, the Vietnamese and English names and the joint groups are in
joints_pelvis.py (the rules tools/cartilage/articular.py builds from); this file adds the cards, as
data_joints_lower_limb.py does for the leg (where the person's choice, the colour, the names and the rule for landmarks
are explained; the same here). Listed inside the joints' own groups of the pelvis's ligament tree, before their
ligaments. The VTT book names both joints (page 56) and describes neither's surfaces.

Every fact: two sources or more that say it (the pages were read on 2026-12-22; what each one says is noted beside the
source list below).

What the cards leave out on purpose: the kind of cartilage on the hip bone's side of the sacroiliac joint, because the
sources disagree: Wikipedia and Kenhub call it fibrocartilage, TeachMeAnatomy has hyaline cartilage on both sides and
Kampen & Tillmann (1998) found hyaline cartilage there in adults. On the sacrum all of them say hyaline."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import joints_pelvis as J  # noqa: E402
from data_joints_lower_limb import PART, CLASSES, CARD_TYPE, ENTITY_LAYER, INDEX_LAYER, REL_TYPE, covers, does  # noqa: E402,F401

MEMBER = J.MEMBER
MODEL_STEM = 'cartilages'                 # models/pelvis_joint_cartilages/cartilages_{level}.glb
BASE = 'pelvis'
LAYER_OF = ['pelvis']
REG_LAYER = 'ligament'                    # registry "layers": shown with the ligament layer
AFTER = 'pelvis_ligaments'                # registry place: the tree join needs the ligaments' tree before this one
TREE_LAYER = 'ligament'
TREE_JOIN = True                          # js/joined.js: listed inside the ligament member's joint groups
LABEL = {'vi': 'Sụn khớp khung chậu', 'en': 'Joint cartilage of the pelvis'}
TEXTBOOK = ('VTT chương 3, 3.2.2 Khớp của thân (trang 56) gọi tên khớp mu và khớp cùng chậu; trong mỗi khớp, mặt khớp '
            'đứng trước phương tiện nối khớp như ở các khớp khác')
SHELLS = True                             # models/<member>/shells.json (articular.py): the bone each run of points lies on
NO_LANDMARKS = 'no textbook names a part of a joint cartilage; the surfaces under it are the bones\' own landmarks'

# ---- sources (id, title, publisher, url, language, licence); the others are in content/sources.json already
SOURCES = [
    ('tma-synovial-joint', 'Synovial Joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/the-basics/joints-basic/synovial-joint/', 'en', 'All rights reserved; read and cited, not copied'),
    ('mclauchlan-2002-sacroiliac', 'McLauchlan GJ, Gardner DL. Sacral and iliac articular cartilage thickness and cellularity: relationship to subchondral bone end-plate thickness and cancellous bone density. Rheumatology 2002;41(4):375-380', 'rheumatology', 'https://bvbvf1.bib-bvb.de/vufind/PrimoRecord/cdi_proquest_miscellaneous_71625274', 'en', 'publisher copyright; abstract read and cited'),
    ('kampen-1998-sacroiliac', 'Kampen WU, Tillmann B. Age-related changes in the articular cartilage of human sacroiliac joint. Anat Embryol 1998;198:505-513', 'anatomy and embryology', 'https://link.springer.com/article/10.1007/s004290050200', 'en', 'publisher copyright; abstract read and cited'),
    ('becker-2010-pubic-symphysis', 'Becker I, Woodley SJ, Stringer MD. The adult human pubic symphysis: a systematic review. J Anat 2010;217(5):475-487', 'journal of anatomy', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC3035856/', 'en', 'publisher copyright; read and cite'),
]
TYH_G = 'tyh-dai-cuong-khop'              # joint cartilage makes the surface smooth, so that it glides easily
TMA_SYN = 'tma-synovial-joint'            # "minimising friction upon joint movement, absorbing shock"
TMA_SI = 'tma-sacroiliac-joint'           # the ilium and the sacrum; surfaces "lined with hyaline cartilage"; small gliding and rotational movements
WP_SI = 'wp-sacroiliac-joint'             # the surfaces of the sacrum and the ilium, C- or L-shaped; hyaline cartilage on the sacral side
KH_SI = 'kh-sacroiliac-joint'             # the auricular surfaces of the ilium and the sacrum; the sacrum's covered with hyaline cartilage; "slight
#                                           gliding and rotatory movements"
MCL = 'mclauchlan-2002-sacroiliac'        # "Sacral articular cartilage was thicker than iliac (1.81 vs 0.80 mm"
KAM = 'kampen-1998-sacroiliac'            # sacral: hyaline, up to 4 mm in the adult; iliac: 1 to 2 mm at most
WP_PS = 'wp-pubic-symphysis'              # "The ends of both pubic bones are covered by a thin layer of hyaline cartilage attached to the fibrocartilage"
BEC = 'becker-2010-pubic-symphysis'       # each oval, slightly convex surface is covered by a thin layer of hyaline cartilage, 1 to 3 mm in most
#                                           descriptions; the interpubic disc lies between the two layers

THICKER = ('thicker_sacrum', 'shape', 'extra',
           'Ở khớp cùng chậu, lớp sụn trên xương cùng dày hơn lớp sụn trên xương chậu.',
           'At the sacroiliac joint the cartilage on the sacrum is thicker than that on the hip bone.', [MCL, KAM])
SMOOTH_SI = does('làm mặt khớp trơn nhẵn, giảm ma sát trong những cử động trượt và xoay rất nhỏ của khớp cùng chậu.',
                 'keeps the surface smooth and reduces friction during the very slight gliding and rotatory movements of the sacroiliac joint.',
                 [TYH_G, TMA_SYN, TMA_SI, KH_SI])

CARDS = {
    'cart.auricular_surface_of_sacrum': {
        'facts': [
            covers('diện nhĩ xương cùng, nơi xương cùng tiếp khớp với xương chậu.',
                   'the auricular surface of the sacrum, where it articulates with the hip bone.', [KH_SI, TMA_SI, WP_SI]),
            SMOOTH_SI,
            ('hyaline', 'composition', 'extra', 'Đây là sụn trong.', 'It is hyaline cartilage.', [KH_SI, TMA_SI, WP_SI, KAM]),
            THICKER],
    },
    'cart.auricular_surface_of_hip_bone': {
        'facts': [
            covers('diện nhĩ xương chậu, nơi xương chậu tiếp khớp với xương cùng.',
                   'the auricular surface of the hip bone, where it articulates with the sacrum.', [KH_SI, TMA_SI, WP_SI]),
            SMOOTH_SI, THICKER],
    },
    'cart.symphysial_surface': {
        'facts': [
            covers('mặt khớp mu của xương mu; đĩa gian mu nằm giữa hai lớp sụn của hai bên.',
                   'the symphysial surface of the pubic bone; the interpubic disc lies between the layers of the two sides.', [WP_PS, BEC]),
            does('gắn đĩa gian mu vào xương mu.', 'attaches the interpubic disc to the pubic bone.', [WP_PS, BEC]),
            ('hyaline', 'composition', 'extra', 'Đây là một lớp sụn trong mỏng.', 'It is a thin layer of hyaline cartilage.', [WP_PS, BEC])],
    },
}

# ---- the parts: names and joint group from the model's rules, the bones each lies on
_tree = json.load(open(os.path.join(ROOT, 'content', AFTER, 'tree.json'), encoding='utf-8'))
_groups = {_g['id']: (_h, _g) for _h in _tree['nodes'] for _l in _h['children'] for _g in _l['children']
           if isinstance(_g, dict) and _g.get('kind') == 'group'}
_home = {'lg_pelvis': 'pelvis'}
_bare = lambda b: b[:-2] if b[-2:] in ('_r', '_l') else b      # noqa: E731

PARTS, HOME, _by_group = {}, {}, {}
for _p in J.PARTS:
    _cid = _bare(_p['id'])
    if _cid in PARTS:
        continue
    _c = CARDS[_cid]
    PARTS[_cid] = {'vi': _p['vi'], 'en': _p['en'], 'la': None, 'draft': True, 'alt_vi': _c.get('alt_vi', []),
                   'facts': _c['facts'], 'bone_facts': _c.get('also', []),
                   'rel': [(b, 'o') for b in dict.fromkeys(_bare(s['bone']) for s in _p['pieces'])]}
    HOME[_cid] = _home[_groups[_p['group']][0]['id']]
    _by_group.setdefault(_p['group'], []).append(_cid)
assert set(CARDS) == set(PARTS), sorted(set(CARDS) ^ set(PARTS))

# the Parts panel: the ligament tree's own heading and joint groups, holding only these parts (js/joined.js puts them in
# front of the joint's ligaments)
TREE = []
for _h in _tree['nodes']:
    _gs = [{'id': g['id'], 'label': g['label'], 'children': _by_group[g['id']]}
           for l in _h['children'] for g in l['children'] if isinstance(g, dict) and g.get('id') in _by_group]
    if _gs:
        TREE.append({'id': _h['id'], 'label': _h['label'], 'groups': _gs})

TIPS = {}
TIPS_SEARCHED = [TMA_SYN, TMA_SI, WP_SI, KH_SI, WP_PS, BEC, TYH_G]

# "name it" (tools/cartilage/questions.py): with three cards here, the fourth choice is the disc between the pubic bones
NAME_IT_WITH = ['lig.interpubic_disc']

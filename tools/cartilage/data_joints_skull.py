"""What is said about the joint-surface (articular) cartilage of the skull (member region skull_joint_cartilages): the
two surfaces of the jaw joint and the skull's side of the joint with the first vertebra. The shapes, the Vietnamese and English names and the joint group are in joints_skull.py
(the rules tools/cartilage/articular.py builds from); this file adds the cards, as data_joints_lower_limb.py does for
the leg (where the person's choice, the colour, the names and the rule for landmarks are explained; the same here).

Listed inside the joint's own group of the skull's ligament tree, before its capsule and ligaments: the VTT book
describes the joint as "Mặt khớp" first, then "Phương tiện nối khớp" (2.2.2 Khớp thái dương hàm, pages 26 and 27).
The joint with the first vertebra has the group name of the spine's ligament tree, here under the heading of the bone
the sheet lies on ("Sọ não").

Every fact: two sources or more that say it (the pages were read on 2026-12-22; what each one says is noted beside the
source list below)."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import joints_skull as J  # noqa: E402
from data_joints_lower_limb import PART, CLASSES, CARD_TYPE, ENTITY_LAYER, INDEX_LAYER, REL_TYPE, covers, does  # noqa: E402,F401
from data_joints_vertebral_column import SOURCES as _SPINE, KH_AO, WP_AO, ELS_AO, AP_AO, HYALINE  # noqa: E402

MEMBER = J.MEMBER
MODEL_STEM = 'cartilages'                 # models/skull_joint_cartilages/cartilages_{level}.glb
BASE = 'skull'
LAYER_OF = ['skull']
REG_LAYER = 'ligament'                    # registry "layers": shown with the ligament layer
AFTER = 'skull_ligaments'                 # registry place: the tree join needs the ligaments' tree before this one
TREE_LAYER = 'ligament'
TREE_JOIN = True                          # js/joined.js: listed inside the ligament member's joint group
LABEL = {'vi': 'Sụn khớp vùng đầu', 'en': 'Joint cartilage of the skull'}
TEXTBOOK = ('VTT chương 2 Đầu mặt cổ, 2.2.2 Khớp thái dương hàm (trang 26 và 27): "Mặt khớp" trước, rồi "Phương tiện '
            'nối khớp"; khớp đội – chẩm theo Terminologia Anatomica')
SHELLS = True                             # models/<member>/shells.json (articular.py): the bone each run of points lies on
NO_LANDMARKS = 'no textbook names a part of a joint cartilage; the surfaces under it are the bones\' own landmarks'

# ---- sources (id, title, publisher, url, language, licence); the others are in content/sources.json already
SOURCES = [
    ('tma-synovial-joint', 'Synovial Joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/the-basics/joints-basic/synovial-joint/', 'en', 'All rights reserved; read and cited, not copied'),
    ('hansson-1977-tmj-soft-tissue', 'Hansson T, Öberg T, Carlsson GE, Kopp S. Thickness of the soft tissue layers and the articular disk in the temporomandibular joint. Acta Odontol Scand 1977;35:77-83', 'acta odontologica scandinavica', 'https://medicaljournalssweden.se/actaodontologica/article/download/37662/42826/95386', 'en', 'publisher copyright; read and cite'),
    ('flygare-1993-tmj-cartilage', 'Flygare L, Klinge B, Rohlin M, Åkerman S, Lanke J. Calcified cartilage zone and its dimensional relationship to the articular cartilage in the human temporomandibular joint of elderly individuals. Acta Odontol Scand 1993;51:183-191', 'acta odontologica scandinavica', 'https://medicaljournalssweden.se/actaodontologica/article/download/39743/44933/97939', 'en', 'publisher copyright; read and cite'),
    ('pp-tmj-anatomy', 'Anatomy of the Temporomandibular Joint (Physiopedia)', 'physiopedia', 'https://www.physio-pedia.com/Anatomy_of_the_Temporomandibular_Joint', 'en', 'All rights reserved; read and cited, not copied'),
    *(s for s in _SPINE if s[0] in (KH_AO, WP_AO, ELS_AO, AP_AO)),
]
VTT = 'vtt-bai-giang-giai-phau-2026'      # "Mặt khớp xương thái dương: gồm có hố hàm ... củ khớp"; "Mặt khớp xương hàm dưới: là mỏm lồi
#                                           cầu"; "Động tác trượt: đĩa khớp trượt trên củ khớp và diện khớp của hố hàm dưới"
TMA = 'tma-temporomandibular-joint'       # the mandibular fossa and articular tubercle of the squamous temporal bone, and the head of the
#                                           mandible; "covered by fibrocartilage", not hyaline
KH = 'kh-the-temporomandibular-joint'     # the same surfaces; "lined with fibrocartilage"; gliding above the disc, rotation below it
PP = 'pp-tmj-anatomy'                     # "covered by fibrous cartilage", not the hyaline cartilage of most synovial joints
TYH_G = 'tyh-dai-cuong-khop'              # joint cartilage makes the surface smooth, so that it glides easily
TMA_SYN = 'tma-synovial-joint'            # "minimising friction upon joint movement, absorbing shock"
HAN = 'hansson-1977-tmj-soft-tissue'      # 0.48 mm above on the condyle and 0.25 mm behind; 0.07 mm in the roof of the fossa, 0.45 mm on the
#                                           slope of the tubercle
FLY = 'flygare-1993-tmj-cartilage'        # condyle 0.34 to 0.55 mm above, 0.23 to 0.32 mm behind; fossa 0.14 to 0.20 mm, slope 0.36 to 0.43 mm

FIBRO = ('fibrocartilage', 'composition', 'core',
         'Khác với phần lớn các khớp hoạt dịch, các mặt khớp ở đây được phủ bằng sụn sợi, không phải sụn trong.',
         'Unlike those of most synovial joints, the articular surfaces here are covered with fibrocartilage, not hyaline cartilage.',
         [TMA, KH, PP])

CARDS = {
    'cart.mandibular_fossa': {
        'facts': [
            covers('hố hàm dưới và củ khớp ở phía trước hố, là mặt khớp của xương thái dương.',
                   'the mandibular fossa and the articular tubercle in front of it, which together form the articular surface of the temporal bone.', [VTT, TMA, KH]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi đĩa khớp trượt trên đó lúc hàm dưới đưa ra trước.',
                 'keeps the surface smooth and reduces friction as the articular disc glides on it when the mandible is protruded.', [TYH_G, TMA_SYN, KH, VTT]),
            FIBRO,
            ('thin_roof', 'shape', 'extra',
             'Lớp sụn mỏng nhất ở vòm hố hàm dưới và dày hơn ở sườn dốc của củ khớp.',
             'The layer is thinnest in the roof of the fossa and thicker on the slope of the articular tubercle.', [HAN, FLY])],
    },
    'cart.head_of_mandible': {
        'facts': [
            covers('chỏm xương hàm dưới, phần lồi nằm dưới đĩa khớp.',
                   'the head of the mandible, the rounded end that lies under the articular disc.', [VTT, TMA, KH]),
            does('làm chỏm xương hàm dưới trơn nhẵn, giảm ma sát khi chỏm xoay dưới đĩa khớp lúc há và ngậm miệng.',
                 'keeps the head of the mandible smooth and reduces friction as it rotates under the disc when the mouth opens and closes.',
                 [TYH_G, TMA_SYN, KH]),
            FIBRO,
            ('thin_back', 'shape', 'extra',
             'Trên chỏm xương hàm dưới, lớp sụn ở phía trên dày hơn ở phía sau.',
             'On the head of the mandible the layer is thicker superiorly than posteriorly.', [HAN, FLY])],
    },
    'cart.occipital_condyle': {
        'facts': [
            covers('lồi cầu chẩm, nơi xương chẩm tiếp khớp với hố khớp trên của đốt đội.',
                   'the occipital condyle, where the occipital bone articulates with the superior articular surface of the atlas.', [KH_AO, ELS_AO, 'wp-atlas']),
            does('làm lồi cầu chẩm trơn nhẵn, giảm ma sát khi đầu gật ra trước và ngửa ra sau.',
                 'keeps the condyle smooth and reduces friction as the head nods forwards and backwards.', [TYH_G, TMA_SYN, KH_AO, WP_AO]),
            (*HYALINE, [KH_AO, AP_AO])],
    },
}

# ---- the parts: names and joint group from the model's rules, the bones each lies on
_tree = json.load(open(os.path.join(ROOT, 'content', AFTER, 'tree.json'), encoding='utf-8'))
# (the joint with the first vertebra: its group from the spine's ligament tree, under the occipital bone's own heading)
_ao = next(g for h in json.load(open(os.path.join(ROOT, 'content', 'vertebral_column_ligaments', 'tree.json'), encoding='utf-8'))['nodes']
           for l in h['children'] for g in l['children'] if isinstance(g, dict) and g['id'] == 'lgg_atlanto_occipital')
next(h for h in _tree['nodes'] if h['id'] == 'lg_neurocranium')['children'][0]['children'].append({'kind': 'group', 'id': _ao['id'], 'label': _ao['label']})
_groups = {_g['id']: (_h, _g) for _h in _tree['nodes'] for _l in _h['children'] for _g in _l['children']
           if isinstance(_g, dict) and _g.get('kind') == 'group'}
_home = {'lg_facial_skeleton': 'facial_skeleton', 'lg_neurocranium': 'neurocranium'}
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

# the Parts panel: the ligament tree's own heading and joint group, holding only these parts (js/joined.js puts them in
# front of the joint's capsule and ligaments)
TREE = []
for _h in _tree['nodes']:
    _gs = [{'id': g['id'], 'label': g['label'], 'children': _by_group[g['id']]}
           for l in _h['children'] for g in l['children'] if isinstance(g, dict) and g.get('id') in _by_group]
    if _gs:
        TREE.append({'id': _h['id'], 'label': _h['label'], 'groups': _gs})

TIPS = {}
TIPS_SEARCHED = [TMA_SYN, TMA, KH, PP, TYH_G, VTT, KH_AO, WP_AO]

# "name it" (tools/cartilage/questions.py): with three cards here, the other choices are the jaw joint's disc and capsule
NAME_IT_WITH = ['lig.tmj_disc', 'lig.tmj_capsule']

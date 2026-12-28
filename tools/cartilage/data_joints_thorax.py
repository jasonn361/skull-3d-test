"""What is said about the joint-surface (articular) cartilage of the ribcage (member region thorax_joint_cartilages): the
ribs' side of their joints with the vertebrae, the breastbone's costal notches and its clavicular notches. The shapes, the
Vietnamese and English names and the joint groups are in joints_thorax.py (the rules tools/cartilage/articular.py builds
from); this file adds the cards, as data_joints_lower_limb.py does for the leg (where the person's choice, the colour, the
names and the rule for landmarks are explained; the same here). Listed inside the joints' own groups of the ligament trees,
before their ligaments: the ribs' joints in the ribcage's tree, the sternoclavicular joint in the arm's ("Vai").

Every fact: two sources or more that say it (the pages were read on 2026-12-22; what each one says is noted beside the
source list below).

What the cards leave out on purpose: the kind of cartilage. On the ribs' tubercles Physiopedia and Radiopaedia call it
hyaline in the same words, so one of them has it from the other; that the sternocostal joints are lined with
fibrocartilage is said by Kenhub alone; for the sternoclavicular joint the sources disagree."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import joints_thorax as J  # noqa: E402
from data_joints_lower_limb import PART, CLASSES, CARD_TYPE, ENTITY_LAYER, INDEX_LAYER, REL_TYPE, covers, does  # noqa: E402,F401
from data_joints_vertebral_column import SOURCES, TYH_G, TMA_SYN, KH_CV, GRAY, PP_CV  # noqa: E402,F401

MEMBER = J.MEMBER
MODEL_STEM = 'cartilages'                 # models/thorax_joint_cartilages/cartilages_{level}.glb
BASE = 'thorax'
LAYER_OF = ['thorax']
REG_LAYER = 'ligament'                    # registry "layers": shown with the ligament layer
AFTER = 'vertebral_column_joint_cartilages'   # registry place: the tree join needs the ligaments' trees before this one
TREE_LAYER = 'ligament'
TREE_JOIN = True                          # js/joined.js: listed inside the ligament members' joint groups
LABEL = {'vi': 'Sụn khớp lồng ngực', 'en': 'Joint cartilage of the ribcage'}
TEXTBOOK = ('VTT chương 3: xương sườn (trang 53, 54), xương ức với khuyết đòn và bảy khuyết sườn (trang 55), 3.2.2 Khớp của '
            'thân (trang 56) gọi tên khớp giữa xương sườn với xương ức và đốt sống')
SHELLS = True                             # models/<member>/shells.json (articular.py): the bone each run of points lies on
NO_LANDMARKS = 'no textbook names a part of a joint cartilage; the surfaces under it are the bones\' own landmarks'

# ---- sources: those of data_joints_vertebral_column.py (the ribs' joints) and these, which content/sources.json has already
TMA_R = 'tma-ribs'                        # the head's facets with the bodies of the vertebrae, the tubercle's with the transverse process
KH_SC = 'kh-sternocostal-joints'          # the costal notches with the ends of the first seven costal cartilages; the first is a
#                                           synchondrosis; joints 2 to 7: "translation, mainly superinferiorly", a gliding motion
GR_SC = 'gray-sternocostal'               # the true ribs' cartilages with the sternum; the first "directly united with the sternum"; "Slight
#                                           gliding movements"
UAMS = 'uams-thorax-joints'               # the sternocostal joints, rib by rib
TMA_SC = 'tma-sternoclavicular-joint'     # the sternal end of the clavicle with the manubrium; a disc parts the joint in two
WP_SC = 'wp-sternoclavicular-joint'       # the same

CARDS = {
    'cart.heads_of_ribs': {
        'facts': [
            covers('mặt khớp của các đầu sườn, nơi xương sườn tiếp khớp với thân đốt sống ngực.',
                   'the facets on the heads of the ribs, where the ribs articulate with the bodies of the thoracic vertebrae.', [KH_CV, GRAY, TMA_R]),
            does('làm diện khớp đầu sườn trơn nhẵn, giảm ma sát khi đầu sườn trượt nhẹ lúc thở.',
                 'keeps the facets smooth and reduces friction as the heads of the ribs glide slightly during breathing.', [TYH_G, TMA_SYN, GRAY, PP_CV])],
        'also': ['f.rib_6.head.two_vertebrae'],
        'rel': [f'rib_{i}' for i in range(1, 13)],
    },
    'cart.tubercles_of_ribs': {
        'facts': [
            covers('mặt khớp của các củ sườn, nơi xương sườn tiếp khớp với mỏm ngang đốt sống ngực.',
                   'the facets on the tubercles of the ribs, where the ribs articulate with the transverse processes of the thoracic vertebrae.', [KH_CV, GRAY, TMA_R]),
            does('làm mặt khớp củ sườn trơn nhẵn, giảm ma sát khi củ sườn trượt nhẹ lúc thở.',
                 'keeps the facets smooth and reduces friction as the tubercles of the ribs glide slightly during breathing.', [TYH_G, TMA_SYN, GRAY, PP_CV]),
            ('ribs_1_10', 'shape', 'extra', 'Xương sườn XI và XII không khớp với mỏm ngang nên không có lớp sụn này.',
             'The eleventh and twelfth ribs do not articulate with a transverse process, so they have no such cartilage.', [KH_CV, GRAY])],
        'rel': [f'rib_{i}' for i in range(1, 11)],
    },
    'cart.costal_notches': {
        'facts': [
            covers('các khuyết sườn ở hai bờ bên xương ức, nơi các sụn sườn II đến VII tiếp khớp với xương ức.',
                   'the costal notches on the lateral borders of the sternum, where costal cartilages 2 to 7 articulate with it.', [KH_SC, GR_SC, UAMS]),
            does('làm các khuyết sườn trơn nhẵn, giảm ma sát khi các sụn sườn trượt nhẹ lúc thở.',
                 'keeps the notches smooth and reduces friction as the costal cartilages glide slightly during breathing.', [TYH_G, TMA_SYN, KH_SC, GR_SC])],
        'also': ['f.costal_cartilages.sternocostal'],
        'rel': ['manubrium.costal_notches', 'sternum_body.costal_notches'],
    },
    'cart.clavicular_notch': {
        'facts': [
            covers('khuyết đòn ở góc trên cán ức, nơi cán ức tiếp khớp với đầu ức của xương đòn; một đĩa khớp nằm giữa hai xương.',
                   'the clavicular notch at the upper angle of the manubrium, where it articulates with the sternal end of the clavicle; an articular disc lies between the two bones.',
                   [TMA_SC, WP_SC]),
            does('làm khuyết đòn trơn nhẵn, giảm ma sát khi xương đòn chuyển động theo vai.',
                 'keeps the notch smooth and reduces friction as the clavicle moves with the shoulder.', [TYH_G, TMA_SYN, WP_SC])],
        'rel': ['manubrium.clavicular_notch'],
    },
}

# ---- the parts: names and joint group from the model's rules, the bones (or their named surfaces) each lies on
_trees = [json.load(open(os.path.join(ROOT, 'content', m, 'tree.json'), encoding='utf-8')) for m in ('thorax_ligaments', 'upper_limb_ligaments')]
_heads = [(h, [g for l in h['children'] for g in l['children'] if isinstance(g, dict) and g.get('kind') == 'group'])
          for t in _trees for h in t['nodes']]
_bare = lambda b: b[:-2] if b[-2:] in ('_r', '_l') else b      # noqa: E731

PARTS, HOME, _by_group = {}, {}, {}
for _p in J.PARTS:
    _cid = _bare(_p['id'])
    if _cid in PARTS:
        continue
    _c = CARDS[_cid]
    PARTS[_cid] = {'vi': _p['vi'], 'en': _p['en'], 'la': None, 'draft': True, 'alt_vi': _c.get('alt_vi', []),
                   'facts': _c['facts'], 'bone_facts': _c.get('also', []), 'rel': [(b, 'o') for b in _c['rel']]}
    HOME[_cid] = 'thoracic_cage'
    _by_group.setdefault(_p['group'], []).append(_cid)
assert set(CARDS) == set(PARTS), sorted(set(CARDS) ^ set(PARTS))

# the Parts panel: the ligament trees' own headings and joint groups, holding only these parts (js/joined.js puts them in
# front of the joint's ligaments where the page shows those too)
TREE = []
for _h, _all in _heads:
    _gs = [{'id': g['id'], 'label': g['label'], 'children': _by_group[g['id']]} for g in _all if g['id'] in _by_group]
    if _gs:
        TREE.append({'id': _h['id'], 'label': _h['label'], 'groups': _gs})

TIPS = {}
TIPS_SEARCHED = [TMA_SYN, KH_CV, GRAY, PP_CV, KH_SC, GR_SC, 'wp-sternocostal-joints', TMA_SC, WP_SC, TYH_G]

# Bone tissue region (brief 09, release 1c-A, first part): writes every data file of the region "bone_tissue" from
# models_report.json (build_models.py) and facts_research.json (the two-source fact research, 2026-12-17).
#   python3 tools/bone_tissue/build_models.py && python3 tools/bone_tissue/build_content.py   (idempotent)
# Writes: models/bone_tissue/manifest.json, content/bone_tissue/{pack,tree,cards,facts,tips,questions,entities,relations}.json,
#         and adds the region to content/packs.json, content/index.json, content/sources.json, content/alt_names.json
#         and the registry block of index.html.
# Rules kept: a fact shows only with two independent publishers (facts_research.json lists them; facts with fewer
# are not written); the Vietnamese view is Vietnamese only; other Vietnamese names go to "còn gọi" (alt_names.json);
# no made-up memory tips (tips.json is empty); every card is a part drawn on the model (nothing card-only).
import glob
import json
import os
import re
import sys
import numpy as np

from bone_views import VIEWS as BONES

HERE = os.path.dirname(__file__)
sys.path.append(os.path.join(HERE, '..', 'ligaments'))
from tones import CAPSULE, CARTILAGE, IS_CARTILAGE, LIGAMENT  # noqa: E402 (the colours that ligaments and all cartilage have in the app)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SEC = 'bone_tissue'
J = lambda *p: os.path.join(ROOT, *p)


def read(*p):
    with open(J(*p), encoding='utf-8') as f:
        return json.load(f)


def write(obj, *p):
    os.makedirs(os.path.dirname(J(*p)), exist_ok=True)
    with open(J(*p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=None, separators=(', ', ': '))
        f.write('\n')


def write_if_changed(obj, *p, indent=None):
    # a shared file keeps its own layout, and is left alone when nothing in it changes (no noise for other branches)
    if read(*p) == obj:
        return
    if indent is None:
        return write(obj, *p)
    with open(J(*p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent)
        f.write('\n')


def vi(s):
    # the app spells "tủy", "hủy" (as the other regions do)
    return s.replace('tuỷ', 'tủy').replace('Tuỷ', 'Tủy').replace('huỷ', 'hủy')


# the one red of every muscle in the natural look (js/viewer.js naturalTones('muscle')): a muscle cut across keeps it
MUSCLE_RED = '#C9675C'
# a tendon by itself: the pale tone that the app gives the tendons of its muscles (js/cel-material.js uTendonCol)
TENDON = '#EDE6DA'


# fibrocartilage beside it in a cut: the same blue, half white (js/tissue.js)
with open(J('js', 'tissue.js'), encoding='utf-8') as _f:
    FIBROCARTILAGE = re.search(r"FIBROCARTILAGE_COLOUR = '(#\w{6})'", _f.read()).group(1)


def tissue(pid):
    """A cut view's parts are classed by its groups (a joint, a compartment): which of them are cartilage, and of which kind, stands
    in the model list by itself ("tissue"), and the app gives them the blue of all cartilage (js/tissue.js)."""
    if re.match(r'cart(ilage)?\.|bc_((articular|xiphisternal)_cartilage|cartilage_end_plate)$', pid):
        return 'cartilage'
    return 'fibrocartilage' if IS_CARTILAGE.search(pid) or pid in ('bc_anulus_fibrosus', 'bc_sacral_disc_remains', 'bc_manubriosternal_fibrocartilage') else None



# id: (vi, en, vi other names, en other names, natural colour, coded colour, group, one VI source only)
# VI names (owner, 2026-12-17: the Võ Trường Toản book decides, else agreement of other sources; nothing is flagged for
# the friend): the Võ Trường Toản lecture's general bone chapter could not be read here; names agreed by HMU (stage-1c
# term research) and a Vietnamese anatomy study handout (docs.google.com 1UyL1z_B4wvU-beBczLLD_ZGSOi5Wznrf) are taken as
# they are; where they differ (marrow cavity: ổ tủy / ống tủy; Vinmec: khoang tủy) the HMU name leads and the others are "còn gọi".
PARTS = {
    'bc_articular_cartilage': ('sụn khớp', 'articular cartilage', [], ['joint cartilage'], CARTILAGE, CARTILAGE, 'long', False),
    'bc_periosteum': ('màng xương', 'periosteum', ['màng ngoài xương', 'ngoại cốt mạc'], [], '#E6C3B8', '#E79AA0', 'long', False),
    'bc_compact_bone': ('xương đặc', 'compact bone', ['xương vỏ'], ['cortical bone'], '#EAE0CB', '#E6CD8A', 'long', False),
    'bc_spongy_bone': ('xương xốp', 'spongy bone', ['xương bè'], ['cancellous bone', 'trabecular bone'], '#EEE5D2', '#D9C690', 'long', False),
    'bc_red_marrow': ('tủy đỏ', 'red marrow', [], ['red bone marrow'], '#93302F', '#D9646E', 'long', False),
    'bc_epiphyseal_line': ('đường đầu xương', 'epiphyseal line', [], [], '#E3D8C2', '#BEB4F1', 'long', True),
    'bc_endosteum': ('nội cốt mạc', 'endosteum', [], [], '#E2BFB1', '#EDA7B9', 'long', True),
    'bc_yellow_marrow': ('tủy vàng', 'yellow marrow', [], ['yellow bone marrow'], '#E4C47C', '#EFD36E', 'long', False),
    'bc_nutrient_foramen': ('lỗ nuôi xương', 'nutrient foramen', [], [], '#5A4636', '#5A4636', 'long', False),
    'bc_nutrient_artery': ('động mạch nuôi xương', 'nutrient artery', [], [], '#A8252E', '#C3313E', 'long', True),
    'bc_epiphysis': ('đầu xương', 'epiphysis', [], [], '#7FC6A0', '#7FC6A0', 'long', False),
    'bc_metaphysis': ('hành xương', 'metaphysis', [], [], '#E8A86E', '#E8A86E', 'long', False),
    'bc_diaphysis': ('thân xương', 'diaphysis', [], ['shaft'], '#9C92E0', '#9C92E0', 'long', False),
    'bc_marrow_cavity': ('ổ tủy', 'marrow cavity', ['ống tủy', 'hốc tủy', 'khoang tủy'], ['medullary cavity'], '#E58FB8', '#E58FB8', 'long', True),
    'bc_osteon': ('hệ thống Havers', 'osteon', [], ['Haversian system'], '#EFE2C6', '#E6CD8A', 'compact', False),
    'bc_concentric_lamellae': ('lá xương đồng tâm', 'concentric lamellae', [], [], '#F6ECD3', '#F2D98E', 'compact', False),
    'bc_central_canal': ('ống Havers', 'central canal', [], ['Haversian canal'], '#7A3A3A', '#7A3A3A', 'compact', False),
    'bc_perforating_canal': ('ống Volkmann', 'perforating canal', ['ống xiên'], ["Volkmann's canal"], '#3F5E8C', '#3F5E8C', 'compact', True),
    'bc_osteocyte': ('tế bào xương', 'osteocyte', ['cốt bào'], [], '#7E5592', '#8A5A9A', 'compact', False),
    'bc_interstitial_lamellae': ('lá xương kẽ', 'interstitial lamellae', [], [], '#E0CFB0', '#B6C688', 'compact', True),
    'bc_outer_circumferential_lamellae': ('hệ thống cơ bản ngoài', 'outer circumferential lamellae', [], [], '#E9D7B4', '#EBAE8D', 'compact', False),
    'bc_inner_circumferential_lamellae': ('hệ thống cơ bản trong', 'inner circumferential lamellae', [], ['internal circumferential lamellae'], '#E5D2AE', '#CBB2E6', 'compact', False),
    'bc_cement_line': ('đường xi măng', 'cement line', [], ['reversal line'], '#8B6F4E', '#8B6F4E', 'compact', False),
    'bc_canaliculi': ('vi quản xương', 'canaliculi', ['tiểu quản xương'], [], '#6B4A7A', '#6B4A7A', 'compact', False),
    'bc_canal_vessels': ('mạch máu trong ống Havers và ống Volkmann', 'blood vessels in the central and perforating canals', ['mạch máu trong ống Havers'], [], '#C3313E', '#C3313E', 'compact', False),
    'bc_periosteum_fibrous': ('lớp ngoài của màng xương', 'fibrous layer of the periosteum', ['lớp sợi của màng xương'], [], '#E3A49B', '#E79AA0', 'compact', False),
    'bc_periosteum_cambium': ('lớp trong của màng xương', 'cellular layer of the periosteum', ['lớp tạo xương', 'lớp sinh xương'], ['cambium layer'], '#C98484', '#D77A9A', 'compact', False),
    'bc_sharpey_fibres': ('sợi Sharpey', "Sharpey's fibres", [], ['perforating fibres'], '#F7F2E8', '#F7F2E8', 'compact', True),
    'bc_trabecula': ('bè xương', 'trabecula', [], [], '#F2E6CC', '#D9C690', 'compact', False),
    'bc_outer_table': ('bản ngoài', 'outer table', [], [], '#EFE2C6', '#E6CD8A', 'flat', False),
    'bc_diploe': ('lõi xốp', 'diploë', [], ['diploe'], '#F2E6CC', '#D9C690', 'flat', False),
    'bc_inner_table': ('bản trong', 'inner table', [], [], '#E3D3B3', '#C9B676', 'flat', False),
    'bc_diploic_vein': ('tĩnh mạch tủy xương sọ', 'diploic veins', [], ['diploic vein'], '#4A5E9A', '#4A5E9A', 'flat', True),
    'bc_dura_mater': ('màng não cứng', 'dura mater', ['màng cứng'], [], '#D9D3C7', '#A8B8C8', 'flat', False),
    'bc_basivertebral_vein': ('tĩnh mạch nền đốt sống', 'basivertebral veins', [], ['basivertebral vein'], '#4A5E9A', '#4A5E9A', 'spine', False),
    'bc_vertebral_canal': ('ống sống', 'vertebral canal', [], ['spinal canal'], '#7FC6A0', '#E58FB8', 'spine', False),
    'bc_sacral_disc_remains': ('vết tích đĩa gian đốt sống', 'remains of the intervertebral discs', [], [], FIBROCARTILAGE, FIBROCARTILAGE, 'spine', True),
    'bc_sacral_canal': ('ống cùng', 'sacral canal', ['ống xương cùng'], [], '#7FC6A0', '#F0A6C0', 'spine', False),
    'bc_anterior_sacral_foramina': ('lỗ cùng chậu hông', 'anterior sacral foramina', ['lỗ cùng trước'], [], '#E8A86E', '#E8A86E', 'spine', False),
    'bc_posterior_sacral_foramina': ('lỗ cùng lưng', 'posterior sacral foramina', ['lỗ cùng sau'], [], '#9C92E0', '#9C92E0', 'spine', False),
    'bc_sacral_hiatus': ('lỗ cùng', 'sacral hiatus', ['khe cùng'], [], '#E58FB8', '#6FB7A8', 'spine', False),
    'bc_anulus_fibrosus': ('vòng sợi', 'anulus fibrosus', ['bao xơ', 'vòng xơ'], ['annulus fibrosus'], FIBROCARTILAGE, FIBROCARTILAGE, 'spine', False),
    'bc_nucleus_pulposus': ('nhân tủy', 'nucleus pulposus', ['nhân nhầy', 'nhân keo'], [], '#E6EFDC', '#E0A86A', 'spine', False),
    'bc_cartilage_end_plate': ('mâm sụn', 'cartilage end plate', ['tấm sụn tận cùng'], ['cartilaginous end plate'], CARTILAGE, CARTILAGE, 'spine', False),
    'bc_enamel': ('men răng', 'enamel', [], ['tooth enamel'], '#F6F5EF', '#BBD7F2', 'tooth', False),
    'bc_dentine': ('ngà răng', 'dentine', [], ['dentin'], '#EED9A6', '#F5D6A8', 'tooth', False),
    'bc_cementum': ('xê măng', 'cementum', ['chất xương răng', 'chất xi măng'], ['cement'], '#C9A56C', '#C9B676', 'tooth', False),
    'bc_dental_pulp': ('tủy răng', 'dental pulp', [], ['tooth pulp'], '#CB6A66', '#E58FB8', 'tooth', False),
    'bc_pulp_chamber': ('buồng tủy', 'pulp chamber', [], [], '#3E9C74', '#3E9C74', 'tooth', False),
    'bc_root_canal': ('ống tủy chân răng', 'root canal', ['ống tủy', 'ống chân răng'], [], '#6F6BC8', '#9C92E0', 'tooth', False),
    'bc_apical_foramen': ('lỗ đỉnh chân răng', 'apical foramen', ['lỗ chóp chân răng', 'lỗ chóp răng'], [], '#5A4636', '#5A4636', 'tooth', False),
    'bc_gingiva': ('lợi', 'gingiva', ['nướu'], ['gum'], '#DB8D88', '#EDA7B9', 'tooth', False),
    'bc_gingival_sulcus': ('rãnh lợi', 'gingival sulcus', ['khe nướu'], ['gingival crevice'], '#3F5E8C', '#3F5E8C', 'tooth', False),
    'bc_superior_alveolar_veins': ('tĩnh mạch huyệt răng trên', 'superior alveolar veins', ['tĩnh mạch ổ răng trên'], [], '#4A78B8', '#4370AE', 'tooth', False),
    # the breastbone (names: facts_research_13.json, notes)
    'bc_manubriosternal_fibrocartilage': ('sụn sợi khớp cán – thân ức', 'fibrocartilage of the manubriosternal joint', [], [], FIBROCARTILAGE, FIBROCARTILAGE, 'chest', False),
    'bc_xiphisternal_cartilage': ('sụn khớp ức – mũi kiếm', 'cartilage of the xiphisternal joint', [], [], CARTILAGE, CARTILAGE, 'chest', False),
    'bc_sternocostal_cavity': ('ổ khớp ức – sườn', 'cavity of the sternocostal joints', [], [], '#3A3F47', '#3F5E8C', 'chest', False),
    'bc_sternocostal_capsule': ('bao khớp ức – sườn', 'capsule of the sternocostal joints', [], [], CAPSULE, '#C79BE8', 'chest', False),
    # the ribs (names: facts_research_14.json, notes)
    'bc_perichondrium': ('màng sụn', 'perichondrium', [], [], '#D9C9D6', '#C79BE8', 'rib', False),
    'bc_costal_groove': ('rãnh sườn', 'costal groove', [], [], '#3E9C74', '#3E9C74', 'rib', False),
    # the wrist (names: those of its joints in the app's own cards)
    'bc_radiocarpal_cavity': ('ổ khớp quay – cổ tay', 'cavity of the radiocarpal joint', [], ['cavity of the wrist joint'], '#3A3F47', '#3F5E8C', 'wrist', False),
    'bc_distal_radioulnar_cavity': ('ổ khớp quay – trụ dưới', 'cavity of the distal radioulnar joint', [], [], '#3A3F47', '#7A4F8F', 'wrist', False),
    'bc_midcarpal_cavity': ('ổ khớp giữa cổ tay', 'cavity of the midcarpal joint', [], [], '#3A3F47', '#2F7D78', 'wrist', False),
    'bc_pisiform_cavity': ('ổ khớp xương đậu', 'cavity of the pisiform joint', [], [], '#3A3F47', '#8A5A3C', 'wrist', False),
    'bc_carpometacarpal_cavity': ('ổ khớp cổ tay – bàn tay', 'cavity of the carpometacarpal joints', [], [], '#3A3F47', '#A04A52', 'wrist', False),
    'bc_thumb_carpometacarpal_cavity': ('ổ khớp cổ tay – đốt bàn tay ngón cái', 'cavity of the carpometacarpal joint of the thumb', [], [], '#3A3F47', '#5F6E2E', 'wrist', False),
    # the ankle and the middle of the foot (names: those of its joints in the app's own cards; the ligament's: facts_research_18.json, notes)
    'bc_joint_capsules': ('bao khớp', 'joint capsules', [], [], CAPSULE, '#C79BE8', 'ankle', False),
    'bc_talocrural_cavity': ('ổ khớp cổ chân', 'cavity of the ankle joint', [], ['cavity of the talocrural joint'], '#3A3F47', '#3F5E8C', 'ankle', False),
    'bc_talocalcaneal_cavity': ('ổ khớp dưới sên', 'cavity of the subtalar joint', [], ['cavity of the talocalcaneal joint'], '#3A3F47', '#7A4F8F', 'ankle', False),
    'bc_talocalcaneonavicular_cavity': ('ổ khớp sên – gót – ghe', 'cavity of the talocalcaneonavicular joint', [], [], '#3A3F47', '#2F7D78', 'ankle', False),
    'bc_calcaneocuboid_cavity': ('ổ khớp gót – hộp', 'cavity of the calcaneocuboid joint', [], [], '#3A3F47', '#8A5A3C', 'ankle', False),
    'bc_interosseous_tibiofibular_ligament': ('dây chằng chày mác gian cốt', 'interosseous tibiofibular ligament', [], [], LIGAMENT, '#E0A86A', 'ankle', True),
    'bc_cuneonavicular_cavity': ('ổ khớp chêm – ghe', 'cavity of the cuneonavicular joint', [], [], '#3A3F47', '#3F5E8C', 'midfoot', False),
    'bc_first_tarsometatarsal_cavity': ('ổ khớp cổ chân – đốt bàn chân I', 'cavity of the first tarsometatarsal joint', [], [], '#3A3F47', '#A04A52', 'midfoot', False),
    'bc_lateral_tarsometatarsal_cavity': ('ổ khớp cổ chân – đốt bàn chân IV và V', 'cavity of the fourth and fifth tarsometatarsal joints', [], [], '#3A3F47', '#5F6E2E', 'midfoot', False),
    # the limbs cut across (names: facts_research_8.json, facts_research_9.json and facts_research_10.json, notes)
    'bc_crural_fascia': ('mạc nông cẳng chân', 'deep fascia of the leg', ['mạc cẳng chân'], ['crural fascia'], '#E8E4D6', '#8FB8E0', 'limb', False),
    'bc_anterior_intermuscular_septum_leg': ('vách gian cơ trước cẳng chân', 'anterior intermuscular septum of the leg', ['vách gian cơ cẳng chân trước'], ['anterior crural intermuscular septum'], '#E4DFCF', '#6FB7A8', 'limb', False),
    'bc_posterior_intermuscular_septum_leg': ('vách gian cơ sau cẳng chân', 'posterior intermuscular septum of the leg', ['vách gian cơ cẳng chân sau'], ['posterior crural intermuscular septum'], '#E4DFCF', '#B98FD6', 'limb', False),
    'bc_transverse_intermuscular_septum_leg': ('mạc cẳng chân sâu', 'deep transverse fascia of the leg', ['vách gian cơ ngang cẳng chân', 'mạc ngang sâu cẳng chân'], ['transverse intermuscular septum of the leg'], '#E4DFCF', '#E0A86A', 'limb', False),
    'bc_fascia_lata': ('mạc đùi', 'fascia lata', [], ['deep fascia of the thigh'], '#E8E4D6', '#8FB8E0', 'limb', False),
    'bc_lateral_intermuscular_septum_thigh': ('vách gian cơ đùi ngoài', 'lateral intermuscular septum of the thigh', [], ['lateral femoral intermuscular septum'], '#E4DFCF', '#6FB7A8', 'limb', False),
    'bc_medial_intermuscular_septum_thigh': ('vách gian cơ đùi trong', 'medial intermuscular septum of the thigh', [], ['medial femoral intermuscular septum'], '#E4DFCF', '#B98FD6', 'limb', False),
    'bc_posterior_intermuscular_septum_thigh': ('vách gian cơ đùi sau', 'posterior intermuscular septum of the thigh', [], [], '#E4DFCF', '#E0A86A', 'limb', True),
    'bc_anteromedial_intermuscular_septum': ('vách gian cơ trước trong', 'anteromedial intermuscular septum', ['mạc dưới cơ may'], ['subsartorial fascia', 'vastoadductor intermuscular septum'], '#E4DFCF', '#EFD36E', 'limb', True),
    'bc_adductor_canal': ('ống cơ khép', 'adductor canal', [], ['subsartorial canal', "Hunter's canal"], '#EAD9A6', '#3E9C74', 'limb', False),
    'bc_femoral_triangle': ('tam giác đùi', 'femoral triangle', [], ["Scarpa's triangle"], '#EAD9A6', '#3E9C74', 'limb', False),
    'bc_gluteal_fascia': ('mạc nông vùng mông', 'gluteal fascia', ['mạc mông'], [], '#E8E4D6', '#E08FB4', 'limb', False),
    'bc_loose_connective_tissue': ('mô liên kết thưa', 'loose connective tissue', [], ['areolar tissue'], '#EAD9A6', '#C9D6A0', 'limb', False),
    'bc_subcutaneous_tissue': ('mô dưới da', 'subcutaneous tissue', ['lớp mỡ dưới da'], ['hypodermis'], '#EFD27A', '#F2D98E', 'limb', False),
    'bc_skin': ('da', 'skin', [], [], '#DDB094', '#EBAE8D', 'limb', False),
    'bc_epimysium': ('màng ngoài cơ', 'epimysium', [], [], '#EADFCB', '#8F9FE0', 'limb', False),
    'bc_perimysium': ('màng bao cơ', 'perimysium', [], [], '#EEDDC8', '#6FB7A8', 'limb', False),
    'bc_muscle_fascicle': ('bó cơ', 'muscle fascicle', [], ['muscle bundle'], MUSCLE_RED, '#D0644E', 'limb', False),
    'bc_muscle_fibre': ('sợi cơ', 'muscle fibre', ['tế bào cơ'], ['muscle fiber', 'muscle cell'], MUSCLE_RED, '#E58FB8', 'limb', False),
    'bc_endomysium': ('màng nội cơ', 'endomysium', [], [], '#F0D9CC', '#EFD36E', 'limb', False),
}
# what the app already names without showing it: these views show it, under the names that the index has
NAMED = {'lig.periodontal': ('#D8A294', '#C79BE8'), **{'nerve.' + n: ('#E2C044', '#E0B526') for n in ('inferior_alveolar', 'incisive', 'anterior_superior_alveolar', 'middle_superior_alveolar', 'posterior_superior_alveolar')},
         **{'artery.' + n: ('#C8463C', '#D65A4E') for n in ('inferior_alveolar', 'anterior_superior_alveolar', 'posterior_superior_alveolar')}, 'vein.inferior_alveolar': ('#4A78B8', '#4370AE')}
_index, _alt = read('content/index.json')['entities'], read('content/alt_names.json')['names']
NAMED_RIB = {'vein.intercostal': ('#4A78B8', '#4370AE'), 'artery.intercostal': ('#C8463C', '#D65A4E')}
for _group, _named in (('tooth', NAMED), ('rib', NAMED_RIB)):
    for _id, (_nat, _cod) in _named.items():
        PARTS[_id] = (_index[_id]['vi'], _index[_id]['en'], _alt.get(_id, {}).get('vi', []), _alt.get(_id, {}).get('en', []), _nat, _cod, _group, False)
# real tissue is not one flat colour: red marrow holds islands of fat, yellow marrow is a little uneven
MOTTLE = {'bc_red_marrow': {'color': '#C68A5A', 'k': 0.5, 'scale': 500},
          'bc_yellow_marrow': {'color': '#CFA764', 'k': 0.35, 'scale': 350}}
MOTTLE_SPINE = {'bc_red_marrow': {'color': '#C68A5A', 'k': 0.35, 'scale': 1300}}        # (finer than the meshes of the spongy bone: no mesh looks brown as a whole)
GROUPS = [
    ('long', 'bc_long_bone_model', ('Xương dài cắt dọc', 'Long bone in longitudinal section'), ('xương dài (cắt dọc)', 'long bone (longitudinal section)')),
    ('compact', 'bc_compact_bone_model', ('Xương đặc phóng to', 'Compact bone, enlarged'), ('xương đặc và xương xốp', 'compact and spongy bone')),
    ('flat', 'bc_flat_bone_model', ('Xương dẹt: vòm sọ', 'Flat bone: skull vault'), ('xương dẹt (vòm sọ)', 'flat bone (skull vault)')),
    ('patella', 'bc_patella_model', ('Xương bánh chè', 'Patella'), ('xương bánh chè (cắt dọc và cắt ngang)', 'patella (longitudinal and transverse sections)')),
]
# The cut views (person, 2026-12-18 and 2026-12-21: no "inside bone" page; every part carries its own textbook cut,
# opened from its card with "See inside"). Each view is a small region hidden from the region picker ("cut_of": the
# parts whose cards open it). The old page's id bone_tissue stays (notes made there keep their place): it is now the
# femur's view. The flat bone's slice has its own view, opened from the parietal bones.
REGIONS = [
    {'sec': 'bone_tissue', 'label': {'vi': 'Bên trong xương đùi', 'en': 'Inside the femur'}, 'groups': ['long', 'compact'],
     'card': 'bc_bone_tissue', 'cut_of': ['femur_r'], 'moved': {k: 'cut_flat_bone' for k in ('bc_outer_table', 'bc_diploe', 'bc_inner_table', 'bc_diploic_vein', 'bc_dura_mater', 'bc_flat_bone_model')}, 'home': 'lower_limb', 'group': 'limbs', 'find': ['mô xương', 'cấu tạo xương', 'bone tissue']},
    {'sec': 'cut_flat_bone', 'label': {'vi': 'Bên trong xương đỉnh', 'en': 'Inside the parietal bone'}, 'groups': [],
     'card': 'bc_flat_bone_model', 'cut_of': ['parietal_bone_r', 'parietal_bone_l'], 'home': 'skull', 'group': 'head', 'find': ['xương dẹt', 'flat bone']},
]
# the other long bones (tools/bone_tissue/long_cut.py): the same layers as the femur's, so the same cards (their home
# stays the femur's view)
LONG = {'tibia': ('xương chày', 'tibia', 'lower_limb'), 'fibula': ('xương mác', 'fibula', 'lower_limb'),
        'humerus': ('xương cánh tay', 'humerus', 'upper_limb'), 'radius': ('xương quay', 'radius', 'upper_limb'),
        'ulna': ('xương trụ', 'ulna', 'upper_limb'), 'clavicle': ('xương đòn', 'clavicle', 'upper_limb')}
for _b, (_vi, _en, _home) in LONG.items():
    if os.path.exists(J('models', 'cut_' + _b)):
        REGIONS.append({'sec': 'cut_' + _b, 'label': {'vi': 'Bên trong ' + _vi, 'en': 'Inside the ' + _en}, 'groups': [], 'shared': True,
                        'card': 'bc_long_bone_model', 'cut_of': [_b + '_r', _b + '_l'], 'home': _home, 'group': 'limbs', 'find': []})
# the rays of the hand and foot: a metacarpal or metatarsal with its finger's or toe's bones in one view, opened from
# each of those bones (names as the hand and foot regions have them)
_ROM = ['', 'I', 'II', 'III', 'IV', 'V']
for _limb, _meta, _ph, _home, _vd, _em, _ed in (
        ('hand', 'metacarpal', 'phalanx_hand', 'upper_limb', 'xương bàn tay và ngón tay', 'metacarpal', ['', 'thumb', 'index finger', 'middle finger', 'ring finger', 'little finger']),
        ('foot', 'metatarsal', 'phalanx', 'lower_limb', 'xương đốt bàn chân và ngón chân', 'metatarsal', ['', '1st toe', '2nd toe', '3rd toe', '4th toe', '5th toe'])):
    for _n in range(1, 6):
        if os.path.exists(J('models', f'cut_{_limb}_{_n}')):
            _ids = [f'{_meta}_{_n}'] + [f'{_r}_{_ph}_{_n}' for _r in ('proximal', 'middle', 'distal') if not (_n == 1 and _r == 'middle')]
            REGIONS.append({'sec': f'cut_{_limb}_{_n}', 'label': {'vi': f'Bên trong {_vd} {_ROM[_n]}', 'en': f'Inside the {_ed[_n]} and its {_em}'},      # (short: two lines on the title button in portrait)
                            'groups': [], 'shared': True, 'ray': True, 'card': 'bc_long_bone_model',
                            'cut_of': [f'{i}_{sd}' for i in _ids for sd in 'rl'], 'home': _home, 'group': 'limbs', 'find': []})
# the spine (tools/bone_tissue/spine_cut.py): two neighbouring vertebrae with their disc in one view, opened from the card of
# the upper one and from the disc's
SPINE = ['c%d' % i for i in range(1, 8)] + ['t%d' % i for i in range(1, 13)] + ['l%d' % i for i in range(1, 6)] + ['s1']
SPINE_HOME = 'cut_spine_l3_l4'          # the home of the cards that only the spine's views have
ATLAS = 'cut_spine_c1_c2'               # the atlas and the axis under the skull's rim (tools/bone_tissue/atlas_cut.py): no disc, own groups, own four cuts
ATLAS_ONLY = {'bc_atlas_axis_model'}
SACRUM_ONLY = {'bc_sacral_disc_remains', 'bc_sacral_canal', 'bc_anterior_sacral_foramina', 'bc_posterior_sacral_foramina', 'bc_sacral_hiatus', 'bc_sacrum_model'}      # (and of those that only the sacrum has: its own view)
SPINE_GROUPS = [                        # as the ligament layer groups the joints of the spine, and before them the bone itself
    ('bc_vertebra_model', ('Đốt sống', 'Vertebra'), ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_basivertebral_vein', 'bc_sacral_disc_remains', 'bc_vertebral_canal', 'bc_sacral_canal']),
    ('lg_vertebral_bodies', None, ['bc_anulus_fibrosus', 'bc_nucleus_pulposus', 'bc_cartilage_end_plate', 'lig.anterior_longitudinal', 'lig.posterior_longitudinal']),
    ('lg_vertebral_arches', None, ['bc_articular_cartilage', 'lig.zygapophysial_capsules', 'lig.ligamenta_flava', 'lig.interspinous', 'lig.supraspinous', 'lig.nuchal']),
]
ATLAS_GROUPS = [
    ('bc_atlas_axis_model', ('Đốt đội và đốt trục', 'Atlas and axis'), ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_articular_cartilage', 'bc_basivertebral_vein', 'bc_vertebral_canal']),
    ('lgg.atlanto_occipital', None, ['lig.anterior_atlanto_occipital', 'lig.posterior_atlanto_occipital', 'lig.atlanto_occipital_capsule', 'lig.lateral_atlanto_occipital']),
    ('lgg.atlanto_axial_median', None, ['lig.transverse_atlas', 'lig.cruciform_longitudinal', 'lig.alar', 'lig.apical_dens', 'lig.tectorial', 'lig.anterior_atlantoaxial', 'lig.posterior_atlantoaxial']),
    ('lgg.atlanto_axial_lateral', None, ['lig.lateral_atlantoaxial_capsule']),
    ('lg_vertebral_bodies', None, ['lig.anterior_longitudinal', 'lig.posterior_longitudinal']),
    ('lg_vertebral_arches', None, ['lig.nuchal']),
]
SACRUM_GROUPS = [
    ('bc_sacrum_model', ('Xương cùng và xương cụt', 'Sacrum and coccyx'), ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_articular_cartilage', 'bc_sacral_disc_remains', 'bc_sacral_canal',
                                                                          'bc_anterior_sacral_foramina', 'bc_posterior_sacral_foramina', 'bc_sacral_hiatus']),
    ('lgg.sacrococcygeal', None, ['lig.sacrococcygeal', 'lig.anterior_sacrococcygeal', 'lig.deep_posterior_sacrococcygeal', 'lig.superficial_posterior_sacrococcygeal']),
]
for _a, _b in zip(SPINE, SPINE[1:]):
    if os.path.exists(J('models', f'cut_spine_{_a}_{_b}')):
        _n = f'{_a}–{_b}'.upper()
        REGIONS.append({'sec': f'cut_spine_{_a}_{_b}', 'groups': [], 'shared': True, 'spine': (_a, _b),
                        'label': {'vi': f'Bên trong cột sống {_n}', 'en': f'Inside the spine at {_n}'} if _a != 'c1' else {'vi': 'Bên trong đốt đội và đốt trục', 'en': 'Inside the atlas and axis'},
                        'card': None, 'cut_of': ['atlas', 'axis'] if _a == 'c1' else ([] if _a == 'c2' else ['vertebra_' + _a]) + [f'lig.intervertebral_disc_{_a}_{_b}'],      # (the axis opens the view that shows its dens)
                        'home': 'vertebral_column', 'group': 'trunk', 'find': []})
# the sacrum with the coccyx (tools/bone_tissue/sacrum_cut.py), opened from both and from the disc between them
REGIONS.append({'sec': 'cut_sacrum', 'label': {'vi': 'Bên trong xương cùng cụt', 'en': 'Inside the sacrum and coccyx'}, 'groups': [], 'shared': True, 'spine': ('s1', None),
                'card': None, 'cut_of': ['sacrum', 'coccyx', 'lig.sacrococcygeal'], 'home': 'vertebral_column', 'group': 'trunk', 'find': []})
# the kneecap (tools/bone_tissue/patella_cut.py)
REGIONS.append({'sec': 'cut_patella', 'label': {'vi': 'Bên trong xương bánh chè', 'en': 'Inside the patella'}, 'groups': [], 'shared': True,
                'card': 'bc_patella_model', 'cut_of': ['patella_r', 'patella_l'], 'home': 'lower_limb', 'group': 'limbs', 'find': []})
# the breastbone with the ends of the rib cartilages (tools/bone_tissue/thorax_cut.py), opened from each of its three parts. The
# bones and the joints keep the cards of the chest's and the ligaments' layers; the groups are the textbook's joints
CHEST_LAYERS = ('thorax', 'thorax_ligaments', 'thorax_joint_cartilages', 'upper_limb_ligaments', 'thorax_nerves')
CHEST_HOME = 'cut_sternum'              # (the home of the cards that only this view has)
STERNUM_GROUPS = [
    ('sternum', None, ['manubrium', 'sternum_body', 'xiphoid_process', 'bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow']),
    ('bc_sternal_joints', ('Khớp giữa các phần của xương ức', 'Joints between the parts of the sternum'), ['bc_manubriosternal_fibrocartilage', 'bc_articular_cartilage', 'bc_xiphisternal_cartilage']),
    ('lgg.sternocostal', None, ['cartilage.costal_%d' % i for i in range(1, 8)] + ['cart.costal_notches', 'bc_sternocostal_cavity', 'bc_sternocostal_capsule', 'lig.intra_articular_sternocostal']),
    ('lgg.sternoclavicular', None, ['cart.clavicular_notch']),
]
# what the app says on another card than the one that stands for it here: a costal cartilage has no card of its own (all of them
# share one), the joints with the sternum are a place painted on the bone. (id here or its beginning: that card, the facts of it)
CHEST_SAID = {'cartilage.costal_': ('costal_cartilages', ('f.costal_cartilages.identity', 'f.costal_cartilages.springy', 'f.costal_cartilages.ossify')),
              'lgg.sternocostal': ('joint.sternocostal', ('f.manubrium.costal_notches.identity', 'f.sternum_body.costal_notches.identity', 'f.costal_cartilages.sternocostal')),
              'bc_costochondral_joint': ('joint.costochondral', ('f.joint.costochondral.identity', 'f.joint.costochondral.no_movement')),
              'lgg.costotransverse': ('rib_6.tubercle', ('f.rib_6.tubercle.costotransverse',)),
              'bc_intercostal_bundle': ('rib_6.costal_groove', ('f.rib_6.costal_groove.contents',)),
              'bc_costal_groove': ('rib_6.costal_groove', ('f.rib_6.costal_groove.identity', 'f.rib_6.costal_groove.contents')),
              'nerve.intercostal_': ('n_intercostal_nerves', ('f.thorax_nerves.n_intercostal_nerves',))}


def chest_said(cid, rib):
    """That card and its facts, or None. What the joint of a rib's head says goes by the rib."""
    if cid == 'lgg.costovertebral':
        return (f'rib_{rib}.head', (f'f.rib_{rib}.head.identity',)) if rib in (1, 2, 10, 11, 12) else ('rib_6.head', ('f.rib_6.head.two_vertebrae', 'f.rib_6.head.synovial'))
    return next((v for k, v in CHEST_SAID.items() if cid.startswith(k)), None)


REGIONS.append({'sec': 'cut_sternum', 'label': {'vi': 'Bên trong xương ức', 'en': 'Inside the sternum'}, 'groups': [], 'shared': True, 'chest': STERNUM_GROUPS,
                'card': None, 'cut_of': ['manubrium', 'sternum_body', 'xiphoid_process'], 'home': 'thorax', 'group': 'trunk', 'find': []})
# the ribs with their costal cartilages (tools/bone_tissue/rib_cut.py): a view for each pair, opened from the ribs and from their
# cartilages; groups: the bone, its joints, and what runs in the costal groove
RIB_HOME = 'cut_rib_6'                  # (the home of the cards that only the ribs' views have: a typical rib)
ONE_VERTEBRA = 1, 10, 11, 12            # (the ribs whose head meets a single vertebra)
RIB_NAMES = [('I', 'first'), ('II', 'second'), ('III', 'third'), ('IV', 'fourth'), ('V', 'fifth'), ('VI', 'sixth'), ('VII', 'seventh'), ('VIII', 'eighth'), ('IX', 'ninth'), ('X', 'tenth'), ('XI', 'eleventh'), ('XII', 'twelfth')]
for _n, (_vi, _en) in enumerate(RIB_NAMES, 1):
    if os.path.exists(J('models', f'cut_rib_{_n}')):
        REGIONS.append({'sec': f'cut_rib_{_n}', 'label': {'vi': 'Bên trong xương sườn ' + _vi, 'en': f'Inside the {_en} rib'}, 'groups': [], 'shared': True, 'rib': _n, 'chest': [
            ('bc_rib_model', ('Xương sườn', 'Rib'), ['bc_compact_bone', 'bc_spongy_bone', 'bc_red_marrow', 'bc_periosteum']),
            ('bc_costochondral_joint', ('Khớp sườn – sụn sườn', 'Costochondral joint'), [f'cartilage.costal_{_n}', 'bc_perichondrium']),
            ('lgg.costovertebral', None, ['cart.heads_of_ribs']),
            ('lgg.costotransverse', None, ['cart.tubercles_of_ribs']),
            ('bc_intercostal_bundle', ('Bó mạch – thần kinh gian sườn', 'Intercostal neurovascular bundle'), ['bc_costal_groove', 'vein.intercostal', 'artery.intercostal', f'nerve.intercostal_{_n}']),
        ], 'card': None, 'cut_of': [f'{i}_{sd}' for i in [f'rib_{_n}'] + [f'cartilage.costal_{_n}'] * (_n <= 10) for sd in 'rl'], 'home': 'thorax', 'group': 'trunk', 'find': []})
# single bones (tools/bone_tissue/bone_cut.py, bone_views.py)
for _k, _v in BONES.items():
    if os.path.exists(J('models', _k)):
        REGIONS.append({'sec': _k, 'label': _v['label'], 'groups': [], 'shared': True, 'bone': _v, 'card': None, 'pick': _v.get('pick'), 'cut_of': _v['cut_of'], 'home': _v['home'],
                        'group': _v['group'], 'find': []})
# the teeth (tools/bone_tissue/tooth_cut.py): one view for each kind of tooth, opened from the right one and the left one
TOOTH = [q + k for q in '14' for k in '1234567']
TOOTH_HOME = {'nerve.incisive': 'cut_tooth_41', 'nerve.anterior_superior_alveolar': 'cut_tooth_11', 'artery.anterior_superior_alveolar': 'cut_tooth_11', 'nerve.middle_superior_alveolar': 'cut_tooth_14',
              'nerve.posterior_superior_alveolar': 'cut_tooth_16', 'artery.posterior_superior_alveolar': 'cut_tooth_16', 'bc_superior_alveolar_veins': 'cut_tooth_16'}      # (all others: the lower first molar's)
TOOTH_GROUPS = [
    ('bc_tooth_model', ('Răng', 'Tooth'), ['bc_enamel', 'bc_dentine', 'bc_cementum', 'bc_dental_pulp', 'bc_pulp_chamber', 'bc_root_canal', 'bc_apical_foramen']),
    ('bc_periodontium', ('Mô nha chu', 'Periodontium'), ['bc_gingiva', 'bc_gingival_sulcus', 'lig.periodontal']),
    ('bc_tooth_jaw', ('Xương quanh răng', 'Bone around the tooth'), ['bc_compact_bone', 'bc_spongy_bone', 'bc_yellow_marrow', 'space.mandibular_canal', 'space.maxillary_sinus']),
    ('bc_tooth_supply', ('Mạch máu và thần kinh', 'Vessels and nerves'), [k for k in NAMED if k != 'lig.periodontal'] + ['bc_superior_alveolar_veins']),
]
for _n in TOOTH:
    if os.path.exists(J('models', 'cut_tooth_' + _n)):
        _vi, (_en, _where) = _index['tooth_' + _n]['vi'].replace(' bên phải', ''), _index['tooth_' + _n]['en'].split(', ')
        REGIONS.append({'sec': 'cut_tooth_' + _n, 'label': {'vi': 'Bên trong ' + _vi, 'en': f"Inside the {_where.split()[0]} {_en}"}, 'groups': [], 'shared': True, 'tooth': _n,
                        'card': None, 'cut_of': ['tooth_' + _n, 'tooth_' + {'1': '2', '4': '3'}[_n[0]] + _n[1]], 'home': 'skull', 'group': 'head', 'find': []})
# the limbs cut across (tools/bone_tissue/limb_cut.py): a slice with every layer of the limb at one level and a piece of its
# muscle enlarged, opened from the muscles, vessels and nerves that the slice cuts (the bones open their own views). What the
# layers own keeps its card there; the groups are the textbook's compartments (Võ Trường Toản: the leg, pages 122 to 126; the
# thigh, pages 114 to 121)
LIMB_LAYERS = {'lower_limb': ('lower_limb', 'lower_limb_ligaments', 'lower_limb_muscles', 'lower_limb_nerves', 'lower_limb_vessels')}
LIMB_TISSUE = ('bc_muscle_tissue', ('Mô cơ', 'Muscle tissue'), ['bc_epimysium', 'bc_perimysium', 'bc_muscle_fascicle', 'bc_muscle_fibre', 'bc_endomysium'])
LIMBS = {
    'cut_leg_mid': {
        'limb': 'lower_limb', 'home': 'lower_limb', 'label': {'vi': 'Thiết đồ ngang 1/3 giữa cẳng chân', 'en': 'Cross-section of the middle third of the leg'},
        'groups': [
            ('bc_leg_bones', ('Xương và màng gian cốt', 'Bones and interosseous membrane'), ['tibia', 'fibula', 'bc_yellow_marrow', 'lig.interosseous_membrane_leg']),
            ('bc_leg_anterior_compartment', ('Khu cẳng chân trước', 'Anterior compartment of the leg'),
             ['muscle.tibialis_anterior', 'muscle.extensor_digitorum_longus', 'muscle.extensor_hallucis_longus', 'muscle.fibularis_tertius', 'artery.anterior_tibial', 'vein.anterior_tibial', 'nerve.deep_fibular']),
            ('bc_leg_lateral_compartment', ('Khu cẳng chân ngoài', 'Lateral compartment of the leg'), ['muscle.fibularis_longus', 'muscle.fibularis_brevis', 'nerve.superficial_fibular']),
            ('bc_leg_posterior_superficial', ('Vùng cẳng chân sau: lớp nông', 'Posterior compartment of the leg: superficial layer'), ['muscle.gastrocnemius', 'muscle.soleus', 'muscle.plantaris']),
            ('bc_leg_posterior_deep', ('Vùng cẳng chân sau: lớp sâu', 'Posterior compartment of the leg: deep layer'),
             ['muscle.popliteus', 'muscle.tibialis_posterior', 'muscle.flexor_digitorum_longus', 'muscle.flexor_hallucis_longus', 'artery.posterior_tibial', 'vein.posterior_tibial', 'nerve.tibial', 'artery.fibular', 'vein.fibular']),
            ('bc_leg_fascia', ('Mạc, vách gian cơ và mô liên kết', 'Fascia, septa and connective tissue'),
             ['bc_crural_fascia', 'bc_anterior_intermuscular_septum_leg', 'bc_posterior_intermuscular_septum_leg', 'bc_transverse_intermuscular_septum_leg', 'bc_loose_connective_tissue']),
            ('bc_limb_skin', ('Da và mô dưới da', 'Skin and subcutaneous tissue'), ['bc_subcutaneous_tissue', 'bc_skin', 'vein.great_saphenous', 'vein.small_saphenous', 'nerve.saphenous', 'nerve.sural']),
            LIMB_TISSUE],
        # where the cut lies and what it is seen from, and which muscle the enlarged piece is taken from
        'where': {'vi': 'Bên trái: lát cắt ngang qua 1/3 giữa cẳng chân phải, nhìn từ dưới lên; phía trước ở trên, xương chày ở bên phải. Bên phải: một mẩu ở bờ trước cơ chày trước của chính lát cắt này, được vẽ lớn gấp khoảng %s lần kích thước thật.',
                  'en': 'Left: a transverse section through the middle third of the right leg, seen from below; anterior is at the top and the tibia is on the right. Right: a piece from the anterior border of tibialis anterior in this same section, drawn at about %s times life size.'},
        # muscles of these groups that the slice does not meet: their group's card says so
        'missed': {'bc_leg_anterior_compartment': {'vi': 'Cơ mác ba nằm thấp hơn lát cắt này nên không có trong hình.', 'en': 'Fibularis tertius lies below the level of this section and is not shown.'},
                   'bc_leg_posterior_deep': {'vi': 'Cơ khoeo nằm cao hơn lát cắt này nên không có trong hình.', 'en': 'Popliteus lies above the level of this section and is not shown.'}},
        'more': {
            'muscle.gastrocnemius': {'vi': 'Lát cắt đi qua phần dưới của cả hai đầu cơ: đầu trong ở bên phải hình, đầu ngoài ở bên trái; đường nhạt giữa hai đầu là màng ngoài cơ của hai đầu này.',
                                     'en': 'The section passes through the lower part of both heads of the muscle: the medial head on the right of the picture and the lateral head on the left; the pale line between them is their epimysium.'}},
    },
    'cut_leg_upper': {
        'limb': 'lower_limb', 'home': 'lower_limb', 'label': {'vi': 'Thiết đồ ngang 1/3 trên cẳng chân', 'en': 'Cross-section of the upper third of the leg'},
        'groups': [
            ('bc_leg_bones', ('Xương và màng gian cốt', 'Bones and interosseous membrane'), ['tibia', 'fibula', 'bc_yellow_marrow', 'lig.interosseous_membrane_leg']),
            ('bc_leg_anterior_compartment', ('Khu cẳng chân trước', 'Anterior compartment of the leg'),
             ['muscle.tibialis_anterior', 'muscle.extensor_digitorum_longus', 'artery.anterior_tibial', 'vein.anterior_tibial', 'nerve.deep_fibular']),
            ('bc_leg_lateral_compartment', ('Khu cẳng chân ngoài', 'Lateral compartment of the leg'), ['muscle.fibularis_longus', 'nerve.superficial_fibular']),
            # (the nerve of the skin that still runs under the fascia here, between the two heads of gastrocnemius)
            ('bc_leg_posterior_superficial', ('Vùng cẳng chân sau: lớp nông', 'Posterior compartment of the leg: superficial layer'),
             ['muscle.gastrocnemius', 'muscle.soleus', 'muscle.plantaris', 'nerve.medial_sural_cutaneous']),
            ('bc_leg_posterior_deep', ('Vùng cẳng chân sau: lớp sâu', 'Posterior compartment of the leg: deep layer'),
             ['muscle.tibialis_posterior', 'muscle.flexor_digitorum_longus', 'artery.posterior_tibial', 'vein.posterior_tibial', 'nerve.tibial', 'artery.fibular', 'vein.fibular']),
            ('bc_leg_fascia', ('Mạc, vách gian cơ và mô liên kết', 'Fascia, septa and connective tissue'),
             ['bc_crural_fascia', 'bc_anterior_intermuscular_septum_leg', 'bc_posterior_intermuscular_septum_leg', 'bc_transverse_intermuscular_septum_leg', 'bc_loose_connective_tissue']),
            ('bc_limb_skin', ('Da và mô dưới da', 'Skin and subcutaneous tissue'),
             ['bc_subcutaneous_tissue', 'bc_skin', 'vein.great_saphenous', 'vein.small_saphenous', 'nerve.saphenous', 'nerve.lateral_sural_cutaneous', 'nerve.common_fibular']),
            LIMB_TISSUE],
        'where': {'vi': 'Bên trái: lát cắt ngang qua 1/3 trên cẳng chân phải, nhìn từ dưới lên; phía trước ở trên, xương chày ở bên phải. Bên phải: một mẩu ở bờ trước cơ chày trước của chính lát cắt này, được vẽ lớn gấp khoảng %s lần kích thước thật.',
                  'en': 'Left: a transverse section through the upper third of the right leg, seen from below; anterior is at the top and the tibia is on the right. Right: a piece from the anterior border of tibialis anterior in this same section, drawn at about %s times life size.'},
        'missed': {'bc_leg_anterior_compartment': {'vi': 'Cơ duỗi ngón chân cái dài và cơ mác ba nằm thấp hơn lát cắt này nên không có trong hình.',
                                                   'en': 'Extensor hallucis longus and fibularis tertius lie below the level of this section and are not shown.'},
                   'bc_leg_lateral_compartment': {'vi': 'Cơ mác ngắn nằm thấp hơn lát cắt này nên không có trong hình.', 'en': 'Fibularis brevis lies below the level of this section and is not shown.'},
                   'bc_leg_posterior_deep': {'vi': 'Cơ khoeo nằm cao hơn và cơ gấp ngón chân cái dài nằm thấp hơn lát cắt này nên không có trong hình.',
                                             'en': 'Popliteus lies above and flexor hallucis longus below the level of this section; neither is shown.'}},
        # what this level shows of a part that its card does not say: put before the part's note
        'more': {
            'muscle.gastrocnemius': {'vi': 'Lát cắt đi qua cả hai đầu của cơ: đầu trong ở bên phải hình, đầu ngoài ở bên trái; đường nhạt giữa hai đầu là màng ngoài cơ của hai đầu này.',
                                     'en': 'The section passes through both heads of the muscle: the medial head on the right of the picture and the lateral head on the left; the pale line between them is their epimysium.'},
            'nerve.medial_sural_cutaneous': {'vi': 'Trong hình, thần kinh nằm dưới mạc nông cẳng chân, trong rãnh giữa hai đầu cơ bụng chân; vị trí của thần kinh so với mạc chỉ là gần đúng.',
                                             'en': 'In this view the nerve lies deep to the deep fascia of the leg, in the groove between the two heads of gastrocnemius; its position relative to the fascia is approximate.'},
            'nerve.lateral_sural_cutaneous': {'vi': 'Trong hình, thần kinh nằm trong mô dưới da; vị trí của thần kinh so với mạc chỉ là gần đúng.',
                                              'en': 'In this view the nerve lies in the subcutaneous tissue; its position relative to the fascia is approximate.'},
            'nerve.common_fibular': {'vi': 'Ở mức này lát cắt chỉ đi qua nhánh nối mác của thần kinh mác chung, nằm trong mô dưới da ở mặt sau bắp chân; thân của thần kinh nằm cao hơn lát cắt này. Vị trí của nhánh so với mạc chỉ là gần đúng.',
                                     'en': 'At this level the section passes only through the sural communicating branch of the common fibular nerve, in the subcutaneous tissue of the posterior aspect of the calf; the trunk of the nerve lies above the level of this section. The position of the branch relative to the fascia is approximate.'}},
        # parts of which the slice meets only a branch: See inside on their card does not open this view
        'only_branch': ['nerve.common_fibular'],
    },
    'cut_leg_lower': {
        'limb': 'lower_limb', 'home': 'lower_limb', 'label': {'vi': 'Thiết đồ ngang 1/3 dưới cẳng chân', 'en': 'Cross-section of the lower third of the leg'},
        'groups': [
            ('bc_leg_bones', ('Xương và màng gian cốt', 'Bones and interosseous membrane'), ['tibia', 'fibula', 'bc_yellow_marrow', 'lig.interosseous_membrane_leg']),
            ('bc_leg_anterior_compartment', ('Khu cẳng chân trước', 'Anterior compartment of the leg'),
             ['muscle.tibialis_anterior', 'muscle.extensor_digitorum_longus', 'muscle.extensor_hallucis_longus', 'artery.anterior_tibial', 'vein.anterior_tibial', 'nerve.deep_fibular']),
            ('bc_leg_lateral_compartment', ('Khu cẳng chân ngoài', 'Lateral compartment of the leg'), ['muscle.fibularis_longus', 'muscle.fibularis_brevis']),
            ('bc_leg_posterior_superficial', ('Vùng cẳng chân sau: lớp nông', 'Posterior compartment of the leg: superficial layer'),
             ['muscle.soleus', 'muscle.calcaneal_tendon', 'muscle.plantaris']),
            ('bc_leg_posterior_deep', ('Vùng cẳng chân sau: lớp sâu', 'Posterior compartment of the leg: deep layer'),
             ['muscle.tibialis_posterior', 'muscle.flexor_digitorum_longus', 'muscle.flexor_hallucis_longus', 'artery.posterior_tibial', 'vein.posterior_tibial', 'nerve.tibial', 'artery.fibular', 'vein.fibular']),
            ('bc_leg_fascia', ('Mạc, vách gian cơ và mô liên kết', 'Fascia, septa and connective tissue'),
             ['bc_crural_fascia', 'bc_anterior_intermuscular_septum_leg', 'bc_posterior_intermuscular_septum_leg', 'bc_transverse_intermuscular_septum_leg', 'bc_loose_connective_tissue']),
            # (the nerve of the lateral group has come out through the fascia here: it lies under the skin)
            ('bc_limb_skin', ('Da và mô dưới da', 'Skin and subcutaneous tissue'),
             ['bc_subcutaneous_tissue', 'bc_skin', 'vein.great_saphenous', 'vein.small_saphenous', 'nerve.saphenous', 'nerve.sural', 'nerve.superficial_fibular']),
            LIMB_TISSUE],
        'where': {'vi': 'Bên trái: lát cắt ngang qua 1/3 dưới cẳng chân phải, nhìn từ dưới lên; phía trước ở trên, xương chày ở bên phải. Bên phải: một mẩu ở bờ trước cơ chày trước của chính lát cắt này, được vẽ lớn gấp khoảng %s lần kích thước thật.',
                  'en': 'Left: a transverse section through the lower third of the right leg, seen from below; anterior is at the top and the tibia is on the right. Right: a piece from the anterior border of tibialis anterior in this same section, drawn at about %s times life size.'},
        'missed': {'bc_leg_anterior_compartment': {'vi': 'Cơ mác ba nằm thấp hơn lát cắt này nên không có trong hình.', 'en': 'Fibularis tertius lies below the level of this section and is not shown.'},
                   'bc_leg_posterior_superficial': {'vi': 'Cơ bụng chân nằm cao hơn lát cắt này nên không có trong hình.', 'en': 'Gastrocnemius lies above the level of this section and is not shown.'},
                   'bc_leg_posterior_deep': {'vi': 'Cơ khoeo nằm cao hơn lát cắt này nên không có trong hình.', 'en': 'Popliteus lies above the level of this section and is not shown.'}},
        # (the tendon is a part of its own: its face is pale all through, and it has no bundles)
        'notes': {'muscle.calcaneal_tendon': {'vi': 'Trong hình, mặt cắt của gân có màu nhạt; ở mức này gân nằm ngay sau cơ dép.',
                                              'en': "In this view the cut surface of the tendon is pale; at this level the tendon lies directly behind soleus."},
                  # (the deep muscles reach past the medial border of the tibia here: the sheet over them ends on the deep fascia)
                  'bc_transverse_intermuscular_septum_leg': {
                      'vi': 'Trong hình, vị trí và độ dày của mạc này chỉ là gần đúng; ở phía xương mác, mạc được vẽ nối vào vách gian cơ sau cẳng chân, còn ở phía trong thì nối vào mạc nông cẳng chân.',
                      'en': 'In this view, the position and the thickness of this fascia are approximate; on the fibular side it is drawn joining the posterior intermuscular septum, and on the medial side joining the deep fascia of the leg.'}},
        'more': {
            'nerve.superficial_fibular': {'vi': 'Trong hình, thần kinh nằm trong mô dưới da; vị trí của thần kinh so với mạc chỉ là gần đúng.',
                                          'en': 'In this view the nerve lies in the subcutaneous tissue; its position relative to the fascia is approximate.'}},
    },
    'cut_thigh_mid': {
        'limb': 'lower_limb', 'home': 'lower_limb', 'label': {'vi': 'Thiết đồ ngang 1/3 giữa đùi', 'en': 'Cross-section of the middle third of the thigh'},
        'groups': [
            ('bc_thigh_bone', ('Xương', 'Bone'), ['femur', 'bc_yellow_marrow']),
            ('bc_thigh_anterior_compartment', ('Khu đùi trước', 'Anterior compartment of the thigh'),
             ['muscle.rectus_femoris', 'muscle.vastus_lateralis', 'muscle.vastus_intermedius', 'muscle.vastus_medialis', 'muscle.sartorius', 'bc_adductor_canal',
              'artery.femoral', 'vein.femoral', 'nerve.saphenous', 'nerve.femoral', 'artery.lateral_circumflex_femoral']),
            ('bc_thigh_medial_compartment', ('Khu đùi trong', 'Medial compartment of the thigh'),
             ['muscle.adductor_longus', 'muscle.adductor_magnus', 'muscle.gracilis', 'nerve.obturator', 'artery.deep_femoral', 'vein.deep_femoral']),
            ('bc_thigh_posterior_compartment', ('Vùng đùi sau', 'Posterior compartment of the thigh'),
             ['muscle.biceps_femoris', 'muscle.short_head_of_biceps_femoris', 'muscle.semitendinosus', 'muscle.semimembranosus', 'nerve.sciatic', 'nerve.posterior_femoral_cutaneous']),
            ('bc_thigh_fascia', ('Mạc, vách gian cơ và mô liên kết', 'Fascia, septa and connective tissue'),
             ['bc_fascia_lata', 'muscle.iliotibial_tract', 'bc_lateral_intermuscular_septum_thigh', 'bc_medial_intermuscular_septum_thigh', 'bc_posterior_intermuscular_septum_thigh',
              'bc_anteromedial_intermuscular_septum', 'bc_loose_connective_tissue']),
            ('bc_limb_skin', ('Da và mô dưới da', 'Skin and subcutaneous tissue'), ['bc_subcutaneous_tissue', 'bc_skin', 'vein.great_saphenous', 'nerve.lateral_femoral_cutaneous']),
            LIMB_TISSUE],
        'where': {'vi': 'Bên trái: lát cắt ngang qua 1/3 giữa đùi phải, nhìn từ dưới lên; phía trước ở trên, mặt trong đùi ở bên phải. Bên phải: một mẩu ở bờ trước cơ thẳng đùi của chính lát cắt này, được vẽ lớn gấp khoảng %s lần kích thước thật.',
                  'en': 'Left: a transverse section through the middle third of the right thigh, seen from below; anterior is at the top and the medial side of the thigh is on the right. Right: a piece from the anterior border of rectus femoris in this same section, drawn at about %s times life size.'},
        'missed': {'bc_thigh_medial_compartment': {'vi': 'Cơ khép ngắn nằm cao hơn lát cắt này nên không có trong hình.', 'en': 'Adductor brevis lies above the level of this section and is not shown.'}},
        # small parts that a picked view frames from close by (with the vessels and nerves, which every view frames so)
        'close': ['bc_adductor_canal', 'bc_anteromedial_intermuscular_septum'],
    },
    'cut_thigh_upper': {
        'limb': 'lower_limb', 'home': 'lower_limb', 'label': {'vi': 'Thiết đồ ngang 1/3 trên đùi', 'en': 'Cross-section of the upper third of the thigh'},
        'groups': [
            ('bc_thigh_bone', ('Xương', 'Bone'), ['femur', 'bc_yellow_marrow']),
            ('bc_thigh_anterior_compartment', ('Khu đùi trước', 'Anterior compartment of the thigh'),
             ['muscle.rectus_femoris', 'muscle.vastus_lateralis', 'muscle.vastus_intermedius', 'muscle.vastus_medialis', 'muscle.sartorius', 'bc_femoral_triangle',
              'artery.femoral', 'vein.femoral', 'nerve.saphenous', 'nerve.femoral', 'artery.lateral_circumflex_femoral']),
            ('bc_thigh_medial_compartment', ('Khu đùi trong', 'Medial compartment of the thigh'),
             ['muscle.pectineus', 'muscle.adductor_longus', 'muscle.adductor_brevis', 'muscle.adductor_magnus', 'muscle.gracilis', 'nerve.obturator', 'artery.deep_femoral', 'vein.deep_femoral']),
            ('bc_thigh_posterior_compartment', ('Vùng đùi sau', 'Posterior compartment of the thigh'),
             ['muscle.biceps_femoris', 'muscle.semitendinosus', 'muscle.semimembranosus', 'nerve.sciatic', 'nerve.posterior_femoral_cutaneous']),
            # (the lowest part of gluteus maximus reaches down into the thigh: the textbook's region of the buttock, with its own fascia)
            ('bc_gluteal_region', ('Vùng mông', 'Gluteal region'), ['muscle.gluteus_maximus', 'bc_gluteal_fascia']),
            ('bc_thigh_fascia', ('Mạc, vách gian cơ và mô liên kết', 'Fascia, septa and connective tissue'),
             ['bc_fascia_lata', 'muscle.iliotibial_tract', 'bc_medial_intermuscular_septum_thigh', 'bc_posterior_intermuscular_septum_thigh', 'bc_loose_connective_tissue']),
            ('bc_limb_skin', ('Da và mô dưới da', 'Skin and subcutaneous tissue'), ['bc_subcutaneous_tissue', 'bc_skin', 'vein.great_saphenous', 'nerve.lateral_femoral_cutaneous']),
            LIMB_TISSUE],
        'where': {'vi': 'Bên trái: lát cắt ngang qua 1/3 trên đùi phải, nhìn từ dưới lên; phía trước ở trên, mặt trong đùi ở bên phải. Bên phải: một mẩu ở bờ trước cơ thẳng đùi của chính lát cắt này, được vẽ lớn gấp khoảng %s lần kích thước thật.',
                  'en': 'Left: a transverse section through the upper third of the right thigh, seen from below; anterior is at the top and the medial side of the thigh is on the right. Right: a piece from the anterior border of rectus femoris in this same section, drawn at about %s times life size.'},
        'missed': {'bc_thigh_posterior_compartment': {'vi': 'Đầu ngắn cơ nhị đầu đùi nằm thấp hơn lát cắt này nên không có trong hình.', 'en': 'The short head of biceps femoris lies below the level of this section and is not shown.'},
                   'bc_gluteal_region': {'vi': 'Các cơ khác của vùng mông nằm cao hơn lát cắt này nên không có trong hình.', 'en': 'The other muscles of the gluteal region lie above the level of this section and are not shown.'}},
        # what this level alone draws round the models (a part's note here stands in place of the one that all levels share)
        'notes': {
            'bc_femoral_triangle': {'vi': 'Trong hình, tam giác đùi là khoảng mô liên kết thưa quanh động mạch đùi, tĩnh mạch đùi và thần kinh hiển, nằm dưới mạc đùi, giữa cơ may, cơ thẳng đùi, cơ lược và cơ khép dài; hình dạng của tam giác đùi chỉ là gần đúng. '
                                          'Cơ thắt lưng chậu bám tận vào mấu chuyển bé, cao hơn lát cắt này, nên không có trong hình.',
                                    'en': 'In this view the femoral triangle is the space of loose connective tissue around the femoral artery, the femoral vein and the saphenous nerve, deep to the fascia lata, between sartorius, rectus femoris, pectineus and adductor longus; its shape is approximate. '
                                          'Iliopsoas is inserted into the lesser trochanter, above the level of this section, and is not shown.'},
            'bc_gluteal_fascia': {'vi': 'Trong hình, mạc này bọc cơ mông lớn bằng hai lá: lá nông nằm ngay dưới mô dưới da, lá sâu lót mặt sâu của cơ; vị trí và độ dày của mạc chỉ là gần đúng.',
                                  'en': 'In this view the fascia encloses gluteus maximus between its two layers: the superficial layer lies immediately beneath the subcutaneous tissue and the deep layer lines the deep surface of the muscle; its position and thickness are approximate.'},
            'bc_fascia_lata': {'vi': 'Trong hình, độ dày của mạc chỉ là gần đúng. Ở chỗ cơ mông lớn, lớp mạc bọc ngoài là mạc nông vùng mông.',
                               'en': 'In this view, the thickness of the fascia is approximate. Over gluteus maximus the investing fascia is the gluteal fascia.'}},
        'more': {
            'muscle.adductor_magnus': {'vi': 'Mặt cắt của cơ gồm hai phần nằm sát nhau, vì mô hình của cơ có hai phần tách nhau ở mức này; đường nhạt giữa hai phần được vẽ như màng ngoài cơ.',
                                       'en': "The cut surface of the muscle is in two pieces that lie against each other, because the model of the muscle is in two parts at this level; the pale line between them is drawn like the epimysium of the muscle."}},
        'close': ['bc_femoral_triangle'],
    },
}
_report = json.load(open(os.path.join(HERE, 'models_report.json')))
_built = [_k for _k in LIMBS if os.path.exists(J('models', _k))]
# a card that only these views have is at home in the first of them that shows it; a muscle, vessel or nerve that several
# levels cut opens the view of the level that shows most of it (the largest cut face: models_report.json, "areas")
LIMB_HOME, _most = {}, {}
for _k in _built:
    for _c in (*_report[_k]['full']['parts'], *(_g[0] for _g in LIMBS[_k]['groups'])):
        LIMB_HOME.setdefault(_c, _k)
    for _c, _a in _report[_k]['full']['areas'].items():
        if _a > _most.get(_c, (0.0, None))[0] and _c not in LIMBS[_k].get('only_branch', ()):
            _most[_c] = (_a, _k)
for _k in _built:
    REGIONS.append({'sec': _k, 'label': LIMBS[_k]['label'], 'groups': [], 'shared': True, 'limb': LIMBS[_k], 'card': None, 'pick': True,
                    'cut_of': [_c + '_r' for _c in _report[_k]['full']['parts'] if _most.get(_c, (0.0, None))[1] == _k],
                    'home': LIMBS[_k]['home'], 'group': 'limbs', 'find': []})
# what else a view cuts open: the ligaments, the cartilages, the nerves and the tendon in it that are parts of the app too open
# it from their own cards. One that several views have opens the typical one of them, else the first
TYPICAL = [SPINE_HOME, 'cut_spine_c5_c6', ATLAS, RIB_HOME]
SOFT = re.compile(r'(lig|cart|cartilage|muscle|nerve|artery|vein)\.')
_live = {q['id'] for f in sorted(glob.glob(J('models', '*', 'manifest.json'))) if os.path.basename(os.path.dirname(f)) not in {c['sec'] for c in REGIONS} for q in read(f)['parts']}
_taken = {i for c in REGIONS for i in c['cut_of']}
for _c in sorted(REGIONS, key=lambda c: TYPICAL.index(c['sec']) if c['sec'] in TYPICAL else len(TYPICAL)):
    _all = list(_report[_c['sec']]['full']['parts'])
    _more = [i for p in _all if SOFT.match(p) for i in (p, p + '_r', p + '_l') if i in _live - _taken]
    _taken.update(_more)
    _c['cut_of'] = [*_c['cut_of'], *_more]
    # (opened from a part that is itself in the view, one among its neighbours, that part is picked there)
    _c['picked'] = [p for p in _all if (_c.get('pick') or SOFT.match(p)) and {p, p + '_r', p + '_l'} & set(_c['cut_of'])]
# the ligaments of these views (and the kneecap's cartilage and the end of the quadriceps tendon) are the own parts of their
# layers: their cards and facts are copied from there at every build, so that both places say the same; their rows in the
# index and their other names stay the layer's
LIGAMENTS = {'cut_spine': ('vertebral_column_ligaments',), 'cut_sacrum': ('pelvis_ligaments',), 'cut_patella': ('lower_limb_ligaments', 'lower_limb_joint_cartilages', 'lower_limb_muscles')}
# (the jaw's canal and the sinus of the teeth's views are spaces of the skull: the same, with the colours they have here)
SPACES = {'space.mandibular_canal': ('#3E9C74', '#3E9C74'), 'space.maxillary_sinus': ('#3E9C74', '#3E9C74')}
HOME_OF = {'spine': SPINE_HOME, 'patella': 'cut_patella', 'chest': CHEST_HOME, 'rib': RIB_HOME, 'wrist': 'cut_wrist',
           'ankle': 'cut_ankle', 'midfoot': 'cut_midfoot'}      # (the home of the cards that only these views have, by the group in PARTS)
# what a view's parts are apart from bone tissue: the classes of the ligament layer and of the muscles' tendons
CLASSES = {'cut_patella': ({'bone': {'en': 'Bone tissue', 'vi': 'Mô xương'}, 'cartilage': {'en': 'Cartilages', 'vi': 'Sụn'}, 'tendon': {'en': 'Tendons', 'vi': 'Gân'}, 'ligament': {'en': 'Ligaments', 'vi': 'Dây chằng'}},
                           {'muscle.quadriceps_tendon': 'tendon', 'lig.patellar': 'ligament', 'cart.patella': 'cartilage'})}
YELLOW = {'lig.ligamenta_flava': '#DDC57A'}     # (its colour in life; the ligament layer draws all ligaments in one tone)
# research facts not used, and why (owner's rules)
SKIP_FACTS = {
    # name things the model does not draw (nothing card-only)
    'f.bc_canal_vessels.nerves': 'nerve fibres are not drawn',
    'f.bc_diploic_vein.drainage': 'dural venous sinuses and emissary veins are not drawn',
    'f.bc_dura_mater.sinuses': 'dural venous sinuses are not drawn',
}
KIND = {'origin': 'structure'}
# parts drawn bigger than in life so they can be seen: the card says so (coordinator/owner rule 2026-12-17: every inside
# view accurate; enlargements stated)
WIDE = {'vi': 'Trên xương đùi, phần này được vẽ dày hơn thực tế để dễ nhìn.',
        'en': 'On the femur this is drawn thicker than in life so that it can be seen.'}
WIDE_HERE = {'vi': 'Phần này được vẽ dày hơn thực tế để dễ nhìn.', 'en': 'This is drawn thicker than in life so that it can be seen.'}
PIECE_NOTE = {'vi': 'Hình bên cạnh là một mẩu xương của chính mặt cắt này, được vẽ lớn gấp khoảng 10 lần kích thước thật.',
              'en': 'Beside the halves, a piece from this same cut is drawn at about 10 times life size.'}
SPONGY_HERE = {'vi': 'Các bè xương được vẽ to và thưa hơn thực tế khoảng 3 lần để dễ nhìn.',
               'en': 'The trabeculae are drawn about 3 times thicker and more widely spaced than in life so that they can be seen.'}
# the finger and toe bones are themselves drawn 3 times larger, so their trabeculae come out about as thick as real ones
# (0.16 mm; measured 0.11-0.19 mm) but about 3 times further apart (1.3 mm; measured about 2.4 per mm): facts_research_4.json
SPONGY_RAY = {'vi': 'Các bè xương được vẽ thưa hơn thực tế khoảng 3 lần để dễ nhìn.',
              'en': 'The trabeculae are drawn about 3 times more widely spaced than in life so that they can be seen.'}
RAY_NOTE = {'vi': 'Các xương trong hình được vẽ lớn gấp khoảng 3 lần kích thước thật và tách rời nhau.',
            'en': 'The bones in this view are drawn at about 3 times life size and set apart from one another.'}
END_NOTE = {'vi': 'Hình bên cạnh là một đầu xương của chính mặt cắt này, được vẽ lớn gấp khoảng 3 lần kích thước thật.',
            'en': 'Beside the halves, one end of the bone from this same cut is drawn at about 3 times life size.'}
# the clavicle is cut in the plane of its S-curve, unlike the other long bones: every card says which half is which
HALVES_NOTE = {'vi': 'Xương đòn được cắt dọc theo chiều cong hình chữ S của xương: nửa trên của xương nằm ở phía trên hình, nửa dưới nằm ở phía dưới.',
               'en': 'The clavicle is cut longitudinally along its S-shaped curve: the upper half of the bone is at the top of the picture, the lower half at the bottom.'}
BLOCK = {'vi': 'Khối xương đặc được vẽ lớn gấp khoảng 90 lần kích thước thật.',
         'en': 'The block of compact bone is drawn at about 90 times life size.'}
SCALE_NOTE = {
    'bc_spongy_bone': {'vi': 'Trên xương đùi, các bè xương được vẽ to và thưa hơn thực tế khoảng 3 lần để dễ nhìn.',
                       'en': 'On the femur the trabeculae are drawn about 3 times thicker and more widely spaced than in life so that they can be seen.'},
    'bc_periosteum': WIDE, 'bc_endosteum': WIDE, 'bc_epiphyseal_line': WIDE,
    'bc_compact_bone_model': BLOCK,
}
# what the drawing sets approximately in a long bone (heights of the growth lines are averages read off scans and X-rays of
# other people, the zones' borders are not given by any source: facts_research_3.json and _4.json): the card says so
APPROX = {
    'bc_epiphyseal_line': {'vi': 'Trong hình, vị trí của đường này chỉ là gần đúng.', 'en': 'In this view, the position of this line is approximate.'},
    'bc_epiphysis': {'vi': 'Trong hình, ranh giới giữa đầu xương và hành xương chỉ là gần đúng.',
                     'en': 'In this view, the boundary between the epiphysis and the metaphysis is approximate.'},
    'bc_metaphysis': {'vi': 'Trong hình, ranh giới của hành xương chỉ là gần đúng.', 'en': 'In this view, the boundaries of the metaphysis are approximate.'},
    'bc_diaphysis': {'vi': 'Trong hình, ranh giới giữa thân xương và hành xương chỉ là gần đúng.',
                     'en': 'In this view, the boundary between the diaphysis and the metaphysis is approximate.'},
    'bc_marrow_cavity': {'vi': 'Trong hình, chiều dài của ổ tủy chỉ là gần đúng.', 'en': 'In this view, the length of the marrow cavity is approximate.'},
}
CART_APPROX = {'vi': 'Trong hình, độ dày của sụn chỉ là gần đúng.', 'en': 'In this view, the thickness of the cartilage is approximate.'}


def approx(cid, cfg):
    """The sentence that says what is only approximate in this view's drawing of a part, or None."""
    if cfg.get('ray'):
        # no measurements were found of the walls and cavities of the tip bones, nor of the lesser toes' middle bones
        bones = ('đốt giữa và đốt xa', 'middle and distal phalanges') if cfg['sec'][:9] == 'cut_foot_' and cfg['sec'] != 'cut_foot_1' else ('đốt xa', 'distal phalanx')
        if cid == 'bc_compact_bone':
            return {'vi': f'Trong hình, độ dày của xương đặc ở {bones[0]} chỉ là gần đúng.', 'en': f'In this view, the thickness of the compact bone in the {bones[1]} is approximate.'}
        if cid == 'bc_marrow_cavity':
            if cfg['sec'] == 'cut_foot_5':        # (the little toe's middle bone has no cavity)
                bones = ('đốt xa', 'distal phalanx')
            return {'vi': f'Trong hình, chiều dài của ổ tủy và độ rộng của ổ tủy ở {bones[0]} chỉ là gần đúng.',
                    'en': f'In this view, the length of the marrow cavity, and its width in the {bones[1]}, are approximate.'}
    if cid == 'bc_articular_cartilage' and (cfg.get('ray') or cfg['sec'] in ('cut_fibula', 'cut_ulna', 'cut_clavicle')):
        return CART_APPROX
    if cid == 'bc_compact_bone' and cfg['sec'] == 'cut_clavicle':
        return {'vi': 'Trong hình, độ dày của xương đặc chỉ là gần đúng.', 'en': 'In this view, the thickness of the compact bone is approximate.'}
    return APPROX.get(cid)


# the spine's views: what stands where, with the scale of the enlarged piece, on every card; and what is drawn otherwise than
# real or only approximately (facts_research_5.json, "measures")
def spine_note(cid, cfg, times):
    upper = SPINE.index(cfg['spine'][0])
    marked = lambda nvi, nen: {'vi': f'Trong hình, {nvi} được đánh dấu bằng đường kẻ có vạch ở hai đầu.', 'en': f'In this view {nen} marked by a line with a bar at each end.'}
    rough = {'vi': 'Trong hình, độ dày của dây chằng chỉ là gần đúng.', 'en': 'In this view, the thickness of the ligament is approximate.'}
    membrane = {'vi': 'Trong hình, độ dày của màng chỉ là gần đúng.', 'en': 'In this view, the thickness of the membrane is approximate.'}
    capsule = {'vi': 'Trong hình, độ dày của bao khớp chỉ là gần đúng.', 'en': 'In this view, the thickness of the capsule is approximate.'}
    own = {
        'bc_compact_bone': {'vi': 'Trong hình, độ dày của xương đặc chỉ là gần đúng.', 'en': 'In this view, the thickness of the compact bone is approximate.'},
        'bc_spongy_bone': {'vi': 'Các bè xương được vẽ to và thưa hơn thực tế để dễ nhìn.', 'en': 'The trabeculae are drawn thicker and more widely spaced than in life so that they can be seen.'},
        'bc_basivertebral_vein': {'vi': 'Trong hình, đường đi của các nhánh tĩnh mạch chỉ là gần đúng.', 'en': 'In this view, the course of the branches of the veins is approximate.'},
        'bc_vertebral_canal': marked('ống sống', 'the canal is'), 'bc_sacral_canal': marked('ống cùng', 'the canal is'), 'bc_sacral_hiatus': marked('lỗ cùng', 'the hiatus is'),
        'bc_anterior_sacral_foramina': marked('mỗi lỗ', 'each opening is'), 'bc_posterior_sacral_foramina': marked('mỗi lỗ', 'each opening is'),
        'bc_sacral_disc_remains': {'vi': 'Phần đĩa gian đốt sống còn lại nhiều hay ít tùy từng người; trong hình, kích thước của phần này chỉ là gần đúng.', 'en': 'The extent of the remnant varies between individuals; in this view its size is approximate.'},
        'bc_anulus_fibrosus': {'vi': 'Các lá sợi được vẽ dày hơn và ít hơn thực tế để dễ nhìn.', 'en': 'The lamellae are drawn thicker and fewer than in life so that they can be seen.'},
        'bc_articular_cartilage': CART_APPROX,
        'lig.anterior_longitudinal': rough, 'lig.posterior_longitudinal': rough, 'lig.interspinous': rough, 'lig.nuchal': rough,
        **{'lig.' + k: rough for k in ('transverse_atlas', 'cruciform_longitudinal', 'alar', 'apical_dens', 'lateral_atlanto_occipital',
                                       'anterior_sacrococcygeal', 'deep_posterior_sacrococcygeal', 'superficial_posterior_sacrococcygeal')},
        **{'lig.' + k: membrane for k in ('anterior_atlanto_occipital', 'posterior_atlanto_occipital', 'anterior_atlantoaxial', 'posterior_atlantoaxial')},
        **{'lig.' + k: capsule for k in ('atlanto_occipital_capsule', 'lateral_atlantoaxial_capsule', 'zygapophysial_capsules')},
    }
    if upper < SPINE.index('l1'):               # (measured in the lumbar spine only)
        own['bc_nucleus_pulposus'] = {'vi': 'Trong hình, kích thước của nhân tủy chỉ là gần đúng.', 'en': 'In this view, the size of the nucleus pulposus is approximate.'}
    k = f'{times:g}' if times else ''
    if cfg['sec'] == 'cut_sacrum':
        where = {'vi': 'Bên trái: cắt dọc ở đường giữa. Bên phải: cắt ngang qua đôi lỗ đầu tiên của xương cùng, nhìn từ trên xuống.',
                 'en': 'Left: a median section. Right: a transverse section through the first pair of sacral foramina, seen from above.'}
    elif cfg['sec'] == ATLAS:
        where = {'vi': 'Phía trên: cắt dọc ở đường giữa (trái) và cắt ngang qua răng đốt trục, nhìn từ trên xuống (phải). Phía dưới: cắt đứng ngang qua răng đốt trục, nhìn từ phía trước (trái), và phần giữa của mặt cắt ngang, được vẽ lớn gấp khoảng ' + k.replace('.', ',') + ' lần kích thước thật (phải).',
                 'en': f'Top: a median section (left) and a transverse section through the dens, seen from above (right). Bottom: a frontal section through the dens, seen from the front (left), and the middle of the transverse section, drawn at about {k} times life size (right).'}
    elif cfg['spine'][1] == 's1':               # (the sacrum is long: the enlarged piece stands under the cut across)
        where = {'vi': 'Bên trái: cắt dọc ở đường giữa. Bên phải, ở trên: cắt ngang qua đĩa, nhìn từ trên xuống; ở dưới: vòng sợi ở phần trước của đĩa, được vẽ lớn gấp khoảng ' + k.replace('.', ',') + ' lần kích thước thật.',
                 'en': f"Left: a median section. Right, at the top: a transverse section through the disc, seen from above; below it, the anulus fibrosus in the anterior part of the disc, drawn at about {k} times life size."}
    else:
        where = {'vi': 'Bên trái: cắt dọc ở đường giữa. Bên phải: cắt ngang qua đĩa, nhìn từ trên xuống. Phía dưới: vòng sợi ở phần trước của đĩa, được vẽ lớn gấp khoảng ' + k.replace('.', ',') + ' lần kích thước thật.',
                 'en': f"Left: a median section. Right: a transverse section through the disc, seen from above. Below: the anulus fibrosus in the anterior part of the disc, drawn at about {k} times life size."}
    return {q: (own[cid][q] + ' ' if cid in own else '') + where[q] for q in ('vi', 'en')}


def patella_note(cid):
    own = {
        'bc_compact_bone': {'vi': 'Trong hình, độ dày của xương đặc ở nền, ở đỉnh và ở hai bờ xương chỉ là gần đúng.',
                            'en': 'In this view, the thickness of the compact bone at the base, at the apex and at the two borders is approximate.'},
        'bc_spongy_bone': {'vi': 'Các bè xương được vẽ to và thưa hơn thực tế để dễ nhìn.', 'en': 'The trabeculae are drawn thicker and more widely spaced than in life so that they can be seen.'},
        'muscle.quadriceps_tendon': {'vi': 'Trong hình chỉ có phần cuối của gân; độ dày của lớp sợi ở mặt trước xương chỉ là gần đúng.',
                                     'en': 'Only the terminal part of the tendon is shown; the thickness of the layer of fibres on the anterior surface of the bone is approximate.'},
        'lig.patellar': {'vi': 'Trong hình chỉ có phần trên của dây chằng.', 'en': 'Only the upper part of the ligament is shown.'},
    }
    where = {'vi': 'Bên trái: cắt dọc, mặt trước của xương ở bên trái. Bên phải: cắt ngang ở khoảng giữa chiều cao, nhìn từ trên xuống, mặt trước của xương ở phía trên.',
             'en': 'Left: a longitudinal section, with the anterior surface of the bone on the left. Right: a transverse section at about mid-height, seen from above, with the anterior surface of the bone at the top.'}
    return {q: (own[cid][q] + ' ' if cid in own else '') + where[q] for q in ('vi', 'en')}


def sternum_note(cid, times):
    marked = lambda nvi, nen: {'vi': f'Trong hình, {nvi} được đánh dấu bằng đường kẻ có vạch ở hai đầu, bên cạnh hình ở giữa.', 'en': f'In this view {nen} is marked by a line with a bar at each end, beside the picture in the middle.'}
    end = {'vi': 'Trong hình chỉ có đoạn sụn sườn gần xương ức.', 'en': 'Only the part of the cartilage next to the sternum is shown.'}
    own = {
        'manubrium': marked('cán ức', 'the manubrium'), 'sternum_body': marked('thân ức', 'the body'), 'xiphoid_process': marked('mỏm mũi kiếm', 'the xiphoid process'),
        'bc_compact_bone': {'vi': 'Trong hình, độ dày của xương đặc chỉ là gần đúng.', 'en': 'In this view, the thickness of the compact bone is approximate.'},
        'bc_spongy_bone': {'vi': 'Các bè xương được vẽ to và thưa hơn thực tế để dễ nhìn.', 'en': 'The trabeculae are drawn thicker and more widely spaced than in life so that they can be seen.'},
        'bc_manubriosternal_fibrocartilage': CART_APPROX, 'bc_articular_cartilage': CART_APPROX, 'bc_xiphisternal_cartilage': CART_APPROX, 'cart.costal_notches': CART_APPROX,
        'cart.clavicular_notch': {'vi': CART_APPROX['vi'] + ' Xương đòn không có trong hình. Khi chọn phần này, hình xoay ra mặt sau. Nhìn từ phía trước, các hình như sau.',
                                  'en': CART_APPROX['en'] + ' The clavicle is not shown. When this part is selected, the view turns to the posterior surface. Seen from the front, the pictures are as follows.'},
        'bc_sternocostal_cavity': {'vi': 'Trong hình, ổ khớp được vẽ rộng hơn thực tế để dễ nhìn.', 'en': 'In this view the cavity is drawn wider than in life so that it can be seen.'},
        'bc_sternocostal_capsule': {'vi': 'Trong hình, độ dày và chỗ bám của bao khớp chỉ là gần đúng.', 'en': 'In this view, the thickness of the capsule and its lines of attachment are approximate.'},
        'lig.intra_articular_sternocostal': {'vi': 'Trong hình, độ dày của dây chằng chỉ là gần đúng.', 'en': 'In this view, the thickness of the ligament is approximate.'},
        **{f'cartilage.costal_{i}': end for i in range(1, 8)},
    }
    where = {'vi': f'Bên trái: cắt đứng ngang qua giữa bề dày của xương ức, nửa sau nhìn từ phía trước. Ở giữa: cắt dọc ở đường giữa, mặt trước của xương ở bên trái. Bên phải, được vẽ lớn gấp khoảng {times:g} lần kích thước thật: ở trên là khớp của sụn sườn II bên trái; ở dưới là thân ức cắt ngang ở khoang gian sườn II, nhìn từ trên xuống, mặt trước ở phía trên.',
             'en': f"Left: a frontal section through the middle of the thickness of the sternum, the posterior half seen from the front. Middle: a median section, with the anterior surface of the bone on the left. Right, drawn at about {times:g} times life size: at the top, the joint of the left second costal cartilage; at the bottom, the body of the sternum cut transversely at the level of the second intercostal space, seen from above, with its anterior surface at the top."}
    return {q: (own[cid][q] + ' ' if cid in own else '') + where[q] for q in ('vi', 'en')}


def sternum_frame(ids, boxes):
    """What the picture shows of a picked part (view.partBox) and from where: the bones beside their marks, the thin layers of
    the joints on the enlarged one, the cartilages on the cut that shows all of them."""
    bx = {k: np.reshape(v, (2, 3)) for k, v in boxes.items()}
    both = lambda *q: np.array([np.min([b[0] for b in q], 0), np.max([b[1] for b in q], 0)])
    def part(b, lo, hi):                         # (of its height, from below)
        out = b.copy()
        out[:, 1] = b[0, 1] + np.array([lo, hi]) * (b[1, 1] - b[0, 1])
        return out
    pair = both(bx['frontal'], bx['half'])
    frame = {p: both(*bx.values()) for p in ids}
    frame.update({p: pair for p in ('manubrium', 'sternum_body', 'xiphoid_process')})
    frame.update({p: bx['joint'] for p in ('bc_manubriosternal_fibrocartilage', 'bc_articular_cartilage', 'cart.costal_notches', 'bc_sternocostal_cavity', 'bc_sternocostal_capsule', 'lig.intra_articular_sternocostal')})
    frame.update({f'cartilage.costal_{i}': bx['frontal'] for i in range(1, 8)})
    frame['cartilage.costal_2'] = both(part(bx['frontal'], 0.5, 1), bx['joint'])
    frame['bc_xiphisternal_cartilage'] = part(pair, 0, 0.4)
    frame['cart.clavicular_notch'] = part(pair, 0.7, 1)
    return {p: np.round(b, 4).ravel().tolist() for p, b in frame.items()}, {'cart.clavicular_notch': 'back'}


RIB_SEATS = ('cart.heads_of_ribs', 'cart.tubercles_of_ribs')        # (both lie under the rib as it is laid out here: seen from behind)


def rib_note(cid, n, times):
    own = {
        'bc_compact_bone': {'vi': 'Trong hình, độ dày của xương đặc chỉ là gần đúng.', 'en': 'In this view, the thickness of the compact bone is approximate.'},
        'bc_spongy_bone': {'vi': 'Các bè xương được vẽ to và thưa hơn thực tế để dễ nhìn.', 'en': 'The trabeculae are drawn thicker and more widely spaced than in life so that they can be seen.'},
        'bc_periosteum': {'vi': 'Màng xương chỉ được vẽ ở hình phóng to; độ dày của màng xương chỉ là gần đúng.', 'en': 'The periosteum is drawn only where the view is enlarged; its thickness is approximate.'},
        'bc_perichondrium': {'vi': 'Màng sụn chỉ được vẽ ở hình phóng to; độ dày của màng sụn chỉ là gần đúng.', 'en': 'The perichondrium is drawn only where the view is enlarged; its thickness is approximate.'},
        'bc_costochondral_joint': {'vi': 'Trong hình, độ lõm của đầu trước xương sườn chỉ là gần đúng.', 'en': 'In this view, the depth of the depression at the anterior end of the rib is approximate.'},
        **{k: {'vi': CART_APPROX['vi'] + ' Các đốt sống không có trong hình. Khi chọn phần này, hình lật sang mặt dưới của xương sườn. Ở phía mặt cắt, các hình như sau.',
               'en': CART_APPROX['en'] + ' The vertebrae are not shown. When this part is selected, the view turns to the inferior surface of the rib. On the side of the cut, the pictures are as follows.'} for k in RIB_SEATS},
        **{k: {'vi': 'Các đốt sống không có trong hình.', 'en': 'The vertebrae are not shown.'} for k in ('lgg.costovertebral', 'lgg.costotransverse')},
        'bc_costal_groove': {'vi': 'Trong hình, rãnh sườn được đánh dấu bằng một đường kẻ dọc theo lòng rãnh.', 'en': 'In this view the groove is marked by a line along its floor.'},
        'bc_intercostal_bundle': {'vi': 'Các cơ phủ lên bó mạch – thần kinh không có trong hình.', 'en': 'The muscles that cover the vessels and the nerve are not shown.'},
        'vein.intercostal': {'vi': 'Trong hình, bề rộng của tĩnh mạch chỉ là gần đúng.', 'en': 'In this view, the width of the vein is approximate.'},
        'artery.intercostal': {'vi': 'Trong hình, bề rộng của động mạch chỉ là gần đúng.', 'en': 'In this view, the width of the artery is approximate.'},
        f'nerve.intercostal_{n}': {'vi': 'Trong hình, bề rộng của thần kinh chỉ là gần đúng.', 'en': 'In this view, the width of the nerve is approximate.'},
    }
    where = {'vi': 'Hình lớn nhất: xương sườn bên phải được cắt dọc theo chiều cong của xương, nửa dưới nhìn từ trên xuống, phía trước của ngực ở phía trên. '
                   f'Bên cạnh, được vẽ lớn gấp khoảng {times:g} lần kích thước thật: ' + ('khớp giữa xương sườn và sụn sườn, lấy từ chính mặt cắt này; và ' if n <= 10 else '') + 'thân xương sườn cắt ngang, nhìn từ phía đầu trước, mặt ngoài ở bên trái.',
             'en': 'Largest picture: the right rib cut longitudinally along its curve, the lower half seen from above, with the anterior side of the thorax at the top. '
                   f'Beside it, drawn at about {times:g} times life size: ' + ('the joint between the rib and its costal cartilage, in this same cut; and ' if n <= 10 else '') + 'the shaft cut transversely, seen from its anterior end, with its external surface on the left.'}
    return {q: (own[cid][q] + ' ' if cid in own else '') + where[q] for q in ('vi', 'en')}


def rib_frame(ids, rep):
    """What the picture shows of a picked part of a rib's view (view.partBox): all pieces, or the enlarged ones that show it; the
    joint cartilages of the head and the tubercle, which are small, the rib's back end."""
    bx = {k: np.reshape(v, (2, 3)) for k, v in rep['boxes'].items()}
    both = lambda *q: np.array([np.min([b[0] for b in q], 0), np.max([b[1] for b in q], 0)])
    frame = {p: both(*bx.values()) for p in ids}
    frame['bc_periosteum'] = both(*(b for k, b in bx.items() if k != 'half'))
    if 'joint' in bx:
        frame['bc_perichondrium'] = bx['joint']
    frame.update({p: bx['across'] for p in ids if p == 'bc_costal_groove' or p.split('.')[0] in ('vein', 'artery', 'nerve')})
    seats = {p: np.array([rep['parts'][p]['bbox'][k] for k in ('min', 'max')]) for p in RIB_SEATS if p in ids}
    frame.update({p: both(*seats.values()) + [[-0.012], [0.012]] for p in seats})
    looks = {p: {'theta': round(float(np.arctan2(x, z)), 3), 'phi': round(float(np.arccos(y)), 3)} for p, (x, y, z) in rep['looks'].items()}
    return {p: np.round(b, 4).ravel().tolist() for p, b in frame.items()}, looks


TOOTH_BOTH = {'bc_enamel', 'bc_dentine', 'bc_cementum', 'lig.periodontal', 'bc_gingiva', 'bc_compact_bone'}       # (what both pieces of a tooth's view show)


def tooth_note(cid, n, ids):
    upper, side = n[0] == '1', ('môi', 'labial') if n[1] in '123' else ('má', 'buccal')
    far = ('khẩu cái', 'palatal') if upper else ('lưỡi', 'lingual')
    def thick(kind):
        what, they = ('the veins are', 'they') if kind == 'veins' else (f'the {kind} is', 'it')
        return {'vi': 'Trong hình, phần này được vẽ dày hơn thực tế để dễ nhìn.', 'en': f'In this view {what} drawn thicker than in life so that {they} can be seen.'}
    line = lambda nvi, nen: {'vi': f'Trong hình, {nvi} được đánh dấu bằng một đường viền.', 'en': f'In this view {nen} marked by an outline.'}
    own = {
        'bc_enamel': {'vi': 'Trong hình, độ dày của men răng chỉ là gần đúng. Ở mẩu phóng to, các đường mảnh cho thấy hướng của các trụ men; trên thực tế, các trụ men nhỏ hơn và nhiều hơn rất nhiều.',
                      'en': 'In this view, the thickness of the enamel is approximate. In the enlarged piece the fine lines show the direction of the enamel rods; in life the rods are far finer and far more numerous.'},
        'bc_dentine': {'vi': 'Ở mẩu phóng to, các đường mảnh cho thấy hướng của các ống ngà; trên thực tế, các ống ngà nhỏ hơn và nhiều hơn rất nhiều.',
                       'en': 'In the enlarged piece the fine lines show the direction of the dentinal tubules; in life the tubules are far finer and far more numerous.'},
        'lig.periodontal': {'vi': 'Ở mẩu phóng to, các đường mảnh cho thấy hướng của các bó sợi.', 'en': 'In the enlarged piece the fine lines show the direction of the fibre bundles.'},
        'bc_gingiva': {'vi': 'Ở mẩu phóng to, dải nhạt ở mặt ngoài của lợi là lớp biểu mô; các đường mảnh cho thấy hướng của các bó sợi, các chấm là những bó sợi bị cắt ngang.',
                       'en': 'In the enlarged piece the pale band on the external surface of the gingiva is its epithelium; the fine lines show the direction of its fibre bundles, and the dots are bundles cut transversely.'},
        'bc_cementum': {'vi': 'Ở hình bên trái, lớp này được vẽ dày hơn thực tế để dễ nhìn.', 'en': 'In the picture on the left this layer is drawn thicker than in life so that it can be seen.'},
        'bc_dental_pulp': {'vi': 'Trong hình, hình dạng của tủy răng chỉ là gần đúng.', 'en': 'In this view, the shape of the pulp is approximate.'},
        'bc_pulp_chamber': line('buồng tủy', 'the chamber is'), 'bc_root_canal': line('mỗi ống tủy', 'each canal is'),
        'bc_apical_foramen': {'vi': 'Trong hình, mỗi lỗ được đánh dấu bằng một vòng nhỏ.', 'en': 'In this view each opening is marked by a small ring.'},
        'bc_compact_bone': {'vi': 'Trong hình, độ dày của xương đặc chỉ là gần đúng.', 'en': 'In this view, the thickness of the compact bone is approximate.'},
        'bc_spongy_bone': {'vi': 'Các bè xương được vẽ to và thưa hơn thực tế để dễ nhìn.', 'en': 'The trabeculae are drawn thicker and more widely spaced than in life so that they can be seen.'},
        'space.mandibular_canal': {'vi': 'Trong hình, thành ống được đánh dấu bằng đường kẻ; vị trí của ống chỉ là gần đúng.', 'en': 'In this view the walls of the canal are marked by lines; its position is approximate.'},
        'space.maxillary_sinus': {'vi': 'Trong hình, sàn xoang được đánh dấu bằng một đường kẻ.', 'en': 'In this view the floor of the sinus is marked by a line.'},
        'bc_gingival_sulcus': line('rãnh lợi', 'the sulcus is'),
        **{k: thick(k.split('.')[0]) for k in NAMED if k != 'lig.periodontal'}, 'bc_superior_alveolar_veins': thick('veins'),
    }
    # what the cut shows of the canals where a root has two (facts_research_7.json, notes), and what no two sources state for the upper jaw
    if n in ('16', '17'):
        own['bc_root_canal'] = {'vi': own['bc_root_canal']['vi'] + ' Mặt cắt đi qua chân ngoài gần và chân trong; trong hình, chân ngoài gần chỉ có một ống tủy.',
                                'en': own['bc_root_canal']['en'] + ' The cut passes through the mesiobuccal root and the palatal root; in this view the mesiobuccal root has only one canal.'}
    elif n in ('46', '47'):
        own['bc_root_canal'] = {'vi': own['bc_root_canal']['vi'] + ' Mặt cắt chỉ đi qua một trong hai ống tủy của chân gần.',
                                'en': own['bc_root_canal']['en'] + ' The cut passes through only one of the two canals of the mesial root.'}
    if upper:
        own['bc_yellow_marrow'] = {'vi': 'Trong hình, tủy xương ở đây được vẽ là tủy vàng; chi tiết này chỉ là gần đúng.', 'en': 'In this view the marrow is drawn as yellow marrow; this detail is approximate.'}
    if n in ('46', '47'):
        where = {'vi': 'Bên trái: răng được cắt dọc theo chiều gần – xa, nhìn từ phía má, phía gần ở bên phải, được vẽ lớn gấp khoảng 4 lần kích thước thật. Bên phải: bờ lợi ở phía má, cắt từ phía má sang phía lưỡi qua chân răng gần, được vẽ lớn gấp khoảng 16 lần kích thước thật.',
                 'en': 'Left: the tooth cut longitudinally in the mesiodistal plane, seen from the buccal side, with the mesial side on the right, drawn at about 4 times life size. Right: the gingival margin on the buccal side, cut from the buccal to the lingual side through the mesial root, drawn at about 16 times life size.'}
    else:
        where = {'vi': f'Bên trái: răng được cắt dọc từ phía {side[0]} (bên trái) sang phía {far[0]} (bên phải), được vẽ lớn gấp khoảng 4 lần kích thước thật. Bên phải: bờ lợi ở phía {side[0]} của chính mặt cắt này, được vẽ lớn gấp khoảng 16 lần kích thước thật.',
                 'en': f'Left: the tooth cut longitudinally from the {side[1]} side (left) to the {far[1]} side (right), drawn at about 4 times life size. Right: the gingival margin on the {side[1]} side of this same cut, drawn at about 16 times life size.'}
    return {q: (own[cid][q] + ' ' if cid in own else '') + where[q] for q in ('vi', 'en')}


def once(note):
    """A note put together from two says "in this view" once: the sentence after it goes without."""
    first, *more = re.split('(?<=[.] )(?:Trong hình, |In this view,? )', note)
    if not re.match('Trong hình, |In this view', first):
        return note
    return first + ''.join(t[0].upper() + t[1:] for t in more)


# the limbs cut across: what is drawn round the models or only approximately (facts_research_8.json, "measures"), and on every
# card what stands where, with the scale of the enlarged piece (pale: the muscles whose cut face is drawn pale like a tendon,
# marks: how sure that is, the model's mean mark there; cuts: in how many places the slice meets a vessel or nerve that it
# meets more than once; heads: the muscles that the cut shows in two pieces; all from models_report.json)
def limb_note(cid, cfg, times, cuts, pale, marks, heads):
    v = cfg['limb']
    thick = lambda nvi, nen: {'vi': f'Trong hình, độ dày của {nvi} chỉ là gần đúng.', 'en': f'In this view, the thickness of {nen} is approximate.'}
    septum = {'vi': 'Trong hình, vị trí và độ dày của vách chỉ là gần đúng.', 'en': 'In this view, the position and the thickness of the septum are approximate.'}
    vessel = {'vi': 'Trong hình, mặt cắt của mạch máu được vẽ thành hình bầu dục; viền sẫm bao quanh là thành mạch, độ dày chỉ là gần đúng.',
              'en': "In this view the cut surface of the vessel is drawn as an oval; the darker rim around it is the vessel wall, whose thickness is approximate."}
    nerve = {'vi': 'Trong hình, mặt cắt của thần kinh được vẽ thành hình bầu dục; viền sẫm bao quanh là lớp vỏ bọc thần kinh, độ dày chỉ là gần đúng.',
             'en': "In this view the cut surface of the nerve is drawn as an oval; the darker rim around it is the nerve sheath, whose thickness is approximate."}
    muscle = {'vi': 'Trong hình, các ô trên mặt cắt là các bó cơ, viền nhạt quanh cơ là màng ngoài cơ; kích thước và hình dạng của các bó cơ chỉ là gần đúng.',
              'en': 'In this view the areas outlined on the cut surface are the fascicles of the muscle, and the pale rim around the muscle is its epimysium; the size and shape of the fascicles are approximate.'}
    tendon = {'vi': 'Ở mức này lát cắt chỉ đi qua gân của cơ, nên mặt cắt có màu nhạt.', 'en': 'At this level the section passes only through the tendon of the muscle, so the cut surface is pale.'}
    # (near an end of the muscle, where the model goes over from tendon to belly along a few centimetres: no source measures where)
    ramp = {'vi': 'Trong hình, mặt cắt của cơ có màu nhạt như gân, vì lát cắt đi qua gần đầu mút của cơ, nơi cơ chuyển thành gân; vị trí của chỗ chuyển tiếp này chỉ là gần đúng.',
            'en': "In this view the cut surface of the muscle is pale like a tendon, because the section passes close to the end of the muscle, where it becomes tendinous; the position of this transition is approximate."}
    bone = {'vi': 'Vòng xương trong hình là lớp xương đặc của thân xương được cắt ngang.', 'en': 'In this view the ring of bone is the compact bone of the shaft, cut transversely.'}
    own = {
        'bc_crural_fascia': thick('mạc', 'the fascia'),
        'bc_anterior_intermuscular_septum_leg': septum, 'bc_posterior_intermuscular_septum_leg': septum,
        'bc_transverse_intermuscular_septum_leg': {'vi': 'Trong hình, vị trí và độ dày của mạc này chỉ là gần đúng; ở phía xương mác, mạc được vẽ nối vào vách gian cơ sau cẳng chân.',
                                                   'en': 'In this view, the position and the thickness of this fascia are approximate; on the fibular side it is drawn joining the posterior intermuscular septum.'},
        'bc_loose_connective_tissue': {'vi': 'Trong hình, mô này lấp chỗ trống giữa các cơ và quanh các mạch máu, thần kinh nằm sâu; hình dạng của mô này chỉ là gần đúng.',
                                       'en': 'In this view this tissue fills the space between the muscles and around the deep vessels and nerves; its shape is approximate.'},
        'bc_subcutaneous_tissue': {'vi': 'Trong hình, độ dày của lớp này chỉ là gần đúng; các ô trên mặt cắt là các tiểu thùy mỡ, kích thước và hình dạng của các tiểu thùy này cũng chỉ là gần đúng.',
                                   'en': 'In this view, the thickness of this layer is approximate; the areas outlined on the cut surface are fat lobules, whose size and shape are also approximate.'},
        'bc_skin': thick('da', 'the skin'),
        'bc_epimysium': thick('màng', 'the sheath'),
        'bc_perimysium': {'vi': 'Trong hình, độ dày của màng chỉ là gần đúng. Quanh bó cơ được vẽ kéo ra khỏi mặt cắt, màng này làm thành một ống bọc.',
                          'en': 'In this view, the thickness of the sheath is approximate. Around the fascicle that is drawn pulled out of the cut surface it forms a sleeve.'},
        'bc_muscle_fascicle': {'vi': 'Trong hình, kích thước và hình dạng của các bó cơ chỉ là gần đúng. Một bó cơ được vẽ kéo ra khỏi mặt cắt để thấy các sợi cơ của bó này.',
                               'en': 'In this view, the size and shape of the fascicles are approximate. One fascicle is drawn pulled out of the cut surface so that its fibres can be seen.'},
        'bc_muscle_fibre': {'vi': 'Hình cho thấy các sợi cơ trong bó cơ được vẽ kéo ra khỏi mặt cắt; một sợi được vẽ kéo ra xa hơn. Hình dạng của các sợi cơ chỉ là gần đúng.',
                            'en': 'The view shows the fibres of the fascicle that is pulled out; one fibre is drawn pulled out further. The shape of the fibres is approximate.'},
        'bc_endomysium': {'vi': 'Trong hình, màng này được vẽ ở bó cơ kéo ra khỏi mặt cắt và quanh sợi cơ kéo ra xa hơn; độ dày của màng chỉ là gần đúng.',
                          'en': 'In this view the endomysium is shown in the fascicle that is pulled out and around the fibre that is pulled out further; its thickness is approximate.'},
        'lig.interosseous_membrane_leg': thick('màng', 'the membrane'), 'tibia': bone, 'fibula': bone, 'femur': bone,
        'bc_fascia_lata': thick('mạc', 'the fascia'),
        'bc_lateral_intermuscular_septum_thigh': septum, 'bc_medial_intermuscular_septum_thigh': septum, 'bc_posterior_intermuscular_septum_thigh': septum,
        'bc_anteromedial_intermuscular_septum': {'vi': 'Trong hình, vách này được vẽ lót mặt sâu của cơ may, che ống cơ khép; vị trí và độ dày của vách chỉ là gần đúng.',
                                                 'en': 'In this view this septum is drawn lining the deep surface of sartorius, over the adductor canal; its position and thickness are approximate.'},
        'bc_adductor_canal': {'vi': 'Trong hình, ống cơ khép là khoảng mô liên kết thưa quanh động mạch đùi, tĩnh mạch đùi và thần kinh hiển, nằm giữa cơ rộng trong, cơ may và các cơ khép; hình dạng của ống chỉ là gần đúng.',
                              'en': 'In this view the adductor canal is the space of loose connective tissue around the femoral artery, the femoral vein and the saphenous nerve, between vastus medialis, sartorius and the adductors; its shape is approximate.'},
        'muscle.iliotibial_tract': {'vi': 'Trong hình, dải chậu chày là phần dày lên ở phía ngoài của mạc đùi, liền với mạc; mặt cắt của dải có màu nhạt như gân.',
                                    'en': 'In this view the iliotibial tract is the thickened lateral part of the fascia lata, continuous with it; its cut surface is pale like a tendon.'},
        **v.get('missed', {}), **v.get('notes', {}),
    }
    kind = cid.split('.')[0]
    note = own.get(cid) or ((tendon if marks[cid] < 0.25 else ramp) if cid in pale else {'muscle': muscle, 'artery': vessel, 'vein': vessel, 'nerve': nerve}.get(kind))
    if cid in cuts and kind == 'vein':        # (a vein of the skin with a tributary that the model has as part of it: the larger of the two faces is the vein itself)
        assert cuts[cid] == 2, (cid, cuts[cid])
        note = {'vi': 'Ở mức này lát cắt đi qua tĩnh mạch ở hai chỗ: chỗ lớn hơn là thân tĩnh mạch, chỗ nhỏ hơn là một nhánh đổ vào tĩnh mạch này. ' + note['vi'],
                'en': 'At this level the section passes through the vein in two places: the larger is the vein itself and the smaller is a tributary that joins it. ' + note['en']}
    elif cid in cuts:             # (a nerve has given off its branches: the slice meets each of them)
        assert kind == 'nerve', (cid, kind)
        n = {2: ('hai', 'two'), 3: ('ba', 'three'), 4: ('bốn', 'four'), 5: ('năm', 'five')}[cuts[cid]]
        note = {'vi': f'Ở mức này lát cắt đi qua thần kinh ở {n[0]} chỗ, mỗi chỗ là một nhánh của thần kinh này. ' + note['vi'], 'en': f'At this level the section passes through the nerve in {n[1]} places, each being one of its branches. ' + note['en']}
    # (a muscle that the cut shows in two pieces, its two heads or two parts of it: the level says which they are)
    assert cid not in heads or cid in v.get('more', {}), (cid, 'is drawn in', heads.get(cid), 'pieces at this level: its card must say what they are')
    if cid in v.get('more', {}):
        note = {q: v['more'][cid][q] + (' ' + note[q] if note else '') for q in ('vi', 'en')}
    where = {q: v['where'][q] % f'{times:g}'.replace('.', ',' if q == 'vi' else '.') for q in ('vi', 'en')}
    return {q: (once(note[q]) + ' ' if note else '') + where[q] for q in ('vi', 'en')}


# parts best seen on the block's top face (the cross-section of the osteons)
PROXIMAL_FRAME = []  # every picked part is framed whole (both ends of the femur where the part sits in both)
TOP_VIEW = {'bc_osteon', 'bc_concentric_lamellae', 'bc_central_canal', 'bc_osteocyte', 'bc_interstitial_lamellae',
            'bc_cement_line', 'bc_canaliculi', 'bc_canal_vessels'}
# a research fact reworded to leave out a thing the model does not draw (the cut keeps what both sources say)
REWORD = {
    'f.bc_osteocyte.identity': {'vi': 'Tế bào xương là tế bào trưởng thành của mô xương.',
                                'en': 'The osteocyte is the mature cell of bone tissue.'},
}


def main():
    R = json.load(open(os.path.join(HERE, 'facts_research.json'), encoding='utf-8'))
    # second research round (2026-12-17, accuracy pass): parts added after the audit
    R2 = json.load(open(os.path.join(HERE, 'facts_research_2.json'), encoding='utf-8'))
    known = {x['id']: x for x in R['sources']}
    ren = {}
    for x in R2['sources']:
        if x['id'] in known:
            if known[x['id']]['url'] == x['url']:
                continue
            ren[x['id']] = x['id'] + '-2'
            x = dict(x, id=x['id'] + '-2')
        R['sources'].append(x)
    for f in R2['facts']:
        f = dict(f, sources=[ren.get(q, q) for q in f['sources']], text=dict(f['text'], vi=f['text']['vi'].replace('Tĩnh mạch lõi xốp', 'Tĩnh mạch tủy xương sọ')))
        R['facts'].append(f)
    # facts shown only in some views ("where": region ids): the finger and toe views, the clavicle's; and shared facts that
    # a view leaves out ("not_in", with the reason)
    R4 = json.load(open(os.path.join(HERE, 'facts_research_4.json'), encoding='utf-8'))
    R['sources'] += R4['sources']
    R['facts'] += R4['facts']
    only_in = {f['id']: f['where'] for f in R4['facts']}
    not_in = {k: list(v['views']) for k, v in R4['not_in'].items()}
    # the spine's views ("cut_spine_*": all of them; a source with = in front is one the app already has), the kneecap's,
    # the teeth's, the limbs' cut across and the chest's, in the same way
    for n in range(5, 20):
        more = json.load(open(os.path.join(HERE, f'facts_research_{n}.json'), encoding='utf-8'))
        R['sources'] += more['sources']
        R['facts'] += more['facts']
        only_in.update({f['id']: f['where'] for f in more['facts']})
        for k, v in more['not_in'].items():
            not_in.setdefault(k, []).extend(v['views'])
    assert not set(not_in) - {f['id'] for f in R['facts']}, not_in
    pub = {s['id']: s['publisher'] for s in R['sources']}
    pub.update({'=' + s['id']: s['publisher'] for s in read('content/sources.json')['sources']})
    listed = lambda sec, views: any(sec == v or (v[-1] == '*' and sec.startswith(v[:-1])) for v in views)

    # ---------------- facts (two publishers or more)
    facts = []
    for f in R['facts']:
        if f['id'] in SKIP_FACTS:
            continue
        pubs = {pub[s] for s in f['sources']}
        if len(pubs) < 2:
            continue
        text = dict(REWORD.get(f['id'], f['text']))
        # names as the part cards now spell them (the textbooks' pair "hệ thống cơ bản ngoài/trong"; "vi quản xương")
        text['vi'] = vi(text['vi']).replace('Lá chu vi ngoài', 'Hệ thống cơ bản ngoài').replace('tiểu quản xương', 'vi quản xương')
        facts.append({'id': f['id'], 'about': f['about'], 'kind': KIND.get(f['kind'], f['kind']), 'text': text, 'depth': f['depth'], 'status': 'cross_checked',
                      'sources': [{'ref': s[1:] if s[0] == '=' else 'bt-' + s} for s in f['sources']], 'neighbours': [],
                      'review': {'publishers': sorted(pubs), 'xcheck': {'status': 'cross_checked', 'why': 'two or more publishers state it (research 2026-12-17, tools/bone_tissue/facts_research.json)', 'date': '2026-12-17'}}})
    by_about = {}
    for f in facts:
        by_about.setdefault(f['about'], []).append(f)

    global SOURCES
    SOURCES = R['sources']
    rep_all = json.load(open(os.path.join(HERE, 'models_report.json')))
    # (a build that was stopped before a view's files were packed leaves them unpacked beside the report of the build before)
    stale = [f'{cfg["sec"]}_{level}' for cfg in REGIONS for level, rep in rep_all[cfg['sec']].items()
             if os.path.getsize(os.path.join(ROOT, 'models', cfg['sec'], f'{cfg["sec"]}_{level}.glb')) != rep['bytes']]
    assert not stale, f'models_report.json describes other files than the stored ones; build these views again: {stale}'
    for cfg in REGIONS:
        here = [f for f in facts if listed(cfg['sec'], only_in.get(f['id'], [cfg['sec']])) and not listed(cfg['sec'], not_in.get(f['id'], []))]
        region(cfg, rep_all[cfg['sec']], here, {k: [f for f in v if f in here] for k, v in by_about.items()})
    tidy()


def tidy():
    """What these views no longer have: the names of parts that went over to a layer of the app, and the sources that no fact of any
    pack names any more."""
    own = {cfg['sec'] for cfg in REGIONS}
    cards = {c['id'] for sec in own for c in read('content', sec, 'cards.json')['cards']}
    idx, alt, src = read('content/index.json'), read('content/alt_names.json'), read('content/sources.json')
    gone = [k for k, v in idx['entities'].items() if v['pack'] in own and k not in cards]
    for k in gone:
        del idx['entities'][k]
        alt['names'].pop(k, None)
    cited = {q['ref'] for p in read('content/packs.json')['packs'] if os.path.exists(J('content', p['id'], 'facts.json')) for f in read('content', p['id'], 'facts.json')['facts'] for q in f['sources']}
    src['sources'] = [q for q in src['sources'] if q['id'][:3] != 'bt-' or q['id'] in cited]
    write_if_changed(idx, 'content', 'index.json')
    write_if_changed(alt, 'content', 'alt_names.json')
    write_if_changed(src, 'content', 'sources.json', indent=1)
    if gone:
        print('no longer in these views:', ', '.join(gone))


def rows_of(c, facts):
    """The lines of a card that say these facts and no others: for a card here that takes them over."""
    rows = {d: [t for t in v if set(t['facts_in_text']) <= set(facts)] for d, v in c['text'].items()}
    assert sorted(f for v in rows.values() for t in v for f in t['facts_in_text']) == sorted(facts), (c['id'], facts)
    return rows


def less(c, keep):
    """A borrowed card with only the lines all of whose facts are kept."""
    out = {**c, 'text': {d: [t for t in rows if all(keep(f) for f in t['facts_in_text'])] for d, rows in c['text'].items()}}
    return {**out, 'facts': [f for f in c['facts'] if keep(f)]} if 'facts' in c else out


def as_part(c):
    """A bone's card lists the landmarks painted on it: where the bone is a part of a cut, its card is a part's, with the same text."""
    return {'id': c['id'], 'type': 'part', 'names': {k: c['names'][k] for k in ('vi', 'vi_alt', 'en', 'vi_draft')}, 'home': c['home'], 'also': [], 'text': c['text'],
            'facts': [f for rows in c['text'].values() for t in rows for f in t['facts_in_text']]}


SOURCES = []
# cards shown by two views: one home (the index names it)
HOME = {'bc_periosteum': 'bone_tissue', 'bc_red_marrow': 'bone_tissue'}


def region(cfg, rep, facts, by_about):
    global SEC, LABEL, REGION_CARD
    SEC, LABEL, REGION_CARD = cfg['sec'], cfg['label'], cfg['card']
    spine, tooth, limb, chest, rib, bone = (cfg.get(k) for k in ('spine', 'tooth', 'limb', 'chest', 'rib', 'bone'))
    layers = ('skull',) if tooth else LIGAMENTS.get(SEC) or (LIGAMENTS['cut_spine'] if spine else None)
    if limb:                                     # (what the limb's layers own keeps its home there; the bone's marrow, the femur's view)
        times = rep['full']['times']
        home = lambda cid: 'bone_tissue' if cid in PARTS and PARTS[cid][6] != 'limb' else LIMB_HOME[cid]
        note_of = lambda cid: limb_note(cid, cfg, times, rep['full']['cuts'], rep['full']['pale'], rep['full']['marks'], rep['full']['heads'])
    elif chest:
        home = lambda cid: HOME_OF.get(PARTS[cid][6], 'bone_tissue') if cid in PARTS else RIB_HOME if rib else CHEST_HOME
        note_of = lambda cid: rib_note(cid, rib, rep['full']['times']) if rib else sternum_note(cid, rep['full']['times'])
    elif bone:
        home = lambda cid: HOME_OF.get(PARTS[cid][6], 'bone_tissue') if cid in PARTS else SEC
        note_of = lambda cid: {q: ' '.join(t[q] for t in (bone['own'].get(cid), bone['pictures']) if t).format(times=f"{rep['full']['times']:g}") for q in ('vi', 'en')}
    elif layers:                                 # (the parts of the ligament layer keep their own home)
        times = rep['full'].get('times')
        home = lambda cid: 'cut_sacrum' if cid in SACRUM_ONLY else ATLAS if cid in ATLAS_ONLY else SPINE_HOME if cid == 'bc_vertebra_model' else SEC if cid == REGION_CARD else HOME_OF.get(PARTS[cid][6], 'bone_tissue') if cid in PARTS else layers[0]
        if tooth:
            home = lambda cid: TOOTH_HOME.get(cid, 'cut_tooth_46') if cid not in PARTS or PARTS[cid][6] == 'tooth' else 'bone_tissue'
        note_of = (lambda cid: spine_note(cid, cfg, times)) if spine else (lambda cid: tooth_note(cid, tooth, ids)) if tooth else patella_note
    else:
        home = lambda cid: 'bone_tissue' if cfg.get('shared') else HOME.get(cid, SEC)
    groups_here = {'cut_sacrum': SACRUM_GROUPS, ATLAS: ATLAS_GROUPS}.get(SEC, SPINE_GROUPS) if spine else TOOTH_GROUPS if tooth else limb['groups'] if limb else bone['groups'] if bone else chest or []
    ids = list(rep['full']['parts'])
    row_of = dict(PARTS)
    lent, lent_facts, borrowed = {}, [], {}       # (borrowed: the text that a card here takes from another card of those layers)
    if limb:                                     # the parts of the limb's layers: their own cards and facts, their own colours
        for pack in LIMB_LAYERS[limb['limb']]:
            theirs = {c['id']: c for c in read('content', pack, 'cards.json')['cards']}
            for q in read('models', pack, 'manifest.json')['parts']:
                pid = re.sub(r'_[rl]$', '', q['id'])
                if pid not in ids or pid in lent:
                    continue
                c = theirs[pid]
                n = c['names']
                lent[pid] = as_part(c) if c['type'] == 'bone' else c
                # (as in the limb's own view: in the natural look a bone in the tone of its compact bone and every muscle in the
                # one muscle red; in the look that colours each part, each muscle in its own red)
                nat = PARTS['bc_compact_bone'][4] if q['class'] == 'bone' else MUSCLE_RED if q.get('material') == 'muscle' else q.get('natural') or q['color']
                row_of[pid] = (n['vi'], n['en'], n['vi_alt'], [], nat, q['color'], 'limb', n['vi_draft'])
            lent_facts += read('content', pack, 'facts.json')['facts']
        assert not [p for p in ids if p not in lent and p not in PARTS], [p for p in ids if p not in lent and p not in PARTS]
        for cid, _label, gids in groups_here:
            assert cid != LIMB_TISSUE[0] or all(rep['full']['parts'][p]['pieces'] == ['piece'] for p in gids), 'the parts of the muscle tissue are those of the enlarged piece alone'
    elif chest:                                  # the bones, the costal cartilages and the joints: the cards and facts of their layers, the colours of the chest
        there = {}
        for pack in CHEST_LAYERS:
            there = {**{c['id']: c for c in read('content', pack, 'cards.json')['cards']}, **there}
            lent_facts += read('content', pack, 'facts.json')['facts']
        lent = {cid: there[cid] for cid, _label, _gids in groups_here if cid in there}
        for q in [q for pack in ('thorax', 'thorax_ligaments', 'thorax_nerves', 'thorax_joint_cartilages') for q in read('models', pack, 'manifest.json')['parts']]:
            pid = re.sub(r'_[rl]$', '', q['id'])
            if pid not in ids or pid in lent:
                continue
            soft, own = tissue(pid), q['class'] in ('nerve', 'ligament')             # (own: they keep the colours of their layers)
            if pid not in there:                 # (a costal cartilage)
                lent[pid] = {'id': pid, 'type': 'part', 'names': {'vi': _index[pid]['vi'], 'vi_alt': _alt.get(pid, {}).get('vi', []), 'en': _index[pid]['en'], 'vi_draft': False},
                             'home': there['costal_cartilages']['home'], 'also': [], 'text': {}, 'facts': []}
            else:
                lent[pid] = there[pid] if soft or own else as_part(there[pid])
            n = lent[pid]['names']
            row_of[pid] = (n['vi'], n['en'], n['vi_alt'], [], CARTILAGE if soft else q['natural'] if own else PARTS['bc_compact_bone'][4], CARTILAGE if soft else q['color'], 'chest', n['vi_draft'])
        if rib in ONE_VERTEBRA:                  # (what the card says of the typical ribs)
            lent['cart.heads_of_ribs'] = less(lent['cart.heads_of_ribs'], lambda f: f != 'f.rib_6.head.two_vertebrae')
        for cid in [*ids, *(g[0] for g in groups_here)]:
            said = chest_said(cid, rib)
            if said:
                borrowed[cid] = rows_of(there[said[0]], said[1])
        assert not [p for p in ids if p not in lent and p not in PARTS], [p for p in ids if p not in lent and p not in PARTS]
    elif bone:                                   # what lies on the bone, its joints and the bones beside it: the cards, facts and colours of their layers
        there = {}
        for pack in bone['layers']:
            theirs = {c['id']: c for c in read('content', pack, 'cards.json')['cards']}
            there = {**theirs, **there}
            lent = {**{k: as_part(theirs[k]) if theirs[k]['type'] == 'bone' else theirs[k] for k in [*ids, *(g[0] for g in groups_here)] if k in theirs}, **lent}
            for q in read('models', *([] if pack == 'skull' else [pack]), 'manifest.json')['parts']:
                pid = re.sub(r'_[rl]$', '', q['id'])
                if pid in ids and pid in theirs:
                    n = theirs[pid]['names']
                    nat = PARTS['bc_compact_bone'][4] if theirs[pid]['type'] == 'bone' else q['natural']
                    row_of[pid] = (n['vi'], n['en'], n['vi_alt'], [], nat, q['color'], 'joint', n['vi_draft'])
            lent_facts += read('content', pack, 'facts.json')['facts']
        for pid, (nat, cod) in bone.get('rooms', {}).items():        # (a landmark or a group there, a part of the cut here)
            n = there[pid]['names']
            lent[pid] = as_part({**there[pid], 'home': bone['layers'][0]})
            row_of[pid] = (n['vi'], n['en'], n['vi_alt'], [], nat, cod, 'joint', n['vi_draft'])
        for cid, gone in bone.get('without', {}).items():
            assert less(lent[cid], lambda f: f != gone)['text'] != lent[cid]['text'], (cid, gone)
            lent[cid] = less(lent[cid], lambda f: f != gone)
        for cid, kept in bone.get('only', {}).items():
            lent[cid] = less(lent[cid], lambda f: f in kept)
            assert {f for rows in lent[cid]['text'].values() for t in rows for f in t['facts_in_text']} == set(kept), (cid, kept)
        for cid, given in bone.get('said', {}).items():
            for card_id, told in given if isinstance(given, list) else [given]:
                for d, rows in rows_of(there[card_id], told).items():
                    borrowed.setdefault(cid, {}).setdefault(d, []).extend(rows)
        assert not [p for p in ids if p not in lent and p not in PARTS], [p for p in ids if p not in lent and p not in PARTS]
    elif layers:
        lent = {c['id']: c for q in layers for c in read('content', q, 'cards.json')['cards'] if (c['id'] in SPACES if tooth else c['type'] == 'group' or c['id'] in ids)}
        for pid, (nat, cod) in SPACES.items() if tooth else ():
            n = lent[pid]['names']               # (a landmark there, a part of the cut here)
            lent[pid] = {'id': pid, 'type': 'part', 'names': {k: n[k] for k in ('vi', 'vi_alt', 'en', 'vi_draft')}, 'home': layers[0], 'also': [], 'text': lent[pid]['text'], 'facts': lent[pid]['facts']}
            row_of[pid] = (n['vi'], n['en'], n['vi_alt'], [], nat, cod, 'tooth', n['vi_draft'])
        for q in [] if tooth else [q for r in layers for q in read('models', r, 'manifest.json')['parts']]:
            pid = re.sub(r'_[rl]$', '', q['id'])     # (a pair of them is one part of the cut)
            if pid in ids:
                n = lent[pid]['names']
                row_of[pid] = (n['vi'], n['en'], n['vi_alt'], [], YELLOW.get(pid) or q.get('natural') or TENDON, q['color'], 'spine', n['vi_draft'])
        lent_facts = [f for q in layers for f in read('content', q, 'facts.json')['facts']]
    # ---------------- cards
    def card(cid, ctype, names):
        if cid in lent:                          # a part or a group of the ligament layer: its own card, with what is said here only
            out = json.loads(json.dumps(lent[cid]))
            for d, rows in borrowed.get(cid, {}).items():
                out['text'][d] = out['text'].get(d, []) + rows
                if 'facts' in out:
                    out['facts'] += [q for t in rows for q in t['facts_in_text']]
            for f in by_about.get(cid, []):
                out['text'][f['depth']].append({'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]})
                if 'facts' in out:
                    out['facts'].append(f['id'])
            out['scale_note'] = note_of(cid)
            return out
        names = dict(names)  # stored lower case like every other name; the page capitalises it where it stands alone (tools/caps)
        fs = by_about.get(cid, [])
        text = {'core': [], 'extra': [], **{d: list(rows) for d, rows in borrowed.get(cid, {}).items()}}
        told = [q for rows in text.values() for t in rows for q in t['facts_in_text']]
        for f in fs:
            text[f['depth']].append({'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]})
        assert text['core'], cid
        out = {'id': cid, 'type': ctype, 'names': names, 'home': home(cid), 'also': [], 'text': text, 'facts': told + [f['id'] for f in fs]}
        note = SCALE_NOTE.get(cid) or (BLOCK if PARTS.get(cid, [None] * 7)[6] == 'compact' else None)
        if SEC == 'cut_flat_bone':   # the parietal bone's membranes are drawn thicker than in life, its bone layers as the model has them
            # every card says that the piece beside the halves is enlarged (the same cut, 10 times)
            note = {k: (WIDE_HERE[k] + ' ' if cid in ('bc_periosteum', 'bc_dura_mater') else '') + PIECE_NOTE[k] for k in ('vi', 'en')}
        if layers or limb or chest or bone:
            note = note_of(cid)
        elif cfg.get('shared'):
            note = (SPONGY_RAY if cfg.get('ray') else SPONGY_HERE) if cid == 'bc_spongy_bone' else WIDE_HERE if cid in SCALE_NOTE else None
            rough = approx(cid, cfg)
            if rough:
                note = {k: ((note[k] + ' ') if note else '') + rough[k] for k in ('vi', 'en')}
            if cfg.get('ray'):                   # small bones, drawn enlarged: every card says so
                note = {k: ((note[k] + ' ') if note else '') + RAY_NOTE[k] for k in ('vi', 'en')}
            if SEC == 'cut_clavicle':
                note = {k: ((note[k] + ' ') if note else '') + HALVES_NOTE[k] for k in ('vi', 'en')}
            if rep['full'].get('piece_box'):     # a thin bone: every card says that the end beside the halves is enlarged
                note = {k: ((note[k] + ' ') if note else '') + END_NOTE[k] for k in ('vi', 'en')}
        elif SEC == 'bone_tissue' and cid in APPROX:
            note = {k: ((note[k] + ' ') if note else '') + APPROX[cid][k] for k in ('vi', 'en')}
        if note:
            out['scale_note'] = note
        return out

    cards = []
    for pid in ids:
        nvi, nen, alt_vi, alt_en, *_rest = row_of[pid]
        one_src = _rest[-1]
        cards.append(card(pid, 'part', {'vi': nvi, 'vi_alt': alt_vi, 'en': nen, 'vi_draft': one_src}))
    for g, cid, _label, (nvi, nen) in GROUPS:
        if g in cfg['groups'] or cid == REGION_CARD:
            cards.append(card(cid, 'group', {'vi': nvi[:1].upper() + nvi[1:], 'en': nen[:1].upper() + nen[1:], 'vi_draft': False}))  # a group's name stands alone: capital
    own_groups = [(cid, {q: x[:1].upper() + x[1:] for q, x in zip(('vi', 'en'), label or (lent[cid]['names']['vi'], lent[cid]['names']['en']))}, [p for p in gids if p in ids]) for cid, label, gids in groups_here]
    own_groups = [g for g in own_groups if g[2]]
    assert not own_groups or sorted(p for g in own_groups for p in g[2]) == sorted(ids), ids
    for cid, label, _g in own_groups:
        cards.append(card(cid, 'group', dict(label, vi_draft=False)))
    if REGION_CARD == 'bc_bone_tissue':
        cards.append(card(REGION_CARD, 'group', {'vi': 'Mô xương', 'en': 'Bone tissue', 'vi_draft': False}))

    # ---------------- questions: tap it, and name it (options from the same piece)
    questions = []
    for g, cid, _l, _n in [(None, *g[:2], None) for g in own_groups] or GROUPS:
        gids = next(q[2] for q in own_groups if q[0] == cid) if own_groups else [p for p in ids if PARTS[p][6] == g] if cfg['groups'] else (ids if cid == REGION_CARD else [])
        if cfg['groups'] and g not in cfg['groups']:
            continue
        for i, pid in enumerate(gids):
            opts = [pid] + [gids[(i + k) % len(gids)] for k in (1, 3, 5)][:3]
            opts = list(dict.fromkeys(opts if len(gids) > 1 else [pid, *ids[-4:]]))[:4]       # (a group of one: options from the rest of the view)
            questions.append({'item': pid, 'depth': 'core', 'id': f'point_it.identity:{pid}', 'kind': 'point_it', 'template': 'identity', 'facts': []})
            questions.append({'item': pid, 'depth': 'core', 'id': f'name_it.identity:{pid}', 'kind': 'name_it', 'template': 'identity', 'facts': [], 'options': opts})

    # ---------------- tree (js/tree.js: a heading's id holds no dot, and only a card that there is may be named)
    heading, groups = lambda cid: cid.replace('.', '-'), []
    for g, cid, (lvi, len_), _n in GROUPS:
        if g in cfg['groups']:
            groups.append({'kind': 'group', 'id': heading(cid), 'label': {'vi': lvi, 'en': len_}, 'card': cid,
                           'children': [p for p in ids if PARTS[p][6] == g]})
    groups += [{'kind': 'group', 'id': heading(cid), 'label': label, 'card': cid, 'children': gids} for cid, label, gids in own_groups]
    if not groups:
        groups = list(ids)
    tree = {'version': 2, 'section': {'id': SEC}, 'label': LABEL, 'nodes': [
        {'kind': 'region', 'id': SEC, 'label': LABEL, **({'card': REGION_CARD} if REGION_CARD else {}), 'find': cfg['find'],
         'children': [{'kind': 'layer', 'layer': 'bone', 'children': groups}]}]}

    # ---------------- manifest
    base = read('models/pelvis/manifest.json')
    m = {k: base[k] for k in ('version', 'units', 'up', 'orientation', 'anime_look', 'ui_text')}
    m['section'] = SEC
    m['data_version'] = '2026-12-17.1'
    m['classes'], class_of = CLASSES.get(SEC) or ({cid: {'en': label['en'], 'vi': label['vi']} for cid, label, _g in own_groups} or {'bone': {'en': 'Bone tissue', 'vi': 'Mô xương'}},
                                                  {p: cid for cid, _l, gids in own_groups for p in gids})
    m['vertex_data'] = {'about': 'Code-made models (tools/bone_tissue/build_models.py): _SNORMAL is the plain normal and _AUX is 1, 1, 1, 1 (no baked shadow, no border lines from distance); COLOR_0 white.'}
    m['licence'] = 'Made from code for this site (tools/bone_tissue). CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/).'
    full = rep['full']['parts']
    lo = [min(p['bbox']['min'][i] for p in full.values()) for i in range(3)]
    hi = [max(p['bbox']['max'][i] for p in full.values()) for i in range(3)]
    m['bbox'] = {'min': lo, 'max': hi}
    m['levels'] = {lv: {'file': f'models/{SEC}/{SEC}_{lv}.glb', 'triangles': rep[lv]['triangles'], 'bytes': rep[lv]['bytes'], 'bbox': m['bbox']} for lv in ('low', 'medium', 'full')}
    parts, mottle = [], {**MOTTLE, **MOTTLE_SPINE} if spine or chest or bone else MOTTLE
    for pid in ids:
        nvi, nen, _a, _b, nat, cod, g, _o = row_of[pid]
        b = full[pid]['bbox']
        # names as titles: sentence case (owner, 2026-12-17: capitalisation rules in both languages; proper names such as
        # Havers, Volkmann, Sharpey keep their capital)
        cap = lambda x: x[:1].upper() + x[1:]
        parts.append({'id': pid, 'class': class_of.get(pid, 'bone'), 'side': 'none', 'en': cap(nen), 'vi': cap(nvi), 'color': cod, 'natural': nat, **({'mottle': mottle[pid]} if pid in mottle else {}), **({'tissue': tissue(pid)} if tissue(pid) else {}), 'material': 'bone',
                      'source_object': 'code (tools/bone_tissue)', 'triangles': {lv: rep[lv]['parts'][pid]['triangles'] for lv in ('low', 'medium', 'full')},
                      'bbox': b, 'center': [round((b['min'][i] + b['max'][i]) / 2, 6) for i in range(3)], 'layer': 'bone', 'piece': g})
    m['parts'] = parts
    m['excluded'] = []
    m['notes_v2'] = ('A cut view (opened from a part card with "See inside"; tools/bone_tissue): code-made pieces, each layer a part. '
                     'bone_tissue: the femur of the leg model cut lengthwise, both halves side by side, and a wedge of compact bone enlarged. '
                     'cut_flat_bone: a slice across a flat bone of the skull vault. cut_<bone>: that long bone cut lengthwise, both halves side by side.')
    if spine:
        m['notes_v2'] = ('A cut view (opened from a part card with "See inside"; tools/bone_tissue/spine_cut.py): two neighbouring vertebrae with their disc and ligaments, '
                         'cut lengthwise in the median plane and across through the disc, and the front of the disc\'s rings enlarged.')
    if SEC == ATLAS:
        m['notes_v2'] = ('A cut view (opened from a part card with "See inside"; tools/bone_tissue/atlas_cut.py): the atlas and the axis with their ligaments under the rim of the skull, cut '
                         'lengthwise in the median plane, across and from side to side through the dens, and the middle of the cut across enlarged.')
    if SEC == 'cut_sacrum':
        m['notes_v2'] = ('A cut view (opened from a part card with "See inside"; tools/bone_tissue/sacrum_cut.py): the sacrum and the coccyx with the disc between them, '
                         'cut lengthwise in the median plane, and the sacrum cut across through its first foramina.')
    if SEC == 'cut_patella':
        m['notes_v2'] = ('A cut view (opened from a part card with "See inside"; tools/bone_tissue/patella_cut.py): the kneecap with the ends of the quadriceps tendon and of the patellar ligament, '
                         'cut lengthwise beside its ridge, and the kneecap cut across at about half its height.')
    if limb:
        m['notes_v2'] = ('A cut view (opened from a part card with "See inside"; tools/bone_tissue/limb_cut.py): a slice across the limb, cut from the models of all its layers at one level and seen from below, '
                         f'and a piece of the edge of one muscle with its bundles and fibres, drawn {rep["full"]["times"]:g} times larger than in life.')
    if SEC == 'cut_sternum':
        m['notes_v2'] = ('A cut view (opened from a part card with "See inside"; tools/bone_tissue/thorax_cut.py): the breastbone with the ends of the rib cartilages, cut from side to side along the middle '
                         f'of its thickness and lengthwise in the median plane; the joint of the left second rib cartilage and the body cut across, both drawn {rep["full"]["times"]:g} times larger than in life.')
    if rib:
        m['notes_v2'] = ('A cut view (opened from a part card with "See inside"; tools/bone_tissue/rib_cut.py): the right rib' + (' with its costal cartilage' if rib <= 10 else '') + ', cut lengthwise along its curve, the lower half seen from above; '
                         + ('the joint between the two and the shaft cut across, both' if rib <= 10 else 'the shaft cut across,') + f' drawn {rep["full"]["times"]:g} times larger than in life.')
    if bone:
        m['notes_v2'] = 'A cut view (opened from a part card with "See inside"; tools/bone_tissue/bone_cut.py): ' + bone['about'].format(times=f'{rep["full"]["times"]:g}')
    if tooth:
        m['notes_v2'] = ('A cut view (opened from a part card with "See inside"; tools/bone_tissue/tooth_cut.py): a tooth in its socket with the jaw around it, cut lengthwise and drawn 4 times larger than in life, '
                         'and the edge of the gum on the side of the cheek or the lip, drawn 16 times larger than in life.')
    write(m, 'models', SEC, 'manifest.json')

    pack = {'version': 1, 'id': SEC, 'section': SEC, 'label': LABEL,
            'files': {'tree': 'tree.json', 'cards': 'cards.json', 'facts': 'facts.json', 'tips': 'tips.json', 'questions': 'questions.json',
                      'entities': 'entities.json', 'relations': 'relations.json'},
            'features': {}, 'models': {'manifest': f'models/{SEC}/manifest.json'}, 'vi_draft': True}
    write(pack, 'content', SEC, 'pack.json')
    write(tree, 'content', SEC, 'tree.json')
    write({'version': 1, 'cards': cards}, 'content', SEC, 'cards.json')
    have_cards = {c['id'] for c in cards}
    told = {q for c in cards if c['id'] in lent or c['id'] in borrowed for v in c['text'].values() for t in v for q in t['facts_in_text']}
    write({'version': 1, 'facts': [f for f in facts if f['about'] in have_cards] + [f for f in lent_facts if f['id'] in told], 'muscles': []}, 'content', SEC, 'facts.json')
    write({'version': 1, 'about': 'No memory tips yet: only real, sourced tips are shown (owner, 2026-12-08).', 'parts': {}}, 'content', SEC, 'tips.json')
    write({'version': 1, 'item_names': {}, 'questions': questions}, 'content', SEC, 'questions.json')
    write({'version': 1, 'pack': SEC, 'entities': []}, 'content', SEC, 'entities.json')
    write({'version': 1, 'pack': SEC, 'relations': [], 'notes': []}, 'content', SEC, 'relations.json')

    # ---------------- shared files
    src = read('content/sources.json')
    have = {s['id'] for s in src['sources']}
    for s in SOURCES:
        sid = 'bt-' + s['id']
        if sid not in have:
            src['sources'].append({'id': sid, 'title': s['title'], 'publisher': s['publisher'], 'url': s['url'],
                                   'licence': 'CC BY-SA 4.0; read and cite' if s['publisher'] == 'wikipedia' else 'not stated; read and cite only',
                                   'use': 'cite', 'lang': s['lang']})
    write_if_changed(src, 'content', 'sources.json', indent=1)
    packs = read('content/packs.json')
    if not any(p['id'] == SEC for p in packs['packs']):
        packs['packs'].append({'id': SEC, 'url': f'content/{SEC}/pack.json'})
    write_if_changed(packs, 'content', 'packs.json', indent=1)
    idx = read('content/index.json')
    for c in cards:
        if c['id'] in lent or home(c['id']) != SEC:
            continue
        row = {'pack': SEC, 'layer': 'bone', 'vi': c['names']['vi'], 'en': c['names']['en'], 'in3d': c['type'] == 'part'}
        if c['type'] == 'group':         # (the index stores a name lower case: the page capitalises it)
            row.update({lang: row[lang][:1].lower() + row[lang][1:] for lang in ('vi', 'en')}, group=True)
        # an entry already there keeps its names as stored (tools/caps owns their case); only its pack follows
        old = idx['entities'].get(c['id'])
        if (c['id'] in NAMED or c['id'] in NAMED_RIB) and old['pack'] in ('skull', 'thorax'):      # (named so far without being shown: a part of its own from here on)
            old = {k: v for k, v in dict(old, in3d=True).items() if k != 'part'}
        idx['entities'][c['id']] = dict(old, pack=SEC) if old else row
    write_if_changed(idx, 'content', 'index.json')
    alt = read('content/alt_names.json')
    for pid in ids:
        if pid in lent:
            continue
        nvi, nen, alt_vi, alt_en, *_r = PARTS[pid]
        row = {}
        if alt_vi:
            row['vi'] = alt_vi
        if alt_en:
            row['en'] = alt_en
        if row:
            alt['names'][pid] = row
        else:
            alt['names'].pop(pid, None)
    write_if_changed(alt, 'content', 'alt_names.json')

    # registry block in index.html
    p = J('index.html')
    s = open(p, encoding='utf-8').read()
    mt = re.search(r'var REG = (\{.*?\}); // registry', s)
    reg = json.loads(mt.group(1))
    entry = {'id': SEC, 'status': 'ready', 'cut_of': cfg['cut_of'], 'cut_home': cfg['home'], **({'cut_pick': cfg['picked']} if cfg['picked'] else {}), **({'moved_parts': cfg['moved']} if cfg.get('moved') else {}), 'label': LABEL, 'vi_draft': True, 'group': cfg['group'], 'layers': ['bone'],
             'pack': f'content/{SEC}/pack.json', 'read': ['tree', 'tips', 'cards', 'facts', 'questions'],
             'features': ['review'], 'cases': ['review'], 'spread_off': True, 'select_focus': True,
             'view': {'focusFit': 'sphere', 'focusSphereFill': 0.6, 'focusMinRadius': 0.01, 'focusMinDistance': 0.05, 'minDistance': 0.03, 'focusMaxDistance': 2.4,
                      'framingCases': [p for p in ('bc_compact_bone', 'bc_osteon', 'bc_nutrient_foramen') if p in ids],
                      # a picked layer is seen from where its cut face shows (the bone and the vault from the front, the block from its corner)
                      # parts spread over the pieces: framed on the femur's upper end, where they show best
                      # the fine parts of the parietal cut are framed on its enlarged piece, where they can be read
                      'partBox': {p: [0.115, -0.05, -0.06, 0.255, 0.05, 0.03] for p in ('bc_diploe', 'bc_red_marrow', 'bc_diploic_vein')} if SEC == 'cut_flat_bone'
                                 # a thin long bone's fine layers are framed on its enlarged end
                                 else {p: rep['full']['piece_box'] for p in ('bc_articular_cartilage', 'bc_periosteum', 'bc_spongy_bone', 'bc_epiphyseal_line', 'bc_endosteum') if p in ids} if rep['full'].get('piece_box') else {},
                      'partView': {p: ('back' if p == 'bc_nutrient_foramen' else 'top' if p in TOP_VIEW else {'compact': 'home'}.get(v[6], 'front')) for p, v in row_of.items() if p in ids}},
             'review': {'skip_kinds': [], 'skip_ids': []}}
    if spine:       # a picked part is framed on whole pieces, so that the picture stays put from part to part: on the two at the top,
                    # the veins on the lengthwise one, the thin end plates on its disc; the parts of the enlarged rings on all three
        bx = {k: np.reshape(v, (2, 3)) for k, v in rep['full']['boxes'].items()}
        both = lambda *q: np.array([np.min([b[0] for b in q], 0), np.max([b[1] for b in q], 0)])
        frame = {p: both(bx['half'], bx['across']) for p in ids}
        if SEC == 'cut_sacrum':      # what only the one of its two cuts shows, on that one; the disc and the hiatus on its lower end
            end = bx['half'].copy()
            end[1, 1] = end[0, 1] + 0.45 * (end[1, 1] - end[0, 1])
            frame.update({'bc_sacral_disc_remains': bx['half'], 'bc_sacral_hiatus': end, **{p: end for p in ids if p.startswith('lig.')}, 'bc_anterior_sacral_foramina': bx['across'], 'bc_posterior_sacral_foramina': bx['across']})
        elif SEC == ATLAS:           # on all four; what a few of them show, on these
            frame = {p: both(*bx.values()) for p in ids}
            frame.update({'bc_basivertebral_vein': bx['half']})
            frame.update({'lig.' + p: bx['frontal'] for p in ('alar', 'atlanto_occipital_capsule', 'lateral_atlanto_occipital', 'lateral_atlantoaxial_capsule')})
            frame.update({'lig.' + p: bx['half'] for p in ('anterior_atlanto_occipital', 'posterior_atlanto_occipital', 'anterior_atlantoaxial')})
            frame.update({p: both(bx['half'], bx['frontal']) for p in ('lig.apical_dens',)})
            frame.update({p: both(bx['half'], bx['across']) for p in ('bc_vertebral_canal', 'lig.posterior_atlantoaxial', 'lig.anterior_longitudinal', 'lig.posterior_longitudinal', 'lig.nuchal')})
        else:
            disc = np.reshape(rep['full']['disc_box'], (2, 3))
            frame.update({'bc_basivertebral_vein': bx['half'], 'lig.zygapophysial_capsules': bx['across']}, bc_cartilage_end_plate=disc + (disc[1] - disc[0]) * [[-0.15], [0.15]])
            frame.update({p: both(*bx.values()) for p in ('bc_anulus_fibrosus', 'bc_nucleus_pulposus')})
        entry['view']['partBox'] = {p: np.round(b, 4).ravel().tolist() for p, b in frame.items()}
        entry['view']['focusSphereFill'] = 0.85
    if SEC == 'cut_patella':      # (the same: on both cuts, the ligament on the one that shows it)
        bx = rep['full']['boxes']
        entry['view']['partBox'] = {p: bx['half'] if p == 'lig.patellar' else [*np.minimum(bx['half'], bx['across'])[:3].tolist(), *np.maximum(bx['half'], bx['across'])[3:].tolist()] for p in ids}
        entry['view']['focusSphereFill'] = 0.85
    if SEC == 'cut_sternum':      # (the same)
        entry['view']['partBox'], turned = sternum_frame(ids, rep['full']['boxes'])
        entry['view']['partView'].update(turned)
        entry['view']['focusSphereFill'] = 0.85
    if rib:                       # (the same)
        entry['view']['partBox'], turned = rib_frame(ids, rep['full'])
        entry['view']['partView'].update(turned)
        entry['view']['focusSphereFill'] = 0.85
    if bone:                      # (the same: on all pieces, or on those that show it best)
        bx = rep['full']['boxes']
        boxes = lambda p: np.array([bx[k] for k in bone['near'].get(p, bx)])
        entry['view']['partBox'] = {p: [*boxes(p)[:, :3].min(0).tolist(), *boxes(p)[:, 3:].max(0).tolist()] for p in ids}
        entry['view']['focusSphereFill'] = 0.85
    if tooth:                     # (the same: what both pieces show, on both; what one of them shows, on that one)
        bx = rep['full']['boxes']
        both = [*np.minimum(bx['whole'], bx['edge'])[:3].tolist(), *np.maximum(bx['whole'], bx['edge'])[3:].tolist()]
        entry['view']['partBox'] = {p: both if p in TOOTH_BOTH else bx['edge' if p == 'bc_gingival_sulcus' else 'whole'] for p in ids}
        tips = rep['full']['parts']['bc_apical_foramen']['bbox']      # (the tiny openings at the tips of the roots: on the ends of the roots)
        room = 0.15 * (bx['whole'][4] - bx['whole'][1])
        near = [*np.maximum(np.subtract(tips['min'], room), bx['whole'][:3]).tolist(), *np.minimum(np.add(tips['max'], room), bx['whole'][3:]).tolist()]
        entry['view']['partBox']['bc_apical_foramen'] = np.round([*near[:2], max(near[2], -0.008), *near[3:]], 4).tolist()
        entry['view']['focusSphereFill'] = 0.85
    if limb:                      # (the same: the slice's parts on the slice, the enlarged piece's on the piece, what both show on both)
        bx = rep['full']['boxes']
        both = [*np.minimum(bx['slice'], bx['piece'])[:3].tolist(), *np.maximum(bx['slice'], bx['piece'])[3:].tolist()]
        entry['view']['partBox'] = {p: both if len(rep['full']['parts'][p]['pieces']) > 1 else bx[rep['full']['parts'][p]['pieces'][0]] for p in ids}
        # (a vessel, a nerve or a tendon is a few mm across: framed with what lies round it, three times closer than the whole
        # slice; a nerve of the skin that is cut in several places, on its trunk)
        for q in ids:
            b = rep['full']['parts'][q]['bbox']
            b = rep['full']['spots'].get(q) or ([*b['min'][:2], *b['max'][:2]] if rep['full']['parts'][q]['pieces'] == ['slice'] and (q in limb.get('close', ()) or max(b['max'][i] - b['min'][i] for i in (0, 1)) < 0.012) else None)
            if b:
                entry['view']['partBox'][q] = np.round([*np.maximum(np.subtract(b[:2], 0.016), bx['slice'][:2]), bx['slice'][2], *np.minimum(np.add(b[2:], 0.016), bx['slice'][3:5]), bx['slice'][5]], 4).tolist()
        entry['view']['focusSphereFill'] = 0.85
    regs = [r for r in reg['regions'] if r['id'] != SEC] + [entry]
    reg['regions'] = regs
    reg['groups'] = [g for g in reg['groups'] if g != 'tissue']
    s = s[:mt.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[mt.end(1):]
    open(p, 'w', encoding='utf-8').write(s)
    print(SEC, f'cards {len(cards)}, questions {len(questions)}')


if __name__ == '__main__':
    main()

"""Ligaments of the pelvis (thread "Add ligaments to the whole body", 2026-12-18). Paired ones are real on both sides.

Names: VTT lecture (dây chằng cùng ụ ngồi, dây chằng cùng gai ngồi: the pelvis's old names "cùng củ", "cùng gai" are
kept as còn gọi), the app's checked names (màng bịt, khớp mu, khớp cùng chậu, khớp cùng – cụt), Physiotutors (VI)
"Tình trạng khớp cùng chậu" (dây chằng liên cốt, dây chằng cùng chậu lưng); the rest built from those and marked draft.
Grouping by joint: Kenhub ("Joints and ligaments of the vertebral column": the sacroiliac joint with the sacrotuberous
and sacrospinous ligaments; "Pubic symphysis") and TeachMeAnatomy ("The sacroiliac joint", "The coccyx").
"""
from common import S, wp

MID, BONES_REGION = 'pelvis_ligaments', 'pelvis'
DATA_VERSION = '2026-12-23.1'   # the ligaments between sacrum and coccyx
MORE_BONE_REGIONS = ['vertebral_column']
TITLE = ('Dây chằng khung chậu', 'Ligaments of the pelvis')
TIPS_SEARCHED = ['tma-sacroiliac-joint', 'kh-sacroiliac-joint', 'tma-pelvic-girdle', 'kh-pubic-symphysis', 'tma-coccyx', 'kh-joints-ligaments-vertebral-column']
VTT = 'vtt-bai-giang-giai-phau-2026'
PT = 'vn-physiotutors-khop-cung-chau'

TREE = {'pelvis': [
    ('joint.sacroiliac', None, None, ['anterior_sacroiliac', 'interosseous_sacroiliac', 'posterior_sacroiliac', 'sacrotuberous', 'sacrospinous']),
    (None, None, None, ['iliolumbar', 'obturator_membrane']),
    ('joint.pubic_symphysis', None, None, ['interpubic_disc', 'superior_pubic', 'inferior_pubic']),
    ('joint.sacrococcygeal', None, None, ['sacrococcygeal', 'intercornual', 'anterior_sacrococcygeal', 'deep_posterior_sacrococcygeal',
                                           'superficial_posterior_sacrococcygeal', 'lateral_sacrococcygeal']),
]}

L = {
    'anterior_sacroiliac': dict(
        vi='dây chằng cùng chậu trước', en='anterior sacro-iliac ligament', la='lig. sacroiliacum anterius', draft=True, bones=['sacrum', 'hip_bone'],
        A=('The anterior sacro-iliac ligament is a thickening of the anterior part of the joint capsule, from the anterior surface of the lateral part of the sacrum to the margin of the auricular surface of the ilium.',
           'Dây chằng cùng chậu trước là phần dày lên ở mặt trước bao khớp, đi từ mặt trước phần bên xương cùng tới bờ diện nhĩ xương chậu.',
           ['tma-sacroiliac-joint', 'wp-anterior-sacroiliac-ligament', 'kh-joints-ligaments-vertebral-column'], ['sacrum.pelvic_surface', 'hip_bone.auricular_surface']),
        F=('It is thin and the weakest of the sacro-iliac ligaments; it reinforces the joint anteriorly.',
           'Dây chằng mỏng, yếu nhất trong các dây chằng cùng chậu; dây chằng tăng cường mặt trước khớp.', ['tma-sacroiliac-joint', 'wp-anterior-sacroiliac-ligament'])),
    'interosseous_sacroiliac': dict(
        vi='dây chằng cùng chậu gian cốt', en='interosseous sacro-iliac ligament', la='lig. sacroiliacum interosseum', alt=['dây chằng liên cốt'], src=[PT],
        bones=['sacrum', 'hip_bone'],
        A=('The interosseous sacro-iliac ligament lies behind and above the joint and connects the tuberosities of the sacrum and the ilium by short strong fibres.',
           'Dây chằng cùng chậu gian cốt nằm sau trên khớp, nối lồi củ xương cùng với lồi chậu bằng những thớ ngắn và khỏe.',
           ['tma-sacroiliac-joint', 'wp-interosseous-sacroiliac-ligament'], ['sacrum.sacral_tuberosity', 'hip_bone.iliac_tuberosity']),
        F=('It is the strongest sacro-iliac ligament; it binds the sacrum to the ilium and helps to bear the weight of the upper part of the body.',
           'Đây là dây chằng cùng chậu khỏe nhất; dây chằng giữ chặt xương cùng với xương chậu và góp phần chịu sức nặng phần trên cơ thể.',
           ['tma-sacroiliac-joint', 'kh-joints-ligaments-vertebral-column', 'wp-interosseous-sacroiliac-ligament'])),
    'posterior_sacroiliac': dict(
        vi='dây chằng cùng chậu sau', en='posterior sacro-iliac ligament', la='lig. sacroiliacum posterius', alt=['dây chằng cùng chậu lưng'], src=[PT],
        bones=['sacrum', 'hip_bone'],
        A=('The posterior sacro-iliac ligament lies behind the joint over the interosseous ligament, from the posterior surface of the sacrum to the iliac tuberosity and the posterior superior iliac spine.',
           'Dây chằng cùng chậu sau nằm sau khớp, phủ lên dây chằng gian cốt, đi từ mặt sau xương cùng tới lồi chậu và gai chậu sau trên.',
           ['tma-sacroiliac-joint', 'wp-posterior-sacroiliac-ligament', 'kh-joints-ligaments-vertebral-column'],
           ['sacrum.dorsal_surface', 'hip_bone.iliac_tuberosity', 'hip_bone.posterior_superior_iliac_spine']),
        F=('It is strong and, with the interosseous ligament, forms the main bond between the sacrum and the hip bone.',
           'Dây chằng khỏe, cùng dây chằng gian cốt tạo thành phương tiện nối chính giữa xương cùng và xương chậu.', ['wp-posterior-sacroiliac-ligament', 'tma-sacroiliac-joint'])),
    'sacrotuberous': dict(
        known=True, la='lig. sacrotuberale', bones=['sacrum', 'coccyx', 'hip_bone'],
        A=('The sacrotuberous ligament runs from the posterior part of the ilium, the lateral border of the sacrum and the coccyx to the ischial tuberosity.',
           'Dây chằng cùng ụ ngồi đi từ phía sau xương chậu, bờ bên xương cùng và xương cụt tới ụ ngồi.',
           ['kh-joints-ligaments-vertebral-column', 'wp-sacrotuberous-ligament'], ['hip_bone.ischial_tuberosity', 'sacrum.dorsal_surface']),
        F=('With the sacrospinous ligament it converts the sciatic notches into the greater and lesser sciatic foramina.',
           'Cùng với dây chằng cùng gai ngồi, dây chằng này biến các khuyết ngồi thành lỗ ngồi lớn và lỗ ngồi bé.',
           ['wp-greater-sciatic-foramen', 'tma-hip-bone', 'wp-lesser-sciatic-foramen'])),
    'sacrospinous': dict(
        known=True, la='lig. sacrospinale', bones=['sacrum', 'coccyx', 'hip_bone'],
        A=('The sacrospinous ligament runs from the lateral border of the lower part of the sacrum and the coccyx to the ischial spine.',
           'Dây chằng cùng gai ngồi đi từ bờ bên phần dưới xương cùng và xương cụt tới gai ngồi.',
           ['kh-joints-ligaments-vertebral-column', 'wp-sacrospinous-ligament'], ['hip_bone.ischial_spine']),
        F=('It converts the greater sciatic notch into the greater sciatic foramen and, with the sacrotuberous ligament, the lesser notch into the lesser sciatic foramen.',
           'Dây chằng biến khuyết ngồi lớn thành lỗ ngồi lớn và, cùng với dây chằng cùng ụ ngồi, biến khuyết ngồi bé thành lỗ ngồi bé.',
           ['wp-sacrospinous-ligament', 'wp-greater-sciatic-foramen', 'tma-hip-bone'])),
    'iliolumbar': dict(
        vi='dây chằng chậu thắt lưng', en='iliolumbar ligament', la='lig. iliolumbale', draft=True, bones=['vertebra_l5', 'vertebra_l4', 'hip_bone'],
        A=('The iliolumbar ligament runs from the tip of the transverse process of the fifth lumbar vertebra, sometimes also of the fourth, to the posterior part of the inner lip of the iliac crest.',
           'Dây chằng chậu thắt lưng đi từ đầu mỏm ngang đốt sống thắt lưng V, đôi khi cả đốt sống thắt lưng IV, tới phần sau mép trong mào chậu.',
           ['wp-iliolumbar-ligament', 'els-iliolumbar'], ['vertebra_l5.transverse_process', 'vertebra_l4.transverse_process', 'hip_bone.iliac_crest_inner_lip']),
        F=('It stabilises the lumbosacral junction and limits its movement.', 'Dây chằng giữ vững vùng nối thắt lưng – cùng và hạn chế cử động ở đây.',
           ['wp-iliolumbar-ligament', 'els-iliolumbar'])),
    'obturator_membrane': dict(
        vi='màng bịt', en='obturator membrane', la='membrana obturatoria', src=['dt-xuong-khop-chi-duoi'], bones=['hip_bone'],
        A=('The obturator membrane is attached to the margin of the obturator foramen and almost closes it, leaving the obturator canal superiorly.',
           'Màng bịt bám vào bờ lỗ bịt và đóng gần kín lỗ này, chỉ chừa lại ống bịt ở phía trên.',
           ['wp-obturator-membrane', 'els-obturator-membrane', 'wp-obturator-foramen'], ['hip_bone.obturator_foramen']),
        F=('It provides a large surface for the attachment of obturator internus and obturator externus.',
           'Màng là chỗ bám rộng cho cơ bịt trong và cơ bịt ngoài.', ['els-obturator-membrane', 'wp-obturator-membrane'])),
    'interpubic_disc': dict(
        vi='đĩa gian mu', en='interpubic disc', la='discus interpubicus', draft=True, bones=['hip_bone'],
        A=('The interpubic disc is the fibrocartilage between the symphysial surfaces of the two pubic bones.',
           'Đĩa gian mu là đĩa sụn sợi nằm giữa mặt khớp mu của hai xương mu.', ['kh-pubic-symphysis', 'wp-pubic-symphysis'], ['hip_bone.symphysial_surface']),
        F=('It unites the two hip bones at the pubic symphysis, allowing only very slight movement and absorbing stress during walking and running.',
           'Đĩa nối hai xương chậu ở khớp mu, chỉ cho phép cử động rất ít và hấp thụ lực khi đi và chạy.', ['kh-pubic-symphysis', 'wp-pubic-symphysis'])),
    'superior_pubic': dict(
        vi='dây chằng mu trên', en='superior pubic ligament', la='lig. pubicum superius', draft=True, bones=['hip_bone'],
        A=('The superior pubic ligament lies along the superior border of the pubic symphysis and extends laterally to the pubic tubercles.',
           'Dây chằng mu trên nằm dọc phía trên khớp mu và trải ra tới các củ mu.', ['kh-pubic-symphysis', 'wp-pubic-symphysis'], ['hip_bone.pubic_tubercle']),
        F=('With the interpubic disc and the inferior pubic ligament it stabilises the pubic symphysis; it reinforces the joint superiorly.',
           'Cùng đĩa gian mu và dây chằng mu dưới, dây chằng giữ vững khớp mu; dây chằng tăng cường khớp ở phía trên.', ['kh-pubic-symphysis', 'els-superior-pubic'])),
    'inferior_pubic': dict(
        vi='dây chằng mu dưới', en='inferior pubic ligament', la='lig. pubicum inferius', alt=['dây chằng cung mu'], draft=True, bones=['hip_bone'],
        A=('The inferior (arcuate) pubic ligament is a thick arched band along the lower border of the pubic symphysis, between the inferior pubic rami.',
           'Dây chằng mu dưới (dây chằng cung mu) là một dải dày hình cung dọc bờ dưới khớp mu, giữa hai ngành dưới xương mu.',
           ['kh-pubic-symphysis', 'wp-pubic-symphysis', 'els-inferior-pubic'], ['hip_bone.inferior_pubic_ramus']),
        F=('It reinforces the pubic symphysis inferiorly; its middle part forms the apex of the pubic arch.', 'Dây chằng tăng cường khớp mu ở phía dưới; phần giữa dây chằng tạo nên đỉnh cung mu.',
           ['kh-pubic-symphysis', 'els-superior-pubic', 'wp-pubic-symphysis', 'els-inferior-pubic'])),
    'sacrococcygeal': dict(
        vi='đĩa gian cùng – cụt', en='sacrococcygeal disc', la=None, draft=True, bones=['sacrum', 'coccyx'],
        A=('The sacrococcygeal disc lies between the apex of the sacrum and the base of the coccyx, like a thin intervertebral disc.',
           'Đĩa gian cùng – cụt nằm giữa đỉnh xương cùng và nền xương cụt, giống một đĩa gian đốt sống mỏng.',
           ['wp-sacrococcygeal-symphysis', 'tma-coccyx'], ['sacrum.apex', 'coccyx.base']),
        F=('It unites the sacrum and the coccyx and allows only slight passive flexion and extension, for example during defecation and childbirth.',
           'Đĩa nối xương cùng với xương cụt và chỉ cho phép gấp duỗi thụ động rất ít, ví dụ khi đại tiện và khi sinh.', ['tma-coccyx', 'wp-sacrococcygeal-symphysis'])),
    'intercornual': dict(
        vi='dây chằng gian sừng cùng – cụt', en='intercornual ligament', la=None, draft=True, bones=['sacrum', 'coccyx'],
        A=('The intercornual ligament runs from the cornu of the sacrum to the cornu of the coccyx.', 'Dây chằng gian sừng đi từ sừng cùng tới sừng cụt.',
           ['tma-coccyx', 'wp-sacrococcygeal-symphysis'], ['sacrum.sacral_cornu', 'coccyx.coccygeal_cornu']),
        F=('It is one of the ligaments that support the sacrococcygeal joint.', 'Đây là một trong các dây chằng giữ vững khớp cùng – cụt.', ['tma-coccyx', 'wp-sacrococcygeal-symphysis'])),
    # the four below are shaped on the app's own bones (tools/ligaments/sacrococcygeal.py): the source atlas has none of them.
    # Left out because the sources differ: what the superficial posterior ligament corresponds to (ligamenta flava or
    # supraspinous ligament), and the median sacral crest as its upper end (two pages) against the edge of the hiatus (three).
    'anterior_sacrococcygeal': dict(
        vi='dây chằng cùng – cụt trước', en='anterior sacrococcygeal ligament', la='lig. sacrococcygeum anterius', draft=True, bones=['sacrum', 'coccyx'],
        A=('The anterior sacrococcygeal ligament runs from the pelvic surface of the sacrum, across the sacrococcygeal joint, to the anterior surface of the coccyx.',
           'Dây chằng cùng – cụt trước đi từ mặt chậu hông xương cùng, bắc qua khớp cùng – cụt, tới mặt trước xương cụt.',
           ['wp-anterior-sacrococcygeal-ligament', 'kh-sacrococcygeal-joint', 'els-anterior-sacrococcygeal'], ['sacrum.pelvic_surface', 'coccyx']),
        F=('It continues the anterior longitudinal ligament downwards and helps to hold the sacrum and the coccyx together.',
           'Dây chằng là phần tiếp nối xuống dưới của dây chằng dọc trước và góp phần giữ xương cùng với xương cụt.',
           ['wp-anterior-sacrococcygeal-ligament', 'tma-coccyx', 'kh-sacrococcygeal-joint'])),
    'deep_posterior_sacrococcygeal': dict(
        vi='dây chằng cùng – cụt sau sâu', en='deep posterior sacrococcygeal ligament', la='lig. sacrococcygeum posterius profundum', draft=True,
        bones=['sacrum', 'coccyx'],
        A=('The deep posterior sacrococcygeal ligament runs from the posterior surface of the body of the fifth sacral vertebra to the posterior surface of the coccyx, deep to the superficial ligament.',
           'Dây chằng cùng – cụt sau sâu đi từ mặt sau thân đốt sống cùng V tới mặt sau xương cụt, nằm dưới dây chằng cùng – cụt sau nông.',
           ['wp-posterior-sacrococcygeal-ligament', 'els-deep-posterior-sacrococcygeal', 'kh-sacrococcygeal-joint', 'tma-coccyx'], ['sacrum', 'coccyx']),
        F=('It corresponds to the posterior longitudinal ligament of the vertebral column and helps to hold the sacrum and the coccyx together.',
           'Dây chằng tương ứng với dây chằng dọc sau của cột sống và góp phần giữ xương cùng với xương cụt.',
           ['wp-posterior-sacrococcygeal-ligament', 'els-deep-posterior-sacrococcygeal'])),
    'superficial_posterior_sacrococcygeal': dict(
        vi='dây chằng cùng – cụt sau nông', en='superficial posterior sacrococcygeal ligament', la='lig. sacrococcygeum posterius superficiale', draft=True,
        bones=['sacrum', 'coccyx'],
        A=('The superficial posterior sacrococcygeal ligament runs from the margin of the sacral hiatus to the posterior surface of the coccyx, covering the deep ligament.',
           'Dây chằng cùng – cụt sau nông đi từ bờ khe cùng tới mặt sau xương cụt, phủ lên dây chằng cùng – cụt sau sâu.',
           ['wp-posterior-sacrococcygeal-ligament', 'els-superficial-posterior-sacrococcygeal', 'kh-sacrococcygeal-joint'], ['sacrum.sacral_hiatus', 'coccyx']),
        F=('It closes the lower end of the sacral canal from behind.', 'Dây chằng đóng kín đầu dưới ống cùng ở phía sau.',
           ['wp-posterior-sacrococcygeal-ligament', 'els-superficial-posterior-sacrococcygeal'])),
    'lateral_sacrococcygeal': dict(
        vi='dây chằng cùng – cụt bên', en='lateral sacrococcygeal ligament', la='lig. sacrococcygeum laterale', draft=True, bones=['sacrum', 'coccyx'],
        A=('The lateral sacrococcygeal ligament runs from the inferolateral angle of the sacrum to the transverse process of the coccyx, one on each side.',
           'Dây chằng cùng – cụt bên đi từ góc dưới ngoài xương cùng tới mỏm ngang xương cụt, mỗi bên có một dây chằng.',
           ['wp-lateral-sacrococcygeal-ligament', 'kh-sacrococcygeal-joint', 'els-lateral-sacrococcygeal'], ['sacrum', 'coccyx']),
        F=('With the other sacrococcygeal ligaments it stabilises the joint; with the sacrum and the coccyx it bounds a foramen for the anterior ramus of the fifth sacral nerve.',
           'Cùng với các dây chằng cùng – cụt khác, dây chằng này giữ vững khớp; cùng với xương cùng và xương cụt, dây chằng giới hạn một lỗ cho nhánh trước của dây thần kinh cùng thứ năm đi qua.',
           ['wp-lateral-sacrococcygeal-ligament', 'rp-coccyx', 'imaios-lateral-sacrococcygeal', 'kh-sacrococcygeal-joint'])),
}

SOURCES = [
    S('tma-sacroiliac-joint', 'The sacroiliac joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/pelvis/joints/sacroiliac/'),
    S('kh-pubic-symphysis', 'Pubic symphysis (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/pubic-symphysis'),
    S('els-iliolumbar', 'Iliolumbar ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/iliolumbar-ligament/18037'),
    S('els-obturator-membrane', 'Obturator membrane (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/obturator-membrane/23041'),
    S('els-superior-pubic', 'Superior pubic ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb-right/superior-pubic-ligament/24258'),
    S('els-inferior-pubic', 'Inferior pubic ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/inferior-pubic-ligament/20471'),
    S(PT, 'Tình trạng khớp cùng chậu (Physiotutors, tiếng Việt)', 'physiotutors', 'https://www.physiotutors.com/vi/conditions/sacroiliac-joint-pain/', lang='vi', use='names'),
    S('kh-sacrococcygeal-joint', 'Sacrococcygeal joint (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/sacrococcygeal-joint'),
    S('els-anterior-sacrococcygeal', 'Anterior sacrococcygeal ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/anterior-sacrococcygeal-ligament/21473'),
    S('els-deep-posterior-sacrococcygeal', 'Deep posterior sacrococcygeal ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/deep-posterior-sacrococcygeal-ligament/22479'),
    S('els-superficial-posterior-sacrococcygeal', 'Superficial posterior sacrococcygeal ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/superficial-posterior-sacrococcygeal-ligament/23109'),
    S('els-lateral-sacrococcygeal', 'Lateral sacrococcygeal ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/lateral-sacrococcygeal-ligament-left/18423'),
    S('rp-coccyx', 'Coccyx (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/coccyx'),
    S('imaios-lateral-sacrococcygeal', 'Lateral sacrococcygeal ligament (IMAIOS e-Anatomy)', 'imaios',
      'https://www.imaios.cn/en/e-anatomy/anatomical-structures/lateral-sacrococcygeal-ligament-1160208'),
] + wp('Anterior sacroiliac ligament', 'Interosseous sacroiliac ligament', 'Posterior sacroiliac ligament', 'Sacrotuberous ligament', 'Sacrospinous ligament',
       'Iliolumbar ligament', 'Obturator membrane', 'Pubic symphysis', 'Sacrococcygeal symphysis', 'Lesser sciatic foramen',
       'Anterior sacrococcygeal ligament', 'Posterior sacrococcygeal ligament', 'Lateral sacrococcygeal ligament')

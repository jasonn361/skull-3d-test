"""Ligaments of the pelvis (thread "Add ligaments to the whole body", 2026-12-18). Paired ones are real on both sides.

Names: VTT lecture (dây chằng cùng ụ ngồi, dây chằng cùng gai ngồi: the pelvis's old names "cùng củ", "cùng gai" are
kept as còn gọi), the app's checked names (màng bịt, khớp mu, khớp cùng chậu, khớp cùng – cụt), Physiotutors (VI)
"Tình trạng khớp cùng chậu" (dây chằng liên cốt, dây chằng cùng chậu lưng); the rest built from those and marked draft.
Grouping by joint: Kenhub ("Joints and ligaments of the vertebral column": the sacroiliac joint with the sacrotuberous
and sacrospinous ligaments; "Pubic symphysis") and TeachMeAnatomy ("The sacroiliac joint", "The coccyx").
"""
from common import S, wp

MID, BONES_REGION = 'pelvis_ligaments', 'pelvis'
MORE_BONE_REGIONS = ['vertebral_column']
TITLE = ('Dây chằng khung chậu', 'Ligaments of the pelvis')
TIPS_SEARCHED = ['tma-sacroiliac-joint', 'kh-sacroiliac-joint', 'tma-pelvic-girdle', 'kh-pubic-symphysis', 'tma-coccyx', 'kh-joints-ligaments-vertebral-column']
VTT = 'vtt-bai-giang-giai-phau-2026'
PT = 'vn-physiotutors-khop-cung-chau'

TREE = {'pelvis': [
    ('joint.sacroiliac', None, None, ['anterior_sacroiliac', 'interosseous_sacroiliac', 'posterior_sacroiliac', 'sacrotuberous', 'sacrospinous']),
    (None, None, None, ['iliolumbar', 'obturator_membrane']),
    ('joint.pubic_symphysis', None, None, ['interpubic_disc', 'superior_pubic', 'inferior_pubic']),
    ('joint.sacrococcygeal', None, None, ['sacrococcygeal', 'intercornual']),
]}

L = {
    'anterior_sacroiliac': dict(
        vi='dây chằng cùng chậu trước', en='anterior sacro-iliac ligament', la='lig. sacroiliacum anterius', draft=True, bones=['sacrum', 'hip_bone'],
        A=('The anterior sacro-iliac ligament is a thickening of the front of the joint capsule, from the front of the lateral part of the sacrum to the edge of the auricular surface of the ilium.',
           'Dây chằng cùng chậu trước là phần dày lên ở mặt trước bao khớp, đi từ mặt trước phần bên xương cùng tới bờ mặt nhĩ xương chậu.',
           ['tma-sacroiliac-joint', 'wp-anterior-sacroiliac-ligament', 'kh-joints-ligaments-vertebral-column'], ['sacrum.pelvic_surface', 'hip_bone.auricular_surface']),
        F=('It is thin and the weakest of the sacro-iliac ligaments; it strengthens the front of the joint.',
           'Dây chằng mỏng, yếu nhất trong các dây chằng cùng chậu; dây chằng tăng cường mặt trước khớp.', ['tma-sacroiliac-joint', 'wp-anterior-sacroiliac-ligament'])),
    'interosseous_sacroiliac': dict(
        vi='dây chằng cùng chậu gian cốt', en='interosseous sacro-iliac ligament', la='lig. sacroiliacum interosseum', alt=['dây chằng liên cốt'], src=[PT],
        bones=['sacrum', 'hip_bone'],
        A=('The interosseous sacro-iliac ligament lies behind and above the joint and joins the tuberosities of the sacrum and the ilium by short strong fibres.',
           'Dây chằng cùng chậu gian cốt nằm sau trên khớp, nối lồi củ xương cùng với lồi chậu bằng những thớ ngắn và khỏe.',
           ['tma-sacroiliac-joint', 'wp-interosseous-sacroiliac-ligament'], ['sacrum.sacral_tuberosity', 'hip_bone.iliac_tuberosity']),
        F=('It is the strongest sacro-iliac ligament; it holds the sacrum and the ilium together and helps carry the weight of the upper body.',
           'Đây là dây chằng cùng chậu khỏe nhất; dây chằng giữ chặt xương cùng với xương chậu và góp phần chịu sức nặng phần trên cơ thể.',
           ['tma-sacroiliac-joint', 'kh-joints-ligaments-vertebral-column', 'wp-interosseous-sacroiliac-ligament'])),
    'posterior_sacroiliac': dict(
        vi='dây chằng cùng chậu sau', en='posterior sacro-iliac ligament', la='lig. sacroiliacum posterius', alt=['dây chằng cùng chậu lưng'], src=[PT],
        bones=['sacrum', 'hip_bone'],
        A=('The posterior sacro-iliac ligament lies behind the joint over the interosseous ligament, from the back of the sacrum to the iliac tuberosity and the posterior superior iliac spine.',
           'Dây chằng cùng chậu sau nằm sau khớp, phủ lên dây chằng gian cốt, đi từ mặt sau xương cùng tới lồi chậu và gai chậu sau trên.',
           ['tma-sacroiliac-joint', 'wp-posterior-sacroiliac-ligament', 'kh-joints-ligaments-vertebral-column'],
           ['sacrum.dorsal_surface', 'hip_bone.iliac_tuberosity', 'hip_bone.posterior_superior_iliac_spine']),
        F=('It is strong and, with the interosseous ligament, forms the main bond between the sacrum and the hip bone.',
           'Dây chằng khỏe, cùng dây chằng gian cốt tạo thành phương tiện nối chính giữa xương cùng và xương chậu.', ['wp-posterior-sacroiliac-ligament', 'tma-sacroiliac-joint'])),
    'sacrotuberous': dict(
        known=True, la='lig. sacrotuberale', bones=['sacrum', 'coccyx', 'hip_bone'],
        A=('The sacrotuberous ligament runs from the back of the ilium, the side of the sacrum and the coccyx to the ischial tuberosity.',
           'Dây chằng cùng ụ ngồi đi từ phía sau xương chậu, bờ bên xương cùng và xương cụt tới ụ ngồi.',
           ['kh-joints-ligaments-vertebral-column', 'wp-sacrotuberous-ligament'], ['hip_bone.ischial_tuberosity', 'sacrum.dorsal_surface']),
        F=('With the sacrospinous ligament it turns the sciatic notches into the greater and lesser sciatic foramina.',
           'Cùng dây chằng cùng gai ngồi, dây chằng biến các khuyết ngồi thành lỗ ngồi lớn và lỗ ngồi bé.',
           ['wp-greater-sciatic-foramen', 'tma-hip-bone', 'wp-lesser-sciatic-foramen'])),
    'sacrospinous': dict(
        known=True, la='lig. sacrospinale', bones=['sacrum', 'coccyx', 'hip_bone'],
        A=('The sacrospinous ligament runs from the side of the lower sacrum and the coccyx to the ischial spine.',
           'Dây chằng cùng gai ngồi đi từ bờ bên phần dưới xương cùng và xương cụt tới gai ngồi.',
           ['kh-joints-ligaments-vertebral-column', 'wp-sacrospinous-ligament'], ['hip_bone.ischial_spine']),
        F=('It turns the greater sciatic notch into the greater sciatic foramen and, with the sacrotuberous ligament, the lesser notch into the lesser sciatic foramen.',
           'Dây chằng biến khuyết ngồi lớn thành lỗ ngồi lớn và, cùng dây chằng cùng ụ ngồi, biến khuyết ngồi bé thành lỗ ngồi bé.',
           ['wp-sacrospinous-ligament', 'wp-greater-sciatic-foramen', 'tma-hip-bone'])),
    'iliolumbar': dict(
        vi='dây chằng chậu thắt lưng', en='iliolumbar ligament', la='lig. iliolumbale', draft=True, bones=['vertebra_l5', 'hip_bone'],
        A=('The iliolumbar ligament runs from the tip of the transverse process of the fifth lumbar vertebra to the back of the inner lip of the iliac crest.',
           'Dây chằng chậu thắt lưng đi từ đầu mỏm ngang đốt sống thắt lưng V tới phần sau mép trong mào chậu.',
           ['wp-iliolumbar-ligament', 'els-iliolumbar'], ['vertebra_l5.transverse_process', 'hip_bone.iliac_crest_inner_lip']),
        F=('It steadies the lumbosacral junction and limits its movement.', 'Dây chằng giữ vững vùng nối thắt lưng – cùng và hạn chế cử động ở đây.',
           ['wp-iliolumbar-ligament', 'els-iliolumbar'])),
    'obturator_membrane': dict(
        vi='màng bịt', en='obturator membrane', la='membrana obturatoria', src=['dt-xuong-khop-chi-duoi'], bones=['hip_bone'],
        A=('The obturator membrane is attached to the margin of the obturator foramen and closes almost all of it, leaving the obturator canal at the top.',
           'Màng bịt bám vào bờ lỗ bịt và đóng gần kín lỗ này, chỉ chừa lại ống bịt ở phía trên.',
           ['wp-obturator-membrane', 'els-obturator-membrane', 'wp-obturator-foramen'], ['hip_bone.obturator_foramen']),
        F=('It gives a large surface for the attachment of the obturator internus and obturator externus muscles.',
           'Màng là chỗ bám rộng cho cơ bịt trong và cơ bịt ngoài.', ['els-obturator-membrane', 'wp-obturator-membrane'])),
    'interpubic_disc': dict(
        vi='đĩa gian mu', en='interpubic disc', la='discus interpubicus', draft=True, bones=['hip_bone'],
        A=('The interpubic disc is the fibrocartilage between the symphysial surfaces of the two pubic bones.',
           'Đĩa gian mu là đĩa sụn sợi nằm giữa mặt khớp mu của hai xương mu.', ['kh-pubic-symphysis', 'wp-pubic-symphysis'], ['hip_bone.symphysial_surface']),
        F=('It joins the two hip bones at the pubic symphysis, allowing only very small movement and absorbing stress when walking and running.',
           'Đĩa nối hai xương chậu ở khớp mu, chỉ cho phép cử động rất ít và hấp thụ lực khi đi và chạy.', ['kh-pubic-symphysis', 'wp-pubic-symphysis'])),
    'superior_pubic': dict(
        vi='dây chằng mu trên', en='superior pubic ligament', la='lig. pubicum superius', draft=True, bones=['hip_bone'],
        A=('The superior pubic ligament lies along the top of the pubic symphysis and reaches out to the pubic tubercles.',
           'Dây chằng mu trên nằm dọc phía trên khớp mu và trải ra tới các củ mu.', ['kh-pubic-symphysis', 'wp-pubic-symphysis'], ['hip_bone.pubic_tubercle']),
        F=('With the interpubic disc and the inferior pubic ligament it keeps the pubic symphysis stable; it strengthens the joint from above.',
           'Cùng đĩa gian mu và dây chằng mu dưới, dây chằng giữ vững khớp mu; dây chằng tăng cường khớp ở phía trên.', ['kh-pubic-symphysis', 'els-superior-pubic'])),
    'inferior_pubic': dict(
        vi='dây chằng mu dưới', en='inferior pubic ligament', la='lig. pubicum inferius', alt=['dây chằng cung mu'], draft=True, bones=['hip_bone'],
        A=('The inferior (arcuate) pubic ligament is a thick arched band along the lower border of the pubic symphysis, between the inferior pubic rami.',
           'Dây chằng mu dưới (dây chằng cung mu) là một dải dày hình cung dọc bờ dưới khớp mu, giữa hai ngành dưới xương mu.',
           ['kh-pubic-symphysis', 'wp-pubic-symphysis', 'els-inferior-pubic'], ['hip_bone.inferior_pubic_ramus']),
        F=('It strengthens the pubic symphysis from below; its middle forms the top of the pubic arch.', 'Dây chằng tăng cường khớp mu ở phía dưới; phần giữa dây chằng tạo nên đỉnh cung mu.',
           ['kh-pubic-symphysis', 'els-superior-pubic', 'wp-pubic-symphysis', 'els-inferior-pubic'])),
    'sacrococcygeal': dict(
        vi='đĩa gian cùng – cụt', en='sacrococcygeal disc', la=None, draft=True, bones=['sacrum', 'coccyx'],
        A=('The sacrococcygeal disc lies between the apex of the sacrum and the base of the coccyx, like a thin intervertebral disc.',
           'Đĩa gian cùng – cụt nằm giữa đỉnh xương cùng và nền xương cụt, giống một đĩa gian đốt sống mỏng.',
           ['wp-sacrococcygeal-symphysis', 'tma-coccyx'], ['sacrum.apex', 'coccyx.base']),
        F=('It joins the sacrum and the coccyx and allows only small passive bending, for example during defecation and childbirth.',
           'Đĩa nối xương cùng với xương cụt và chỉ cho phép gấp duỗi thụ động rất ít, ví dụ khi đại tiện và khi sinh.', ['tma-coccyx', 'wp-sacrococcygeal-symphysis'])),
    'intercornual': dict(
        vi='dây chằng gian sừng cùng – cụt', en='intercornual ligament', la=None, draft=True, bones=['sacrum', 'coccyx'],
        A=('The intercornual ligament runs from the cornu of the sacrum to the cornu of the coccyx.', 'Dây chằng gian sừng đi từ sừng cùng tới sừng cụt.',
           ['tma-coccyx', 'wp-sacrococcygeal-symphysis'], ['sacrum.sacral_cornu', 'coccyx.coccygeal_cornu']),
        F=('It is one of the ligaments that support the sacrococcygeal joint.', 'Đây là một trong các dây chằng giữ vững khớp cùng – cụt.', ['tma-coccyx', 'wp-sacrococcygeal-symphysis'])),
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
] + wp('Anterior sacroiliac ligament', 'Interosseous sacroiliac ligament', 'Posterior sacroiliac ligament', 'Sacrotuberous ligament', 'Sacrospinous ligament',
       'Iliolumbar ligament', 'Obturator membrane', 'Pubic symphysis', 'Sacrococcygeal symphysis', 'Lesser sciatic foramen')

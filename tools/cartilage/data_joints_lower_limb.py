"""What is said about the joint-surface (articular) cartilage of the leg (member region lower_limb_joint_cartilages).
The shapes, the Vietnamese and English names and the joint group of each part are in joints_lower_limb.py (the rules
tools/cartilage/articular.py builds from); this file adds the cards: what each sheet covers, what it does, and what
else two sources agree on. tools/cartilage/build_content.py writes the content from both.

Where it shows (the person's choice, decision card of 2026-12-21, "No button, nothing moves"): with the ligament
layer, "beside menisci and discs". So the parts are listed inside the joints' own groups of the ligament tree
("Khớp hông", "Khớp gối", ...), before that joint's capsule and ligaments: the VTT book describes every joint as
"Mặt khớp" first, then "Phương tiện nối khớp" (book pages 108 to 111). No group of their own (none in the book).

Names: "sụn khớp" + the book's name of the joint surface (VTT 5.2.1.8 to 5.2.1.11); for the joints of the foot, which
the book only names, "sụn khớp của" + the joint's name as the ligament tree has it. No Vietnamese book names the
sheets one by one, so they are pattern names (draft); Terminologia Anatomica has no term for them (Latin: none).

No landmarks of their own: no textbook names a part of a cartilage sheet; the named surfaces under them (diện nguyệt,
diện bánh chè, ròng rọc sên, ...) are the bones' own landmarks and stay there.

Every fact: two sources or more that say it (the pages were read on 2026-12-22; the sentence each one gives is
quoted beside the source list below). "also" names facts the leg's bone pack already has (checked there), shown as
extra lines here as the ligament cards do."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(ROOT, 'tools', 'ligaments')]
import joints_lower_limb as J  # noqa: E402
from tones import CARTILAGE  # noqa: E402   (reads it from js/tissue.js)

MEMBER = J.MEMBER
MODEL_STEM = 'cartilages'                 # models/lower_limb_joint_cartilages/cartilages_{level}.glb
BASE = 'lower_limb'
LAYER_OF = ['lower_limb']
REG_LAYER = 'ligament'                    # registry "layers": shown with the ligament layer
AFTER = 'lower_limb_ligaments'            # registry place: the tree join needs the ligaments' tree before this one
TREE_LAYER = 'ligament'
TREE_JOIN = True                          # js/joined.js: listed inside the ligament member's joint groups
# Shown with the ligament layer (the person's choice), but a cartilage is no ligament: its card's group line says
# what it is, and it has the one colour of all cartilage in both looks (person, 2026-12-22: in the pale grey-white of the
# first build the cartilage could not be told from the capsule and ligaments beside it). It stands in js/tissue.js: change
# it there.
PART = {'class': 'joint_cartilage', 'layer': 'ligament', 'material': 'ligament',
        'color': CARTILAGE, 'natural': CARTILAGE}
CLASSES = {'joint_cartilage': {'en': 'Joint cartilage', 'vi': 'Sụn khớp'}}
CARD_TYPE = 'ligament'
ENTITY_LAYER = 'bone'                     # Relations tab: on a bone's card it stands with the joints, not among the ligaments
INDEX_LAYER = 'ligament'                  # content/index.json: the layer it is shown with
REL_TYPE = 'covers'                       # its row with the bone (content/relation_types.json)
LABEL = {'vi': 'Sụn khớp chi dưới', 'en': 'Joint cartilage of the lower limb'}
TEXTBOOK = ('VTT chương 5 Chi dưới, 5.2.1.8 Khớp hông, 5.2.1.9 Khớp gối, 5.2.1.10 Khớp chày mác, 5.2.1.11 Các khớp bàn '
            'chân (trang 108 đến 111): mỗi khớp tả "Mặt khớp" trước, rồi "Phương tiện nối khớp"')
SHELLS = True                             # models/<member>/shells.json (articular.py): the bone each run of points lies on
NO_LANDMARKS = 'no textbook names a part of a joint cartilage; the surfaces under it are the bones\' own landmarks'

# ---- sources (id, title, publisher, url, language, licence); the others are in content/sources.json already
SOURCES = [
    ('tma-synovial-joint', 'Synovial Joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/the-basics/joints-basic/synovial-joint/', 'en', 'All rights reserved; read and cited, not copied'),
    ('wp-synovial-joint', 'Synovial joint', 'wikipedia', 'https://en.wikipedia.org/wiki/Synovial_joint', 'en', 'CC BY-SA 4.0; read and cite'),
    ('wp-subtalar-joint', 'Subtalar joint', 'wikipedia', 'https://en.wikipedia.org/wiki/Subtalar_joint', 'en', 'CC BY-SA 4.0; read and cite'),
    ('sumayyah-patella-lecture', 'Sumayyah E. Lecture 4, Patella (slides)', 'slideshare', 'https://www.slideshare.net/slideshow/lec-4-patella/230276977', 'en', 'Copyright; read and cite'),
    ('rp-patella', 'Patella (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/patella', 'en', 'CC BY-NC-SA 3.0; read and cite'),
    ('adam-1998-cartilage-thickness', 'Adam C, Eckstein F, Milz S, Putz R. The distribution of cartilage thickness within the joints of the lower limb of elderly individuals. J Anat 1998;193:203-214', 'journal of anatomy', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC1467840/', 'en', 'publisher copyright; read and cite only'),
    ('shepherd-seedhom-1999-cartilage-thickness', 'Shepherd DET, Seedhom BB. Thickness of human articular cartilage in joints of the lower limb. Ann Rheum Dis 1999;58:27-34', 'annals of the rheumatic diseases', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC1752762/', 'en', 'publisher copyright; read and cite only'),
]
VTT = 'vtt-bai-giang-giai-phau-2026'      # "Mặt khớp" of each joint (pages 108 to 111); "sụn che phủ" (page 110)
TYH = 'tyh-xuong-khop-chi-duoi'           # the Hanoi text: the surfaces of each joint of the leg
TYH_G = 'tyh-dai-cuong-khop'              # "Mặt khớp ... được phủ bằng sụn khớp; sụn khớp thuộc loại sụn trong. Lớp sụn này làm cho mặt
#                                           khớp nhẵn và dễ trượt." and "Riêng sụn khớp được nuôi dưỡng bằng chất hoạt dịch."
TMA_SYN = 'tma-synovial-joint'            # "covered by a thin layer of hyaline cartilage"; "minimising friction upon joint movement,
#                                           absorbing shock"; "relatively avascular ... nutrients from the synovial fluid"
WP_SYN = 'wp-synovial-joint'              # "covered by a layer of hyaline cartilage ... functions to absorb shock and reduce friction"
WP_HY = 'bt-w-hyaline'                    # "It contains no nerves or blood vessels"
KH_AC = 'bt-kh-artcart'                   # "prevents friction between the bones"; "doesn't have any blood vessels, nerves"
TMA_HIP = 'tma-hip-joint'                 # "Both the acetabulum and head of femur are covered in articular cartilage"
TMA_FEM = 'tma-femur'                     # the head: "covered with articular cartilage (except for a small depression - the fovea ...)"
TMA_KNEE = 'tma-knee-joint'               # "The joint surfaces are lined with hyaline cartilage"; tibiofemoral and patellofemoral
TMA_TF = 'tma-tibiofibular-joints'        # "The articular surfaces of the proximal tibiofibular joint are lined with hyaline cartilage"
TMA_ANK = 'tma-ankle-joint'               # "a bracket shaped socket, covered in hyaline cartilage"
TMA_SUB = 'tma-subtalar-joint'            # the two posterior facets; "these surfaces are covered by articular cartilage"
WP_ACE = 'wp-acetabulum'                  # "the lunate surface, where the joint is made with the head of the femur"; "lined with ... articular cartilage"
WP_HIP = 'wp-hip'                         # "Both joint surfaces are covered with ... articular hyaline cartilage"
WP_FH = 'wp-femoral-head'                 # "coated with cartilage in the fresh state, except over ... the fovea capitis"
WP_KNEE = 'wp-knee'                       # "Cartilage ... makes certain that the joint surfaces can slide easily over each other"
WP_PAT = 'wp-patella'                     # "the articular surface ... covered by hyaline cartilage, which can reach a maximal thickness of 6 mm";
#                                           "among the thickest in the human body"
SUM_PAT = 'sumayyah-patella-lecture'      # "Posterior surface is articular in upper three fourths and non articular in its lower one fourth"
RP_PAT = 'rp-patella'                     # "articular cartilage, which is the thickest in the body, as much as 5 mm in some adults"
WP_STF = 'wp-superior-tibiofibular-joint'  # "flat, oval facets covered with cartilage"
WP_ANK = 'wp-ankle'                       # "The joint surface of all bones in the ankle is covered with articular cartilage"
WP_TALUS = 'wp-talus'
WP_SUB = 'wp-subtalar-joint'              # "a synovial joint ... a plane joint"
WP_TCN = 'wp-talocalcaneonavicular'       # the head of the talus in the socket of the navicular and the calcaneus
WP_CC = 'wp-calcaneocuboid-joint'         # "the joint between the calcaneus and the cuboid bone"
WP_CAL = 'wp-calcaneus'
WP_CN = 'wp-cuneonavicular-joint'         # "formed between the navicular bone and the three cuneiform bones"; "gliding movements"
WP_IC = 'wp-intercuneiform-joints'        # among the cuneiforms, and "the joint between the cuboid and lateral cuneiform"; "a slight gliding"
WP_TMT = 'wp-tarsometatarsal-joints'      # the three cuneiforms and the cuboid with the bases of the metatarsals; "slight gliding"
WP_IMT = 'wp-intermetatarsal-joints'      # "between the base of metatarsal bones"; "a slight gliding"
WP_MTP = 'wp-mtp-joints'                  # "between the metatarsal bones of the foot and the proximal ... phalanges"
WP_IP = 'wp-ip-joints-foot'               # "between the phalanx bones of the toes"; hinge joints
ADAM = 'adam-1998-cartilage-thickness'    # mean thickness: knee 1.9 mm, hip 1.3 mm, ankle 1.0 mm
SS = 'shepherd-seedhom-1999-cartilage-thickness'   # knee thicker than hip and ankle in all 11 sets; hip thicker than ankle in 10 of 11

# ---- lines that many cards share (each card gets its own fact of it)
NATURE = ('nature', 'composition', 'extra',
          'Sụn khớp là sụn trong. Sụn này không có mạch máu và được nuôi dưỡng nhờ hoạt dịch.',
          'Articular cartilage is hyaline cartilage. It is avascular and is nourished by the synovial fluid.',
          [TYH_G, TMA_SYN, WP_HY])
ORDER = ('thickness_order', 'shape', 'extra',
         'Trong ba khớp lớn của chi dưới, sụn khớp gối dày nhất, rồi đến sụn khớp hông; sụn khớp cổ chân mỏng nhất.',
         'Of the three large joints of the lower limb, the knee has the thickest articular cartilage, followed by the hip; the ankle has the thinnest.',
         [ADAM, SS])
SMOOTH = [TYH_G, TMA_SYN, WP_SYN]         # the surface is made smooth; friction is reduced


def covers(vi, en, src):
    return ('o', 'attachment', 'core', 'Che phủ: ' + vi, 'Covers: ' + en, src)


def does(vi, en, src=None):
    return ('a', 'function', 'core', 'Chức năng: ' + vi, 'Function: ' + en, src or SMOOTH)


CARDS = {
    # ---------------------------------------------------------------- hip
    'cart.acetabulum': {
        'facts': [
            covers('diện nguyệt của ổ cối, là phần ổ cối tiếp khớp với chỏm xương đùi.',
                   'the lunate surface of the acetabulum, the part of the socket that articulates with the head of the femur.',
                   [TMA_HIP, WP_ACE, TYH]),
            does('làm mặt ổ cối trơn nhẵn, giảm ma sát khi chỏm xương đùi xoay trong ổ cối.',
                 'keeps the socket smooth and reduces friction as the head of the femur rotates in it.', [TYH_G, TMA_SYN, WP_ACE]),
            NATURE, ORDER],
        'also': ['f.hip_bone.acetabular_fossa.fat'],
    },
    'cart.femoral_head': {
        'facts': [
            covers('toàn bộ chỏm xương đùi, trừ hõm chỏm đùi.',
                   'the whole head of the femur except the fovea.', [TMA_FEM, WP_FH, TYH]),
            does('làm mặt chỏm xương đùi trơn nhẵn, giảm ma sát khi chỏm xoay trong ổ cối.',
                 'keeps the head of the femur smooth and reduces friction as it rotates in the socket.', [TYH_G, TMA_SYN, WP_HIP]),
            NATURE, ORDER],
        'also': ['f.femur.fovea.identity'],
    },
    # ---------------------------------------------------------------- knee
    'cart.femoral_condyles': {
        'facts': [
            covers('mặt khớp của lồi cầu trong và lồi cầu ngoài xương đùi, cùng diện bánh chè ở phía trước.',
                   'the articular surfaces of the medial and lateral condyles of the femur, and the patellar surface in front.',
                   [TMA_KNEE, TYH, VTT]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi xương đùi chuyển động trên xương chày và khi xương bánh chè trượt trên xương đùi.',
                 'keeps the surface smooth and reduces friction as the femur moves on the tibia and the patella glides on the femur.',
                 [TYH_G, TMA_SYN, WP_KNEE]),
            NATURE, ORDER],
        'also': ['f.femur.patellar_surface.groove'],
    },
    'cart.tibial_plateau': {
        'facts': [
            covers('hai diện khớp trên của xương chày, mỗi diện nằm trên một lồi cầu.',
                   'the two superior articular surfaces of the tibia, one on each condyle.', [TMA_KNEE, TYH, VTT]),
            does('làm diện khớp trên của xương chày trơn nhẵn, giảm ma sát khi lồi cầu xương đùi chuyển động trên đó.',
                 'keeps the superior articular surfaces of the tibia smooth and reduces friction as the condyles of the femur move on them.',
                 [TYH_G, TMA_SYN, WP_KNEE]),
            NATURE, ORDER],
        'also': ['f.tibia.superior_articular_surface.medial_meniscus', 'f.tibia.superior_articular_surface.lateral_meniscus'],
    },
    'cart.patella': {
        'facts': [
            covers('mặt khớp ở mặt sau xương bánh chè.',
                   'the articular surface of the patella, on its posterior aspect.', [WP_PAT, TMA_KNEE, TYH]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi xương bánh chè trượt trên diện bánh chè của xương đùi.',
                 'keeps the surface smooth and reduces friction as the patella glides on the patellar surface of the femur.',
                 [TYH_G, TMA_SYN, WP_KNEE]),
            ('thickest', 'shape', 'extra',
             'Đây là một trong những lớp sụn khớp dày nhất cơ thể: ở người lớn có thể dày tới 5 đến 6 mm.',
             'It is among the thickest articular cartilages in the body: up to 5 to 6 mm thick in adults.', [WP_PAT, RP_PAT]),
            ('bare_apex', 'shape', 'extra',
             'Sụn chỉ phủ phần trên của mặt sau; phần dưới, ở sau đỉnh xương bánh chè, không có sụn.',
             'It covers only the upper part of the posterior surface; the lower part, behind the apex, is not covered by cartilage.', [WP_PAT, SUM_PAT, VTT]),
            NATURE],
        'also': ['f.patella.articular_surface.ridge'],
    },
    # ---------------------------------------------------------------- superior tibiofibular joint
    'cart.fibular_facet_of_tibia': {
        'facts': [
            covers('diện khớp mác của xương chày, ở phần sau dưới của lồi cầu ngoài.',
                   'the fibular articular facet of the tibia, on the posteroinferior aspect of the lateral condyle.', [TMA_TF, WP_STF, TYH, VTT]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi chỏm xương mác trượt nhẹ trên xương chày.',
                 'keeps the facet smooth and reduces friction as the head of the fibula glides slightly on the tibia.',
                 [TYH_G, TMA_SYN, TMA_TF]),
            NATURE],
    },
    'cart.head_of_fibula': {
        'facts': [
            covers('diện khớp chỏm mác, ở phía trong chỏm xương mác.',
                   'the articular facet of the head of the fibula, on its medial side.', [TMA_TF, WP_STF, TYH, VTT]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi chỏm xương mác trượt nhẹ trên xương chày.',
                 'keeps the facet smooth and reduces friction as the head of the fibula glides slightly on the tibia.',
                 [TYH_G, TMA_SYN, TMA_TF]),
            NATURE],
    },
    # ---------------------------------------------------------------- ankle
    'cart.distal_tibia': {
        'facts': [
            covers('diện khớp dưới và diện khớp mắt cá của xương chày.',
                   'the inferior articular surface of the tibia and the articular facet of the medial malleolus.',
                   [TMA_ANK, WP_ANK, TYH, VTT]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi ròng rọc xương sên chuyển động dưới xương chày.',
                 'keeps the surface smooth and reduces friction as the trochlea of the talus moves under the tibia.',
                 [TYH_G, TMA_SYN, WP_ANK]),
            NATURE, ORDER],
        'also': ['f.tibia.fibular_notch.syndesmosis'],
    },
    'cart.lateral_malleolus': {
        'facts': [
            covers('diện khớp mắt cá xương mác, ở mặt trong mắt cá ngoài.',
                   'the malleolar articular facet, on the medial side of the lateral malleolus of the fibula.',
                   [TMA_ANK, WP_ANK, TYH, VTT]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi mặt ngoài ròng rọc xương sên trượt trên mắt cá ngoài.',
                 'keeps the facet smooth and reduces friction as the lateral side of the trochlea of the talus glides on the malleolus.',
                 [TYH_G, TMA_SYN, WP_ANK]),
            NATURE, ORDER],
    },
    'cart.trochlea_of_talus': {
        'facts': [
            covers('ròng rọc xương sên, gồm mặt trên, diện mắt cá trong và diện mắt cá ngoài.',
                   'the trochlea of the talus, namely its superior surface and its medial and lateral malleolar surfaces.',
                   [TYH, VTT, TMA_ANK, WP_ANK]),
            does('làm ròng rọc xương sên trơn nhẵn, giảm ma sát khi xương sên chuyển động giữa xương chày và hai mắt cá.',
                 'keeps the trochlea smooth and reduces friction as the talus moves between the tibia and the two malleoli.',
                 [TYH_G, TMA_SYN, WP_ANK]),
            NATURE, ORDER],
        'also': ['f.talus.trochlea.wider_front'],
    },
    # ---------------------------------------------------------------- the joints of the foot (one part for each joint)
    'cart.subtalar': {
        'facts': [
            covers('mặt khớp gót sau ở mặt dưới thân xương sên và mặt khớp sên sau ở mặt trên xương gót.',
                   'the posterior calcaneal facet on the inferior surface of the body of the talus and the posterior talar facet on the superior surface of the calcaneus.',
                   [TMA_SUB, WP_TALUS, TYH]),
            does('làm hai mặt khớp trơn nhẵn, giảm ma sát giữa xương sên và xương gót khi bàn chân nghiêng vào trong và ra ngoài.',
                 'keeps the two facets smooth and reduces friction between the talus and the calcaneus during inversion and eversion of the foot.',
                 [TYH_G, TMA_SYN, TMA_SUB, WP_SUB]),
            NATURE],
    },
    'cart.talocalcaneonavicular': {
        'facts': [
            covers('chỏm xương sên, mặt khớp sên của xương ghe và các mặt khớp sên trước và giữa của xương gót.',
                   'the head of the talus, the talar surface of the navicular and the anterior and middle talar facets of the calcaneus.',
                   [WP_TCN, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi chỏm xương sên xoay trong ổ do xương ghe và xương gót tạo nên.',
                 'keeps the surfaces smooth and reduces friction as the head of the talus rotates in the socket formed by the navicular and the calcaneus.',
                 [TYH_G, TMA_SYN, WP_TCN]),
            NATURE],
    },
    'cart.calcaneocuboid': {
        'facts': [
            covers('mặt khớp hộp ở đầu trước xương gót và mặt khớp gót của xương hộp.',
                   'the cuboid surface at the anterior end of the calcaneus and the calcaneal surface of the cuboid.',
                   [WP_CC, WP_CAL, TYH]),
            does('làm hai mặt khớp trơn nhẵn, giảm ma sát giữa xương gót và xương hộp.',
                 'keeps the two surfaces smooth and reduces friction between the calcaneus and the cuboid.', [TYH_G, TMA_SYN, WP_SYN]),
            NATURE],
    },
    'cart.cuneonavicular': {
        'facts': [
            covers('các mặt khớp giữa xương ghe và ba xương chêm.',
                   'the facets between the navicular and the three cuneiforms.', [WP_CN, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi các xương này trượt nhẹ lên nhau.',
                 'keeps the facets smooth and reduces friction as these bones glide slightly on each other.', [TYH_G, TMA_SYN, WP_CN]),
            NATURE],
    },
    'cart.intercuneiform': {
        'facts': [
            covers('các mặt khớp giữa ba xương chêm với nhau.',
                   'the facets between the three cuneiforms.', [WP_IC, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi các xương chêm trượt nhẹ lên nhau.',
                 'keeps the facets smooth and reduces friction as the cuneiforms glide slightly on each other.', [TYH_G, TMA_SYN, WP_IC]),
            NATURE],
    },
    'cart.cuneocuboid': {
        'facts': [
            covers('các mặt khớp giữa xương chêm ngoài và xương hộp.',
                   'the facets between the lateral cuneiform and the cuboid.', [WP_IC, 'wp-cuboid']),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi hai xương trượt nhẹ lên nhau.',
                 'keeps the facets smooth and reduces friction as the two bones glide slightly on each other.', [TYH_G, TMA_SYN, WP_IC]),
            NATURE],
    },
    'cart.tarsometatarsal': {
        'facts': [
            covers('các mặt khớp giữa ba xương chêm và xương hộp với nền năm xương đốt bàn chân.',
                   'the facets by which the three cuneiforms and the cuboid articulate with the bases of the five metatarsals.', [WP_TMT, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi các xương này trượt nhẹ lên nhau.',
                 'keeps the facets smooth and reduces friction as these bones glide slightly on each other.', [TYH_G, TMA_SYN, WP_TMT]),
            NATURE],
    },
    'cart.intermetatarsal': {
        'facts': [
            covers('các mặt khớp ở mặt bên của nền các xương đốt bàn chân II đến V.',
                   'the facets on the sides of the bases of the second to fifth metatarsals.', [WP_IMT, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi nền các xương đốt bàn chân trượt nhẹ lên nhau.',
                 'keeps the facets smooth and reduces friction as the bases of the metatarsals glide slightly on each other.',
                 [TYH_G, TMA_SYN, WP_IMT]),
            NATURE],
    },
    'cart.metatarsophalangeal': {
        'facts': [
            covers('chỏm các xương đốt bàn chân và nền các đốt gần ngón chân; ở ngón cái còn có mặt khớp của hai xương vừng.',
                   'the heads of the metatarsals and the bases of the proximal phalanges; at the big toe also the facets of the two sesamoid bones.',
                   [WP_MTP, TYH, 'wp-first-metatarsal']),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi các ngón chân cử động trên chỏm xương đốt bàn chân.',
                 'keeps the surfaces smooth and reduces friction as the toes move on the heads of the metatarsals.', [TYH_G, TMA_SYN, WP_SYN]),
            NATURE],
        'also': ['f.sesamoids_foot.grooves'],
    },
    'cart.interphalangeal_foot': {
        'facts': [
            covers('chỏm và nền các đốt ngón chân ở những chỗ các đốt tiếp khớp với nhau.',
                   'the heads and bases of the phalanges of the toes where they articulate.', [WP_IP, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi các đốt ngón chân gấp và duỗi.',
                 'keeps the surfaces smooth and reduces friction as the toes flex and extend.', [TYH_G, TMA_SYN, WP_IP]),
            NATURE],
    },
}

# ---- the parts: names and joint group from the model's rules, the bones each lies on
_tree = json.load(open(os.path.join(ROOT, 'content', AFTER, 'tree.json'), encoding='utf-8'))
_groups = {}                              # the ligament tree's joint groups: id -> (heading, group node)
for _h in _tree['nodes']:
    for _l in _h['children']:
        for _g in _l['children']:
            if isinstance(_g, dict) and _g.get('kind') == 'group':
                _groups[_g['id']] = (_h, _g)
_home = {'l_hip': 'hip', 'l_knee': 'knee', 'l_ankle': 'ankle', 'l_foot': 'foot'}

PARTS, HOME, _by_group = {}, {}, {}
for _p in J.PARTS:
    _cid = _p['id'][:-2]
    _bones = list(dict.fromkeys(s['bone'][:-2] for s in _p['pieces']))
    _c = CARDS[_cid]
    PARTS[_cid] = {'vi': _p['vi'], 'en': _p['en'], 'la': None, 'draft': True, 'alt_vi': _c.get('alt_vi', []),
                   'facts': _c['facts'], 'bone_facts': _c.get('also', []), 'rel': [(b, 'o') for b in _bones]}
    HOME[_cid] = _home[_groups[_p['group']][0]['id']]
    _by_group.setdefault(_p['group'], []).append(_cid)
assert set(CARDS) == set(PARTS), sorted(set(CARDS) ^ set(PARTS))

# the Parts panel: the ligament tree's own headings and joint groups (same ids and names), holding only these parts;
# js/joined.js puts them in front of that joint's capsule and ligaments
TREE = []
for _h in _tree['nodes']:
    _gs = [{'id': g['id'], 'label': g['label'], 'children': _by_group[g['id']]}
           for l in _h['children'] for g in l['children'] if isinstance(g, dict) and g.get('id') in _by_group]
    if _gs:
        TREE.append({'id': _h['id'], 'label': _h['label'], 'groups': _gs})

# memory tips: none found for a sheet of joint cartilage in the sources read (the pages above); "checked" lists them
TIPS = {}
TIPS_SEARCHED = [TMA_SYN, TMA_HIP, TMA_KNEE, TMA_ANK, TMA_SUB, TMA_TF, WP_SYN, WP_HY, KH_AC, WP_PAT, RP_PAT, TYH_G, TYH]

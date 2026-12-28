"""What is said about the joint-surface (articular) cartilage of the arm (member region upper_limb_joint_cartilages).
The shapes, the Vietnamese and English names and the joint group of each part are in joints_upper_limb.py (the rules
tools/cartilage/articular.py builds from); this file adds the cards, as data_joints_lower_limb.py does for the leg
(where the person's choice, the colour, the names and the rule for landmarks are explained; they are the same here).

The parts are listed inside the joints' own groups of the arm's ligament tree, before that joint's capsule and
ligaments: the VTT book describes every joint as "Mặt khớp" first, then "Phương tiện nối khớp" (book pages 80 to 83).

Every fact: two sources or more that say it (the pages were read on 2026-12-22; what each one says is noted beside the
source list below). "also" names facts the arm's bone pack already has (checked there).

What the cards leave out on purpose: the kind of cartilage at the clavicle's two joints and at the intercarpal joints,
because the app shows no fact its sources disagree on. Sternoclavicular: textbooks call it fibrocartilage
(TeachMeAnatomy, Radiopaedia), but a 2024 study of the joint (Mok et al., Clinical Anatomy, PMC12522086) finds hyaline
cartilage there too and calls the question open. Acromioclavicular: TeachMeAnatomy and Kenhub call it fibrocartilage,
Radiopaedia hyaline, and a review (Saccomanno et al. 2014, Joints 2:87, PMC4295671) has hyaline cartilage turn into
fibrocartilage by the age of 17 (acromion) and about 24 (clavicle). Intercarpal: the general texts give synovial
joints hyaline cartilage, Kenhub gives these fibrocartilage."""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import joints_upper_limb as J  # noqa: E402
from data_joints_lower_limb import PART, CLASSES, CARD_TYPE, ENTITY_LAYER, INDEX_LAYER, REL_TYPE, NATURE, covers, does  # noqa: E402,F401

MEMBER = J.MEMBER
MODEL_STEM = 'cartilages'                 # models/upper_limb_joint_cartilages/cartilages_{level}.glb
DATA_VERSION = '2026-12-23.1'             # raised when the shapes change after a release (js/still.js, js/places.js: pictures and pins kept from the old ones)
BASE = 'upper_limb'
LAYER_OF = ['upper_limb']
REG_LAYER = 'ligament'                    # registry "layers": shown with the ligament layer
AFTER = 'upper_limb_ligaments'            # registry place: the tree join needs the ligaments' tree before this one
TREE_LAYER = 'ligament'
TREE_JOIN = True                          # js/joined.js: listed inside the ligament member's joint groups
LABEL = {'vi': 'Sụn khớp chi trên', 'en': 'Joint cartilage of the upper limb'}
TEXTBOOK = ('VTT chương 4 Chi trên, 4.2.1.7 Khớp vai, 4.2.1.8 Khớp khuỷu, 4.2.1.9 Khớp quay - trụ dưới, 4.2.1.10 Khớp '
            'quay - cổ tay (trang 80 đến 83): mỗi khớp tả "Mặt khớp" trước, rồi "Phương tiện nối khớp"')
SHELLS = True                             # models/<member>/shells.json (articular.py): the bone each run of points lies on
NO_LANDMARKS = 'no textbook names a part of a joint cartilage; the surfaces under it are the bones\' own landmarks'

# ---- sources (id, title, publisher, url, language, licence); the others are in content/sources.json already
SOURCES = [
    ('fornalski-2003-elbow', 'Fornalski S, Gupta R, Lee TQ. Anatomy and Biomechanics of the Elbow Joint. Tech Hand Up Extrem Surg 2003;7(4):168-178', 'techniques in hand & upper extremity surgery', 'https://courses.washington.edu/bioen520/notes/Elbow_Anatomy_&_Biomechanics_(Fornalski,).pdf', 'en', 'Copyright; read and cite'),
    ('morrey-elbow-anatomy', 'Morrey BF. Anatomy of the Elbow Joint (The Elbow and Its Disorders, chapter 2)', 'musculoskeletal key', 'https://musculoskeletalkey.com/anatomy-of-the-elbow-joint/', 'en', 'Copyright; read and cite'),
    ('islam-2020-elbow', 'Islam SU, Glover A, MacFarlane RJ, Mehta N, Waseem M. The Anatomy and Biomechanics of the Elbow. Open Orthop J 2020;14:95', 'the open orthopaedics journal', 'https://openorthopaedicsjournal.com/VOLUME/14/PAGE/95/', 'en', 'CC BY 4.0; read and cite'),
    ('totlis-2019-trochlear-notch', 'Totlis T, Otountzidis N, Papadopoulos S, et al. Ulnar trochlear notch articular surface has three morphological patterns: a neglected major anatomical feature. Surg Radiol Anat 2019;41:1333-1336', 'surgical and radiologic anatomy', 'https://link.springer.com/article/10.1007/s00276-019-02310-y', 'en', 'Copyright; abstract read and cited'),
    ('ao-2017-bare-area', 'Ao R, Zhang X, Li D, Chen F, Zhou J, Yu B. The Bare Area of the Proximal Ulna: An Anatomic Study With Relevance to Chevron Osteotomy. J Hand Surg Am 2017;42(6):471.e1-471.e6', 'journal of hand surgery', 'https://pesquisa.bvsalud.org/perinatal/resource/es/mdl-28365147', 'en', 'Copyright; abstract read and cited'),
    ('tma-synovial-joint', 'Synovial Joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/the-basics/joints-basic/synovial-joint/', 'en', 'All rights reserved; read and cited, not copied'),
    ('wp-synovial-joint', 'Synovial joint', 'wikipedia', 'https://en.wikipedia.org/wiki/Synovial_joint', 'en', 'CC BY-SA 4.0; read and cite'),
    ('wp-carpometacarpal-joint', 'Carpometacarpal joint', 'wikipedia', 'https://en.wikipedia.org/wiki/Carpometacarpal_joint', 'en', 'CC BY-SA 4.0; read and cite'),
    ('wp-intercarpal-joints', 'Intercarpal joints', 'wikipedia', 'https://en.wikipedia.org/wiki/Intercarpal_joints', 'en', 'CC BY-SA 4.0; read and cite'),
    ('wp-intermetacarpal-joints', 'Intermetacarpal joints', 'wikipedia', 'https://en.wikipedia.org/wiki/Intermetacarpal_joints', 'en', 'CC BY-SA 4.0; read and cite'),
    ('els-intermetacarpal-joints', 'Intermetacarpal joints (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb-left/intermetacarpal-joints-left/18677', 'en', 'not stated; read and cite only'),
    ('wp-midcarpal-joint', 'Midcarpal joint', 'wikipedia', 'https://en.wikipedia.org/wiki/Midcarpal_joint', 'en', 'CC BY-SA 4.0; read and cite'),
    ('wp-head-of-radius', 'Head of radius', 'wikipedia', 'https://en.wikipedia.org/wiki/Head_of_radius', 'en', 'CC BY-SA 4.0; read and cite'),
    ('loy-2018-shoulder-cartilage', 'Loy et al. A Biomechanical and Structural Comparison of Articular Cartilage and Subchondral Bone of the Glenoid and Humeral Head. Orthop J Sports Med 2018;6(7):2325967118785854', 'orthopaedic journal of sports medicine', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC6055107/', 'en', 'publisher copyright; read and cite only'),
    ('zhang-2018-shoulder-cartilage', 'Zhang H, Heckelman LN, Spritzer CE, et al. In Vivo Assessment of Exercise-Induced Glenohumeral Cartilage Strain. Orthop J Sports Med 2018, doi 10.1177/2325967118784518', 'orthopaedic journal of sports medicine', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC6047251/', 'en', 'publisher copyright; read and cite only'),
]
FOR = 'fornalski-2003-elbow'              # "The trochleocapitellar groove ... is a point of articulation for the rim of the radial head"; "The
#                                           midportion of the sigmoid notch is usually devoid of articular cartilage"; "Approximately
#                                           240 degrees of the radial head has hyaline (articular) cartilage"
MOR = 'morrey-elbow-anatomy'              # "the rim of the radial head articulates with this groove throughout the arc of flexion"; in most
#                                           people a transverse non-articular band divides the notch; 240 degrees of the radial head
ISL = 'islam-2020-elbow'                  # "The articular cartilage is usually discontinuous at the center of the greater sigmoid fossa"; "an
#                                           arc of approximately 240 degrees of the rim"
TOT = 'totlis-2019-trochlear-notch'       # 273 bones: separate olecranon and coronoid facets 60.4 %, partly joined 27.5 %, one facet 12.1 %
AO = 'ao-2017-bare-area'                  # 38 elbows: "The bare area existed in all 38 cadavers", 4.0 mm (1.0 to 8.6)
VTT = 'vtt-bai-giang-giai-phau-2026'      # "Mặt khớp" of the shoulder, elbow, distal radioulnar and radiocarpal joints (pages 80 to 83);
#                                           the head of the humerus "có sụn khớp che phủ"
TYH = 'tyh-xuong-khop-chi-tren'           # the Hanoi text: "Các mặt khớp" of each joint of the free upper limb; the joints of the hand
TYH_G = 'tyh-dai-cuong-khop'              # "Mặt khớp ... được phủ bằng sụn khớp ... làm cho mặt khớp nhẵn và dễ trượt"
TMA_SYN = 'tma-synovial-joint'            # "minimising friction upon joint movement, absorbing shock"
WP_SYN = 'wp-synovial-joint'              # "covered by a layer of hyaline cartilage ... functions to absorb shock and reduce friction"
TMA_SC = 'tma-sternoclavicular-joint'     # the sternal end of the clavicle, the manubrium, the first costal cartilage; "a large degree of mobility"
WP_SC = 'wp-sternoclavicular-joint'       # "The articular surface of the clavicle ... is invested with a layer of cartilage"; "almost all
#                                           actions of the shoulder girdle or the scapula will cause some motion at this joint"
TMA_AC = 'tma-acromioclavicular-joint'    # the lateral end of the clavicle and the acromion; "lined with fibrocartilage - as opposed to
#                                           hyaline cartilage"; "a gliding movement ... along with a small amount of axial rotation"
WP_AC = 'wp-acromioclavicular-joint'      # between the acromion and the clavicle
TMA_SH = 'tma-shoulder-joint'             # the head of the humerus and the glenoid cavity; "covered with hyaline cartilage"
WP_SH = 'wp-shoulder-joint'               # ball and socket: the head of the humerus in the glenoid fossa
WP_GF = 'wp-glenoid-fossa'                # "The cavity surface is covered with cartilage in the fresh state, and its margins ... give
#                                           attachment to a fibrocartilaginous structure, the glenoid labrum"
LOY = 'loy-2018-shoulder-cartilage'       # "The overall AC thickness was significantly higher on the glenoid" (2.08 and 1.42 mm)
ZHANG = 'zhang-2018-shoulder-cartilage'   # before exercise: humeral head 1.0 mm, glenoid 1.3 mm
TMA_EL = 'tma-elbow-joint'                # trochlear notch with trochlea, head of radius with capitulum; flexion and extension
TMA_RU = 'tma-radioulnar-joints'          # head of radius with radial notch; ulnar notch with head of ulna; pronation and supination
WP_EL = 'wp-elbow'                        # the same three pairs of surfaces
WP_HR = 'wp-head-of-radius'               # "a shallow cup ... for articulation with the capitulum"; the circumference with the radial notch
WP_DRU = 'wp-distal-radioulnar-articulation'   # "formed by the head of ulna, and the ulnar notch of the distal radius"; a pivot joint
TMA_W = 'tma-wrist-joint'                 # the radius and the articular disc with the proximal row (not the pisiform); flexion, extension, side to side
WP_W = 'wp-wrist'
WP_ICJ = 'wp-intercarpal-joints'          # "joints of the carpal bones"
WP_MC = 'wp-midcarpal-joint'              # "a gliding type of joint"
KH_ICJ = 'kh-intercarpal-joints'          # synovial plane joints between adjacent carpal bones; gliding; "lined with fibrocartilage"
WP_CMC = 'wp-carpometacarpal-joint'       # "articulate the distal row of carpal bones and the proximal bases of the five metacarpal bones"
KH_CMC = 'kh-cmc-joints'                  # the distal carpal bones and the bases of metacarpals 2 to 5; "lined with hyaline cartilage"
WP_IMC = 'wp-intermetacarpal-joints'      # "The bases of the second, third, fourth and fifth metacarpal bones articulate with one another
#                                           by small surfaces covered with cartilage"
KH_MCB = 'kh-metacarpal-bones'            # "The bases of the metacarpals 2-5 also articulate with each other"; the third with the fourth
#                                           by two oval surfaces, the fourth with the fifth by a single elongated facet
VTT_MC = VTT                              # page 79: "Trừ xương đốt bàn tay I, mỗi xương đều khớp với xương đốt bàn tay bên cạnh"
ELS_IMC = 'els-intermetacarpal-joints'    # "plane synovial joints"; "permit slight gliding"
TMA_MCP = 'tma-mcp-joint'                 # "between the metacarpal head and the base of the proximal phalanx"; "lined by hyaline cartilage"
WP_MCP = 'wp-metacarpophalangeal-joint'
TMA_PIP = 'tma-pip-joint'                 # head of the proximal phalanx and base of the middle; a hinge: flexion and extension
WP_IP = 'wp-interphalangeal-joints-of-the-hand'

THICKER = ('thicker_glenoid', 'shape', 'extra',
           'Ở khớp vai, sụn khớp của ổ chảo trung bình dày hơn sụn khớp của chỏm xương cánh tay.',
           'At the shoulder, the articular cartilage of the glenoid cavity is on average thicker than that of the head of the humerus.',
           [LOY, ZHANG])

CARDS = {
    # ---------------------------------------------------------------- the two joints of the clavicle
    'cart.sternal_end_of_clavicle': {
        'facts': [
            covers('diện khớp ức ở đầu trong xương đòn, nơi tiếp khớp với cán xương ức và sụn sườn I.',
                   'the sternal articular surface at the medial end of the clavicle, which articulates with the manubrium and the first costal cartilage.',
                   [TMA_SC, WP_SC]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi xương đòn chuyển động theo vai.',
                 'keeps the surface smooth and reduces friction as the clavicle moves with the shoulder.', [TYH_G, TMA_SYN, WP_SC])],
    },
    'cart.acromioclavicular': {
        'facts': [
            covers('diện khớp mỏm cùng của xương đòn và diện khớp đòn ở mỏm cùng vai.',
                   'the acromial facet of the clavicle and the clavicular facet of the acromion.', [TMA_AC, WP_AC]),
            does('làm hai mặt khớp trơn nhẵn, giảm ma sát khi xương vai trượt nhẹ ở đầu ngoài xương đòn.',
                 'keeps the two facets smooth and reduces friction as the scapula glides slightly on the lateral end of the clavicle.',
                 [TYH_G, TMA_SYN, TMA_AC])],
    },
    # ---------------------------------------------------------------- shoulder
    'cart.head_of_humerus': {
        'facts': [
            covers('chỏm xương cánh tay, khối tròn nhẵn tiếp khớp với ổ chảo.',
                   'the head of the humerus, the smooth rounded part that articulates with the glenoid cavity.', [VTT, TMA_SH, TYH]),
            does('làm chỏm xương cánh tay trơn nhẵn, giảm ma sát khi chỏm xoay trong ổ chảo.',
                 'keeps the head of the humerus smooth and reduces friction as it rotates in the glenoid cavity.',
                 [TYH_G, TMA_SYN, WP_SH]),
            NATURE, THICKER],
    },
    'cart.glenoid_cavity': {
        'facts': [
            covers('ổ chảo xương vai, phần lòng nằm trong vành sụn viền ổ chảo.',
                   'the glenoid cavity of the scapula, the concavity within the ring of the glenoid labrum.', [WP_GF, TMA_SH, TYH]),
            does('làm ổ chảo trơn nhẵn, giảm ma sát khi chỏm xương cánh tay xoay trong đó.',
                 'keeps the glenoid cavity smooth and reduces friction as the head of the humerus rotates in it.',
                 [TYH_G, TMA_SYN, WP_SH]),
            NATURE, THICKER],
        'also': ['f.scapula.glenoid_cavity.labrum'],
    },
    # ---------------------------------------------------------------- elbow
    'cart.distal_humerus': {
        'facts': [
            covers('chỏm con và ròng rọc ở đầu dưới xương cánh tay.',
                   'the capitulum and the trochlea at the lower end of the humerus.', [VTT, TYH, TMA_EL, WP_EL]),
            does('làm chỏm con và ròng rọc trơn nhẵn, giảm ma sát khi khuỷu tay gấp và duỗi.',
                 'keeps the capitulum and the trochlea smooth and reduces friction as the elbow flexes and extends.',
                 [TYH_G, TMA_SYN, TMA_EL]),
            NATURE,
            ('groove', 'shape', 'extra',
             'Sụn phủ cả rãnh giữa chỏm con và ròng rọc; vành chỏm xương quay trượt trong rãnh này khi khuỷu tay gấp và duỗi.',
             'It also covers the groove between the capitulum and the trochlea; the rim of the head of the radius glides in it as the elbow flexes and extends.',
             [FOR, MOR])],
    },
    'cart.proximal_ulna': {
        'facts': [
            covers('khuyết ròng rọc và khuyết quay ở đầu trên xương trụ.',
                   'the trochlear notch and the radial notch at the upper end of the ulna.', [VTT, TYH, TMA_EL, TMA_RU]),
            does('làm hai khuyết trơn nhẵn, giảm ma sát khi ròng rọc xương cánh tay và chỏm xương quay chuyển động trên đó.',
                 'keeps the two notches smooth and reduces friction as the trochlea of the humerus and the head of the radius move in them.',
                 [TYH_G, TMA_SYN, TMA_EL, TMA_RU]),
            NATURE,
            ('bare_strip', 'shape', 'extra',
             'Ở đa số người, một dải xương hẹp không có sụn chạy ngang qua giữa khuyết ròng rọc, ngăn cách sụn của mỏm khuỷu với sụn của mỏm vẹt.',
             'In most people a narrow strip of bare bone crosses the middle of the trochlear notch and separates the cartilage of the olecranon from that of the coronoid process.',
             [FOR, MOR, ISL, TOT, AO])],
    },
    'cart.head_of_radius': {
        'facts': [
            covers('đài quay ở đỉnh chỏm xương quay và diện khớp vòng xương quay ở quanh chỏm.',
                   'the articular facet on the superior surface of the head of the radius and the articular circumference around the head.', [VTT, TYH, WP_HR]),
            does('làm chỏm xương quay trơn nhẵn, giảm ma sát khi khuỷu tay gấp, duỗi và khi cẳng tay sấp, ngửa.',
                 'keeps the head of the radius smooth and reduces friction as the elbow flexes and extends and as the forearm pronates and supinates.',
                 [TYH_G, TMA_SYN, WP_HR]),
            NATURE,
            ('bare_third', 'shape', 'extra',
             'Sụn phủ kín đài quay nhưng chỉ phủ khoảng 240° của diện khớp vòng xương quay; một phần ba còn lại, ở phía ngoài, không có sụn.',
             'It covers the whole articular facet but only about 240° of the articular circumference; the remaining third, on the lateral side, is not covered by cartilage.',
             [FOR, MOR, ISL])],
    },
    # ---------------------------------------------------------------- distal radioulnar joint
    'cart.head_of_ulna': {
        'facts': [
            covers('mặt bên của chỏm xương trụ, nơi tiếp khớp với xương quay, và mặt dưới của chỏm, nơi áp vào đĩa khớp.',
                   'the side of the head of the ulna, where it articulates with the radius, and its inferior surface, which lies against the articular disc.',
                   [VTT, TYH]),
            does('làm chỏm xương trụ trơn nhẵn, giảm ma sát khi xương quay xoay quanh chỏm lúc cẳng tay sấp và ngửa.',
                 'keeps the head of the ulna smooth and reduces friction as the radius rotates around it during pronation and supination of the forearm.',
                 [TYH_G, TMA_SYN, TMA_RU, WP_DRU]),
            NATURE],
    },
    'cart.ulnar_notch_of_radius': {
        'facts': [
            covers('khuyết trụ ở mặt trong đầu dưới xương quay.',
                   'the ulnar notch on the medial side of the lower end of the radius.', [VTT, TYH, TMA_RU, WP_DRU]),
            does('làm khuyết trụ trơn nhẵn, giảm ma sát khi xương quay xoay quanh chỏm xương trụ lúc cẳng tay sấp và ngửa.',
                 'keeps the notch smooth and reduces friction as the radius rotates around the head of the ulna during pronation and supination of the forearm.',
                 [TYH_G, TMA_SYN, TMA_RU, WP_DRU]),
            NATURE],
    },
    # ---------------------------------------------------------------- radiocarpal joint
    'cart.carpal_surface_of_radius': {
        'facts': [
            covers('diện khớp cổ tay ở đầu dưới xương quay, nơi tiếp khớp với xương thuyền và xương nguyệt.',
                   'the carpal articular surface at the lower end of the radius, which articulates with the scaphoid and the lunate.',
                   [VTT, TYH, TMA_W]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi bàn tay gấp, duỗi và nghiêng sang hai bên ở cổ tay.',
                 'keeps the surface smooth and reduces friction as the hand flexes, extends and deviates to either side at the wrist.',
                 [TYH_G, TMA_SYN, TMA_W]),
            NATURE],
    },
    'cart.proximal_carpal_row': {
        'facts': [
            covers('mặt trên của xương thuyền, xương nguyệt và xương tháp, nơi tiếp khớp với xương quay và đĩa khớp.',
                   'the proximal surfaces of the scaphoid, lunate and triquetrum, which articulate with the radius and the articular disc.',
                   [TYH, TMA_W]),
            does('làm mặt khớp trơn nhẵn, giảm ma sát khi hàng trên xương cổ tay chuyển động dưới xương quay và đĩa khớp.',
                 'keeps the surface smooth and reduces friction as the proximal row moves under the radius and the disc.',
                 [TYH_G, TMA_SYN, TMA_W]),
            NATURE],
    },
    # ---------------------------------------------------------------- the joints of the hand (one part for each kind of joint)
    'cart.intercarpal': {
        'facts': [
            covers('các mặt khớp giữa các xương cổ tay với nhau.',
                   'the facets between the carpal bones.', [WP_ICJ, KH_ICJ, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi các xương cổ tay trượt nhẹ trên nhau.',
                 'keeps the facets smooth and reduces friction as the carpal bones glide slightly on each other.',
                 [TYH_G, TMA_SYN, WP_MC, KH_ICJ])],
    },
    'cart.carpometacarpal': {
        'facts': [
            covers('các mặt khớp giữa hàng dưới xương cổ tay và nền năm xương đốt bàn tay.',
                   'the facets between the distal row of carpal bones and the bases of the five metacarpals.',
                   [WP_CMC, KH_CMC, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi nền các xương đốt bàn tay chuyển động trên hàng dưới xương cổ tay.',
                 'keeps the facets smooth and reduces friction as the bases of the metacarpals move on the distal row.',
                 [TYH_G, TMA_SYN, WP_SYN]),
            NATURE],
    },
    'cart.intermetacarpal': {
        'facts': [
            covers('các mặt khớp ở mặt bên của nền các xương đốt bàn tay II đến V kề nhau.',
                   'the facets on the adjacent sides of the bases of the second to fifth metacarpals.', [WP_IMC, KH_MCB, VTT_MC]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi nền các xương đốt bàn tay trượt nhẹ trên nhau.',
                 'keeps the facets smooth and reduces friction as the bases of the metacarpals glide slightly on each other.',
                 [TYH_G, TMA_SYN, ELS_IMC]),
            NATURE],
    },
    'cart.metacarpophalangeal': {
        'facts': [
            covers('chỏm các xương đốt bàn tay và nền các đốt gần ngón tay.',
                   'the heads of the metacarpals and the bases of the proximal phalanges.', [TMA_MCP, WP_MCP, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi các ngón tay cử động trên chỏm xương đốt bàn tay.',
                 'keeps the surfaces smooth and reduces friction as the fingers move on the heads of the metacarpals.',
                 [TYH_G, TMA_SYN, TMA_MCP]),
            NATURE],
    },
    'cart.interphalangeal_hand': {
        'facts': [
            covers('chỏm và nền các đốt ngón tay ở những chỗ các đốt tiếp khớp với nhau.',
                   'the heads and bases of the phalanges of the fingers where they articulate.', [TMA_PIP, WP_IP, TYH]),
            does('làm các mặt khớp trơn nhẵn, giảm ma sát khi các ngón tay gấp và duỗi.',
                 'keeps the surfaces smooth and reduces friction as the fingers flex and extend.', [TYH_G, TMA_SYN, TMA_PIP]),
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
_home = {'lg_shoulder': 'shoulder', 'lg_forearm': 'forearm', 'lg_wrist': 'wrist', 'lg_hand': 'hand'}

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
TIPS_SEARCHED = [TMA_SYN, TMA_SC, TMA_AC, TMA_SH, TMA_EL, TMA_RU, TMA_W, TMA_MCP, TMA_PIP, WP_SYN, WP_SC, WP_AC, WP_SH, WP_GF, WP_EL,
                 WP_HR, WP_DRU, WP_W, WP_CMC, WP_ICJ, TYH_G, TYH]

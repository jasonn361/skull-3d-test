"""The words on the cards of a muscle's parts (heads, bellies, its fibres of one kind): what each one is, from two agreeing sources, its
Latin name and its row in the search. Before this 66 of these 69 cards said nothing but a name (person, 2026-12-18: "every new part
ships complete"). Their painted areas: build.py.

HEADS: {pack: {muscle: {head: (names, Latin, lines)}}}
  names   None: the card's names stay. Else (vi, en): the name it takes, one of its own and no longer "part of" the muscle's. A name that
          only follows the VTT book stands in tools/names/vtt_names.py SWAP, with its page.
  Latin   a term of TA98 (tools/latin_names); None: TA98 has none
  lines   (what the line is about, vi, en, sources). The facts are about the head's card, not about the muscle, so that the questions
          on the muscle's own ends (tools/soft_questions) do not take them. The three parts of the pectoralis major have theirs from
          tools/relations/vtt_ends.py (none here).
Not said, because the sources differ: how many vertebrae a bundle of multifidus passes over; on which side of the thumb each head of
flexor pollicis brevis ends; which head of the lateral pterygoid ends on the disc.
The levator ani's second part is the puborectalis: it is the lowest of the three, and right and left meet behind the anal canal in a
sling (VTT p. 335, Hà Nội, TeachMeAnatomy). The atlas calls it "pubo-analis", which is the fibres that end in the wall of the canal.

    python3 tools/soft_landmarks/heads.py           (idempotent: replaces what it made)
    python3 tools/soft_landmarks/heads.py --check   writes nothing; exit 1 when something is left to do
then  python3 tools/names/vtt_names.py;  python3 -I tools/latin_names/build.py TA98_SQLITE;
      python3 tools/soft_questions/build.py --keep PACK...;  node tools/relations/across.mjs"""
import copy, os, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'names'))
from vtt_names import load as read, save  # noqa: E402

VTT, YT, YC, YA, YL = 'vtt-bai-giang-giai-phau-2026', 'tyh-co-mac-co-than', 'tyh-co-dau', 'tyh-co-cang-tay-ban-tay', 'tyh-co-cang-chan-ban-chan'
KH_BACK, KH_TRAP, KH_LEV, KH_FDS = 'kh-intrinsic-back-muscles', 'kh-trapezius', 'kh-levatores-costarum', 'kh-flexor-digitorum-superficialis'
T_BACK, T_TRAP, T_FLOOR, T_FACE, T_LARYNX = 'tma-back-intrinsic', 'tma-back-superficial', 'tma-pelvic-floor', 'tma-facial-expression', 'tma-larynx-muscles'
T_SHOULDER, T_ARM, T_FRONT, T_REAR, T_HAND = 'tma-shoulder-intrinsic', 'tma-upper-arm', 'tma-anterior-forearm', 'tma-posterior-forearm', 'tma-hand-muscles'
W_ORB, W_CRICO, W_THYRO, W_ADD, W_FDS = 'wp-orbicularis-oculi', 'wp-cricothyroid-muscle', 'wp-thyroarytenoid-muscle', 'wp-adductor-pollicis-muscle', 'wp-flexor-digitorum-superficialis-muscle'
ARCH = 'elsevier-tendinous-arch-of-levator-ani'


def source(sid, title, publisher, url, licence):
    return {'id': sid, 'title': title, 'publisher': publisher, 'url': url, 'licence': licence, 'use': 'cite', 'lang': 'en'}


WIKI, CC = 'https://en.wikipedia.org/wiki/', 'CC BY-SA 4.0'
SOURCES = [
    source(KH_TRAP, 'Trapezius muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/trapezius-muscle', 'read and cite only'),
    source(T_ARM, 'Muscles of the upper arm (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/upper-limb/muscles/upper-arm/', 'read and cite only'),
    source(ARCH, 'Tendinous arch of levator ani (Elsevier Complete Anatomy)', 'elsevier',
           'https://www.elsevier.com/resources/anatomy/connective-tissue/fasciae/tendinous-arch-of-levator-ani/20558', 'not stated; read and cite only'),
    source(W_ORB, 'Orbicularis oculi muscle (Wikipedia)', 'wikipedia', WIKI + 'Orbicularis_oculi_muscle', CC),
    source(W_CRICO, 'Cricothyroid muscle (Wikipedia)', 'wikipedia', WIKI + 'Cricothyroid_muscle', CC),
    source(W_THYRO, 'Thyroarytenoid muscle (Wikipedia)', 'wikipedia', WIKI + 'Thyroarytenoid_muscle', CC),
    source(W_ADD, 'Adductor pollicis muscle (Wikipedia)', 'wikipedia', WIKI + 'Adductor_pollicis_muscle', CC),
    source(W_FDS, 'Flexor digitorum superficialis muscle (Wikipedia)', 'wikipedia', WIKI + 'Flexor_digitorum_superficialis_muscle', CC),
]

IS = 'identity'
BETWEEN = ('between', 'Thần kinh giữa và động mạch trụ đi giữa hai đầu của cơ này.', 'The median nerve and the ulnar artery pass between the two heads of this muscle.', (T_FRONT, W_FDS))
W_ILIO, W_LONG, W_SPIN, W_SEMI, W_MULT, W_INTER = 'wp-iliocostalis', 'wp-longissimus', 'wp-spinalis', 'wp-semispinalis', 'wp-multifidus', 'wp-interspinales'

HEADS = {
    'back_muscles': {
        'trapezius': {
            'descending_part': (None, 'pars descendens', [
                (IS, 'Phần xuống đi từ đường gáy trên, ụ chẩm ngoài và dây chằng gáy xuống 1/3 ngoài xương đòn.',
                 'The descending part passes downwards from the superior nuchal line, the external occipital protuberance and the nuchal ligament to the lateral third of the clavicle.', (KH_TRAP, 'wp-trapezius')),
                ('action', 'Phần này nâng xương vai.', 'It elevates the scapula.', (KH_TRAP, T_TRAP, 'wp-trapezius'))]),
            'transverse_part': (None, 'pars transversa', [
                (IS, 'Phần ngang đi từ mỏm gai các đốt sống cổ VII đến ngực III sang mỏm cùng vai và gai vai.',
                 'The transverse part runs from the spinous processes of C7 to T3 across to the acromion and the spine of the scapula.', (KH_TRAP, 'wp-trapezius')),
                ('action', 'Phần này kéo xương vai về phía cột sống.', 'It retracts the scapula, drawing it towards the vertebral column.', (KH_TRAP, T_TRAP, 'wp-trapezius'))]),
            'ascending_part': (None, 'pars ascendens', [
                (IS, 'Phần lên đi từ mỏm gai các đốt sống ngực IV đến XII lên đầu trong gai vai.',
                 'The ascending part runs from the spinous processes of T4 to T12 up to the medial end of the spine of the scapula.', (KH_TRAP, 'wp-trapezius')),
                ('action', 'Phần này hạ xương vai.', 'It depresses the scapula.', (KH_TRAP, T_TRAP, 'wp-trapezius'))])},
        'iliocostalis': {
            'lumborum': (None, 'm. iliocostalis lumborum', [
                (IS, 'Cơ chậu sườn thắt lưng đi từ mào chậu và xương cùng lên góc các xương sườn dưới.',
                 'Iliocostalis lumborum runs from the iliac crest and the sacrum up to the angles of the lower ribs.', (KH_BACK, W_ILIO))]),
            'thoracis': (None, 'pars thoracica', [
                (IS, 'Cơ chậu sườn ngực đi từ góc các xương sườn VII đến XII lên góc các xương sườn I đến VI và mỏm ngang đốt sống cổ VII.',
                 'Iliocostalis thoracis runs from the angles of ribs 7 to 12 up to the angles of ribs 1 to 6 and the transverse process of C7.', (KH_BACK, W_ILIO))]),
            'cervicis': (None, 'm. iliocostalis cervicis', [
                (IS, 'Cơ chậu sườn cổ đi từ góc các xương sườn III đến VI lên mỏm ngang các đốt sống cổ IV đến VI.',
                 'Iliocostalis cervicis runs from the angles of ribs 3 to 6 up to the transverse processes of C4 to C6.', (KH_BACK, W_ILIO))])},
        'longissimus': {
            'thoracis': (None, 'm. longissimus thoracis', [
                (IS, 'Cơ dài ngực đi từ gân chung của cơ dựng sống và các đốt sống thắt lưng lên mỏm ngang các đốt sống ngực và các xương sườn dưới.',
                 'Longissimus thoracis runs from the common tendon of erector spinae and the lumbar vertebrae up to the transverse processes of the thoracic vertebrae and the lower ribs.', (KH_BACK, W_LONG, T_BACK))]),
            'cervicis': (None, 'm. longissimus cervicis', [
                (IS, 'Phần cổ cơ dài đi từ mỏm ngang các đốt sống ngực I đến V lên mỏm ngang các đốt sống cổ II đến VI.',
                 'Longissimus cervicis runs from the transverse processes of T1 to T5 up to those of C2 to C6.', (KH_BACK, W_LONG))]),
            'capitis': (None, 'm. longissimus capitis', [
                (IS, 'Phần đầu cơ dài đi từ các đốt sống cổ IV đến ngực V lên mỏm chũm.', 'Longissimus capitis runs from the vertebrae C4 to T5 up to the mastoid process.', (KH_BACK, W_LONG))])},
        'spinalis': {
            'thoracis': (None, 'm. spinalis thoracis', [
                (IS, 'Cơ gai ngực đi từ mỏm gai các đốt sống ngực XI đến thắt lưng II lên mỏm gai các đốt sống ngực trên.',
                 'Spinalis thoracis runs from the spinous processes of T11 to L2 up to those of the upper thoracic vertebrae.', (KH_BACK, W_SPIN))]),
            'cervicis': (None, 'm. spinalis cervicis', [
                (IS, 'Phần cổ cơ gai đi từ dây chằng gáy và mỏm gai đốt sống cổ VII lên mỏm gai các đốt sống cổ II đến IV.',
                 'Spinalis cervicis runs from the nuchal ligament and the spinous process of C7 up to the spinous processes of C2 to C4.', (KH_BACK, W_SPIN))]),
            'capitis': (None, 'm. spinalis capitis', [
                (IS, 'Phần đầu cơ gai đi từ mỏm gai đốt sống cổ VII và ngực I lên xương chẩm; phần này thường hòa lẫn với cơ bán gai đầu.',
                 'Spinalis capitis runs from the spinous processes of C7 and T1 up to the occipital bone; it is usually blended with semispinalis capitis.', (KH_BACK, 'sp-deep-back-muscles', W_SPIN))])},
        'semispinalis': {
            'thoracis': (None, 'm. semispinalis thoracis', [
                (IS, 'Phần ngực cơ bán gai đi từ mỏm ngang các đốt sống ngực VI đến X lên mỏm gai các đốt sống cổ VI đến ngực IV.',
                 'Semispinalis thoracis runs from the transverse processes of T6 to T10 up to the spinous processes of C6 to T4.', (KH_BACK, W_SEMI))]),
            'cervicis': (None, 'm. semispinalis cervicis', [
                (IS, 'Cơ bán gai cổ đi từ mỏm ngang các đốt sống ngực I đến VI lên mỏm gai các đốt sống cổ II đến V.',
                 'Semispinalis cervicis runs from the transverse processes of T1 to T6 up to the spinous processes of C2 to C5.', (KH_BACK, W_SEMI))]),
            'capitis': (None, 'm. semispinalis capitis', [
                (IS, 'Cơ bán gai đầu đi từ các đốt sống cổ IV đến ngực VI lên xương chẩm, giữa đường gáy trên và đường gáy dưới.',
                 'Semispinalis capitis runs from vertebrae C4 to T6 up to the occipital bone, between the superior and inferior nuchal lines.', (KH_BACK, W_SEMI, 'uams-back-muscles'))])},
        'multifidus': {
            'lumborum': (None, 'm. multifidus lumborum', [
                (IS, 'Phần thắt lưng đi từ xương cùng và mỏm núm vú các đốt sống thắt lưng chếch lên trên và vào trong, đến mỏm gai các đốt sống phía trên.',
                 'The lumbar part runs from the sacrum and the mammillary processes of the lumbar vertebrae upwards and medially to the spinous processes of the vertebrae above.', (KH_BACK, W_MULT, T_BACK))]),
            'thoracis': (None, 'm. multifidus thoracis', [
                (IS, 'Phần ngực đi từ mỏm ngang các đốt sống ngực chếch lên trên và vào trong, đến mỏm gai các đốt sống phía trên.',
                 'The thoracic part runs from the transverse processes of the thoracic vertebrae upwards and medially to the spinous processes of the vertebrae above.', (KH_BACK, W_MULT, VTT))]),
            'cervicis': (None, 'm. multifidus cervicis', [
                (IS, 'Phần cổ đi từ mỏm khớp các đốt sống cổ IV đến VII chếch lên trên và vào trong, đến mỏm gai các đốt sống phía trên.',
                 'The cervical part runs from the articular processes of C4 to C7 upwards and medially to the spinous processes of the vertebrae above.', (KH_BACK, W_MULT))])},
        'interspinales': {
            'lumborum': (None, 'mm. interspinales lumborum', [
                (IS, 'Phần thắt lưng nối mỏm gai các đốt sống thắt lưng kề nhau, từ I đến V.', 'The lumbar part connects the spinous processes of adjacent lumbar vertebrae, L1 to L5.', (KH_BACK, W_INTER))]),
            'thoracis': (None, 'mm. interspinales thoracis', [
                (IS, 'Phần ngực không liên tục: thường chỉ có ở đầu trên (đốt sống ngực I và II) và đầu dưới (đốt sống ngực XI và XII) của cột sống ngực.',
                 'The thoracic part is not continuous: it is usually present only at the upper end (T1 and T2) and the lower end (T11 and T12) of the thoracic part of the vertebral column.', (KH_BACK, W_INTER))]),
            'cervicis': (None, 'mm. interspinales cervicis', [
                (IS, 'Phần cổ gồm sáu đôi cơ, từ giữa đốt sống cổ II và III xuống đến giữa đốt sống cổ VII và đốt sống ngực I.',
                 'The cervical part consists of six pairs, from the interval between C2 and C3 down to that between C7 and T1.', (KH_BACK, W_INTER))])},
    },
    'thorax_muscles': {
        'levatores_costarum': {
            'breves': (None, 'mm. levatores costarum breves', [
                (IS, 'Mỗi cơ ngắn đi từ mỏm ngang của một đốt sống (từ cổ VII đến ngực XI) xuống xương sườn ngay bên dưới.',
                 'Each short muscle runs from the transverse process of a vertebra (C7 to T11) down to the rib just below it.', (KH_LEV, 'wp-levatores-costarum'))]),
            'longi': (None, 'mm. levatores costarum longi', [
                (IS, 'Các cơ dài chỉ có ở bốn cơ nâng sườn dưới cùng: mỗi cơ vượt qua một xương sườn và bám vào xương sườn thứ hai bên dưới.',
                 'Only the lowest four levatores costarum have long muscles: each crosses one rib and is inserted into the second rib below.', (KH_LEV, 'wp-levatores-costarum'))])},
    },
    'pelvic_muscles': {
        'levator_ani': {
            'pubococcygeus': (('cơ mu cụt', 'pubococcygeus'), 'm. pubococcygeus', [
                (IS, 'Cơ mu cụt đi từ mặt sau thân xương mu và phần trước cung gân ra sau đến xương cụt.',
                 'Pubococcygeus passes backwards from the posterior surface of the body of the pubis and the anterior part of the tendinous arch to the coccyx.', (VTT, YT, 'wp-levator-ani'))]),
            'puboanalis': (('cơ mu trực tràng', 'puborectalis'), 'm. puborectalis', [
                (IS, 'Cơ mu trực tràng đi từ mặt sau thân xương mu ra sau ống hậu môn, hợp với cơ bên đối diện tạo nên một quai cơ.',
                 'Puborectalis passes from the posterior surface of the body of the pubis to behind the anal canal, where it unites with the muscle of the opposite side to form a sling.', (VTT, YT, T_FLOOR, 'wp-levator-ani')),
                ('action', 'Quai cơ này giữ cho chỗ nối giữa trực tràng và ống hậu môn gập góc, nhờ đó giúp nhịn đại tiện; khi đại tiện, cơ này giãn ra.',
                 'The sling maintains the angle between the rectum and the anal canal, which contributes to faecal continence; the muscle relaxes during defecation.', (VTT, T_FLOOR, 'wp-levator-ani'))]),
            'iliococcygeus': (('cơ chậu cụt', 'iliococcygeus'), 'm. iliococcygeus', [
                (IS, 'Cơ chậu cụt đi từ gai ngồi và phần sau cung gân đến xương cụt và dây chằng hậu môn cụt; cơ này thường mỏng.',
                 'Iliococcygeus passes from the ischial spine and the posterior part of the tendinous arch to the coccyx and the anococcygeal ligament; it is usually thin.', (VTT, T_FLOOR, 'wp-levator-ani'))]),
            'tendinous_arch': (None, 'arcus tendineus musculi levatoris ani', [
                (IS, 'Cung gân là chỗ dày lên của mạc cơ bịt trong, đi từ mặt sau xương mu đến gai ngồi; một phần cơ nâng hậu môn bám vào đây.',
                 'The tendinous arch is a thickened band of the fascia covering obturator internus, extending from the posterior surface of the pubis to the ischial spine; part of levator ani arises from it.', (ARCH, 'wp-levator-ani'))])},
    },
    'head_muscles': {
        'orbicularis_oculi': {
            'orbital_part': (None, 'pars orbitalis', [
                (IS, 'Phần ổ mắt đi từ bờ trong ổ mắt và chạy vòng quanh cả ổ mắt.', 'The orbital part arises from the medial margin of the orbit and encircles the whole orbit.', (VTT, W_ORB, YC)),
                ('action', 'Phần này làm mắt nhắm chặt.', 'It closes the eyelids tightly.', (T_FACE, W_ORB))]),
            'palpebral_part': (None, 'pars palpebralis', [
                (IS, 'Phần mi đi từ dây chằng mi trong và chạy trong hai mi đến góc mắt ngoài.', 'The palpebral part arises from the medial palpebral ligament and passes through both eyelids to the lateral angle of the eye.', (VTT, W_ORB)),
                ('action', 'Phần này làm mắt nhắm nhẹ, như khi chớp mắt.', 'It closes the eyelids gently, as in blinking.', (T_FACE, W_ORB))])},
        'masseter': {
            'superficial_part': (None, 'pars superficialis', [
                (IS, 'Phần nông đi từ 2/3 trước bờ dưới cung gò má chếch xuống dưới và ra sau, đến ngành và góc xương hàm dưới.',
                 'The superficial part passes downwards and backwards from the anterior two thirds of the inferior border of the zygomatic arch to the ramus and the angle of the mandible.', (VTT, 'wp-masseter'))]),
            'deep_part': (None, 'pars profunda', [
                (IS, 'Phần sâu đi từ mặt trong cung gò má xuống phần trên ngành xương hàm dưới và mỏm vẹt.',
                 'The deep part passes downwards from the medial surface of the zygomatic arch to the upper part of the ramus of the mandible and the coronoid process.', (VTT, 'wp-masseter'))])},
        'lateral_pterygoid': {
            'superior_head': (None, 'caput superius', [
                (IS, 'Bó trên có nguyên ủy ở mặt dưới và mào dưới thái dương của cánh lớn xương bướm.',
                 'The superior head arises from the inferior surface and the infratemporal crest of the greater wing of the sphenoid.', (VTT, 'wp-lateral-pterygoid'))]),
            'inferior_head': (None, 'caput inferius', [
                (IS, 'Bó dưới có nguyên ủy ở mặt ngoài mảnh ngoài mỏm chân bướm.', 'The inferior head arises from the lateral surface of the lateral pterygoid plate.', (VTT, 'wp-lateral-pterygoid', YC))])},
        'digastric': {
            'anterior_belly': (None, 'venter anterior', [
                (IS, 'Bụng trước đi từ hố cơ hai bụng của xương hàm dưới ra sau đến gân trung gian.', 'The anterior belly passes backwards from the digastric fossa of the mandible to the intermediate tendon.', (VTT, 'wp-digastric', YT)),
                ('nerve', 'Bụng trước do thần kinh cơ hàm móng (nhánh của thần kinh hàm dưới, V3) chi phối.', 'It is supplied by the nerve to mylohyoid, from the mandibular nerve (V3).', (YT, 'wp-digastric'))]),
            'posterior_belly': (None, 'venter posterior', [
                (IS, 'Bụng sau đi từ khuyết chũm xương thái dương chếch xuống dưới và ra trước đến gân trung gian.', 'The posterior belly passes downwards and forwards from the mastoid notch of the temporal bone to the intermediate tendon.', (VTT, 'wp-digastric', YT)),
                ('nerve', 'Bụng sau do thần kinh mặt (dây VII) chi phối.', 'It is supplied by the facial nerve (CN VII).', (YT, 'wp-digastric', 'tma-suprahyoid'))]),
            'intermediate_tendon': (None, None, [
                (IS, 'Gân trung gian nối hai bụng cơ; gân xuyên qua cơ trâm móng và được giữ vào thân và sừng lớn xương móng.',
                 'The intermediate tendon connects the two bellies; it passes through stylohyoid and is attached to the body and the greater horn of the hyoid bone.', (VTT, 'wp-digastric'))])},
    },
    'neck_muscles': {
        'cricothyroid': {
            'straight_part': (None, 'pars recta', [
                (IS, 'Phần thẳng đi từ sụn nhẫn gần như thẳng lên trên, đến bờ dưới mảnh sụn giáp.', 'The straight part ascends almost vertically from the cricoid cartilage to the inferior border of the lamina of the thyroid cartilage.', (VTT, W_CRICO))]),
            'oblique_part': (None, 'pars obliqua', [
                (IS, 'Phần chéo đi từ sụn nhẫn chếch ra sau và ra ngoài, đến sừng dưới sụn giáp.', 'The oblique part passes backwards and laterally from the cricoid cartilage to the inferior horn of the thyroid cartilage.', (VTT, W_CRICO))])},
        'thyro_arytenoid': {
            'external_part': (None, None, [
                (IS, 'Phần ngoài đi từ mặt trong góc sụn giáp ra sau đến mặt trước – ngoài sụn phễu.', 'The external part passes backwards from the internal surface of the angle of the thyroid cartilage to the anterolateral surface of the arytenoid cartilage.', (VTT, W_THYRO, T_LARYNX))]),
            'thyro_epiglottic_part': (None, 'pars thyroepiglottica', [
                (IS, 'Cơ giáp nắp gồm các sợi đi từ mặt trong mảnh sụn giáp lên bờ sụn nắp thanh môn và nếp phễu nắp.',
                 'The thyro-epiglottic part consists of fibres that pass upwards from the internal surface of the thyroid cartilage to the margin of the epiglottis and the ary-epiglottic fold.', (VTT, W_THYRO))])},
    },
    'lower_limb_muscles': {
        'gastrocnemius': {
            'medial_head': (None, 'caput mediale', [
                (IS, 'Đầu trong có nguyên ủy ở lồi cầu trong xương đùi và phần xương quanh lồi cầu này.', 'The medial head arises from the medial condyle of the femur and the adjacent bone.', (VTT, 'wp-gastrocnemius', YL))]),
            'lateral_head': (None, 'caput laterale', [
                (IS, 'Đầu ngoài có nguyên ủy ở lồi cầu ngoài xương đùi và phần xương quanh lồi cầu này.', 'The lateral head arises from the lateral condyle of the femur and the adjacent bone.', (VTT, 'wp-gastrocnemius', YL)),
                ('sesamoid', 'Trong đầu này có thể có một xương vừng nhỏ.', 'It may contain a small sesamoid bone, the fabella.', (VTT, 'wp-gastrocnemius'))])},
        'flexor_hallucis_brevis': {
            'medial_head': (None, 'caput mediale', [
                (IS, 'Đầu trong bám tận vào phía trong nền đốt gần ngón chân cái; gân của đầu này chứa xương vừng trong.',
                 'The medial head is inserted into the medial side of the base of the proximal phalanx of the great toe; its tendon contains the medial sesamoid bone.', (VTT, 'wp-flexor-hallucis-brevis', 'tma-foot-muscles'))]),
            'lateral_head': (None, 'caput laterale', [
                (IS, 'Đầu ngoài bám tận vào phía ngoài nền đốt gần ngón chân cái; gân của đầu này chứa xương vừng ngoài.',
                 'The lateral head is inserted into the lateral side of the base of the proximal phalanx of the great toe; its tendon contains the lateral sesamoid bone.', (VTT, 'wp-flexor-hallucis-brevis', 'tma-foot-muscles'))])},
        'adductor_hallucis': {
            'oblique_head': (None, 'caput obliquum', [
                (IS, 'Đầu chéo đi từ xương hộp, xương chêm ngoài và nền xương đốt bàn chân II, III chếch ra trước và vào trong, đến ngón chân cái.',
                 'The oblique head passes from the cuboid, the lateral cuneiform and the bases of metatarsals 2 and 3 forwards and medially to the great toe.', (VTT, YL))]),
            'transverse_head': (None, 'caput transversum', [
                (IS, 'Đầu ngang đi từ các khớp đốt bàn chân – đốt ngón chân III đến V, chạy ngang bàn chân đến ngón chân cái.',
                 'The transverse head runs from the metatarsophalangeal joints of toes 3 to 5 across the foot to the great toe.', (VTT, YL, 'tma-foot-muscles'))])},
    },
    'upper_limb_muscles': {
        'pectoralis_major': {'clavicular_head': (None, 'pars clavicularis', []), 'sternocostal_head': (None, 'pars sternocostalis', []), 'abdominal_part': (None, 'pars abdominalis', [])},
        'deltoid': {
            'clavicular_part': (None, 'pars clavicularis', [
                (IS, 'Phần đòn có nguyên ủy ở 1/3 ngoài xương đòn.', 'The clavicular part arises from the lateral third of the clavicle.', (VTT, 'wp-deltoid-muscle', T_SHOULDER)),
                ('action', 'Phần này gấp cánh tay và xoay cánh tay vào trong.', 'It flexes the arm and rotates it medially.', ('wp-deltoid-muscle', T_SHOULDER))]),
            'acromial_part': (None, 'pars acromialis', [
                (IS, 'Phần cùng vai có nguyên ủy ở mỏm cùng vai.', 'The acromial part arises from the acromion.', (VTT, 'wp-deltoid-muscle', T_SHOULDER)),
                ('action', 'Phần này dạng cánh tay.', 'It abducts the arm.', ('wp-deltoid-muscle', T_SHOULDER))]),
            'spinal_part': (None, 'pars spinalis', [
                (IS, 'Phần gai vai có nguyên ủy ở gai vai.', 'The spinal part arises from the spine of the scapula.', (VTT, 'wp-deltoid-muscle', T_SHOULDER)),
                ('action', 'Phần này duỗi cánh tay và xoay cánh tay ra ngoài.', 'It extends the arm and rotates it laterally.', ('wp-deltoid-muscle', T_SHOULDER))])},
        'biceps_brachii': {
            'long_head': (None, 'caput longum', [
                (IS, 'Đầu dài có nguyên ủy ở củ trên ổ chảo xương vai.', 'The long head arises from the supraglenoid tubercle of the scapula.', (VTT, T_ARM, 'wp-biceps'))]),
            'short_head': (None, 'caput breve', [
                (IS, 'Đầu ngắn có nguyên ủy ở mỏm quạ xương vai.', 'The short head arises from the coracoid process of the scapula.', (VTT, T_ARM, 'wp-biceps'))])},
        'triceps_brachii': {
            'long_head': (None, 'caput longum', [
                (IS, 'Đầu dài có nguyên ủy ở củ dưới ổ chảo xương vai.', 'The long head arises from the infraglenoid tubercle of the scapula.', (VTT, T_ARM, 'wp-triceps'))]),
            'lateral_head': (None, 'caput laterale', [
                (IS, 'Đầu ngoài có nguyên ủy ở mặt sau xương cánh tay, trên rãnh thần kinh quay.', 'The lateral head arises from the posterior surface of the humerus, above the radial groove.', (VTT, T_ARM, 'wp-triceps'))]),
            'medial_head': (None, 'caput mediale', [
                (IS, 'Đầu trong có nguyên ủy ở mặt sau xương cánh tay, dưới rãnh thần kinh quay.', 'The medial head arises from the posterior surface of the humerus, below the radial groove.', (VTT, T_ARM, 'wp-triceps'))])},
        'pronator_teres': {
            'humeral_head': (None, 'caput humerale', [
                (IS, 'Đầu cánh tay có nguyên ủy ở mỏm trên lồi cầu trong xương cánh tay.', 'The humeral head arises from the medial epicondyle of the humerus.', (VTT, T_FRONT, 'wp-pronator-teres-muscle'))]),
            'ulnar_head': (None, 'caput ulnare', [
                (IS, 'Đầu trụ có nguyên ủy ở mỏm vẹt xương trụ.', 'The ulnar head arises from the coronoid process of the ulna.', (VTT, T_FRONT, 'wp-pronator-teres-muscle'))])},
        'flexor_carpi_ulnaris': {
            'humeral_head': (None, 'caput humerale', [
                (IS, 'Đầu cánh tay có nguyên ủy ở mỏm trên lồi cầu trong xương cánh tay.', 'The humeral head arises from the medial epicondyle of the humerus.', (VTT, T_FRONT, 'wp-flexor-carpi-ulnaris-muscle'))]),
            'ulnar_head': (None, 'caput ulnare', [
                (IS, 'Đầu trụ có nguyên ủy ở mỏm khuỷu và bờ sau xương trụ.', 'The ulnar head arises from the olecranon and the posterior border of the ulna.', (VTT, 'wp-flexor-carpi-ulnaris-muscle'))])},
        'flexor_digitorum_superficialis': {
            'humero_ulnar_head': (None, 'caput humeroulnare', [
                (IS, 'Đầu cánh tay – trụ có nguyên ủy ở mỏm trên lồi cầu trong xương cánh tay và mỏm vẹt xương trụ.',
                 'The humero-ulnar head arises from the medial epicondyle of the humerus and the coronoid process of the ulna.', (VTT, KH_FDS, YA)), BETWEEN]),
            'radial_head': (None, 'caput radiale', [
                (IS, 'Đầu quay có nguyên ủy ở phần trên bờ trước xương quay.', 'The radial head arises from the upper part of the anterior border of the radius.', (VTT, KH_FDS, YA)), BETWEEN])},
        'extensor_carpi_ulnaris': {
            'humeral_head': (None, 'caput humerale', [
                (IS, 'Đầu cánh tay có nguyên ủy ở mỏm trên lồi cầu ngoài xương cánh tay.', 'The humeral head arises from the lateral epicondyle of the humerus.', (VTT, T_REAR, 'wp-extensor-carpi-ulnaris-muscle'))]),
            'ulnar_head': (None, 'caput ulnare', [
                (IS, 'Đầu trụ có nguyên ủy ở bờ sau xương trụ.', 'The ulnar head arises from the posterior border of the ulna.', (VTT, T_REAR, 'wp-extensor-carpi-ulnaris-muscle'))])},
        'flexor_pollicis_brevis': {
            'superficial_head': (None, 'caput superficiale', [
                (IS, 'Đầu nông có nguyên ủy ở mạc giữ gân gấp và củ xương thang.', 'The superficial head arises from the flexor retinaculum and the tubercle of the trapezium.', (VTT, 'wp-flexor-pollicis-brevis'))]),
            'deep_head': (None, 'caput profundum', [
                (IS, 'Đầu sâu có nguyên ủy ở xương thê và xương cả.', 'The deep head arises from the trapezoid and the capitate.', (VTT, 'wp-flexor-pollicis-brevis'))])},
        'adductor_pollicis': {
            'oblique_head': (None, 'caput obliquum', [
                (IS, 'Đầu chéo có nguyên ủy ở xương cả và nền xương bàn tay II, III.', 'The oblique head arises from the capitate and the bases of the second and third metacarpals.', (VTT, T_HAND, W_ADD))]),
            'transverse_head': (None, 'caput transversum', [
                (IS, 'Đầu ngang có nguyên ủy ở mặt trước xương bàn tay III.', 'The transverse head arises from the anterior surface of the third metacarpal.', (VTT, T_HAND, W_ADD))])},
    },
}
LONG = {'back_muscles', 'thorax_muscles', 'pelvic_muscles'}      # (packs whose heads' ids repeat the muscle's: kept, notes point at them)


def head_id(pack, muscle, head): return f'muscle.{muscle}.{head}' if pack in LONG else head                      # noqa: E704
def card_id(pack, muscle, head): return f'muscle.{muscle}.{head_id(pack, muscle, head)}'                          # noqa: E704
def fact_id(muscle, head, what): return f'f.{muscle}.{head}.{what}'                                                # noqa: E704


def main(check=False):
    files = {}      # path: (the data as it becomes, how the file is written, the data as it is)

    def load(p):
        if p not in files:
            data, how = read(os.path.join(ROOT, p))
            if not how:
                raise SystemExit(f'{p}: written in a way tools/names/vtt_names.py does not know')
            files[p] = (data, how, copy.deepcopy(data))
        return files[p][0]

    S = load('content/sources.json'); have = {x['id'] for x in S['sources']}; S['sources'] += [x for x in SOURCES if x['id'] not in have]; have |= {x['id'] for x in SOURCES}
    lone = [(m, h, what) for ms in HEADS.values() for m, hs in ms.items() for h, (_, _, L) in hs.items() for what, *_, src in L if len(set(src)) < 2 or set(src) - have]
    if lone:
        raise SystemExit(f'a line without two known sources: {lone}')
    I = load('content/index.json'); A = load('content/alt_names.json'); M = load('tools/latin_names/manual.json'); n = 0
    for pack, muscles in HEADS.items():
        C = load(f'content/{pack}/cards.json'); F = load(f'content/{pack}/facts.json'); P = load(f'content/{pack}/subparts.json'); cards = {c['id']: c for c in C['cards']}
        mine = {fact_id(m, h, what) for m, hs in muscles.items() for h, (_, _, L) in hs.items() for what, *_ in L}; F['facts'] = [f for f in F['facts'] if f['id'] not in mine]
        for m, heads in muscles.items():
            own = cards[f'muscle.{m}']['names']; rows = {part: hs for part, hs in P.items() if part in (f'muscle.{m}_r', f'muscle.{m}_l', f'muscle.{m}')}
            if {r['id'] for hs in rows.values() for r in hs} != {head_id(pack, m, h) for h in heads}:
                raise SystemExit(f'{pack} {m}: the heads in subparts.json are others than here')
            for h, (names, la, L) in heads.items():
                cid = card_id(pack, m, h); c = cards[cid]; ids = [fact_id(m, h, what) for what, *_ in L]; n += 1
                if names:
                    c['names'].update(vi=names[0], en=names[1])
                    for hs in rows.values():
                        for r in hs:
                            if r['id'] == head_id(pack, m, h):
                                r.update(vi=names[0], en=names[1], own_name=True)
                for what, vi, en, src in L:
                    F['facts'].append({'id': fact_id(m, h, what), 'about': cid, 'kind': 'identity' if what == IS else 'relation', 'object': {'vi': own['vi'], 'en': own['en']}, 'text': {'vi': vi, 'en': en}, 'depth': 'core',
                                       'status': 'cross_checked', 'sources': [{'ref': s} for s in src], 'neighbours': []})
                if L:
                    c['text'] = {'core': [{'vi': vi, 'en': en, 'facts_in_text': [fact_id(m, h, what)]} for what, vi, en, _ in L], 'extra': []}; c['facts'] = ids
                    for hs in rows.values():
                        for r in hs:
                            if r['id'] == head_id(pack, m, h):
                                r['facts'] = ids
                I['entities'][cid] = {'pack': pack, 'layer': 'muscle', 'vi': c['names']['vi'], 'en': c['names']['en'], 'in3d': True, 'part': f'muscle.{m}', 'region': True}
                M[cid] = la
                if c['names'].get('vi_alt'):
                    A['names'][cid] = {**A['names'].get(cid, {}), 'vi': c['names']['vi_alt']}
    M2 = dict(sorted(M.items())); M.clear(); M.update(M2)
    left = [p for p, (now, _, was) in files.items() if now != was]
    if check:
        print('MUSCLE HEADS: ' + (f'FAIL, to write: {left}' if left else f'PASS ({n} cards)')); sys.exit(1 if left else 0)
    for p in left:
        save(os.path.join(ROOT, p), *files[p][:2])
    print(f'{n} heads, {len(left)} files written: {left}')


if __name__ == '__main__':
    main('--check' in sys.argv)

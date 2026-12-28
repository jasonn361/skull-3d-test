"""Ligaments of the ribcage (thread "Add ligaments to the whole body", 2026-12-18): the joints of the ribs with the
vertebrae and the intercostal membranes. Both sides are real parts (_r, _l).

Names: VTT lecture (màng gian sườn ngoài, màng gian sườn trong); the ribcage's own checked name (dây chằng trong khớp
đầu sườn); the rest built from the app's joint names (khớp sườn – đốt sống, khớp sườn – mỏm ngang) and marked draft.
Grouping: by joint (Kenhub "Costovertebral joints", "Sternocostal joints", TeachMeAnatomy "The thoracic spine"); the
membranes belong to the intercostal spaces (Kenhub "Intercostal spaces"), not to a joint. (2026-12-19) The sternocostal
ligaments, the superior and lateral costotransverse and the lumbocostal ligament are built by tools/ligaments/thorax.py
(Z-Anatomy has none of them); thorax models build from its output blend.
"""
from common import S, wp

MID, BONES_REGION = 'thorax_ligaments', 'thorax'
DATA_VERSION = '2026-12-23.1'   # the second rib's joint, rib membranes up to the muscles, the lumbocostal ligament behind the diaphragm
MORE_BONE_REGIONS = ['vertebral_column']
TITLE = ('Dây chằng lồng ngực', 'Ligaments of the thorax')
TIPS_SEARCHED = ['tma-thoracic-spine', 'kh-costovertebral-joints', 'kh-intercostal-spaces', 'tma-ribs', 'kh-sternocostal-joints']

RIBS = [f'rib_{i}' for i in range(1, 13)]
TV = [f'vertebra_t{i}' for i in range(1, 13)]
VTT = 'vtt-bai-giang-giai-phau-2026'

TREE = {'thoracic_cage': [
    ('joint.sternocostal', None, None, ['radiate_sternocostal', 'intra_articular_sternocostal', 'sternal_membrane', 'costoxiphoid']),
    ('joint.costovertebral', None, None, ['radiate_head_of_rib', 'intra_articular_costal']),
    ('joint.costotransverse', None, None, ['costotransverse', 'superior_costotransverse', 'lateral_costotransverse', 'lumbocostal']),
    (None, None, None, ['external_intercostal_membrane', 'internal_intercostal_membrane']),
]}

L = {
    'radiate_head_of_rib': dict(
        vi='dây chằng tia đầu sườn', en='radiate ligament of the head of the rib', la='lig. radiatum capitis costae', draft=True,
        bones=RIBS + TV + ['vertebra_c7'],
        A=('The radiate ligament radiates from the anterior surface of the head of the rib to the bodies of the two vertebrae with which the head articulates and the intervertebral disc between them.',
           'Dây chằng tia đi từ mặt trước đầu xương sườn, tỏa ra tới thân hai đốt sống tiếp khớp với đầu sườn và tới đĩa gian đốt sống ở giữa hai đốt này.',
           ['tma-thoracic-spine', 'kh-costovertebral-joints', 'wp-radiate-ligament-of-head-of-rib'], ['rib_6.head', 'vertebra_t6.body', 'vertebra_t5.body']),
        F=('It holds the head of the rib close against the vertebral bodies and reinforces the joint anteriorly, so that only slight gliding is possible.',
           'Dây chằng giữ đầu sườn áp sát vào thân đốt sống và tăng cường phía trước khớp, nên khớp chỉ trượt nhẹ.',
           ['els-radiate-head-of-rib', 'wp-radiate-ligament-of-head-of-rib'])),
    'intra_articular_costal': dict(
        known=True, la='lig. intraarticulare capitis costae', bones=RIBS[1:9] + TV,
        A=('The intra-articular ligament runs from the crest on the head of the rib to the intervertebral disc (ribs 2 to 9).',
           'Dây chằng trong khớp đi từ mào đầu sườn tới đĩa gian đốt sống (ở các xương sườn II đến IX).',
           ['tma-thoracic-spine', 'kh-costovertebral-joints', 'els-intra-articular-head-of-rib'], ['rib_6.crest_of_head']),
        F=('It divides the costovertebral joint into an upper and a lower cavity and stabilises the joint.',
           'Dây chằng chia khớp sườn – đốt sống thành ổ khớp trên và ổ khớp dưới, và giữ vững khớp.', ['kh-costovertebral-joints', 'els-intra-articular-head-of-rib'])),
    'costotransverse': dict(
        vi='dây chằng sườn – mỏm ngang', en='costotransverse ligament', la='lig. costotransversarium', draft=True,
        bones=RIBS[:10] + TV[:10],
        A=('The costotransverse ligament fills the interval between the neck of the rib and the transverse process of the corresponding vertebra.',
           'Dây chằng sườn – mỏm ngang lấp khoảng giữa cổ xương sườn và mỏm ngang của đốt sống cùng số.',
           ['tma-thoracic-spine', 'kh-costovertebral-joints', 'wp-costotransverse-ligament'], ['rib_6.neck', 'vertebra_t6.transverse_process']),
        F=('It strengthens the costotransverse joint; it is small or absent at the 11th and 12th ribs.',
           'Dây chằng tăng cường khớp sườn – mỏm ngang; ở xương sườn XI và XII dây chằng nhỏ hoặc không có.', ['wp-costotransverse-ligament', 'kh-costovertebral-joints'])),
    'external_intercostal_membrane': dict(
        vi='màng gian sườn ngoài', en='external intercostal membrane', la='membrana intercostalis externa', src=[VTT],
        bones=RIBS[:10] + [f'cartilage.costal_{i}' for i in range(1, 11)] + ['manubrium', 'sternum_body'],
        A=('The external intercostal membrane lies in front, between the costal cartilages, from the costochondral junctions to the sternum.',
           'Màng gian sườn ngoài nằm ở phía trước, giữa các sụn sườn, từ chỗ nối sườn – sụn sườn tới xương ức.',
           ['kh-intercostal-spaces', 'wp-external-intercostal-membrane', 'dartmouth-bha-ch20'], ['cartilage.costal_4']),
        F=('It continues the external intercostal muscle beyond the point where the muscle ends, completing the outer layer of the intercostal space.',
           'Màng tiếp nối cơ gian sườn ngoài ở chỗ cơ dừng lại, đóng kín lớp ngoài của khoang gian sườn.',
           ['wp-external-intercostal-membrane', 'dartmouth-bha-ch20', 'kh-intercostal-spaces'])),
    'internal_intercostal_membrane': dict(
        vi='màng gian sườn trong', en='internal intercostal membrane', la='membrana intercostalis interna', src=[VTT],
        bones=RIBS,   # (its inner end passes into the superior costotransverse ligament: it holds no vertebra itself)
        A=('The internal intercostal membrane lies posteriorly, between the ribs, from the angles of the ribs to the vertebral column.',
           'Màng gian sườn trong nằm ở phía sau, giữa các xương sườn, từ góc sườn tới cột sống.',
           ['kh-intercostal-spaces', 'dartmouth-bha-ch20'], ['rib_6.angle']),
        F=('It continues the internal intercostal muscle behind the angles of the ribs, completing the inner layer of the intercostal space.',
           'Màng tiếp nối cơ gian sườn trong ở phía sau góc sườn, đóng kín lớp trong của khoang gian sườn.', ['dartmouth-bha-ch20', 'kh-intercostal-spaces'])),
    # ---- (2026-12-19) built by tools/ligaments/thorax.py; names built from the app's checked joint names, draft
    'radiate_sternocostal': dict(
        vi='dây chằng tia ức – sườn', en='radiate sternocostal ligaments', la='ligg. sternocostalia radiata', draft=True,
        bones=[f'cartilage.costal_{i}' for i in range(2, 8)] + ['manubrium', 'sternum_body'],
        A=('Thin fan-shaped bands radiate from the anterior and posterior surfaces of the sternal ends of the costal cartilages of ribs 2 to 7 to the anterior and posterior surfaces of the sternum.',
           'Các dải mỏng hình quạt đi từ mặt trước và mặt sau đầu ức của các sụn sườn II đến VII tỏa lên mặt trước và mặt sau xương ức.',
           ['kh-sternocostal-joints', 'wp-radiate-sternocostal-ligaments', 'els-radiate-sternochondral'],
           ['cartilage.costal_4', 'sternum_body.costal_notches', 'manubrium.costal_notches']),
        F=('They bind the costal cartilages to the sternum, reinforcing the sternocostal joints in front and behind.',
           'Các dây chằng này giữ các sụn sườn áp vào xương ức, tăng cường các khớp ức – sườn ở phía trước và phía sau.',
           ['els-radiate-sternochondral', 'kh-sternocostal-joints', 'uams-thorax-joints'])),
    # (2026-12-23) only at the second joint: now and then a third one is found (Kenhub), it is not built
    'intra_articular_sternocostal': dict(
        vi='dây chằng trong khớp ức – sườn', en='intra-articular sternocostal ligament', la='lig. sternocostale intraarticulare', draft=True,
        bones=['cartilage.costal_2', 'manubrium', 'sternum_body'],
        A=('The intra-articular sternocostal ligament is a thin horizontal plate within the joint of the second costal cartilage, extending from the medial end of the cartilage to the fibrocartilage between the manubrium and the body of the sternum.',
           'Dây chằng trong khớp ức – sườn là một tấm mỏng nằm ngang trong khớp của sụn sườn II, đi từ đầu trong của sụn tới sụn sợi giữa cán ức và thân ức.',
           ['kh-sternocostal-joints', 'gray-sternocostal', 'wp-sternocostal-joints'], ['cartilage.costal_2', 'manubrium.costal_notches', 'sternum_body.costal_notches']),
        F=('It divides the second sternocostal joint into an upper and a lower cavity.',
           'Dây chằng chia khớp ức – sườn II thành ổ khớp trên và ổ khớp dưới.', ['kh-sternocostal-joints', 'gray-sternocostal', 'wp-sternocostal-joints'])),
    'sternal_membrane': dict(
        vi='màng ức', en='sternal membrane', la='membrana sterni', draft=True,
        bones=['manubrium', 'sternum_body'],
        A=('a fibrous layer covering the anterior surface of the sternum, formed by the interlacing fibres of the radiate sternocostal ligaments of both sides.',
           'Một lớp sợi phủ mặt trước xương ức, đan từ các thớ của dây chằng tia ức – sườn hai bên.',
           ['kh-sternocostal-joints', 'gray-sternocostal', 'els-radiate-sternochondral'], ['manubrium', 'sternum_body']),
        F=('It covers the anterior surface of the sternum and is thickest over its lower part.',
           'Màng phủ mặt trước xương ức và dày nhất ở phần dưới.', ['kh-sternocostal-joints', 'gray-sternocostal'])),
    'costoxiphoid': dict(
        vi='dây chằng sườn – mũi ức', en='costoxiphoid ligaments', la='ligg. costoxiphoidea', draft=True,
        bones=['cartilage.costal_7', 'xiphoid_process'],
        A=('They connect the anterior and posterior surfaces of the seventh costal cartilage to the anterior and posterior surfaces of the xiphoid process.',
           'Các dây chằng này nối mặt trước và mặt sau sụn sườn VII với mặt trước và mặt sau mỏm mũi kiếm.',
           ['wp-costoxiphoid-ligaments', 'gray-sternocostal', 'kh-sternocostal-joints'], ['cartilage.costal_7', 'xiphoid_process']),
        F=('They are not present in every individual and vary in size; the posterior ones are less distinct.',
           'Không phải ai cũng có và kích thước thay đổi; các dây chằng ở phía sau kém rõ hơn.', ['wp-costoxiphoid-ligaments', 'gray-sternocostal'])),
    'superior_costotransverse': dict(
        vi='dây chằng sườn – mỏm ngang trên', en='superior costotransverse ligament', la='lig. costotransversarium superius', draft=True,
        bones=RIBS[1:] + TV[:11],
        A=('It runs from the crest on the upper border of the neck of the rib up to the lower border of the transverse process of the vertebra above; the first rib has none.',
           'Dây chằng đi từ mào ở bờ trên cổ xương sườn lên bờ dưới mỏm ngang của đốt sống ở trên; xương sườn I không có.',
           ['wp-superior-costotransverse-ligament', 'kh-costovertebral-joints', 'els-superior-costotransverse'], ['rib_6.crest_of_neck', 'vertebra_t8.transverse_process']),
        F=('It strengthens the costotransverse joint.', 'Dây chằng tăng cường khớp sườn – mỏm ngang.',
           ['els-superior-costotransverse', 'kh-costovertebral-joints'])),
    'lateral_costotransverse': dict(
        vi='dây chằng sườn – mỏm ngang ngoài', en='lateral costotransverse ligament', la='lig. costotransversarium laterale', draft=True,
        bones=RIBS[:10] + TV[:10],
        A=('a short, thick band from the tip of the transverse process to the rough, non-articular part of the tubercle of the corresponding rib.',
           'Một dải ngắn, dày đi từ đỉnh mỏm ngang tới phần sần không tiếp khớp của củ sườn cùng số.',
           ['wp-lateral-costotransverse-ligament', 'kh-costovertebral-joints', 'els-lateral-costotransverse'], ['vertebra_t8.transverse_process', 'rib_6.tubercle']),
        F=('It reinforces the costotransverse joint posteriorly.', 'Dây chằng tăng cường khớp sườn – mỏm ngang ở phía sau.',
           ['wp-lateral-costotransverse-ligament', 'els-lateral-costotransverse'])),
    'lumbocostal': dict(
        vi='dây chằng thắt lưng – sườn', en='lumbocostal ligament', la='lig. lumbocostale', draft=True,
        bones=['rib_12', 'vertebra_l1'],
        A=('It connects the twelfth rib, near its neck, to the transverse process of the first lumbar vertebra.',
           'Dây chằng nối xương sườn XII, gần cổ sườn, với mỏm ngang đốt sống thắt lưng I.',
           ['wp-lumbocostal-ligament', 'els-lumbocostal', 'gray-costovertebral'], ['rib_12.body', 'vertebra_l1']),
        F=('this strong fibrous band anchors the twelfth rib to the lumbar part of the vertebral column.', 'Dải sợi chắc này buộc xương sườn XII vào cột sống thắt lưng.',
           ['els-lumbocostal', 'gray-costovertebral'])),
}

SOURCES = [
    S('kh-costovertebral-joints', 'Costovertebral joints (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/costovertebral-joints'),
    S('kh-intercostal-spaces', 'Intercostal spaces (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/intercostal-spaces'),
    S('els-radiate-head-of-rib', 'Radiate ligament of head of rib (Elsevier Complete Anatomy)', 'elsevier',
      'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-thorax/radiate-ligament-of-head-of-rib/24714'),
    S('els-intra-articular-head-of-rib', 'Intra-articular ligament of head of rib (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-thorax/interarticular-ligament-of-head-of-rib-left/19171'),
    S('kh-sternocostal-joints', 'Sternocostal joints (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/sternocostal-joints'),
    S('els-radiate-sternochondral', 'Radiate sternochondral ligaments (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-thorax/radiate-sternochondral-ligaments/23210'),
    S('els-superior-costotransverse', 'Superior costotransverse ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-thorax/superior-costotransverse-ligament/24165'),
    S('els-lateral-costotransverse', 'Lateral costotransverse ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-thorax/lateral-costotransverse-ligament/17229'),
    S('els-lumbocostal', 'Lumbocostal ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-thorax/lumbocostal-ligament-right/21050'),
    S('uams-thorax-joints', 'Joints and ligaments of the thorax (UAMS Human Structure anatomy tables)', 'uams',
      'https://medicine.uams.edu/neurobiology/education/medical-school-courses/human-structure-module/anatomy-tables/joint-tables/joints-and-ligaments-of-the-thorax'),
    S('gray-sternocostal', "Sternocostal articulations (Gray's Anatomy, 1918, theodora.com)", 'gray', 'https://www.theodora.com/anatomy/sternocostal_articulations.html', licence='public domain'),
    S('gray-costovertebral', "Costovertebral articulations (Gray's Anatomy, 1918, theodora.com)", 'gray', 'https://www.theodora.com/anatomy/costovertebral_articulations.html', licence='public domain'),
    S('dartmouth-bha-ch20', 'Human anatomy, chapter 20: The thoracic wall and mediastinum (Dartmouth)', 'dartmouth',
      'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_4/chapter_20.html'),
] + wp('Radiate ligament of head of rib', 'Costotransverse ligament', 'External intercostal membrane', 'Radiate sternocostal ligaments', 'Costoxiphoid ligaments',
        'Superior costotransverse ligament', 'Lateral costotransverse ligament', 'Lumbocostal ligament')

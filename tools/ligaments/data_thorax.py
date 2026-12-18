"""Ligaments of the ribcage (thread "Add ligaments to the whole body", 2026-12-18): the joints of the ribs with the
vertebrae and the intercostal membranes. Both sides are real parts (_r, _l).

Names: VTT lecture (màng gian sườn ngoài, màng gian sườn trong); the ribcage's own checked name (dây chằng trong khớp
đầu sườn); the rest built from the app's checked joint names (khớp đầu sườn, khớp sườn – mỏm ngang) and marked draft.
Grouping: by joint (Kenhub "Costovertebral joints", TeachMeAnatomy "The thoracic spine"); the membranes belong to the
intercostal spaces (Kenhub "Intercostal spaces"), not to a joint.
"""
from common import S, wp

MID, BONES_REGION = 'thorax_ligaments', 'thorax'
MORE_BONE_REGIONS = ['vertebral_column']
TITLE = ('Dây chằng lồng ngực', 'Ligaments of the thorax')
TIPS_SEARCHED = ['tma-thoracic-spine', 'kh-costovertebral-joints', 'kh-intercostal-spaces', 'tma-ribs']

RIBS = [f'rib_{i}' for i in range(1, 13)]
TV = [f'vertebra_t{i}' for i in range(1, 13)]
VTT = 'vtt-bai-giang-giai-phau-2026'

TREE = {'thoracic_cage': [
    ('joint.costovertebral', None, None, ['radiate_head_of_rib', 'intra_articular_costal']),
    ('joint.costotransverse', None, None, ['costotransverse']),
    (None, None, None, ['external_intercostal_membrane', 'internal_intercostal_membrane']),
]}

L = {
    'radiate_head_of_rib': dict(
        vi='dây chằng tia đầu sườn', en='radiate ligament of the head of the rib', la='lig. radiatum capitis costae', draft=True,
        bones=RIBS + TV + ['vertebra_c7'],
        A=('The radiate ligament fans out from the front of the head of the rib to the bodies of the two vertebrae it meets and the disc between them.',
           'Dây chằng tia tỏa ra từ mặt trước đầu xương sườn tới thân hai đốt sống mà đầu sườn tiếp khớp và đĩa gian đốt sống giữa chúng.',
           ['tma-thoracic-spine', 'kh-costovertebral-joints', 'wp-radiate-ligament-of-head-of-rib'], ['rib_6_r.head', 'vertebra_t6.body', 'vertebra_t5.body']),
        F=('It holds the head of the rib close against the vertebral bodies and strengthens the front of the joint, so the joint only glides slightly.',
           'Dây chằng giữ đầu sườn áp sát vào thân đốt sống và tăng cường phía trước khớp, nên khớp chỉ trượt nhẹ.',
           ['els-radiate-head-of-rib', 'wp-radiate-ligament-of-head-of-rib'])),
    'intra_articular_costal': dict(
        known=True, la='lig. intraarticulare capitis costae', bones=RIBS[1:9] + TV,
        A=('The intra-articular ligament runs from the crest on the head of the rib to the intervertebral disc (ribs 2 to 9).',
           'Dây chằng trong khớp đi từ mào đầu sườn tới đĩa gian đốt sống (ở xương sườn II đến IX).',
           ['tma-thoracic-spine', 'kh-costovertebral-joints', 'els-intra-articular-head-of-rib'], ['rib_6_r.crest_of_head']),
        F=('It splits the joint of the head of the rib into an upper and a lower cavity and steadies the joint.',
           'Dây chằng chia khớp đầu sườn thành ổ khớp trên và ổ khớp dưới, và giữ vững khớp.', ['kh-costovertebral-joints', 'els-intra-articular-head-of-rib'])),
    'costotransverse': dict(
        vi='dây chằng sườn – mỏm ngang', en='costotransverse ligament', la='lig. costotransversarium', draft=True,
        bones=RIBS[:10] + TV[:10],
        A=('The costotransverse ligament fills the gap between the neck of the rib and the transverse process of its own vertebra.',
           'Dây chằng sườn – mỏm ngang lấp khoảng giữa cổ xương sườn và mỏm ngang của đốt sống cùng số.',
           ['tma-thoracic-spine', 'kh-costovertebral-joints', 'wp-costotransverse-ligament'], ['rib_6_r.neck', 'vertebra_t6.transverse_process']),
        F=('It strengthens the costotransverse joint; it is small or absent at the 11th and 12th ribs.',
           'Dây chằng tăng cường khớp sườn – mỏm ngang; ở xương sườn XI và XII dây chằng nhỏ hoặc không có.', ['wp-costotransverse-ligament', 'kh-costovertebral-joints'])),
    'external_intercostal_membrane': dict(
        vi='màng gian sườn ngoài', en='external intercostal membrane', la='membrana intercostalis externa', src=[VTT],
        bones=RIBS[:10] + [f'cartilage.costal_{i}' for i in range(1, 11)] + ['manubrium', 'sternum_body'],
        A=('The external intercostal membrane lies in front, between the costal cartilages, from the costochondral junctions to the sternum.',
           'Màng gian sườn ngoài nằm ở phía trước, giữa các sụn sườn, từ chỗ nối sườn – sụn sườn tới xương ức.',
           ['kh-intercostal-spaces', 'wp-external-intercostal-membrane', 'dartmouth-bha-ch20'], ['cartilage.costal_4']),
        F=('It continues the external intercostal muscle where the muscle stops, closing the outer layer of the intercostal space.',
           'Màng tiếp nối cơ gian sườn ngoài ở chỗ cơ dừng lại, đóng kín lớp ngoài của khoang gian sườn.',
           ['wp-external-intercostal-membrane', 'dartmouth-bha-ch20', 'kh-intercostal-spaces'])),
    'internal_intercostal_membrane': dict(
        vi='màng gian sườn trong', en='internal intercostal membrane', la='membrana intercostalis interna', src=[VTT],
        bones=RIBS + TV,
        A=('The internal intercostal membrane lies at the back, between the ribs, from the angles of the ribs to the vertebral column.',
           'Màng gian sườn trong nằm ở phía sau, giữa các xương sườn, từ góc sườn tới cột sống.',
           ['kh-intercostal-spaces', 'dartmouth-bha-ch20'], ['rib_6_r.angle']),
        F=('It continues the internal intercostal muscle behind the angles of the ribs, closing the inner layer of the intercostal space.',
           'Màng tiếp nối cơ gian sườn trong ở phía sau góc sườn, đóng kín lớp trong của khoang gian sườn.', ['dartmouth-bha-ch20', 'kh-intercostal-spaces'])),
}

SOURCES = [
    S('kh-costovertebral-joints', 'Costovertebral joints (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/costovertebral-joints'),
    S('kh-intercostal-spaces', 'Intercostal spaces (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/intercostal-spaces'),
    S('els-radiate-head-of-rib', 'Radiate ligament of head of rib (Elsevier Complete Anatomy)', 'elsevier',
      'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-thorax/radiate-ligament-of-head-of-rib/24714'),
    S('els-intra-articular-head-of-rib', 'Intra-articular ligament of head of rib (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-thorax/interarticular-ligament-of-head-of-rib-left/19171'),
    S('dartmouth-bha-ch20', 'Human anatomy, chapter 20: The thoracic wall and mediastinum (Dartmouth)', 'dartmouth',
      'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_4/chapter_20.html'),
] + wp('Radiate ligament of head of rib', 'Costotransverse ligament', 'External intercostal membrane')

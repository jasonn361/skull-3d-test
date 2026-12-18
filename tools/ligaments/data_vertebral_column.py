"""Ligaments of the vertebral column (thread "Add ligaments to the whole body", 2026-12-18).

Names: the Võ Trường Toản lecture (VTT: đĩa gian đốt sống, dây chằng dọc trước, dọc sau, vàng, gian gai, trên gai,
gáy, gian ngang); other names as "còn gọi" (BV Bạch Mai-style exam text "liên gai"). English and Latin: TA98.
Grouping: Kenhub "Joints and ligaments of the vertebral column" and TeachMeAnatomy "The vertebral column": joints
of the vertebral bodies (discs, the two longitudinal ligaments) and joints of the vertebral arches (the rest).
Facts: two agreeing sources each (TeachMeAnatomy, Kenhub, Wikipedia).
Part keys = tools/muscles/regions/vertebral_column_ligament.py (one disc per level, C2-C3 to L5-S1).
"""
from common import S, wp

MID, BONES_REGION = 'vertebral_column_ligaments', 'vertebral_column'
MORE_BONE_REGIONS = ['skull']
TITLE = ('Dây chằng cột sống', 'Ligaments of the vertebral column')
TIPS_SEARCHED = ['tma-vertebral-column', 'kh-joints-ligaments-vertebral-column', 'kh-vertebral-column']

V = ['atlas', 'axis'] + [f'vertebra_c{i}' for i in range(3, 8)] + [f'vertebra_t{i}' for i in range(1, 13)] + [f'vertebra_l{i}' for i in range(1, 6)] + ['sacrum']
LEVEL = {'atlas': 'C1', 'axis': 'C2', 'sacrum': 'S1', **{v: v.split('_')[1].upper() for v in V if v.startswith('vertebra_')}}
DISCS = []
for up, lo in zip(V[1:-1], V[2:]):
    DISCS.append((f'intervertebral_disc_{LEVEL[up].lower()}_{LEVEL[lo].lower()}', up, lo))

TREE = {'vertebrae': [
    ('joint.atlanto_occipital', None, None, ['anterior_atlanto_occipital', 'posterior_atlanto_occipital']),
    ('joint.atlanto_axial_median', None, None, ['transverse_atlas', 'alar', 'apical_dens', 'tectorial']),
    ('lg_vertebral_bodies', 'các khớp giữa các thân đốt sống', 'joints of the vertebral bodies',
     [d[0] for d in DISCS] + ['anterior_longitudinal', 'posterior_longitudinal']),
    ('lg_vertebral_arches', 'các khớp giữa các cung đốt sống', 'joints of the vertebral arches',
     ['ligamenta_flava', 'interspinous', 'supraspinous', 'nuchal', 'intertransverse']),
]}
VTT = 'vtt-bai-giang-giai-phau-2026'
SPINE = ['tma-vertebral-column', 'kh-joints-ligaments-vertebral-column']

L = {}
for key, up, lo in DISCS:
    a, b = LEVEL[up], LEVEL[lo]
    L[key] = dict(
        vi=f'đĩa gian đốt sống {a}–{b}', en=f'intervertebral disc {a}–{b}', la='discus intervertebralis', alt=['đĩa đệm'], src=[VTT, 'vn-kham-cot-song'],
        bones=[up, lo],
        A=(f'The {a}–{b} disc joins the body of {a} to the body of {b}; it has an outer fibrous ring (anulus fibrosus) around a soft centre (nucleus pulposus).',
           f'Đĩa {a}–{b} nối thân đốt sống {a} với thân đốt sống {b}; đĩa gồm vòng sợi ở ngoài bao quanh nhân tủy mềm ở giữa.',
           SPINE + ['wp-intervertebral-disc'], [f'{up}.body', f'{lo}.body' if lo != 'sacrum' else 'sacrum.base']),
        F=('The disc holds the vertebrae together, lets them move slightly on each other and absorbs shocks along the spine.',
           'Đĩa nối các đốt sống với nhau, cho phép chúng cử động nhẹ trên nhau và làm giảm chấn động dọc cột sống.', SPINE + ['wp-intervertebral-disc']))

L.update({
    'anterior_longitudinal': dict(
        known=True, la='lig. longitudinale anterius', bones=V,
        A=('The anterior longitudinal ligament runs down the front of the vertebral bodies and discs, from the anterior tubercle of the atlas (and the occipital bone) to the front of the upper sacrum.',
           'Dây chằng dọc trước chạy dọc mặt trước các thân đốt sống và đĩa gian đốt sống, từ củ trước đốt đội (và xương chẩm) tới mặt trước phần trên xương cùng.',
           ['kh-joints-ligaments-vertebral-column', 'wp-anterior-longitudinal-ligament'], ['atlas.anterior_tubercle', 'sacrum.pelvic_surface']),
        F=('It is thick and strong and prevents overextension (bending backwards) of the spine.', 'Dây chằng dày, chắc, ngăn cột sống duỗi quá mức (ngửa ra sau).',
           SPINE + ['wp-anterior-longitudinal-ligament'])),
    'posterior_longitudinal': dict(
        vi='dây chằng dọc sau', en='posterior longitudinal ligament', la='lig. longitudinale posterius', src=[VTT, 'vn-kham-cot-song'],
        bones=V[1:],
        A=('The posterior longitudinal ligament runs down the back of the vertebral bodies inside the vertebral canal, from the axis to the sacrum; above, it continues as the tectorial membrane.',
           'Dây chằng dọc sau chạy dọc mặt sau các thân đốt sống ở trong ống sống, từ đốt trục tới xương cùng; ở trên, dây chằng liên tiếp với màng mái.',
           ['kh-joints-ligaments-vertebral-column', 'wp-posterior-longitudinal-ligament'], ['axis.body', 'sacrum.sacral_canal']),
        F=('It is weaker than the anterior ligament; it resists overflexion of the spine and helps stop the disc bulging backwards.',
           'Dây chằng yếu hơn dây chằng dọc trước; dây chằng chống gấp cột sống quá mức và góp phần ngăn đĩa gian đốt sống lồi ra sau.',
           SPINE + ['wp-posterior-longitudinal-ligament'])),
    'ligamenta_flava': dict(
        vi='dây chằng vàng', en='ligamenta flava', la='ligg. flava', src=[VTT, 'vn-kham-cot-song'], bones=V[1:],
        A=('The ligamenta flava join the laminae of neighbouring vertebrae, from the front of the lamina above to the back of the lamina below, from the axis down to the sacrum.',
           'Các dây chằng vàng nối mảnh cung đốt sống của các đốt sống kề nhau, từ mặt trước mảnh cung trên tới mặt sau mảnh cung dưới, từ đốt trục xuống xương cùng.',
           ['kh-joints-ligaments-vertebral-column', 'tma-vertebral-column', 'wp-ligamenta-flava'], ['axis.lamina', 'vertebra_t6.lamina']),
        F=('They are elastic; they resist separation of the laminae when the spine bends forward and help it straighten again.',
           'Dây chằng có tính đàn hồi; chúng chống lại sự tách rời các mảnh cung khi cột sống gấp và giúp cột sống duỗi thẳng trở lại.',
           ['kh-joints-ligaments-vertebral-column', 'wp-ligamenta-flava', 'tma-cervical-spine'])),
    'interspinous': dict(
        vi='dây chằng gian gai', en='interspinous ligaments', la='ligg. interspinalia', alt=['dây chằng liên gai'], src=[VTT], bones=V[1:],
        A=('The interspinous ligaments join neighbouring spinous processes, from the root to the tip of each process.',
           'Các dây chằng gian gai nối các mỏm gai kề nhau, từ nền tới đỉnh mỗi mỏm gai.',
           SPINE + ['wp-interspinous-ligament'], ['axis.spinous_process', 'vertebra_t6.spinous_process']),
        F=('They are thin sheets that limit forward bending of the spine.', 'Đây là những màng mỏng, hạn chế cột sống gấp ra trước.',
           ['wp-interspinous-ligament', 'tma-cervical-spine'])),
    'supraspinous': dict(
        vi='dây chằng trên gai', en='supraspinous ligament', la='lig. supraspinale', src=[VTT], bones=[f'vertebra_c7'] + V[7:],
        A=('The supraspinous ligament joins the tips of the spinous processes from the seventh cervical vertebra to the sacrum; above C7 it continues as the nuchal ligament.',
           'Dây chằng trên gai nối đỉnh các mỏm gai từ đốt sống cổ VII tới xương cùng; trên C7, dây chằng liên tiếp với dây chằng gáy.',
           ['kh-joints-ligaments-vertebral-column', 'wp-supraspinous-ligament', 'tma-vertebral-column'], ['vertebra_c7.spinous_process', 'sacrum.median_sacral_crest']),
        F=('It resists separation of the spinous processes and overflexion of the spine.', 'Dây chằng chống lại sự tách rời các mỏm gai và chống gấp cột sống quá mức.',
           ['kh-joints-ligaments-vertebral-column', 'wp-supraspinous-ligament'])),
    'nuchal': dict(
        known=True, la='lig. nuchae', bones=['occipital_bone', 'atlas', 'axis'] + [f'vertebra_c{i}' for i in range(3, 8)],
        A=('The nuchal ligament runs in the midline of the back of the neck from the external occipital protuberance to the spinous process of C7, with a sheet to the cervical spinous processes.',
           'Dây chằng gáy chạy ở đường giữa sau cổ, từ ụ chẩm ngoài tới mỏm gai đốt sống cổ VII, có một mảnh xơ bám vào các mỏm gai đốt sống cổ.',
           ['kh-joints-ligaments-vertebral-column', 'wp-nuchal-ligament'], ['atlas.posterior_tubercle', 'vertebra_c7.spinous_process']),
        F=('It is the upward continuation of the supraspinous ligament and gives attachment to the trapezius and other neck muscles.',
           'Dây chằng là phần liên tiếp lên trên của dây chằng trên gai và là chỗ bám của cơ thang và các cơ khác ở cổ.', ['tma-cervical-spine', 'wp-nuchal-ligament'])),
    'intertransverse': dict(
        vi='dây chằng gian ngang', en='intertransverse ligaments', la='ligg. intertransversaria', alt=['dây chằng gian mỏm ngang'], src=[VTT], bones=V[1:-1],
        A=('The intertransverse ligaments join the transverse processes of neighbouring vertebrae.', 'Các dây chằng gian ngang nối các mỏm ngang của các đốt sống kề nhau.',
           SPINE + ['wp-intertransverse-ligament'], ['vertebra_t6.transverse_process']),
        F=('They limit bending of the spine to the side.', 'Dây chằng hạn chế cột sống nghiêng sang bên.', ['kh-joints-ligaments-vertebral-column', 'els-intertransverse'])),
})

# craniovertebral ligaments (models: tools/ligaments/craniovertebral.py). Grouping = TA98: membranes with the
# atlanto-occipital joint; transverse, alar, apical ligaments and tectorial membrane with the median atlanto-axial joint.
KHV = 'kh-joints-ligaments-vertebral-column'
L.update({
    'transverse_atlas': dict(
        known=True, la='lig. transversum atlantis', bones=['atlas'],
        A=('The transverse ligament of the atlas runs between the tubercles on the inner sides of the two lateral masses of the atlas, arching behind the dens.',
           'Dây chằng ngang đốt đội căng giữa hai củ ở mặt trong hai khối bên đốt đội, vắt ngang phía sau mỏm răng.',
           [KHV, 'wp-transverse-ligament-of-atlas', 'tma-cervical-spine'], ['atlas.tubercle_for_transverse_ligament', 'atlas.lateral_mass']),
        F=('It holds the dens of the axis against the anterior arch of the atlas.', 'Dây chằng giữ mỏm răng đốt trục áp vào cung trước đốt đội.',
           [KHV, 'tma-cervical-spine', 'wp-transverse-ligament-of-atlas'])),
    'alar': dict(
        known=True, la='ligg. alaria', bones=['axis', 'occipital_bone'],
        A=('Each alar ligament runs almost horizontally from the side of the upper dens to the inner side of the occipital condyle at the edge of the foramen magnum.',
           'Mỗi dây chằng cánh chạy gần nằm ngang từ bờ bên phần trên mỏm răng tới mặt trong lồi cầu chẩm, ở bờ lỗ lớn.',
           [KHV, 'wp-alar-ligament'], ['axis.dens', 'occipital_bone.condyle']),
        F=('They limit turning of the head too far to the side.', 'Dây chằng hạn chế đầu xoay quá mức sang bên.', [KHV, 'wp-alar-ligament'])),
    'apical_dens': dict(
        known=True, la='lig. apicis dentis', bones=['axis', 'occipital_bone'],
        A=('The apical ligament runs from the tip of the dens to the anterior margin of the foramen magnum.',
           'Dây chằng đỉnh răng đi từ đỉnh mỏm răng tới bờ trước lỗ lớn xương chẩm.', [KHV, 'wp-apical-ligament-of-dens'], ['axis.apex_of_dens', 'occipital_bone.foramen_magnum']),
        F=('It is a small fibrous cord, a remnant of the notochord.', 'Đây là một dải xơ nhỏ, di tích của dây sống.', [KHV, 'wp-apical-ligament-of-dens'])),
    'tectorial': dict(
        vi='màng mái', en='tectorial membrane', la='membrana tectoria', draft=True, bones=['axis', 'occipital_bone'],
        A=('The tectorial membrane runs from the back of the body of the axis, behind the dens and its ligaments, through the foramen magnum to the floor of the skull above it.',
           'Màng mái đi từ mặt sau thân đốt trục, phía sau mỏm răng và các dây chằng của nó, qua lỗ lớn tới nền sọ phía trên lỗ.',
           [KHV, 'wp-tectorial-membrane-of-atlanto-axial-joint'], ['axis.body', 'occipital_bone.foramen_magnum']),
        F=('It is the upward continuation of the posterior longitudinal ligament and covers the median atlanto-axial joint from behind.',
           'Màng là phần liên tiếp lên trên của dây chằng dọc sau, che phủ khớp đội – trục giữa từ phía sau.', [KHV, 'wp-tectorial-membrane-of-atlanto-axial-joint'])),
    'anterior_atlanto_occipital': dict(
        vi='màng đội – chẩm trước', en='anterior atlanto-occipital membrane', la='membrana atlantooccipitalis anterior', draft=True, bones=['atlas', 'occipital_bone'],
        A=('The anterior atlanto-occipital membrane runs from the upper border of the anterior arch of the atlas to the anterior margin of the foramen magnum.',
           'Màng đội – chẩm trước đi từ bờ trên cung trước đốt đội tới bờ trước lỗ lớn xương chẩm.',
           [KHV, 'wp-anterior-atlanto-occipital-membrane', 'els-anterior-atlanto-occipital'], ['atlas.anterior_arch', 'occipital_bone.foramen_magnum']),
        F=('It helps keep the atlanto-occipital joints stable and limits too much movement there.', 'Màng góp phần giữ vững các khớp đội – chẩm và hạn chế cử động quá mức ở đó.',
           ['wp-anterior-atlanto-occipital-membrane', 'els-anterior-atlanto-occipital'])),
    'posterior_atlanto_occipital': dict(
        vi='màng đội – chẩm sau', en='posterior atlanto-occipital membrane', la='membrana atlantooccipitalis posterior', draft=True, bones=['atlas', 'occipital_bone'],
        A=('The posterior atlanto-occipital membrane runs from the upper border of the posterior arch of the atlas to the posterior margin of the foramen magnum.',
           'Màng đội – chẩm sau đi từ bờ trên cung sau đốt đội tới bờ sau lỗ lớn xương chẩm.',
           [KHV, 'wp-posterior-atlanto-occipital-membrane', 'els-posterior-atlanto-occipital'], ['atlas.posterior_arch', 'occipital_bone.foramen_magnum']),
        F=('It limits too much movement at the atlanto-occipital joints.',
           'Màng hạn chế cử động quá mức ở các khớp đội – chẩm.',
           ['wp-posterior-atlanto-occipital-membrane', 'els-posterior-atlanto-occipital'])),
})

SOURCES = [
    S('kh-joints-ligaments-vertebral-column', 'Joints and ligaments of the vertebral column (Kenhub)', 'kenhub',
      'https://www.kenhub.com/en/library/anatomy/joints-and-ligaments-of-the-vertebral-column'),
    S('vn-kham-cot-song', 'Khám cột sống, xương chậu (bài 8, tài liệu khám lâm sàng)', 'google docs', 'https://docs.google.com/document/d/1ZuxpLHrq24kMLM8ruC1bPOFbwNdDf_IY', lang='vi', use='names'),
    S('els-intertransverse', 'Intertransverse ligaments, thoracic region (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/intertransverse-ligaments-thoracic-region-left/17423'),
] + wp('Intervertebral disc', 'Anterior longitudinal ligament', 'Posterior longitudinal ligament', 'Ligamenta flava', 'Interspinous ligament',
       'Supraspinous ligament', 'Nuchal ligament', 'Intertransverse ligament', 'Transverse ligament of atlas', 'Alar ligament',
       'Apical ligament of dens', 'Tectorial membrane of atlanto-axial joint', 'Anterior atlanto-occipital membrane', 'Posterior atlanto-occipital membrane') + [
    S('els-anterior-atlanto-occipital', 'Anterior atlantooccipital membrane (Elsevier Complete Anatomy)', 'elsevier',
      'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/anterior-atlantooccipital-membrane/18214'),
    S('els-posterior-atlanto-occipital', 'Posterior atlantooccipital membrane (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/posterior-atlantooccipital-membrane/17684')]

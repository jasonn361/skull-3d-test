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
DATA_VERSION = '2026-12-23.1'   # capsules of the facet joints, the ligaments of the first two vertebrae
MORE_BONE_REGIONS = ['skull']
TITLE = ('Dây chằng cột sống', 'Ligaments of the vertebral column')
TIPS_SEARCHED = ['tma-vertebral-column', 'kh-joints-ligaments-vertebral-column', 'kh-vertebral-column']

V = ['atlas', 'axis'] + [f'vertebra_c{i}' for i in range(3, 8)] + [f'vertebra_t{i}' for i in range(1, 13)] + [f'vertebra_l{i}' for i in range(1, 6)] + ['sacrum']
LEVEL = {'atlas': 'C1', 'axis': 'C2', 'sacrum': 'S1', **{v: v.split('_')[1].upper() for v in V if v.startswith('vertebra_')}}
DISCS = []
for up, lo in zip(V[1:-1], V[2:]):
    DISCS.append((f'intervertebral_disc_{LEVEL[up].lower()}_{LEVEL[lo].lower()}', up, lo))

TREE = {'vertebrae': [
    ('joint.atlanto_occipital', None, None, ['anterior_atlanto_occipital', 'posterior_atlanto_occipital', 'atlanto_occipital_capsule', 'lateral_atlanto_occipital']),
    ('joint.atlanto_axial_median', None, None, ['transverse_atlas', 'cruciform_longitudinal', 'alar', 'apical_dens', 'tectorial', 'anterior_atlantoaxial', 'posterior_atlantoaxial']),
    ('joint.atlanto_axial_lateral', None, None, ['lateral_atlantoaxial_capsule']),
    ('lg_vertebral_bodies', 'các khớp giữa các thân đốt sống', 'joints of the vertebral bodies',
     [d[0] for d in DISCS] + ['anterior_longitudinal', 'posterior_longitudinal']),
    ('lg_vertebral_arches', 'các khớp giữa các cung đốt sống', 'joints of the vertebral arches',
     ['ligamenta_flava', 'interspinous', 'supraspinous', 'nuchal', 'intertransverse', 'zygapophysial_capsules']),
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
        F=('The disc binds the vertebrae together, allows slight movement between them and absorbs shock along the vertebral column.',
           'Đĩa nối các đốt sống với nhau, cho phép các đốt này cử động nhẹ so với nhau và làm giảm chấn động dọc cột sống.', SPINE + ['wp-intervertebral-disc']))

L.update({
    'anterior_longitudinal': dict(
        known=True, la='lig. longitudinale anterius', bones=V,
        A=('The anterior longitudinal ligament runs along the anterior surfaces of the vertebral bodies and intervertebral discs, from the anterior tubercle of the atlas (and the occipital bone) to the anterior surface of the upper part of the sacrum.',
           'Dây chằng dọc trước chạy dọc mặt trước các thân đốt sống và đĩa gian đốt sống, từ củ trước đốt đội (và xương chẩm) tới mặt trước phần trên xương cùng.',
           ['kh-joints-ligaments-vertebral-column', 'wp-anterior-longitudinal-ligament'], ['atlas.anterior_tubercle', 'sacrum.pelvic_surface']),
        F=('It is thick and strong and prevents hyperextension (bending backwards) of the vertebral column.', 'Dây chằng dày, chắc, ngăn cột sống duỗi quá mức (ngửa ra sau).',
           SPINE + ['wp-anterior-longitudinal-ligament'])),
    'posterior_longitudinal': dict(
        vi='dây chằng dọc sau', en='posterior longitudinal ligament', la='lig. longitudinale posterius', src=[VTT, 'vn-kham-cot-song'],
        bones=V[1:],
        A=('The posterior longitudinal ligament runs along the posterior surfaces of the vertebral bodies within the vertebral canal, from the axis to the sacrum; above, it is continuous with the tectorial membrane.',
           'Dây chằng dọc sau chạy dọc mặt sau các thân đốt sống ở trong ống sống, từ đốt trục tới xương cùng; ở trên, dây chằng liên tiếp với màng mái.',
           ['kh-joints-ligaments-vertebral-column', 'wp-posterior-longitudinal-ligament'], ['axis.body', 'sacrum.sacral_canal']),
        F=('It is weaker than the anterior ligament; it resists excessive flexion of the vertebral column and helps to prevent posterior protrusion of the intervertebral discs.',
           'Dây chằng yếu hơn dây chằng dọc trước; dây chằng chống gấp cột sống quá mức và góp phần ngăn đĩa gian đốt sống lồi ra sau.',
           SPINE + ['wp-posterior-longitudinal-ligament'])),
    'ligamenta_flava': dict(
        vi='dây chằng vàng', en='ligamenta flava', la='ligg. flava', src=[VTT, 'vn-kham-cot-song'], bones=V[1:],
        A=('The ligamenta flava connect the laminae of adjacent vertebrae, from the anterior surface of the lamina above to the posterior surface of the lamina below, from the axis down to the sacrum.',
           'Các dây chằng vàng nối mảnh cung đốt sống của các đốt sống kề nhau, từ mặt trước mảnh cung trên tới mặt sau mảnh cung dưới, từ đốt trục xuống xương cùng.',
           ['kh-joints-ligaments-vertebral-column', 'tma-vertebral-column', 'wp-ligamenta-flava'], ['axis.lamina', 'vertebra_t6.lamina']),
        F=('They are elastic; they resist separation of the laminae when the spine bends forward and help it straighten again.',
           'Các dây chằng vàng có tính đàn hồi, hạn chế các mảnh cung tách xa nhau khi cột sống gấp và giúp cột sống duỗi thẳng trở lại.',
           ['kh-joints-ligaments-vertebral-column', 'wp-ligamenta-flava', 'tma-cervical-spine'])),
    'interspinous': dict(
        vi='dây chằng gian gai', en='interspinous ligaments', la='ligg. interspinalia', alt=['dây chằng liên gai'], src=[VTT], bones=V[1:],
        A=('The interspinous ligaments connect adjacent spinous processes, from the root to the tip of each process.',
           'Các dây chằng gian gai nối các mỏm gai kề nhau, từ nền tới đỉnh mỗi mỏm gai.',
           SPINE + ['wp-interspinous-ligament'], ['axis.spinous_process', 'vertebra_t6.spinous_process']),
        F=('They are thin sheets that limit flexion of the vertebral column.', 'Đây là những màng mỏng, hạn chế cột sống gấp ra trước.',
           ['wp-interspinous-ligament', 'tma-cervical-spine'])),
    'supraspinous': dict(
        vi='dây chằng trên gai', en='supraspinous ligament', la='lig. supraspinale', src=[VTT], bones=[f'vertebra_c7'] + V[7:],
        A=('The supraspinous ligament connects the tips of the spinous processes from the seventh cervical vertebra to the sacrum; above C7 it is continuous with the nuchal ligament.',
           'Dây chằng trên gai nối đỉnh các mỏm gai từ đốt sống cổ VII tới xương cùng; trên C7, dây chằng liên tiếp với dây chằng gáy.',
           ['kh-joints-ligaments-vertebral-column', 'wp-supraspinous-ligament', 'tma-vertebral-column'], ['vertebra_c7.spinous_process', 'sacrum.median_sacral_crest']),
        F=('It resists separation of the spinous processes and excessive flexion of the vertebral column.', 'Dây chằng hạn chế các mỏm gai tách xa nhau và chống gấp cột sống quá mức.',
           ['kh-joints-ligaments-vertebral-column', 'wp-supraspinous-ligament'])),
    'nuchal': dict(
        known=True, la='lig. nuchae', bones=['occipital_bone', 'atlas', 'axis'] + [f'vertebra_c{i}' for i in range(3, 8)],
        A=('The nuchal ligament runs in the midline of the back of the neck from the external occipital protuberance to the spinous process of C7, with a fibrous sheet attached to the cervical spinous processes.',
           'Dây chằng gáy chạy ở đường giữa sau cổ, từ ụ chẩm ngoài tới mỏm gai đốt sống cổ VII, có một mảnh xơ bám vào các mỏm gai đốt sống cổ.',
           ['kh-joints-ligaments-vertebral-column', 'wp-nuchal-ligament'], ['atlas.posterior_tubercle', 'vertebra_c7.spinous_process']),
        F=('It is the upward continuation of the supraspinous ligament and gives attachment to trapezius and other muscles of the neck.',
           'Dây chằng là phần liên tiếp lên trên của dây chằng trên gai và là chỗ bám của cơ thang và các cơ khác ở cổ.', ['tma-cervical-spine', 'wp-nuchal-ligament'])),
    'intertransverse': dict(
        vi='dây chằng gian ngang', en='intertransverse ligaments', la='ligg. intertransversaria', alt=['dây chằng gian mỏm ngang'], src=[VTT], bones=V[:-1],
        A=('The intertransverse ligaments connect the transverse processes of adjacent vertebrae.', 'Các dây chằng gian ngang nối các mỏm ngang của các đốt sống kề nhau.',
           SPINE + ['wp-intertransverse-ligament'], ['vertebra_t6.transverse_process']),
        F=('They limit lateral flexion of the vertebral column.', 'Dây chằng hạn chế cột sống nghiêng sang bên.', ['kh-joints-ligaments-vertebral-column', 'els-intertransverse'])),
})

# craniovertebral ligaments (models: tools/ligaments/craniovertebral.py). Grouping = TA98: membranes with the
# atlanto-occipital joint; transverse, alar, apical ligaments and tectorial membrane with the median atlanto-axial joint.
KHV = 'kh-joints-ligaments-vertebral-column'
L.update({
    'transverse_atlas': dict(
        known=True, la='lig. transversum atlantis', bones=['atlas'],
        A=('The transverse ligament of the atlas runs between the tubercles on the medial surfaces of the two lateral masses of the atlas, arching behind the dens.',
           'Dây chằng ngang đốt đội căng giữa hai củ ở mặt trong hai khối bên đốt đội, bắc ngang phía sau răng đốt trục.',
           [KHV, 'wp-transverse-ligament-of-atlas', 'tma-cervical-spine'], ['atlas.tubercle_for_transverse_ligament', 'atlas.lateral_mass']),
        F=('It holds the dens of the axis against the anterior arch of the atlas.', 'Dây chằng giữ răng đốt trục áp vào cung trước đốt đội.',
           [KHV, 'tma-cervical-spine', 'wp-transverse-ligament-of-atlas'])),
    'alar': dict(
        known=True, la='ligg. alaria', bones=['axis', 'occipital_bone'],
        A=('Each alar ligament runs almost horizontally from the side of the upper part of the dens to the medial side of the occipital condyle at the margin of the foramen magnum.',
           'Mỗi dây chằng cánh chạy gần như nằm ngang từ bờ bên phần trên răng đốt trục tới mặt trong lồi cầu chẩm, ở bờ lỗ lớn.',
           [KHV, 'wp-alar-ligament'], ['axis.dens', 'occipital_bone.condyle']),
        F=('They limit excessive rotation of the head to the side.', 'Dây chằng hạn chế đầu xoay quá mức sang bên.', [KHV, 'wp-alar-ligament'])),
    'apical_dens': dict(
        known=True, la='lig. apicis dentis', bones=['axis', 'occipital_bone'],
        A=('The apical ligament runs from the tip of the dens to the anterior margin of the foramen magnum.',
           'Dây chằng đỉnh răng đi từ đỉnh răng đốt trục tới bờ trước lỗ lớn xương chẩm.', [KHV, 'wp-apical-ligament-of-dens'], ['axis.apex_of_dens', 'occipital_bone.foramen_magnum']),
        F=('It is a small fibrous cord, a remnant of the notochord.', 'Đây là một dải xơ nhỏ, di tích của dây sống.', [KHV, 'wp-apical-ligament-of-dens'])),
    'tectorial': dict(
        vi='màng mái', en='tectorial membrane', la='membrana tectoria', draft=True, bones=['axis', 'occipital_bone'],
        A=('The tectorial membrane runs from the posterior surface of the body of the axis, behind the dens and its ligaments, through the foramen magnum to the base of the skull above it.',
           'Màng mái đi từ mặt sau thân đốt trục, phía sau răng đốt trục và các dây chằng của mỏm này, qua lỗ lớn tới nền sọ phía trên lỗ.',
           [KHV, 'wp-tectorial-membrane-of-atlanto-axial-joint'], ['axis.body', 'occipital_bone.foramen_magnum']),
        F=('It is the upward continuation of the posterior longitudinal ligament and covers the median atlanto-axial joint from behind.',
           'Màng là phần liên tiếp lên trên của dây chằng dọc sau, che phủ khớp đội – trục giữa từ phía sau.', [KHV, 'wp-tectorial-membrane-of-atlanto-axial-joint'])),
    'anterior_atlanto_occipital': dict(
        vi='màng đội – chẩm trước', en='anterior atlanto-occipital membrane', la='membrana atlantooccipitalis anterior', draft=True, bones=['atlas', 'occipital_bone'],
        A=('The anterior atlanto-occipital membrane runs from the upper border of the anterior arch of the atlas to the anterior margin of the foramen magnum.',
           'Màng đội – chẩm trước đi từ bờ trên cung trước đốt đội tới bờ trước lỗ lớn xương chẩm.',
           [KHV, 'wp-anterior-atlanto-occipital-membrane', 'els-anterior-atlanto-occipital'], ['atlas.anterior_arch', 'occipital_bone.foramen_magnum']),
        F=('It helps to stabilise the atlanto-occipital joints and limits excessive movement there.', 'Màng góp phần giữ vững các khớp đội – chẩm và hạn chế cử động quá mức ở đó.',
           ['wp-anterior-atlanto-occipital-membrane', 'els-anterior-atlanto-occipital'])),
    'posterior_atlanto_occipital': dict(
        vi='màng đội – chẩm sau', en='posterior atlanto-occipital membrane', la='membrana atlantooccipitalis posterior', draft=True, bones=['atlas', 'occipital_bone'],
        A=('The posterior atlanto-occipital membrane runs from the upper border of the posterior arch of the atlas to the posterior margin of the foramen magnum.',
           'Màng đội – chẩm sau đi từ bờ trên cung sau đốt đội tới bờ sau lỗ lớn xương chẩm.',
           [KHV, 'wp-posterior-atlanto-occipital-membrane', 'els-posterior-atlanto-occipital'], ['atlas.posterior_arch', 'occipital_bone.foramen_magnum']),
        F=('It limits excessive movement at the atlanto-occipital joints.',
           'Màng hạn chế cử động quá mức ở các khớp đội – chẩm.',
           ['wp-posterior-atlanto-occipital-membrane', 'els-posterior-atlanto-occipital'])),
})

# joints of atlas, axis and skull base, and the facet joints (models: tools/ligaments/refit/fit/fit_neck.py, shaped on the app's own bones and
# joint surfaces; the source atlas has none of them, 2026-12-23). Grouping: TA98, and Kenhub's "Atlantoaxial joint" for the two membranes.
# Latin only where TA98 has a term. "bó dọc", "dây chằng hình chữ thập": two hospital pages; "khớp giữa các mỏm khớp": VTT p. 56.
# Left out because the sources differ: how strong the two longitudinal bands are.
KHA, KHO, KHZ = 'kh-atlantoaxial-joint', 'kh-atlanto-occipital-joint', 'kh-zygapophyseal-joints'
L.update({
    'atlanto_occipital_capsule': dict(
        vi='bao khớp đội – chẩm', en='articular capsule of the atlanto-occipital joint', draft=True, bones=['occipital_bone', 'atlas'],
        A=('On each side a capsule surrounds the occipital condyle and the superior articular surface of the atlas and is attached around their margins; it is thin and loose.',
           'Bao khớp bọc quanh lồi cầu chẩm và hố khớp trên của đốt đội, bám quanh bờ của hai mặt khớp này, mỗi bên có một bao; bao mỏng và lỏng.',
           [KHO, 'gray-vertebral-column-cranium', 'els-atlanto-occipital-capsule'], ['occipital_bone.condyle', 'atlas.superior_articular_surface']),
        F=('It is lax enough to allow nodding of the head, and it helps to stabilise the joint.', 'Bao khớp đủ lỏng để đầu gật được, đồng thời góp phần giữ vững khớp.',
           ['els-atlanto-occipital-capsule', KHO])),
    'lateral_atlanto_occipital': dict(
        vi='dây chằng đội – chẩm bên', en='lateral atlanto-occipital ligament', la='lig. atlantooccipitale laterale', draft=True, bones=['atlas', 'occipital_bone'],
        A=('The lateral atlanto-occipital ligament runs obliquely upwards and medially from the transverse process of the atlas to the jugular process of the occipital bone, one on each side.',
           'Dây chằng đội – chẩm bên đi chếch lên trên và vào trong, từ mỏm ngang đốt đội tới mỏm cảnh của xương chẩm, mỗi bên có một dây chằng.',
           ['gray-vertebral-column-cranium', 'utmb-lateral-atlanto-occipital', 'els-lateral-atlanto-occipital'], ['atlas.transverse_process', 'occipital_bone']),
        F=('It limits lateral flexion of the head and stabilises the atlanto-occipital joint.', 'Dây chằng hạn chế đầu nghiêng sang bên và giữ vững khớp đội – chẩm.',
           ['utmb-lateral-atlanto-occipital', 'dc-lateral-atlanto-occipital'])),
    'lateral_atlantoaxial_capsule': dict(
        vi='bao khớp đội – trục bên', en='articular capsule of the lateral atlanto-axial joint', draft=True, bones=['atlas', 'axis'],
        A=('The capsule is attached around the margins of the inferior articular surface of the atlas and of the superior articular facet of the axis, one on each side; it is thin and loose.',
           'Bao khớp bám quanh bờ mặt khớp dưới của đốt đội và bờ diện khớp trên của đốt trục, mỗi bên có một bao; bao mỏng và lỏng.',
           ['gray-atlas-axis', KHA, 'els-lateral-atlantoaxial-capsule'], ['atlas.inferior_articular_surface', 'axis.superior_articular_facet']),
        F=('It is lax enough to allow the atlas to rotate on the axis with the head, and it helps to limit excessive rotation.',
           'Bao khớp đủ lỏng để đốt đội cùng với đầu xoay trên đốt trục, đồng thời góp phần ngăn xoay quá mức.',
           ['els-lateral-atlantoaxial-capsule', 'jns-craniovertebral-junction'])),
    'anterior_atlantoaxial': dict(
        vi='màng đội – trục trước', en='anterior atlanto-axial membrane', draft=True, bones=['atlas', 'axis'],
        A=('The anterior atlanto-axial membrane runs from the lower border of the anterior arch of the atlas to the anterior surface of the body of the axis.',
           'Màng đội – trục trước đi từ bờ dưới cung trước đốt đội tới mặt trước thân đốt trục.',
           ['gray-atlas-axis', 'wp-anterior-atlantoaxial-ligament', KHA], ['atlas.anterior_arch', 'axis.body']),
        F=('It connects the atlas to the axis anteriorly; in the middle it is reinforced by the upper end of the anterior longitudinal ligament.',
           'Màng nối đốt đội với đốt trục ở phía trước; phần giữa được đầu trên của dây chằng dọc trước tăng cường.',
           ['gray-atlas-axis', 'wp-anterior-atlantoaxial-ligament'])),
    'posterior_atlantoaxial': dict(
        vi='màng đội – trục sau', en='posterior atlanto-axial membrane', draft=True, bones=['atlas', 'axis'],
        A=('The posterior atlanto-axial membrane is a broad, thin sheet from the lower border of the posterior arch of the atlas to the upper borders of the laminae of the axis.',
           'Màng đội – trục sau là một màng rộng và mỏng, đi từ bờ dưới cung sau đốt đội tới bờ trên hai mảnh cung đốt trục.',
           ['gray-atlas-axis', 'wp-posterior-atlantoaxial-ligament', KHA], ['atlas.posterior_arch', 'axis.lamina']),
        F=('It connects the atlas to the axis posteriorly, in place of the ligamenta flava, which begin below the axis.',
           'Màng nối đốt đội với đốt trục ở phía sau, thay cho dây chằng vàng, vốn chỉ bắt đầu từ đốt trục trở xuống.',
           ['gray-atlas-axis', 'wp-posterior-atlantoaxial-ligament', KHA])),
    'cruciform_longitudinal': dict(
        vi='các bó dọc của dây chằng hình chữ thập', en='longitudinal bands of the cruciate ligament of the atlas', la='fasciculi longitudinales', src=['vn-bachmai-cot-song-co-cao', 'vn-nguyentriphuong-khop-cot-song-co'],
        bones=['occipital_bone', 'axis'],
        A=('Two bands pass upwards and downwards from the middle of the transverse ligament of the atlas: the upper one to the basilar part of the occipital bone, the lower one to the posterior surface of the body of the axis.',
           'Hai bó đi lên và đi xuống từ phần giữa dây chằng ngang đốt đội; bó trên tới phần nền xương chẩm, bó dưới tới mặt sau thân đốt trục.',
           [KHA, 'els-cruciform-longitudinal', 'wp-cruciate-ligament-of-atlas'], ['occipital_bone.basilar_part', 'axis.body']),
        F=('With the transverse ligament they form the cross-shaped cruciate ligament, which holds the dens against the anterior arch of the atlas.',
           'Cùng với dây chằng ngang đốt đội, các bó dọc tạo thành dây chằng hình chữ thập, giữ răng đốt trục áp vào cung trước đốt đội.',
           ['els-cruciform-longitudinal', 'rp-cruciform-ligament'])),
    'zygapophysial_capsules': dict(
        vi='bao khớp của các khớp giữa các mỏm khớp', en='articular capsules of the facet (zygapophysial) joints', src=[VTT], bones=V[1:],
        A=('Each capsule surrounds one facet joint and is attached around the margins of the articular facets on the articular processes of two adjacent vertebrae, from the axis down to the sacrum.',
           'Mỗi bao khớp bọc quanh một khớp giữa các mỏm khớp và bám quanh bờ các diện khớp ở mỏm khớp của hai đốt sống kề nhau, từ đốt trục xuống tới xương cùng.',
           [KHZ, 'rp-facet-joint-capsule', 'gray-vertebral-column'], ['vertebra_t6.superior_articular_process', 'vertebra_t6.inferior_articular_process']),
        F=('The capsules are thin and lax; they hold the articular processes together while allowing them to glide on each other, and are most lax in the cervical region.',
           'Bao khớp mỏng và lỏng, vừa liên kết các mỏm khớp với nhau vừa cho phép các mỏm này trượt lên nhau; ở cổ, bao khớp lỏng nhất.',
           ['rp-facet-joint-capsule', 'gray-vertebral-column', KHZ, 'els-zygapophysial-capsule'])),
})

SOURCES = [
    S('kh-joints-ligaments-vertebral-column', 'Joints and ligaments of the vertebral column (Kenhub)', 'kenhub',
      'https://www.kenhub.com/en/library/anatomy/joints-and-ligaments-of-the-vertebral-column'),
    S('vn-kham-cot-song', 'Khám cột sống, xương chậu (bài 8, tài liệu khám lâm sàng)', 'google docs', 'https://docs.google.com/document/d/1ZuxpLHrq24kMLM8ruC1bPOFbwNdDf_IY', lang='vi', use='names'),
    S('els-intertransverse', 'Intertransverse ligaments, thoracic region (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/intertransverse-ligaments-thoracic-region-left/17423'),
    S(KHA, 'Atlantoaxial joint (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/atlantoaxial-joint'),
    S(KHO, 'Atlanto-occipital joint (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/atlanto-occipital-joint'),
    S(KHZ, 'Zygapophyseal joints (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/zygapophyseal-joints'),
    S('gray-atlas-axis', "Articulation of the atlas with the epistropheus or axis (Gray's Anatomy, 1918, theodora.com)", 'gray',
      'https://www.theodora.com/anatomy/articulation_of_the_atlas_with_the_epistropheus_or_axis.html', licence='public domain'),
    S('gray-vertebral-column-cranium', "Articulations of the vertebral column with the cranium (Gray's Anatomy, 1918, theodora.com)", 'gray',
      'https://www.theodora.com/anatomy/articulations_of_the_vertebral_column_with_the_cranium.html', licence='public domain'),
    S('gray-vertebral-column', "Articulations of the vertebral column (Gray's Anatomy, 1918, theodora.com)", 'gray',
      'https://www.theodora.com/anatomy/articulations_of_the_vertebral_column.html', licence='public domain'),
    S('els-atlanto-occipital-capsule', 'Articular capsule of the atlanto-occipital joint (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/articular-capsule-of-atlantooccipital-joint-left/18379'),
    S('els-lateral-atlanto-occipital', 'Lateral atlanto-occipital ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/lateral-atlantooccipital-ligament-right/20865'),
    S('els-lateral-atlantoaxial-capsule', 'Articular capsule of the lateral atlanto-axial joint (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/articular-capsule-of-lateral-atlantoaxial-joint-left/17086'),
    S('els-cruciform-longitudinal', 'Longitudinal bands of the cruciform ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/longitudinal-bands-of-cruciform-ligament/22678'),
    S('els-zygapophysial-capsule', 'Articular capsule of the zygapophyseal joint, lumbar part (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/joints-of-vertebral-column/articular-capsule-of-zygapophyseal-joint-lumbar-part-right/17029'),
    S('rp-cruciform-ligament', 'Cruciate ligament of the atlas (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/cruciform-ligament'),
    S('rp-facet-joint-capsule', 'Facet joint capsule (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/facet-joint-capsule'),
    S('utmb-lateral-atlanto-occipital', 'The lateral atlantooccipital ligament (Tubbs et al. 2007, abstract)', 'utmb',
      'https://researchexperts.utmb.edu/en/publications/the-lateral-atlantooccipital-ligament/'),
    S('dc-lateral-atlanto-occipital', 'Ligamentum atlantooccipitale laterale (DocCheck Flexikon)', 'doccheck',
      'https://flexikon.doccheck.com/de/Corpus:Lateral_atlantooccipital_ligament', lang='de'),
    S('jns-craniovertebral-junction', 'Anatomy and biomechanics of the craniovertebral junction (Lopez et al., Neurosurgical Focus 2015)', 'jns',
      'https://thejns.org/focus/view/journals/neurosurg-focus/38/4/article-pE2.xml'),
    S('vn-bachmai-cot-song-co-cao', 'Giải phẫu và các tổn thương giải phẫu cột sống cổ cao (Bệnh viện Bạch Mai)', 'bach mai',
      'https://chanthuongvacotsong.bachmai.gov.vn/giai-phau-va-cac-ton-thuong-giai-phau-cot-song-co-cao-ung-dung-trong-phau-thuat/', lang='vi', use='names'),
    S('vn-nguyentriphuong-khop-cot-song-co', 'Các khớp của cột sống cổ (Bệnh viện Nguyễn Tri Phương)', 'nguyen tri phuong',
      'https://bvnguyentriphuong.com.vn/ngoai-than-kinh/cac-khop-cua-cot-song-co', lang='vi', use='names'),
] + wp('Intervertebral disc', 'Anterior longitudinal ligament', 'Posterior longitudinal ligament', 'Ligamenta flava', 'Interspinous ligament',
       'Supraspinous ligament', 'Nuchal ligament', 'Intertransverse ligament', 'Transverse ligament of atlas', 'Alar ligament', 'Anterior atlantoaxial ligament', 'Posterior atlantoaxial ligament', 'Cruciate ligament of atlas',
       'Apical ligament of dens', 'Tectorial membrane of atlanto-axial joint', 'Anterior atlanto-occipital membrane', 'Posterior atlanto-occipital membrane') + [
    S('els-anterior-atlanto-occipital', 'Anterior atlantooccipital membrane (Elsevier Complete Anatomy)', 'elsevier',
      'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/anterior-atlantooccipital-membrane/18214'),
    S('els-posterior-atlanto-occipital', 'Posterior atlantooccipital membrane (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/posterior-atlantooccipital-membrane/17684')]

"""The heart's own vessels: names, groups, facts, relations (part of the chest organs' release, 2026-12-22).

Grouping, headings and Vietnamese names follow the VTT lecture first (Bài giảng Giải phẫu, ĐH Võ Trường Toản, book pages
163 to 166, read as page pictures; names and headings only, no copied text):
  7.2.1.5 Mạch máu và thần kinh của tim
    7.2.1.5.1 Động mạch: động mạch vành phải (nhánh bên: các nhánh tâm nhĩ phải, các nhánh tâm thất phải, nhánh bờ phải,
              nhánh gian thất sau, các nhánh tâm thất trái), động mạch vành trái (nhánh gian thất trước, nhánh mũ)
    7.2.1.5.2 Tĩnh mạch của tim: tĩnh mạch vành lớn, xoang tĩnh mạch vành, các tĩnh mạch tim trước, tĩnh mạch tim giữa, tĩnh
              mạch tim nhỏ; figure 7.10 adds tĩnh mạch sau của tâm thất trái and tĩnh mạch chếch của tâm nhĩ trái
The heading of the arteries, a bare "Động mạch" in VTT, stands here as the Y Hà Nội chapter has it, "động mạch của tim" (the
pair of VTT's own "tĩnh mạch của tim"). Where the two books name a vessel differently VTT's name is the name and Y Hà Nội's is
"còn gọi": tĩnh mạch vành lớn (tĩnh mạch tim lớn), tĩnh mạch tim giữa (tĩnh mạch gian thất sau). VTT writes the
circumflex branch "nhánh mũ" in its figure and "nhánh mũ tim" in its text; Y Hà Nội has "nhánh mũ".
VTT and Y Hà Nội treat the interventricular, circumflex and marginal branches as branches of the two coronary arteries, not as
arteries of their own, and so does TA98: each is a landmark painted on its artery, not a part.
Left out, with the reason: the smallest cardiac veins (tĩnh mạch tim cực nhỏ, VTT 7.2.1.5.2.6) lie inside the heart's wall and
no source has them; the branches to the pulmonary trunk and the atrioventricular node (in neither source model).
English and Latin: Terminologia Anatomica (TA98); it has no term for the right ventricular branches.

The models are made by tools/organs/heart_vessels.py (its header: sources of the courses and of the widths).

Facts, each from two independent sources that agree (ids in content/sources.json):
  V    vtt-bai-giang-giai-phau-2026 (the VTT lecture)      Y   yhn-tim-he-bach-huyet (the Y Hà Nội chapter)
  T    tma-heart-vasculature (TeachMeAnatomy)              K   kh-blood-supply-heart (Kenhub)
  UA, UV, UM, UP   the University of Minnesota's Atlas of Human Cardiac Anatomy: arteries, veins, two veins' own pages
  SP   sp-veins-of-heart (StatPearls)                      TT  ttt-dong-mach-vanh (Trung Tâm Thuốc, in Vietnamese)
  the Wikipedia article of each vessel (wp-...), Radiopaedia, Elsevier Complete Anatomy and GPnotebook for single vessels.
The English sentences follow the English-language sources, the Vietnamese ones V and Y (person, 2026-12-28).
Not said, because the sources differ: the length of the coronary sinus, the share of people whose posterior interventricular
branch comes from the right coronary artery ("most people" is what all of them agree on)."""

MID = 'heart_vessels'
BONE_REGION = 'thorax'
MUSCLE_CARDS = []
TREE_LABEL = {'vi': 'Mạch máu của tim', 'en': 'Vessels of the heart'}
# (the heading and the group are those of the heart's own tree, tools/organs/data.py: the page makes one "Tim" of the two,
# the chambers, valves and pericardium first, then these)
REGION_NODE = ('o_thorax', {'vi': 'Ngực', 'en': 'Thorax'})
WITHIN = ('o_heart', {'vi': 'Tim', 'en': 'Heart'})
AFTER = ('thorax_muscles', 'thorax_ligaments', 'thorax_nerves', 'thorax_heart')
REG_GROUP = 'trunk'
GROUP_HOME = 'o_thorax'
TEXTBOOK = ('VTT 7.2.1.5 Mạch máu và thần kinh của tim (book pages 163 to 166); Y Hà Nội, Tim và hệ bạch huyết; TA98 coronary '
            'arteries and veins of the heart')
TIPS_CHECKED = ['wp-anatomy-mnemonics', 'epomedicine-coronary-arteries']
LICENCE_NOTE = ('Vessels of the heart: Z-Anatomy centre lines, smaller branches after BodyParts3D, (c) The Database Center for Life '
                'Science (CC BY-SA 2.1 Japan), the same body; tubes rebuilt and laid on the heart (tools/organs/heart_vessels.py).')

V, Y, T, K = 'vtt-bai-giang-giai-phau-2026', 'yhn-tim-he-bach-huyet', 'tma-heart-vasculature', 'kh-blood-supply-heart'
TS = 'tma-heart-surfaces'
UA, UV, UP, UM = 'umn-coronary-arteries', 'umn-coronary-veins', 'umn-posterior-vein-left-ventricle', 'umn-posterior-interventricular-vein'
SP, TT = 'sp-veins-of-heart', 'ttt-dong-mach-vanh'
H = 'o_thorax'

# textbook headings: (id, vi, en, Latin or None, members)
GROUPS = [
    ('v_heart_arteries', 'động mạch của tim', 'arteries of the heart', None, ['artery.right_coronary', 'artery.left_coronary']),
    # VTT's order; the two veins it only names in its figure last
    ('v_heart_veins', 'tĩnh mạch của tim', 'veins of the heart', 'venae cordis',
     ['vein.great_cardiac', 'vein.coronary_sinus', 'vein.anterior_cardiac', 'vein.middle_cardiac', 'vein.small_cardiac',
      'vein.posterior_of_left_ventricle', 'vein.oblique_of_left_atrium']),
]
GROUP_FACTS = {
    'v_heart_arteries': ({'vi': 'Tim do hai động mạch vành, phải và trái, cấp máu; cả hai đều tách từ đoạn đầu của động mạch chủ lên.',
                          'en': 'The heart is supplied by two coronary arteries, right and left, both of which arise from the first part of the ascending aorta.'}, [V, Y, T, 'dartmouth-bha-ch23']),
    'v_heart_veins': ({'vi': 'Phần lớn máu tĩnh mạch của tim đổ về xoang tĩnh mạch vành rồi vào tâm nhĩ phải; các tĩnh mạch nhỏ hơn đổ thẳng vào các buồng tim.',
                       'en': "Most of the heart's venous blood drains through the coronary sinus into the right atrium; smaller veins open directly into the chambers."}, [V, Y, T, 'dartmouth-bha-ch23']),
}

# vessel: (vi, [còn gọi], en, [English alternates], Latin TA98 or None, home, draft VI name)
NAMES = {
    'artery.right_coronary': ('động mạch vành phải', [], 'right coronary artery', [], 'arteria coronaria dextra', H, False),
    'artery.left_coronary': ('động mạch vành trái', [], 'left coronary artery', [], 'arteria coronaria sinistra', H, False),
    'vein.great_cardiac': ('tĩnh mạch vành lớn', ['tĩnh mạch tim lớn'], 'great cardiac vein', ['left coronary vein'], 'v. cardiaca magna', H, False),
    'vein.coronary_sinus': ('xoang tĩnh mạch vành', ['xoang vành'], 'coronary sinus', [], 'sinus coronarius', H, False),
    'vein.anterior_cardiac': ('các tĩnh mạch tim trước', [], 'anterior cardiac veins', ['anterior veins of the right ventricle'], 'vv. anteriores ventriculi dextri', H, False),
    'vein.middle_cardiac': ('tĩnh mạch tim giữa', ['tĩnh mạch gian thất sau'], 'middle cardiac vein', ['posterior interventricular vein'], 'v. cardiaca media', H, False),
    'vein.small_cardiac': ('tĩnh mạch tim nhỏ', [], 'small cardiac vein', ['right coronary vein'], 'v. cardiaca parva', H, False),
    'vein.posterior_of_left_ventricle': ('tĩnh mạch sau của tâm thất trái', [], 'posterior vein of the left ventricle', ['posterior cardiac vein'],
                                         'v. ventriculi sinistri posterior', H, False),
    'vein.oblique_of_left_atrium': ('tĩnh mạch chếch của tâm nhĩ trái', [], 'oblique vein of the left atrium', ['vein of Marshall'], 'v. obliqua atrii sinistri', H, False),
}
# the aorta comes with the vessels of the trunk
OUTSIDE = {'artery.ascending_aorta': ('động mạch chủ lên', 'ascending aorta')}

# named branches, by (vessel, piece in WORK/lines.json): (branch id, vi, en, [còn gọi], [English alternates], Latin TA98 or None)
A_R, A_L, GREAT, SMALL = 'artery.right_coronary', 'artery.left_coronary', 'vein.great_cardiac', 'vein.small_cardiac'
BRANCHES = {
    (A_R, 'sinuatrial_nodal'): ('sinuatrial_nodal_branch', 'nhánh nút xoang nhĩ', 'sinuatrial nodal branch', ['động mạch nút xoang'],
                                ['sinoatrial nodal artery'], 'r. nodi sinuatrialis'),
    (A_R, 'right_ventricular'): ('right_ventricular_branches', 'các nhánh tâm thất phải', 'right ventricular branches', [], [], None),
    (A_R, 'marginal'): ('right_marginal_branch', 'nhánh bờ phải', 'right marginal branch', ['động mạch bờ phải'], ['right marginal artery'], 'r. marginalis dexter'),
    (A_R, 'posterior_interventricular'): ('posterior_interventricular_branch', 'nhánh gian thất sau', 'posterior interventricular branch',
                                          ['động mạch gian thất sau'], ['posterior descending artery', 'posterior interventricular artery'],
                                          'r. interventricularis posterior'),
    (A_R, 'septal'): ('septal_branches', 'các nhánh vách của nhánh gian thất sau', 'septal branches of the posterior interventricular branch', [],
                      ['posterior septal branches'], 'rr. interventriculares septales'),
    (A_R, 'left_ventricular'): ('posterolateral_branches', 'các nhánh tâm thất trái', 'right posterolateral branches', [], ['posterior left ventricular branches'],
                                'r. posterolateralis dexter'),
    (A_L, 'anterior_interventricular'): ('anterior_interventricular_branch', 'nhánh gian thất trước', 'anterior interventricular branch',
                                         ['động mạch gian thất trước'], ['left anterior descending artery', 'anterior interventricular artery'],
                                         'r. interventricularis anterior'),
    (A_L, 'lateral'): ('diagonal_branches', 'các nhánh chéo', 'diagonal branches', [], ['lateral branches'], 'r. lateralis'),
    (A_L, 'septal'): ('septal_branches', 'các nhánh vách của nhánh gian thất trước', 'septal branches of the anterior interventricular branch', [],
                      ['anterior septal branches'], 'rr. interventriculares septales'),
    (A_L, 'circumflex'): ('circumflex_branch', 'nhánh mũ', 'circumflex branch', ['nhánh mũ tim'], ['circumflex artery', 'left circumflex artery'], 'r. circumflexus'),
    (A_L, 'left_marginal'): ('left_marginal_branch', 'nhánh bờ trái', 'left marginal branch', ['nhánh bờ tù'], ['left marginal artery', 'obtuse marginal artery'],
                             'r. marginalis sinister'),
    (GREAT, 'anterior_interventricular'): ('anterior_interventricular_vein', 'tĩnh mạch gian thất trước', 'anterior interventricular vein', [], [],
                                           'v. interventricularis anterior'),
    (GREAT, 'left_marginal'): ('left_marginal_vein', 'tĩnh mạch bờ trái', 'left marginal vein', [], [], 'v. marginalis sinistra'),
    (SMALL, 'right_marginal'): ('right_marginal_vein', 'tĩnh mạch bờ phải', 'right marginal vein', [], [], 'v. marginalis dextra'),
}
# the small tributaries that have no name of their own: part of their vein, never the vein's own line
SIDE_PIECES = {'branch'}

SINUS = 'vein.coronary_sinus'
LINKS = [
    (A_R, 'branch_of', 'artery.ascending_aorta'),
    (A_L, 'branch_of', 'artery.ascending_aorta'),
    (SINUS, 'continuation_of', GREAT),
    ('vein.middle_cardiac', 'tributary_of', SINUS),
    (SMALL, 'tributary_of', SINUS),
    ('vein.posterior_of_left_ventricle', 'tributary_of', SINUS),
    ('vein.oblique_of_left_atrium', 'tributary_of', SINUS),
]

ORIGIN = {
    A_R: ('Động mạch vành phải tách từ động mạch chủ lên, ngay trên van bán nguyệt phải của van động mạch chủ, đi ra trước giữa tiểu nhĩ phải và thân động mạch phổi, rồi theo rãnh vành vòng sang phải ra mặt hoành của tim.',
          'The right coronary artery arises from the ascending aorta just above the right semilunar cusp of the aortic valve, passes forwards between the right auricle and the pulmonary trunk, then follows the coronary sulcus to the right and round to the posterior aspect of the heart.',
          [V, Y, 'wp-right-coronary-artery', T]),
    A_L: ('Động mạch vành trái tách từ động mạch chủ lên, ngay trên van bán nguyệt trái của van động mạch chủ, đi giữa thân động mạch phổi và tiểu nhĩ trái, rồi chia thành nhánh gian thất trước và nhánh mũ.',
          'The left coronary artery arises from the ascending aorta just above the left semilunar cusp of the aortic valve, runs between the pulmonary trunk and the left auricle, then divides into the anterior interventricular and the circumflex branches.',
          [V, Y, 'wp-left-coronary-artery', T]),
    GREAT: ('Tĩnh mạch vành lớn bắt đầu ở đỉnh tim, đi lên trong rãnh gian thất trước, rồi theo rãnh vành vòng qua bờ trái ra mặt hoành của tim, tại đây tĩnh mạch giãn rộng thành xoang tĩnh mạch vành.',
            'The great cardiac vein begins at the apex of the heart, ascends in the anterior interventricular sulcus, then follows the coronary sulcus round the left border to the posterior aspect of the heart, where it widens to form the coronary sinus.',
            [V, Y, T, 'wp-great-cardiac-vein']),
    SINUS: ('Xoang tĩnh mạch vành là đoạn cuối giãn rộng của tĩnh mạch vành lớn; xoang nằm trong rãnh vành, ở mặt hoành của tim, và đổ vào tâm nhĩ phải.',
            'The coronary sinus, the largest vein of the heart, is the continuation of the great cardiac vein; it lies in the coronary sulcus on the posterior aspect of the heart and opens into the right atrium.',
            [V, Y, T, 'wp-coronary-sinus']),
    'vein.anterior_cardiac': ('Các tĩnh mạch tim trước là vài tĩnh mạch nhỏ ở mặt trước tâm thất phải; các tĩnh mạch này đổ thẳng vào tâm nhĩ phải, không qua xoang tĩnh mạch vành.',
                              'The anterior cardiac veins are a few small veins on the anterior surface of the right ventricle; they open directly into the right atrium, not through the coronary sinus.',
                              [V, 'wp-anterior-cardiac-veins', SP, 'rp-coronary-veins']),
    'vein.middle_cardiac': ('Tĩnh mạch tim giữa bắt đầu ở đỉnh tim, đi trong rãnh gian thất sau cùng nhánh gian thất sau của động mạch vành phải, rồi đổ vào xoang tĩnh mạch vành.',
                            'The middle cardiac vein begins at the apex of the heart, runs in the posterior interventricular sulcus with the posterior interventricular branch of the right coronary artery, and drains into the coronary sinus.',
                            [Y, T, V, SP]),
    SMALL: ('Tĩnh mạch tim nhỏ đi cùng nhánh bờ phải của động mạch vành phải, vòng ra sau trong rãnh vành, rồi đổ vào đoạn cuối của xoang tĩnh mạch vành.',
            'The small cardiac vein runs with the right marginal branch of the right coronary artery, passes backwards in the coronary sulcus and drains into the terminal part of the coronary sinus.',
            [V, SP, 'wp-small-cardiac-vein', T]),
    'vein.posterior_of_left_ventricle': ('Tĩnh mạch sau của tâm thất trái chạy trên mặt hoành của tâm thất trái, ở bên trái tĩnh mạch tim giữa, rồi đổ vào xoang tĩnh mạch vành.',
                                         'The posterior vein of the left ventricle runs on the diaphragmatic surface of the left ventricle, to the left of the middle cardiac vein, and drains into the coronary sinus.',
                                         [T, 'rp-posterior-vein-left-ventricle', 'wp-posterior-vein-left-ventricle', Y]),
    'vein.oblique_of_left_atrium': ('Tĩnh mạch chếch của tâm nhĩ trái chạy chếch xuống dưới ở mặt sau của tâm nhĩ trái rồi đổ vào đầu trái của xoang tĩnh mạch vành.',
                                    'The oblique vein of the left atrium descends obliquely on the posterior surface of the left atrium and drains into the left end of the coronary sinus.',
                                    ['wp-oblique-vein-left-atrium', 'rp-vein-of-marshall', 'gpn-oblique-vein-left-atrium', Y]),
}

FUNCTION = {
    A_R: ('Động mạch vành phải cấp máu chủ yếu cho nửa phải của tim (tâm nhĩ phải và tâm thất phải) và một phần tâm thất trái.',
          'The right coronary artery mainly supplies the right half of the heart (right atrium and right ventricle) and part of the left ventricle.',
          [V, K, 'wp-right-coronary-artery']),
    A_L: ('Động mạch vành trái cấp máu chủ yếu cho nửa trái của tim: tâm nhĩ trái, phần lớn tâm thất trái và phần lớn vách gian thất.',
          'The left coronary artery mainly supplies the left half of the heart: the left atrium, most of the left ventricle and most of the interventricular septum.',
          [V, K, T]),
    GREAT: ('Tĩnh mạch vành lớn nhận máu từ hai tâm thất và tâm nhĩ trái.', 'The great cardiac vein drains both ventricles and the left atrium.',
            ['wp-great-cardiac-vein', K, SP]),
    SINUS: ('Xoang tĩnh mạch vành nhận phần lớn máu tĩnh mạch của tim.', "The coronary sinus receives most of the heart's venous blood.", [V, Y, T, 'wp-heart']),
    'vein.anterior_cardiac': ('Các tĩnh mạch tim trước nhận máu từ mặt trước của tâm thất phải.', 'The anterior cardiac veins drain the anterior surface of the right ventricle.',
                              ['wp-anterior-cardiac-veins', K, SP]),
    'vein.middle_cardiac': ('Tĩnh mạch tim giữa nhận máu từ thành sau của cả hai tâm thất.', 'The middle cardiac vein drains the posterior walls of both ventricles.',
                            ['rp-middle-cardiac-vein', UM]),
    SMALL: ('Tĩnh mạch tim nhỏ nhận máu từ phần sau của tâm nhĩ phải và tâm thất phải.', 'The small cardiac vein drains the posterior parts of the right atrium and the right ventricle.',
            [K, SP, 'wp-small-cardiac-vein']),
    'vein.posterior_of_left_ventricle': ('Tĩnh mạch sau của tâm thất trái nhận máu từ thành dưới và thành bên của tâm thất trái.',
                                         'The posterior vein of the left ventricle drains the inferior and lateral walls of the left ventricle.',
                                         [SP, UV, 'rp-posterior-vein-left-ventricle', UP]),
    'vein.oblique_of_left_atrium': ('Tĩnh mạch chếch của tâm nhĩ trái nhận máu từ thành của tâm nhĩ trái.',
                                    'The oblique vein of the left atrium drains the wall of the left atrium.',
                                    ['rp-vein-of-marshall', 'gpn-oblique-vein-left-atrium', UV]),
}
SUPPLY = []

# veins whose checked fact says where they begin: from another vein of the model, or free (at the apex: the thin end of that piece)
VEIN_BEGINS = {SINUS: [GREAT]}
VEIN_BEGINS_FREE = {GREAT: 'anterior_interventricular', 'vein.middle_cardiac': 'trunk'}
# a plural vein whose lines each open into the atrium by themselves
EACH_END = {'vein.anterior_cardiac'}

BRANCH_FACTS = {
    (A_R, 'sinuatrial_nodal_branch'): (
        'Nhánh nút xoang nhĩ cấp máu cho nút xoang nhĩ; ở khoảng 60% số người, nhánh này tách từ động mạch vành phải, ở những người còn lại, nhánh này tách từ nhánh mũ.',
        'The sinuatrial nodal branch supplies the sinuatrial node; in about 60% of people it arises from the right coronary artery, and in the others from the circumflex branch.',
        [UA, TT, 'wp-heart']),
    (A_R, 'right_ventricular_branches'): (
        'Các nhánh tâm thất phải chạy ở mặt trước của tâm thất phải về phía đỉnh tim và cấp máu cho thành tâm thất phải.',
        'The right ventricular branches run on the anterior surface of the right ventricle towards the apex and supply the wall of the ventricle.', [K, 'els-ventricular-branches-right-coronary', TT]),
    (A_R, 'right_marginal_branch'): (
        'Nhánh bờ phải chạy dọc bờ phải (bờ dưới) của tim về phía đỉnh tim và cấp máu cho tâm thất phải.',
        'The right marginal branch runs along the right (inferior) border of the heart towards the apex and supplies the right ventricle.', [T, K, 'wp-right-marginal-branch']),
    (A_R, 'posterior_interventricular_branch'): (
        'Nhánh gian thất sau đi trong rãnh gian thất sau về phía đỉnh tim; ở phần lớn số người, nhánh này tách từ động mạch vành phải.',
        'The posterior interventricular branch runs in the posterior interventricular sulcus towards the apex; in most people it arises from the right coronary artery.',
        [V, T, 'wp-posterior-descending-artery']),
    (A_R, 'septal_branches'): (
        'Các nhánh vách của nhánh gian thất sau đi vào vách gian thất và cấp máu cho một phần ba sau của vách.',
        'The septal branches of the posterior interventricular branch enter the interventricular septum and supply its posterior third.', [K, T, 'wp-posterior-descending-artery']),
    (A_R, 'posterolateral_branches'): (
        'Các nhánh tâm thất trái là những nhánh cuối của động mạch vành phải; các nhánh này đi sang trái, vượt quá rãnh gian thất sau, và cấp máu cho thành sau dưới của tâm thất trái.',
        'The right posterolateral branches are the last branches of the right coronary artery; they pass to the left beyond the posterior interventricular sulcus and supply the posteroinferior wall of the left ventricle.',
        [TT, 'rp-posterior-left-ventricular-artery', 'els-right-inferolateral-branch']),
    (A_L, 'anterior_interventricular_branch'): (
        'Nhánh gian thất trước đi trong rãnh gian thất trước tới khuyết đỉnh tim rồi tiếp nối với nhánh gian thất sau.',
        'The anterior interventricular branch runs in the anterior interventricular sulcus to the notch of the cardiac apex, where it anastomoses with the posterior interventricular branch.', [V, Y, T, 'wp-left-anterior-descending-artery']),
    (A_L, 'diagonal_branches'): (
        'Các nhánh chéo tách từ nhánh gian thất trước, chạy chếch trên tâm thất trái và cấp máu cho thành bên của tâm thất trái.',
        'The diagonal branches arise from the anterior interventricular branch, run obliquely over the left ventricle and supply its lateral wall.',
        [TT, 'wp-left-anterior-descending-artery', UA]),
    (A_L, 'septal_branches'): (
        'Các nhánh vách của nhánh gian thất trước đi vào vách gian thất và cấp máu cho hai phần ba trước của vách.',
        'The septal branches of the anterior interventricular branch enter the interventricular septum and supply its anterior two thirds.',
        [K, UA, TT, 'wp-left-anterior-descending-artery']),
    (A_L, 'circumflex_branch'): (
        'Nhánh mũ đi trong rãnh vành, vòng qua bờ trái ra mặt hoành của tim.',
        'The circumflex branch runs in the coronary sulcus round the left border to the posterior aspect of the heart.', [V, Y, T, 'openstax-ap2e-19-1']),
    (A_L, 'left_marginal_branch'): (
        'Nhánh bờ trái tách từ nhánh mũ, chạy dọc bờ trái của tim và cấp máu cho tâm thất trái.',
        'The left marginal branch arises from the circumflex branch, runs along the left border of the heart and supplies the left ventricle.', [T, K, 'wp-left-marginal-artery']),
    (GREAT, 'anterior_interventricular_vein'): (
        'Tĩnh mạch gian thất trước là đoạn đầu của tĩnh mạch vành lớn; tĩnh mạch này đi lên trong rãnh gian thất trước cùng với nhánh gian thất trước của động mạch vành trái.',
        'The anterior interventricular vein is the first part of the great cardiac vein; it ascends in the anterior interventricular sulcus with the anterior interventricular branch of the left coronary artery.',
        [Y, UV, K]),
    (GREAT, 'left_marginal_vein'): (
        'Tĩnh mạch bờ trái đi lên dọc bờ trái của tim và đổ vào tĩnh mạch vành lớn.',
        'The left marginal vein ascends along the left border of the heart and drains into the great cardiac vein.', [Y, K, 'wp-great-cardiac-vein', SP]),
    (SMALL, 'right_marginal_vein'): (
        'Tĩnh mạch bờ phải chạy dọc bờ phải (bờ dưới) của tim và đổ vào tĩnh mạch tim nhỏ.',
        'The right marginal vein runs along the right (inferior) border of the heart and joins the small cardiac vein.', [Y, SP, 'gray-systemic-veins']),
}

# the vessel's own line from 15 mm past the end by which it joins: the stretch in the coronary sulcus, which the origin fact describes
COURSE = [
    (A_R, 'coronary_sulcus', 'đoạn động mạch vành phải trong rãnh vành', 'right coronary artery in the coronary sulcus', ('beyond', 0.015), ['origin']),
    (GREAT, 'coronary_sulcus', 'đoạn tĩnh mạch vành lớn trong rãnh vành', 'great cardiac vein in the coronary sulcus', ('beyond', 0.015), ['origin']),
    (SMALL, 'coronary_sulcus', 'đoạn tĩnh mạch tim nhỏ trong rãnh vành', 'small cardiac vein in the coronary sulcus', ('beyond', 0.015), ['origin']),
]
COURSE_FACTS = {}
CLINICAL = {
    A_R: ('blockage', 'Khi động mạch vành phải bị hẹp hoặc tắc, phần cơ tim do động mạch này cấp máu bị thiếu máu.',
          'When the right coronary artery is narrowed or occluded, the part of the myocardium that it supplies becomes ischaemic.', [V, T, 'openstax-ap2e-19-1']),
    A_L: ('blockage', 'Khi động mạch vành trái bị hẹp hoặc tắc, phần cơ tim do động mạch này cấp máu bị thiếu máu.',
          'When the left coronary artery is narrowed or occluded, the part of the myocardium that it supplies becomes ischaemic.', [V, T, 'openstax-ap2e-19-1']),
}


def _f(eid, what):
    return f'f.{MID}.{eid.replace(".", "_")}.{what}'


# vessel <-> the heart's chambers, sulci and neighbouring vessels, each on the checked fact that says it: (a, type, b, fact id)
RA, LA, RV, LV = 'organ.right_atrium', 'organ.left_atrium', 'organ.right_ventricle', 'organ.left_ventricle'
SULCUS, ANT, POST = 'organ.heart.coronary_sulcus', 'organ.heart.anterior_interventricular_sulcus', 'organ.heart.posterior_interventricular_sulcus'
MID_, P_LV, OB, FRONT = 'vein.middle_cardiac', 'vein.posterior_of_left_ventricle', 'vein.oblique_of_left_atrium', 'vein.anterior_cardiac'
RELATIONS = [
    *[(c, 'supplied_by', a, _f(a, 'function')) for a, cs in ((A_R, (RA, RV, LV)), (A_L, (LA, LV))) for c in cs],
    *[(c, 'drained_by', v, _f(v, 'function')) for v, cs in ((GREAT, (RV, LV, LA)), (FRONT, (RV,)), (MID_, (RV, LV)), (SMALL, (RA, RV)), (P_LV, (LV,)), (OB, (LA,))) for c in cs],
    (SINUS, 'tributary_of', RA, _f(SINUS, 'origin')),
    (FRONT, 'tributary_of', RA, _f(FRONT, 'origin')),
    *[(SULCUS, 'contains', x, _f(x, 'origin')) for x in (A_R, GREAT, SINUS, SMALL)],
    (SULCUS, 'contains', A_L, _f(A_L, 'circumflex_branch')),
    (ANT, 'contains', A_L, _f(A_L, 'anterior_interventricular_branch')),
    (ANT, 'contains', GREAT, _f(GREAT, 'origin')),
    (POST, 'contains', A_R, _f(A_R, 'posterior_interventricular_branch')),
    (POST, 'contains', MID_, _f(MID_, 'origin')),
    (A_R, 'borders', 'organ.right_atrium.auricle', _f(A_R, 'origin')),
    (A_L, 'borders', 'organ.left_atrium.auricle', _f(A_L, 'origin')),
    (GREAT, 'borders', A_L, _f(GREAT, 'anterior_interventricular_vein')),
    (MID_, 'borders', A_R, _f(MID_, 'origin')),
    (SMALL, 'borders', A_R, _f(SMALL, 'origin')),
    (P_LV, 'borders', MID_, _f(P_LV, 'origin')),
]
# relation types that take the heart's chambers and sulci as an end too (content/relation_types.json; what is there stays)
TYPE_ENDS = {'contains': (['organ'], []), 'tributary_of': ([], ['organ'])}

# tools/vessels/landmarks.py: the parts of another layer the vessels lie on (they take the bones' place: what hides a
# landmark, and what its opening side faces away from)
WALL = ('thorax_heart', r'organ\.(right|left)_(atrium|ventricle)$')
FACT_REGIONS = []
LANDMARK_FILES = []


# ---------------------------------------------------------------- memory tips
# Circulating mnemonics as they are read on the page named (the English words are quoted in both views, with their meaning in
# Vietnamese: the person's exception, 2026-12-16), and rules made of the cards' own checked facts.
def _pair(tid, subject, srcs, vi, en, why_vi, why_en, refers):
    en_tip = {'id': tid, 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['en'],
              'origin': {'type': 'circulating-en', 'label': 'Mẹo nhớ quốc tế', 'sources': [{'ref': s} for s in srcs], 'wording_copied': True},
              'text': {'vi': vi, 'en': en}, 'why': {'vi': why_vi, 'en': why_en}, 'refers_to': refers,
              'checked': {'vi_reader': None, 'status': 'checked'}}
    vi_tip = {'id': tid + '.vi', 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['vi'],
              'origin': {'type': 'adapted-vi', 'label': 'Mẹo nhớ', 'adapted_from': tid, 'sources': [{'ref': s} for s in srcs], 'wording_copied': False},
              'text': {'vi': vi}, 'why': {'vi': why_vi}, 'refers_to': refers, 'checked': {'vi_reader': None, 'status': 'checked'}}
    return [en_tip, vi_tip]


def _from_facts(tid, subject, facts, srcs, vi, en, why_vi, why_en, refers):
    return [{'id': tid, 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['vi', 'en'],
             'origin': {'type': 'from-facts', 'label': 'Mẹo nhớ', 'facts': facts, 'sources': [{'ref': s} for s in srcs], 'wording_copied': False},
             'text': {'vi': vi, 'en': en}, 'why': {'vi': why_vi, 'en': why_en}, 'refers_to': refers,
             'checked': {'vi_reader': None, 'status': 'checked'}}]


_TRAP = (['epomedicine-coronary-arteries'],
         '“TRaP Me IN” (giữ nguyên tiếng Anh): các nhánh của động mạch vành phải. Terminal (các nhánh tận), Right atrial (các nhánh tâm nhĩ phải), Posterior interventricular (nhánh gian thất sau), Marginal (nhánh bờ phải), Infundibular (nhánh nón động mạch), Nodal (nhánh nút).',
         'TRaP Me IN: the branches of the right coronary artery. Terminal, Right atrial, Posterior interventricular, Marginal, Infundibular, Nodal.',
         'Các chữ in hoa là chữ đầu của tên các nhánh.', 'The capital letters are the initials of the branches.')
_LATE_PAD = (['epomedicine-coronary-arteries'],
             '“LaTe PAD” (giữ nguyên tiếng Anh): các nhánh của động mạch vành trái. Left atrial (các nhánh tâm nhĩ trái), Terminal (các nhánh tận), Pulmonary conus (nhánh nón động mạch), Anterior interventricular (nhánh gian thất trước), Diagonal (nhánh chéo).',
             'LaTe PAD: the branches of the left coronary artery. Left atrial, Terminal, Pulmonary conus, Anterior interventricular, Diagonal.',
             'Các chữ in hoa là chữ đầu của tên các nhánh.', 'The capital letters are the initials of the branches.')


def tips():
    vein = (
        'Mỗi tĩnh mạch đi cùng một nhánh động mạch: tĩnh mạch vành lớn trong rãnh gian thất trước, tĩnh mạch tim giữa trong rãnh gian thất sau, tĩnh mạch tim nhỏ dọc bờ phải.',
        'Each vein runs with a branch of an artery: the great cardiac vein in the anterior interventricular sulcus, the middle cardiac vein in the posterior interventricular sulcus, and the small cardiac vein along the right border.',
        'Nhớ đường đi của các nhánh gian thất trước, gian thất sau và bờ phải là nhớ luôn được ba tĩnh mạch này.',
        'The courses of the anterior interventricular, posterior interventricular and right marginal branches are also the courses of these three veins.')
    three = [_f(GREAT, 'anterior_interventricular_vein'), _f(MID_, 'origin'), _f(SMALL, 'origin')]
    return {
        A_R: _pair(A_R + '.r1', A_R, *_TRAP, [A_R]),
        A_L: _pair(A_L + '.r1', A_L, *_LATE_PAD, [A_L])
        + _from_facts(A_L + '.r2', A_L, [_f(A_L, 'anterior_interventricular_branch'), _f(A_L, 'circumflex_branch')], [V, Y, T],
                      'Hai nhánh, hai rãnh: nhánh gian thất trước đi xuống trong rãnh gian thất trước, nhánh mũ đi vòng trong rãnh vành.',
                      'Two branches, two grooves: the anterior interventricular branch descends in the anterior interventricular sulcus, and the circumflex branch curves round in the coronary sulcus.',
                      'Tên của mỗi nhánh cho biết đường đi của nhánh đó: “gian thất” nghĩa là giữa hai tâm thất; “mũ”, tiếng Latin “circumflexus”, nghĩa là uốn vòng quanh.',
                      'The name of each branch tells its course: “interventricular” means between the ventricles, and “circumflex” means bent around.', [A_L]),
        **{v: _from_facts(v + '.r1', v, three, [V, Y, T, SP], *vein, [GREAT, MID_, SMALL]) for v in (GREAT, MID_, SMALL)},
        FRONT: _from_facts(FRONT + '.r1', FRONT, [_f(FRONT, 'origin')], [V, 'wp-anterior-cardiac-veins'],
                           'Các tĩnh mạch tim trước “đi tắt”: không vòng ra sau tới xoang tĩnh mạch vành mà đổ thẳng vào tâm nhĩ phải ngay ở phía trước.',
                           'The anterior cardiac veins take a short cut: instead of passing backwards to the coronary sinus, they open directly into the right atrium anteriorly.',
                           'Tâm nhĩ phải nằm ngay cạnh mặt trước của tâm thất phải, nơi các tĩnh mạch này nhận máu.',
                           'The right atrium lies immediately beside the anterior surface of the right ventricle, which these veins drain.', [FRONT, SINUS]),
    }


SOURCES = [
    {'id': T, 'title': 'The Coronary Circulation (TeachMeAnatomy)', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/thorax/organs/heart/heart-vasculature/'},
    {'id': K, 'title': 'Blood supply of the heart (Kenhub)', 'publisher': 'kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/blood-supply-of-the-heart'},
    {'id': UA, 'title': 'Coronary system tutorial: coronary arterial anatomy (Atlas of Human Cardiac Anatomy, University of Minnesota)', 'publisher': 'University of Minnesota',
     'url': 'https://www.vhlab.umn.edu/atlas/coronary-system-tutorial/coronary-arterial-anatomy.shtml'},
    {'id': UV, 'title': 'Coronary system tutorial: coronary venous anatomy (Atlas of Human Cardiac Anatomy, University of Minnesota)', 'publisher': 'University of Minnesota',
     'url': 'https://www.vhlab.umn.edu/atlas/coronary-system-tutorial/coronary-venous-anatomy.shtml'},
    {'id': UM, 'title': 'Posterior interventricular vein (Atlas of Human Cardiac Anatomy, University of Minnesota)', 'publisher': 'University of Minnesota',
     'url': 'https://www.vhlab.umn.edu/atlas/cardiac-veins/posterior-interventricular-vein/index.shtml'},
    {'id': UP, 'title': 'Posterior vein of the left ventricle (Atlas of Human Cardiac Anatomy, University of Minnesota)', 'publisher': 'University of Minnesota',
     'url': 'https://www.vhlab.umn.edu/atlas/cardiac-veins/posterior-vein-of-the-left-ventricle/index.shtml'},
    {'id': SP, 'title': 'The veins of the heart (StatPearls, article 18910)', 'publisher': 'statpearls', 'url': 'https://www.statpearls.com/point-of-care/18910'},
    {'id': TT, 'title': 'Giải phẫu và sinh lý động mạch vành ứng dụng trong can thiệp (Trung Tâm Thuốc)', 'publisher': 'trungtamthuoc',
     'url': 'https://trungtamthuoc.com/bai-viet/giai-phau-va-sinh-ly-dong-mach-vanh-ung-dung-trong-can-thiep', 'lang': 'vi'},
    {'id': 'rp-coronary-veins', 'title': 'Coronary veins (Radiopaedia)', 'publisher': 'radiopaedia', 'url': 'https://radiopaedia.org/articles/coronary-veins'},
    {'id': 'rp-middle-cardiac-vein', 'title': 'Middle cardiac vein (Radiopaedia)', 'publisher': 'radiopaedia', 'url': 'https://radiopaedia.org/articles/54183'},
    {'id': 'rp-posterior-vein-left-ventricle', 'title': 'Posterior vein of the left ventricle (Radiopaedia)', 'publisher': 'radiopaedia', 'url': 'https://radiopaedia.org/articles/54271'},
    {'id': 'rp-vein-of-marshall', 'title': 'Vein of Marshall (Radiopaedia)', 'publisher': 'radiopaedia', 'url': 'https://radiopaedia.org/articles/54196'},
    {'id': 'rp-posterior-left-ventricular-artery', 'title': 'Posterior left ventricular artery (Radiopaedia)', 'publisher': 'radiopaedia',
     'url': 'https://radiopaedia.org/articles/left-posterolateral-branch?lang=us'},
    {'id': 'els-ventricular-branches-right-coronary', 'title': 'Ventricular branches of right coronary artery (Elsevier Complete Anatomy)', 'publisher': 'elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/arteries/ventricular-branches-of-right-coronary-artery/17065'},
    {'id': 'els-right-inferolateral-branch', 'title': 'Right inferolateral branch of right coronary artery (Elsevier Complete Anatomy)', 'publisher': 'elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/arteries/right-inferolateral-branch-of-right-coronary-artery/22555'},
    {'id': 'gpn-oblique-vein-left-atrium', 'title': 'Oblique vein of left atrium (anatomy) (GPnotebook)', 'publisher': 'gpnotebook',
     'url': 'https://gpnotebook.com/en-IE/pages/cardiovascular-medicine/oblique-vein-of-left-atrium-anatomy'},
    {'id': 'epomedicine-coronary-arteries', 'title': 'Coronary arteries: mnemonic (Epomedicine)', 'publisher': 'epomedicine',
     'url': 'https://epomedicine.com/medical-students/coronary-arteries-mnemonic'},
    # English-language books for the English view (person, 2026-12-28; see tools/organs/english.py)
    {'id': 'gray-systemic-veins', 'title': "The systemic veins: veins of the heart (Gray's Anatomy, 1918, theodora.com)", 'publisher': 'gray', 'url': 'https://theodora.com/anatomy/the_systemic_veins.html'},
    {'id': 'dartmouth-bha-ch23', 'title': "Basic Human Anatomy (O'Rahilly et al.), Chapter 23: The pericardium and heart", 'publisher': 'dartmouth', 'url': 'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_4/chapter_23.html'},
    {'id': 'openstax-ap2e-19-1', 'title': 'Anatomy and Physiology 2e, 19.1 Heart anatomy (OpenStax)', 'publisher': 'openstax', 'url': 'https://openstax.org/books/anatomy-and-physiology-2e/pages/19-1-heart-anatomy'},
]
# the Wikipedia article of each vessel: id -> page title
WP = {
    'wp-right-coronary-artery': 'Right coronary artery', 'wp-left-coronary-artery': 'Left coronary artery',
    'wp-left-anterior-descending-artery': 'Left anterior descending artery', 'wp-posterior-descending-artery': 'Posterior descending artery',
    'wp-right-marginal-branch': 'Right marginal branch of right coronary artery', 'wp-left-marginal-artery': 'Left marginal artery',
    'wp-great-cardiac-vein': 'Great cardiac vein', 'wp-small-cardiac-vein': 'Small cardiac vein', 'wp-anterior-cardiac-veins': 'Anterior cardiac veins',
    'wp-posterior-vein-left-ventricle': 'Posterior vein of the left ventricle', 'wp-oblique-vein-left-atrium': 'Oblique vein of the left atrium',
    'wp-coronary-sinus': 'Coronary sinus', 'wp-heart': 'Heart',
}
SOURCES += [{'id': k, 'title': v + ' (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/' + v.replace(' ', '_')} for k, v in WP.items()]

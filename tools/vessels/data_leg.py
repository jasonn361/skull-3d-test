"""Leg vessels: names, groups, facts, relations (phase H, vessels step 1, 2026-12-21).

Grouping, headings and Vietnamese names follow the VTT lecture first (Bài giảng Giải phẫu, ĐH Võ Trường Toản, book pages
173 to 176, read as page pictures; names and headings only, no copied text):
  7.2.4 Mạch máu chi dưới
    7.2.4.1 Động mạch chi dưới: Động mạch đùi, Động mạch khoeo, Động mạch chày trước, Động mạch mu chân, Động mạch chày
            sau, Động mạch gan chân trong, Động mạch gan chân ngoài (each section: the artery, then its "nhánh bên")
    Tĩnh mạch chi dưới: các tĩnh mạch sâu ("chạy kèm theo các động mạch cùng tên"), tĩnh mạch hiển bé, tĩnh mạch hiển lớn
A sub-group carries VTT's section title as it stands, so it has the same name as the artery inside it (the
coordinator's call, 2026-12-22: no words added to a textbook title). A section that holds its artery alone (động mạch
gan chân trong) is that artery's row, with no group around it.
The Y Hà Nội chapter "Mạch máu chi trên và mạch máu chi dưới" (testyhoc.vn) fills in where VTT is silent: the gluteal
and obturator arteries (its 2.1.7 to 2.1.9, listed after VTT's seven sections), the branches of the deep femoral
artery, of the dorsalis pedis artery and of the plantar arteries, and the heading "các tĩnh mạch nông" for the
superficial veins (VTT lists the two saphenous veins without a heading for the set). Where the two books name a
vessel differently VTT's name is the name and Y Hà Nội's is "còn gọi": động mạch bụng chân (các động mạch cơ bụng
chân), nhánh gan chân sâu (động mạch gan chân sâu), cung mạch gan chân sâu (cung gan chân sâu), tĩnh mạch thẹn ngoài
nông (các tĩnh mạch thẹn ngoài), vòng gân cơ khép (vòng gân cơ khép; in sentences).
Three superficial foot veins have no Vietnamese book name yet and carry a pattern name marked draft (the person's
choice for the ligaments, 2026-12-21).
English and Latin: Terminologia Anatomica (TA98); TA98 has no term for the medial and lateral plantar veins.

Facts, each from two independent sources that agree (ids in content/sources.json):
  V    vtt-bai-giang-giai-phau-2026 (the VTT lecture)      Y   tyh-mach-mau-chi (the Y Hà Nội chapter)
  TA   tma-lower-limb-arteries   TV  tma-lower-limb-veins   O   openstax-ap2e-circulatory-pathways (20.5)
  U    uams-arteries-lower-limb, uams-veins-lower-limb
  the Wikipedia article of each vessel (wp-...), Radiopaedia (venous drainage of the foot), Elsevier Complete Anatomy
  and IMAIOS e-Anatomy pages for the small veins, the digital arteries and the small branches at the ankle.
Vessels the textbooks name that Z-Anatomy has no curve for are drawn by tools/vessels/built.py (the course each
follows, with its two sources, is given there): động mạch mũ chậu nông and its vein, động mạch gối giữa, động mạch
quặt ngược chày sau, the two động mạch mắt cá trước, động mạch cổ chân trong, nhánh mũ mác; the perforating arteries
and veins are redrawn behind the femur. Left out, with the reason: the nutrient arteries of the femur, tibia and
fibula (Y Hà Nội only; they enter the bone, and the bone's own cut view shows the nutrient artery), tĩnh mạch hiển
phụ (Y Hà Nội only; present in about half of people and the sources differ on its course), the obturator vein (in
neither book).
"""

MID = 'lower_limb_vessels'
BONE_REGION = 'lower_limb'
MUSCLE_CARDS = ['content/lower_limb_muscles/cards.json']
MUSCLE_FACTS = ['content/lower_limb_muscles/facts.json']
MUSCLE_REGION = 'lower_limb_muscles'      # (tools/vessels/landmarks.py: the muscle that covers a vessel)
TREE_LABEL = {'vi': 'Mạch máu chi dưới', 'en': 'Vessels of the lower limb'}
REGION_NODE = ('v_lower_limb', {'vi': 'Chi dưới', 'en': 'Lower limb'})
AFTER = ('lower_limb_muscles', 'lower_limb_ligaments', 'lower_limb_nerves')
GROUP_HOME = 'thigh'
TEXTBOOK = ('VTT 7.2.4 Mạch máu chi dưới (book pages 173 to 176); Y Hà Nội, Mạch máu chi trên và mạch máu chi dưới, '
            '2 Mạch máu chi dưới; TA98 arteries and veins of the lower limb')
TIPS_CHECKED = ['wp-anatomy-mnemonics', 'tma-lower-limb-arteries', 'tma-lower-limb-veins']
LICENCE_NOTE = 'Vessels: Z-Anatomy centre lines and radii, tubes rebuilt (tools/vessels).'

Y, TA, TV, O = 'tyh-mach-mau-chi', 'tma-lower-limb-arteries', 'tma-lower-limb-veins', 'openstax-ap2e-circulatory-pathways'
UA, UV = 'uams-arteries-lower-limb', 'uams-veins-lower-limb'
V = 'vtt-bai-giang-giai-phau-2026'
RP = 'rp-venous-drainage-foot'

# textbook headings: (id, vi, en, Latin or None, members: group ids or vessel ids)
GROUPS = [
    ('v_ll_arteries', 'động mạch chi dưới', 'arteries of the lower limb', 'arteriae membri inferioris',
     ['v_ll_femoral', 'v_ll_popliteal', 'v_ll_anterior_tibial', 'v_ll_dorsalis_pedis', 'v_ll_posterior_tibial',
      # VTT 7.2.4.1.6: a section with the artery alone, so the artery's own row stands for it (the tree's rule for a
      # group of one part)
      'artery.medial_plantar', 'v_ll_lateral_plantar',
      # Y Hà Nội 2.1.7 to 2.1.9 (VTT does not teach them with the limb)
      'artery.superior_gluteal', 'artery.inferior_gluteal', 'artery.obturator']),
    # VTT 7.2.4.1.1; nhánh bên in VTT's order, the deep femoral artery's own branches (Y Hà Nội) after it
    ('v_ll_femoral', 'động mạch đùi', 'femoral artery', None,
     ['artery.femoral', 'artery.superficial_epigastric', 'artery.superficial_circumflex_iliac', 'artery.superficial_external_pudendal',
      'artery.deep_external_pudendal', 'artery.deep_femoral', 'artery.lateral_circumflex_femoral', 'artery.medial_circumflex_femoral',
      'artery.perforating', 'artery.descending_genicular']),
    # VTT 7.2.4.1.2: gối trên trong, gối trên ngoài, gối giữa, gối dưới trong, gối dưới ngoài, bụng chân
    ('v_ll_popliteal', 'động mạch khoeo', 'popliteal artery', None,
     ['artery.popliteal', 'artery.superior_medial_genicular', 'artery.superior_lateral_genicular', 'artery.middle_genicular',
      'artery.inferior_medial_genicular', 'artery.inferior_lateral_genicular', 'artery.sural', 'artery.genicular_anastomosis']),
    # VTT 7.2.4.1.3: quặt ngược chày trước, chày sau; mắt cá trước ngoài, trước trong
    ('v_ll_anterior_tibial', 'động mạch chày trước', 'anterior tibial artery', None,
     ['artery.anterior_tibial', 'artery.anterior_tibial_recurrent', 'artery.posterior_tibial_recurrent',
      'artery.anterior_lateral_malleolar', 'artery.anterior_medial_malleolar']),
    # VTT 7.2.4.1.4 (its branches on the back of the foot: Y Hà Nội; it ends as the nhánh gan chân sâu)
    ('v_ll_dorsalis_pedis', 'động mạch mu chân', 'dorsalis pedis artery', None,
     ['artery.dorsalis_pedis', 'artery.lateral_tarsal', 'artery.medial_tarsal', 'artery.arcuate', 'artery.dorsal_metatarsal',
      'artery.dorsal_digital_foot', 'artery.deep_plantar']),
    # VTT 7.2.4.1.5
    ('v_ll_posterior_tibial', 'động mạch chày sau', 'posterior tibial artery', None,
     ['artery.posterior_tibial', 'artery.fibular']),
    # VTT 7.2.4.1.7 (the arch and what leaves it: Y Hà Nội)
    ('v_ll_lateral_plantar', 'động mạch gan chân ngoài', 'lateral plantar artery', None,
     ['artery.lateral_plantar', 'artery.deep_plantar_arch', 'artery.plantar_metatarsal', 'artery.common_plantar_digital',
      'artery.proper_plantar_digital']),
    # VTT "Tĩnh mạch chi dưới"
    ('v_ll_veins', 'tĩnh mạch chi dưới', 'veins of the lower limb', 'venae membri inferioris', ['v_ll_deep_veins', 'v_ll_superficial_veins']),
    ('v_ll_deep_veins', 'các tĩnh mạch sâu', 'deep veins', 'venae profundae membri inferioris',
     ['vein.femoral', 'vein.deep_femoral', 'vein.lateral_circumflex_femoral', 'vein.medial_circumflex_femoral', 'vein.perforating',
      'vein.popliteal', 'vein.genicular', 'vein.anterior_tibial', 'vein.posterior_tibial', 'vein.fibular', 'vein.medial_plantar',
      'vein.lateral_plantar', 'vein.plantar_venous_arch', 'vein.plantar_metatarsal', 'vein.plantar_digital', 'vein.superior_gluteal',
      'vein.inferior_gluteal']),
    # heading from Y Hà Nội 2.2.2; VTT's order first (hiển bé, hiển lớn and what it receives), then the foot
    ('v_ll_superficial_veins', 'các tĩnh mạch nông', 'superficial veins', 'venae superficiales membri inferioris',
     ['vein.small_saphenous', 'vein.great_saphenous', 'vein.superficial_circumflex_iliac', 'vein.external_pudendal',
      'vein.superficial_epigastric', 'vein.dorsal_venous_arch_foot', 'vein.dorsal_metatarsal', 'vein.dorsal_digital_foot',
      'vein.intercapitular_foot']),
]
# the group cards: what the textbook says under the heading (two sources)
GROUP_FACTS = {
    'v_ll_arteries': ({'vi': 'Các động mạch cấp máu cho chi dưới xuất phát từ động mạch chậu ngoài và động mạch chậu trong.',
                       'en': 'The arteries that supply the lower limb arise from the external and internal iliac arteries.'}, [Y, TA]),
    'v_ll_femoral': ({'vi': 'Động mạch đùi tách ra động mạch thượng vị nông, động mạch mũ chậu nông, động mạch thẹn ngoài nông, động mạch thẹn ngoài sâu, động mạch đùi sâu và động mạch gối xuống.',
                      'en': 'The femoral artery gives off the superficial epigastric, superficial circumflex iliac, superficial external pudendal and deep external pudendal arteries, the deep artery of thigh and the descending genicular artery.'}, [V, Y, UA]),
    'v_ll_popliteal': ({'vi': 'Động mạch khoeo tách ra năm động mạch gối rồi tận cùng bằng cách chia thành động mạch chày trước và động mạch chày sau.',
                        'en': 'The popliteal artery gives off five genicular arteries and ends by dividing into the anterior and posterior tibial arteries.'}, [V, Y, UA]),
    'v_ll_anterior_tibial': ({'vi': 'Động mạch chày trước tách ra các động mạch quặt ngược chày trước và sau, các động mạch mắt cá trước ngoài và trước trong, rồi liên tiếp với động mạch mu chân.',
                              'en': 'The anterior tibial artery gives off the anterior and posterior tibial recurrent arteries and the anterior lateral and medial malleolar arteries, and continues as the dorsalis pedis artery.'}, [V, Y, UA]),
    'v_ll_dorsalis_pedis': ({'vi': 'Động mạch mu chân tách ra các động mạch cổ chân ngoài và trong, động mạch cung, động mạch mu đốt bàn chân thứ nhất và nhánh gan chân sâu.',
                             'en': 'The dorsalis pedis artery gives off the lateral and medial tarsal arteries, the arcuate artery, the first dorsal metatarsal artery and the deep plantar artery.'}, [Y, UA]),
    'v_ll_posterior_tibial': ({'vi': 'Động mạch chày sau tách ra động mạch mác rồi tận cùng ở sau mắt cá trong bằng cách chia thành động mạch gan chân trong và động mạch gan chân ngoài.',
                               'en': 'The posterior tibial artery gives off the fibular artery and ends behind the medial malleolus by dividing into the medial and lateral plantar arteries.'}, [V, Y, UA]),
    'v_ll_lateral_plantar': ({'vi': 'Động mạch gan chân ngoài là nhánh tận của động mạch chày sau; động mạch này nối với nhánh gan chân sâu của động mạch mu chân tạo nên cung mạch gan chân sâu.',
                              'en': 'The lateral plantar artery is a terminal branch of the posterior tibial artery; it unites with the deep plantar artery, a branch of the dorsalis pedis artery, to form the deep plantar arch.'}, [V, Y, TA]),
    'v_ll_veins': ({'vi': 'Các tĩnh mạch chi dưới gồm các tĩnh mạch sâu và các tĩnh mạch nông.',
                    'en': 'The veins of the lower limb comprise the deep veins and the superficial veins.'}, [Y, TV]),
    'v_ll_deep_veins': ({'vi': 'Các tĩnh mạch sâu đi kèm động mạch và mang cùng tên với động mạch.',
                         'en': 'The deep veins accompany the arteries and share their names.'}, [V, Y, TV]),
    'v_ll_superficial_veins': ({'vi': 'Các tĩnh mạch nông chi dưới chạy trong mô dưới da; hai tĩnh mạch nông lớn là tĩnh mạch hiển lớn và tĩnh mạch hiển bé.',
                                'en': 'The superficial veins of the lower limb run in the subcutaneous tissue; the two large ones are the great and the small saphenous veins.'}, [Y, TV]),
}

# vessel: (vi, [còn gọi], en, [English alternates], Latin TA98 or None, home, draft VI name)
NAMES = {
    'artery.femoral': ('động mạch đùi', [], 'femoral artery', [], 'arteria femoralis', 'thigh', False),
    'artery.superficial_epigastric': ('động mạch thượng vị nông', [], 'superficial epigastric artery', [], 'a. epigastrica superficialis', 'hip', False),
    'artery.superficial_circumflex_iliac': ('động mạch mũ chậu nông', [], 'superficial circumflex iliac artery', [], 'a. circumflexa ilium superficialis', 'hip', False),
    'artery.superficial_external_pudendal': ('động mạch thẹn ngoài nông', [], 'superficial external pudendal artery', [], 'a. pudenda externa superficialis', 'hip', False),
    'artery.deep_external_pudendal': ('động mạch thẹn ngoài sâu', [], 'deep external pudendal artery', [], 'a. pudenda externa profunda', 'hip', False),
    'artery.deep_femoral': ('động mạch đùi sâu', [], 'deep artery of thigh', ['deep femoral artery', 'profunda femoris artery'], 'arteria profunda femoris', 'thigh', False),
    'artery.lateral_circumflex_femoral': ('động mạch mũ đùi ngoài', [], 'lateral circumflex femoral artery', [], 'a. circumflexa lateralis femoris', 'thigh', False),
    'artery.medial_circumflex_femoral': ('động mạch mũ đùi trong', [], 'medial circumflex femoral artery', [], 'a. circumflexa medialis femoris', 'thigh', False),
    'artery.perforating': ('các động mạch xuyên', [], 'perforating arteries', [], 'aa. perforantes', 'thigh', False),
    'artery.descending_genicular': ('động mạch gối xuống', [], 'descending genicular artery', [], 'a. descendens genus', 'thigh', False),
    'artery.popliteal': ('động mạch khoeo', [], 'popliteal artery', [], 'arteria poplitea', 'knee', False),
    'artery.superior_medial_genicular': ('động mạch gối trên trong', [], 'superior medial genicular artery', [], 'a. superior medialis genus', 'knee', False),
    'artery.superior_lateral_genicular': ('động mạch gối trên ngoài', [], 'superior lateral genicular artery', [], 'a. superior lateralis genus', 'knee', False),
    'artery.sural': ('động mạch bụng chân', ['các động mạch cơ bụng chân'], 'sural arteries', [], 'aa. surales', 'knee', False),
    'artery.middle_genicular': ('động mạch gối giữa', [], 'middle genicular artery', [], 'a. media genus', 'knee', False),
    'artery.inferior_medial_genicular': ('động mạch gối dưới trong', [], 'inferior medial genicular artery', [], 'a. inferior medialis genus', 'knee', False),
    'artery.inferior_lateral_genicular': ('động mạch gối dưới ngoài', [], 'inferior lateral genicular artery', [], 'a. inferior lateralis genus', 'knee', False),
    'artery.genicular_anastomosis': ('mạng mạch khớp gối', [], 'genicular anastomosis', [], 'rete articulare genus', 'knee', False),
    'artery.anterior_tibial': ('động mạch chày trước', [], 'anterior tibial artery', [], 'arteria tibialis anterior', 'leg', False),
    'artery.anterior_tibial_recurrent': ('động mạch quặt ngược chày trước', [], 'anterior tibial recurrent artery', [], 'a. recurrens tibialis anterior', 'knee', False),
    'artery.posterior_tibial_recurrent': ('động mạch quặt ngược chày sau', [], 'posterior tibial recurrent artery', [], 'a. recurrens tibialis posterior', 'knee', False),
    'artery.anterior_lateral_malleolar': ('động mạch mắt cá trước ngoài', [], 'anterior lateral malleolar artery', [], 'a. malleolaris anterior lateralis', 'foot', False),
    'artery.anterior_medial_malleolar': ('động mạch mắt cá trước trong', [], 'anterior medial malleolar artery', [], 'a. malleolaris anterior medialis', 'foot', False),
    'artery.dorsalis_pedis': ('động mạch mu chân', [], 'dorsalis pedis artery', ['dorsal artery of foot'], 'arteria dorsalis pedis', 'foot', False),
    'artery.lateral_tarsal': ('động mạch cổ chân ngoài', [], 'lateral tarsal artery', [], 'a. tarsalis lateralis', 'foot', False),
    # (Y Hà Nội names it in the singular; two are drawn)
    'artery.medial_tarsal': ('động mạch cổ chân trong', [], 'medial tarsal arteries', [], 'aa. tarsales mediales', 'foot', False),
    'artery.arcuate': ('động mạch cung', [], 'arcuate artery', [], 'a. arcuata', 'foot', False),
    'artery.dorsal_metatarsal': ('các động mạch mu đốt bàn chân', [], 'dorsal metatarsal arteries', [], 'aa. metatarsales dorsales', 'foot', False),
    'artery.dorsal_digital_foot': ('các động mạch mu ngón chân', [], 'dorsal digital arteries of foot', [], 'aa. digitales dorsales', 'foot', False),
    'artery.deep_plantar': ('nhánh gan chân sâu', ['động mạch gan chân sâu'], 'deep plantar artery', [], 'a. plantaris profunda', 'foot', False),
    'artery.posterior_tibial': ('động mạch chày sau', [], 'posterior tibial artery', [], 'arteria tibialis posterior', 'leg', False),
    'artery.fibular': ('động mạch mác', [], 'fibular artery', ['peroneal artery'], 'arteria fibularis', 'leg', False),
    'artery.medial_plantar': ('động mạch gan chân trong', [], 'medial plantar artery', [], 'arteria plantaris medialis', 'foot', False),
    'artery.lateral_plantar': ('động mạch gan chân ngoài', [], 'lateral plantar artery', [], 'arteria plantaris lateralis', 'foot', False),
    'artery.deep_plantar_arch': ('cung mạch gan chân sâu', ['cung gan chân sâu'], 'deep plantar arch', ['plantar arch'], 'arcus plantaris profundus', 'foot', False),
    'artery.plantar_metatarsal': ('các động mạch gan đốt bàn chân', [], 'plantar metatarsal arteries', [], 'aa. metatarsales plantares', 'foot', False),
    'artery.common_plantar_digital': ('các động mạch gan ngón chân chung', [], 'common plantar digital arteries', [], 'aa. digitales plantares communes', 'foot', False),
    'artery.proper_plantar_digital': ('các động mạch gan ngón chân riêng', [], 'proper plantar digital arteries', [], 'aa. digitales plantares propriae', 'foot', False),
    'artery.superior_gluteal': ('động mạch mông trên', [], 'superior gluteal artery', [], 'a. glutea superior', 'hip', False),
    'artery.inferior_gluteal': ('động mạch mông dưới', [], 'inferior gluteal artery', [], 'a. glutea inferior', 'hip', False),
    'artery.obturator': ('động mạch bịt', [], 'obturator artery', [], 'a. obturatoria', 'hip', False),
    'vein.femoral': ('tĩnh mạch đùi', [], 'femoral vein', [], 'v. femoralis', 'thigh', False),
    'vein.deep_femoral': ('tĩnh mạch đùi sâu', [], 'deep vein of thigh', ['deep femoral vein', 'profunda femoris vein'], 'v. profunda femoris', 'thigh', False),
    'vein.lateral_circumflex_femoral': ('các tĩnh mạch mũ đùi ngoài', [], 'lateral circumflex femoral veins', [], 'vv. circumflexae femoris laterales', 'thigh', False),
    'vein.medial_circumflex_femoral': ('các tĩnh mạch mũ đùi trong', [], 'medial circumflex femoral veins', [], 'vv. circumflexae femoris mediales', 'thigh', False),
    'vein.perforating': ('các tĩnh mạch xuyên', [], 'perforating veins', [], 'vv. perforantes', 'thigh', False),
    'vein.popliteal': ('tĩnh mạch khoeo', [], 'popliteal vein', [], 'v. poplitea', 'knee', False),
    'vein.genicular': ('các tĩnh mạch gối', [], 'genicular veins', [], 'vv. geniculares', 'knee', False),
    'vein.anterior_tibial': ('các tĩnh mạch chày trước', [], 'anterior tibial veins', [], 'vv. tibiales anteriores', 'leg', False),
    'vein.posterior_tibial': ('các tĩnh mạch chày sau', [], 'posterior tibial veins', [], 'vv. tibiales posteriores', 'leg', False),
    'vein.fibular': ('các tĩnh mạch mác', [], 'fibular veins', ['peroneal veins'], 'vv. fibulares', 'leg', False),
    'vein.medial_plantar': ('các tĩnh mạch gan chân trong', [], 'medial plantar veins', [], None, 'foot', False),
    'vein.lateral_plantar': ('các tĩnh mạch gan chân ngoài', [], 'lateral plantar veins', [], None, 'foot', False),
    'vein.plantar_venous_arch': ('cung tĩnh mạch gan chân', [], 'plantar venous arch', ['deep plantar venous arch'], 'arcus venosus plantaris', 'foot', False),
    'vein.plantar_metatarsal': ('các tĩnh mạch gan đốt bàn chân', [], 'plantar metatarsal veins', [], 'vv. metatarsales plantares', 'foot', False),
    'vein.plantar_digital': ('các tĩnh mạch gan ngón chân', [], 'plantar digital veins', [], 'vv. digitales plantares', 'foot', False),
    'vein.superior_gluteal': ('các tĩnh mạch mông trên', [], 'superior gluteal veins', [], 'vv. gluteae superiores', 'hip', False),
    'vein.inferior_gluteal': ('các tĩnh mạch mông dưới', [], 'inferior gluteal veins', [], 'vv. gluteae inferiores', 'hip', False),
    'vein.dorsal_venous_arch_foot': ('cung tĩnh mạch mu chân', [], 'dorsal venous arch of foot', [], 'arcus venosus dorsalis pedis', 'foot', False),
    'vein.dorsal_metatarsal': ('các tĩnh mạch mu đốt bàn chân', [], 'dorsal metatarsal veins', [], 'vv. metatarsales dorsales', 'foot', True),
    'vein.dorsal_digital_foot': ('các tĩnh mạch mu ngón chân', [], 'dorsal digital veins of foot', [], 'vv. digitales dorsales pedis', 'foot', True),
    'vein.intercapitular_foot': ('các tĩnh mạch gian chỏm', [], 'intercapitular veins of foot', [], 'vv. intercapitulares', 'foot', True),
    'vein.great_saphenous': ('tĩnh mạch hiển lớn', ['tĩnh mạch hiển dài'], 'great saphenous vein', ['long saphenous vein'], 'v. saphena magna', 'leg', False),
    'vein.superficial_circumflex_iliac': ('tĩnh mạch mũ chậu nông', [], 'superficial circumflex iliac vein', [], 'v. circumflexa ilium superficialis', 'hip', False),
    # (Z-Anatomy's "External pudendal veins" run with the superficial external pudendal artery into the great saphenous
    #  vein: VTT's tĩnh mạch thẹn ngoài nông)
    'vein.external_pudendal': ('tĩnh mạch thẹn ngoài nông', ['các tĩnh mạch thẹn ngoài'], 'external pudendal veins', ['superficial external pudendal vein'], 'vv. pudendae externae', 'hip', False),
    'vein.superficial_epigastric': ('tĩnh mạch thượng vị nông', [], 'superficial epigastric vein', [], 'v. epigastrica superficialis', 'hip', False),
    'vein.small_saphenous': ('tĩnh mạch hiển bé', ['tĩnh mạch hiển nhỏ'], 'small saphenous vein', ['short saphenous vein'], 'v. saphena parva', 'leg', False),
}

# vessels named in relations that are not parts of this region (they come with the trunk): (vi, en, layer status)
OUTSIDE = {
    'artery.external_iliac': ('động mạch chậu ngoài', 'external iliac artery'),
    'artery.internal_iliac': ('động mạch chậu trong', 'internal iliac artery'),
    'vein.external_iliac': ('tĩnh mạch chậu ngoài', 'external iliac vein'),
    'vein.internal_iliac': ('tĩnh mạch chậu trong', 'internal iliac vein'),
}

# branches kept inside a vessel's part, shown as its landmarks: Z-Anatomy object -> (id, vi, en)
BRANCHES = {
    'Descending branch of lateral circumflex femoral artery': ('descending_branch', 'nhánh xuống động mạch mũ đùi ngoài', 'descending branch of the lateral circumflex femoral artery'),
    'built:circumflex_fibular_branch': ('circumflex_fibular_branch', 'nhánh mũ mác', 'circumflex fibular branch'),
    'Calcaneal branches of posterior tibial artery.r': ('calcaneal_branches', 'các nhánh gót động mạch chày sau', 'calcaneal branches of the posterior tibial artery'),
    'Fibular artery.r#1': ('perforating_branch', 'nhánh xuyên động mạch mác', 'perforating branch of the fibular artery'),
    'Calcaneal branches of fibular artery.r': ('calcaneal_branches', 'các nhánh gót động mạch mác', 'calcaneal branches of the fibular artery'),
    'Superficial branch of medial plantar artery.r': ('superficial_branch', 'nhánh nông động mạch gan chân trong', 'superficial branch of the medial plantar artery'),
    'Perforating branches of plantar metatarsal arteries.r': ('perforating_branches', 'các nhánh xuyên động mạch gan đốt bàn chân', 'perforating branches of the plantar metatarsal arteries'),
}

# relations between vessels: (a, type, b); the fact is a's origin fact
#   branch_of        an artery from its parent artery
#   continuation_of  a vessel that carries on under a new name
#   tributary_of     a vein into the vein it drains into
LINKS = [
    ('artery.femoral', 'continuation_of', 'artery.external_iliac'),
    ('artery.superficial_epigastric', 'branch_of', 'artery.femoral'),
    ('artery.superficial_circumflex_iliac', 'branch_of', 'artery.femoral'),
    ('artery.superficial_external_pudendal', 'branch_of', 'artery.femoral'),
    ('artery.deep_external_pudendal', 'branch_of', 'artery.femoral'),
    ('artery.deep_femoral', 'branch_of', 'artery.femoral'),
    ('artery.lateral_circumflex_femoral', 'branch_of', 'artery.deep_femoral'),
    ('artery.medial_circumflex_femoral', 'branch_of', 'artery.deep_femoral'),
    ('artery.perforating', 'branch_of', 'artery.deep_femoral'),
    ('artery.descending_genicular', 'branch_of', 'artery.femoral'),
    ('artery.popliteal', 'continuation_of', 'artery.femoral'),
    ('artery.superior_medial_genicular', 'branch_of', 'artery.popliteal'),
    ('artery.superior_lateral_genicular', 'branch_of', 'artery.popliteal'),
    ('artery.sural', 'branch_of', 'artery.popliteal'),
    ('artery.middle_genicular', 'branch_of', 'artery.popliteal'),
    ('artery.inferior_medial_genicular', 'branch_of', 'artery.popliteal'),
    ('artery.inferior_lateral_genicular', 'branch_of', 'artery.popliteal'),
    ('artery.anterior_tibial', 'branch_of', 'artery.popliteal'),
    ('artery.posterior_tibial', 'branch_of', 'artery.popliteal'),
    ('artery.anterior_tibial_recurrent', 'branch_of', 'artery.anterior_tibial'),
    ('artery.posterior_tibial_recurrent', 'branch_of', 'artery.anterior_tibial'),
    ('artery.anterior_lateral_malleolar', 'branch_of', 'artery.anterior_tibial'),
    ('artery.anterior_medial_malleolar', 'branch_of', 'artery.anterior_tibial'),
    ('artery.dorsalis_pedis', 'continuation_of', 'artery.anterior_tibial'),
    ('artery.lateral_tarsal', 'branch_of', 'artery.dorsalis_pedis'),
    ('artery.medial_tarsal', 'branch_of', 'artery.dorsalis_pedis'),
    ('artery.arcuate', 'branch_of', 'artery.dorsalis_pedis'),
    ('artery.dorsal_metatarsal', 'branch_of', 'artery.arcuate'),
    ('artery.dorsal_metatarsal', 'branch_of', 'artery.dorsalis_pedis'),
    ('artery.dorsal_digital_foot', 'branch_of', 'artery.dorsal_metatarsal'),
    ('artery.deep_plantar', 'branch_of', 'artery.dorsalis_pedis'),
    ('artery.fibular', 'branch_of', 'artery.posterior_tibial'),
    ('artery.medial_plantar', 'branch_of', 'artery.posterior_tibial'),
    ('artery.lateral_plantar', 'branch_of', 'artery.posterior_tibial'),
    ('artery.deep_plantar_arch', 'continuation_of', 'artery.lateral_plantar'),
    ('artery.plantar_metatarsal', 'branch_of', 'artery.deep_plantar_arch'),
    ('artery.common_plantar_digital', 'branch_of', 'artery.plantar_metatarsal'),
    ('artery.proper_plantar_digital', 'branch_of', 'artery.common_plantar_digital'),
    ('artery.superior_gluteal', 'branch_of', 'artery.internal_iliac'),
    ('artery.inferior_gluteal', 'branch_of', 'artery.internal_iliac'),
    ('artery.obturator', 'branch_of', 'artery.internal_iliac'),
    ('vein.femoral', 'continuation_of', 'vein.popliteal'),
    ('vein.deep_femoral', 'tributary_of', 'vein.femoral'),
    ('vein.lateral_circumflex_femoral', 'tributary_of', 'vein.femoral'),
    ('vein.medial_circumflex_femoral', 'tributary_of', 'vein.femoral'),
    ('vein.perforating', 'tributary_of', 'vein.deep_femoral'),
    ('vein.genicular', 'tributary_of', 'vein.popliteal'),
    ('vein.anterior_tibial', 'tributary_of', 'vein.popliteal'),
    ('vein.posterior_tibial', 'tributary_of', 'vein.popliteal'),
    ('vein.fibular', 'tributary_of', 'vein.posterior_tibial'),
    ('vein.medial_plantar', 'tributary_of', 'vein.posterior_tibial'),
    ('vein.lateral_plantar', 'tributary_of', 'vein.posterior_tibial'),
    ('vein.plantar_metatarsal', 'tributary_of', 'vein.plantar_venous_arch'),
    ('vein.plantar_digital', 'tributary_of', 'vein.plantar_metatarsal'),
    ('vein.superior_gluteal', 'tributary_of', 'vein.internal_iliac'),
    ('vein.inferior_gluteal', 'tributary_of', 'vein.internal_iliac'),
    ('vein.great_saphenous', 'tributary_of', 'vein.femoral'),
    ('vein.superficial_circumflex_iliac', 'tributary_of', 'vein.great_saphenous'),
    ('vein.external_pudendal', 'tributary_of', 'vein.great_saphenous'),
    ('vein.superficial_epigastric', 'tributary_of', 'vein.great_saphenous'),
    ('vein.small_saphenous', 'tributary_of', 'vein.popliteal'),
    ('vein.dorsal_metatarsal', 'tributary_of', 'vein.dorsal_venous_arch_foot'),
    ('vein.dorsal_digital_foot', 'tributary_of', 'vein.dorsal_metatarsal'),
]

# origin facts (an artery: what it comes from; a vein: what forms it and what it drains into): (vi, en, sources)
ORIGIN = {
    'artery.femoral': ('Động mạch đùi chạy tiếp theo động mạch chậu ngoài, bắt đầu từ sau dây chằng bẹn.',
                       'The femoral artery is the continuation of the external iliac artery, beginning behind the inguinal ligament.', [Y, TA]),
    'artery.superficial_epigastric': ('Động mạch thượng vị nông tách từ động mạch đùi ngay dưới dây chằng bẹn.',
                                      'The superficial epigastric artery arises from the femoral artery just below the inguinal ligament.', [Y, 'wp-superficial-epigastric-artery']),
    'artery.superficial_circumflex_iliac': ('Động mạch mũ chậu nông là một nhánh nông của động mạch đùi, tách ra ngay dưới dây chằng bẹn.',
                                            'The superficial circumflex iliac artery is a superficial branch of the femoral artery, arising just below the inguinal ligament.', [V, Y, 'wp-superficial-circumflex-iliac-artery', 'wp-superficial-epigastric-artery']),
    'artery.superficial_external_pudendal': ('Động mạch thẹn ngoài nông là một nhánh nông của động mạch đùi, tách ra ngay dưới dây chằng bẹn.',
                                             'The superficial external pudendal artery is a superficial branch of the femoral artery, arising just below the inguinal ligament.', [Y, UA]),
    'artery.deep_external_pudendal': ('Động mạch thẹn ngoài sâu là một nhánh của động mạch đùi.',
                                      'The deep external pudendal artery is a branch of the femoral artery.', [Y, UA]),
    'artery.deep_femoral': ('Động mạch đùi sâu tách từ mặt sau ngoài của động mạch đùi, trong tam giác đùi.',
                            'The deep artery of thigh arises from the posterolateral side of the femoral artery, in the femoral triangle.', [Y, TA]),
    'artery.lateral_circumflex_femoral': ('Động mạch mũ đùi ngoài thường tách từ động mạch đùi sâu, gần nguyên ủy của động mạch này.',
                                          'The lateral circumflex femoral artery usually arises from the deep artery of thigh, near its origin.', [Y, 'wp-lateral-circumflex-femoral-artery']),
    'artery.medial_circumflex_femoral': ('Động mạch mũ đùi trong thường tách từ động mạch đùi sâu, gần nguyên ủy của động mạch này.',
                                         'The medial circumflex femoral artery usually arises from the deep artery of thigh, near its origin.', [Y, 'wp-medial-circumflex-femoral-artery']),
    'artery.perforating': ('Các động mạch xuyên là các nhánh của động mạch đùi sâu.',
                           'The perforating arteries are branches of the deep artery of thigh.', [Y, TA]),
    'artery.descending_genicular': ('Động mạch gối xuống là nhánh dưới cùng của động mạch đùi, tách ra ở đầu dưới ống cơ khép, ngay trước vòng gân cơ khép.',
                                    'The descending genicular artery is the lowest branch of the femoral artery, arising at the lower end of the adductor canal just before the adductor hiatus.', [Y, 'wp-descending-genicular-artery']),
    'artery.popliteal': ('Động mạch khoeo chạy tiếp theo động mạch đùi, bắt đầu từ vòng gân cơ khép.',
                         'The popliteal artery is the continuation of the femoral artery, beginning at the adductor hiatus.', [Y, TA]),
    'artery.superior_medial_genicular': ('Động mạch gối trên trong là một nhánh của động mạch khoeo.',
                                         'The superior medial genicular artery is a branch of the popliteal artery.', [Y, UA]),
    'artery.superior_lateral_genicular': ('Động mạch gối trên ngoài là một nhánh của động mạch khoeo.',
                                          'The superior lateral genicular artery is a branch of the popliteal artery.', [Y, UA]),
    'artery.sural': ('Động mạch bụng chân gồm hai nhánh lớn của động mạch khoeo.',
                     'The sural arteries are two large branches of the popliteal artery.', [Y, 'wp-sural-arteries']),
    'artery.middle_genicular': ('Động mạch gối giữa là một nhánh nhỏ của động mạch khoeo.',
                                'The middle genicular artery is a small branch of the popliteal artery.', [V, Y, 'wp-middle-genicular-artery']),
    'artery.inferior_medial_genicular': ('Động mạch gối dưới trong là một nhánh của động mạch khoeo.',
                                         'The inferior medial genicular artery is a branch of the popliteal artery.', [Y, UA]),
    'artery.inferior_lateral_genicular': ('Động mạch gối dưới ngoài là một nhánh của động mạch khoeo.',
                                          'The inferior lateral genicular artery is a branch of the popliteal artery.', [Y, UA]),
    'artery.genicular_anastomosis': ('Mạng mạch khớp gối do các động mạch gối trên và dưới của động mạch khoeo tiếp nối với các nhánh của động mạch đùi và động mạch chày trước tạo nên.',
                                     'The genicular anastomosis is formed by the superior and inferior genicular arteries of the popliteal artery, which anastomose with branches of the femoral and anterior tibial arteries.', [Y, 'wp-patellar-network']),
    'artery.anterior_tibial': ('Động mạch chày trước là một nhánh tận của động mạch khoeo, tách ra ở bờ dưới cơ khoeo.',
                               'The anterior tibial artery is a terminal branch of the popliteal artery, arising at the lower border of popliteus.', [Y, 'wp-anterior-tibial-artery']),
    'artery.anterior_tibial_recurrent': ('Động mạch quặt ngược chày trước là một nhánh của động mạch chày trước, tách ra ngay khi động mạch này vừa đi vào khu cẳng chân trước.',
                                         'The anterior tibial recurrent artery is a branch of the anterior tibial artery, given off as soon as that artery has entered the anterior compartment of the leg.', [V, Y, 'wp-anterior-tibial-recurrent-artery']),
    'artery.posterior_tibial_recurrent': ('Động mạch quặt ngược chày sau là một nhánh của động mạch chày trước, tách ra lúc động mạch này còn ở khu cẳng chân sau.',
                                          'The posterior tibial recurrent artery is a branch of the anterior tibial artery, given off while that artery is still in the posterior compartment of the leg.', [V, Y, 'wp-posterior-tibial-recurrent-artery']),
    'artery.anterior_lateral_malleolar': ('Động mạch mắt cá trước ngoài là một nhánh của động mạch chày trước, tách ra ở gần cổ chân.',
                                          'The anterior lateral malleolar artery is a branch of the anterior tibial artery, arising near the ankle.', [V, 'wp-anterior-lateral-malleolar-artery', 'els-anterior-lateral-malleolar-artery']),
    'artery.anterior_medial_malleolar': ('Động mạch mắt cá trước trong tách từ động mạch chày trước ở trên khớp cổ chân khoảng 5 cm.',
                                         'The anterior medial malleolar artery arises from the anterior tibial artery about 5 cm above the ankle joint.', [V, Y, 'wp-anterior-medial-malleolar-artery']),
    'artery.dorsalis_pedis': ('Động mạch mu chân chạy tiếp theo động mạch chày trước sau khi động mạch này đi qua cổ chân.',
                              'The dorsalis pedis artery is the continuation of the anterior tibial artery beyond the ankle.', [Y, TA]),
    'artery.lateral_tarsal': ('Động mạch cổ chân ngoài tách từ động mạch mu chân.',
                              'The lateral tarsal artery arises from the dorsalis pedis artery.', [Y, UA]),
    'artery.medial_tarsal': ('Động mạch cổ chân trong tách từ động mạch mu chân.',
                             'The medial tarsal arteries arise from the dorsalis pedis artery.', [Y, 'els-medial-tarsal-arteries']),
    'artery.arcuate': ('Động mạch cung tách từ động mạch mu chân.',
                       'The arcuate artery arises from the dorsalis pedis artery.', [Y, UA]),
    'artery.dorsal_metatarsal': ('Động mạch mu đốt bàn chân thứ nhất tách từ động mạch mu chân; các động mạch thứ hai đến thứ tư tách từ động mạch cung.',
                                 'The first dorsal metatarsal artery arises from the dorsalis pedis artery; the second to fourth arise from the arcuate artery.', [Y, UA]),
    'artery.dorsal_digital_foot': ('Các động mạch mu ngón chân tách từ các động mạch mu đốt bàn chân ở các khoảng kẽ ngón chân.',
                                   'The dorsal digital arteries arise from the dorsal metatarsal arteries in the clefts between the toes.', [Y, 'wp-dorsal-metatarsal-arteries']),
    'artery.deep_plantar': ('Nhánh gan chân sâu là một nhánh tận của động mạch mu chân, tách ra ở đầu gần khoảng gian đốt bàn chân thứ nhất.',
                            'The deep plantar artery is a terminal branch of the dorsalis pedis artery, arising at the proximal end of the first intermetatarsal space.', [Y, 'wp-dorsalis-pedis-artery']),
    'artery.posterior_tibial': ('Động mạch chày sau là một nhánh tận của động mạch khoeo, tách ra ở ngang bờ dưới cơ khoeo.',
                                'The posterior tibial artery is a terminal branch of the popliteal artery, arising at the lower border of popliteus.', [Y, 'wp-popliteal-artery']),
    'artery.fibular': ('Động mạch mác tách từ động mạch chày sau, dưới cơ khoeo.',
                       'The fibular artery arises from the posterior tibial artery, below popliteus.', [Y, UA]),
    'artery.medial_plantar': ('Động mạch gan chân trong là nhánh tận nhỏ hơn của động mạch chày sau.',
                              'The medial plantar artery is the smaller terminal branch of the posterior tibial artery.', [Y, 'wp-medial-plantar-artery']),
    'artery.lateral_plantar': ('Động mạch gan chân ngoài là nhánh tận lớn hơn của động mạch chày sau.',
                               'The lateral plantar artery is the larger terminal branch of the posterior tibial artery.', [Y, 'wp-lateral-plantar-artery']),
    'artery.deep_plantar_arch': ('Cung mạch gan chân sâu do động mạch gan chân ngoài nối với nhánh gan chân sâu của động mạch mu chân tạo nên.',
                                 'The deep plantar arch is formed by the lateral plantar artery, which unites with the deep plantar artery, a branch of the dorsalis pedis artery.', [Y, 'wp-plantar-arch']),
    'artery.plantar_metatarsal': ('Bốn động mạch gan đốt bàn chân tách từ cung mạch gan chân sâu.',
                                  'The four plantar metatarsal arteries arise from the deep plantar arch.', [Y, UA]),
    'artery.common_plantar_digital': ('Các động mạch gan ngón chân chung là phần tiếp theo của các động mạch gan đốt bàn chân.',
                                      'The common plantar digital arteries continue from the plantar metatarsal arteries.', [Y, 'imaios-common-plantar-digital-arteries']),
    'artery.proper_plantar_digital': ('Mỗi động mạch gan ngón chân chung chia thành hai động mạch gan ngón chân riêng.',
                                      'Each common plantar digital artery divides into two proper plantar digital arteries.', [Y, 'imaios-common-plantar-digital-arteries']),
    'artery.superior_gluteal': ('Động mạch mông trên chạy tiếp theo thân sau động mạch chậu trong.',
                                'The superior gluteal artery is the continuation of the posterior trunk of the internal iliac artery.', [Y, 'wp-superior-gluteal-artery']),
    'artery.inferior_gluteal': ('Động mạch mông dưới là một nhánh tận của thân trước động mạch chậu trong.',
                                'The inferior gluteal artery is a terminal branch of the anterior trunk of the internal iliac artery.', [Y, 'wp-inferior-gluteal-artery']),
    'artery.obturator': ('Động mạch bịt là một nhánh của thân trước động mạch chậu trong.',
                         'The obturator artery is a branch of the anterior trunk of the internal iliac artery.', [Y, UA]),
    'vein.femoral': ('Tĩnh mạch đùi chạy tiếp theo tĩnh mạch khoeo từ vòng gân cơ khép; tới sau dây chằng bẹn thì đổi tên thành tĩnh mạch chậu ngoài.',
                     'The femoral vein is the continuation of the popliteal vein from the adductor hiatus; behind the inguinal ligament it becomes the external iliac vein.', [TV, 'wp-femoral-vein']),
    'vein.deep_femoral': ('Tĩnh mạch đùi sâu đổ vào tĩnh mạch đùi ở phần trên đùi.',
                          'The deep vein of thigh drains into the femoral vein in the upper part of the thigh.', [TV, 'wp-deep-femoral-vein']),
    'vein.lateral_circumflex_femoral': ('Các tĩnh mạch mũ đùi ngoài đổ vào tĩnh mạch đùi.',
                                        'The lateral circumflex femoral veins drain into the femoral vein.', ['wp-femoral-vein', 'kh-veins-lower-limb']),
    'vein.medial_circumflex_femoral': ('Các tĩnh mạch mũ đùi trong đổ vào tĩnh mạch đùi.',
                                       'The medial circumflex femoral veins drain into the femoral vein.', ['wp-femoral-vein', 'kh-veins-lower-limb']),
    'vein.perforating': ('Các tĩnh mạch xuyên đổ vào tĩnh mạch đùi sâu.',
                         'The perforating veins drain into the deep vein of thigh.', [TV, 'kh-veins-lower-limb']),
    'vein.popliteal': ('Tĩnh mạch khoeo do các tĩnh mạch chày trước và chày sau hợp lại ở bờ dưới cơ khoeo tạo nên.',
                       'The popliteal vein is formed by the union of the anterior and posterior tibial veins at the lower border of popliteus.', [TV, 'wp-popliteal-vein']),
    'vein.genicular': ('Các tĩnh mạch gối đổ vào tĩnh mạch khoeo.',
                       'The genicular veins drain into the popliteal vein.', ['wp-popliteal-vein', 'els-genicular-veins']),
    'vein.anterior_tibial': ('Các tĩnh mạch chày trước hợp với các tĩnh mạch chày sau tạo nên tĩnh mạch khoeo.',
                             'The anterior tibial veins unite with the posterior tibial veins to form the popliteal vein.', [TV, 'wp-anterior-tibial-vein']),
    'vein.posterior_tibial': ('Các tĩnh mạch chày sau do các tĩnh mạch gan chân trong và ngoài hợp thành, rồi hợp với các tĩnh mạch chày trước tạo nên tĩnh mạch khoeo.',
                              'The posterior tibial veins are formed by the union of the medial and lateral plantar veins; they unite with the anterior tibial veins to form the popliteal vein.', [TV, 'wp-posterior-tibial-vein']),
    'vein.fibular': ('Các tĩnh mạch mác đổ vào các tĩnh mạch chày sau.',
                     'The fibular veins drain into the posterior tibial veins.', [TV, 'wp-fibular-veins']),
    'vein.medial_plantar': ('Các tĩnh mạch gan chân trong chạy tiếp từ cung tĩnh mạch gan chân và hợp với các tĩnh mạch gan chân ngoài tạo nên các tĩnh mạch chày sau.',
                            'The medial plantar veins continue from the plantar venous arch and unite with the lateral plantar veins to form the posterior tibial veins.', [RP, TV]),
    'vein.lateral_plantar': ('Các tĩnh mạch gan chân ngoài chạy tiếp từ cung tĩnh mạch gan chân và hợp với các tĩnh mạch gan chân trong tạo nên các tĩnh mạch chày sau.',
                             'The lateral plantar veins continue from the plantar venous arch and unite with the medial plantar veins to form the posterior tibial veins.', [RP, TV]),
    'vein.plantar_venous_arch': ('Cung tĩnh mạch gan chân do bốn tĩnh mạch gan đốt bàn chân hợp lại tạo nên.',
                                 'The plantar venous arch is formed by the union of the four plantar metatarsal veins.', [RP, 'wp-plantar-venous-arch']),
    'vein.plantar_metatarsal': ('Các tĩnh mạch gan đốt bàn chân hợp lại tạo nên cung tĩnh mạch gan chân.',
                                'The plantar metatarsal veins unite to form the plantar venous arch.', [RP, 'wp-plantar-metatarsal-veins']),
    'vein.plantar_digital': ('Các tĩnh mạch gan ngón chân hợp lại tạo nên các tĩnh mạch gan đốt bàn chân.',
                             'The plantar digital veins unite to form the plantar metatarsal veins.', [RP, 'wp-plantar-digital-veins']),
    'vein.superior_gluteal': ('Các tĩnh mạch mông trên đổ vào tĩnh mạch chậu trong.',
                              'The superior gluteal veins drain into the internal iliac vein.', [TV, 'wp-superior-gluteal-veins']),
    'vein.inferior_gluteal': ('Các tĩnh mạch mông dưới đổ vào tĩnh mạch chậu trong.',
                              'The inferior gluteal veins drain into the internal iliac vein.', [TV, 'wp-inferior-gluteal-veins']),
    'vein.dorsal_venous_arch_foot': ('Cung tĩnh mạch mu chân nhận các tĩnh mạch mu đốt bàn chân; đầu trong của cung liên tiếp với tĩnh mạch hiển lớn, đầu ngoài liên tiếp với tĩnh mạch hiển bé.',
                                     'The dorsal venous arch of the foot receives the dorsal metatarsal veins; its medial end continues as the great saphenous vein and its lateral end as the small saphenous vein.', [UV, Y]),
    'vein.dorsal_metatarsal': ('Các tĩnh mạch mu đốt bàn chân đổ vào cung tĩnh mạch mu chân.',
                               'The dorsal metatarsal veins drain into the dorsal venous arch of the foot.', [UV, RP]),
    'vein.dorsal_digital_foot': ('Các tĩnh mạch mu ngón chân đổ vào các tĩnh mạch mu đốt bàn chân.',
                                 'The dorsal digital veins of the foot drain into the dorsal metatarsal veins.', [UV, RP]),
    'vein.intercapitular_foot': ('Các tĩnh mạch gian chỏm chạy giữa chỏm các xương đốt bàn chân, nối hệ tĩnh mạch gan chân với các tĩnh mạch mu chân.',
                                 'The intercapitular veins run between the heads of the metatarsal bones and connect the plantar veins with the dorsal veins of the foot.', ['els-intercapitular-veins-foot', 'wp-plantar-digital-veins']),
    'vein.great_saphenous': ('Tĩnh mạch hiển lớn bắt đầu từ đầu trong của cung tĩnh mạch mu chân và đổ vào tĩnh mạch đùi ở ngay dưới dây chằng bẹn.',
                             'The great saphenous vein begins at the medial end of the dorsal venous arch of the foot and drains into the femoral vein just below the inguinal ligament.', [Y, TV]),
    'vein.superficial_circumflex_iliac': ('Tĩnh mạch mũ chậu nông đổ vào tĩnh mạch hiển lớn.',
                                          'The superficial circumflex iliac vein drains into the great saphenous vein.', [V, Y, 'wp-superficial-circumflex-iliac-vein']),
    'vein.external_pudendal': ('Tĩnh mạch thẹn ngoài nông đổ vào tĩnh mạch hiển lớn.',
                               'The external pudendal veins drain into the great saphenous vein.', [Y, 'els-external-pudendal-veins']),
    'vein.superficial_epigastric': ('Tĩnh mạch thượng vị nông đổ vào tĩnh mạch hiển lớn, gần chỗ tĩnh mạch này đổ vào tĩnh mạch đùi.',
                                    'The superficial epigastric vein drains into the great saphenous vein, near where that vein joins the femoral vein.', [Y, 'wp-great-saphenous-vein']),
    'vein.small_saphenous': ('Tĩnh mạch hiển bé bắt đầu từ đầu ngoài của cung tĩnh mạch mu chân và đổ vào tĩnh mạch khoeo.',
                             'The small saphenous vein begins at the lateral end of the dorsal venous arch of the foot and drains into the popliteal vein.', [Y, TV]),
}

# what it supplies or drains, and where it runs: (vi, en, sources)
FUNCTION = {
    'artery.femoral': ('Động mạch đùi là động mạch chính của chi dưới; động mạch này đi qua tam giác đùi và ống cơ khép rồi trở thành động mạch khoeo sau khi qua vòng gân cơ khép.',
                       'The femoral artery is the main artery of the lower limb; it runs through the femoral triangle and the adductor canal and becomes the popliteal artery after passing through the adductor hiatus.', [Y, TA]),
    'artery.superficial_epigastric': ('Động mạch thượng vị nông đi lên trước dây chằng bẹn, hướng về rốn trong mô dưới da thành bụng.',
                                      'The superficial epigastric artery ascends in front of the inguinal ligament towards the umbilicus in the subcutaneous tissue of the abdominal wall.', [Y, 'wp-superficial-epigastric-artery']),
    'artery.superficial_circumflex_iliac': ('Động mạch mũ chậu nông chạy ra ngoài và lên trên về phía gai chậu trước trên, tiếp nối với động mạch mũ chậu sâu, động mạch mông trên và động mạch mũ đùi ngoài.',
                                            'The superficial circumflex iliac artery runs laterally and upwards towards the anterior superior iliac spine and anastomoses with the deep circumflex iliac, superior gluteal and lateral circumflex femoral arteries.', [Y, 'wp-superficial-circumflex-iliac-artery']),
    'artery.superficial_external_pudendal': ('Động mạch thẹn ngoài nông đi vào trong, cấp máu cho da phần dưới thành bụng và da bìu hoặc môi lớn.',
                                             'The superficial external pudendal artery runs medially to supply the skin of the lower abdomen and of the scrotum or labium majus.', [Y, 'wp-superficial-external-pudendal-artery']),
    'artery.deep_external_pudendal': ('Động mạch thẹn ngoài sâu đi vào trong, cấp máu cho da bìu hoặc môi lớn.',
                                      'The deep external pudendal artery runs medially to supply the skin of the scrotum or labium majus.', [Y, 'wp-deep-external-pudendal-artery']),
    'artery.deep_femoral': ('Động mạch đùi sâu tách ra động mạch mũ đùi ngoài, động mạch mũ đùi trong và các động mạch xuyên, cấp máu cho các cơ của đùi.',
                            'The deep artery of thigh gives off the lateral and medial circumflex femoral arteries and the perforating arteries, which supply the muscles of the thigh.', [Y, TA]),
    'artery.lateral_circumflex_femoral': ('Động mạch mũ đùi ngoài chạy ra ngoài sau cơ thẳng đùi, chia thành nhánh lên, nhánh ngang và nhánh xuống, cấp máu cho các cơ mặt ngoài đùi.',
                                          'The lateral circumflex femoral artery runs laterally behind rectus femoris, divides into ascending, transverse and descending branches, and supplies the muscles of the lateral aspect of the thigh.', [Y, 'wp-lateral-circumflex-femoral-artery', TA]),
    'artery.medial_circumflex_femoral': ('Động mạch mũ đùi trong vòng ra sau quanh phía trong xương đùi và cấp máu cho cổ và chỏm xương đùi.',
                                         'The medial circumflex femoral artery winds backwards around the medial side of the femur and supplies the neck and head of the femur.', [TA, 'wp-medial-circumflex-femoral-artery']),
    'artery.perforating': ('Các động mạch xuyên đi xuyên qua chỗ bám của cơ khép lớn ở gần đường ráp, ra cấp máu cho các cơ vùng đùi sau.',
                           'The perforating arteries pierce the attachment of adductor magnus near the linea aspera to supply the muscles of the posterior compartment of the thigh.', [Y, 'wp-perforating-arteries']),
    'artery.descending_genicular': ('Động mạch gối xuống tách ra nhánh hiển và các nhánh khớp; các nhánh khớp đi xuống trong cơ rộng trong tới mặt trong khớp gối và tham gia mạng mạch khớp gối.',
                                    'The descending genicular artery gives off a saphenous branch and articular branches; the articular branches descend within vastus medialis to the medial side of the knee and join the genicular anastomosis.', [Y, 'wp-descending-genicular-artery']),
    'artery.popliteal': ('Động mạch khoeo đi qua hố khoeo, tách các nhánh gối cho khớp gối và tận cùng ở bờ dưới cơ khoeo bằng cách chia thành động mạch chày trước và động mạch chày sau.',
                         'The popliteal artery runs through the popliteal fossa, gives off genicular branches to the knee joint and ends at the lower border of popliteus by dividing into the anterior and posterior tibial arteries.', [Y, 'wp-popliteal-artery']),
    'artery.superior_medial_genicular': ('Động mạch gối trên trong vòng quanh xương đùi ở trên lồi cầu trong ra mặt trước khớp gối và tham gia mạng mạch khớp gối.',
                                         'The superior medial genicular artery winds around the femur above the medial condyle to the front of the knee and joins the genicular anastomosis.', [Y, 'wp-medial-superior-genicular-artery']),
    'artery.superior_lateral_genicular': ('Động mạch gối trên ngoài vòng quanh xương đùi ở trên lồi cầu ngoài ra mặt trước khớp gối và tham gia mạng mạch khớp gối.',
                                          'The superior lateral genicular artery winds around the femur above the lateral condyle to the front of the knee and joins the genicular anastomosis.', [Y, 'wp-lateral-superior-genicular-artery']),
    'artery.sural': ('Động mạch bụng chân đi đến các đầu cơ bụng chân và cấp máu cho cơ này.',
                     'The sural arteries run to the heads of gastrocnemius and supply this muscle.', [Y, 'wp-sural-arteries']),
    'artery.middle_genicular': ('Động mạch gối giữa xuyên qua mặt sau bao khớp gối để cấp máu cho các cấu trúc bên trong khớp, trong đó có các dây chằng chéo.',
                                'The middle genicular artery pierces the posterior part of the capsule of the knee joint to supply the structures inside the joint, including the cruciate ligaments.', [Y, 'wp-middle-genicular-artery']),
    'artery.inferior_medial_genicular': ('Động mạch gối dưới trong vòng quanh đầu trên xương chày, dưới lồi cầu trong, ra mặt trước khớp gối và tham gia mạng mạch khớp gối.',
                                         'The inferior medial genicular artery winds around the upper end of the tibia below the medial condyle to the front of the knee and joins the genicular anastomosis.', [Y, 'wp-medial-inferior-genicular-artery']),
    'artery.inferior_lateral_genicular': ('Động mạch gối dưới ngoài chạy ra ngoài ở trên chỏm xương mác, vòng ra mặt trước khớp gối và tham gia mạng mạch khớp gối.',
                                          'The inferior lateral genicular artery runs laterally above the head of the fibula to the front of the knee and joins the genicular anastomosis.', [Y, 'wp-lateral-inferior-genicular-artery']),
    'artery.genicular_anastomosis': ('Mạng mạch khớp gối là mạng tiếp nối động mạch quanh khớp gối, cấp máu cho khớp gối.',
                                     'The genicular anastomosis is a network of anastomosing arteries around the knee that supplies the knee joint.', [TA, 'wp-patellar-network']),
    'artery.anterior_tibial': ('Động mạch chày trước đi qua lỗ ở phần trên màng gian cốt ra khu cẳng chân trước, cấp máu cho khu này; tới cổ chân, động mạch này liên tiếp với động mạch mu chân.',
                               'The anterior tibial artery passes through an opening in the upper part of the interosseous membrane into the anterior compartment of the leg, which it supplies; at the ankle it continues as the dorsalis pedis artery.', [Y, 'wp-anterior-tibial-artery']),
    'artery.anterior_tibial_recurrent': ('Động mạch quặt ngược chày trước đi lên, tiếp nối với các động mạch gối dưới của động mạch khoeo và tham gia mạng mạch khớp gối.',
                                         'The anterior tibial recurrent artery ascends, anastomoses with the inferior genicular arteries of the popliteal artery and takes part in the genicular anastomosis.', [Y, 'wp-anterior-tibial-recurrent-artery']),
    'artery.posterior_tibial_recurrent': ('Động mạch quặt ngược chày sau đi lên và tiếp nối với động mạch gối dưới ngoài của động mạch khoeo.',
                                          'The posterior tibial recurrent artery ascends and anastomoses with the inferior lateral genicular artery of the popliteal artery.', [Y, 'wp-posterior-tibial-recurrent-artery']),
    'artery.anterior_lateral_malleolar': ('Động mạch mắt cá trước ngoài đi ra ngoài ở dưới gân cơ duỗi các ngón chân dài và gân cơ mác ba, tới mặt ngoài cổ chân và tiếp nối với nhánh xuyên của động mạch mác.',
                                          'The anterior lateral malleolar artery runs laterally beneath the tendons of extensor digitorum longus and fibularis tertius to the lateral side of the ankle and anastomoses with the perforating branch of the fibular artery.', [Y, 'wp-anterior-lateral-malleolar-artery', 'els-anterior-lateral-malleolar-artery']),
    'artery.anterior_medial_malleolar': ('Động mạch mắt cá trước trong đi vào trong tới mặt trong cổ chân, tiếp nối với các nhánh của động mạch chày sau và của động mạch gan chân trong.',
                                         'The anterior medial malleolar artery runs medially to the medial side of the ankle and anastomoses with branches of the posterior tibial and medial plantar arteries.', [Y, 'wp-anterior-medial-malleolar-artery']),
    'artery.dorsalis_pedis': ('Động mạch mu chân chạy trên mu chân tới đầu gần khoảng gian đốt bàn chân thứ nhất rồi chia thành động mạch mu đốt bàn chân thứ nhất và nhánh gan chân sâu; động mạch này cấp máu cho mu chân.',
                              'The dorsalis pedis artery runs on the dorsum of the foot to the proximal end of the first intermetatarsal space, where it divides into the first dorsal metatarsal artery and the deep plantar artery; it supplies the dorsum of the foot.', [Y, 'wp-dorsalis-pedis-artery']),
    'artery.lateral_tarsal': ('Động mạch cổ chân ngoài cấp máu cho các xương và khớp cổ chân phía ngoài, và nối với động mạch cung.',
                              'The lateral tarsal artery supplies the lateral tarsal bones and joints and anastomoses with the arcuate artery.', [UA, 'wp-lateral-tarsal-artery']),
    'artery.medial_tarsal': ('Động mạch cổ chân trong gồm hai hoặc ba nhánh nhỏ đi vào trong tới bờ trong bàn chân và tham gia mạng mạch mắt cá trong.',
                             'The medial tarsal arteries are two or three small branches that run medially to the medial border of the foot and join the medial malleolar network.', ['wp-medial-tarsal-arteries', 'els-medial-tarsal-arteries', Y]),
    'artery.arcuate': ('Động mạch cung đi ra ngoài trên nền các xương đốt bàn chân, dưới gân các cơ duỗi ngón chân, và tách ra các động mạch mu đốt bàn chân thứ hai đến thứ tư.',
                       'The arcuate artery runs laterally over the bases of the metatarsals, beneath the extensor tendons, and gives off the second to fourth dorsal metatarsal arteries.', [Y, 'wp-arcuate-artery-of-the-foot']),
    'artery.dorsal_metatarsal': ('Mỗi động mạch mu đốt bàn chân chia ra ở khoảng kẽ ngón chân thành hai động mạch mu ngón chân cho hai bờ ngón chân liền kề.',
                                 'Each dorsal metatarsal artery divides at the cleft between the toes into two dorsal digital arteries for the adjacent sides of the toes.', [Y, 'wp-dorsal-metatarsal-arteries']),
    'artery.dorsal_digital_foot': ('Các động mạch mu ngón chân cấp máu cho mặt mu của các ngón chân.',
                                   'The dorsal digital arteries supply the dorsal aspect of the toes.', [UA, 'wp-dorsal-digital-arteries-of-foot']),
    'artery.deep_plantar': ('Nhánh gan chân sâu chạy xuống gan chân giữa hai đầu cơ gian cốt mu chân thứ nhất và nối với động mạch gan chân ngoài để hoàn thiện cung mạch gan chân sâu.',
                            'The deep plantar artery descends into the sole between the two heads of the first dorsal interosseous muscle and joins the lateral plantar artery to complete the deep plantar arch.', [Y, 'wp-deep-plantar-artery']),
    'artery.posterior_tibial': ('Động mạch chày sau đi xuống trong khu cẳng chân sau và cấp máu cho khu này; động mạch này đi sau mắt cá trong vào gan chân rồi chia thành động mạch gan chân trong và động mạch gan chân ngoài.',
                                'The posterior tibial artery descends in the posterior compartment of the leg, which it supplies; it passes behind the medial malleolus into the sole and divides into the medial and lateral plantar arteries.', [Y, 'wp-posterior-tibial-artery']),
    'artery.fibular': ('Động mạch mác đi xuống dọc xương mác trong khu cẳng chân sau và tách ra các nhánh cấp máu cho các cơ mác ở khu cẳng chân ngoài.',
                       'The fibular artery descends along the fibula in the posterior compartment of the leg and sends branches to the fibular muscles in the lateral compartment.', [Y, TA]),
    'artery.medial_plantar': ('Động mạch gan chân trong chạy ra trước dọc bờ trong bàn chân, lúc đầu được cơ dạng ngón chân cái che phủ, rồi nằm giữa cơ này và cơ gấp các ngón chân ngắn; động mạch này cấp máu cho phần trong gan chân.',
                              'The medial plantar artery runs forwards along the medial side of the foot, at first deep to abductor hallucis and then between it and flexor digitorum brevis; it supplies the medial part of the sole.', [Y, 'wp-medial-plantar-artery', UA]),
    'artery.lateral_plantar': ('Động mạch gan chân ngoài chạy chếch ra trước và ra ngoài tới nền xương đốt bàn chân V, rồi quay vào trong và nối với nhánh gan chân sâu tạo nên cung mạch gan chân sâu.',
                               'The lateral plantar artery runs obliquely forwards and laterally to the base of the fifth metatarsal, then turns medially and joins the deep plantar artery to form the deep plantar arch.', [Y, 'wp-lateral-plantar-artery']),
    'artery.deep_plantar_arch': ('Cung mạch gan chân sâu tách ra các động mạch gan đốt bàn chân, cấp máu cho phần sâu của gan chân và các ngón chân.',
                                 'The deep plantar arch gives off the plantar metatarsal arteries, which supply the deep part of the sole and the toes.', [Y, UA]),
    'artery.plantar_metatarsal': ('Các động mạch gan đốt bàn chân chạy ra trước trong các khoảng gian đốt bàn chân; mỗi động mạch cho nhánh xuyên lên nối với động mạch mu đốt bàn chân rồi chia thành các động mạch gan ngón chân.',
                                  'The plantar metatarsal arteries run forwards in the interosseous spaces; each sends a perforating branch up to the dorsal metatarsal artery and then divides into plantar digital arteries.', [Y, 'wp-plantar-metatarsal-arteries']),
    'artery.common_plantar_digital': ('Mỗi động mạch gan ngón chân chung chia thành hai động mạch gan ngón chân riêng cho hai bờ ngón chân liền kề.',
                                      'Each common plantar digital artery divides into two proper plantar digital arteries for the adjacent sides of the toes.', [Y, 'imaios-common-plantar-digital-arteries']),
    'artery.proper_plantar_digital': ('Các động mạch gan ngón chân riêng chạy dọc hai bờ của mỗi ngón chân và cấp máu cho mặt gan của ngón chân.',
                                      'The proper plantar digital arteries run along the two sides of each toe and supply its plantar aspect.', [UA, 'els-plantar-digital-arteries']),
    'artery.superior_gluteal': ('Động mạch mông trên rời chậu hông qua lỗ ngồi lớn ở trên cơ hình lê rồi chia thành nhánh nông và nhánh sâu, cấp máu cho các cơ mông.',
                                'The superior gluteal artery leaves the pelvis through the greater sciatic foramen above piriformis and divides into a superficial and a deep branch, which supply the gluteal muscles.', [Y, 'wp-superior-gluteal-artery']),
    'artery.inferior_gluteal': ('Động mạch mông dưới rời chậu hông qua lỗ ngồi lớn ở dưới cơ hình lê, cấp máu cho vùng mông và phần trên mặt sau đùi.',
                                'The inferior gluteal artery leaves the pelvis through the greater sciatic foramen below piriformis and supplies the buttock and the upper part of the posterior aspect of the thigh.', [Y, 'wp-inferior-gluteal-artery']),
    'artery.obturator': ('Động mạch bịt chạy trên thành bên chậu hông tới lỗ bịt, qua ống bịt vào vùng đùi trong và cấp máu cho các cơ khép đùi.',
                         'The obturator artery runs on the lateral wall of the pelvis to the obturator foramen, passes through the obturator canal into the medial compartment of the thigh and supplies the adductor muscles.', [Y, TA]),
    'vein.femoral': ('Tĩnh mạch đùi đi kèm động mạch đùi, nhận tĩnh mạch đùi sâu và tĩnh mạch hiển lớn, dẫn máu của chi dưới về tĩnh mạch chậu ngoài.',
                     'The femoral vein accompanies the femoral artery, receives the deep vein of thigh and the great saphenous vein, and carries the blood of the lower limb to the external iliac vein.', [TV, 'wp-femoral-vein']),
    'vein.deep_femoral': ('Tĩnh mạch đùi sâu đi kèm động mạch đùi sâu và dẫn máu từ các cơ của đùi.',
                          'The deep vein of thigh accompanies the deep artery of thigh and drains the muscles of the thigh.', [TV, 'wp-deep-femoral-vein']),
    'vein.lateral_circumflex_femoral': ('Các tĩnh mạch mũ đùi ngoài đi theo động mạch mũ đùi ngoài, dẫn máu từ vùng quanh đầu trên xương đùi.',
                                        'The lateral circumflex femoral veins follow the lateral circumflex femoral artery and drain the region around the upper end of the femur.', ['wp-femoral-vein', 'els-lateral-circumflex-femoral-veins', O]),
    'vein.medial_circumflex_femoral': ('Các tĩnh mạch mũ đùi trong đi theo động mạch mũ đùi trong, dẫn máu từ vùng quanh cổ và chỏm xương đùi.',
                                       'The medial circumflex femoral veins follow the medial circumflex femoral artery and drain the region around the neck and head of the femur.', ['wp-femoral-vein', 'els-medial-circumflex-femoral-veins', O]),
    'vein.perforating': ('Các tĩnh mạch xuyên đi kèm các động mạch xuyên và dẫn máu từ các cơ của đùi.',
                         'The perforating veins accompany the perforating arteries and drain the muscles of the thigh.', [TV, 'kh-veins-lower-limb']),
    'vein.popliteal': ('Tĩnh mạch khoeo đi cùng động mạch khoeo qua hố khoeo, nhận tĩnh mạch hiển bé, rồi qua vòng gân cơ khép trở thành tĩnh mạch đùi.',
                       'The popliteal vein runs with the popliteal artery through the popliteal fossa, receives the small saphenous vein, and passes through the adductor hiatus to become the femoral vein.', [TV, 'wp-popliteal-vein']),
    'vein.genicular': ('Các tĩnh mạch gối là các tĩnh mạch nhỏ mang tên các động mạch gối, dẫn máu từ khớp gối.',
                       'The genicular veins are small veins named after the genicular arteries; they drain the knee joint.', ['els-genicular-veins', 'wp-popliteal-vein']),
    'vein.anterior_tibial': ('Các tĩnh mạch chày trước là hai tĩnh mạch đi kèm động mạch chày trước, dẫn máu từ khu cẳng chân trước.',
                             'The anterior tibial veins are two veins that accompany the anterior tibial artery and drain the anterior compartment of the leg.', [Y, 'wp-anterior-tibial-vein']),
    'vein.posterior_tibial': ('Các tĩnh mạch chày sau là hai tĩnh mạch đi kèm động mạch chày sau, dẫn máu từ khu cẳng chân sau và gan chân.',
                              'The posterior tibial veins are two veins that accompany the posterior tibial artery and drain the posterior compartment of the leg and the sole.', [Y, 'wp-posterior-tibial-vein']),
    'vein.fibular': ('Các tĩnh mạch mác đi kèm động mạch mác và dẫn máu từ khu cẳng chân ngoài.',
                     'The fibular veins accompany the fibular artery and drain the lateral compartment of the leg.', [TV, 'wp-fibular-veins']),
    'vein.medial_plantar': ('Các tĩnh mạch gan chân trong chạy cạnh động mạch gan chân trong và dẫn máu từ gan chân.',
                            'The medial plantar veins run beside the medial plantar artery and drain the sole.', ['wp-plantar-venous-arch', O]),
    'vein.lateral_plantar': ('Các tĩnh mạch gan chân ngoài chạy cạnh động mạch gan chân ngoài và dẫn máu từ gan chân.',
                             'The lateral plantar veins run beside the lateral plantar artery and drain the sole.', ['wp-plantar-venous-arch', O]),
    'vein.plantar_venous_arch': ('Cung tĩnh mạch gan chân nằm cạnh cung mạch gan chân sâu; từ cung này các tĩnh mạch gan chân trong và ngoài chạy về phía cẳng chân.',
                                 'The plantar venous arch lies beside the deep plantar arterial arch; from it the medial and lateral plantar veins run towards the leg.', [RP, 'wp-plantar-venous-arch']),
    'vein.plantar_metatarsal': ('Các tĩnh mạch gan đốt bàn chân chạy ra sau trong các khoảng gian đốt bàn chân, nhận máu từ các tĩnh mạch ngón chân.',
                                'The plantar metatarsal veins run backwards in the spaces between the metatarsals and collect blood from the digital veins.', [RP, 'wp-plantar-metatarsal-veins']),
    'vein.plantar_digital': ('Các tĩnh mạch gan ngón chân dẫn máu từ mặt gan của các ngón chân.',
                             'The plantar digital veins drain the plantar aspect of the toes.', ['wp-plantar-digital-veins', 'els-plantar-digital-veins']),
    'vein.superior_gluteal': ('Các tĩnh mạch mông trên đi kèm động mạch mông trên và dẫn máu từ vùng mông.',
                              'The superior gluteal veins accompany the superior gluteal artery and drain the gluteal region.', [TV, 'wp-superior-gluteal-veins']),
    'vein.inferior_gluteal': ('Các tĩnh mạch mông dưới đi kèm động mạch mông dưới và dẫn máu từ vùng mông.',
                              'The inferior gluteal veins accompany the inferior gluteal artery and drain the gluteal region.', [TV, 'wp-inferior-gluteal-veins']),
    'vein.dorsal_venous_arch_foot': ('Cung tĩnh mạch mu chân dẫn máu từ các ngón chân và lớp nông của mu chân.',
                                     'The dorsal venous arch of the foot drains the toes and the superficial tissues of the dorsum of the foot.', [UV, O]),
    'vein.dorsal_metatarsal': ('Mỗi tĩnh mạch mu đốt bàn chân dẫn máu từ mặt mu của hai ngón chân liền kề.',
                               'Each dorsal metatarsal vein drains the dorsal aspect of two adjacent toes.', [UV, 'wp-dorsal-digital-veins-of-the-foot']),
    'vein.dorsal_digital_foot': ('Các tĩnh mạch mu ngón chân dẫn máu từ mặt mu của các ngón chân.',
                                 'The dorsal digital veins of the foot drain the dorsal aspect of the toes.', [UV, RP]),
    'vein.intercapitular_foot': ('Qua các tĩnh mạch gian chỏm, máu từ các tĩnh mạch gan ngón chân chảy sang các tĩnh mạch mu ngón chân.',
                                 'Through the intercapitular veins, blood from the plantar digital veins reaches the dorsal digital veins.', ['els-intercapitular-veins-foot', 'wp-dorsal-digital-veins-of-the-foot']),
    'vein.great_saphenous': ('Tĩnh mạch hiển lớn là tĩnh mạch dài nhất cơ thể; tĩnh mạch này đi lên trước mắt cá trong rồi dọc mặt trong cẳng chân, gối và đùi, dẫn máu từ lớp nông của chi dưới.',
                             'The great saphenous vein is the longest vein of the body; it ascends in front of the medial malleolus and along the medial side of the leg, knee and thigh, draining the superficial tissues of the lower limb.', [Y, 'wp-great-saphenous-vein']),
    'vein.superficial_circumflex_iliac': ('Tĩnh mạch mũ chậu nông dẫn máu từ phần dưới thành bụng.',
                                          'The superficial circumflex iliac vein drains the lower abdominal wall.', ['els-superficial-circumflex-iliac-vein', 'kh-veins-lower-limb']),
    'vein.external_pudendal': ('Tĩnh mạch thẹn ngoài nông dẫn máu từ da cơ quan sinh dục ngoài (bìu hoặc môi lớn).',
                               'The external pudendal veins drain the skin of the external genitalia (the scrotum or the labia majora).', ['els-external-pudendal-veins', 'kh-veins-lower-limb']),
    'vein.superficial_epigastric': ('Tĩnh mạch thượng vị nông dẫn máu từ thành bụng trước ở dưới mức rốn.',
                                    'The superficial epigastric vein drains the anterior abdominal wall below the level of the umbilicus.', ['rp-superficial-epigastric-vein', 'kh-veins-lower-limb']),
    'vein.small_saphenous': ('Tĩnh mạch hiển bé đi lên sau mắt cá ngoài rồi dọc mặt sau cẳng chân, dẫn máu từ lớp nông của bàn chân và cẳng chân.',
                             'The small saphenous vein ascends behind the lateral malleolus and along the back of the leg, draining the superficial tissues of the foot and leg.', [Y, O]),
}

# muscle -> artery (relation supplied_by): from the muscles' own cross-checked blood-supply facts
# (content/lower_limb_muscles/facts.json f.m.<muscle>.b; the builder takes that fact's sources)
LATER = set()      # vessels whose data is ready but whose curve is not in the model yet (none now)

SUPPLY = [
    ('gluteus_maximus', 'superior_gluteal'), ('gluteus_maximus', 'inferior_gluteal'), ('gluteus_medius', 'superior_gluteal'),
    ('gluteus_minimus', 'superior_gluteal'), ('tensor_fasciae_latae', 'superior_gluteal'), ('piriformis', 'superior_gluteal'),
    ('piriformis', 'inferior_gluteal'), ('superior_gemellus', 'inferior_gluteal'), ('quadratus_femoris', 'inferior_gluteal'),
    ('obturator_externus', 'obturator'), ('sartorius', 'femoral'), ('rectus_femoris', 'femoral'), ('vastus_lateralis', 'femoral'),
    ('vastus_medialis', 'femoral'), ('vastus_intermedius', 'femoral'), ('articularis_genus', 'femoral'), ('pectineus', 'obturator'), ('pectineus', 'medial_circumflex_femoral'),
    ('adductor_longus', 'obturator'), ('adductor_brevis', 'obturator'), ('adductor_magnus', 'obturator'), ('gracilis', 'obturator'),
    ('biceps_femoris', 'inferior_gluteal'), ('biceps_femoris', 'perforating'), ('short_head_of_biceps_femoris', 'perforating'),
    ('semitendinosus', 'inferior_gluteal'), ('semitendinosus', 'perforating'), ('semimembranosus', 'perforating'),
    ('tibialis_anterior', 'anterior_tibial'), ('extensor_digitorum_longus', 'anterior_tibial'), ('extensor_hallucis_longus', 'anterior_tibial'),
    ('fibularis_tertius', 'anterior_tibial'), ('fibularis_longus', 'fibular'), ('fibularis_brevis', 'fibular'),
    ('gastrocnemius', 'sural'), ('plantaris', 'sural'), ('soleus', 'sural'),
    ('soleus', 'posterior_tibial'), ('popliteus', 'popliteal'), ('tibialis_posterior', 'posterior_tibial'),
    ('flexor_digitorum_longus', 'posterior_tibial'), ('flexor_hallucis_longus', 'fibular'),
    ('extensor_digitorum_brevis', 'dorsalis_pedis'), ('extensor_hallucis_brevis', 'dorsalis_pedis'),
    ('abductor_hallucis', 'medial_plantar'), ('flexor_digitorum_brevis', 'medial_plantar'), ('flexor_hallucis_brevis', 'medial_plantar'),
    ('abductor_digiti_minimi', 'lateral_plantar'), ('quadratus_plantae', 'lateral_plantar'), ('flexor_digiti_minimi_brevis', 'lateral_plantar'),
    ('adductor_hallucis', 'deep_plantar_arch'), ('dorsal_interossei', 'dorsal_metatarsal'), ('plantar_interossei', 'plantar_metatarsal'),
]

# ---------------------------------------------------------------- landmarks (tools/vessels/landmarks.py)
# The books describe every vessel by "nguyên ủy, đường đi, tận cùng". An artery is marked where it leaves its parent
# (LINKS), a vein where it enters the vein it drains into (LINKS), each with the checked fact that says so; the tables
# below hold what LINKS cannot say.
# veins whose origin fact also says where the vein begins: vein -> the veins it continues from or is formed by
VEIN_BEGINS = {
    'vein.femoral': ['vein.popliteal'],
    'vein.popliteal': ['vein.anterior_tibial', 'vein.posterior_tibial'],
    'vein.posterior_tibial': ['vein.medial_plantar', 'vein.lateral_plantar'],
    'vein.medial_plantar': ['vein.plantar_venous_arch'],
    'vein.lateral_plantar': ['vein.plantar_venous_arch'],
    'vein.great_saphenous': ['vein.dorsal_venous_arch_foot'],
    'vein.small_saphenous': ['vein.dorsal_venous_arch_foot'],
}
# the fact that tells a vein's end, where it is not the origin fact
VEIN_END_FACT = {'vein.popliteal': 'function'}
# vessels formed by others joining them along their length (no single parent): the origin is marked around each junction
FORMED_BY = {
    'artery.genicular_anastomosis': ['artery.superior_medial_genicular', 'artery.superior_lateral_genicular', 'artery.inferior_medial_genicular',
                                     'artery.inferior_lateral_genicular', 'artery.descending_genicular', 'artery.lateral_circumflex_femoral',
                                     'artery.anterior_tibial_recurrent', 'artery.posterior_tibial_recurrent'],
    'vein.plantar_venous_arch': ['vein.plantar_metatarsal'],
}
# an arch whose two ends carry on as other veins (its origin fact names both): the two ends are its landmarks
ARCH_ENDS = {
    'vein.dorsal_venous_arch_foot': (('medial_end', 'đầu trong cung tĩnh mạch mu chân', 'medial end of the dorsal venous arch of the foot'),
                                     ('lateral_end', 'đầu ngoài cung tĩnh mạch mu chân', 'lateral end of the dorsal venous arch of the foot')),
}
# veins whose fact gives a place and no direction: marked along their whole length
WHOLE = {
    'vein.intercapitular_foot': ('between_metatarsal_heads', 'đoạn các tĩnh mạch gian chỏm giữa các chỏm xương đốt bàn chân',
                                 'intercapitular veins between the heads of the metatarsals'),
}
# (an artery whose parent is not in this model begins at its thickest end; where both ends are as thick, at the upper end)

# the named branches kept inside a vessel's part (BRANCHES): each one's checked fact, (vessel, branch id) -> (vi, en, sources).
# Y Hà Nội names all six: nhánh xuống, nhánh mũ mác, các nhánh gót (of both arteries), nhánh nông, các nhánh xuyên xa.
BRANCH_FACTS = {
    ('artery.lateral_circumflex_femoral', 'descending_branch'): (
        'Nhánh xuống của động mạch mũ đùi ngoài chạy xuống sau cơ thẳng đùi, cho nhánh tới cơ rộng ngoài và nối với động mạch gối trên ngoài.',
        'The descending branch of the lateral circumflex femoral artery descends behind rectus femoris, supplies vastus lateralis and anastomoses with the superior lateral genicular artery.',
        [Y, 'wp-lateral-circumflex-femoral-artery']),
    ('artery.posterior_tibial', 'circumflex_fibular_branch'): (
        'Nhánh mũ mác tách từ động mạch chày sau, vòng ra ngoài quanh cổ xương mác và nối với các mạch quanh khớp gối.',
        'The circumflex fibular branch arises from the posterior tibial artery, winds laterally around the neck of the fibula and anastomoses with the arteries around the knee.',
        [Y, 'wp-circumflex-fibular-artery']),
    ('artery.posterior_tibial', 'calcaneal_branches'): (
        'Các nhánh gót của động mạch chày sau đi tới mặt trong của gót.',
        'The calcaneal branches of the posterior tibial artery run to the medial side of the heel.', [Y, 'wp-posterior-tibial-artery']),
    ('artery.fibular', 'perforating_branch'): (
        'Nhánh xuyên của động mạch mác đi qua lỗ ở phần dưới màng gian cốt cẳng chân ra khu cẳng chân trước.',
        'The perforating branch of the fibular artery passes through the opening in the lower part of the interosseous membrane into the anterior compartment of the leg.',
        [Y, 'wp-interosseous-membrane-leg']),
    ('artery.fibular', 'calcaneal_branches'): (
        'Các nhánh gót của động mạch mác đi tới mặt ngoài của gót.',
        'The calcaneal branches of the fibular artery run to the lateral side of the heel.', [Y, 'wp-fibular-artery']),
    ('artery.medial_plantar', 'superficial_branch'): (
        'Nhánh nông của động mạch gan chân trong cho một nhánh chạy dọc bờ trong ngón chân cái.',
        'The superficial branch of the medial plantar artery sends a branch along the medial border of the great toe.', [Y, 'wp-medial-plantar-artery']),
}
# a branch that the vessel's own checked fact already describes: (vessel, branch id) -> that fact
BRANCH_SHOWS = {('artery.plantar_metatarsal', 'perforating_branches'): 'function'}

# places on a vessel's course that the books name: (vessel, id, vi, en, where, facts)
#   where: bone landmarks (the 20 mm of the vessel nearest them), or ('level', bone landmark): the 20 mm of the vessel at the
#          height of that landmark (a vessel that passes in front of or behind a malleolus: the stretch nearest the
#          landmark's point lies above the malleolus, where the vessel comes closer to the shaft), or ('before', muscle) /
#          ('under', muscle): the stretch of the vessel before it passes under the muscle, seen from the front, and the
#          stretch from there on
#   facts: 'origin' / 'function' / 'pulse' (the vessel's own checked facts) or a fact id; the place's COURSE_FACTS entry comes first
# VTT: động mạch đùi "trong tam giác đùi" then "trong ống cơ khép" (the canal begins where the sartorius crosses the artery);
# động mạch chày trước "vượt qua bờ trên màng gian cốt" (Y Hà Nội: there it lies medial to the neck of the fibula); động mạch
# mu chân "đến khoảng gian đốt bàn chân thứ nhất"; động mạch chày sau "sau mắt cá trong"; động mạch gan chân ngoài "đến nền
# xương đốt bàn V"; tĩnh mạch hiển lớn "trước mắt cá trong" and "trên bờ sau của mỏm trên lồi cầu trong xương đùi"; tĩnh mạch
# hiển bé "sau mắt cá ngoài". Y Hà Nội: the gluteal arteries leave the pelvis "qua khuyết ngồi lớn"; the obturator artery
# runs to the obturator foramen (the bone's own checked fact: through the obturator groove).
COURSE = [
    ('artery.femoral', 'femoral_triangle', 'đoạn động mạch đùi trong tam giác đùi', 'femoral artery in the femoral triangle',
     ('before', 'muscle.sartorius'), ['pulse']),
    ('artery.femoral', 'adductor_canal', 'đoạn động mạch đùi trong ống cơ khép', 'femoral artery in the adductor canal',
     ('under', 'muscle.sartorius'), []),
    ('artery.anterior_tibial', 'interosseous_membrane', 'đoạn động mạch chày trước vượt qua bờ trên màng gian cốt',
     'anterior tibial artery passing above the interosseous membrane', ['fibula.neck'], ['function']),
    ('artery.dorsalis_pedis', 'first_intermetatarsal_space', 'đoạn động mạch mu chân tới khoảng gian đốt bàn chân thứ nhất',
     'dorsalis pedis artery at the first intermetatarsal space', ['metatarsal_1.base', 'metatarsal_2.base'], ['function']),
    ('artery.posterior_tibial', 'behind_medial_malleolus', 'đoạn động mạch chày sau ở sau mắt cá trong',
     'posterior tibial artery behind the medial malleolus', ('level', 'tibia.medial_malleolus'), ['function', 'pulse']),
    ('artery.lateral_plantar', 'fifth_metatarsal_base', 'đoạn động mạch gan chân ngoài ở nền xương đốt bàn chân V',
     'lateral plantar artery at the base of the fifth metatarsal', ['metatarsal_5.base'], ['function']),
    ('artery.superior_gluteal', 'greater_sciatic_notch', 'đoạn động mạch mông trên qua khuyết ngồi lớn',
     'superior gluteal artery at the greater sciatic notch', ['hip_bone.greater_sciatic_notch'], ['function']),
    ('artery.inferior_gluteal', 'greater_sciatic_notch', 'đoạn động mạch mông dưới qua khuyết ngồi lớn',
     'inferior gluteal artery at the greater sciatic notch', ['hip_bone.greater_sciatic_notch'], ['function']),
    ('artery.obturator', 'obturator_groove', 'đoạn động mạch bịt qua rãnh bịt', 'obturator artery in the obturator groove',
     ['hip_bone.obturator_groove'], ['f.hip_bone.obturator_groove.passage', 'function']),
    ('vein.great_saphenous', 'front_of_medial_malleolus', 'đoạn tĩnh mạch hiển lớn ở trước mắt cá trong',
     'great saphenous vein in front of the medial malleolus', ('level', 'tibia.medial_malleolus'), ['function']),
    ('vein.great_saphenous', 'behind_medial_epicondyle', 'đoạn tĩnh mạch hiển lớn ở bờ sau mỏm trên lồi cầu trong xương đùi',
     'great saphenous vein behind the medial epicondyle of the femur', ['femur.medial_epicondyle'], []),
    ('vein.small_saphenous', 'behind_lateral_malleolus', 'đoạn tĩnh mạch hiển bé ở sau mắt cá ngoài',
     'small saphenous vein behind the lateral malleolus', ('level', 'fibula.lateral_malleolus'), ['function']),
]
# facts of the course places (two sources each)
COURSE_FACTS = {
    'femoral_triangle': ('Trong tam giác đùi, động mạch đùi nằm nông, giữa thần kinh đùi ở ngoài và tĩnh mạch đùi ở trong.',
                         'In the femoral triangle the femoral artery lies superficially, between the femoral nerve on its lateral side and the femoral vein on its medial side.',
                         [Y, 'tma-femoral-triangle']),
    'adductor_canal': ('Trong ống cơ khép, động mạch đùi đi cùng tĩnh mạch đùi và thần kinh hiển, được cơ may che phủ.',
                       'In the adductor canal the femoral artery runs with the femoral vein and the saphenous nerve, under cover of sartorius.',
                       [Y, 'tma-adductor-canal']),
    'behind_medial_epicondyle': ('Khi qua gối, tĩnh mạch hiển lớn nằm ở bờ sau mỏm trên lồi cầu trong xương đùi.',
                                 'At the knee the great saphenous vein lies on the posterior border of the medial epicondyle of the femur.',
                                 [V, 'wp-great-saphenous-vein']),
}
# where a pulse is felt (clinical facts on the artery's card and on the course place where it is felt): artery -> (id, vi, en, sources)
CLINICAL = {
    'artery.femoral': ('pulse', 'Có thể bắt mạch của động mạch đùi trong tam giác đùi, ở điểm cách đều gai chậu trước trên và khớp mu.',
                       'The femoral pulse can be palpated in the femoral triangle, midway between the anterior superior iliac spine and the pubic symphysis.',
                       ['wp-femoral-artery', 'tma-femoral-triangle', Y]),
    'artery.popliteal': ('pulse', 'Mạch của động mạch khoeo khó bắt vì động mạch nằm sâu trong hố khoeo; gấp nhẹ gối làm chùng mạc khoeo thì dễ bắt mạch hơn.',
                         'The popliteal pulse is difficult to palpate because the artery lies deep in the popliteal fossa; flexing the knee relaxes the popliteal fascia and makes the pulse easier to feel.',
                         ['wp-popliteal-artery', TA]),
    'artery.posterior_tibial': ('pulse', 'Có thể bắt mạch của động mạch chày sau ở sau mắt cá trong.',
                                'The posterior tibial pulse can be palpated behind the medial malleolus.', ['wp-posterior-tibial-artery', TA]),
    'artery.dorsalis_pedis': ('pulse', 'Có thể bắt mạch của động mạch mu chân trên mu chân, ngay phía ngoài gân cơ duỗi ngón chân cái dài.',
                              'The dorsalis pedis pulse can be palpated on the dorsum of the foot, just lateral to the tendon of extensor hallucis longus.',
                              ['wp-dorsalis-pedis-artery', TA]),
}


def _f(eid, what):
    return f'f.{MID}.{eid.replace(".", "_")}.{what}'


# vessel -> bone landmark or space, each on the checked fact that says it: (a, type, b, fact id)
RELATIONS = [
    ('artery.superior_gluteal', 'passes_through', 'space.greater_sciatic_foramen', _f('artery.superior_gluteal', 'function')),
    ('artery.inferior_gluteal', 'passes_through', 'space.greater_sciatic_foramen', _f('artery.inferior_gluteal', 'function')),
    ('artery.popliteal', 'passes_through', 'space.popliteal_fossa', _f('artery.popliteal', 'function')),
    ('vein.popliteal', 'passes_through', 'space.popliteal_fossa', _f('vein.popliteal', 'function')),
    ('artery.posterior_tibial', 'borders', 'tibia.medial_malleolus', _f('artery.posterior_tibial', 'function')),
    ('artery.lateral_plantar', 'borders', 'metatarsal_5.base', _f('artery.lateral_plantar', 'function')),
    ('vein.great_saphenous', 'borders', 'tibia.medial_malleolus', _f('vein.great_saphenous', 'function')),
    ('vein.great_saphenous', 'borders', 'femur.medial_epicondyle', _f('vein.great_saphenous', 'behind_medial_epicondyle')),
    ('vein.small_saphenous', 'borders', 'fibula.lateral_malleolus', _f('vein.small_saphenous', 'function')),
]


# ---------------------------------------------------------------- memory tips
# Real, circulating mnemonics only, each read in two sources (2026-12-22): the English words are quoted as they are in both
# views (the person's exception, 2026-12-16), with their meaning spelled out in Vietnamese (the schema of the trunk muscles'
# tips: an English tip and its Vietnamese twin). Every other vessel: the sources searched (TIPS_CHECKED).
def _pair(tid, subject, srcs, vi, en, why_vi, why_en, refers):
    en_tip = {'id': tid, 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['en'],
              'origin': {'type': 'circulating-en', 'label': 'Mẹo nhớ quốc tế', 'sources': [{'ref': s} for s in srcs], 'wording_copied': True},
              'text': {'vi': vi, 'en': en}, 'why': {'vi': why_vi, 'en': why_en}, 'refers_to': refers,
              'checked': {'vi_reader': None, 'status': 'checked'}}
    vi_tip = {'id': tid + '.vi', 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['vi'],
              'origin': {'type': 'adapted-vi', 'label': 'Mẹo nhớ', 'adapted_from': tid, 'sources': [{'ref': s} for s in srcs], 'wording_copied': False},
              'text': {'vi': vi}, 'why': {'vi': why_vi}, 'refers_to': refers, 'checked': {'vi_reader': None, 'status': 'checked'}}
    return [en_tip, vi_tip]


_NAVEL = (['tma-femoral-triangle', 'wp-anatomy-mnemonics'],
          '“NAVEL” (giữ nguyên tiếng Anh): các thành phần trong tam giác đùi, từ ngoài vào trong. Nerve (thần kinh đùi), Artery (động mạch đùi), Vein (tĩnh mạch đùi), Empty space (khoảng trống), Lymph nodes (hạch bạch huyết).',
          'NAVEL: the contents of the femoral triangle from lateral to medial. Femoral Nerve, femoral Artery, femoral Vein, Empty space, Lymph nodes.',
          'Các chữ cái giữ đúng thứ tự: thần kinh đùi nằm ngoài cùng, động mạch đùi nằm giữa thần kinh và tĩnh mạch.',
          'The letters keep the order: the femoral nerve is the most lateral, and the artery lies between the nerve and the vein.')
_SAVNB = (['wp-anatomy-mnemonics', 'tma-popliteal-fossa'],
          '“Serve And Volley Next Ball” (giữ nguyên tiếng Anh): hố khoeo từ trong ra ngoài. Semimembranosus và semitendinosus (cơ bán màng và cơ bán gân), Artery (động mạch khoeo), Vein (tĩnh mạch khoeo), Nerve (thần kinh chày), Biceps femoris (cơ nhị đầu đùi).',
          'Serve And Volley Next Ball: the popliteal fossa from medial to lateral. Semimembranosus and semitendinosus, popliteal Artery, popliteal Vein, tibial Nerve, Biceps femoris.',
          'Các chữ cái đầu giữ đúng thứ tự từ trong ra ngoài.', 'The first letters keep the order from medial to lateral.')
_TDH = (['tma-tarsal-tunnel', 'wp-anatomy-mnemonics'],
        '“Tom, Dick And Very Nervous Harry” (giữ nguyên tiếng Anh): các thành phần sau mắt cá trong, từ trước ra sau. Tibialis posterior (cơ chày sau), flexor Digitorum longus (cơ gấp các ngón chân dài), Artery (động mạch chày sau), Vein (tĩnh mạch chày sau), Nerve (thần kinh chày), flexor Hallucis longus (cơ gấp ngón chân cái dài).',
        'Tom, Dick And Very Nervous Harry: behind the medial malleolus, from front to back. Tibialis posterior, flexor Digitorum longus, posterior tibial Artery, posterior tibial Vein, tibial Nerve, flexor Hallucis longus.',
        'Các chữ cái đầu giữ đúng thứ tự các thành phần.', 'The initials keep the structures in order.')


def tips():
    return {
        'artery.femoral': _pair('artery.femoral.r1', 'artery.femoral', *_NAVEL, [_f('artery.femoral', 'femoral_triangle')]),
        'vein.femoral': _pair('vein.femoral.r1', 'vein.femoral', *_NAVEL, [_f('artery.femoral', 'femoral_triangle')]),
        'artery.popliteal': _pair('artery.popliteal.r1', 'artery.popliteal', *_SAVNB, [_f('artery.popliteal', 'function')]),
        'vein.popliteal': _pair('vein.popliteal.r1', 'vein.popliteal', *_SAVNB, [_f('vein.popliteal', 'function')]),
        'artery.posterior_tibial': _pair('artery.posterior_tibial.r1', 'artery.posterior_tibial', *_TDH, [_f('artery.posterior_tibial', 'function')]),
        'vein.posterior_tibial': _pair('vein.posterior_tibial.r1', 'vein.posterior_tibial', *_TDH, [_f('vein.posterior_tibial', 'origin')]),
    }

# a page listed once that could not be read from here (it answers with a robot check): no fact cites it any more, and
# build_content.py takes its record out of content/sources.json
DROPPED_SOURCES = ['sp-anterolateral-abdominal-wall-veins']

SOURCES = [
    {'id': Y, 'title': 'Mạch máu chi trên và mạch máu chi dưới (Giải phẫu Y Hà Nội)', 'publisher': 'testyhoc.vn',
     'url': 'https://testyhoc.vn/mach-mau-chi-tren-va-mach-mau-chi-duoi', 'lang': 'vi'},
    {'id': TA, 'title': 'Arterial Supply to the Lower Limb', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/lower-limb/vessels/arterial-supply/'},
    {'id': TV, 'title': 'Venous Drainage of the Lower Limb', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/lower-limb/vessels/venous-drainage/'},
    {'id': O, 'title': 'Anatomy and Physiology 2e, 20.5 Circulatory pathways (OpenStax)', 'publisher': 'OpenStax',
     'url': 'https://openstax.org/books/anatomy-and-physiology-2e/pages/20-5-circulatory-pathways', 'licence': 'CC BY 4.0'},
    {'id': UA, 'title': 'Arteries of the lower limb (anatomy tables)', 'publisher': 'University of Arkansas for Medical Sciences',
     'url': 'https://medicine.uams.edu/neuroscience/education/medical-school-courses/human-structure-module/anatomy-tables/artery-tables/arteries-of-the-lower-limb/'},
    {'id': UV, 'title': 'Selected veins of the lower limb (anatomy tables)', 'publisher': 'University of Arkansas for Medical Sciences',
     'url': 'https://medicine.uams.edu/neurobiology/education/medical-school-courses/human-structure-module/anatomy-tables/vein-tables/selected-veins-of-the-lower-limb'},
    {'id': RP, 'title': 'Venous drainage of the foot', 'publisher': 'Radiopaedia', 'url': 'https://radiopaedia.org/articles/venous-drainage-of-the-foot'},
    {'id': 'els-genicular-veins', 'title': 'Genicular veins (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/veins/genicular-veins-left/24538'},
    {'id': 'els-intercapitular-veins-foot', 'title': 'Intercapitular veins of foot (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/veins/intercapitular-veins-of-foot-left/23350'},
    {'id': 'els-external-pudendal-veins', 'title': 'External pudendal veins (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/veins/external-pudendal-veins/25232'},
    {'id': 'els-lateral-circumflex-femoral-veins', 'title': 'Lateral circumflex femoral veins (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://elsevier.com/resources/anatomy/cardiovascular-system/veins/lateral-circumflex-femoral-veins-right/19295'},
    {'id': 'els-plantar-digital-arteries', 'title': 'Plantar digital arteries (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/arteries/plantar-digital-arteries/22589'},
    {'id': 'imaios-common-plantar-digital-arteries', 'title': 'Common plantar digital arteries (IMAIOS e-Anatomy)', 'publisher': 'IMAIOS',
     'url': 'https://www.imaios.cn/en/e-anatomy/anatomical-structures/common-plantar-digital-arteries-116806088'},
    {'id': 'els-medial-circumflex-femoral-veins', 'title': 'Medial circumflex femoral veins (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/veins/medial-circumflex-femoral-veins-right/17427'},
    {'id': 'els-plantar-digital-veins', 'title': 'Plantar digital veins (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://elsevier.com/resources/anatomy/cardiovascular-system/veins/plantar-digital-veins-right/18730'},
    {'id': 'els-anterior-lateral-malleolar-artery', 'title': 'Anterior lateral malleolar artery (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/arteries/anterior-lateral-malleolar-artery-left/19537'},
    {'id': 'els-medial-tarsal-arteries', 'title': 'Medial tarsal arteries (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/arteries/medial-tarsal-arteries-left/23189'},
    {'id': 'els-superficial-circumflex-iliac-vein', 'title': 'Superficial circumflex iliac vein (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/veins/superficial-circumflex-iliac-vein/20241'},
    {'id': 'els-perforating-femoral-arteries', 'title': 'Perforating femoral arteries (Elsevier Complete Anatomy)', 'publisher': 'Elsevier',
     'url': 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/arteries/perforating-femoral-arteries/17942'},
    {'id': 'kh-veins-lower-limb', 'title': 'Veins of the lower limb (Kenhub)', 'publisher': 'Kenhub',
     'url': 'https://www.kenhub.com/en/library/anatomy/veins-of-the-lower-limb'},
    {'id': 'rp-superficial-epigastric-vein', 'title': 'Superficial epigastric vein', 'publisher': 'Radiopaedia',
     'url': 'https://radiopaedia.org/articles/superficial-epigastric-vein'},
    {'id': 'tma-adductor-canal', 'title': 'The Adductor Canal', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/lower-limb/areas/adductor-canal/'},
]
# the Wikipedia article of each vessel: id -> page title
WP = {
    'wp-femoral-artery': 'Femoral artery', 'wp-superficial-epigastric-artery': 'Superficial epigastric artery',
    'wp-superficial-external-pudendal-artery': 'Superficial external pudendal artery',
    'wp-deep-external-pudendal-artery': 'Deep external pudendal artery', 'wp-deep-femoral-artery': 'Deep femoral artery',
    'wp-lateral-circumflex-femoral-artery': 'Lateral circumflex femoral artery', 'wp-perforating-arteries': 'Perforating arteries',
    'wp-popliteal-artery': 'Popliteal artery', 'wp-descending-genicular-artery': 'Descending genicular artery', 'wp-medial-superior-genicular-artery': 'Medial superior genicular artery',
    'wp-lateral-superior-genicular-artery': 'Lateral superior genicular artery', 'wp-middle-genicular-artery': 'Middle genicular artery', 'wp-sural-arteries': 'Sural arteries',
    'wp-medial-inferior-genicular-artery': 'Medial inferior genicular artery',
    'wp-lateral-inferior-genicular-artery': 'Lateral inferior genicular artery', 'wp-patellar-network': 'Patellar network',
    'wp-anterior-tibial-artery': 'Anterior tibial artery', 'wp-dorsalis-pedis-artery': 'Dorsalis pedis artery',
    'wp-lateral-tarsal-artery': 'Lateral tarsal artery', 'wp-arcuate-artery-of-the-foot': 'Arcuate artery of the foot',
    'wp-dorsal-metatarsal-arteries': 'Dorsal metatarsal arteries', 'wp-dorsal-digital-arteries-of-foot': 'Dorsal digital arteries of foot',
    'wp-deep-plantar-artery': 'Deep plantar artery', 'wp-posterior-tibial-artery': 'Posterior tibial artery',
    'wp-fibular-artery': 'Fibular artery', 'wp-medial-plantar-artery': 'Medial plantar artery',
    'wp-lateral-plantar-artery': 'Lateral plantar artery', 'wp-plantar-arch': 'Plantar arch',
    'wp-plantar-metatarsal-arteries': 'Plantar metatarsal arteries', 'wp-superior-gluteal-artery': 'Superior gluteal artery',
    'wp-inferior-gluteal-artery': 'Inferior gluteal artery', 'wp-obturator-artery': 'Obturator artery',
    'wp-femoral-vein': 'Femoral vein', 'wp-deep-femoral-vein': 'Deep femoral vein', 'wp-popliteal-vein': 'Popliteal vein',
    'wp-anterior-tibial-vein': 'Anterior tibial vein', 'wp-posterior-tibial-vein': 'Posterior tibial vein',
    'wp-fibular-veins': 'Fibular veins', 'wp-plantar-venous-arch': 'Plantar venous arch',
    'wp-plantar-metatarsal-veins': 'Plantar metatarsal veins', 'wp-plantar-digital-veins': 'Plantar digital veins',
    'wp-superior-gluteal-veins': 'Superior gluteal veins', 'wp-inferior-gluteal-veins': 'Inferior gluteal veins',
    'wp-dorsal-digital-veins-of-the-foot': 'Dorsal digital veins of the foot', 'wp-great-saphenous-vein': 'Great saphenous vein',
    'wp-small-saphenous-vein': 'Small saphenous vein',
    'wp-superficial-circumflex-iliac-artery': 'Superficial circumflex iliac artery',
    'wp-superficial-circumflex-iliac-vein': 'Superficial circumflex iliac vein',
    'wp-anterior-tibial-recurrent-artery': 'Anterior tibial recurrent artery',
    'wp-posterior-tibial-recurrent-artery': 'Posterior tibial recurrent artery',
    'wp-anterior-medial-malleolar-artery': 'Anterior medial malleolar artery',
    'wp-anterior-lateral-malleolar-artery': 'Anterior lateral malleolar artery',
    'wp-medial-tarsal-arteries': 'Medial tarsal arteries', 'wp-circumflex-fibular-artery': 'Circumflex fibular artery',
}
SOURCES += [{'id': k, 'title': v + ' (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/' + v.replace(' ', '_')}
            for k, v in WP.items()]

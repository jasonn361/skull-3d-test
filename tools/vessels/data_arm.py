"""Arm vessels: names, groups, facts, relations (phase H, vessels step 2, 2026-12-22).

Grouping, headings and Vietnamese names follow the VTT lecture first (Bài giảng Giải phẫu, ĐH Võ Trường Toản, book pages
167 to 173, read as page pictures; names and headings only, no copied text):
  7.2.3 Mạch máu chi trên
    Động mạch chi trên: Động mạch nách, Động mạch cánh tay, Động mạch trụ, Động mạch quay (each section: the artery, then
            its "nhánh bên"; the superficial palmar arch closes the ulnar artery's section, the deep one the radial's)
    Tĩnh mạch chi trên: các tĩnh mạch sâu ("đi kèm theo động mạch cùng tên"), các tĩnh mạch nông (đầu, nền, giữa khuỷu)
A sub-group carries VTT's section title as it stands, so it has the same name as the artery inside it (the
coordinator's call, 2026-12-22: no words added to a textbook title).
The Y Hà Nội chapter "Mạch máu chi trên và mạch máu chi dưới" (testyhoc.vn) fills in where VTT is silent: the branches of
the deep artery of the arm, the interosseous arteries, the arteries of the fingers. Where the two books name a vessel
differently VTT's name is the name and Y Hà Nội's is "còn gọi": động mạch cùng vai ngực (động mạch ngực – cùng vai), động
mạch quặt ngược gian cốt (động mạch gian cốt quặt ngược), cung động mạch gan tay nông and sâu (cung gan tay nông, cung
gan tay sâu).
Two sets of small veins of the hand have no Vietnamese book name yet and carry a pattern name marked draft (the
person's choice for the ligaments, 2026-12-21): các tĩnh mạch mu ngón tay, các tĩnh mạch gian chỏm.
English and Latin: Terminologia Anatomica (TA98), with the names in common use as alternates (TA98's medial collateral
artery is the "middle collateral artery" of the clinical books); TA98 has no term for the deep veins of the arm, for the
first dorsal metacarpal artery alone and for the dorsal digital veins of the hand.

Facts, each from two independent sources that agree (ids in content/sources.json):
  V    vtt-bai-giang-giai-phau-2026 (the VTT lecture)      Y   tyh-mach-mau-chi (the Y Hà Nội chapter)
  TA   tma-upper-limb-arteries   TV  tma-upper-limb-veins   O   openstax-ap2e-circulatory-pathways (20.5)
  UA   uams-arteries-upper-limb  UV  uams-veins-upper-limb  SP  sp-upper-limb-veins (StatPearls)
  the Wikipedia article of each vessel (wp-...), Radiopaedia, Kenhub, and Elsevier Complete Anatomy pages for the deep
  veins and the small vessels of the hand.
Where sources differ the point is left out: whether the first dorsal metacarpal artery leaves the radial artery before
or between the heads of the first dorsal interosseous, into which vein the cephalic vein empties (StatPearls alone says
the subclavian), how many valves a vein has.
Vessels the textbooks name that Z-Anatomy has no curve for, or has in another place, are drawn in routes_arm.py (DRAWN;
the course each follows is given there): động mạch ngực trên, the clavicular, acromial and deltoid branches of the
thoracoacromial artery, the deltoid branch of the deep artery of the arm, the anterior and posterior interosseous
arteries, the perforating branches of the deep palmar arch, and the deep veins that go with them. Left out, with the
reason: the nutrient arteries of the humerus, radius and ulna (they enter the bone; the bone's own nutrient foramen
shows them) and the variants (động mạch cánh tay nông, tĩnh mạch đầu phụ), which are not the usual course.
"""

MID = 'upper_limb_vessels'
BONE_REGION = 'upper_limb'
MUSCLE_CARDS = ['content/upper_limb_muscles/cards.json', 'content/back_muscles/cards.json']
MUSCLE_FACTS = ['content/upper_limb_muscles/facts.json', 'content/back_muscles/facts.json']
MUSCLE_FACT = 'f.upper_limb_muscles.{}.blood'         # (a muscle's checked blood-supply fact; build_content.py)
MUSCLE_FACT_OF = {'latissimus_dorsi': 'f.latissimus_dorsi.blood'}
MUSCLE_REGION = 'upper_limb_muscles'      # (tools/vessels/landmarks.py: the muscle that covers a vessel)
TREE_LABEL = {'vi': 'Mạch máu chi trên', 'en': 'Vessels of the upper limb'}
REGION_NODE = ('v_upper_limb', {'vi': 'Chi trên', 'en': 'Upper limb'})
AFTER = ('upper_limb_muscles', 'upper_limb_ligaments', 'upper_limb_nerves')
GROUP_HOME = 'arm'
TEXTBOOK = ('VTT 7.2.3 Mạch máu chi trên (book pages 167 to 173); Y Hà Nội, Mạch máu chi trên và mạch máu chi dưới, '
            '1 Mạch máu chi trên; TA98 arteries and veins of the upper limb')
TIPS_CHECKED = ['wp-anatomy-mnemonics', 'tma-upper-limb-arteries', 'tma-upper-limb-veins']
LICENCE_NOTE = 'Vessels: Z-Anatomy centre lines and radii, tubes rebuilt (tools/vessels).'

V, Y, O = 'vtt-bai-giang-giai-phau-2026', 'tyh-mach-mau-chi', 'openstax-ap2e-circulatory-pathways'
TA, TV = 'tma-upper-limb-arteries', 'tma-upper-limb-veins'
UA, UV = 'uams-arteries-upper-limb', 'uams-veins-upper-limb'
SP, RPV, RPH = 'sp-upper-limb-veins', 'rp-axillary-vein', 'rp-arterial-supply-hand'
KHA, KHB = 'kh-axillary-vein', 'kh-brachial-vein'

# textbook headings: (id, vi, en, Latin or None, members: group ids or vessel ids)
GROUPS = [
    ('v_ul_arteries', 'động mạch chi trên', 'arteries of the upper limb', 'arteriae membri superioris',
     ['v_ul_axillary', 'v_ul_brachial', 'v_ul_ulnar', 'v_ul_radial']),
    # VTT: động mạch nách; the six branches in the order they leave it, the subscapular artery's own two after it
    ('v_ul_axillary', 'động mạch nách', 'axillary artery', None,
     ['artery.axillary', 'artery.superior_thoracic', 'artery.thoracoacromial', 'artery.lateral_thoracic', 'artery.subscapular',
      'artery.circumflex_scapular', 'artery.thoracodorsal', 'artery.anterior_circumflex_humeral', 'artery.posterior_circumflex_humeral']),
    # VTT: động mạch cánh tay; nhánh bên: cánh tay sâu (its two terminal branches after it, Y Hà Nội), bên trụ trên, bên trụ dưới
    ('v_ul_brachial', 'động mạch cánh tay', 'brachial artery', None,
     ['artery.brachial', 'artery.deep_brachial', 'artery.middle_collateral', 'artery.radial_collateral',
      'artery.superior_ulnar_collateral', 'artery.inferior_ulnar_collateral']),
    # VTT: động mạch trụ, with the superficial palmar arch and what comes from it
    ('v_ul_ulnar', 'động mạch trụ', 'ulnar artery', None,
     ['artery.ulnar', 'artery.ulnar_recurrent', 'artery.common_interosseous', 'artery.anterior_interosseous', 'artery.posterior_interosseous',
      'artery.recurrent_interosseous', 'artery.superficial_palmar_arch', 'artery.common_palmar_digital', 'artery.proper_palmar_digital']),
    # VTT: động mạch quay, with the deep palmar arch and what comes from it
    ('v_ul_radial', 'động mạch quay', 'radial artery', None,
     ['artery.radial', 'artery.radial_recurrent', 'artery.first_dorsal_metacarpal', 'artery.princeps_pollicis', 'artery.radialis_indicis',
      'artery.deep_palmar_arch', 'artery.palmar_metacarpal', 'artery.dorsal_metacarpal', 'artery.dorsal_digital_hand']),
    ('v_ul_veins', 'tĩnh mạch chi trên', 'veins of the upper limb', 'venae membri superioris',
     ['v_ul_deep_veins', 'v_ul_superficial_veins']),
    # VTT: "đi kèm theo động mạch cùng tên": in the arteries' order
    ('v_ul_deep_veins', 'các tĩnh mạch sâu', 'deep veins of the upper limb', 'venae profundae membri superioris',
     ['vein.axillary', 'vein.thoracoacromial', 'vein.lateral_thoracic', 'vein.subscapular', 'vein.circumflex_scapular', 'vein.thoracodorsal',
      'vein.anterior_circumflex_humeral', 'vein.posterior_circumflex_humeral', 'vein.brachial', 'vein.deep_brachial', 'vein.radial', 'vein.ulnar',
      'vein.anterior_interosseous', 'vein.posterior_interosseous', 'vein.deep_palmar_arch', 'vein.palmar_metacarpal',
      'vein.superficial_palmar_arch', 'vein.palmar_digital']),
    # VTT: tĩnh mạch đầu, tĩnh mạch nền, tĩnh mạch giữa khuỷu; then the others from the forearm to the fingers
    ('v_ul_superficial_veins', 'các tĩnh mạch nông', 'superficial veins of the upper limb', 'venae superficiales membri superioris',
     ['vein.cephalic', 'vein.basilic', 'vein.median_cubital', 'vein.median_antebrachial', 'vein.dorsal_venous_network_hand',
      'vein.dorsal_metacarpal', 'vein.dorsal_digital_hand', 'vein.intercapitular_hand']),
]

# the group cards: what the textbook says under the heading (two sources)
GROUP_FACTS = {
    'v_ul_arteries': ({'vi': 'Động mạch nách, động mạch cánh tay, động mạch quay, động mạch trụ và các nhánh của những động mạch này cấp máu cho chi trên.',
                       'en': 'The upper limb is supplied by the axillary, brachial, radial and ulnar arteries and their branches.'}, [V, TA]),
    'v_ul_axillary': ({'vi': 'Động mạch nách có sáu nhánh: động mạch ngực trên, động mạch cùng vai ngực, động mạch ngực ngoài, động mạch dưới vai, động mạch mũ cánh tay trước và động mạch mũ cánh tay sau.',
                       'en': 'The axillary artery has six branches: the superior thoracic, thoracoacromial, lateral thoracic, subscapular, anterior circumflex humeral and posterior circumflex humeral arteries.'}, [V, Y, UA]),
    'v_ul_brachial': ({'vi': 'Động mạch cánh tay tách ra động mạch cánh tay sâu, động mạch bên trụ trên và động mạch bên trụ dưới, rồi chia thành động mạch quay và động mạch trụ.',
                       'en': 'The brachial artery gives off the deep artery of arm and the superior and inferior ulnar collateral arteries, then divides into the radial and ulnar arteries.'}, [V, Y, UA]),
    'v_ul_ulnar': ({'vi': 'Động mạch trụ tách ra động mạch quặt ngược trụ, động mạch gian cốt chung, nhánh gan cổ tay, nhánh mu cổ tay và nhánh gan tay sâu, rồi tạo nên cung động mạch gan tay nông.',
                    'en': 'The ulnar artery gives off the ulnar recurrent and common interosseous arteries and the palmar carpal, dorsal carpal and deep palmar branches, then forms the superficial palmar arch.'}, [V, Y, UA]),
    'v_ul_radial': ({'vi': 'Động mạch quay tách ra động mạch quặt ngược quay, nhánh gan cổ tay, nhánh gan tay nông, nhánh mu cổ tay, động mạch mu đốt bàn tay thứ nhất, động mạch chính ngón cái và động mạch quay ngón trỏ, rồi trở thành cung động mạch gan tay sâu.',
                     'en': 'The radial artery gives off the radial recurrent artery, the palmar carpal, superficial palmar and dorsal carpal branches, the first dorsal metacarpal artery, the princeps pollicis and the radialis indicis, then becomes the deep palmar arch.'}, [V, UA]),
    'v_ul_veins': ({'vi': 'Máu của chi trên trở về tĩnh mạch dưới đòn theo các tĩnh mạch sâu và các tĩnh mạch nông.',
                    'en': 'The blood of the upper limb returns to the subclavian vein through the deep veins and the superficial veins.'}, [V, TV, 'wp-axillary-vein']),
    'v_ul_deep_veins': ({'vi': 'Các tĩnh mạch sâu đi kèm động mạch và mang cùng tên với động mạch.',
                         'en': 'The deep veins accompany the arteries and share their names.'}, [V, Y, TV]),
    'v_ul_superficial_veins': ({'vi': 'Các tĩnh mạch nông chạy ngay dưới da; các tĩnh mạch nông quan trọng là tĩnh mạch đầu, tĩnh mạch nền và tĩnh mạch giữa khuỷu.',
                                'en': 'The superficial veins run just beneath the skin; the important ones are the cephalic, basilic and median cubital veins.'}, [V, Y, TV]),
}

# vessel: (vi, [còn gọi], en, [English alternates], Latin TA98 or None, home, draft VI name)
NAMES = {
    'artery.axillary': ('động mạch nách', [], 'axillary artery', [], 'arteria axillaris', 'shoulder', False),
    'artery.superior_thoracic': ('động mạch ngực trên', [], 'superior thoracic artery', [], 'a. thoracica superior', 'shoulder', False),
    'artery.thoracoacromial': ('động mạch cùng vai ngực', ['động mạch ngực – cùng vai'], 'thoracoacromial artery', ['thoraco-acromial artery', 'acromiothoracic artery'], 'a. thoracoacromialis', 'shoulder', False),
    'artery.lateral_thoracic': ('động mạch ngực ngoài', [], 'lateral thoracic artery', [], 'a. thoracica lateralis', 'shoulder', False),
    'artery.subscapular': ('động mạch dưới vai', [], 'subscapular artery', [], 'a. subscapularis', 'shoulder', False),
    'artery.circumflex_scapular': ('động mạch mũ vai', [], 'circumflex scapular artery', ['scapular circumflex artery'], 'a. circumflexa scapulae', 'shoulder', False),
    'artery.thoracodorsal': ('động mạch ngực lưng', [], 'thoracodorsal artery', [], 'a. thoracodorsalis', 'shoulder', False),
    'artery.anterior_circumflex_humeral': ('động mạch mũ cánh tay trước', [], 'anterior circumflex humeral artery', ['anterior humeral circumflex artery'], 'a. circumflexa humeri anterior', 'shoulder', False),
    'artery.posterior_circumflex_humeral': ('động mạch mũ cánh tay sau', [], 'posterior circumflex humeral artery', ['posterior humeral circumflex artery'], 'a. circumflexa humeri posterior', 'shoulder', False),
    'artery.brachial': ('động mạch cánh tay', [], 'brachial artery', [], 'arteria brachialis', 'arm', False),
    'artery.deep_brachial': ('động mạch cánh tay sâu', [], 'deep artery of arm', ['profunda brachii artery', 'deep brachial artery'], 'a. profunda brachii', 'arm', False),
    'artery.middle_collateral': ('động mạch bên giữa', [], 'medial collateral artery', ['middle collateral artery'], 'a. collateralis media', 'arm', False),
    'artery.radial_collateral': ('động mạch bên quay', [], 'radial collateral artery', [], 'a. collateralis radialis', 'arm', False),
    'artery.superior_ulnar_collateral': ('động mạch bên trụ trên', [], 'superior ulnar collateral artery', [], 'a. collateralis ulnaris superior', 'arm', False),
    'artery.inferior_ulnar_collateral': ('động mạch bên trụ dưới', [], 'inferior ulnar collateral artery', [], 'a. collateralis ulnaris inferior', 'arm', False),
    'artery.ulnar': ('động mạch trụ', [], 'ulnar artery', [], 'arteria ulnaris', 'forearm', False),
    'artery.ulnar_recurrent': ('động mạch quặt ngược trụ', [], 'ulnar recurrent artery', [], 'a. recurrens ulnaris', 'forearm', False),
    'artery.common_interosseous': ('động mạch gian cốt chung', [], 'common interosseous artery', [], 'a. interossea communis', 'forearm', False),
    'artery.anterior_interosseous': ('động mạch gian cốt trước', [], 'anterior interosseous artery', [], 'a. interossea anterior', 'forearm', False),
    'artery.posterior_interosseous': ('động mạch gian cốt sau', [], 'posterior interosseous artery', [], 'a. interossea posterior', 'forearm', False),
    'artery.recurrent_interosseous': ('động mạch quặt ngược gian cốt', ['động mạch gian cốt quặt ngược'], 'recurrent interosseous artery', ['interosseous recurrent artery'], 'a. interossea recurrens', 'forearm', False),
    'artery.superficial_palmar_arch': ('cung động mạch gan tay nông', ['cung gan tay nông'], 'superficial palmar arch', [], 'arcus palmaris superficialis', 'hand', False),
    'artery.common_palmar_digital': ('các động mạch gan ngón tay chung', [], 'common palmar digital arteries', [], 'aa. digitales palmares communes', 'hand', False),
    'artery.proper_palmar_digital': ('các động mạch gan ngón tay riêng', [], 'proper palmar digital arteries', [], 'aa. digitales palmares propriae', 'hand', False),
    'artery.radial': ('động mạch quay', [], 'radial artery', [], 'arteria radialis', 'forearm', False),
    'artery.radial_recurrent': ('động mạch quặt ngược quay', [], 'radial recurrent artery', [], 'a. recurrens radialis', 'forearm', False),
    'artery.first_dorsal_metacarpal': ('động mạch mu đốt bàn tay thứ nhất', [], 'first dorsal metacarpal artery', [], None, 'hand', False),
    'artery.princeps_pollicis': ('động mạch chính ngón cái', [], 'princeps pollicis artery', [], 'a. princeps pollicis', 'hand', False),
    'artery.radialis_indicis': ('động mạch quay ngón trỏ', [], 'radialis indicis artery', ['radial artery of index finger'], 'a. radialis indicis', 'hand', False),
    'artery.deep_palmar_arch': ('cung động mạch gan tay sâu', ['cung gan tay sâu'], 'deep palmar arch', [], 'arcus palmaris profundus', 'hand', False),
    'artery.palmar_metacarpal': ('các động mạch gan đốt bàn tay', [], 'palmar metacarpal arteries', [], 'aa. metacarpales palmares', 'hand', False),
    'artery.dorsal_metacarpal': ('các động mạch mu đốt bàn tay', [], 'dorsal metacarpal arteries', [], 'aa. metacarpales dorsales', 'hand', False),
    'artery.dorsal_digital_hand': ('các động mạch mu ngón tay', [], 'dorsal digital arteries of hand', [], 'aa. digitales dorsales', 'hand', False),
    'vein.axillary': ('tĩnh mạch nách', [], 'axillary vein', [], 'vena axillaris', 'shoulder', False),
    'vein.thoracoacromial': ('tĩnh mạch cùng vai ngực', [], 'thoracoacromial vein', ['thoraco-acromial vein'], 'v. thoracoacromialis', 'shoulder', False),
    'vein.lateral_thoracic': ('tĩnh mạch ngực ngoài', [], 'lateral thoracic vein', [], 'v. thoracica lateralis', 'shoulder', False),
    'vein.subscapular': ('tĩnh mạch dưới vai', [], 'subscapular vein', [], 'v. subscapularis', 'shoulder', False),
    'vein.circumflex_scapular': ('tĩnh mạch mũ vai', [], 'circumflex scapular vein', ['scapular circumflex vein'], 'v. circumflexa scapulae', 'shoulder', False),
    'vein.thoracodorsal': ('tĩnh mạch ngực lưng', [], 'thoracodorsal vein', [], 'v. thoracodorsalis', 'shoulder', False),
    'vein.anterior_circumflex_humeral': ('tĩnh mạch mũ cánh tay trước', [], 'anterior circumflex humeral vein', ['anterior humeral circumflex vein'], 'v. circumflexa humeri anterior', 'shoulder', False),
    'vein.posterior_circumflex_humeral': ('tĩnh mạch mũ cánh tay sau', [], 'posterior circumflex humeral vein', ['posterior humeral circumflex vein'], 'v. circumflexa humeri posterior', 'shoulder', False),
    'vein.brachial': ('các tĩnh mạch cánh tay', [], 'brachial veins', [], 'vv. brachiales', 'arm', False),
    'vein.deep_brachial': ('các tĩnh mạch cánh tay sâu', [], 'deep veins of arm', ['deep brachial veins', 'profunda brachii veins'], None, 'arm', False),
    'vein.radial': ('các tĩnh mạch quay', [], 'radial veins', [], 'vv. radiales', 'forearm', False),
    'vein.ulnar': ('các tĩnh mạch trụ', [], 'ulnar veins', [], 'vv. ulnares', 'forearm', False),
    'vein.anterior_interosseous': ('các tĩnh mạch gian cốt trước', [], 'anterior interosseous veins', [], 'vv. interosseae anteriores', 'forearm', False),
    'vein.posterior_interosseous': ('các tĩnh mạch gian cốt sau', [], 'posterior interosseous veins', [], 'vv. interosseae posteriores', 'forearm', False),
    'vein.deep_palmar_arch': ('cung tĩnh mạch gan tay sâu', [], 'deep venous palmar arch', ['deep palmar venous arch'], 'arcus venosus palmaris profundus', 'hand', False),
    'vein.palmar_metacarpal': ('các tĩnh mạch gan đốt bàn tay', [], 'palmar metacarpal veins', [], 'vv. metacarpales palmares', 'hand', False),
    'vein.superficial_palmar_arch': ('cung tĩnh mạch gan tay nông', [], 'superficial venous palmar arch', ['superficial palmar venous arch'], 'arcus venosus palmaris superficialis', 'hand', False),
    'vein.palmar_digital': ('các tĩnh mạch gan ngón tay', [], 'palmar digital veins', [], 'vv. digitales palmares', 'hand', False),
    'vein.cephalic': ('tĩnh mạch đầu', [], 'cephalic vein', [], 'v. cephalica', 'arm', False),
    'vein.basilic': ('tĩnh mạch nền', [], 'basilic vein', [], 'v. basilica', 'arm', False),
    'vein.median_cubital': ('tĩnh mạch giữa khuỷu', [], 'median cubital vein', [], 'v. mediana cubiti', 'forearm', False),
    'vein.median_antebrachial': ('tĩnh mạch giữa cẳng tay', [], 'median antebrachial vein', ['median vein of forearm'], 'v. mediana antebrachii', 'forearm', False),
    'vein.dorsal_venous_network_hand': ('mạng lưới tĩnh mạch mu tay', [], 'dorsal venous network of hand', [], 'rete venosum dorsale manus', 'hand', False),
    'vein.dorsal_metacarpal': ('các tĩnh mạch mu đốt bàn tay', [], 'dorsal metacarpal veins', [], 'vv. metacarpales dorsales', 'hand', False),
    'vein.dorsal_digital_hand': ('các tĩnh mạch mu ngón tay', [], 'dorsal digital veins of hand', [], None, 'hand', True),
    'vein.intercapitular_hand': ('các tĩnh mạch gian chỏm bàn tay', [], 'intercapitular veins of hand', [], 'vv. intercapitulares', 'hand', True),
}

# vessels named in relations that are not parts of this region (they come with the neck): (vi, en, layer status)
OUTSIDE = {
    'artery.subclavian': ('động mạch dưới đòn', 'subclavian artery'),
    'vein.subclavian': ('tĩnh mạch dưới đòn', 'subclavian vein'),
}

# branches kept inside a vessel's part, shown as its landmarks: source line -> (id, vi, en). A line may be cut
# ('name#k<@x,y,z' / '>@x,y,z': arm.py), where one curve of the source holds two vessels.
BRANCHES = {
    'Pectoral branches of thoraco-acromial artery.r': ('pectoral_branches', 'các nhánh ngực động mạch cùng vai ngực', 'pectoral branches of the thoracoacromial artery'),
    'built:clavicular_branch': ('clavicular_branch', 'nhánh đòn động mạch cùng vai ngực', 'clavicular branch of the thoracoacromial artery'),
    'built:acromial_branch': ('acromial_branch', 'nhánh cùng vai động mạch cùng vai ngực', 'acromial branch of the thoracoacromial artery'),
    'built:deltoid_branch': ('deltoid_branch', 'nhánh delta động mạch cùng vai ngực', 'deltoid branch of the thoracoacromial artery'),
    'Anterior circumflex humeral artery.r#1': ('ascending_branch', 'nhánh lên động mạch mũ cánh tay trước', 'ascending branch of the anterior circumflex humeral artery'),
    'built:deltoid_branch_of_deep_brachial_artery': ('deltoid_branch', 'nhánh delta động mạch cánh tay sâu', 'deltoid branch of the deep artery of arm'),
    'built:posterior_branches_of_inferior_ulnar_collateral_artery': ('posterior_branch', 'nhánh sau động mạch bên trụ dưới', 'posterior branch of the inferior ulnar collateral artery'),
    'Palmar carpal branch of radial artery.r#0>@-.2600,.8665,.0258': ('palmar_carpal_branch', 'nhánh gan cổ tay động mạch trụ', 'palmar carpal branch of the ulnar artery'),
    'Dorsal carpal branch of ulnar artery.r': ('dorsal_carpal_branch', 'nhánh mu cổ tay động mạch trụ', 'dorsal carpal branch of the ulnar artery'),
    'Dorsal metacarpal arteries.r#1': ('dorsal_carpal_branch', 'nhánh mu cổ tay động mạch trụ', 'dorsal carpal branch of the ulnar artery'),
    'Deep palmar arch.r#0<@-.2613,.8261,.0306': ('deep_palmar_branch', 'nhánh gan tay sâu động mạch trụ', 'deep palmar branch of the ulnar artery'),
    'built:anterior_ulnar_recurrent_artery': ('anterior_branch', 'nhánh trước động mạch quặt ngược trụ', 'anterior branch of the ulnar recurrent artery'),
    'Palmar carpal branch of radial artery.r#0<@-.2600,.8665,.0258': ('palmar_carpal_branch', 'nhánh gan cổ tay động mạch quay', 'palmar carpal branch of the radial artery'),
    'Superficial palmar arch.r#0>@-.2858,.8184,.0406': ('superficial_palmar_branch', 'nhánh gan tay nông động mạch quay', 'superficial palmar branch of the radial artery'),
    'Dorsal carpal anastomosis.r': ('dorsal_carpal_branch', 'nhánh mu cổ tay động mạch quay', 'dorsal carpal branch of the radial artery'),
    'built:perforating_branches_of_deep_palmar_arch': ('perforating_branches', 'các nhánh xuyên cung động mạch gan tay sâu', 'perforating branches of the deep palmar arch'),
    'built:anterior_interosseous_artery#1': ('posterior_branch', 'nhánh sau động mạch gian cốt trước', 'posterior branch of the anterior interosseous artery'),
}

# relations between vessels: (a, type, b); the fact is a's origin fact
#   branch_of        an artery from its parent artery
#   continuation_of  a vessel that carries on under a new name
#   tributary_of     a vein into the vein it drains into
LINKS = [
    ('artery.axillary', 'continuation_of', 'artery.subclavian'),
    ('artery.superior_thoracic', 'branch_of', 'artery.axillary'),
    ('artery.thoracoacromial', 'branch_of', 'artery.axillary'),
    ('artery.lateral_thoracic', 'branch_of', 'artery.axillary'),
    ('artery.subscapular', 'branch_of', 'artery.axillary'),
    ('artery.circumflex_scapular', 'branch_of', 'artery.subscapular'),
    ('artery.thoracodorsal', 'branch_of', 'artery.subscapular'),
    ('artery.anterior_circumflex_humeral', 'branch_of', 'artery.axillary'),
    ('artery.posterior_circumflex_humeral', 'branch_of', 'artery.axillary'),
    ('artery.brachial', 'continuation_of', 'artery.axillary'),
    ('artery.deep_brachial', 'branch_of', 'artery.brachial'),
    ('artery.middle_collateral', 'branch_of', 'artery.deep_brachial'),
    ('artery.radial_collateral', 'branch_of', 'artery.deep_brachial'),
    ('artery.superior_ulnar_collateral', 'branch_of', 'artery.brachial'),
    ('artery.inferior_ulnar_collateral', 'branch_of', 'artery.brachial'),
    ('artery.ulnar', 'branch_of', 'artery.brachial'),
    ('artery.ulnar_recurrent', 'branch_of', 'artery.ulnar'),
    ('artery.common_interosseous', 'branch_of', 'artery.ulnar'),
    ('artery.anterior_interosseous', 'branch_of', 'artery.common_interosseous'),
    ('artery.posterior_interosseous', 'branch_of', 'artery.common_interosseous'),
    ('artery.recurrent_interosseous', 'branch_of', 'artery.posterior_interosseous'),
    ('artery.superficial_palmar_arch', 'continuation_of', 'artery.ulnar'),
    ('artery.common_palmar_digital', 'branch_of', 'artery.superficial_palmar_arch'),
    ('artery.proper_palmar_digital', 'branch_of', 'artery.common_palmar_digital'),
    ('artery.proper_palmar_digital', 'branch_of', 'artery.superficial_palmar_arch'),
    ('artery.radial', 'branch_of', 'artery.brachial'),
    ('artery.radial_recurrent', 'branch_of', 'artery.radial'),
    ('artery.first_dorsal_metacarpal', 'branch_of', 'artery.radial'),
    ('artery.princeps_pollicis', 'branch_of', 'artery.radial'),
    ('artery.radialis_indicis', 'branch_of', 'artery.radial'),
    ('artery.deep_palmar_arch', 'continuation_of', 'artery.radial'),
    ('artery.palmar_metacarpal', 'branch_of', 'artery.deep_palmar_arch'),
    ('artery.dorsal_metacarpal', 'branch_of', 'artery.radial'),
    ('artery.dorsal_metacarpal', 'branch_of', 'artery.ulnar'),
    ('artery.dorsal_digital_hand', 'branch_of', 'artery.dorsal_metacarpal'),
    ('vein.axillary', 'tributary_of', 'vein.subclavian'),
    ('vein.basilic', 'tributary_of', 'vein.axillary'),
    ('vein.brachial', 'tributary_of', 'vein.axillary'),
    ('vein.cephalic', 'tributary_of', 'vein.axillary'),
    ('vein.thoracoacromial', 'tributary_of', 'vein.axillary'),
    ('vein.lateral_thoracic', 'tributary_of', 'vein.axillary'),
    ('vein.subscapular', 'tributary_of', 'vein.axillary'),
    ('vein.anterior_circumflex_humeral', 'tributary_of', 'vein.axillary'),
    ('vein.posterior_circumflex_humeral', 'tributary_of', 'vein.axillary'),
    ('vein.circumflex_scapular', 'tributary_of', 'vein.subscapular'),
    ('vein.thoracodorsal', 'tributary_of', 'vein.subscapular'),
    ('vein.deep_brachial', 'tributary_of', 'vein.brachial'),
    ('vein.radial', 'tributary_of', 'vein.brachial'),
    ('vein.ulnar', 'tributary_of', 'vein.brachial'),
    ('vein.anterior_interosseous', 'tributary_of', 'vein.ulnar'),
    ('vein.posterior_interosseous', 'tributary_of', 'vein.ulnar'),
    ('vein.deep_palmar_arch', 'tributary_of', 'vein.radial'),
    ('vein.deep_palmar_arch', 'tributary_of', 'vein.ulnar'),
    ('vein.palmar_metacarpal', 'tributary_of', 'vein.deep_palmar_arch'),
    ('vein.superficial_palmar_arch', 'tributary_of', 'vein.ulnar'),
    ('vein.superficial_palmar_arch', 'tributary_of', 'vein.radial'),
    ('vein.palmar_digital', 'tributary_of', 'vein.superficial_palmar_arch'),
    ('vein.dorsal_metacarpal', 'tributary_of', 'vein.dorsal_venous_network_hand'),
    ('vein.dorsal_digital_hand', 'tributary_of', 'vein.dorsal_metacarpal'),
    ('vein.dorsal_digital_hand', 'tributary_of', 'vein.dorsal_venous_network_hand'),
    ('vein.median_cubital', 'tributary_of', 'vein.basilic'),
    ('vein.median_antebrachial', 'tributary_of', 'vein.basilic'),
]

# origin facts (an artery: what it comes from; a vein: what forms it and what it drains into): (vi, en, sources)
ORIGIN = {
    'artery.axillary': ('Động mạch nách tiếp theo động mạch dưới đòn, bắt đầu ở bờ ngoài xương sườn I, sau điểm giữa xương đòn.',
                        'The axillary artery is the continuation of the subclavian artery, beginning at the lateral border of the first rib, behind the midpoint of the clavicle.', [V, Y, TA, 'wp-axillary-artery']),
    'artery.superior_thoracic': ('Động mạch ngực trên là nhánh đầu tiên của động mạch nách, tách ra ở phía trên cơ ngực bé.',
                                 'The superior thoracic artery is the first branch of the axillary artery, arising above pectoralis minor.', [Y, UA, 'wp-axillary-artery']),
    'artery.thoracoacromial': ('Động mạch cùng vai ngực là một thân ngắn tách từ đoạn thứ hai của động mạch nách, ở sau cơ ngực bé.',
                               'The thoracoacromial artery is a short trunk that arises from the second part of the axillary artery, behind pectoralis minor.', [UA, 'wp-thoracoacromial-artery']),
    'artery.lateral_thoracic': ('Động mạch ngực ngoài tách từ đoạn thứ hai của động mạch nách, ở sau cơ ngực bé.',
                                'The lateral thoracic artery arises from the second part of the axillary artery, behind pectoralis minor.', [UA, TA, 'wp-axillary-artery']),
    'artery.subscapular': ('Động mạch dưới vai là nhánh lớn nhất của động mạch nách, tách ra ở phía dưới cơ ngực bé.',
                           'The subscapular artery is the largest branch of the axillary artery, arising below pectoralis minor.', [Y, UA, 'wp-subscapular-artery']),
    'artery.circumflex_scapular': ('Động mạch mũ vai là một nhánh của động mạch dưới vai.',
                                   'The circumflex scapular artery is a branch of the subscapular artery.', [Y, UA, 'wp-circumflex-scapular-artery']),
    'artery.thoracodorsal': ('Động mạch ngực lưng là một nhánh của động mạch dưới vai.',
                             'The thoracodorsal artery is a branch of the subscapular artery.', [Y, UA, 'wp-thoracodorsal-artery']),
    'artery.anterior_circumflex_humeral': ('Động mạch mũ cánh tay trước tách từ đoạn động mạch nách ở phía dưới cơ ngực bé.',
                                           'The anterior circumflex humeral artery arises from the part of the axillary artery below pectoralis minor.', [Y, UA, 'els-anterior-circumflex-humeral-artery']),
    'artery.posterior_circumflex_humeral': ('Động mạch mũ cánh tay sau tách từ đoạn động mạch nách ở phía dưới cơ ngực bé.',
                                            'The posterior circumflex humeral artery arises from the part of the axillary artery below pectoralis minor.', [Y, UA, 'wp-posterior-humeral-circumflex-artery']),
    'artery.brachial': ('Động mạch cánh tay tiếp theo động mạch nách, bắt đầu ở giới hạn dưới của hố nách: bờ dưới cơ ngực lớn ở phía trước, bờ dưới cơ tròn lớn ở phía sau.',
                        'The brachial artery is the continuation of the axillary artery, beginning at the lower limit of the axilla: the lower border of pectoralis major in front, that of teres major behind.', [V, Y, TA, 'wp-brachial-artery']),
    'artery.deep_brachial': ('Động mạch cánh tay sâu là nhánh đầu tiên của động mạch cánh tay, tách ra ngay dưới bờ dưới cơ tròn lớn.',
                             'The deep artery of arm is the first branch of the brachial artery, arising just below the lower border of teres major.', [Y, TA, 'wp-deep-artery-of-arm']),
    'artery.middle_collateral': ('Động mạch bên giữa là một trong hai nhánh tận của động mạch cánh tay sâu.',
                                 'The medial collateral artery is one of the two terminal branches of the deep artery of arm.', [Y, UA]),
    'artery.radial_collateral': ('Động mạch bên quay là một trong hai nhánh tận của động mạch cánh tay sâu.',
                                 'The radial collateral artery is one of the two terminal branches of the deep artery of arm.', [Y, UA]),
    'artery.superior_ulnar_collateral': ('Động mạch bên trụ trên tách từ động mạch cánh tay ở gần giữa cánh tay.',
                                         'The superior ulnar collateral artery arises from the brachial artery near the middle of the arm.', [Y, 'wp-superior-ulnar-collateral-artery']),
    'artery.inferior_ulnar_collateral': ('Động mạch bên trụ dưới tách từ động mạch cánh tay ở khoảng 5 cm trên khuỷu.',
                                         'The inferior ulnar collateral artery arises from the brachial artery about 5 cm above the elbow.', [Y, 'wp-inferior-ulnar-collateral-artery', 'els-inferior-ulnar-collateral-artery']),
    'artery.ulnar': ('Động mạch trụ là một trong hai nhánh tận của động mạch cánh tay, bắt đầu trong hố khuỷu ở mặt trước khuỷu, ngay dưới nếp gấp khuỷu.',
                     'The ulnar artery is one of the two terminal branches of the brachial artery, beginning in the cubital fossa just below the elbow crease.', [V, Y, TA, 'wp-ulnar-artery']),
    'artery.ulnar_recurrent': ('Động mạch quặt ngược trụ tách từ động mạch trụ ngay dưới khuỷu, gồm nhánh trước và nhánh sau.',
                               'The ulnar recurrent artery arises from the ulnar artery just below the elbow and has an anterior and a posterior branch.', [Y, UA, 'wp-anterior-ulnar-recurrent-artery']),
    'artery.common_interosseous': ('Động mạch gian cốt chung là một thân ngắn tách từ động mạch trụ, chia ngay thành động mạch gian cốt trước và động mạch gian cốt sau.',
                                   'The common interosseous artery is a short trunk that arises from the ulnar artery and divides at once into the anterior and posterior interosseous arteries.', [Y, UA, 'wp-common-interosseous-artery']),
    'artery.anterior_interosseous': ('Động mạch gian cốt trước là một trong hai nhánh tận của động mạch gian cốt chung.',
                                     'The anterior interosseous artery is one of the two terminal branches of the common interosseous artery.', [Y, UA, 'wp-anterior-interosseous-artery']),
    'artery.posterior_interosseous': ('Động mạch gian cốt sau là một trong hai nhánh tận của động mạch gian cốt chung.',
                                      'The posterior interosseous artery is one of the two terminal branches of the common interosseous artery.', [Y, UA, 'wp-posterior-interosseous-artery']),
    'artery.recurrent_interosseous': ('Động mạch quặt ngược gian cốt tách từ động mạch gian cốt sau.',
                                      'The recurrent interosseous artery arises from the posterior interosseous artery.', [Y, UA, 'wp-interosseous-recurrent-artery']),
    'artery.superficial_palmar_arch': ('Cung động mạch gan tay nông chủ yếu do động mạch trụ tạo nên, nối với nhánh gan tay nông của động mạch quay.',
                                       'The superficial palmar arch is formed mainly by the ulnar artery and is completed by the superficial palmar branch of the radial artery.', [V, Y, UA, 'wp-superficial-palmar-arch']),
    'artery.common_palmar_digital': ('Ba động mạch gan ngón tay chung tách từ cung động mạch gan tay nông.',
                                     'The three common palmar digital arteries arise from the superficial palmar arch.', [Y, UA, 'wp-common-palmar-digital-arteries']),
    'artery.proper_palmar_digital': ('Mỗi động mạch gan ngón tay chung chia thành hai động mạch gan ngón tay riêng; động mạch cho bờ trong ngón út tách thẳng từ cung động mạch gan tay nông.',
                                     'Each common palmar digital artery divides into two proper palmar digital arteries; the artery for the medial side of the little finger arises directly from the superficial palmar arch.', [V, Y, UA, RPH]),
    'artery.radial': ('Động mạch quay là một trong hai nhánh tận của động mạch cánh tay, bắt đầu trong hố khuỷu ở mặt trước khuỷu, ngay dưới nếp gấp khuỷu.',
                      'The radial artery is one of the two terminal branches of the brachial artery, beginning in the cubital fossa just below the elbow crease.', [V, Y, TA, 'wp-radial-artery']),
    'artery.radial_recurrent': ('Động mạch quặt ngược quay tách từ động mạch quay ngay dưới khuỷu.',
                                'The radial recurrent artery arises from the radial artery just below the elbow.', [Y, 'wp-radial-recurrent-artery']),
    'artery.first_dorsal_metacarpal': ('Động mạch mu đốt bàn tay thứ nhất tách thẳng từ động mạch quay.',
                                       'The first dorsal metacarpal artery arises directly from the radial artery.', [V, UA, 'wp-dorsal-metacarpal-arteries']),
    'artery.princeps_pollicis': ('Động mạch chính ngón cái tách từ động mạch quay khi động mạch này đi vào gan tay.',
                                 'The princeps pollicis artery arises from the radial artery as it enters the palm.', [V, Y, UA, 'wp-princeps-pollicis-artery']),
    'artery.radialis_indicis': ('Động mạch quay ngón trỏ tách từ động mạch quay, ở gần động mạch chính ngón cái.',
                                'The radialis indicis artery arises from the radial artery, close to the princeps pollicis artery.', [V, UA, 'wp-radial-artery-of-index-finger']),
    'artery.deep_palmar_arch': ('Cung động mạch gan tay sâu chủ yếu do động mạch quay tạo nên, nối với nhánh gan tay sâu của động mạch trụ.',
                                'The deep palmar arch is formed mainly by the radial artery and is completed by the deep palmar branch of the ulnar artery.', [V, Y, UA, 'wp-deep-palmar-arch']),
    'artery.palmar_metacarpal': ('Ba động mạch gan đốt bàn tay tách từ cung động mạch gan tay sâu.',
                                 'The three palmar metacarpal arteries arise from the deep palmar arch.', [Y, UA, RPH]),
    'artery.dorsal_metacarpal': ('Các động mạch mu đốt bàn tay thứ hai đến thứ tư tách từ cung mu cổ tay; cung này do các nhánh mu cổ tay của động mạch quay và động mạch trụ tạo nên.',
                                 'The second to fourth dorsal metacarpal arteries arise from the dorsal carpal arch, which is formed by the dorsal carpal branches of the radial and ulnar arteries.', [Y, UA, 'wp-dorsal-carpal-arch']),
    'artery.dorsal_digital_hand': ('Mỗi động mạch mu đốt bàn tay chia thành hai động mạch mu ngón tay.',
                                   'Each dorsal metacarpal artery divides into two dorsal digital arteries.', [Y, UA, 'wp-dorsal-metacarpal-arteries']),
    'vein.axillary': ('Tĩnh mạch nách do tĩnh mạch nền và các tĩnh mạch cánh tay hợp thành ở bờ dưới cơ tròn lớn; tới bờ ngoài xương sườn I, tĩnh mạch nách đổi tên thành tĩnh mạch dưới đòn.',
                      'The axillary vein is formed by the union of the basilic vein and the brachial veins at the lower border of teres major; at the lateral border of the first rib it becomes the subclavian vein.', [V, TV, 'wp-axillary-vein', RPV]),
    'vein.thoracoacromial': ('Tĩnh mạch cùng vai ngực đổ vào tĩnh mạch nách.', 'The thoracoacromial vein drains into the axillary vein.', ['wp-axillary-vein', KHA, 'els-thoracoacromial-vein']),
    'vein.lateral_thoracic': ('Tĩnh mạch ngực ngoài đổ vào tĩnh mạch nách.', 'The lateral thoracic vein drains into the axillary vein.', ['wp-lateral-thoracic-vein', RPV]),
    'vein.subscapular': ('Tĩnh mạch dưới vai do tĩnh mạch mũ vai và tĩnh mạch ngực lưng hợp thành, rồi đổ vào tĩnh mạch nách.',
                         'The subscapular vein is formed by the union of the circumflex scapular and thoracodorsal veins and drains into the axillary vein.', ['els-subscapular-vein', 'core-250625228', RPV]),
    'vein.circumflex_scapular': ('Tĩnh mạch mũ vai hợp với tĩnh mạch ngực lưng thành tĩnh mạch dưới vai.',
                                 'The circumflex scapular vein unites with the thoracodorsal vein to form the subscapular vein.', ['els-circumflex-scapular-vein', 'core-250625228']),
    'vein.thoracodorsal': ('Tĩnh mạch ngực lưng hợp với tĩnh mạch mũ vai thành tĩnh mạch dưới vai.',
                           'The thoracodorsal vein unites with the circumflex scapular vein to form the subscapular vein.', ['els-thoracodorsal-vein', 'core-250625228']),
    'vein.anterior_circumflex_humeral': ('Tĩnh mạch mũ cánh tay trước đổ vào tĩnh mạch nách.', 'The anterior circumflex humeral vein drains into the axillary vein.', [RPV, 'els-anterior-circumflex-humeral-vein']),
    'vein.posterior_circumflex_humeral': ('Tĩnh mạch mũ cánh tay sau đổ vào tĩnh mạch nách.', 'The posterior circumflex humeral vein drains into the axillary vein.', [RPV, 'els-posterior-circumflex-humeral-vein']),
    'vein.brachial': ('Các tĩnh mạch cánh tay do các tĩnh mạch quay và các tĩnh mạch trụ hợp thành ở khuỷu; tới bờ dưới cơ tròn lớn, các tĩnh mạch cánh tay hợp với tĩnh mạch nền thành tĩnh mạch nách.',
                      'The brachial veins are formed by the union of the radial and ulnar veins at the elbow; at the lower border of teres major they join the basilic vein to form the axillary vein.', [V, 'wp-brachial-veins', KHB]),
    'vein.deep_brachial': ('Các tĩnh mạch cánh tay sâu thường đổ vào các tĩnh mạch cánh tay ở phần trên cánh tay.',
                           'The deep veins of arm usually drain into the brachial veins in the upper part of the arm.', ['els-deep-brachial-vein', 'pmc-13378872']),
    'vein.radial': ('Các tĩnh mạch quay bắt đầu từ cung tĩnh mạch gan tay sâu và hợp với các tĩnh mạch trụ ở khuỷu thành các tĩnh mạch cánh tay.',
                    'The radial veins arise from the deep venous palmar arch and unite with the ulnar veins at the elbow to form the brachial veins.', [SP, 'els-deep-venous-palmar-arch', O]),
    'vein.ulnar': ('Các tĩnh mạch trụ bắt đầu từ các cung tĩnh mạch gan tay và hợp với các tĩnh mạch quay ở khuỷu thành các tĩnh mạch cánh tay.',
                   'The ulnar veins arise from the venous arches of the palm and unite with the radial veins at the elbow to form the brachial veins.', ['wp-ulnar-veins', SP, O]),
    'vein.anterior_interosseous': ('Các tĩnh mạch gian cốt trước đổ vào các tĩnh mạch trụ ở gần khuỷu.', 'The anterior interosseous veins drain into the ulnar veins near the elbow.', ['wp-ulnar-veins', 'els-anterior-interosseous-veins']),
    'vein.posterior_interosseous': ('Các tĩnh mạch gian cốt sau đổ vào các tĩnh mạch trụ ở gần khuỷu.', 'The posterior interosseous veins drain into the ulnar veins near the elbow.', ['wp-ulnar-veins', KHB]),
    'vein.deep_palmar_arch': ('Cung tĩnh mạch gan tay sâu nhận các tĩnh mạch gan đốt bàn tay và đổ vào các tĩnh mạch quay và các tĩnh mạch trụ.',
                              'The deep venous palmar arch receives the palmar metacarpal veins and drains into the radial and ulnar veins.', ['wp-deep-venous-palmar-arch', 'els-deep-venous-palmar-arch', SP]),
    'vein.palmar_metacarpal': ('Các tĩnh mạch gan đốt bàn tay đổ vào cung tĩnh mạch gan tay sâu.', 'The palmar metacarpal veins drain into the deep venous palmar arch.', ['wp-deep-venous-palmar-arch', 'els-palmar-metacarpal-veins']),
    'vein.superficial_palmar_arch': ('Cung tĩnh mạch gan tay nông nhận các tĩnh mạch gan ngón tay và đổ vào các tĩnh mạch trụ và các tĩnh mạch quay.',
                                     'The superficial venous palmar arch receives the palmar digital veins and drains into the ulnar and radial veins.', ['wp-superficial-venous-palmar-arch', O, 'wp-ulnar-veins']),
    'vein.palmar_digital': ('Các tĩnh mạch gan ngón tay đổ vào cung tĩnh mạch gan tay nông.', 'The palmar digital veins drain into the superficial venous palmar arch.', ['wp-superficial-venous-palmar-arch', 'els-superficial-venous-palmar-arch']),
    'vein.cephalic': ('Tĩnh mạch đầu bắt đầu từ đầu ngoài mạng lưới tĩnh mạch mu tay và đổ vào tĩnh mạch nách ở ngay dưới xương đòn.',
                      'The cephalic vein begins at the lateral end of the dorsal venous network of the hand and drains into the axillary vein just below the clavicle.', [V, Y, 'wp-cephalic-vein', UV]),
    'vein.basilic': ('Tĩnh mạch nền bắt đầu từ đầu trong mạng lưới tĩnh mạch mu tay; tới bờ dưới cơ tròn lớn, tĩnh mạch nền hợp với các tĩnh mạch cánh tay thành tĩnh mạch nách.',
                     'The basilic vein begins at the medial end of the dorsal venous network of the hand; at the lower border of teres major it unites with the brachial veins to form the axillary vein.', [V, TV, 'wp-basilic-vein', UV]),
    'vein.median_cubital': ('Tĩnh mạch giữa khuỷu tách từ tĩnh mạch đầu, chạy chếch lên trên và vào trong rồi đổ vào tĩnh mạch nền ở trước khuỷu.',
                            'The median cubital vein leaves the cephalic vein, runs obliquely upwards and medially and joins the basilic vein in front of the elbow.', [Y, 'wp-median-cubital-vein', UV]),
    'vein.median_antebrachial': ('Tĩnh mạch giữa cẳng tay bắt đầu từ cung tĩnh mạch gan tay nông và đổ vào tĩnh mạch nền hoặc tĩnh mạch giữa khuỷu.',
                                 'The median antebrachial vein arises from the superficial venous palmar arch and drains into the basilic or the median cubital vein.', [Y, 'wp-median-antebrachial-vein', UV]),
    'vein.dorsal_venous_network_hand': ('Mạng lưới tĩnh mạch mu tay nhận các tĩnh mạch mu đốt bàn tay; đầu ngoài của mạng lưới liên tiếp với tĩnh mạch đầu, đầu trong liên tiếp với tĩnh mạch nền.',
                                        'The dorsal venous network of the hand receives the dorsal metacarpal veins; its lateral end continues as the cephalic vein and its medial end as the basilic vein.', [V, UV, 'wp-dorsal-venous-network-of-hand']),
    'vein.dorsal_metacarpal': ('Ba tĩnh mạch mu đốt bàn tay do các tĩnh mạch mu ngón tay ở hai bờ kề nhau của các ngón hợp thành và đổ vào mạng lưới tĩnh mạch mu tay.',
                               'The three dorsal metacarpal veins are formed by the dorsal digital veins of the adjacent sides of the fingers and drain into the dorsal venous network.', [V, UV, 'wp-dorsal-metacarpal-veins']),
    'vein.dorsal_digital_hand': ('Các tĩnh mạch mu ngón tay ở hai bờ kề nhau của các ngón hợp thành các tĩnh mạch mu đốt bàn tay; tĩnh mạch của ngón cái, của bờ ngoài ngón trỏ và của bờ trong ngón út đổ thẳng vào mạng lưới tĩnh mạch mu tay.',
                                 'The dorsal digital veins of the adjacent sides of the fingers unite to form the dorsal metacarpal veins; those of the thumb, of the lateral side of the index finger and of the medial side of the little finger drain directly into the dorsal venous network.', ['wp-dorsal-venous-network-of-hand', UV]),
    'vein.intercapitular_hand': ('Các tĩnh mạch gian chỏm bàn tay chạy giữa chỏm các xương bàn tay, nối các tĩnh mạch gan ngón tay với các tĩnh mạch mu ngón tay.',
                                 'The intercapitular veins of the hand run between the heads of the metacarpals and connect the palmar with the dorsal digital veins.', ['wp-intercapitular-veins-of-the-hand', 'els-intercapitular-veins-of-hand']),
}

# what it supplies or drains, and where it runs: (vi, en, sources)
FUNCTION = {
    'artery.axillary': ('Động mạch nách chạy chếch xuống dưới và ra ngoài qua hố nách; cơ ngực bé bắt chéo phía trước, chia động mạch thành ba đoạn: trên, sau và dưới cơ ngực bé.',
                        'The axillary artery runs obliquely downwards and laterally through the axilla; pectoralis minor crosses in front of it and divides it into three parts: above, behind and below the muscle.', [Y, TA, UA, 'wp-axillary-artery']),
    'artery.superior_thoracic': ('Động mạch ngực trên chạy vào trong tới khoang gian sườn thứ nhất, cấp máu cho các cơ ngực và thành ngực.',
                                 'The superior thoracic artery runs medially to the first intercostal space and supplies the pectoral muscles and the chest wall.', [V, Y, UA, 'wp-superior-thoracic-artery']),
    'artery.thoracoacromial': ('Động mạch cùng vai ngực chạy ra trước, xuyên qua mạc đòn – ngực rồi chia thành bốn nhánh: nhánh ngực, nhánh delta, nhánh cùng vai và nhánh đòn.',
                               'The thoracoacromial artery runs forwards, pierces the clavipectoral fascia and divides into four branches: pectoral, deltoid, acromial and clavicular.', [Y, UA, 'wp-thoracoacromial-artery']),
    'artery.lateral_thoracic': ('Động mạch ngực ngoài đi xuống dọc bờ ngoài cơ ngực bé ở mặt bên của ngực, cấp máu cho cơ răng trước và các cơ ngực.',
                                'The lateral thoracic artery descends along the lateral border of pectoralis minor on the lateral aspect of the chest and supplies serratus anterior and the pectoral muscles.', [Y, 'wp-lateral-thoracic-artery']),
    'artery.subscapular': ('Động mạch dưới vai chạy ra sau, chia thành động mạch mũ vai và động mạch ngực lưng, cấp máu cho thành sau hố nách.',
                           'The subscapular artery runs backwards, divides into the circumflex scapular and thoracodorsal arteries and supplies the posterior wall of the axilla.', [V, Y, UA]),
    'artery.circumflex_scapular': ('Động mạch mũ vai vòng quanh bờ ngoài xương vai, qua tam giác bả vai ra sau và tiếp nối với động mạch trên vai.',
                                   'The circumflex scapular artery winds around the lateral border of the scapula, passes backwards through the triangular space and anastomoses with the suprascapular artery.', [Y, 'wp-circumflex-scapular-artery', 'tma-triangular-space']),
    'artery.thoracodorsal': ('Động mạch ngực lưng đi xuống cùng thần kinh ngực – lưng và cấp máu cho cơ lưng rộng.',
                             'The thoracodorsal artery descends with the thoracodorsal nerve and supplies latissimus dorsi.', [Y, UA, 'wp-thoracodorsal-artery']),
    'artery.anterior_circumflex_humeral': ('Động mạch mũ cánh tay trước chạy ra ngoài ở trước cổ phẫu thuật xương cánh tay và tiếp nối với động mạch mũ cánh tay sau.',
                                           'The anterior circumflex humeral artery runs laterally in front of the surgical neck of the humerus and anastomoses with the posterior circumflex humeral artery.', [V, Y, 'wp-anterior-humeral-circumflex-artery']),
    'artery.posterior_circumflex_humeral': ('Động mạch mũ cánh tay sau cùng thần kinh nách đi qua lỗ tứ giác, vòng quanh mặt sau cổ phẫu thuật xương cánh tay và cấp máu cho cơ delta.',
                                            'The posterior circumflex humeral artery passes through the quadrangular space with the axillary nerve, winds around the posterior aspect of the surgical neck of the humerus and supplies deltoid.', [Y, 'wp-posterior-humeral-circumflex-artery', 'tma-quadrangular-space']),
    'artery.brachial': ('Động mạch cánh tay đi xuống dọc bờ trong cơ nhị đầu cánh tay cùng thần kinh giữa, tới hố khuỷu ở mặt trước khuỷu thì chia thành động mạch quay và động mạch trụ.',
                        'The brachial artery descends along the medial border of biceps brachii with the median nerve and divides in the cubital fossa into the radial and ulnar arteries.', [Y, TA, 'wp-brachial-artery']),
    'artery.deep_brachial': ('Động mạch cánh tay sâu cùng thần kinh quay chạy trong rãnh thần kinh quay ở mặt sau xương cánh tay và cấp máu cho vùng cánh tay sau.',
                             'The deep artery of arm runs with the radial nerve in the radial groove on the posterior surface of the humerus and supplies the posterior region of the arm.', [V, Y, TA, 'wp-deep-artery-of-arm']),
    'artery.middle_collateral': ('Động mạch bên giữa đi xuống trong đầu trong cơ tam đầu cánh tay và tiếp nối với động mạch quặt ngược gian cốt ở sau khuỷu.',
                                 'The medial collateral artery descends in the medial head of triceps brachii and anastomoses with the recurrent interosseous artery behind the elbow.', [Y, UA, 'wp-medial-collateral-artery']),
    'artery.radial_collateral': ('Động mạch bên quay cùng thần kinh quay xuyên qua vách gian cơ ngoài ra trước và tiếp nối với động mạch quặt ngược quay.',
                                 'The radial collateral artery passes forwards through the lateral intermuscular septum with the radial nerve and anastomoses with the radial recurrent artery.', [UA, 'wp-deep-artery-of-arm']),
    'artery.superior_ulnar_collateral': ('Động mạch bên trụ trên cùng thần kinh trụ xuyên qua vách gian cơ trong, đi xuống sau mỏm trên lồi cầu trong và tiếp nối với nhánh sau của động mạch quặt ngược trụ.',
                                         'The superior ulnar collateral artery pierces the medial intermuscular septum with the ulnar nerve, descends behind the medial epicondyle and anastomoses with the posterior branch of the ulnar recurrent artery.', [V, Y, UA, 'wp-superior-ulnar-collateral-artery']),
    'artery.inferior_ulnar_collateral': ('Động mạch bên trụ dưới đi xuống trên cơ cánh tay và tiếp nối với các nhánh của động mạch quặt ngược trụ quanh mỏm trên lồi cầu trong.',
                                         'The inferior ulnar collateral artery descends on brachialis and anastomoses with the branches of the ulnar recurrent artery around the medial epicondyle.', [Y, UA, 'wp-inferior-ulnar-collateral-artery', 'els-inferior-ulnar-collateral-artery']),
    'artery.ulnar': ('Động mạch trụ đi xuống ở phía trong cẳng tay, được cơ gấp cổ tay trụ che phủ, qua cổ tay ở phía ngoài xương đậu rồi tạo nên cung động mạch gan tay nông.',
                     'The ulnar artery descends on the medial side of the forearm, covered by flexor carpi ulnaris, crosses the wrist lateral to the pisiform and forms the superficial palmar arch.', [Y, 'wp-ulnar-artery']),
    'artery.ulnar_recurrent': ('Nhánh trước của động mạch quặt ngược trụ chạy lên trước, nhánh sau chạy lên sau mỏm trên lồi cầu trong; cả hai tiếp nối với các động mạch bên trụ.',
                               'The anterior branch of the ulnar recurrent artery ascends in front of the medial epicondyle and the posterior branch behind it; both anastomose with the ulnar collateral arteries.', [Y, UA, 'wp-anterior-ulnar-recurrent-artery', 'wp-posterior-ulnar-recurrent-artery']),
    'artery.common_interosseous': ('Qua hai nhánh tận, động mạch gian cốt chung cấp máu cho các cấu trúc ở sâu của cẳng tay.',
                                   'Through its two terminal branches the common interosseous artery supplies the deep structures of the forearm.', [UA, TA]),
    'artery.anterior_interosseous': ('Động mạch gian cốt trước đi xuống ở mặt trước màng gian cốt, giữa cơ gấp các ngón sâu và cơ gấp ngón cái dài, tới cơ sấp vuông; động mạch này cấp máu cho các cơ lớp sâu ở mặt trước cẳng tay.',
                                     'The anterior interosseous artery descends on the anterior surface of the interosseous membrane, between flexor digitorum profundus and flexor pollicis longus, to pronator quadratus and supplies the deep muscles on the anterior aspect of the forearm.', [Y, UA, 'wp-anterior-interosseous-artery']),
    'artery.posterior_interosseous': ('Động mạch gian cốt sau chạy ra sau ở phía trên bờ trên màng gian cốt, rồi đi xuống giữa hai lớp cơ ở mặt sau cẳng tay và cấp máu cho các cơ này.',
                                      'The posterior interosseous artery passes backwards above the upper border of the interosseous membrane, then descends between the two layers of muscles of the posterior compartment of the forearm and supplies them.', [Y, UA, 'wp-posterior-interosseous-artery']),
    'artery.recurrent_interosseous': ('Động mạch quặt ngược gian cốt chạy lên dưới cơ khuỷu tới phía sau mỏm trên lồi cầu ngoài và tiếp nối với động mạch bên giữa.',
                                      'The recurrent interosseous artery ascends beneath anconeus to the posterior aspect of the lateral epicondyle and anastomoses with the medial collateral artery.', [Y, UA, 'wp-interosseous-recurrent-artery']),
    'artery.superficial_palmar_arch': ('Cung động mạch gan tay nông cong ngang qua gan tay, ở sau cân gan tay và trước các gân gấp, tách ra các động mạch gan ngón tay chung.',
                                       'The superficial palmar arch curves across the palm deep to the palmar aponeurosis and superficial to the flexor tendons and gives off the common palmar digital arteries.', [Y, RPH]),
    'artery.common_palmar_digital': ('Các động mạch gan ngón tay chung chạy tới các kẽ ngón, nhận các động mạch gan đốt bàn tay, rồi mỗi động mạch chia thành hai động mạch gan ngón tay riêng.',
                                     'The common palmar digital arteries run to the clefts between the fingers, receive the palmar metacarpal arteries and each divide into two proper palmar digital arteries.', [Y, 'wp-common-palmar-digital-arteries']),
    'artery.proper_palmar_digital': ('Các động mạch gan ngón tay riêng chạy dọc hai bờ của mỗi ngón, ngay sau thần kinh gan ngón tay, cấp máu cho mặt gan ngón tay và mặt mu của đốt xa.',
                                     'The proper palmar digital arteries run along both sides of each finger, just behind the digital nerves, and supply the palmar aspect of the finger and the dorsal aspect of its distal phalanx.', [UA, 'wp-proper-palmar-digital-arteries']),
    'artery.radial': ('Động mạch quay đi xuống ở phía ngoài mặt trước cẳng tay, vòng quanh phía ngoài cổ tay qua hõm lào giải phẫu, đi giữa hai đầu cơ gian cốt mu tay thứ nhất vào gan tay và trở thành cung động mạch gan tay sâu.',
                      'The radial artery descends on the lateral side of the anterior aspect of the forearm, winds around the lateral side of the wrist through the anatomical snuffbox, passes between the two heads of the first dorsal interosseous into the palm and becomes the deep palmar arch.', [V, Y, 'wp-radial-artery']),
    'artery.radial_recurrent': ('Động mạch quặt ngược quay chạy lên bên cạnh thần kinh quay, giữa cơ cánh tay quay và cơ cánh tay, và tiếp nối với động mạch bên quay.',
                                'The radial recurrent artery ascends beside the radial nerve between brachioradialis and brachialis and anastomoses with the radial collateral artery.', [Y, UA, 'wp-radial-recurrent-artery']),
    'artery.first_dorsal_metacarpal': ('Động mạch mu đốt bàn tay thứ nhất cấp máu cho hai bờ kề nhau ở mặt mu của ngón cái và ngón trỏ.',
                                       'The first dorsal metacarpal artery supplies the adjacent sides of the dorsal surfaces of the thumb and the index finger.', [UA, 'els-dorsal-metacarpal-arteries']),
    'artery.princeps_pollicis': ('Động mạch chính ngón cái chạy giữa cơ gian cốt mu tay thứ nhất và cơ khép ngón cái, rồi chia thành hai nhánh cho hai bờ ngón cái.',
                                 'The princeps pollicis artery runs between the first dorsal interosseous and adductor pollicis and divides into two branches for the sides of the thumb.', [Y, UA, 'wp-princeps-pollicis-artery']),
    'artery.radialis_indicis': ('Động mạch quay ngón trỏ chạy dọc bờ ngoài ngón trỏ, tương đương với một động mạch gan ngón tay riêng.',
                                'The radialis indicis artery runs along the lateral side of the index finger, like a proper palmar digital artery.', [Y, UA, 'wp-radial-artery-of-index-finger']),
    'artery.deep_palmar_arch': ('Cung động mạch gan tay sâu chạy ngang qua gan tay ở sau các gân gấp, trên nền các xương bàn tay và các cơ gian cốt, cùng nhánh sâu của thần kinh trụ.',
                                'The deep palmar arch runs across the palm deep to the flexor tendons, on the bases of the metacarpals and the interossei, beside the deep branch of the ulnar nerve.', [Y, 'wp-deep-palmar-arch']),
    'artery.palmar_metacarpal': ('Các động mạch gan đốt bàn tay chạy trên các cơ gian cốt tới gần khớp đốt bàn – đốt ngón tay và nối với các động mạch gan ngón tay chung.',
                                 'The palmar metacarpal arteries run on the interossei to near the metacarpophalangeal joints and join the common palmar digital arteries.', [V, Y, UA, 'wp-palmar-metacarpal-arteries']),
    'artery.dorsal_metacarpal': ('Các động mạch mu đốt bàn tay chạy trên các cơ gian cốt mu tay, nhận các nhánh xuyên từ cung động mạch gan tay sâu, rồi mỗi động mạch chia thành hai động mạch mu ngón tay.',
                                 'The dorsal metacarpal arteries run on the dorsal interossei, receive perforating branches from the deep palmar arch and each divide into two dorsal digital arteries.', [Y, UA, 'wp-dorsal-metacarpal-arteries']),
    'artery.dorsal_digital_hand': ('Các động mạch mu ngón tay cấp máu cho mặt mu các ngón tay, trừ đốt xa là nơi do các động mạch gan ngón tay riêng cấp máu.',
                                   'The dorsal digital arteries supply the dorsal aspect of the fingers except over the distal phalanges, which are supplied by the proper palmar digital arteries.', [UA, 'wp-proper-palmar-digital-arteries']),
    'vein.axillary': ('Tĩnh mạch nách nằm ở phía trong động mạch nách, nhận tĩnh mạch đầu, tĩnh mạch dưới vai, tĩnh mạch ngực ngoài, tĩnh mạch cùng vai ngực và các tĩnh mạch mũ cánh tay, và dẫn máu của chi trên về tĩnh mạch dưới đòn.',
                      'The axillary vein lies on the medial side of the axillary artery, receives the cephalic, subscapular, lateral thoracic, thoracoacromial and circumflex humeral veins and carries the blood of the upper limb to the subclavian vein.', [Y, 'wp-axillary-vein', RPV]),
    'vein.thoracoacromial': ('Tĩnh mạch cùng vai ngực đi kèm động mạch cùng vai ngực, dẫn máu từ vùng vai và vùng ngực.',
                             'The thoracoacromial vein accompanies the thoracoacromial artery and drains the shoulder and chest region.', [V, 'els-thoracoacromial-vein']),
    'vein.lateral_thoracic': ('Tĩnh mạch ngực ngoài đi kèm động mạch ngực ngoài, dẫn máu từ cơ răng trước và các cơ ngực.',
                              'The lateral thoracic vein accompanies the lateral thoracic artery and drains serratus anterior and the pectoral muscles.', ['wp-lateral-thoracic-vein', 'els-lateral-thoracic-vein']),
    'vein.subscapular': ('Tĩnh mạch dưới vai đi kèm động mạch dưới vai, dẫn máu từ các cơ vùng vai.',
                         'The subscapular vein accompanies the subscapular artery and drains the muscles of the scapular region.', [O, 'els-subscapular-vein', V]),
    'vein.circumflex_scapular': ('Tĩnh mạch mũ vai cùng động mạch mũ vai đi qua tam giác bả vai.',
                                 'The circumflex scapular vein passes through the triangular space with the circumflex scapular artery.', ['tma-triangular-space', 'els-circumflex-scapular-vein']),
    'vein.thoracodorsal': ('Tĩnh mạch ngực lưng đi cùng động mạch ngực lưng và thần kinh ngực – lưng, dẫn máu từ cơ lưng rộng.',
                           'The thoracodorsal vein runs with the thoracodorsal artery and nerve and drains latissimus dorsi.', ['els-thoracodorsal-vein', 'dc-thoracodorsal-vein']),
    'vein.anterior_circumflex_humeral': ('Tĩnh mạch mũ cánh tay trước đi kèm động mạch mũ cánh tay trước ở trước cổ phẫu thuật xương cánh tay.',
                                         'The anterior circumflex humeral vein accompanies the anterior circumflex humeral artery in front of the surgical neck of the humerus.', [V, 'els-anterior-circumflex-humeral-vein', 'tma-humerus']),
    'vein.posterior_circumflex_humeral': ('Tĩnh mạch mũ cánh tay sau cùng động mạch mũ cánh tay sau và thần kinh nách đi qua lỗ tứ giác.',
                                          'The posterior circumflex humeral vein passes through the quadrangular space with the posterior circumflex humeral artery and the axillary nerve.', ['tma-quadrangular-space', 'els-posterior-circumflex-humeral-vein']),
    'vein.brachial': ('Các tĩnh mạch cánh tay thường là hai tĩnh mạch chạy hai bên động mạch cánh tay, dẫn máu từ các cơ của cánh tay.',
                      'The brachial veins are usually two veins that run on either side of the brachial artery and drain the muscles of the arm.', [Y, 'wp-brachial-veins', KHB, TV]),
    'vein.deep_brachial': ('Các tĩnh mạch cánh tay sâu cùng động mạch cánh tay sâu chạy trong rãnh thần kinh quay, dẫn máu từ vùng cánh tay sau.',
                           'The deep veins of arm run with the deep artery of arm in the radial groove and drain the posterior region of the arm.', ['pmc-13378872', 'els-deep-brachial-vein', 'tma-triangular-interval']),
    'vein.radial': ('Các tĩnh mạch quay thường là hai tĩnh mạch đi kèm động mạch quay, dẫn máu từ phía ngoài cẳng tay và bàn tay.',
                    'The radial veins are usually two veins that accompany the radial artery and drain the lateral side of the forearm and hand.', [V, 'wp-radial-veins']),
    'vein.ulnar': ('Các tĩnh mạch trụ thường là hai tĩnh mạch đi kèm động mạch trụ, dẫn máu từ phía trong cẳng tay và nhận các tĩnh mạch gian cốt ở gần khuỷu.',
                   'The ulnar veins are usually two veins that accompany the ulnar artery; they drain the medial side of the forearm and receive the interosseous veins near the elbow.', [V, 'wp-ulnar-veins', KHB]),
    'vein.anterior_interosseous': ('Các tĩnh mạch gian cốt trước đi kèm động mạch gian cốt trước ở mặt trước màng gian cốt, dẫn máu từ các cơ mặt trước cẳng tay.',
                                   'The anterior interosseous veins accompany the anterior interosseous artery on the anterior surface of the interosseous membrane and drain the muscles on the anterior aspect of the forearm.', ['wp-ulnar-veins', 'els-anterior-interosseous-veins']),
    'vein.posterior_interosseous': ('Các tĩnh mạch gian cốt sau đi kèm động mạch gian cốt sau, dẫn máu từ các cơ mặt sau cẳng tay.',
                                    'The posterior interosseous veins accompany the posterior interosseous artery and drain the muscles on the posterior aspect of the forearm.', [V, 'els-posterior-interosseous-veins']),
    'vein.deep_palmar_arch': ('Cung tĩnh mạch gan tay sâu đi kèm cung động mạch gan tay sâu, trên nền các xương bàn tay.',
                              'The deep venous palmar arch accompanies the deep palmar arch on the bases of the metacarpals.', ['wp-deep-venous-palmar-arch', 'els-deep-venous-palmar-arch']),
    'vein.palmar_metacarpal': ('Các tĩnh mạch gan đốt bàn tay đi kèm các động mạch gan đốt bàn tay.', 'The palmar metacarpal veins accompany the palmar metacarpal arteries.', ['wp-deep-venous-palmar-arch', 'els-palmar-metacarpal-veins']),
    'vein.superficial_palmar_arch': ('Cung tĩnh mạch gan tay nông đi kèm cung động mạch gan tay nông.', 'The superficial venous palmar arch accompanies the superficial palmar arch.', ['wp-superficial-venous-palmar-arch', 'els-superficial-venous-palmar-arch']),
    'vein.palmar_digital': ('Các tĩnh mạch gan ngón tay dẫn máu từ mặt gan các ngón tay và nối với các tĩnh mạch mu ngón tay qua các tĩnh mạch gian chỏm.',
                            'The palmar digital veins drain the palmar aspect of the fingers and are connected with the dorsal digital veins by the intercapitular veins.', ['wp-palmar-digital-veins', 'els-palmar-digital-veins']),
    'vein.cephalic': ('Tĩnh mạch đầu chạy lên ở phía ngoài cẳng tay và phía ngoài cơ nhị đầu cánh tay, rồi qua rãnh delta – ngực; tĩnh mạch này dẫn máu từ lớp nông ở phía ngoài bàn tay và cẳng tay.',
                      'The cephalic vein ascends on the lateral side of the forearm and of biceps brachii, then in the deltopectoral groove; it drains the superficial tissues of the lateral side of the hand and forearm.', [V, Y, 'wp-cephalic-vein', UV]),
    'vein.basilic': ('Tĩnh mạch nền chạy lên ở phía trong cẳng tay và cánh tay, tới giữa cánh tay thì xuyên qua mạc vào sâu; tĩnh mạch này dẫn máu từ lớp nông ở phía trong bàn tay và cẳng tay.',
                     'The basilic vein ascends on the medial side of the forearm and arm and pierces the deep fascia at the middle of the arm; it drains the superficial tissues of the medial side of the hand and forearm.', [V, Y, 'wp-basilic-vein', UV]),
    'vein.median_cubital': ('Tĩnh mạch giữa khuỷu nằm ngay dưới da trong hố khuỷu ở mặt trước khuỷu, phía trước cân cơ nhị đầu.',
                            'The median cubital vein lies just beneath the skin in the cubital fossa, in front of the bicipital aponeurosis.', [V, 'wp-median-cubital-vein', TV]),
    'vein.median_antebrachial': ('Tĩnh mạch giữa cẳng tay chạy lên ở mặt trước cẳng tay, dẫn máu từ lớp nông của gan tay và mặt trước cẳng tay.',
                                 'The median antebrachial vein ascends on the anterior aspect of the forearm and drains the superficial tissues of the palm and of the anterior aspect of the forearm.', [Y, UV, 'wp-median-antebrachial-vein']),
    'vein.dorsal_venous_network_hand': ('Mạng lưới tĩnh mạch mu tay nằm ngay dưới da mu tay, dẫn máu từ mặt mu các ngón tay và mu tay.',
                                        'The dorsal venous network of the hand lies just beneath the skin of the dorsum of the hand and drains the dorsal aspect of the fingers and of the hand.', [UV, 'wp-dorsal-venous-network-of-hand']),
    'vein.dorsal_metacarpal': ('Mỗi tĩnh mạch mu đốt bàn tay dẫn máu từ mặt mu của hai ngón tay kề nhau.', 'Each dorsal metacarpal vein drains the dorsal aspect of two adjacent fingers.', [UV, 'wp-dorsal-metacarpal-veins']),
    'vein.dorsal_digital_hand': ('Các tĩnh mạch mu ngón tay chạy dọc hai bờ mặt mu của mỗi ngón và dẫn máu từ các ngón tay.',
                                 'The dorsal digital veins run along both sides of the dorsal aspect of each finger and drain it.', ['els-dorsal-digital-veins-of-hand', UV]),
    'vein.intercapitular_hand': ('Qua các tĩnh mạch gian chỏm bàn tay, máu từ các tĩnh mạch gan ngón tay chảy sang các tĩnh mạch mu ngón tay.',
                                 'Through the intercapitular veins of the hand, blood passes from the palmar to the dorsal digital veins.', ['els-intercapitular-veins-of-hand', 'wp-intercapitular-veins-of-the-hand']),
}

# muscle -> artery (relation supplied_by): from the muscles' own cross-checked blood-supply facts (MUSCLE_FACT above; the
# builder takes that fact's sources)
LATER = set()      # vessels whose data is ready but whose curve is not in the model yet (none now)

SUPPLY = [
    ('pectoralis_major', 'thoracoacromial'), ('pectoralis_minor', 'thoracoacromial'), ('subclavius', 'thoracoacromial'),
    ('serratus_anterior', 'lateral_thoracic'), ('deltoid', 'posterior_circumflex_humeral'), ('teres_minor', 'circumflex_scapular'),
    ('teres_major', 'circumflex_scapular'), ('subscapularis', 'subscapular'), ('latissimus_dorsi', 'thoracodorsal'),
    ('biceps_brachii', 'brachial'), ('coracobrachialis', 'brachial'), ('brachialis', 'radial_recurrent'), ('triceps_brachii', 'deep_brachial'),
    ('brachioradialis', 'radial_recurrent'), ('pronator_teres', 'ulnar'), ('palmaris_longus', 'ulnar'), ('flexor_carpi_ulnaris', 'ulnar'),
    ('flexor_digitorum_superficialis', 'ulnar'), ('flexor_carpi_radialis', 'ulnar'), ('flexor_carpi_radialis', 'radial'),
    ('flexor_digitorum_profundus', 'anterior_interosseous'), ('flexor_pollicis_longus', 'anterior_interosseous'),
    ('pronator_quadratus', 'anterior_interosseous'), ('extensor_carpi_radialis_longus', 'radial'), ('extensor_carpi_radialis_brevis', 'radial'),
    ('extensor_carpi_ulnaris', 'ulnar'), ('supinator', 'radial_recurrent'), ('supinator', 'recurrent_interosseous'),
    ('anconeus', 'recurrent_interosseous'), ('extensor_digitorum', 'posterior_interosseous'), ('extensor_digiti_minimi', 'posterior_interosseous'),
    ('abductor_pollicis_longus', 'posterior_interosseous'), ('extensor_pollicis_brevis', 'posterior_interosseous'),
    ('extensor_pollicis_longus', 'posterior_interosseous'), ('extensor_indicis', 'posterior_interosseous'),
    ('abductor_pollicis_brevis', 'radial'), ('flexor_pollicis_brevis', 'radial'), ('opponens_pollicis', 'radial'),
    ('adductor_pollicis', 'deep_palmar_arch'), ('abductor_digiti_minimi_hand', 'ulnar'), ('flexor_digiti_minimi_brevis_hand', 'ulnar'),
    ('opponens_digiti_minimi', 'ulnar'), ('lumbricals_hand', 'superficial_palmar_arch'), ('palmar_interossei', 'palmar_metacarpal'),
    ('dorsal_interossei_hand', 'dorsal_metacarpal'), ('dorsal_interossei_hand', 'palmar_metacarpal'),
]

# ---------------------------------------------------------------- landmarks (tools/vessels/landmarks.py)
LANDMARK_FILES = ['models/upper_limb/landmarks.json']      # bone landmarks a place on the course may name
FACT_REGIONS = ['upper_limb']                              # packs whose own checked facts a landmark card may show

# veins that begin where other veins end: the "nguyên ủy" landmark is the vein's end on them
VEIN_BEGINS = {
    'vein.axillary': ['vein.basilic', 'vein.brachial'],
    'vein.brachial': ['vein.radial', 'vein.ulnar'],
    'vein.radial': ['vein.deep_palmar_arch'],
    'vein.ulnar': ['vein.superficial_palmar_arch', 'vein.deep_palmar_arch'],
    'vein.cephalic': ['vein.dorsal_venous_network_hand'],
    'vein.basilic': ['vein.dorsal_venous_network_hand'],
    'vein.median_cubital': ['vein.cephalic'],
    'vein.median_antebrachial': ['vein.superficial_palmar_arch'],
}
# the network whose two ends carry on as the cephalic and the basilic vein (its origin fact names both)
ARCH_ENDS = {
    'vein.dorsal_venous_network_hand': (('medial_end', 'đầu trong mạng lưới tĩnh mạch mu tay', 'medial end of the dorsal venous network of the hand'),
                                        ('lateral_end', 'đầu ngoài mạng lưới tĩnh mạch mu tay', 'lateral end of the dorsal venous network of the hand')),
}
# veins whose fact gives a place and no direction: marked along their whole length
WHOLE = {
    'vein.intercapitular_hand': ('between_metacarpal_heads', 'đoạn các tĩnh mạch gian chỏm giữa chỏm các xương bàn tay',
                                 'intercapitular veins between the heads of the metacarpals'),
}

# the named branches kept inside a vessel's part (BRANCHES): each one's checked fact, (vessel, branch id) -> (vi, en, sources)
BRANCH_FACTS = {
    ('artery.thoracoacromial', 'pectoral_branches'): (
        'Các nhánh ngực của động mạch cùng vai ngực đi xuống ở mặt sâu cơ ngực lớn, giữa cơ này và cơ ngực bé.',
        'The pectoral branches of the thoracoacromial artery descend on the deep surface of pectoralis major, between it and pectoralis minor.',
        [Y, 'wp-thoracoacromial-artery']),
    ('artery.thoracoacromial', 'deltoid_branch'): (
        'Nhánh delta của động mạch cùng vai ngực đi xuống trong rãnh delta – ngực, giữa cơ delta và cơ ngực lớn, cùng tĩnh mạch đầu.',
        'The deltoid branch of the thoracoacromial artery descends in the deltopectoral groove, between deltoid and pectoralis major, with the cephalic vein.',
        [Y, 'wp-thoracoacromial-artery']),
    ('artery.thoracoacromial', 'acromial_branch'): (
        'Nhánh cùng vai của động mạch cùng vai ngực chạy ra ngoài tới mạng mạch ở mỏm cùng vai và nối ở đó với các nhánh của động mạch trên vai và động mạch mũ cánh tay sau.',
        'The acromial branch of the thoracoacromial artery runs laterally to the arterial network on the acromion, where it anastomoses with branches of the suprascapular and posterior circumflex humeral arteries.',
        [Y, 'wp-thoracoacromial-artery']),
    ('artery.thoracoacromial', 'clavicular_branch'): (
        'Nhánh đòn của động mạch cùng vai ngực chạy vào trong tới khớp ức – đòn.',
        'The clavicular branch of the thoracoacromial artery runs medially to the sternoclavicular joint.', [Y, 'wp-thoracoacromial-artery']),
    ('artery.anterior_circumflex_humeral', 'ascending_branch'): (
        'Nhánh lên của động mạch mũ cánh tay trước chạy lên trong rãnh gian củ, cấp máu cho chỏm xương cánh tay và khớp vai.',
        'The ascending branch of the anterior circumflex humeral artery ascends in the intertubercular sulcus and supplies the head of the humerus and the shoulder joint.',
        ['wp-anterior-humeral-circumflex-artery', 'els-anterior-circumflex-humeral-artery']),
    ('artery.deep_brachial', 'deltoid_branch'): (
        'Nhánh delta của động mạch cánh tay sâu chạy lên và nối với động mạch mũ cánh tay sau.',
        'The deltoid branch of the deep artery of arm ascends and anastomoses with the posterior circumflex humeral artery.', [Y, UA, 'wp-deep-artery-of-arm']),
    ('artery.inferior_ulnar_collateral', 'posterior_branch'): (
        'Nhánh sau của động mạch bên trụ dưới xuyên qua vách gian cơ trong, vòng ra sau xương cánh tay ở phía trên khuỷu và nối với động mạch bên giữa.',
        'The posterior branch of the inferior ulnar collateral artery pierces the medial intermuscular septum, winds around the posterior aspect of the humerus above the elbow and anastomoses with the medial collateral artery.',
        ['wp-inferior-ulnar-collateral-artery', 'els-inferior-ulnar-collateral-artery']),
    ('artery.ulnar', 'palmar_carpal_branch'): (
        'Nhánh gan cổ tay của động mạch trụ chạy ngang trước cổ tay, ở sau các gân gấp, và nối với nhánh gan cổ tay của động mạch quay.',
        'The palmar carpal branch of the ulnar artery runs across the front of the wrist deep to the flexor tendons and anastomoses with the palmar carpal branch of the radial artery.',
        [Y, 'wp-palmar-carpal-branch-of-ulnar-artery']),
    ('artery.ulnar', 'dorsal_carpal_branch'): (
        'Nhánh mu cổ tay của động mạch trụ chạy ra mu cổ tay và nối với nhánh mu cổ tay của động mạch quay thành cung mu cổ tay.',
        'The dorsal carpal branch of the ulnar artery runs to the dorsum of the wrist and unites with the dorsal carpal branch of the radial artery to form the dorsal carpal arch.',
        [Y, 'wp-dorsal-carpal-arch']),
    ('artery.ulnar', 'deep_palmar_branch'): (
        'Nhánh gan tay sâu của động mạch trụ đi vào sâu giữa các cơ mô út và nối với động mạch quay để tạo nên cung động mạch gan tay sâu.',
        'The deep palmar branch of the ulnar artery passes deep between the hypothenar muscles and joins the radial artery to complete the deep palmar arch.',
        [V, Y, 'wp-deep-palmar-branch-of-ulnar-artery']),
    ('artery.ulnar_recurrent', 'anterior_branch'): (
        'Nhánh trước của động mạch quặt ngược trụ chạy lên giữa cơ cánh tay và cơ sấp tròn, rồi nối với động mạch bên trụ dưới ở trước mỏm trên lồi cầu trong.',
        'The anterior branch of the ulnar recurrent artery ascends between brachialis and pronator teres and anastomoses with the inferior ulnar collateral artery in front of the medial epicondyle.',
        [Y, 'wp-anterior-ulnar-recurrent-artery']),
    ('artery.ulnar_recurrent', 'posterior_branch'): (
        'Nhánh sau của động mạch quặt ngược trụ chạy lên sau mỏm trên lồi cầu trong, giữa hai đầu cơ gấp cổ tay trụ, và nối với các động mạch bên trụ.',
        'The posterior branch of the ulnar recurrent artery ascends behind the medial epicondyle, between the two heads of flexor carpi ulnaris, and anastomoses with the ulnar collateral arteries.',
        [Y, 'wp-posterior-ulnar-recurrent-artery']),
    ('artery.radial', 'palmar_carpal_branch'): (
        'Nhánh gan cổ tay của động mạch quay chạy ngang trước cổ tay, ở sau các gân gấp, và nối với nhánh gan cổ tay của động mạch trụ.',
        'The palmar carpal branch of the radial artery runs across the front of the wrist deep to the flexor tendons and anastomoses with the palmar carpal branch of the ulnar artery.',
        [Y, 'wp-palmar-carpal-branch-of-radial-artery']),
    ('artery.radial', 'superficial_palmar_branch'): (
        'Nhánh gan tay nông của động mạch quay tách ra ngay trước khi động mạch vòng quanh phía ngoài cổ tay, đi vào các cơ mô cái và thường nối với động mạch trụ để tạo nên cung động mạch gan tay nông.',
        'The superficial palmar branch of the radial artery arises just before the artery winds around the lateral side of the wrist, enters the thenar muscles and usually joins the ulnar artery to complete the superficial palmar arch.',
        [V, Y, 'wp-superficial-palmar-branch-of-radial-artery']),
    ('artery.radial', 'dorsal_carpal_branch'): (
        'Nhánh mu cổ tay của động mạch quay chạy ngang vào trong ở mu cổ tay và nối với nhánh mu cổ tay của động mạch trụ thành cung mu cổ tay.',
        'The dorsal carpal branch of the radial artery runs medially across the dorsum of the wrist and unites with the dorsal carpal branch of the ulnar artery to form the dorsal carpal arch.',
        [Y, 'wp-dorsal-carpal-arch']),
    ('artery.anterior_interosseous', 'posterior_branch'): (
        'Nhánh sau của động mạch gian cốt trước xuyên qua màng gian cốt cẳng tay ở bờ trên cơ sấp vuông ra mặt sau cẳng tay, rồi đi xuống nối với cung mu cổ tay.',
        'The posterior branch of the anterior interosseous artery pierces the interosseous membrane at the upper border of pronator quadratus, reaches the posterior aspect of the forearm and descends to join the dorsal carpal arch.',
        [Y, UA, 'wp-anterior-interosseous-artery']),
    ('artery.deep_palmar_arch', 'perforating_branches'): (
        'Các nhánh xuyên của cung động mạch gan tay sâu đi qua các khoảng giữa các xương bàn tay ra mu tay và nối với các động mạch mu đốt bàn tay.',
        'The perforating branches of the deep palmar arch pass between the metacarpals to the dorsum of the hand and anastomose with the dorsal metacarpal arteries.',
        [Y, UA, 'wp-dorsal-metacarpal-arteries']),
}
# a named branch that is the vessel's own line from the place where another one leaves it: vessel -> (branch id, vi, en, the
# source line that leaves it there). The ulnar recurrent artery is a short trunk; its larger, posterior branch goes straight on.
BRANCH_BEYOND = {
    'artery.ulnar_recurrent': ('posterior_branch', 'nhánh sau động mạch quặt ngược trụ', 'posterior branch of the ulnar recurrent artery',
                               'built:anterior_ulnar_recurrent_artery'),
}

# places on a vessel's course that the books name: (vessel, id, vi, en, where, facts); the forms of `where`: landmarks.py
#   facts: 'origin' / 'function' / 'pulse' ... (the vessel's own checked facts) or a fact id; the place's COURSE_FACTS entry comes first
# VTT: động mạch cánh tay "đến dưới nếp gấp khuỷu 3 cm"; động mạch quay "vòng quanh mỏm trâm quay, qua hõm lào giải phẫu",
# "qua khe giữa hai đầu cơ gian cốt mu tay thứ nhất", its pulse "ở ngay trên cổ tay"; tĩnh mạch đầu "trong rãnh delta - ngực";
# tĩnh mạch nền "đến giữa cánh tay, nó xuyên vào sâu". Y Hà Nội: động mạch nách in three parts by cơ ngực bé; động mạch mũ
# vai "qua tam giác bả vai"; động mạch mũ cánh tay sau "chui qua lỗ tứ giác"; động mạch cánh tay sâu "chui qua tam giác cánh
# tay tam đầu"; động mạch trụ at the wrist beside xương đậu; the arteries behind mỏm trên lồi cầu trong and ngoài.
COURSE = [
    ('artery.axillary', 'above_pectoralis_minor', 'đoạn động mạch nách ở trên cơ ngực bé', 'axillary artery above pectoralis minor',
     ('before', 'muscle.pectoralis_minor'), []),
    ('artery.axillary', 'behind_pectoralis_minor', 'đoạn động mạch nách ở sau cơ ngực bé', 'axillary artery behind pectoralis minor',
     ('behind', 'muscle.pectoralis_minor'), []),
    ('artery.axillary', 'below_pectoralis_minor', 'đoạn động mạch nách ở dưới cơ ngực bé', 'axillary artery below pectoralis minor',
     ('after', 'muscle.pectoralis_minor'), []),
    ('artery.circumflex_scapular', 'triangular_space', 'đoạn động mạch mũ vai trong tam giác bả vai', 'circumflex scapular artery in the triangular space',
     ('space', 'muscle.teres_minor', 'muscle.teres_major'), ['function']),
    ('artery.anterior_circumflex_humeral', 'surgical_neck', 'đoạn động mạch mũ cánh tay trước ở trước cổ phẫu thuật xương cánh tay',
     'anterior circumflex humeral artery in front of the surgical neck of the humerus', ('past', 'humerus.surgical_neck'), ['function']),
    ('artery.posterior_circumflex_humeral', 'quadrangular_space', 'đoạn động mạch mũ cánh tay sau trong lỗ tứ giác',
     'posterior circumflex humeral artery in the quadrangular space', ('space', 'muscle.teres_minor', 'muscle.teres_major'), ['function']),
    ('artery.posterior_circumflex_humeral', 'surgical_neck', 'đoạn động mạch mũ cánh tay sau ở sau cổ phẫu thuật xương cánh tay',
     'posterior circumflex humeral artery behind the surgical neck of the humerus', ('past', 'humerus.surgical_neck'),
     ['f.humerus.surgical_neck.axillary_nerve', 'function']),
    ('artery.brachial', 'cubital_fossa', 'đoạn động mạch cánh tay trong hố khuỷu ở mặt trước khuỷu', 'brachial artery in the cubital fossa',
     ('below', 'humerus.medial_epicondyle'), ['pulse', 'function']),
    ('artery.deep_brachial', 'triangular_interval', 'đoạn động mạch cánh tay sâu trong tam giác cánh tay tam đầu', 'deep artery of arm in the triangular interval',
     ('space', 'muscle.teres_major', 'muscle.triceps_brachii'), []),
    ('artery.deep_brachial', 'radial_groove', 'đoạn động mạch cánh tay sâu trong rãnh thần kinh quay', 'deep artery of arm in the radial groove',
     ['humerus.radial_groove'], ['f.humerus.radial_groove.radial_nerve', 'function']),
    ('artery.superior_ulnar_collateral', 'behind_medial_epicondyle', 'đoạn động mạch bên trụ trên ở sau mỏm trên lồi cầu trong',
     'superior ulnar collateral artery behind the medial epicondyle', ['humerus.medial_epicondyle'], ['function']),
    ('artery.recurrent_interosseous', 'behind_lateral_epicondyle', 'đoạn động mạch quặt ngược gian cốt ở sau mỏm trên lồi cầu ngoài',
     'recurrent interosseous artery behind the lateral epicondyle', ['humerus.lateral_epicondyle'], ['function']),
    ('artery.ulnar', 'lateral_to_pisiform', 'đoạn động mạch trụ ở phía ngoài xương đậu', 'ulnar artery lateral to the pisiform', ['pisiform'], ['function']),
    # (between the tendons of brachioradialis and flexor carpi radialis, about 25 mm above the styloid process)
    ('artery.radial', 'front_of_radius', 'đoạn động mạch quay ở trước đầu dưới xương quay', 'radial artery in front of the lower end of the radius',
     ('height', .882), ['pulse']),
    ('artery.radial', 'anatomical_snuffbox', 'đoạn động mạch quay trong hõm lào giải phẫu', 'radial artery in the anatomical snuffbox',
     ['scaphoid', 'trapezium'], ['function', 'pulse']),
    ('artery.radial', 'first_interosseous', 'đoạn động mạch quay giữa hai đầu cơ gian cốt mu tay thứ nhất',
     'radial artery between the two heads of the first dorsal interosseous', ['metacarpal_1.base', 'metacarpal_2.base'], ['function']),
    ('vein.cephalic', 'deltopectoral_groove', 'đoạn tĩnh mạch đầu trong rãnh delta – ngực', 'cephalic vein in the deltopectoral groove',
     ('groove', 'muscle.deltoid', 'muscle.pectoralis_major'), ['function']),
    # (the height where the model's vein goes from the skin to beneath the fascia, beside brachialis and biceps brachii)
    ('vein.basilic', 'through_fascia', 'đoạn tĩnh mạch nền xuyên qua mạc cánh tay', 'basilic vein piercing the deep fascia of the arm',
     ('height', 1.195), ['function']),
]
# facts of the course places (two sources each)
COURSE_FACTS = {
    'above_pectoralis_minor': ('Đoạn thứ nhất của động mạch nách nằm trên cơ ngực bé và cho một nhánh: động mạch ngực trên.',
                               'The first part of the axillary artery lies above pectoralis minor and gives off one branch, the superior thoracic artery.',
                               [Y, UA, TA, 'wp-axillary-artery']),
    'behind_pectoralis_minor': ('Đoạn thứ hai của động mạch nách nằm sau cơ ngực bé và cho hai nhánh: động mạch cùng vai ngực và động mạch ngực ngoài.',
                                'The second part of the axillary artery lies behind pectoralis minor and gives off two branches, the thoracoacromial and lateral thoracic arteries.',
                                [UA, TA, 'wp-axillary-artery']),
    'below_pectoralis_minor': ('Đoạn thứ ba của động mạch nách nằm dưới cơ ngực bé và cho ba nhánh: động mạch dưới vai, động mạch mũ cánh tay trước và động mạch mũ cánh tay sau.',
                               'The third part of the axillary artery lies below pectoralis minor and gives off three branches, the subscapular and the anterior and posterior circumflex humeral arteries.',
                               [Y, UA, TA, 'wp-axillary-artery']),
    'triangular_interval': ('Động mạch cánh tay sâu cùng thần kinh quay đi qua tam giác cánh tay tam đầu, ngay dưới cơ tròn lớn, để ra khu cánh tay sau.',
                            'The deep artery of arm passes with the radial nerve through the triangular interval, just below teres major, to the posterior compartment of the arm.',
                            [Y, 'tma-triangular-interval']),
}
# clinical facts, on the vessel's card and on the course place that names them: vessel -> (id, vi, en, sources)
CLINICAL = {
    'artery.axillary': ('ligature', 'Thắt động mạch nách ở giữa động mạch dưới vai và các động mạch mũ cánh tay rất nguy hiểm, vì các vòng nối quanh vai và quanh ngực không nối với vòng nối ở cánh tay.',
                        'Ligation of the axillary artery between the subscapular and the circumflex humeral arteries is dangerous, because the anastomoses around the shoulder and the chest do not communicate with those of the arm.', [V, Y]),
    'artery.brachial': ('pulse', 'Có thể bắt mạch của động mạch cánh tay ở mặt trước khuỷu, ngay phía trong gân cơ nhị đầu cánh tay; huyết áp thường được đo ở động mạch này.',
                        'The brachial pulse can be palpated in front of the elbow, just medial to the tendon of biceps brachii; blood pressure is usually measured on this artery.', [Y, 'wp-brachial-artery', 'tma-cubital-fossa']),
    'artery.deep_brachial': ('fracture', 'Gãy thân xương cánh tay có thể làm tổn thương động mạch cánh tay sâu và thần kinh quay trong rãnh thần kinh quay.',
                             'A fracture of the shaft of the humerus can injure the deep artery of arm and the radial nerve in the radial groove.', ['tma-humerus', UA]),
    'artery.posterior_circumflex_humeral': ('fracture', 'Gãy cổ phẫu thuật xương cánh tay có thể làm tổn thương động mạch mũ cánh tay sau và thần kinh nách.',
                                            'A fracture of the surgical neck of the humerus can injure the posterior circumflex humeral artery and the axillary nerve.', ['tma-humerus', 'wp-surgical-neck-of-the-humerus']),
    'artery.radial': ('pulse', 'Có thể bắt mạch của động mạch quay ở ngay trên cổ tay, trước đầu dưới xương quay, và trong hõm lào giải phẫu.',
                      'The radial pulse can be palpated just above the wrist, in front of the lower end of the radius, and in the anatomical snuffbox.', [V, Y, 'wp-radial-artery', 'tma-anatomical-snuffbox']),
    'vein.median_cubital': ('venipuncture', 'Tĩnh mạch giữa khuỷu là nơi thường dùng để lấy máu và tiêm tĩnh mạch.',
                            'The median cubital vein is a common site for venepuncture and for intravenous injection.', [V, 'wp-median-cubital-vein', TV]),
}
# further checked facts on a vessel's card, after what it supplies: vessel -> [(id, kind, vi, en, sources)]
MORE = {
    'vein.cephalic': [('snuffbox', 'course', 'Ở cổ tay, tĩnh mạch đầu chạy qua hõm lào giải phẫu, ngay dưới da.',
                       'At the wrist the cephalic vein crosses the anatomical snuffbox, just beneath the skin.', ['tma-anatomical-snuffbox', 'wp-cephalic-vein'])],
}


def _f(eid, what):
    return f'f.{MID}.{eid.replace(".", "_")}.{what}'


# vessel -> bone landmark, ligament or space, each on the checked fact that says it: (a, type, b, fact id)
RELATIONS = [
    ('artery.axillary', 'borders', 'clavicle.body', _f('artery.axillary', 'origin')),
    ('artery.axillary', 'borders', 'rib_1', _f('artery.axillary', 'origin')),
    ('artery.anterior_circumflex_humeral', 'runs_on', 'humerus.surgical_neck', _f('artery.anterior_circumflex_humeral', 'function')),
    ('artery.anterior_circumflex_humeral', 'runs_on', 'humerus.intertubercular_sulcus', _f('artery.anterior_circumflex_humeral', 'ascending_branch')),
    ('artery.posterior_circumflex_humeral', 'runs_on', 'humerus.surgical_neck', _f('artery.posterior_circumflex_humeral', 'function')),
    ('artery.deep_brachial', 'runs_on', 'humerus.radial_groove', _f('artery.deep_brachial', 'function')),
    ('artery.superior_ulnar_collateral', 'borders', 'humerus.medial_epicondyle', _f('artery.superior_ulnar_collateral', 'function')),
    ('artery.inferior_ulnar_collateral', 'borders', 'humerus.medial_epicondyle', _f('artery.inferior_ulnar_collateral', 'function')),
    ('artery.ulnar_recurrent', 'borders', 'humerus.medial_epicondyle', _f('artery.ulnar_recurrent', 'function')),
    ('artery.recurrent_interosseous', 'borders', 'humerus.lateral_epicondyle', _f('artery.recurrent_interosseous', 'function')),
    ('artery.anterior_interosseous', 'borders', 'lig.interosseous_membrane_forearm', _f('artery.anterior_interosseous', 'function')),
    ('artery.posterior_interosseous', 'borders', 'lig.interosseous_membrane_forearm', _f('artery.posterior_interosseous', 'function')),
    ('artery.ulnar', 'borders', 'pisiform', _f('artery.ulnar', 'function')),
    ('artery.radial', 'passes_through', 'space.anatomical_snuffbox', _f('artery.radial', 'function')),
    ('artery.deep_palmar_arch', 'runs_on', 'metacarpal_2.base', _f('artery.deep_palmar_arch', 'function')),
    ('artery.deep_palmar_arch', 'runs_on', 'metacarpal_3.base', _f('artery.deep_palmar_arch', 'function')),
    ('artery.deep_palmar_arch', 'runs_on', 'metacarpal_4.base', _f('artery.deep_palmar_arch', 'function')),
    ('vein.axillary', 'borders', 'rib_1', _f('vein.axillary', 'origin')),
    ('vein.anterior_circumflex_humeral', 'runs_on', 'humerus.surgical_neck', _f('vein.anterior_circumflex_humeral', 'function')),
    ('vein.deep_brachial', 'runs_on', 'humerus.radial_groove', _f('vein.deep_brachial', 'function')),
    ('vein.anterior_interosseous', 'borders', 'lig.interosseous_membrane_forearm', _f('vein.anterior_interosseous', 'function')),
    ('vein.cephalic', 'passes_through', 'space.anatomical_snuffbox', _f('vein.cephalic', 'snuffbox')),
]


# ---------------------------------------------------------------- memory tips
# Real, circulating mnemonics only, each read in two sources (2026-12-22): the English words are quoted as they are in both
# views (the person's exception, 2026-12-16), with their meaning spelled out in Vietnamese (data_leg.py's schema). Every
# other vessel: the sources searched (TIPS_CHECKED).
def _pair(tid, subject, srcs, vi, en, why_vi, why_en, refers):
    en_tip = {'id': tid, 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['en'],
              'origin': {'type': 'circulating-en', 'label': 'Mẹo nhớ quốc tế', 'sources': [{'ref': s} for s in srcs], 'wording_copied': True},
              'text': {'vi': vi, 'en': en}, 'why': {'vi': why_vi, 'en': why_en}, 'refers_to': refers,
              'checked': {'vi_reader': None, 'status': 'checked'}}
    vi_tip = {'id': tid + '.vi', 'subject': subject, 'kind': 'rule', 'rating': 'clean', 'langs': ['vi'],
              'origin': {'type': 'adapted-vi', 'label': 'Mẹo nhớ', 'adapted_from': tid, 'sources': [{'ref': s} for s in srcs], 'wording_copied': False},
              'text': {'vi': vi}, 'why': {'vi': why_vi}, 'refers_to': refers, 'checked': {'vi_reader': None, 'status': 'checked'}}
    return [en_tip, vi_tip]


_PIE = (['wp-axillary-artery', 'brainscape-axillary-artery'],
        '“She Tastes Like Sweet Apple Pie” (giữ nguyên tiếng Anh): sáu nhánh của động mạch nách, từ trên xuống. Superior thoracic (động mạch ngực trên), Thoracoacromial (động mạch cùng vai ngực), Lateral thoracic (động mạch ngực ngoài), Subscapular (động mạch dưới vai), Anterior circumflex humeral (động mạch mũ cánh tay trước), Posterior circumflex humeral (động mạch mũ cánh tay sau).',
        'She Tastes Like Sweet Apple Pie: the six branches of the axillary artery from above down. Superior thoracic, Thoracoacromial, Lateral thoracic, Subscapular, Anterior circumflex humeral, Posterior circumflex humeral.',
        'Các chữ cái đầu giữ đúng thứ tự: một nhánh ở đoạn thứ nhất, hai nhánh ở đoạn thứ hai, ba nhánh ở đoạn thứ ba.',
        'The first letters keep the order: one branch from the first part, two from the second and three from the third.')
_CADP = (['kh-axillary-artery', 'sdn-anatomy-mnemonics'],
         '“Cadavers Are Dead People” (giữ nguyên tiếng Anh): bốn nhánh của động mạch cùng vai ngực. Clavicular (nhánh đòn), Acromial (nhánh cùng vai), Deltoid (nhánh delta), Pectoral (nhánh ngực).',
         'Cadavers Are Dead People: the four branches of the thoracoacromial artery. Clavicular, Acromial, Deltoid, Pectoral.',
         'Mỗi chữ cái đầu là một nhánh.', 'Each first letter is one branch.')
_BEER = (['tma-cubital-fossa', 'osmosis-cubital-fossa'],
         '“Really Need Beer To Be At My Nicest” (giữ nguyên tiếng Anh): các thành phần trong hố khuỷu ở mặt trước khuỷu, từ ngoài vào trong. Radial Nerve (thần kinh quay), Biceps Tendon (gân cơ nhị đầu cánh tay), Brachial Artery (động mạch cánh tay), Median Nerve (thần kinh giữa).',
         'Really Need Beer To Be At My Nicest: the contents of the cubital fossa from lateral to medial. Radial Nerve, Biceps Tendon, Brachial Artery, Median Nerve.',
         'Từng cặp chữ cái đầu giữ đúng thứ tự từ ngoài vào trong: động mạch cánh tay nằm giữa gân cơ nhị đầu và thần kinh giữa.',
         'Each pair of first letters keeps the order from lateral to medial: the brachial artery lies between the biceps tendon and the median nerve.')


def tips():
    return {
        'artery.axillary': _pair('artery.axillary.r1', 'artery.axillary', *_PIE,
                                 [_f('artery.axillary', w) for w in ('above_pectoralis_minor', 'behind_pectoralis_minor', 'below_pectoralis_minor')]),
        'artery.thoracoacromial': _pair('artery.thoracoacromial.r1', 'artery.thoracoacromial', *_CADP, [_f('artery.thoracoacromial', 'function')]),
        'artery.brachial': _pair('artery.brachial.r1', 'artery.brachial', *_BEER, [_f('artery.brachial', 'pulse')]),
    }


DROPPED_SOURCES = []
_TMA = 'https://teachmeanatomy.info/upper-limb/'
_UAMS = 'https://medicine.uams.edu/neuroscience/education/medical-school-courses/human-structure-module/anatomy-tables/'
_ELS = 'https://www.elsevier.com/resources/anatomy/cardiovascular-system/'
SOURCES = [
    {'id': TA, 'title': 'Arterial Supply to the Upper Limb', 'publisher': 'teachmeanatomy', 'url': _TMA + 'vessels/arteries/'},
    {'id': TV, 'title': 'Venous Drainage of the Upper Limb', 'publisher': 'teachmeanatomy', 'url': _TMA + 'vessels/veins/'},
    {'id': UA, 'title': 'Arteries of the upper limb (anatomy tables)', 'publisher': 'University of Arkansas for Medical Sciences', 'url': _UAMS + 'artery-tables/arteries-of-the-upper-limb/'},
    {'id': UV, 'title': 'Selected veins of the upper limb (anatomy tables)', 'publisher': 'University of Arkansas for Medical Sciences', 'url': _UAMS + 'vein-tables/selected-veins-of-the-upper-limb/'},
    {'id': SP, 'title': 'Anatomy, Shoulder and Upper Limb, Veins (StatPearls)', 'publisher': 'StatPearls', 'url': 'https://www.ncbi.nlm.nih.gov/books/NBK546676/'},
    {'id': RPV, 'title': 'Axillary vein', 'publisher': 'Radiopaedia', 'url': 'https://radiopaedia.org/articles/axillary-vein-1'},
    {'id': RPH, 'title': 'Arterial supply to the hand', 'publisher': 'Radiopaedia', 'url': 'https://www.radiopaedia.org/articles/arterial-supply-to-the-hand-1'},
    {'id': KHA, 'title': 'Axillary vein (Kenhub)', 'publisher': 'Kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/axillary-vein'},
    {'id': KHB, 'title': 'The brachial vein (Kenhub)', 'publisher': 'Kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/the-brachial-vein'},
    {'id': 'kh-axillary-artery', 'title': 'The axillary artery (Kenhub)', 'publisher': 'Kenhub', 'url': 'https://kenhub.com/en/library/anatomy/the-axillary-artery'},
    {'id': 'tma-cubital-fossa', 'title': 'The cubital fossa (TeachMeAnatomy)', 'publisher': 'teachmeanatomy', 'url': _TMA + 'areas/cubital-fossa/'},   # (as tools/sheets lists it)
    {'id': 'tma-anatomical-snuffbox', 'title': 'The Anatomical Snuffbox', 'publisher': 'teachmeanatomy', 'url': _TMA + 'areas/anatomical-snuffbox/'},
    {'id': 'tma-quadrangular-space', 'title': 'Quadrangular Space', 'publisher': 'teachmeanatomy', 'url': _TMA + 'areas/quadrangular-space/'},
    {'id': 'tma-triangular-space', 'title': 'Triangular Space', 'publisher': 'teachmeanatomy', 'url': _TMA + 'areas/triangular-space/'},
    {'id': 'tma-triangular-interval', 'title': 'Triangular Interval', 'publisher': 'teachmeanatomy', 'url': _TMA + 'areas/triangular-interval/'},
    {'id': 'pmc-13378872', 'title': 'Profunda Brachii Vein Revisited', 'publisher': 'PubMed Central', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC13378872/'},
    {'id': 'core-250625228', 'title': 'Head and Neck Reconstruction with Free Flaps Based on the Thoracodorsal System', 'publisher': 'CORE', 'url': 'https://core.ac.uk/download/250625228.pdf'},
    {'id': 'dc-thoracodorsal-vein', 'title': 'Thoracodorsal vein (DocCheck Flexikon)', 'publisher': 'DocCheck', 'url': 'https://flexikon.doccheck.com/de/Corpus:Thoracodorsal_vein'},
    {'id': 'brainscape-axillary-artery', 'title': 'Branches of the axillary artery (Brainscape flashcards)', 'publisher': 'Brainscape', 'url': 'https://www.brainscape.com/flashcards/4290049/packs/6423726'},
    {'id': 'sdn-anatomy-mnemonics', 'title': 'Anatomy mnemonics (Student Doctor Network)', 'publisher': 'Student Doctor Network', 'url': 'https://forums.studentdoctor.net/threads/anatomy-mnemonics.307356/page-2'},
    {'id': 'osmosis-cubital-fossa', 'title': 'Cubital fossa (Osmosis)', 'publisher': 'osmosis', 'url': 'https://www.osmosis.org/answers/cubital-fossa'},
]
# Elsevier Complete Anatomy pages: id (els-...) -> (title, page)
ELS = {
    'thoracoacromial-vein': ('Thoracoacromial vein', 'veins/thoracoacromial-vein/23673'),
    'circumflex-scapular-vein': ('Circumflex scapular vein', 'veins/circumflex-scapular-vein-right/24138'),
    'subscapular-vein': ('Subscapular vein', 'veins/subscapular-vein/20730'),
    'thoracodorsal-vein': ('Thoracodorsal vein', 'veins/thoracodorsal-vein-left/21756'),
    'anterior-circumflex-humeral-vein': ('Anterior circumflex humeral vein', 'veins/anterior-circumflex-humeral-vein-left/20721'),
    'posterior-circumflex-humeral-vein': ('Posterior circumflex humeral vein', 'veins/posterior-circumflex-humeral-vein-left/19094'),
    'deep-brachial-vein': ('Deep brachial vein', 'veins/deep-brachial-vein-right/23003'),
    'lateral-thoracic-vein': ('Lateral thoracic vein', 'veins/lateral-thoracic-vein/20295'),
    'anterior-interosseous-veins': ('Anterior interosseous veins', 'veins/anterior-interosseous-veins-right/17315'),
    'posterior-interosseous-veins': ('Posterior interosseous veins', 'veins/posterior-interosseous-veins-left/23577'),
    'deep-venous-palmar-arch': ('Deep venous palmar arch', 'veins/deep-venous-palmar-arch-right/23680'),
    'superficial-venous-palmar-arch': ('Superficial venous palmar arch', 'veins/superficial-venous-palmar-arch-right/23964'),
    'palmar-metacarpal-veins': ('Palmar metacarpal veins', 'veins/palmar-metacarpal-veins/19594'),
    'palmar-digital-veins': ('Palmar digital veins', 'veins/palmar-digital-veins/23916'),
    'intercapitular-veins-of-hand': ('Intercapitular veins of hand', 'veins/intercapitular-veins-of-hand-right/21666'),
    'dorsal-digital-veins-of-hand': ('Dorsal digital veins of hand', 'veins/dorsal-digital-veins-of-hand/21343'),
    'dorsal-metacarpal-arteries': ('Dorsal metacarpal arteries', 'arteries/dorsal-metacarpal-arteries/24107'),
    'anterior-circumflex-humeral-artery': ('Anterior circumflex humeral artery', 'arteries/anterior-circumflex-humeral-artery/20091'),
    'inferior-ulnar-collateral-artery': ('Inferior ulnar collateral artery', 'arteries/inferior-ulnar-collateral-artery/17817'),
}
SOURCES += [{'id': 'els-' + k, 'title': t + ' (Elsevier Complete Anatomy)', 'publisher': 'Elsevier', 'url': _ELS + page} for k, (t, page) in ELS.items()]
# the Wikipedia article of each vessel: id -> page title
WP = {
    'wp-axillary-artery': 'Axillary artery', 'wp-superior-thoracic-artery': 'Superior thoracic artery', 'wp-thoracoacromial-artery': 'Thoracoacromial artery',
    'wp-lateral-thoracic-artery': 'Lateral thoracic artery', 'wp-subscapular-artery': 'Subscapular artery', 'wp-circumflex-scapular-artery': 'Circumflex scapular artery',
    'wp-thoracodorsal-artery': 'Thoracodorsal artery', 'wp-anterior-humeral-circumflex-artery': 'Anterior humeral circumflex artery',
    'wp-posterior-humeral-circumflex-artery': 'Posterior humeral circumflex artery', 'wp-brachial-artery': 'Brachial artery',
    'wp-deep-artery-of-arm': 'Deep artery of arm', 'wp-medial-collateral-artery': 'Medial collateral artery',
    'wp-superior-ulnar-collateral-artery': 'Superior ulnar collateral artery', 'wp-inferior-ulnar-collateral-artery': 'Inferior ulnar collateral artery',
    'wp-ulnar-artery': 'Ulnar artery', 'wp-anterior-ulnar-recurrent-artery': 'Anterior ulnar recurrent artery',
    'wp-posterior-ulnar-recurrent-artery': 'Posterior ulnar recurrent artery', 'wp-common-interosseous-artery': 'Common interosseous artery',
    'wp-anterior-interosseous-artery': 'Anterior interosseous artery', 'wp-posterior-interosseous-artery': 'Posterior interosseous artery',
    'wp-interosseous-recurrent-artery': 'Interosseous recurrent artery', 'wp-superficial-palmar-arch': 'Superficial palmar arch',
    'wp-common-palmar-digital-arteries': 'Common palmar digital arteries', 'wp-proper-palmar-digital-arteries': 'Proper palmar digital arteries',
    'wp-palmar-carpal-branch-of-ulnar-artery': 'Palmar carpal branch of ulnar artery', 'wp-deep-palmar-branch-of-ulnar-artery': 'Deep palmar branch of ulnar artery',
    'wp-radial-artery': 'Radial artery', 'wp-radial-recurrent-artery': 'Radial recurrent artery',
    'wp-palmar-carpal-branch-of-radial-artery': 'Palmar carpal branch of radial artery',
    'wp-superficial-palmar-branch-of-radial-artery': 'Superficial palmar branch of radial artery', 'wp-dorsal-carpal-arch': 'Dorsal carpal arch',
    'wp-dorsal-metacarpal-arteries': 'Dorsal metacarpal arteries', 'wp-princeps-pollicis-artery': 'Princeps pollicis artery',
    'wp-radial-artery-of-index-finger': 'Radial artery of index finger', 'wp-deep-palmar-arch': 'Deep palmar arch',
    'wp-palmar-metacarpal-arteries': 'Palmar metacarpal arteries', 'wp-axillary-vein': 'Axillary vein', 'wp-lateral-thoracic-vein': 'Lateral thoracic vein',
    'wp-brachial-veins': 'Brachial veins', 'wp-radial-veins': 'Radial veins', 'wp-ulnar-veins': 'Ulnar veins',
    'wp-deep-venous-palmar-arch': 'Deep venous palmar arch', 'wp-superficial-venous-palmar-arch': 'Superficial venous palmar arch',
    'wp-palmar-digital-veins': 'Palmar digital veins', 'wp-cephalic-vein': 'Cephalic vein', 'wp-basilic-vein': 'Basilic vein',
    'wp-median-cubital-vein': 'Median cubital vein', 'wp-median-antebrachial-vein': 'Median antebrachial vein',
    'wp-dorsal-venous-network-of-hand': 'Dorsal venous network of hand', 'wp-dorsal-metacarpal-veins': 'Dorsal metacarpal veins',
    'wp-intercapitular-veins-of-the-hand': 'Intercapitular veins of the hand', 'wp-surgical-neck-of-the-humerus': 'Surgical neck of the humerus',
}
SOURCES += [{'id': k, 'title': v + ' (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/' + v.replace(' ', '_')}
            for k, v in WP.items()]

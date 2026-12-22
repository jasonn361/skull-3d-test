"""Arm vessels (arteries and veins of the upper limb), right side; the left is the mirrored ghost like the arm muscles and
nerves.

The list follows the VTT lecture (7.2.3 Giải phẫu mạch máu chi trên, book pages 167 to 173: động mạch nách, cánh tay, trụ,
quay; tĩnh mạch sâu, tĩnh mạch nông), and the Y Hà Nội chapter "Mạch máu chi trên và mạch máu chi dưới" where VTT is silent
(the smaller branches in the forearm and the hand, the hand's networks of veins). Groups, names and facts: data_arm.py.

PARTS: part id -> source pieces, spelled as in leg.py; the first piece is the vessel itself, the others are its named branches
("nhánh ..."), shown as its landmarks. A named artery or vein is a part of its own. "built:<id>" = drawn from the textbook
course in routes_arm.py (DRAWN), because Z-Anatomy has no such curve, or has it wrong.
"Object#0<@x,y,z" ends at the point of the finished line nearest to (x, y, z): where the textbook gives a vessel another name
at a landmark."""

R = lambda n: n + '.r'
# where one line of the source changes its name
AXILLARY_END = '@-.1556,1.309,-.0187'       # the lower border of pectoralis major: from here on the brachial artery
ARCH_ULNAR = '@-.2560,.8277,.0275'          # the ulnar artery's deep branch meets the deep palmar arch behind the flexor tendons
ARCH_RADIAL = '@-.2845,.8340,.0275'         # the radial artery comes out between the heads of the first dorsal interosseous
SUPERFICIAL_JOIN = '@-.2805,.8200,.0375'    # the radial artery's superficial palmar branch leaves the ball of the thumb
CARPAL_JOIN = '@-.2600,.8665,.0258'         # the two palmar carpal branches meet in the middle of the wrist
RECURRENT_JOIN = '@-.2440,1.1080,-.0245'    # the radial collateral and the radial recurrent artery meet in front of the lateral epicondyle

ARTERIES = [
    # động mạch nách
    # (Z-Anatomy's "Axillary artery" ends behind pectoralis minor; the third part is the start of its "Brachial artery")
    ('artery.axillary_r', [f'Axillary artery.r+Brachial artery.r#0<{AXILLARY_END}']),
    ('artery.superior_thoracic_r', ['built:superior_thoracic_artery']),
    ('artery.thoracoacromial_r', [R('Thoraco-acromial artery'), R('Pectoral branches of thoraco-acromial artery'),
                                  'built:clavicular_branch', 'built:acromial_branch', 'built:deltoid_branch']),
    ('artery.lateral_thoracic_r', [R('Lateral thoracic artery')]),
    ('artery.subscapular_r', [R('Subscapular artery')]),
    ('artery.circumflex_scapular_r', [R('Circumflex scapular artery')]),
    ('artery.thoracodorsal_r', [R('Thoracodorsal artery')]),
    ('artery.anterior_circumflex_humeral_r', [R('Anterior circumflex humeral artery') + '#0', R('Anterior circumflex humeral artery') + '#1']),
    ('artery.posterior_circumflex_humeral_r', [R('Posterior circumflex humeral artery')]),
    # động mạch cánh tay
    ('artery.brachial_r', [f'Brachial artery.r#0>{AXILLARY_END}']),
    ('artery.deep_brachial_r', [R('Deep brachial artery'), 'built:deltoid_branch_of_deep_brachial_artery']),
    ('artery.middle_collateral_r', [R('Middle collateral artery')]),
    # (one line in the source with the radial recurrent artery)
    ('artery.radial_collateral_r', [f'Radial collateral artery.r#0<{RECURRENT_JOIN}']),
    ('artery.superior_ulnar_collateral_r', [R('Superior ulnar collateral artery')]),
    ('artery.inferior_ulnar_collateral_r', [R('Inferior ulnar collateral artery'), 'built:posterior_branches_of_inferior_ulnar_collateral_artery']),
    # động mạch trụ
    # (Z-Anatomy keeps its deep palmar branch in one line with the deep palmar arch, its palmar carpal branch in one with the
    #  radial artery's, and the branch to the inner side of the little finger with the dorsal metacarpal arteries)
    ('artery.ulnar_r', [R('Ulnar artery'), f'Deep palmar arch.r#0<{ARCH_ULNAR}', f'Palmar carpal branch of radial artery.r#0>{CARPAL_JOIN}',
                        R('Dorsal carpal branch of ulnar artery'), R('Dorsal metacarpal arteries') + '#1']),
    # (Z-Anatomy's object is the posterior one of the two)
    ('artery.ulnar_recurrent_r', ['(Ulnar recurrent artery).r', 'built:anterior_ulnar_recurrent_artery']),
    ('artery.common_interosseous_r', [R('Common interosseous artery')]),
    ('artery.anterior_interosseous_r', ['built:anterior_interosseous_artery']),
    # (Z-Anatomy's "Posterior interosseous artery" runs down in front of the interosseous membrane)
    ('artery.posterior_interosseous_r', ['built:posterior_interosseous_artery']),
    ('artery.recurrent_interosseous_r', [R('Recurrent interosseous artery')]),
    ('artery.superficial_palmar_arch_r', [f'Superficial palmar arch.r#0<{SUPERFICIAL_JOIN}']),
    ('artery.common_palmar_digital_r', [R('Common palmar digital arteries') + '#1,2,3']),
    ('artery.proper_palmar_digital_r', [R('Proper palmar digital arteries') + '#3,4,5,6,7,8,9']),
    # động mạch quay
    ('artery.radial_r', [f'Radial artery.r+Deep palmar arch.r#0>{ARCH_RADIAL}', f'Palmar carpal branch of radial artery.r#0<{CARPAL_JOIN}',
                         f'Superficial palmar arch.r#0>{SUPERFICIAL_JOIN}', R('Dorsal carpal anastomosis')]),
    ('artery.radial_recurrent_r', [f'Radial collateral artery.r#0>{RECURRENT_JOIN}']),
    ('artery.first_dorsal_metacarpal_r', [R('Dorsal metacarpal arteries') + '#4', R('Dorsal digital arteries of hand') + '#7']),
    # (Z-Anatomy's first "palmar metacarpal artery" is the trunk of the princeps pollicis; the two arteries of the thumb are
    #  among its proper palmar digital arteries, and its first "common palmar digital artery" leads to the outer side of the
    #  index finger: that is the radialis indicis)
    ('artery.princeps_pollicis_r', ['Palmar metacarpal arteries.r#3+Proper palmar digital arteries.r#1', R('Proper palmar digital arteries') + '#0']),
    ('artery.radialis_indicis_r', ['Common palmar digital arteries.r#0+Proper palmar digital arteries.r#2']),
    ('artery.deep_palmar_arch_r', [f'Deep palmar arch.r#0>{ARCH_ULNAR}<{ARCH_RADIAL}', 'built:perforating_branches_of_deep_palmar_arch']),
    ('artery.palmar_metacarpal_r', [R('Palmar metacarpal arteries') + '#0,1,2']),
    ('artery.dorsal_metacarpal_r', [R('Dorsal metacarpal arteries') + '#0,2,3']),
    ('artery.dorsal_digital_hand_r', [R('Dorsal digital arteries of hand') + '#0,1,2,3,4,5,6']),
]

VEINS = []

PARTS = ARTERIES + VEINS

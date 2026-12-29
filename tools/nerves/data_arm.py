"""Arm nerves (brachial plexus): names, groups, facts and the muscles each supplies (nerves step 2, 2026-12-18).

Vietnamese names (names only, no copied text): the VTT lecture's arm chapter does not load in the cloud, so the names
follow Y Hà Nội "Thần kinh chi trên" (YHN, testyhoc.vn, a medical-school anatomy text: đám rối cánh tay, thân trên /
giữa / dưới, bó ngoài / trong / sau, phần trên đòn / dưới đòn, nhánh bên / nhánh tận, every nerve's name), with the
arm-muscle layer's own names for the muscles (content/upper_limb_muscles). Older names ("thần kinh dưới đòn") are kept
as "còn gọi".

English facts, each from two independent sources that agree: Wikipedia "Brachial plexus" (branch table), TeachMeAnatomy
"The brachial plexus" and its nerve pages, YHN (same facts in Vietnamese); muscle supply: Wikipedia "List of skeletal
muscles of the human body" + UAMS upper-limb muscle tables (the arm-muscle layer's own pair, tools/arm_muscles/supply.py).
Where the sources differ (dorsal scapular nerve C4-C5 vs C5; ulnar nerve C7-T1 vs C8-T1) only what they agree on is said.
"""

MID = 'upper_limb_nerves'
BONE_REGION = 'upper_limb'
MUSCLE_CARDS = ['content/upper_limb_muscles/cards.json']
TREE_LABEL = {'vi': 'Thần kinh chi trên', 'en': 'Nerves of the upper limb'}
REGION_NODE = ('n_upper_limb', {'vi': 'Chi trên', 'en': 'Upper limb'})
AFTER = ('upper_limb_muscles', 'upper_limb_ligaments')
GROUP_HOME = 'shoulder'
TIPS_CHECKED = ['wp-anatomy-mnemonics', 'tma-brachial-plexus', 'yhn-than-kinh-chi-tren']
LICENCE_NOTE = ('Nerve thickness from two ultrasound studies; courses brought onto their textbook way, the cords and the roots of '
                'the median nerve drawn from sources (tools/nerves/routes_arm.py).')
EXTRA_BRANCH = [('median', 'lateral_cord'), ('median', 'medial_cord')]

WB, TB, YH = 'wp-brachial-plexus', 'tma-brachial-plexus', 'yhn-than-kinh-chi-tren'
MS = ['wp-list-skeletal-muscles', 'uams-upper-limb-muscles']

GROUPS = [
    ('n_brachial_plexus', 'đám rối cánh tay', 'brachial plexus', 'plexus brachialis', ['n_bp_supraclavicular', 'n_bp_infraclavicular']),
    ('n_bp_supraclavicular', 'phần trên đòn của đám rối cánh tay', 'supraclavicular part of the brachial plexus', 'pars supraclavicularis',
     ['brachial_plexus_roots', 'superior_trunk', 'middle_trunk', 'inferior_trunk', 'dorsal_scapular', 'long_thoracic', 'subclavian', 'suprascapular']),
    ('n_bp_infraclavicular', 'phần dưới đòn của đám rối cánh tay', 'infraclavicular part of the brachial plexus', 'pars infraclavicularis',
     ['lateral_cord', 'medial_cord', 'posterior_cord', 'n_bp_collateral', 'n_bp_terminal']),
    ('n_bp_collateral', 'các nhánh bên phần dưới đòn', 'collateral branches of the infraclavicular part', None,
     ['lateral_pectoral', 'medial_pectoral', 'upper_subscapular', 'lower_subscapular', 'thoracodorsal']),
    ('n_bp_terminal', 'các nhánh tận của đám rối cánh tay', 'terminal branches of the brachial plexus', None,
     ['musculocutaneous', 'median', 'ulnar', 'radial', 'axillary', 'medial_cutaneous_arm', 'medial_cutaneous_forearm']),
]
GROUP_FACTS = {
    'n_brachial_plexus': ({'vi': 'Đám rối cánh tay do nhánh trước của các thần kinh gai sống C5 đến T1 tạo nên; các rễ hợp thành ba thân, mỗi thân chia thành phần trước và phần sau, rồi các phần này hợp thành ba bó.',
                           'en': 'The brachial plexus is formed by the anterior rami of spinal nerves C5 to T1; the roots unite to form three trunks, each trunk divides into an anterior and a posterior division, and the divisions unite to form three cords.'},
                          [WB, TB]),
    'n_bp_supraclavicular': ({'vi': 'Phần trên đòn gồm các rễ, các thân và các nhánh tách từ rễ và thân.',
                              'en': 'The supraclavicular part consists of the roots, the trunks and the branches that arise from them.'},
                             [YH, 'ta98-brachial-plexus']),
    'n_bp_infraclavicular': ({'vi': 'Phần dưới đòn gồm các bó và các nhánh của các bó này.',
                              'en': 'The infraclavicular part consists of the cords and their branches.'},
                             [YH, 'ta98-brachial-plexus']),
    'n_bp_collateral': ({'vi': 'Các nhánh bên phần dưới đòn tách từ các bó: thần kinh ngực ngoài (bó ngoài), thần kinh ngực trong (bó trong), các thần kinh dưới vai và thần kinh ngực – lưng (bó sau).',
                         'en': 'The collateral branches of the infraclavicular part arise from the cords: the lateral pectoral nerve (lateral cord), the medial pectoral nerve (medial cord), the subscapular and thoracodorsal nerves (posterior cord).'},
                        [YH, WB]),
    'n_bp_terminal': ({'vi': 'Bó ngoài cho thần kinh cơ bì và rễ ngoài thần kinh giữa; bó trong cho rễ trong thần kinh giữa, thần kinh trụ, thần kinh bì cánh tay trong và thần kinh bì cẳng tay trong; bó sau cho thần kinh nách và thần kinh quay.',
                       'en': 'The lateral cord ends as the musculocutaneous nerve and the lateral root of the median nerve; the medial cord as the medial root of the median nerve, the ulnar nerve and the medial cutaneous nerves of the arm and forearm; the posterior cord as the axillary and radial nerves.'},
                      [YH, WB, TB]),
}

# name: (vi, [còn gọi], en, Latin (TA98; None = no TA term of its own), home, parent nerve)
NAMES = {
    'brachial_plexus_roots': ('các rễ đám rối cánh tay', [], 'roots of the brachial plexus', 'radices', 'shoulder', None),
    'superior_trunk': ('thân trên đám rối cánh tay', [], 'superior trunk of the brachial plexus', 'truncus superior', 'shoulder', None),
    'middle_trunk': ('thân giữa đám rối cánh tay', [], 'middle trunk of the brachial plexus', 'truncus medius', 'shoulder', None),
    'inferior_trunk': ('thân dưới đám rối cánh tay', [], 'inferior trunk of the brachial plexus', 'truncus inferior', 'shoulder', None),
    'lateral_cord': ('bó ngoài đám rối cánh tay', [], 'lateral cord of the brachial plexus', 'fasciculus lateralis', 'shoulder', None),
    'medial_cord': ('bó trong đám rối cánh tay', [], 'medial cord of the brachial plexus', 'fasciculus medialis', 'shoulder', None),
    'posterior_cord': ('bó sau đám rối cánh tay', [], 'posterior cord of the brachial plexus', 'fasciculus posterior', 'shoulder', None),
    'dorsal_scapular': ('thần kinh lưng vai', [], 'dorsal scapular nerve', 'n. dorsalis scapulae', 'shoulder', None),
    'long_thoracic': ('thần kinh ngực dài', [], 'long thoracic nerve', 'n. thoracicus longus', 'shoulder', None),
    'subclavian': ('thần kinh cơ dưới đòn', ['thần kinh dưới đòn'], 'nerve to subclavius', 'n. subclavius', 'shoulder', 'superior_trunk'),
    'suprascapular': ('thần kinh trên vai', [], 'suprascapular nerve', 'n. suprascapularis', 'shoulder', 'superior_trunk'),
    'lateral_pectoral': ('thần kinh ngực ngoài', [], 'lateral pectoral nerve', 'n. pectoralis lateralis', 'shoulder', 'lateral_cord'),
    'medial_pectoral': ('thần kinh ngực trong', [], 'medial pectoral nerve', 'n. pectoralis medialis', 'shoulder', 'medial_cord'),
    'upper_subscapular': ('thần kinh dưới vai trên', [], 'upper subscapular nerve', 'nn. subscapulares', 'shoulder', 'posterior_cord'),
    'lower_subscapular': ('thần kinh dưới vai dưới', [], 'lower subscapular nerve', 'nn. subscapulares', 'shoulder', 'posterior_cord'),
    'thoracodorsal': ('thần kinh ngực – lưng', ['thần kinh ngực lưng'], 'thoracodorsal nerve', 'n. thoracodorsalis', 'shoulder', 'posterior_cord'),
    'musculocutaneous': ('thần kinh cơ bì', ['thần kinh cơ – bì'], 'musculocutaneous nerve', 'n. musculocutaneus', 'arm', 'lateral_cord'),
    'median': ('thần kinh giữa', [], 'median nerve', 'n. medianus', 'forearm', None),
    'ulnar': ('thần kinh trụ', [], 'ulnar nerve', 'n. ulnaris', 'forearm', 'medial_cord'),
    'radial': ('thần kinh quay', [], 'radial nerve', 'n. radialis', 'arm', 'posterior_cord'),
    'axillary': ('thần kinh nách', [], 'axillary nerve', 'n. axillaris', 'shoulder', 'posterior_cord'),
    'medial_cutaneous_arm': ('thần kinh bì cánh tay trong', [], 'medial cutaneous nerve of arm', 'n. cutaneus medialis brachii', 'arm', 'medial_cord'),
    'medial_cutaneous_forearm': ('thần kinh bì cẳng tay trong', [], 'medial cutaneous nerve of forearm', 'n. cutaneus medialis antebrachii', 'arm', 'medial_cord'),
}

# landmark pieces inside a part: source object -> (id, vi, en)
_T = {'superior': ('trên', 'superior'), 'middle': ('giữa', 'middle'), 'inferior': ('dưới', 'inferior')}
BRANCHES = {}
for k, (tv, te) in _T.items():
    BRANCHES[f'Anterior division of {k} trunk of brachial plexus.r'] = ('anterior_division', f'phần trước của thân {tv}', f'anterior division of the {te} trunk')
    BRANCHES[f'Posterior division of {k} trunk of brachial plexus.r'] = ('posterior_division', f'phần sau của thân {tv}', f'posterior division of the {te} trunk')
BRANCHES.update({
    'built:median_lateral_root': ('lateral_root', 'rễ ngoài thần kinh giữa', 'lateral root of the median nerve'),
    'built:median_medial_root': ('medial_root', 'rễ trong thần kinh giữa', 'medial root of the median nerve'),
    'Muscular branches of median nerve.r': ('muscular_branches', 'các nhánh cơ của thần kinh giữa', 'muscular branches of the median nerve'),
    'Anterior interosseous nerve of forearm.r': ('anterior_interosseous', 'thần kinh gian cốt trước', 'anterior interosseous nerve'),
    '(Communicating branch of median nerve with ulnar nerve).r': ('communicating_branch_ulnar', 'nhánh nối với thần kinh trụ', 'communicating branch with the ulnar nerve'),
    'Palmar branch of median nerve.r': ('palmar_branch', 'nhánh gan tay của thần kinh giữa', 'palmar branch of the median nerve'),
    'Common palmar digital branches of median nerve.r': ('common_palmar_digital', 'các thần kinh gan ngón tay chung (của thần kinh giữa)', 'common palmar digital nerves (of the median nerve)'),
    'Proper palmar digital branches of median nerve.r': ('proper_palmar_digital', 'các thần kinh gan ngón tay riêng (của thần kinh giữa)', 'proper palmar digital nerves (of the median nerve)'),
    'Muscular branches of ulnar nerve.r': ('muscular_branches', 'các nhánh cơ của thần kinh trụ', 'muscular branches of the ulnar nerve'),
    'Palmar branch of ulnar nerve.r': ('palmar_branch', 'nhánh gan tay của thần kinh trụ', 'palmar branch of the ulnar nerve'),
    'Dorsal branch of ulnar nerve.r': ('dorsal_branch', 'nhánh mu tay của thần kinh trụ', 'dorsal branch of the ulnar nerve'),
    'Dorsal digital branches of ulnar nerve.r': ('dorsal_digital', 'các thần kinh mu ngón tay (của thần kinh trụ)', 'dorsal digital nerves (of the ulnar nerve)'),
    'Superficial branch of ulnar nerve.r': ('superficial_branch', 'nhánh nông của thần kinh trụ', 'superficial branch of the ulnar nerve'),
    'Deep branch of ulnar nerve.r': ('deep_branch', 'nhánh sâu của thần kinh trụ', 'deep branch of the ulnar nerve'),
    'Common palmar digital branches of ulnar nerve.r#0,1': ('common_palmar_digital', 'thần kinh gan ngón tay chung (của thần kinh trụ)', 'common palmar digital nerve (of the ulnar nerve)'),
    'Proper palmar digital branches of ulnar nerve.r': ('proper_palmar_digital', 'các thần kinh gan ngón tay riêng (của thần kinh trụ)', 'proper palmar digital nerves (of the ulnar nerve)'),
    'Muscular branches of radial nerve.r': ('muscular_branches', 'các nhánh cơ của thần kinh quay', 'muscular branches of the radial nerve'),
    'Inferior lateral brachial cutaneous nerve.r': ('inferior_lateral_cutaneous_arm', 'thần kinh bì cánh tay dưới – ngoài', 'inferior lateral cutaneous nerve of arm'),
    'Posterior antebrachial cutaneous nerve.r': ('posterior_cutaneous_forearm', 'thần kinh bì cẳng tay sau', 'posterior cutaneous nerve of forearm'),
    'Superficial branch of radial nerve.r': ('superficial_branch', 'nhánh nông của thần kinh quay', 'superficial branch of the radial nerve'),
    'Dorsal digital branches of radial nerve.r': ('dorsal_digital', 'các thần kinh mu ngón tay (của thần kinh quay)', 'dorsal digital nerves (of the radial nerve)'),
    'Deep branch of radial nerve.r': ('deep_branch', 'nhánh sâu của thần kinh quay', 'deep branch of the radial nerve'),
    'Posterior interosseous nerve of forearm.r': ('posterior_interosseous', 'thần kinh gian cốt sau', 'posterior interosseous nerve'),
    'Muscular branches of axillary nerve.r': ('muscular_branches', 'các nhánh cơ của thần kinh nách', 'muscular branches of the axillary nerve'),
    'Superior lateral brachial cutaneous nerve.r': ('superior_lateral_cutaneous_arm', 'thần kinh bì cánh tay trên – ngoài', 'superior lateral cutaneous nerve of arm'),
    'Lateral antebrachial cutaneous nerve.r': ('lateral_cutaneous_forearm', 'thần kinh bì cẳng tay ngoài', 'lateral cutaneous nerve of forearm'),
    'Anterior branch of medial antebrachial cutaneous nerve.r': ('anterior_branch', 'nhánh trước của thần kinh bì cẳng tay trong', 'anterior branch of the medial cutaneous nerve of forearm'),
    'Posterior branch of medial antebrachial cutaneous nerve.r': ('posterior_branch', 'nhánh sau của thần kinh bì cẳng tay trong', 'posterior branch of the medial cutaneous nerve of forearm'),
})
# marks on single lines of one object (part, object, line order key, [(id, vi, en)]): the five roots, top to bottom
LINE_MARKS = [('nerve.brachial_plexus_roots_r', 'Roots of brachial plexus.r', 'thick_by_height',
               [(f'root_{r.lower()}', f'rễ {r}', f'{r} root') for r in ('C5', 'C6', 'C7', 'C8', 'T1')])]

ORIGIN = {
    'brachial_plexus_roots': ('Các rễ của đám rối cánh tay là nhánh trước các thần kinh gai sống C5, C6, C7, C8 và T1.',
                              'The roots of the brachial plexus are the anterior rami of spinal nerves C5, C6, C7, C8 and T1.', [WB, TB]),
    'superior_trunk': ('Thân trên do rễ C5 và C6 hợp thành.', 'The superior trunk is formed by the C5 and C6 roots.', [WB, TB]),
    'middle_trunk': ('Thân giữa là phần tiếp nối của rễ C7.', 'The middle trunk is the continuation of the C7 root.', [WB, TB]),
    'inferior_trunk': ('Thân dưới do rễ C8 và T1 hợp thành.', 'The inferior trunk is formed by the C8 and T1 roots.', [WB, TB]),
    'lateral_cord': ('Bó ngoài do phần trước của thân trên và thân giữa hợp thành; bó này nằm ngoài động mạch nách.',
                     'The lateral cord is formed by the anterior divisions of the superior and middle trunks; it lies lateral to the axillary artery.', [YH, TB]),
    'medial_cord': ('Bó trong là phần tiếp nối của phần trước thân dưới.', 'The medial cord is the continuation of the anterior division of the inferior trunk.', [YH, WB, TB]),
    'posterior_cord': ('Bó sau do phần sau của cả ba thân hợp thành; bó này nằm sau động mạch nách.',
                       'The posterior cord is formed by the posterior divisions of all three trunks; it lies behind the axillary artery.', [YH, TB]),
    'dorsal_scapular': ('Thần kinh lưng vai tách từ rễ C5 của đám rối cánh tay.', 'The dorsal scapular nerve arises from the C5 root of the brachial plexus.', [YH, TB]),
    'long_thoracic': ('Thần kinh ngực dài tách từ các rễ C5, C6 và C7.', 'The long thoracic nerve arises from the C5, C6 and C7 roots.', [YH, WB, TB]),
    'subclavian': ('Thần kinh cơ dưới đòn tách từ thân trên (C5, C6).', 'The nerve to subclavius arises from the superior trunk (C5, C6).', [YH, WB]),
    'suprascapular': ('Thần kinh trên vai tách từ thân trên (C5, C6).', 'The suprascapular nerve arises from the superior trunk (C5, C6).', [YH, WB]),
    'lateral_pectoral': ('Thần kinh ngực ngoài tách từ bó ngoài.', 'The lateral pectoral nerve arises from the lateral cord.', [YH, WB, TB]),
    'medial_pectoral': ('Thần kinh ngực trong tách từ bó trong.', 'The medial pectoral nerve arises from the medial cord.', [YH, WB, TB]),
    'upper_subscapular': ('Thần kinh dưới vai trên tách từ bó sau.', 'The upper subscapular nerve arises from the posterior cord.', [YH, WB, TB]),
    'lower_subscapular': ('Thần kinh dưới vai dưới tách từ bó sau.', 'The lower subscapular nerve arises from the posterior cord.', [YH, WB, TB]),
    'thoracodorsal': ('Thần kinh ngực – lưng tách từ bó sau.', 'The thoracodorsal nerve arises from the posterior cord.', [YH, WB, TB]),
    'musculocutaneous': ('Thần kinh cơ bì tách từ bó ngoài (C5–C7).', 'The musculocutaneous nerve arises from the lateral cord (C5–C7).', [YH, WB, TB]),
    'median': ('Thần kinh giữa có hai rễ, từ bó ngoài và bó trong.', 'The median nerve has two roots, from the lateral and medial cords.', [YH, WB, TB]),
    'ulnar': ('Thần kinh trụ tách từ bó trong.', 'The ulnar nerve arises from the medial cord.', [YH, WB, TB]),
    'radial': ('Thần kinh quay tách từ bó sau (C5–T1).', 'The radial nerve arises from the posterior cord (C5–T1).', [WB, TB]),
    'axillary': ('Thần kinh nách tách từ bó sau (C5, C6).', 'The axillary nerve arises from the posterior cord (C5, C6).', [YH, WB, TB]),
    'medial_cutaneous_arm': ('Thần kinh bì cánh tay trong tách từ bó trong (C8, T1).', 'The medial cutaneous nerve of arm arises from the medial cord (C8, T1).', [YH, WB]),
    'medial_cutaneous_forearm': ('Thần kinh bì cẳng tay trong tách từ bó trong (C8, T1).', 'The medial cutaneous nerve of forearm arises from the medial cord (C8, T1).', [YH, WB]),
}
FUNCTION = {
    'brachial_plexus_roots': ('Các rễ cho thần kinh lưng vai (C5) và thần kinh ngực dài (C5–C7), rồi hợp thành ba thân.',
                              'The roots give off the dorsal scapular (C5) and long thoracic (C5–C7) nerves, then unite to form the three trunks.', [YH, TB]),
    'superior_trunk': ('Thân trên cho thần kinh trên vai và thần kinh cơ dưới đòn, rồi chia thành phần trước và phần sau.',
                       'The superior trunk gives off the suprascapular nerve and the nerve to subclavius, then divides into anterior and posterior divisions.', [YH, WB]),
    'middle_trunk': ('Thân giữa chia thành phần trước (vào bó ngoài) và phần sau (vào bó sau).',
                     'The middle trunk divides into an anterior division (to the lateral cord) and a posterior division (to the posterior cord).', [WB, TB]),
    'inferior_trunk': ('Thân dưới chia thành phần trước (thành bó trong) và phần sau (vào bó sau).',
                       'The inferior trunk divides into an anterior division (which becomes the medial cord) and a posterior division (to the posterior cord).', [WB, TB]),
    'lateral_cord': ('Bó ngoài cho thần kinh ngực ngoài, thần kinh cơ bì và rễ ngoài thần kinh giữa.',
                     'The lateral cord gives off the lateral pectoral nerve, the musculocutaneous nerve and the lateral root of the median nerve.', [YH, WB]),
    'medial_cord': ('Bó trong cho thần kinh ngực trong, thần kinh bì cánh tay trong, thần kinh bì cẳng tay trong, thần kinh trụ và rễ trong thần kinh giữa.',
                    'The medial cord gives off the medial pectoral nerve, the medial cutaneous nerves of the arm and forearm, the ulnar nerve and the medial root of the median nerve.', [YH, WB]),
    'posterior_cord': ('Bó sau cho các thần kinh dưới vai, thần kinh ngực – lưng, thần kinh nách và thần kinh quay.',
                       'The posterior cord gives off the subscapular nerves, the thoracodorsal nerve, the axillary nerve and the radial nerve.', [YH, WB]),
    'dorsal_scapular': ('Thần kinh lưng vai chi phối cơ nâng vai và các cơ trám.', 'The dorsal scapular nerve supplies levator scapulae and the rhomboids.', [YH, WB]),
    'long_thoracic': ('Thần kinh ngực dài chi phối cơ răng trước.', 'The long thoracic nerve supplies serratus anterior.', [YH, WB]),
    'subclavian': ('Thần kinh cơ dưới đòn chi phối cơ dưới đòn.', 'The nerve to subclavius supplies subclavius.', [WB] + MS[1:]),
    'suprascapular': ('Thần kinh trên vai chi phối cơ trên gai và cơ dưới gai.', 'The suprascapular nerve supplies supraspinatus and infraspinatus.', [YH, WB]),
    'lateral_pectoral': ('Thần kinh ngực ngoài chi phối cơ ngực lớn.', 'The lateral pectoral nerve supplies pectoralis major.', [YH, WB]),
    'medial_pectoral': ('Thần kinh ngực trong chi phối cơ ngực bé.', 'The medial pectoral nerve supplies pectoralis minor and the sternocostal part of pectoralis major.', [YH, WB]),
    'upper_subscapular': ('Thần kinh dưới vai trên chi phối cơ dưới vai.', 'The upper subscapular nerve supplies subscapularis.', [YH, WB]),
    'lower_subscapular': ('Thần kinh dưới vai dưới chi phối cơ dưới vai và cơ tròn lớn.', 'The lower subscapular nerve supplies subscapularis and teres major.', [YH, WB]),
    'thoracodorsal': ('Thần kinh ngực – lưng chi phối cơ lưng rộng.', 'The thoracodorsal nerve supplies latissimus dorsi.', [YH, WB]),
    'musculocutaneous': ('Thần kinh cơ bì vận động cơ quạ cánh tay, cơ nhị đầu cánh tay và cơ cánh tay; nhánh tận là thần kinh bì cẳng tay ngoài, chi phối cảm giác cho da mặt ngoài cẳng tay.',
                         'The musculocutaneous nerve supplies coracobrachialis, biceps brachii and brachialis; it ends as the lateral cutaneous nerve of forearm, which supplies the skin of the lateral aspect of the forearm.', [YH, TB]),
    'median': ('Thần kinh giữa vận động phần lớn các cơ gấp ở cẳng tay, các cơ mô cái và hai cơ giun ngoài, đồng thời chi phối cảm giác cho da gan tay phía ngoài và ba ngón rưỡi ngoài.',
               'The median nerve supplies most of the flexors of the forearm, the thenar muscles and the two lateral lumbricals; it is sensory to the lateral part of the palm and the lateral three and a half digits.', [YH, TB]),
    'ulnar': ('Thần kinh trụ vận động cơ gấp cổ tay trụ, nửa trong cơ gấp các ngón sâu và phần lớn các cơ nội tại bàn tay, đồng thời chi phối cảm giác cho da một ngón rưỡi trong.',
              'The ulnar nerve supplies flexor carpi ulnaris, the medial half of flexor digitorum profundus and most of the intrinsic muscles of the hand; it is sensory to the medial one and a half digits.', [YH, TB]),
    'radial': ('Thần kinh quay vận động cơ tam đầu cánh tay và các cơ duỗi ở cẳng tay sau, đồng thời chi phối cảm giác cho da mặt sau cánh tay, cẳng tay và mu tay phía ngoài.',
               'The radial nerve supplies triceps brachii and the extensor muscles of the posterior compartment of the forearm; it is sensory to the posterior aspect of the arm and forearm and the lateral part of the dorsum of the hand.', [YH, TB]),
    'axillary': ('Thần kinh nách vận động cơ delta và cơ tròn bé, đồng thời chi phối cảm giác cho da phủ phần dưới cơ delta.',
                 'The axillary nerve supplies deltoid and teres minor; it is sensory to the skin over the lower part of deltoid.', [YH, TB]),
    'medial_cutaneous_arm': ('Thần kinh bì cánh tay trong chi phối cảm giác cho da mặt trong cánh tay.', 'The medial cutaneous nerve of arm supplies the skin of the medial side of the arm.', [YH, WB]),
    'medial_cutaneous_forearm': ('Thần kinh bì cẳng tay trong chi phối cảm giác cho da mặt trong cẳng tay.', 'The medial cutaneous nerve of forearm supplies the skin of the medial side of the forearm.', [YH, WB]),
}

# muscle -> nerve (the arm-muscle layer's checked pairs: Wikipedia list + UAMS tables)
_P = {
    'pectoralis_major': ['lateral_pectoral', 'medial_pectoral'], 'pectoralis_minor': ['medial_pectoral'], 'subclavius': ['subclavian'],
    'serratus_anterior': ['long_thoracic'], 'deltoid': ['axillary'], 'supraspinatus': ['suprascapular'], 'infraspinatus': ['suprascapular'],
    'teres_minor': ['axillary'], 'teres_major': ['lower_subscapular'], 'subscapularis': ['upper_subscapular', 'lower_subscapular'],
    'biceps_brachii': ['musculocutaneous'], 'coracobrachialis': ['musculocutaneous'], 'brachialis': ['musculocutaneous'],
    'triceps_brachii': ['radial'], 'anconeus': ['radial'], 'brachioradialis': ['radial'], 'extensor_carpi_radialis_longus': ['radial'],
    'extensor_carpi_radialis_brevis': ['radial'], 'supinator': ['radial'], 'extensor_digitorum': ['radial'], 'extensor_digiti_minimi': ['radial'],
    'extensor_carpi_ulnaris': ['radial'], 'abductor_pollicis_longus': ['radial'], 'extensor_pollicis_brevis': ['radial'],
    'extensor_pollicis_longus': ['radial'], 'extensor_indicis': ['radial'],
    'pronator_teres': ['median'], 'flexor_carpi_radialis': ['median'], 'palmaris_longus': ['median'], 'flexor_digitorum_superficialis': ['median'],
    'flexor_pollicis_longus': ['median'], 'pronator_quadratus': ['median'], 'abductor_pollicis_brevis': ['median'],
    'flexor_pollicis_brevis': ['median'], 'opponens_pollicis': ['median'], 'flexor_digitorum_profundus': ['median', 'ulnar'],
    'lumbricals_hand': ['median', 'ulnar'],
    'flexor_carpi_ulnaris': ['ulnar'], 'adductor_pollicis': ['ulnar'], 'abductor_digiti_minimi_hand': ['ulnar'],
    'flexor_digiti_minimi_brevis_hand': ['ulnar'], 'opponens_digiti_minimi': ['ulnar'], 'palmar_interossei': ['ulnar'], 'dorsal_interossei_hand': ['ulnar'],
}
SUPPLY = [(m, n, MS) for m, ns in _P.items() for n in ns]
SUPPLY_NOTE = {
    ('flexor_digitorum_profundus', 'median'): ('nửa ngoài cơ gấp các ngón sâu (qua thần kinh gian cốt trước)', 'the lateral half of flexor digitorum profundus (through the anterior interosseous nerve)'),
    ('flexor_digitorum_profundus', 'ulnar'): ('nửa trong cơ gấp các ngón sâu', 'the medial half of flexor digitorum profundus'),
    ('lumbricals_hand', 'median'): ('hai cơ giun ngoài', 'the two lateral lumbricals'),
    ('lumbricals_hand', 'ulnar'): ('hai cơ giun trong', 'the two medial lumbricals'),
    ('subscapularis', 'upper_subscapular'): ('phần trên cơ dưới vai', 'the upper part of subscapularis'),
    ('subscapularis', 'lower_subscapular'): ('phần dưới cơ dưới vai', 'the lower part of subscapularis'),
}

# places on the bones the nerves pass: (nerve, id, vi, en, [bone landmarks], [their facts])
COURSE = [
    ('suprascapular', 'suprascapular_notch', 'đoạn thần kinh trên vai qua khuyết vai', 'suprascapular nerve at the suprascapular notch',
     ['scapula.suprascapular_notch'], ['f.scapula.suprascapular_notch.nerve']),
    ('axillary', 'surgical_neck', 'đoạn thần kinh nách vòng quanh cổ phẫu thuật xương cánh tay', 'axillary nerve around the surgical neck of the humerus',
     ['humerus.surgical_neck'], ['f.humerus.surgical_neck.axillary_nerve']),
    ('radial', 'radial_groove', 'đoạn thần kinh quay trong rãnh thần kinh quay', 'radial nerve in the radial groove',
     ['humerus.radial_groove'], ['f.humerus.radial_groove.radial_nerve']),
    ('ulnar', 'ulnar_nerve_groove', 'đoạn thần kinh trụ sau mỏm trên lồi cầu trong', 'ulnar nerve behind the medial epicondyle',
     ['humerus.ulnar_nerve_groove'], ['f.humerus.ulnar_nerve_groove.ulnar_nerve']),
    ('median', 'carpal_tunnel', 'đoạn thần kinh giữa trong ống cổ tay', 'median nerve in the carpal tunnel',
     ['space.carpal_tunnel@pisiform_r', 'hamate.hook'], ['f.carpals.median_nerve']),
]
COURSE_FACTS = {}
LANDMARK_FILES = ['models/upper_limb/landmarks.json']
FACT_REGIONS = ['upper_limb']

SOURCES = [
    {'id': 'wp-brachial-plexus', 'title': 'Brachial plexus (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Brachial_plexus'},
    {'id': 'tma-brachial-plexus', 'title': 'The Brachial Plexus', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/upper-limb/nerves/brachial-plexus/'},
    {'id': 'yhn-than-kinh-chi-tren', 'title': 'Thần kinh chi trên (Giải phẫu Y Hà Nội)', 'publisher': 'testyhoc.vn', 'lang': 'vi',
     'url': 'https://testyhoc.vn/than-kinh-chi-tren-giai-phau-y-ha-noi'},
    {'id': 'ta98-brachial-plexus', 'title': 'Terminologia Anatomica (1998): brachial plexus, supraclavicular and infraclavicular parts (ta98-sqlite)',
     'publisher': 'FCAT / IFAA', 'url': 'https://github.com/mhalle/ta98-sqlite'},
    {'id': 'pmc-bae-2021-upper-csa', 'title': 'Cross-sectional area reference values for high-resolution ultrasonography of the upper extremity nerves in healthy Asian adults (Bae & An 2021)',
     'publisher': 'Medicine (Baltimore)', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC8104199/'},
    {'id': 'pmc-lithuania-2024-csa', 'title': 'Cross-sectional area and echogenicity reference values for sonography of peripheral nerves in the Lithuanian population (2024)',
     'publisher': 'PMC', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC11241269/'},
    {'id': 'wp-list-skeletal-muscles', 'title': 'List of skeletal muscles of the human body (Wikipedia)', 'publisher': 'wikipedia',
     'url': 'https://en.wikipedia.org/wiki/List_of_skeletal_muscles_of_the_human_body'},
    {'id': 'uams-upper-limb-muscles', 'title': 'Muscles of the upper limb (UAMS anatomy tables)', 'publisher': 'uams',
     'url': 'https://medicine.uams.edu/neuroscience/education/medical-school-courses/human-structure-module/anatomy-tables/muscle-tables/muscles-of-the-upper-limb/'},
]

"""Foot ligaments (2026-12-19): names, groups and the card's info block for the ligaments of the foot that
tools/ligaments/lig_parts.py adds. Read by build_content.py (NEW, TREE) and lig_info.py (INFO, SOURCES).

Vietnamese names (names only, no text copied): H = Huế lecture notes "Giải phẫu học Chương Chi Dưới - Xương và Khớp"
(Studocu, Đại học Huế), figure 3.14 labels; X = docsachxyz.com "Giải Phẫu Vùng Chi Dưới: Bàn Chân (Phần 2)". Two that
agree = checked; one = draft. The small dorsal/plantar/interosseous bands are named the way both write them: the two
bones, then "mu chân" (dorsal), "gan chân" (plantar) or "gian cốt" (interosseous) (H: hộp ghe mu chân, hộp ghe gan
chân; X: sên-gót gian cốt), with the app's checked joint names. (The VTT lecture's readable part stops before the
lower limb.)
Facts: two sources that agree for every line (Wikipedia with Kenhub or Elsevier Complete Anatomy; TeachMeAnatomy and Kenhub for the subtalar joint).
"""

SOURCES = {
    'kh-foot-joints': ('Joints and ligaments of the foot (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/joints-and-ligaments-of-the-foot', None),
    'kh-subtalar-joint': ('Subtalar joint (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/subtalar-joint', None),
    'tma-subtalar-joint': ('The Subtalar Joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/lower-limb/joints/subtalar/', None),
    'wp-lateral-talocalcaneal': ('Lateral talocalcaneal ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Lateral_talocalcaneal_ligament', 'CC BY-SA 4.0'),
    'wp-medial-talocalcaneal': ('Medial talocalcaneal ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Medial_talocalcaneal_ligament', 'CC BY-SA 4.0'),
    'wp-posterior-talocalcaneal': ('Posterior talocalcaneal ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Posterior_talocalcaneal_ligament', 'CC BY-SA 4.0'),
    'wp-talonavicular': ('Dorsal talonavicular ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Talonavicular_ligament', 'CC BY-SA 4.0'),
    'wp-talocalcaneonavicular': ('Talocalcaneonavicular joint (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Talocalcaneonavicular_joint', 'CC BY-SA 4.0'),
    'wp-spring-ligament': ('Plantar calcaneonavicular ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Plantar_calcaneonavicular_ligament', 'CC BY-SA 4.0'),
    'wp-bifurcate': ('Bifurcated ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Bifurcate_ligament', 'CC BY-SA 4.0'),
    'wp-calcaneocuboid-joint': ('Calcaneocuboid joint (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Calcaneocuboid_joint', 'CC BY-SA 4.0'),
    'wp-dorsal-calcaneocuboid': ('Dorsal calcaneocuboid ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Dorsal_calcaneocuboid_ligament', 'CC BY-SA 4.0'),
    'wp-short-plantar': ('Plantar calcaneocuboid ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Plantar_calcaneocuboid_ligament', 'CC BY-SA 4.0'),
    'wp-long-plantar': ('Long plantar ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Long_plantar_ligament', 'CC BY-SA 4.0'),
    'wp-cuboideonavicular-joint': ('Cuboideonavicular joint (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Cuboideonavicular_joint', 'CC BY-SA 4.0'),
    'wp-cuneonavicular-joint': ('Cuneonavicular joint (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Cuneonavicular_joint', 'CC BY-SA 4.0'),
    'wp-intercuneiform-joints': ('Intercuneiform joints (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Intercuneiform_joints', 'CC BY-SA 4.0'),
    'wp-tarsometatarsal-joints': ('Tarsometatarsal joints (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Tarsometatarsal_joints', 'CC BY-SA 4.0'),
    'wp-plantar-tarsometatarsal': ('Plantar tarsometatarsal ligaments (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Plantar_tarsometatarsal_ligaments', 'CC BY-SA 4.0'),
    'wp-lisfranc-ligament': ('Lisfranc ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Lisfranc_ligament', 'CC BY-SA 4.0'),
    'wp-intermetatarsal-joints': ('Intermetatarsal joints (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Intermetatarsal_joints', 'CC BY-SA 4.0'),
    'wp-plantar-metatarsal': ('Plantar metatarsal ligaments (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Plantar_metatarsal_ligaments', 'CC BY-SA 4.0'),
    'wp-deep-transverse-metatarsal': ('Transverse metatarsal ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Deep_transverse_metatarsal_ligament', 'CC BY-SA 4.0'),
    'wp-mtp-joints': ('Metatarsophalangeal joints (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Metatarsophalangeal_joints', 'CC BY-SA 4.0'),
    'wp-mtp-collateral': ('Collateral ligaments of metatarsophalangeal joints (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Collateral_ligaments_of_metatarsophalangeal_joints', 'CC BY-SA 4.0'),
    'wp-plantar-plate': ('Plantar plate (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Plantar_plate', 'CC BY-SA 4.0'),
    'wp-ip-joints-foot': ('Interphalangeal joints of the foot (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Interphalangeal_joints_of_the_foot', 'CC BY-SA 4.0'),
    'els-spring-ligament': ('Plantar calcaneonavicular ligament (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/plantar-calcaneonavicular-ligament/18781', None),
    'els-long-plantar': ('Long plantar ligament (Elsevier Complete Anatomy)', 'elsevier', 'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/long-plantar-ligament/20688', None),
    'els-short-plantar': ('Plantar calcaneocuboid ligament (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/plantar-calcaneocuboid-ligament/16938', None),
    'els-dorsal-calcaneocuboid': ('Dorsal calcaneocuboid ligament (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/dorsal-calcaneocuboid-ligament/20327', None),
    'els-plantar-tarsometatarsal': ('Plantar tarsometatarsal ligaments (Elsevier Complete Anatomy)', 'elsevier', 'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/plantar-tarsometatarsal-ligaments/17671', None),
    'els-plantar-metatarsal': ('Plantar metatarsal ligaments (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/plantar-metatarsal-ligaments/16461', None),
    'els-deep-transverse-metatarsal': ('Deep transverse metatarsal ligament (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/deep-transverse-metatarsal-ligament/22111', None),
    'els-mtp-collateral': ('Collateral metatarsophalangeal ligaments (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/collateral-metatarsophalangeal-ligaments/21806', None),
    'els-plantar-mtp': ('Plantar metatarsophalangeal ligaments (Elsevier Complete Anatomy)', 'elsevier', 'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/plantar-metatarsophalangeal-ligaments/22637', None),
    'els-mtp-capsules': ('Articular capsules of metatarsophalangeal joints (Elsevier Complete Anatomy)', 'elsevier', 'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/articular-capsules-of-metatarsophalangeal-joints/24744', None),
    'els-plantar-ip-foot': ('Plantar interphalangeal ligaments of the foot (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb-left/plantar-interphalangeal-ligaments-proximal-left/17030', None),
    'els-ip-joints-foot': ('Interphalangeal joints of foot (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb-left/interphalangeal-joints-of-foot-left/17472', None),
}
KF, KS, TS = 'kh-foot-joints', 'kh-subtalar-joint', 'tma-subtalar-joint'

# name -> (vi, en, checked, [còn gọi])
NEW = {
    'lateral_talocalcaneal': ('dây chằng sên gót ngoài', 'lateral talocalcaneal ligament', False, []),            # X
    'medial_talocalcaneal': ('dây chằng sên gót trong', 'medial talocalcaneal ligament', True, []),               # H, X
    'posterior_talocalcaneal': ('dây chằng sên gót sau', 'posterior talocalcaneal ligament', True, []),           # H, X
    'talonavicular': ('dây chằng sên ghe', 'talonavicular ligament', True, []),                                   # H, X
    'plantar_calcaneonavicular': ('dây chằng gót ghe gan chân', 'plantar calcaneonavicular ligament', True, ['dây chằng lò xo']),  # H, X; X
    'bifurcate': ('dây chằng chẻ đôi', 'bifurcate ligament', False, []),                                          # X
    'dorsal_calcaneocuboid': ('dây chằng gót hộp mu chân', 'dorsal calcaneocuboid ligament', False, []),
    'plantar_calcaneocuboid': ('dây chằng gót hộp gan chân', 'plantar calcaneocuboid ligament', True, ['dây chằng gan chân ngắn']),  # H, X; X
    'long_plantar': ('dây chằng gan chân dài', 'long plantar ligament', True, []),                                # H, X
    'dorsal_cuboideonavicular': ('dây chằng hộp ghe mu chân', 'dorsal cuboideonavicular ligament', False, []),    # H
    'plantar_cuboideonavicular': ('dây chằng hộp ghe gan chân', 'plantar cuboideonavicular ligament', False, []), # H
    'dorsal_cuneonavicular': ('các dây chằng chêm ghe mu chân', 'dorsal cuneonavicular ligaments', False, []),
    'plantar_cuneonavicular': ('các dây chằng chêm ghe gan chân', 'plantar cuneonavicular ligaments', False, []),
    'dorsal_intercuneiform': ('các dây chằng gian chêm mu chân', 'dorsal intercuneiform ligaments', False, []),
    'plantar_intercuneiform': ('các dây chằng gian chêm gan chân', 'plantar intercuneiform ligaments', False, []),
    'interosseous_intercuneiform': ('các dây chằng gian chêm gian cốt', 'intercuneiform interosseous ligaments', False, []),
    'dorsal_cuneocuboid': ('dây chằng chêm hộp mu chân', 'dorsal cuneocuboid ligament', False, []),
    'plantar_cuneocuboid': ('dây chằng chêm hộp gan chân', 'plantar cuneocuboid ligament', False, []),
    'interosseous_cuneocuboid': ('dây chằng chêm hộp gian cốt', 'cuneocuboid interosseous ligament', False, []),
    'dorsal_tarsometatarsal': ('các dây chằng cổ chân – đốt bàn chân mu chân', 'dorsal tarsometatarsal ligaments', False, []),
    'plantar_tarsometatarsal': ('các dây chằng cổ chân – đốt bàn chân gan chân', 'plantar tarsometatarsal ligaments', False, []),
    'interosseous_cuneometatarsal': ('các dây chằng chêm – đốt bàn chân gian cốt', 'cuneometatarsal interosseous ligaments', False, []),
    'dorsal_metatarsal': ('các dây chằng đốt bàn chân mu chân', 'dorsal metatarsal ligaments', False, []),
    'plantar_metatarsal': ('các dây chằng đốt bàn chân gan chân', 'plantar metatarsal ligaments', False, []),
    'interosseous_metatarsal': ('các dây chằng đốt bàn chân gian cốt', 'metatarsal interosseous ligaments', False, []),
    'mtp_capsules': ('bao các khớp đốt bàn chân – đốt ngón chân', 'articular capsules of the metatarsophalangeal joints', False, []),
    'mtp_collateral': ('các dây chằng bên khớp đốt bàn chân – đốt ngón chân', 'collateral ligaments of the metatarsophalangeal joints', False, []),  # X: dây chằng bên
    'mtp_plantar': ('các dây chằng gan chân khớp đốt bàn chân – đốt ngón chân', 'plantar ligaments of the metatarsophalangeal joints', False, []),  # X: dây chằng gan chân
    'deep_transverse_metatarsal': ('dây chằng đốt bàn chân ngang sâu', 'deep transverse metatarsal ligament', False, []),  # X
    'ip_capsules_foot': ('bao các khớp gian đốt ngón chân', 'articular capsules of the interphalangeal joints of the foot', False, []),
    'ip_collateral_foot': ('các dây chằng bên khớp gian đốt ngón chân', 'collateral ligaments of the interphalangeal joints of the foot', False, []),  # X
    'ip_plantar_foot': ('các dây chằng gan chân khớp gian đốt ngón chân', 'plantar ligaments of the interphalangeal joints of the foot', False, []),  # X
}

# the foot's groups in the Parts tree (the joints, by the app's checked joint names); 'l_foot_joints' keeps its id
TREE_FOOT = [
    ('l_foot_joints', 'khớp dưới sên', 'subtalar joint',
     ['interosseous_talocalcaneal', 'lateral_talocalcaneal', 'medial_talocalcaneal', 'posterior_talocalcaneal']),
    ('l_talocalcaneonavicular', 'khớp sên – gót – ghe', 'talocalcaneonavicular joint', ['talonavicular', 'plantar_calcaneonavicular', 'bifurcate']),
    ('l_calcaneocuboid', 'khớp gót – hộp', 'calcaneocuboid joint', ['dorsal_calcaneocuboid', 'plantar_calcaneocuboid', 'long_plantar']),
    ('l_cuboideonavicular', 'khớp hộp – ghe', 'cuboideonavicular joint', ['dorsal_cuboideonavicular', 'plantar_cuboideonavicular']),
    ('l_cuneonavicular', 'khớp chêm – ghe', 'cuneonavicular joint', ['dorsal_cuneonavicular', 'plantar_cuneonavicular']),
    ('l_intercuneiform', 'khớp gian chêm', 'intercuneiform joints', ['dorsal_intercuneiform', 'plantar_intercuneiform', 'interosseous_intercuneiform']),
    ('l_cuneocuboid', 'khớp chêm – hộp', 'cuneocuboid joint', ['dorsal_cuneocuboid', 'plantar_cuneocuboid', 'interosseous_cuneocuboid']),
    ('l_tarsometatarsal', 'các khớp cổ chân – đốt bàn chân', 'tarsometatarsal joints', ['dorsal_tarsometatarsal', 'plantar_tarsometatarsal', 'interosseous_cuneometatarsal']),
    ('l_intermetatarsal', 'các khớp gian đốt bàn chân', 'intermetatarsal joints', ['dorsal_metatarsal', 'plantar_metatarsal', 'interosseous_metatarsal']),
    ('l_metatarsophalangeal', 'các khớp đốt bàn chân – đốt ngón chân', 'metatarsophalangeal joints', ['mtp_capsules', 'mtp_collateral', 'mtp_plantar', 'deep_transverse_metatarsal']),
    ('l_interphalangeal_foot', 'các khớp gian đốt ngón chân', 'interphalangeal joints of the foot', ['ip_capsules_foot', 'ip_collateral_foot', 'ip_plantar_foot']),
]

# name -> {'o': (en, vi, [sources]) attachments, 'a': (en, vi, [sources]) function}; every line two sources that agree
INFO = {
    'lateral_talocalcaneal': {
        'o': ('from the lateral surface of the talus (its lateral process) to the lateral surface of the calcaneus', 'từ mặt ngoài xương sên (mỏm ngoài) tới mặt ngoài xương gót', ['wp-lateral-talocalcaneal', KS]),
        'a': ('strengthens the capsule of the subtalar joint', 'tăng cường bao khớp dưới sên', [TS, KS])},
    'medial_talocalcaneal': {
        'o': ('from the medial tubercle of the talus to the sustentaculum tali of the calcaneus', 'từ củ trong xương sên tới mỏm đỡ xương sên của xương gót', ['wp-medial-talocalcaneal', KS]),
        'a': ('strengthens the capsule of the subtalar joint', 'tăng cường bao khớp dưới sên', [TS, KS])},
    'posterior_talocalcaneal': {
        'o': ('from the lateral tubercle of the talus to the upper, medial part of the calcaneus', 'từ củ ngoài xương sên tới phần trên trong xương gót', ['wp-posterior-talocalcaneal', KS]),
        'a': ('strengthens the capsule of the subtalar joint', 'tăng cường bao khớp dưới sên', [TS, KS])},
    'talonavicular': {
        'o': ('from the neck of the talus to the dorsal surface of the navicular', 'từ cổ xương sên tới mặt mu xương ghe', ['wp-talonavicular', KF]),
        'a': ('strengthens the talocalcaneonavicular joint on its dorsal side', 'tăng cường khớp sên – gót – ghe ở mặt mu', ['wp-talocalcaneonavicular', KF])},
    'plantar_calcaneonavicular': {
        'o': ('from the anterior margin of the sustentaculum tali of the calcaneus to the plantar surface of the navicular', 'từ bờ trước mỏm đỡ xương sên của xương gót tới mặt gan chân xương ghe', ['wp-spring-ligament', 'wp-talocalcaneonavicular', KF]),
        'a': ('supports the head of the talus as part of its socket and helps to maintain the medial longitudinal arch of the foot', 'đỡ chỏm xương sên như một phần ổ khớp và giúp giữ vòm dọc trong của bàn chân', ['wp-talocalcaneonavicular', 'els-spring-ligament'])},
    'bifurcate': {
        'o': ('from the superior surface of the anterior part of the calcaneus, dividing anteriorly in the shape of a Y into a part to the cuboid and a part to the navicular', 'từ mặt trên phần trước xương gót, chia đôi hình chữ Y ở trước thành một phần tới xương hộp và một phần tới xương ghe', ['wp-bifurcate', KF]),
        'a': ('strengthens the talocalcaneonavicular joint on its lateral side', 'tăng cường khớp sên – gót – ghe ở phía ngoài', ['wp-talocalcaneonavicular', KF])},
    'dorsal_calcaneocuboid': {
        'o': ('from the calcaneus to the cuboid, on the dorsal surface of the calcaneocuboid joint', 'từ xương gót tới xương hộp, ở mặt mu của khớp gót – hộp', ['wp-dorsal-calcaneocuboid', 'els-dorsal-calcaneocuboid']),
        'a': ('strengthens the capsule of the calcaneocuboid joint', 'tăng cường bao khớp gót – hộp', ['wp-calcaneocuboid-joint', 'els-dorsal-calcaneocuboid'])},
    'plantar_calcaneocuboid': {
        'o': ('from the anterior tubercle on the plantar surface of the calcaneus to the plantar surface of the cuboid', 'từ củ trước ở mặt gan chân xương gót tới mặt gan chân xương hộp', ['wp-short-plantar', KF]),
        'a': ('lies deep to the long plantar ligament and connects the calcaneus to the cuboid on the plantar aspect', 'nối xương gót với xương hộp ở gan chân; dây chằng này nằm sâu dưới dây chằng gan chân dài', ['wp-short-plantar', 'els-short-plantar'])},
    'long_plantar': {
        'o': ('from the plantar surface of the calcaneus to the tuberosity of the cuboid, its superficial fibres continuing to the bases of the metatarsals', 'từ mặt gan chân xương gót tới lồi củ xương hộp; các thớ nông đi tiếp tới nền các xương đốt bàn chân', ['wp-long-plantar', KF, 'els-long-plantar']),
        'a': ('it is the longest ligament of the foot and converts the groove on the inferior surface of the cuboid into a tunnel for the tendon of fibularis longus', 'đây là dây chằng dài nhất của bàn chân; dây chằng biến rãnh dưới xương hộp thành đường hầm cho gân cơ mác dài', ['wp-long-plantar', 'els-long-plantar'])},
    'dorsal_cuboideonavicular': {
        'o': ('from the navicular to the cuboid, on their dorsal surfaces', 'từ xương ghe tới xương hộp, ở mặt mu', ['wp-cuboideonavicular-joint', KF]),
        'a': ('stabilises the cuboideonavicular joint', 'giữ vững khớp hộp – ghe', ['wp-cuboideonavicular-joint', KF])},
    'plantar_cuboideonavicular': {
        'o': ('from the navicular to the cuboid, on their plantar surfaces', 'từ xương ghe tới xương hộp, ở mặt gan chân', ['wp-cuboideonavicular-joint', KF]),
        'a': ('stabilises the cuboideonavicular joint', 'giữ vững khớp hộp – ghe', ['wp-cuboideonavicular-joint', KF])},
    'dorsal_cuneonavicular': {
        'o': ('from the navicular to each of the three cuneiforms, on the dorsal side', 'từ xương ghe tới từng xương chêm, ở mặt mu', ['wp-cuneonavicular-joint', KF]),
        'a': ('stabilise the cuneonavicular joint', 'giữ vững khớp chêm – ghe', ['wp-cuneonavicular-joint', KF])},
    'plantar_cuneonavicular': {
        'o': ('from the navicular to the cuneiforms, on the plantar side, arranged like the dorsal ones', 'từ xương ghe tới các xương chêm, ở mặt gan chân, sắp xếp như các dây chằng mu chân', ['wp-cuneonavicular-joint', KF]),
        'a': ('stabilise the cuneonavicular joint', 'giữ vững khớp chêm – ghe', ['wp-cuneonavicular-joint', KF])},
    'dorsal_intercuneiform': {
        'o': ('transverse bands between the dorsal surfaces of adjacent cuneiforms', 'các dải ngang nối mặt mu các xương chêm kề nhau', ['wp-intercuneiform-joints', KF]),
        'a': ('stabilise the intercuneiform joints', 'giữ vững các khớp gian chêm', ['wp-intercuneiform-joints', KF])},
    'plantar_intercuneiform': {
        'o': ('bands between the plantar surfaces of adjacent cuneiforms, arranged like the dorsal ones', 'các dải nối mặt gan chân các xương chêm kề nhau, sắp xếp như các dây chằng mu chân', ['wp-intercuneiform-joints', KF]),
        'a': ('stabilise the intercuneiform joints', 'giữ vững các khớp gian chêm', ['wp-intercuneiform-joints', KF])},
    'interosseous_intercuneiform': {
        'o': ('between the facing, non-articular surfaces of the cuneiforms', 'giữa các mặt không tiếp khớp đối diện nhau của các xương chêm', ['wp-intercuneiform-joints', KF]),
        'a': ('stabilise the intercuneiform joints', 'giữ vững các khớp gian chêm', ['wp-intercuneiform-joints', KF])},
    'dorsal_cuneocuboid': {
        'o': ('from the lateral cuneiform to the cuboid, on the dorsal side', 'từ xương chêm ngoài tới xương hộp, ở mặt mu', ['wp-intercuneiform-joints', KF]),
        'a': ('stabilises the cuneocuboid joint', 'giữ vững khớp chêm – hộp', ['wp-intercuneiform-joints', KF])},
    'plantar_cuneocuboid': {
        'o': ('from the lateral cuneiform to the cuboid, on the plantar side', 'từ xương chêm ngoài tới xương hộp, ở mặt gan chân', ['wp-intercuneiform-joints', KF]),
        'a': ('stabilises the cuneocuboid joint', 'giữ vững khớp chêm – hộp', ['wp-intercuneiform-joints', KF])},
    'interosseous_cuneocuboid': {
        'o': ('between the facing, non-articular surfaces of the lateral cuneiform and the cuboid', 'giữa các mặt không tiếp khớp, đối diện nhau, của xương chêm ngoài và xương hộp', ['wp-intercuneiform-joints', KF]),
        'a': ('stabilises the cuneocuboid joint', 'giữ vững khớp chêm – hộp', ['wp-intercuneiform-joints', KF])},
    'dorsal_tarsometatarsal': {
        'o': ('strong flat bands from the cuneiforms and the cuboid to the bases of the five metatarsals, on the dorsal side', 'các dải dẹt chắc từ các xương chêm và xương hộp tới nền năm xương đốt bàn chân, ở mặt mu', ['wp-tarsometatarsal-joints', KF]),
        'a': ('stabilise the tarsometatarsal joints', 'giữ vững các khớp cổ chân – đốt bàn chân', ['wp-tarsometatarsal-joints', KF])},
    'plantar_tarsometatarsal': {
        'o': ('longitudinal and oblique bands from the tarsal bones to the bases of the metatarsals, on the plantar side', 'các dải dọc và chéo từ các xương cổ chân tới nền các xương đốt bàn chân, ở mặt gan chân', ['wp-plantar-tarsometatarsal', 'els-plantar-tarsometatarsal']),
        'a': ('stabilise the tarsometatarsal joints', 'giữ vững các khớp cổ chân – đốt bàn chân', ['wp-tarsometatarsal-joints', 'els-plantar-tarsometatarsal'])},
    'interosseous_cuneometatarsal': {
        'o': ('between the cuneiforms and the bases of the metatarsals; the strongest runs from the medial cuneiform to the base of metatarsal II (the Lisfranc ligament)', 'giữa các xương chêm và nền các xương đốt bàn chân; dải chắc nhất đi từ xương chêm trong tới nền xương đốt bàn chân II (dây chằng Lisfranc)', ['wp-lisfranc-ligament', KF]),
        'a': ('stabilise the tarsometatarsal joints', 'giữ vững các khớp cổ chân – đốt bàn chân', ['wp-tarsometatarsal-joints', KF])},
    'dorsal_metatarsal': {
        'o': ('between the dorsal surfaces of the bases of metatarsals II–V', 'giữa mặt mu nền các xương đốt bàn chân II–V', ['wp-intermetatarsal-joints', KF]),
        'a': ('stabilise the intermetatarsal joints', 'giữ vững các khớp gian đốt bàn chân', ['wp-intermetatarsal-joints', KF])},
    'plantar_metatarsal': {
        'o': ('across the plantar surfaces of the bases of metatarsals II–V (not the first)', 'nối ngang mặt gan chân nền các xương đốt bàn chân II–V (không có ở xương đốt bàn chân I)', ['wp-plantar-metatarsal', 'wp-intermetatarsal-joints']),
        'a': ('stabilise the intermetatarsal joints', 'giữ vững các khớp gian đốt bàn chân', ['wp-plantar-metatarsal', 'els-plantar-metatarsal'])},
    'interosseous_metatarsal': {
        'o': ('between the bases of the lateral four metatarsals', 'giữa nền bốn xương đốt bàn chân phía ngoài', ['wp-intermetatarsal-joints', KF]),
        'a': ('stabilise the intermetatarsal joints', 'giữ vững các khớp gian đốt bàn chân', ['wp-intermetatarsal-joints', KF])},
    'mtp_capsules': {
        'o': ('around each joint between the head of a metatarsal and the base of the proximal phalanx', 'bao quanh mỗi khớp giữa chỏm xương đốt bàn chân và nền đốt gần ngón chân', ['wp-mtp-joints', KF]),
        'a': ('enclose the metatarsophalangeal joints; the plantar and two collateral ligaments strengthen them', 'bao khớp bọc quanh các khớp đốt bàn chân – đốt ngón chân và được dây chằng gan chân cùng hai dây chằng bên tăng cường', ['wp-mtp-joints', 'els-mtp-capsules'])},
    'mtp_collateral': {
        'o': ('one on each side of each joint, from the tubercle on the side of the metatarsal head to the base of the proximal phalanx', 'mỗi bên một dây ở mỗi khớp, từ củ ở mặt bên chỏm xương đốt bàn chân tới nền đốt gần ngón chân', ['wp-mtp-collateral', KF]),
        'a': ('they stabilise the metatarsophalangeal joints against side-to-side movement', 'giữ vững hai bên các khớp đốt bàn chân – đốt ngón chân', ['wp-plantar-plate', 'els-mtp-collateral'])},
    'mtp_plantar': {
        'o': ('the plantar aspect of each metatarsophalangeal joint, attached loosely to the metatarsal and firmly to the base of the phalanx', 'ở mặt gan chân mỗi khớp đốt bàn chân – đốt ngón chân, bám lỏng vào xương đốt bàn chân và bám chắc vào nền đốt gần ngón chân', ['wp-plantar-plate', 'els-plantar-mtp']),
        'a': ('reinforce the plantar part of the capsule of the metatarsophalangeal joints', 'tăng cường mặt gan chân của bao khớp đốt bàn chân – đốt ngón chân', ['wp-mtp-joints', 'els-plantar-mtp'])},
    'deep_transverse_metatarsal': {
        'o': ('a narrow band across the heads of the metatarsals, continuous with the plantar ligaments of the metatarsophalangeal joints', 'dải hẹp nối ngang chỏm các xương đốt bàn chân, liền với các dây chằng gan chân của khớp đốt bàn chân – đốt ngón chân', ['wp-deep-transverse-metatarsal', KF]),
        'a': ('holds the heads of the metatarsals together', 'liên kết chỏm các xương đốt bàn chân với nhau', ['wp-deep-transverse-metatarsal', 'els-deep-transverse-metatarsal'])},
    'ip_capsules_foot': {
        'o': ('around each interphalangeal joint of the toes', 'bao quanh mỗi khớp gian đốt ngón chân', ['wp-ip-joints-foot', KF]),
        'a': ('enclose the interphalangeal (hinge) joints; one plantar and two collateral ligaments strengthen each', 'bao khớp bọc quanh các khớp gian đốt ngón chân (khớp bản lề); mỗi khớp được một dây chằng gan chân và hai dây chằng bên tăng cường', ['wp-ip-joints-foot', 'els-ip-joints-foot'])},
    'ip_collateral_foot': {
        'o': ('two at each interphalangeal joint of the toes, one on each side', 'hai dây ở mỗi khớp gian đốt ngón chân, mỗi bên một dây', ['wp-ip-joints-foot', KF]),
        'a': ('strengthen the capsule of the interphalangeal joints on each side', 'tăng cường hai bên bao khớp gian đốt ngón chân', [KF, 'els-ip-joints-foot'])},
    'ip_plantar_foot': {
        'o': ('the plantar aspect of each interphalangeal joint of the toes', 'ở mặt gan chân mỗi khớp gian đốt ngón chân', ['wp-ip-joints-foot', 'els-plantar-ip-foot']),
        'a': ('limit extension of the interphalangeal joints of the toes', 'hạn chế mức duỗi của các khớp gian đốt ngón chân', ['wp-plantar-plate', 'els-plantar-ip-foot'])},
}
TIPS_SEARCHED = [KF, KS, TS]

# the bones each one attaches to (relation rows "attaches_to", with its "Chỗ bám" fact; the same lists are in
# tools/soft_landmarks/attach_extra.json, where they place the painted attachments)
ATTACH = {
    'lateral_talocalcaneal': ['talus', 'calcaneus'],
    'medial_talocalcaneal': ['talus', 'calcaneus'],
    'posterior_talocalcaneal': ['talus', 'calcaneus'],
    'talonavicular': ['talus', 'navicular'],
    'plantar_calcaneonavicular': ['calcaneus', 'navicular'],
    'bifurcate': ['calcaneus', 'cuboid', 'navicular'],
    'dorsal_calcaneocuboid': ['calcaneus', 'cuboid'],
    'plantar_calcaneocuboid': ['calcaneus', 'cuboid'],
    'long_plantar': ['calcaneus', 'cuboid', 'metatarsal_2', 'metatarsal_3', 'metatarsal_4'],
    'dorsal_cuboideonavicular': ['cuboid', 'navicular'],
    'plantar_cuboideonavicular': ['cuboid', 'navicular'],
    'dorsal_cuneonavicular': ['navicular', 'medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform'],
    'plantar_cuneonavicular': ['navicular', 'medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform'],
    'dorsal_intercuneiform': ['medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform'],
    'plantar_intercuneiform': ['medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform'],
    'interosseous_intercuneiform': ['medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform'],
    'dorsal_cuneocuboid': ['lateral_cuneiform', 'cuboid'],
    'plantar_cuneocuboid': ['lateral_cuneiform', 'cuboid'],
    'interosseous_cuneocuboid': ['lateral_cuneiform', 'cuboid'],
    'dorsal_tarsometatarsal': ['medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform', 'cuboid', 'metatarsal_1', 'metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5'],
    'plantar_tarsometatarsal': ['medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform', 'cuboid', 'metatarsal_1', 'metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5'],
    'interosseous_cuneometatarsal': ['medial_cuneiform', 'lateral_cuneiform', 'metatarsal_2', 'metatarsal_3'],  # (its third band: metatarsal III in most sources, IV in some)
    'dorsal_metatarsal': ['metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5'],
    'plantar_metatarsal': ['metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5'],
    'interosseous_metatarsal': ['metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5'],
    'mtp_capsules': ['metatarsal_1', 'metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5', 'proximal_phalanx_1', 'proximal_phalanx_2', 'proximal_phalanx_3', 'proximal_phalanx_4', 'proximal_phalanx_5'],
    'mtp_collateral': ['metatarsal_1', 'metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5', 'proximal_phalanx_1', 'proximal_phalanx_2', 'proximal_phalanx_3', 'proximal_phalanx_4', 'proximal_phalanx_5'],
    'mtp_plantar': ['metatarsal_1', 'metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5', 'proximal_phalanx_1', 'proximal_phalanx_2', 'proximal_phalanx_3', 'proximal_phalanx_4', 'proximal_phalanx_5'],
    'deep_transverse_metatarsal': ['metatarsal_1', 'metatarsal_2', 'metatarsal_3', 'metatarsal_4', 'metatarsal_5'],
    'ip_capsules_foot': ['proximal_phalanx_1', 'proximal_phalanx_2', 'proximal_phalanx_3', 'proximal_phalanx_4', 'proximal_phalanx_5', 'middle_phalanx_2', 'middle_phalanx_3', 'middle_phalanx_4', 'middle_phalanx_5', 'distal_phalanx_1', 'distal_phalanx_2', 'distal_phalanx_3', 'distal_phalanx_4', 'distal_phalanx_5'],
    'ip_collateral_foot': ['proximal_phalanx_1', 'proximal_phalanx_2', 'proximal_phalanx_3', 'proximal_phalanx_4', 'proximal_phalanx_5', 'middle_phalanx_2', 'middle_phalanx_3', 'middle_phalanx_4', 'middle_phalanx_5', 'distal_phalanx_1', 'distal_phalanx_2', 'distal_phalanx_3', 'distal_phalanx_4', 'distal_phalanx_5'],
    'ip_plantar_foot': ['proximal_phalanx_1', 'proximal_phalanx_2', 'proximal_phalanx_3', 'proximal_phalanx_4', 'proximal_phalanx_5', 'middle_phalanx_2', 'middle_phalanx_3', 'middle_phalanx_4', 'middle_phalanx_5', 'distal_phalanx_1', 'distal_phalanx_2', 'distal_phalanx_3', 'distal_phalanx_4', 'distal_phalanx_5'],
}

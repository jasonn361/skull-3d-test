"""Knee extras (2026-12-19): the patellar ligament, the meniscofemoral ligaments and the patellar retinacula (all
built by tools/ligaments/knee.py; the patellar ligament keeps the lower limb's own names and relation rows). Read by build_content.py (NEW, KNEE) and lig_info.py (INFO, SOURCES).

Vietnamese names (names only, no text copied): Y Hà Nội "Các xương và khớp của chi dưới" (testyhoc.vn): "các dây
chằng chêm – đùi trước và sau", "các mạc hãm bánh chè trong và ngoài". The Võ Trường Toản lecture (VTT, pages 109 and
116) says "mạc giữ bánh chè trong và ngoài"; it decides, so Y Hà Nội's word is the "còn gọi". One book each = draft.
Facts: two sources that agree for every line (Wikipedia, Elsevier Complete Anatomy, Kenhub "The knee joint",
Radiopaedia; the lateral retinaculum's function also from Annals of Joint "synergistic effect of medial and lateral
patellar retinaculum"). Presence is given only as "not in every knee": the sources' percentages differ (Elsevier 71%
and 47%, Wikipedia's MRI study 64% and 12%).
"""

SOURCES = {
    'wp-posterior-meniscofemoral': ('Posterior meniscofemoral ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Posterior_meniscofemoral_ligament', 'CC BY-SA 4.0'),
    'wp-anterior-meniscofemoral': ('Anterior meniscofemoral ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Anterior_meniscofemoral_ligament', 'CC BY-SA 4.0'),
    'els-posterior-meniscofemoral': ('Posterior meniscofemoral ligament (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/posterior-meniscofemoral-ligament/23493', None),
    'els-anterior-meniscofemoral': ('Anterior meniscofemoral ligament (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb-right/anterior-meniscofemoral-ligament-right/23752', None),
    'wp-patellar-tendon': ('Patellar tendon (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Patellar_tendon', 'CC BY-SA 4.0'),
    'kh-knee-joint': ('The knee joint (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/the-knee-joint', None),
    'els-medial-patellar-retinaculum': ('Medial patellar retinaculum (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/medial-patellar-retinaculum/23988', None),
    'els-lateral-patellar-retinaculum': ('Lateral patellar retinaculum (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-lower-limb/lateral-patellar-retinaculum/16985', None),
    'rp-medial-patellar-retinaculum': ('Medial patellar retinaculum (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/medial-patellar-retinaculum', 'CC BY-NC-SA 3.0'),
    'rp-lateral-patellar-retinaculum': ('Lateral patellar retinaculum (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/lateral-patellar-retinaculum', 'CC BY-NC-SA 3.0'),
    'aoj-patellar-retinacula': ('The synergistic effect of medial and lateral patellar retinaculum on the stability of patella in full extension (Annals of Joint)', 'amegroups', 'https://aoj.amegroups.org/article/view/3999', None),
    'yhn-lower-limb-joints': ('Các xương và khớp của chi dưới (Giải phẫu Y Hà Nội, testyhoc.vn)', 'testyhoc', 'https://testyhoc.vn/cac-xuong-va-khop-cua-chi-duoi-giai-phau-y-ha-noi', None),
}
KK = 'kh-knee-joint'

# name -> (vi, en, checked, [còn gọi])
NEW = {
    'anterior_meniscofemoral': ('dây chằng chêm đùi trước', 'anterior meniscofemoral ligament', False, []),    # Y Hà Nội
    'posterior_meniscofemoral': ('dây chằng chêm đùi sau', 'posterior meniscofemoral ligament', False, []),    # Y Hà Nội
    'medial_patellar_retinaculum': ('mạc giữ bánh chè trong', 'medial patellar retinaculum', False, ['mạc hãm bánh chè trong']),      # VTT; Y Hà Nội
    'lateral_patellar_retinaculum': ('mạc giữ bánh chè ngoài', 'lateral patellar retinaculum', False, ['mạc hãm bánh chè ngoài']),    # VTT; Y Hà Nội
}
# added to the knee joint's group in the Parts tree, in this order
KNEE = ['patellar', 'anterior_meniscofemoral', 'posterior_meniscofemoral', 'medial_patellar_retinaculum', 'lateral_patellar_retinaculum']

_MF_A = ('helps to hold the lateral meniscus in place; not present in every knee',
         'giúp giữ sụn chêm ngoài tại chỗ; không phải gối nào cũng có')
INFO = {
    'patellar': {
        'o': ('from the apex of the patella to the tibial tuberosity', 'từ đỉnh xương bánh chè tới lồi củ chày', ['wp-patellar-tendon', KK, 'yhn-lower-limb-joints']),
        'a': ('it continues the tendon of quadriceps femoris from the patella to the tibia', 'phần tiếp nối phía dưới của gân cơ tứ đầu đùi, từ xương bánh chè tới xương chày',
              ['wp-patellar-tendon', KK])},
    'anterior_meniscofemoral': {
        'o': ('from the posterior horn of the lateral meniscus, upwards and medially in front of the posterior cruciate ligament, to the lateral side of the medial condyle of the femur',
              'từ sừng sau sụn chêm ngoài, chạy lên trên và vào trong ở trước dây chằng chéo sau, tới mặt ngoài lồi cầu trong xương đùi',
              ['wp-anterior-meniscofemoral', 'els-anterior-meniscofemoral', KK, 'yhn-lower-limb-joints']),
        'a': (_MF_A[0], _MF_A[1], ['wp-anterior-meniscofemoral', 'els-anterior-meniscofemoral', KK])},
    'posterior_meniscofemoral': {
        'o': ('from the posterior horn of the lateral meniscus, upwards and medially behind the posterior cruciate ligament, to the lateral side of the medial condyle of the femur',
              'từ sừng sau sụn chêm ngoài, chạy lên trên và vào trong ở sau dây chằng chéo sau, tới mặt ngoài lồi cầu trong xương đùi',
              ['wp-posterior-meniscofemoral', 'els-posterior-meniscofemoral', KK, 'yhn-lower-limb-joints']),
        'a': (_MF_A[0], _MF_A[1], ['wp-anterior-meniscofemoral', 'els-posterior-meniscofemoral', KK])},
    'medial_patellar_retinaculum': {
        'o': ('from the tendon of vastus medialis to the medial border of the patella and the patellar ligament, and back to the medial condyle of the tibia',
              'từ gân cơ rộng trong tới bờ trong xương bánh chè và dây chằng bánh chè, rồi ra sau tới lồi cầu trong xương chày',
              ['rp-medial-patellar-retinaculum', 'els-medial-patellar-retinaculum']),
        'a': ('holds the patella in place and resists its lateral displacement', 'giữ xương bánh chè tại chỗ, chống trượt xương bánh chè ra ngoài',
              ['rp-medial-patellar-retinaculum', 'els-medial-patellar-retinaculum'])},
    'lateral_patellar_retinaculum': {
        'o': ('from vastus lateralis and the iliotibial tract to the lateral border of the patella and the patellar ligament, and back to the lateral condyle of the tibia',
              'từ cơ rộng ngoài và dải chậu chày tới bờ ngoài xương bánh chè và dây chằng bánh chè, rồi ra sau tới lồi cầu ngoài xương chày',
              ['rp-lateral-patellar-retinaculum', 'els-lateral-patellar-retinaculum']),
        'a': ('holds the patella in place and resists its medial displacement or tilting', 'giữ xương bánh chè tại chỗ, chống xương bánh chè lệch hoặc nghiêng vào trong',
              ['els-lateral-patellar-retinaculum', 'aoj-patellar-retinacula'])},
}
TIPS_SEARCHED = ['wp-posterior-meniscofemoral', 'wp-anterior-meniscofemoral', KK, 'rp-medial-patellar-retinaculum']

ATTACH = {
    'anterior_meniscofemoral': ['femur'],
    'posterior_meniscofemoral': ['femur'],
    'medial_patellar_retinaculum': ['patella', 'tibia'],
    'lateral_patellar_retinaculum': ['patella', 'tibia'],
}

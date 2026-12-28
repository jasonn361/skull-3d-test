"""Leg ligaments: the card's info block (person, 2026-12-18): what each one attaches to and what it does, only what
two sources share (as the bones' facts). field -> (English, Vietnamese, [source ids]). Used by build_content.py.
"""
SOURCES = {
    'wp-pubofemoral-ligament': ('Pubofemoral ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Pubofemoral_ligament', 'CC BY-SA 4.0'),
    'wp-ischiofemoral-ligament': ('Ischiofemoral ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Ischiofemoral_ligament', 'CC BY-SA 4.0'),
    'wp-zona-orbicularis': ('Zona orbicularis (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Zona_orbicularis', 'CC BY-SA 4.0'),
    'wp-acetabular-labrum': ('Acetabular labrum (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Acetabular_labrum', 'CC BY-SA 4.0'),
    'wp-knee-capsule': ('Articular capsule of the knee joint (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Articular_capsule_of_the_knee_joint', 'CC BY-SA 4.0'),
    'wp-medial-collateral-ligament': ('Medial collateral ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Medial_collateral_ligament', 'CC BY-SA 4.0'),
    'wp-fibular-collateral-ligament': ('Fibular collateral ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Fibular_collateral_ligament', 'CC BY-SA 4.0'),
    'wp-transverse-ligament-knee': ('Transverse ligament of the knee (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Transverse_ligament_of_the_knee', 'CC BY-SA 4.0'),
    'wp-oblique-popliteal-ligament': ('Oblique popliteal ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Oblique_popliteal_ligament', 'CC BY-SA 4.0'),
    'wp-arcuate-popliteal-ligament': ('Arcuate popliteal ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Arcuate_popliteal_ligament', 'CC BY-SA 4.0'),
    'wp-deltoid-ligament': ('Deltoid ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Deltoid_ligament', 'CC BY-SA 4.0'),
    'wp-interosseous-talocalcaneal-ligament': ('Interosseous talocalcaneal ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Interosseous_talocalcaneal_ligament', 'CC BY-SA 4.0'),
    'orthobullets-ankle-ligaments': ('Ankle ligaments (Orthobullets)', 'orthobullets', 'https://www.orthobullets.com/foot-and-ankle/7005/ankle-ligaments', None),
}
H, KH_H = 'tma-hip-joint', 'kh-hip-joint'
K, KH_K = 'tma-knee-joint', 'kh-knee-joint'
A, KH_A = 'tma-ankle-joint', 'kh-ankle-joint'
TF, KH_TF = 'tma-tibiofibular-joints', 'kh-tibiofibular-joints'
OB = 'orthobullets-ankle-ligaments'

INFO = {
    # hip joint
    'hip_capsule': {
        'o': ('above, the rim of the acetabulum; below, the intertrochanteric line in front and the neck of the femur behind', 'ở trên bám vào vành ổ cối; ở dưới bám vào đường gian mấu ở phía trước và cổ xương đùi ở phía sau', [H, KH_H]),
        'a': ('encloses the hip joint and, with its ligaments, keeps it stable', 'bao quanh khớp hông và cùng các dây chằng giữ vững khớp', [H, KH_H])},
    'iliofemoral': {
        'o': ('from the anterior inferior iliac spine (and the acetabular rim) to the intertrochanteric line', 'từ gai chậu trước dưới (và vành ổ cối) tới đường gian mấu', [H, KH_H, 'wp-iliofemoral-ligament']),
        'a': ('prevents hyperextension of the hip joint', 'ngăn khớp hông duỗi quá mức', [H, KH_H, 'wp-iliofemoral-ligament'])},
    'pubofemoral': {
        'o': ('from the superior pubic ramus to the lower part of the intertrochanteric line', 'từ ngành trên xương mu tới phần dưới đường gian mấu', [H, KH_H, 'wp-pubofemoral-ligament']),
        'a': ('limits abduction of the hip', 'hạn chế dạng đùi quá mức', [H, KH_H, 'wp-pubofemoral-ligament'])},
    'ischiofemoral': {
        'o': ('from the ischium behind and below the acetabulum, winding around the neck of the femur to the region of the greater trochanter', 'từ xương ngồi ở sau dưới ổ cối, cuốn quanh cổ xương đùi tới vùng mấu chuyển lớn', [H, KH_H]),
        'a': ('reinforces the capsule of the hip joint posteriorly', 'tăng cường mặt sau bao khớp hông', [KH_H, 'wp-ischiofemoral-ligament'])},
    'zona_orbicularis': {
        'o': ('circular fibres of the capsule forming a ring around the neck of the femur', 'các thớ vòng của bao khớp tạo thành vòng quanh cổ xương đùi', [KH_H, 'wp-zona-orbicularis']),
        'a': ('encircles the neck of the femur like a collar', 'ôm cổ xương đùi như một vòng đai', [KH_H, 'wp-zona-orbicularis'])},
    'acetabular_labrum': {
        'o': ('the bony rim of the acetabulum, continuing across the notch as the transverse acetabular ligament', 'bờ xương ổ cối, nối tiếp qua khuyết ổ cối bằng dây chằng ngang ổ cối', [KH_H, 'wp-acetabular-labrum']),
        'a': ('deepens the socket and enlarges its articular surface', 'làm ổ cối sâu thêm và tăng diện tích tiếp khớp', [H, KH_H, 'wp-acetabular-labrum'])},
    'transverse_acetabular': {
        'o': ('the ligament bridges the acetabular notch', 'bắc ngang khuyết ổ cối', [KH_H, 'wp-transverse-acetabular-ligament']),
        'a': ('converts the notch into a foramen through which vessels and nerves enter the joint', 'biến khuyết ổ cối thành một lỗ cho mạch máu và thần kinh đi vào khớp', [KH_H, 'wp-transverse-acetabular-ligament'])},
    'head_of_femur': {
        'o': ('from the fovea of the femoral head to the acetabular notch and the transverse acetabular ligament', 'từ hõm chỏm đùi tới khuyết ổ cối và dây chằng ngang ổ cối', [H, KH_H, 'wp-ligament-of-head-of-femur']),
        'a': ('conveys a small branch of the obturator artery to the head of the femur; contributes little to stability', 'mang một nhánh nhỏ của động mạch bịt tới chỏm xương đùi; ít góp phần giữ vững khớp', [H, KH_H])},
    # knee joint
    'knee_capsule': {
        'o': ('the margins of the articular surfaces of the femur and tibia, and the borders of the patella in front', 'bờ các diện khớp xương đùi và xương chày, và bờ xương bánh chè ở trước', [KH_K, 'wp-knee-capsule']),
        'a': ('encloses the knee joint; its synovial lining keeps the joint lubricated', 'bao quanh khớp gối; lớp hoạt dịch bên trong giữ cho khớp trơn', [KH_K, 'wp-knee-capsule'])},
    'tibial_collateral': {
        'o': ('from the medial epicondyle of the femur to the medial condyle and the upper part of the medial surface of the tibia', 'từ mỏm trên lồi cầu trong xương đùi tới lồi cầu trong và phần trên mặt trong xương chày', [K, KH_K, 'wp-medial-collateral-ligament']),
        'a': ('prevents the knee joint from opening on its medial side (resists valgus force)', 'ngăn khớp gối bị mở ra ở phía trong (chống lực vẹo ngoài)', [K, 'wp-medial-collateral-ligament'])},
    'fibular_collateral': {
        'o': ('from the lateral femoral epicondyle to the head of the fibula', 'từ mỏm trên lồi cầu ngoài xương đùi tới chỏm xương mác', [K, KH_K, 'wp-fibular-collateral-ligament']),
        'a': ('prevents the knee joint from opening on its lateral side', 'ngăn khớp gối bị mở ra ở phía ngoài', [K, KH_K])},
    'anterior_cruciate': {
        'o': ('from the anterior intercondylar area of the tibia to the medial surface of the lateral condyle of the femur', 'từ diện gian lồi cầu trước xương chày tới mặt trong lồi cầu ngoài xương đùi', [K, KH_K, 'wp-cruciate-ligament']),
        'a': ('stops the tibia sliding forward on the femur', 'ngăn xương chày trượt ra trước so với xương đùi', [K, KH_K, 'wp-cruciate-ligament'])},
    'posterior_cruciate': {
        'o': ('from the posterior intercondylar area of the tibia to the medial femoral condyle', 'từ diện gian lồi cầu sau xương chày tới lồi cầu trong xương đùi', [K, KH_K, 'wp-cruciate-ligament']),
        'a': ('stops the tibia sliding backward on the femur', 'ngăn xương chày trượt ra sau so với xương đùi', [K, KH_K, 'wp-cruciate-ligament'])},
    'medial_meniscus': {
        'o': ('both horns to the intercondylar area of the tibia; attached to the tibial collateral ligament', 'hai sừng bám vào diện gian lồi cầu xương chày; dính với dây chằng bên chày', [K, KH_K, 'wp-medial-meniscus']),
        'a': ('deepens the tibial surface for the femur and absorbs shock', 'làm mặt khớp của xương chày sâu thêm để tiếp khớp với xương đùi và giảm chấn động', [K, KH_K, 'wp-medial-meniscus'])},
    'lateral_meniscus': {
        'o': ('both horns are attached to the intercondylar area of the tibia', 'hai sừng bám vào diện gian lồi cầu xương chày', [K, KH_K, 'wp-lateral-meniscus']),
        'a': ('deepens the tibial surface for the femur and absorbs shock', 'làm mặt khớp của xương chày sâu thêm để tiếp khớp với xương đùi và giảm chấn động', [K, KH_K])},
    'transverse_knee': {
        'o': ('connects the anterior margins of the lateral and medial menisci', 'nối bờ trước sụn chêm ngoài với sụn chêm trong', [KH_K, 'wp-transverse-ligament-knee']),
        'a': ('stabilises the anterior horns of the menisci as the knee moves', 'giữ vững sừng trước hai sụn chêm khi gối cử động', [KH_K, 'wp-transverse-ligament-knee'])},
    'oblique_popliteal': {
        'o': ('an expansion of the tendon of semimembranosus that passes to the lateral condyle of the femur', 'một trẽ của gân cơ bán màng, đi tới lồi cầu ngoài xương đùi', [KH_K, 'wp-oblique-popliteal-ligament']),
        'a': ('reinforces the capsule of the knee joint posteriorly', 'tăng cường mặt sau bao khớp gối', [KH_K, 'wp-oblique-popliteal-ligament'])},
    'arcuate_popliteal': {
        'o': ('from the posterior surface of the head of the fibula, arching over the tendon of popliteus to the posterior part of the capsule', 'từ mặt sau chỏm xương mác, uốn cong trên gân cơ khoeo tới mặt sau bao khớp', [KH_K, 'wp-arcuate-popliteal-ligament']),
        'a': ('reinforces the posterolateral part of the capsule of the knee joint', 'tăng cường phần sau ngoài bao khớp gối', [KH_K, 'wp-arcuate-popliteal-ligament'])},
    # tibiofibular joints
    'superior_tibiofibular_capsule': {
        'o': ('the margins of the facets on the fibular head and the lateral condyle of the tibia', 'bờ các diện khớp ở chỏm xương mác và lồi cầu ngoài xương chày', [TF, KH_TF]),
        'a': ('with its ligaments, keeps the joint stable', 'cùng các dây chằng giữ vững khớp', [TF, KH_TF])},
    'anterior_fibular_head': {
        'o': ('from the anterior surface of the head of the fibula to the anterior surface of the lateral condyle of the tibia', 'từ mặt trước chỏm xương mác tới mặt trước lồi cầu ngoài xương chày', [TF, KH_TF]),
        'a': ('holds the head of the fibula against the tibia', 'giữ chỏm xương mác áp vào xương chày', [TF, KH_TF])},
    'posterior_fibular_head': {
        'o': ('from the posterior surface of the head of the fibula to the posterior surface of the lateral condyle of the tibia', 'từ mặt sau chỏm xương mác tới mặt sau lồi cầu ngoài xương chày', [TF, KH_TF]),
        'a': ('holds the head of the fibula against the tibia', 'giữ chỏm xương mác áp vào xương chày', [TF, KH_TF])},
    'interosseous_membrane_leg': {
        'o': ('the interosseous borders of the tibia and fibula, along their shafts', 'bờ gian cốt xương chày và xương mác, dọc theo thân xương', [KH_TF, 'wp-interosseous-membrane-leg']),
        'a': ('connects the shafts of the tibia and fibula', 'nối thân xương chày với thân xương mác', [KH_TF, 'wp-interosseous-membrane-leg'])},
    'anterior_tibiofibular': {
        'o': ('from the anterior surface of the lower end of the tibia to the anterior surface of the lateral malleolus', 'từ mặt trước đầu dưới xương chày tới mặt trước mắt cá ngoài', [KH_TF, TF]),
        'a': ('binds the lower ends of the tibia and fibula together, maintaining the ankle mortise', 'nối đầu dưới xương chày với xương mác, giữ vững gọng chày mác', [A, OB])},
    'posterior_tibiofibular': {
        'o': ('from the posterior surface of the lower end of the tibia to the posterior surface of the lateral malleolus', 'từ mặt sau đầu dưới xương chày tới mặt sau mắt cá ngoài', [KH_TF, TF]),
        'a': ('binds the lower ends of the tibia and fibula together, maintaining the ankle mortise', 'nối đầu dưới xương chày với xương mác, giữ vững gọng chày mác', [A, OB])},
    # ankle
    'deltoid': {
        'o': ('from the medial malleolus, fanning out to the navicular, the talus and the sustentaculum tali of the calcaneus', 'từ mắt cá trong, tỏa xuống xương ghe, xương sên và mỏm đỡ xương sên của xương gót', [A, KH_A, 'wp-deltoid-ligament']),
        'a': ('resists excessive eversion of the foot', 'chống nghiêng bàn chân ra ngoài quá mức', [A, KH_A, 'wp-deltoid-ligament'])},
    'anterior_talofibular': {
        'o': ('from the lateral malleolus to the neck of the talus', 'từ mắt cá ngoài tới cổ xương sên', [A, KH_A, 'wp-anterior-talofibular-ligament']),
        'a': ('resists inversion, especially when the foot is plantarflexed; it is the ligament most often torn in an ankle sprain', 'chống nghiêng bàn chân vào trong, nhất là khi gấp gan chân; đây là dây chằng hay bị rách nhất khi bong gân cổ chân', [A, OB, 'wp-anterior-talofibular-ligament'])},
    'calcaneofibular': {
        'o': ('from the tip of the lateral malleolus to the lateral surface of the calcaneus', 'từ đỉnh mắt cá ngoài tới mặt ngoài xương gót', [A, KH_A, 'wp-calcaneofibular-ligament']),
        'a': ('resists inversion', 'chống nghiêng bàn chân vào trong', [A, OB, 'wp-calcaneofibular-ligament'])},
    'posterior_talofibular': {
        'o': ('from the malleolar fossa of the lateral malleolus to the lateral tubercle of the talus', 'từ hố mắt cá ngoài tới củ ngoài xương sên', [A, KH_A, 'wp-posterior-talofibular-ligament']),
        'a': ('part of the lateral ligament, which stabilises the ankle joint', 'là một phần của dây chằng bên ngoài, giữ vững khớp cổ chân', [A, OB])},
    'interosseous_talocalcaneal': {
        'o': ('from the sulcus tali to the calcaneal sulcus, in the tarsal sinus', 'từ rãnh sên tới rãnh gót, trong xoang cổ chân', ['kh-joints-ligaments-foot', 'wp-interosseous-talocalcaneal-ligament']),
        'a': ('binds the talus to the calcaneus', 'nối chặt xương sên với xương gót', ['kh-joints-ligaments-foot', 'wp-interosseous-talocalcaneal-ligament'])},
}

# Where these attach, by their "o" above: the rows of the Relations tab that the lower limb's own rows leave out (their
# cards had none, 2026-12-22). The zona orbicularis has no end of its own: it is a ring of the capsule's fibres.
_FIBULAR_HEAD = ['fibula.head', 'tibia.lateral_condyle']
ATTACH = {
    'hip_capsule': ['hip_bone.acetabular_margin', 'femur.intertrochanteric_line', 'femur.neck'],
    'pubofemoral': ['hip_bone.superior_pubic_ramus', 'femur.intertrochanteric_line'],
    'ischiofemoral': ['hip_bone.ischium', 'femur.greater_trochanter'],
    'knee_capsule': ['femur', 'tibia', 'patella'],
    'transverse_knee': ['lig.lateral_meniscus', 'lig.medial_meniscus'],
    'oblique_popliteal': ['femur.lateral_condyle'],
    'arcuate_popliteal': ['fibula.head'],
    'superior_tibiofibular_capsule': _FIBULAR_HEAD,
    'anterior_fibular_head': _FIBULAR_HEAD,
    'posterior_fibular_head': _FIBULAR_HEAD,
    'anterior_tibiofibular': ['tibia', 'fibula.lateral_malleolus'],
    'posterior_tibiofibular': ['tibia', 'fibula.lateral_malleolus'],
    'interosseous_talocalcaneal': ['talus.talar_sulcus', 'calcaneus.calcaneal_sulcus'],
}

# tips: the bones' cruciate tips (intercondylar fossa of the femur) also on the cruciate ligaments' cards
COPY_TIPS = {'anterior_cruciate': ['femur.intercondylar_fossa.t4', 'femur.intercondylar_fossa.r2'],
             'posterior_cruciate': ['femur.intercondylar_fossa.t4', 'femur.intercondylar_fossa.r2']}
TIPS_SEARCHED = ['tma-hip-joint', 'kh-hip-joint', 'tma-knee-joint', 'kh-knee-joint', 'tma-ankle-joint', 'kh-ankle-joint', 'epomedicine-cruciate-mnemonics']

# the foot (2026-12-19): tools/ligaments/foot_data.py
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import foot_data as _foot
INFO.update(_foot.INFO)
SOURCES.update(_foot.SOURCES)
TIPS_SEARCHED = TIPS_SEARCHED + [s for s in _foot.TIPS_SEARCHED if s not in TIPS_SEARCHED]
# the knee extras (2026-12-19): tools/ligaments/knee_data.py
import knee_data as _knee
INFO.update(_knee.INFO)
SOURCES.update(_knee.SOURCES)
TIPS_SEARCHED = TIPS_SEARCHED + [s for s in _knee.TIPS_SEARCHED if s not in TIPS_SEARCHED]

"""Leg muscles: the card's info block (person, 2026-12-18: every muscle shows origin, insertion, action, nerve and
blood supply, like the bones' facts: only what two sources agree on; where they differ the fact is kept but hidden).

Each entry: field -> (English, Vietnamese, [source ids]) or, for a disputed field, ('differ', note, [source ids]).
Wording says only what the listed sources share (often less detail than one of them gives). Vietnamese terms: the
app's own landmark names (content/index.json) and the usual VTT forms for nerves and arteries.
Origin and insertion also take the sources of the lower limb's own cross-checked attachment facts about the muscle
(build_content.py adds them). Used by tools/muscles/build_content.py.
"""

# sources (added to content/sources.json by build_content.py when missing)
SOURCES = {
    'openstax-ap2e-lower-limb-muscles': ('Anatomy and Physiology 2e, 11.6 Appendicular muscles of the pelvic girdle and lower limbs (OpenStax)', 'openstax',
                                         'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-6-appendicular-muscles-of-the-pelvic-girdle-and-lower-limbs', 'CC BY 4.0'),
    'wp-list-skeletal-muscles': ('List of skeletal muscles of the human body (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/List_of_skeletal_muscles_of_the_human_body', 'CC BY-SA 4.0'),
    'wp-gemelli': ('Gemelli muscles (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Gemelli_muscles', 'CC BY-SA 4.0'),
    'tma-posterior-compartment-leg': None, 'tma-anterior-compartment-leg': None, 'tma-lateral-compartment-leg': None,
    'tma-gluteal-region': None, 'tma-anterior-thigh': None, 'tma-medial-thigh': None, 'tma-hamstrings': None, 'tma-foot-muscles': None,
    'tma-fascia-lata': None,
    'kh-gastrocnemius-muscle': ('Gastrocnemius muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/gastrocnemius-muscle', None),
    'kh-soleus-muscle': ('Soleus muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/soleus-muscle', None),
    'kh-plantaris-muscle': ('Plantaris muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/plantaris-muscle', None),
    'kh-popliteus-muscle': ('Popliteus muscle (Kenhub)', 'kenhub', 'https://kenhub.com/en/library/anatomy/popliteus-muscle', None),
    'kh-obturator-internus-muscle': ('Obturator internus muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/obturator-internus-muscle', None),
    'kh-superior-gemellus-muscle': ('Superior gemellus muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/superior-gemellus-muscle', None),
    'kh-inferior-gemellus-muscle': ('Inferior gemellus muscle (Kenhub)', 'kenhub', 'https://kenhub.com/en/library/anatomy/inferior-gemellus-muscle', None),
    'kh-iliopsoas-muscle': ('Iliopsoas muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/iliopsoas-muscle', None),
    'kh-pectineus-muscle': ('Pectineus muscle (Kenhub)', 'kenhub', 'https://kenhub.com/en/library/anatomy/pectineus-muscle', None),
    'kh-flexor-hallucis-longus-muscle': ('Flexor hallucis longus muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/flexor-hallucis-longus-muscle', None),
    'kh-peroneal-muscles': ('Peroneal muscles of the lower leg (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/peroneal-muscles-of-the-lower-leg', None),
    'kh-fdmb-foot': ('Flexor digiti minimi brevis of the foot (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/flexor-digiti-minimi-brevis-of-the-foot', None),
    'kh-dorsal-interossei-foot': ('Dorsal interossei muscles of the foot (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/dorsal-interossei-muscles-of-the-foot', None),
    'rp-obturator-internus': ('Obturator internus (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/obturator-internus?lang=us', None),
    'rp-fdmb-foot': ('Flexor digiti minimi brevis (foot) (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/44462', None),
    'sp-foot-muscles': ('Anatomy, bony pelvis and lower limb: foot muscles (StatPearls)', 'statpearls', 'https://statpearls.com/sp/al/48/32230/', None),
    'sp-leg-posterior': ('Anatomy, bony pelvis and lower limb: leg posterior compartment (StatPearls)', 'statpearls', 'https://statpearls.com/point-of-care/36325', None),
    'ttuhsc-leg-foot': ('Anterior and lateral leg and foot, dissector answers (Texas Tech HSC El Paso)', 'ttuhsc', 'https://anatomy.ttuhscep.edu/musculoskeletal_system/leg_ans.html', None),
    'wsu-posterior-leg': ('Posterior leg (WSU gross anatomy textbook)', 'wsu', 'https://learning.medicine.wsu.edu/gross-anatomy/textbook/27-posterior-leg', None),
}

X, W = 'openstax-ap2e-lower-limb-muscles', 'wp-list-skeletal-muscles'
# the Võ Trường Toản lecture and Y Hà Nội's lesson on the leg and foot: where an end follows the book (tools/relations/vtt_ends.py)
VTT, YHN = 'vtt-bai-giang-giai-phau-2026', 'tyh-co-cang-chan-ban-chan'
GL, AT, MT, HA = 'tma-gluteal-region', 'tma-anterior-thigh', 'tma-medial-thigh', 'tma-hamstrings'
AL, LL, PL, FT = 'tma-anterior-compartment-leg', 'tma-lateral-compartment-leg', 'tma-posterior-compartment-leg', 'tma-foot-muscles'

# vessels and nerves, by key: (en, vi)
SUP_GLUT = ('superior gluteal artery', 'động mạch mông trên')
INF_GLUT = ('inferior gluteal artery', 'động mạch mông dưới')

INFO = {
    # gluteal region
    'gluteus_maximus': {
        'o': ('the ilium behind the posterior gluteal line, the sacrum and the coccyx', 'xương cánh chậu phía sau đường mông sau, xương cùng và xương cụt', [GL, X]),
        'i': ('the iliotibial tract and the gluteal tuberosity of the femur', 'dải chậu chày và lồi củ cơ mông xương đùi', [GL, W]),
        'a': ('extends the thigh at the hip and helps rotate it laterally', 'duỗi đùi tại khớp hông và góp phần xoay ngoài đùi', [GL, X]),
        'n': ('inferior gluteal nerve', 'thần kinh mông dưới', [GL, W]),
        'b': ('superior and inferior gluteal arteries', 'động mạch mông trên và động mạch mông dưới', [GL, W])},
    'gluteus_medius': {
        'o': ('the gluteal (external) surface of the ilium', 'mặt ngoài (mặt mông) xương cánh chậu', [GL, X]),
        'i': ('the lateral surface of the greater trochanter', 'mặt ngoài mấu chuyển lớn', [GL])},
    'gluteus_minimus': {
        'o': ('the gluteal (external) surface of the ilium', 'mặt ngoài (mặt mông) xương cánh chậu', [GL, X]),
        'i': ('the anterior surface of the greater trochanter', 'mặt trước mấu chuyển lớn', [GL])},
    'tensor_fasciae_latae': {
        'o': ('the anterior iliac crest and the anterior superior iliac spine', 'phần trước mào chậu và gai chậu trước trên', [GL, X]),
        'i': ('the iliotibial tract', 'dải chậu chày', [GL, W]),
        'a': ('helps flex and abduct the thigh and keeps the iliotibial tract taut', 'góp phần gấp và dạng đùi, giữ căng dải chậu chày', [GL, X]),
        'n': ('superior gluteal nerve', 'thần kinh mông trên', [GL, W]),
        'b': ('superior gluteal artery', 'động mạch mông trên', [GL, W])},
    'piriformis': {
        'o': ('the anterior (pelvic) surface of the sacrum', 'mặt trước (mặt chậu hông) xương cùng', [GL, X]),
        'i': ('the greater trochanter of the femur', 'mấu chuyển lớn xương đùi', [GL]),
        'a': ('rotates the thigh laterally and stabilises the hip joint', 'xoay ngoài đùi và giữ vững khớp hông', [GL, X]),
        'n': ('nerve to piriformis', 'thần kinh cơ hình lê', [GL, W]),
        'b': ('superior and inferior gluteal arteries', 'động mạch mông trên và động mạch mông dưới', [GL, W])},
    'superior_gemellus': {
        'o': ('the ischial spine', 'gai ngồi', [GL, X]),
        'i': ('the greater trochanter of the femur', 'mấu chuyển lớn xương đùi', [GL]),
        'a': ('rotates the thigh laterally and stabilises the hip joint', 'xoay ngoài đùi và giữ vững khớp hông', [GL, X]),
        'n': ('nerve to obturator internus', 'thần kinh cơ bịt trong', [GL, W]),
        'b': ('inferior gluteal artery', 'động mạch mông dưới', ['wp-gemelli', 'kh-superior-gemellus-muscle'])},
    'inferior_gemellus': {
        'o': ('the ischial tuberosity', 'ụ ngồi', [GL, X]),
        'i': ('the greater trochanter of the femur', 'mấu chuyển lớn xương đùi', [GL]),
        'a': ('rotates the thigh laterally and stabilises the hip joint', 'xoay ngoài đùi và giữ vững khớp hông', [GL, X]),
        'n': ('nerve to quadratus femoris', 'thần kinh cơ vuông đùi', [GL, W]),
        'b': ('differ', 'inferior gluteal artery (Wikipedia) or medial circumflex femoral artery (Kenhub)', ['wp-gemelli', 'kh-inferior-gemellus-muscle'])},
    'obturator_internus': {
        'o': ('the internal surface of the obturator membrane and the margins of the obturator foramen', 'mặt trong màng bịt và bờ lỗ bịt', [GL, X]),
        'i': ('the greater trochanter of the femur', 'mấu chuyển lớn xương đùi', [GL]),
        'a': ('rotates the thigh laterally and stabilises the hip joint', 'xoay ngoài đùi và giữ vững khớp hông', [GL, X]),
        'n': ('nerve to obturator internus', 'thần kinh cơ bịt trong', [GL, W]),
        'b': ('differ', 'inferior gluteal artery (Radiopaedia) or obturator and internal pudendal arteries (Kenhub)', ['rp-obturator-internus', 'kh-obturator-internus-muscle'])},
    'obturator_externus': {
        'o': ('the external surface of the obturator membrane and the bone around the obturator foramen', 'mặt ngoài màng bịt và phần xương quanh lỗ bịt', [MT]),
        'i': ('the trochanteric fossa, behind the greater trochanter', 'hố mấu chuyển, phía sau mấu chuyển lớn', [MT]),
        'a': ('adducts the thigh and rotates it laterally', 'khép đùi và xoay ngoài đùi', [MT, W]),
        'n': ('obturator nerve', 'thần kinh bịt', [MT, W]),
        'b': ('obturator artery', 'động mạch bịt', [MT, W])},
    'quadratus_femoris': {
        'o': ('the lateral side of the ischial tuberosity', 'phía ngoài ụ ngồi', [GL, X]),
        'i': ('the quadrate tubercle on the intertrochanteric crest', 'củ cơ vuông đùi trên mào gian mấu', [GL]),
        'a': ('rotates the thigh laterally', 'xoay ngoài đùi', [GL, X]),
        'n': ('nerve to quadratus femoris', 'thần kinh cơ vuông đùi', [GL, W]),
        'b': ('inferior gluteal artery', 'động mạch mông dưới', [GL, W])},
    # iliopsoas
    'iliacus': {
        'o': ('the iliac fossa', 'hố chậu', [AT, X, W]),
        'i': ('the lesser trochanter of the femur, with psoas major', 'mấu chuyển bé xương đùi, cùng cơ thắt lưng lớn', [AT, W]),
        'a': ('flexes the thigh at the hip', 'gấp đùi tại khớp hông', [AT, X]),
        'n': ('femoral nerve', 'thần kinh đùi', [AT, W]),
        'b': ('iliolumbar artery, among others', 'động mạch chậu thắt lưng và các nhánh khác', ['kh-iliopsoas-muscle', W])},
    'psoas_major': {
        'o': ('the lumbar vertebrae (bodies and transverse processes) and T12', 'các đốt sống thắt lưng (thân và mỏm ngang) và đốt sống ngực XII', [X, W]),
        'i': ('the lesser trochanter of the femur, with iliacus', 'mấu chuyển bé xương đùi, cùng cơ chậu', [AT, W]),
        'a': ('flexes the thigh at the hip', 'gấp đùi tại khớp hông', [AT, X]),
        'n': ('anterior rami of the lumbar nerves (L1–L3)', 'nhánh trước các thần kinh thắt lưng (L1–L3)', [AT, W]),
        'b': ('mainly the iliolumbar artery', 'chủ yếu là động mạch chậu thắt lưng', ['kh-iliopsoas-muscle', W])},
    # anterior thigh
    'sartorius': {
        'o': ('the anterior superior iliac spine', 'gai chậu trước trên', [AT, X]),
        'i': ('the upper medial surface of the tibia', 'phần trên mặt trong xương chày', [AT]),
        'a': ('flexes, abducts and laterally rotates the thigh at the hip and flexes the knee', 'gấp, dạng và xoay ngoài đùi tại khớp hông, gấp cẳng chân tại khớp gối', [AT, X]),
        'n': ('femoral nerve', 'thần kinh đùi', [AT, W]),
        'b': ('femoral artery', 'động mạch đùi', [AT, W])},
    'rectus_femoris': {
        'o': ('the anterior inferior iliac spine and the ilium just above the acetabulum', 'gai chậu trước dưới và phần xương cánh chậu ngay trên ổ cối', [AT, X, W]),
        'i': ('the patella through the quadriceps tendon', 'xương bánh chè qua gân cơ tứ đầu đùi', [AT, X, W]),
        'a': ('extends the knee and flexes the thigh at the hip', 'duỗi cẳng chân tại khớp gối và gấp đùi tại khớp hông', [AT, X]),
        'n': ('femoral nerve', 'thần kinh đùi', [AT, W]),
        'b': ('femoral artery', 'động mạch đùi', [AT, W])},
    'vastus_lateralis': {
        'o': ('the greater trochanter and the lateral lip of the linea aspera', 'mấu chuyển lớn và mép ngoài đường ráp', [AT, X, W]),
        'i': ('the patella through the quadriceps tendon', 'xương bánh chè qua gân cơ tứ đầu đùi', [AT, X, W]),
        'a': ('extends the knee', 'duỗi cẳng chân tại khớp gối', [AT, X]),
        'n': ('femoral nerve', 'thần kinh đùi', [AT, W]),
        'b': ('femoral artery', 'động mạch đùi', [AT, W])},
    'vastus_medialis': {
        'o': ('the intertrochanteric line and the medial lip of the linea aspera', 'đường gian mấu và mép trong đường ráp', [AT, X]),
        'i': ('the patella through the quadriceps tendon', 'xương bánh chè qua gân cơ tứ đầu đùi', [AT, X, W]),
        'a': ('extends the knee', 'duỗi cẳng chân tại khớp gối', [AT, X]),
        'n': ('femoral nerve', 'thần kinh đùi', [AT, W]),
        'b': ('femoral artery', 'động mạch đùi', [AT, W])},
    'vastus_intermedius': {
        'o': ('the anterior and lateral surfaces of the femoral shaft', 'mặt trước và mặt ngoài thân xương đùi', [AT, X, W]),
        'i': ('the patella through the quadriceps tendon', 'xương bánh chè qua gân cơ tứ đầu đùi', [AT, X, W]),
        'a': ('extends the knee', 'duỗi cẳng chân tại khớp gối', [AT, X]),
        'n': ('femoral nerve', 'thần kinh đùi', [AT, W]),
        'b': ('femoral artery', 'động mạch đùi', [AT, W])},
    # medial thigh
    'pectineus': {
        'o': ('the pectineal line (pecten) of the pubis', 'đường lược xương mu', [AT, X]),
        'i': ('the pectineal line of the femur, just below the lesser trochanter', 'đường lược xương đùi, ngay dưới mấu chuyển bé', [AT]),
        'a': ('adducts and flexes the thigh at the hip', 'khép và gấp đùi tại khớp hông', [AT, X]),
        'n': ('femoral nerve, sometimes also the obturator nerve', 'thần kinh đùi, đôi khi có thêm thần kinh bịt', [AT, W]),
        'b': ('obturator artery (with the medial circumflex femoral artery)', 'động mạch bịt (cùng động mạch mũ đùi trong)', ['kh-pectineus-muscle', W])},
    'adductor_longus': {
        'o': ('the body of the pubis', 'thân xương mu', [MT, X]),
        'i': ('the middle of the linea aspera', 'đoạn giữa đường ráp', [MT]),
        'a': ('adducts the thigh', 'khép đùi', [MT, X]),
        'n': ('obturator nerve', 'thần kinh bịt', [MT, W]),
        'b': ('obturator artery', 'động mạch bịt', [MT, W])},
    'adductor_brevis': {
        'o': ('the body and inferior ramus of the pubis', 'thân và ngành dưới xương mu', [MT, X]),
        'i': ('the upper linea aspera, above adductor longus', 'phần trên đường ráp, trên chỗ bám của cơ khép dài', [MT]),
        'a': ('adducts the thigh', 'khép đùi', [MT, X]),
        'n': ('obturator nerve', 'thần kinh bịt', [MT, W]),
        'b': ('obturator artery', 'động mạch bịt', [MT, W])},
    'adductor_magnus': {
        'o': ('the inferior pubic ramus, the ramus of the ischium and the ischial tuberosity', 'ngành dưới xương mu, ngành xương ngồi và ụ ngồi', [MT, X]),
        'i': ('the linea aspera, the medial supracondylar line and the adductor tubercle', 'đường ráp, đường trên lồi cầu trong và củ cơ khép', [MT]),
        'a': ('adducts the thigh; its adductor part also flexes it and its hamstring part extends it', 'khép đùi; phần khép còn gấp đùi, phần ụ ngồi còn duỗi đùi', [MT, X]),
        'n': ('obturator nerve (adductor part) and the tibial part of the sciatic nerve (hamstring part)', 'thần kinh bịt (phần khép) và phần chày của thần kinh ngồi (phần ụ ngồi)', [MT, W]),
        'b': ('obturator artery', 'động mạch bịt', [MT, W])},
    'gracilis': {
        'o': ('the body and inferior ramus of the pubis', 'thân và ngành dưới xương mu', [MT, X]),
        'i': ('the upper medial surface of the tibia', 'phần trên mặt trong xương chày', [MT]),
        'a': ('adducts the thigh and flexes the knee', 'khép đùi và gấp cẳng chân tại khớp gối', [MT, X]),
        'n': ('obturator nerve', 'thần kinh bịt', [MT, W]),
        'b': ('obturator artery', 'động mạch bịt', [MT, W])},
    # posterior thigh
    'biceps_femoris': {
        'o': ('the ischial tuberosity', 'ụ ngồi', [HA, X, W]),
        'i': ('the head of the fibula (common tendon with the short head)', 'chỏm xương mác (gân chung với đầu ngắn)', [HA, W]),
        'a': ('flexes the knee, extends the thigh at the hip and rotates laterally', 'gấp cẳng chân tại khớp gối, duỗi đùi tại khớp hông và xoay ngoài', [HA, X]),
        'n': ('tibial part of the sciatic nerve', 'phần chày của thần kinh ngồi', [HA, W]),
        'b': ('inferior gluteal artery and perforating arteries', 'động mạch mông dưới và các động mạch xuyên', [HA, W])},
    'short_head_of_biceps_femoris': {
        'o': ('the linea aspera of the femur', 'đường ráp xương đùi', [HA, X, W]),
        'i': ('the head of the fibula (common tendon with the long head)', 'chỏm xương mác (gân chung với đầu dài)', [HA, W]),
        'a': ('flexes the knee and rotates the leg laterally when the knee is flexed', 'gấp cẳng chân tại khớp gối và xoay ngoài cẳng chân khi gối gấp', [HA, X]),
        'n': ('common fibular part of the sciatic nerve', 'phần mác chung của thần kinh ngồi', [HA, W]),
        'b': ('perforating arteries', 'các động mạch xuyên', [HA, W])},
    'semitendinosus': {
        'o': ('the ischial tuberosity', 'ụ ngồi', [HA, X]),
        'i': ('the upper medial surface of the tibia', 'phần trên mặt trong xương chày', [HA]),
        'a': ('flexes the knee, extends the thigh at the hip and rotates medially', 'gấp cẳng chân tại khớp gối, duỗi đùi tại khớp hông và xoay trong', [HA, X]),
        'n': ('tibial part of the sciatic nerve', 'phần chày của thần kinh ngồi', [HA, W]),
        'b': ('inferior gluteal artery and perforating arteries', 'động mạch mông dưới và các động mạch xuyên', [HA, W])},
    'semimembranosus': {
        'o': ('the ischial tuberosity', 'ụ ngồi', [HA, X]),
        'i': ('the medial condyle of the tibia', 'lồi cầu trong xương chày', [HA]),
        'a': ('flexes the knee, extends the thigh at the hip and rotates medially', 'gấp cẳng chân tại khớp gối, duỗi đùi tại khớp hông và xoay trong', [HA, X]),
        'n': ('tibial part of the sciatic nerve', 'phần chày của thần kinh ngồi', [HA, W]),
        'b': ('deep femoral (perforating) and gluteal arteries', 'động mạch đùi sâu (các nhánh xuyên) và động mạch mông', [HA, W])},
    # anterior leg
    'tibialis_anterior': {
        'o': ('the lateral surface of the tibia (and the interosseous membrane)', 'mặt ngoài xương chày (và màng gian cốt)', [AL, X]),
        'i': ('the medial cuneiform and the base of the first metatarsal', 'xương chêm trong và nền xương đốt bàn chân I', [AL]),
        'a': ('dorsiflexes and inverts the foot', 'gấp mu chân và nghiêng bàn chân vào trong', [AL, X]),
        'n': ('deep fibular nerve', 'thần kinh mác sâu', [AL, W]),
        'b': ('anterior tibial artery', 'động mạch chày trước', [AL, W])},
    'extensor_digitorum_longus': {
        'o': ('the lateral condyle of the tibia and the upper fibula', 'lồi cầu ngoài xương chày và phần trên xương mác', [AL, X]),
        'i': ('the lateral four toes (four tendons)', 'bốn ngón chân ngoài (bốn gân)', [AL]),
        'a': ('extends the lateral four toes and dorsiflexes the foot', 'duỗi bốn ngón chân ngoài và gấp mu chân', [AL, X]),
        'n': ('deep fibular nerve', 'thần kinh mác sâu', [AL, W]),
        'b': ('anterior tibial artery', 'động mạch chày trước', [AL, W])},
    'extensor_hallucis_longus': {
        'o': ('the middle of the medial (anterior) surface of the fibula and the interosseous membrane', 'đoạn giữa mặt trong (mặt trước) xương mác và màng gian cốt', [AL, X]),
        'i': ('the base of the distal phalanx of the big toe', 'nền đốt xa ngón chân cái', [AL]),
        'a': ('extends the big toe and dorsiflexes the foot', 'duỗi ngón chân cái và gấp mu chân', [AL, X]),
        'n': ('deep fibular nerve', 'thần kinh mác sâu', [AL, W]),
        'b': ('anterior tibial artery', 'động mạch chày trước', [AL, W])},
    'fibularis_tertius': {
        'o': ('the lower medial surface of the fibula, with extensor digitorum longus', 'phần dưới mặt trong xương mác, cùng cơ duỗi các ngón chân dài', [AL]),
        'i': ('the fifth metatarsal', 'xương đốt bàn chân V', [AL]),
        'a': ('dorsiflexes and everts the foot', 'gấp mu chân và nghiêng bàn chân ra ngoài', [AL, W]),
        'n': ('deep fibular nerve', 'thần kinh mác sâu', [AL, W]),
        'b': ('anterior tibial artery', 'động mạch chày trước', [AL, W])},
    # lateral leg
    'fibularis_longus': {
        'o': ('the head and upper lateral surface of the fibula', 'chỏm và phần trên mặt ngoài xương mác', [LL, X]),
        'i': ('the medial cuneiform and the base of the first metatarsal, after crossing the sole of the foot', 'xương chêm trong và nền xương đốt bàn chân I, sau khi chạy qua gan chân', [LL]),
        'a': ('everts and plantarflexes the foot and supports its arches', 'nghiêng bàn chân ra ngoài, gấp gan chân và đỡ các vòm gan chân', [LL, X]),
        'n': ('superficial fibular nerve', 'thần kinh mác nông', [LL, W]),
        'b': ('fibular artery', 'động mạch mác', [W, 'ttuhsc-leg-foot', 'kh-peroneal-muscles'])},
    'fibularis_brevis': {
        'o': ('the lower lateral surface of the fibula', 'phần dưới mặt ngoài xương mác', [LL, X]),
        'i': ('the tuberosity of the fifth metatarsal', 'lồi củ xương đốt bàn chân V', [LL]),
        'a': ('everts the foot', 'nghiêng bàn chân ra ngoài', [LL, X]),
        'n': ('superficial fibular nerve', 'thần kinh mác nông', [LL, W]),
        'b': ('fibular artery', 'động mạch mác', [W, 'ttuhsc-leg-foot', 'kh-peroneal-muscles'])},
    # posterior leg
    'gastrocnemius': {
        'o': ('the medial head from the medial condyle, the lateral head from the lateral condyle of the femur', 'đầu trong ở lồi cầu trong, đầu ngoài ở lồi cầu ngoài xương đùi', [PL, X, W]),
        'i': ('the calcaneal tuberosity through the calcaneal tendon', 'ụ gót qua gân gót', [PL, W]),
        'a': ('plantarflexes the foot and flexes the knee', 'gấp gan chân và gấp cẳng chân tại khớp gối', [PL, X]),
        'n': ('tibial nerve', 'thần kinh chày', [PL, W]),
        'b': ('sural arteries, branches of the popliteal artery', 'các động mạch bụng chân, nhánh của động mạch khoeo', [W, 'kh-gastrocnemius-muscle'])},
    'soleus': {
        'o': ('the soleal line of the tibia and the upper fibula', 'đường cơ dép xương chày và phần trên xương mác', [PL, X]),
        'i': ('the calcaneal tuberosity through the calcaneal tendon', 'ụ gót qua gân gót', [PL]),
        'a': ('plantarflexes the foot', 'gấp gan chân', [PL, X]),
        'n': ('tibial nerve', 'thần kinh chày', [PL, W]),
        'b': ('branches of the popliteal artery (sural arteries) and of the posterior tibial artery', 'các nhánh của động mạch khoeo (động mạch cơ bụng chân) và của động mạch chày sau', [W, 'kh-soleus-muscle', PL])},
    'plantaris': {
        'o': ('the lateral supracondylar line of the femur', 'đường trên lồi cầu ngoài xương đùi', [PL, X, W]),
        'i': ('the calcaneus, joining the calcaneal tendon', 'xương gót, nhập vào gân gót', [PL, W]),
        'a': ('helps plantarflex the foot and flex the knee', 'góp phần gấp gan chân và gấp cẳng chân', [PL, X]),
        'n': ('tibial nerve', 'thần kinh chày', [PL, W]),
        'b': ('sural arteries, branches of the popliteal artery', 'các động mạch bụng chân, nhánh của động mạch khoeo', [W, 'kh-plantaris-muscle'])},
    'popliteus': {
        'o': ('the lateral condyle of the femur and the lateral meniscus', 'lồi cầu ngoài xương đùi và sụn chêm ngoài', [PL, X, W]),
        'i': ('the posterior surface of the upper tibia, above the soleal line', 'mặt sau phần trên xương chày, trên đường cơ dép', [PL, W]),
        'a': ('unlocks the knee by rotating the femur laterally on the tibia, and helps flex the knee', 'mở khóa khớp gối bằng cách xoay ngoài xương đùi trên xương chày, và góp phần gấp gối', [PL, X, W]),
        'n': ('tibial nerve', 'thần kinh chày', [PL, W]),
        'b': ('branches of the popliteal artery', 'các nhánh của động mạch khoeo', [W, 'kh-popliteus-muscle'])},
    'tibialis_posterior': {
        'o': ('the posterior surfaces of the tibia and fibula and the interosseous membrane', 'mặt sau xương chày, xương mác và màng gian cốt', [PL, X]),
        'i': ('the plantar surfaces of the medial tarsal bones (navicular tuberosity, cuneiforms)', 'mặt gan chân của các xương cổ chân phía trong (lồi củ xương ghe, các xương chêm)', [PL]),
        'a': ('inverts and plantarflexes the foot', 'nghiêng bàn chân vào trong và gấp gan chân', [PL, X]),
        'n': ('tibial nerve', 'thần kinh chày', [PL, W]),
        'b': ('posterior tibial artery', 'động mạch chày sau', [PL, W])},
    'flexor_digitorum_longus': {
        'o': ('the posterior surface of the tibia', 'mặt sau xương chày', [PL, X]),
        'i': ('the distal phalanges of the lateral four toes', 'các đốt xa bốn ngón chân ngoài', [PL]),
        'a': ('flexes the lateral four toes and helps plantarflex the foot', 'gấp bốn ngón chân ngoài và góp phần gấp gan chân', [PL, X]),
        'n': ('tibial nerve', 'thần kinh chày', [PL, W]),
        'b': ('posterior tibial artery', 'động mạch chày sau', [PL, W])},
    'flexor_hallucis_longus': {
        'o': ('the posterior surface of the fibula and the interosseous membrane', 'mặt sau xương mác và màng gian cốt', [PL, X]),
        'i': ('the base of the distal phalanx of the big toe', 'nền đốt xa ngón chân cái', [PL]),
        'a': ('flexes the great toe', 'gấp ngón chân cái', [PL, X]),
        'n': ('tibial nerve', 'thần kinh chày', [PL, W]),
        'b': ('fibular artery', 'động mạch mác', [W, 'kh-flexor-hallucis-longus-muscle'])},
    # foot, dorsum
    'extensor_digitorum_brevis': {
        'o': ('the calcaneus and the inferior extensor retinaculum', 'xương gót và mạc giữ gân duỗi dưới', [FT, X, W]),
        'i': ('the long extensor tendons of toes 2–4', 'các gân duỗi dài của ngón chân II–IV', [FT, W]),
        'a': ('extends toes 2–4', 'duỗi các ngón chân II–IV', [FT, X]),
        'n': ('deep fibular nerve', 'thần kinh mác sâu', [FT, W]),
        'b': ('dorsalis pedis artery', 'động mạch mu chân', ['sp-foot-muscles', 'ttuhsc-leg-foot'])},
    'extensor_hallucis_brevis': {
        'o': ('the calcaneus', 'xương gót', [FT, W]),
        'i': ('the base of the proximal phalanx of the big toe', 'nền đốt gần ngón chân cái', [FT, W]),
        'a': ('extends the great toe', 'duỗi ngón chân cái', [FT, W]),
        'n': ('deep fibular nerve', 'thần kinh mác sâu', [FT, W]),
        'b': ('dorsalis pedis artery', 'động mạch mu chân', ['sp-foot-muscles', 'ttuhsc-leg-foot'])},
    # foot, sole layer 1
    'abductor_hallucis': {
        'o': ('the medial process of the calcaneal tuberosity, the flexor retinaculum and the plantar aponeurosis', 'mỏm trong ụ gót, mạc giữ gân gấp và cân gan chân', [FT, X, W]),
        'i': ('the medial side of the base of the proximal phalanx of the big toe', 'mặt trong nền đốt gần ngón chân cái', [FT, W]),
        'a': ('abducts and flexes the big toe', 'dạng và gấp ngón chân cái', [FT, X]),
        'n': ('medial plantar nerve', 'thần kinh gan chân trong', [FT, W]),
        'b': ('medial plantar artery', 'động mạch gan chân trong', ['sp-foot-muscles', 'ttuhsc-leg-foot'])},
    'flexor_digitorum_brevis': {
        'o': ('the medial process of the calcaneal tuberosity and the plantar aponeurosis', 'mỏm trong ụ gót và cân gan chân', [FT, X, W]),
        'i': ('the middle phalanges of the lateral four toes', 'các đốt giữa bốn ngón chân ngoài', [FT, W]),
        'a': ('flexes the lateral four toes', 'gấp bốn ngón chân ngoài', [FT, X]),
        'n': ('medial plantar nerve', 'thần kinh gan chân trong', [FT, W]),
        'b': ('medial plantar artery', 'động mạch gan chân trong', ['sp-foot-muscles', 'ttuhsc-leg-foot'])},
    'abductor_digiti_minimi': {
        'o': ('the calcaneal tuberosity and the plantar aponeurosis', 'ụ gót và cân gan chân', [FT, X, W]),
        'i': ('the lateral side of the base of the proximal phalanx of the little toe', 'mặt ngoài nền đốt gần ngón chân út', [FT, W]),
        'a': ('abducts and flexes the little toe', 'dạng và gấp ngón chân út', [FT, X]),
        'n': ('lateral plantar nerve', 'thần kinh gan chân ngoài', [FT, W]),
        'b': ('lateral plantar artery', 'động mạch gan chân ngoài', ['sp-foot-muscles', W])},
    # layer 2
    'quadratus_plantae': {
        'o': ('the medial and lateral sides of the plantar surface of the calcaneus', 'phía trong và phía ngoài mặt dưới xương gót', [FT, X, W]),
        'i': ('the tendons of flexor digitorum longus', 'các gân cơ gấp các ngón chân dài', [FT, W]),
        'a': ('helps flexor digitorum longus flex the lateral four toes', 'giúp cơ gấp các ngón chân dài gấp bốn ngón chân ngoài', [FT, X]),
        'n': ('lateral plantar nerve', 'thần kinh gan chân ngoài', [FT, W]),
        'b': ('lateral plantar artery', 'động mạch gan chân ngoài', ['sp-foot-muscles', 'ttuhsc-leg-foot'])},
    'lumbricals': {
        'o': ('the tendons of flexor digitorum longus', 'các gân cơ gấp các ngón chân dài', [FT, X, W]),
        'i': ('the extensor expansions of the lateral four toes', 'các trẽ gân duỗi của bốn ngón chân ngoài', [FT, W]),
        'a': ('flex the toes at the metatarsophalangeal joints and extend them at the interphalangeal joints', 'gấp các ngón chân ở khớp bàn – đốt và duỗi ở các khớp gian đốt', [FT, X]),
        'n': ('the medial plantar nerve to the first; the lateral plantar nerve to the lateral three', 'thần kinh gan chân trong cho cơ thứ nhất; thần kinh gan chân ngoài cho ba cơ ngoài', [FT, W]),
        'b': ('branches of the plantar arteries', 'các nhánh của động mạch gan chân', ['sp-foot-muscles', W])},
    # layer 3
    'flexor_hallucis_brevis': {
        # (the book, p. 131: the three cuneiforms and the ligament, no cuboid)
        'o': ('the plantar surfaces of the three cuneiforms (medial, intermediate, lateral) and the plantar calcaneocuboid ligament',
              'mặt gan chân của ba xương chêm (trong, giữa, ngoài) và dây chằng gót hộp gan chân', [VTT, 'wp-flexor-hallucis-brevis']),
        'i': ('both sides of the base of the proximal phalanx of the big toe, through tendons holding the sesamoids', 'hai bên nền đốt gần ngón chân cái, qua các gân chứa xương vừng', [FT, W]),
        'a': ('flexes the great toe', 'gấp ngón chân cái', [FT, X]),
        'n': ('medial plantar nerve', 'thần kinh gan chân trong', [FT, W]),
        'b': ('medial plantar artery', 'động mạch gan chân trong', ['sp-foot-muscles', 'ttuhsc-leg-foot'])},
    'adductor_hallucis': {
        # (the book, p. 131, and Y Hà Nội)
        'o': ('the oblique head arises from the cuboid, the lateral cuneiform and the bases of metatarsals 2 and 3; the transverse head from the metatarsophalangeal joints of toes 3 to 5',
              'đầu chéo ở xương hộp, xương chêm ngoài và nền xương đốt bàn chân II, III; đầu ngang ở các khớp đốt bàn chân – đốt ngón chân III đến V', [VTT, YHN]),
        'i': ('the lateral side of the base of the proximal phalanx of the big toe', 'mặt ngoài nền đốt gần ngón chân cái', [FT, W]),
        'a': ('adducts the big toe and supports the transverse arch', 'khép ngón chân cái và đỡ vòm ngang gan chân', [FT, X]),
        'n': ('deep branch of the lateral plantar nerve', 'nhánh sâu thần kinh gan chân ngoài', [FT, W]),
        'b': ('the plantar arch and its first plantar metatarsal branch', 'cung động mạch gan chân và nhánh gan đốt bàn chân thứ nhất', ['sp-foot-muscles', 'ttuhsc-leg-foot'])},
    'flexor_digiti_minimi_brevis': {
        # (the book, p. 132, and Y Hà Nội)
        'o': ('the tuberosity of the cuboid and the base of the fifth metatarsal', 'lồi củ xương hộp và nền xương đốt bàn chân V', [VTT, YHN]),
        'i': ('the base of the proximal phalanx of the little toe', 'nền đốt gần ngón chân út', [FT, W]),
        'a': ('flexes the little toe', 'gấp ngón chân út', [FT, X]),
        'n': ('superficial branch of the lateral plantar nerve', 'nhánh nông thần kinh gan chân ngoài', [FT, W]),
        'b': ('lateral plantar artery', 'động mạch gan chân ngoài', ['sp-foot-muscles', 'rp-fdmb-foot', 'kh-fdmb-foot'])},
    # layer 4
    'plantar_interossei': {
        'o': ('the medial sides of metatarsals 3–5', 'mặt trong xương đốt bàn chân III–V', [FT, X]),
        'i': ('the medial sides of the proximal phalanges of toes 3–5', 'mặt trong đốt gần ngón chân III–V', [FT, W]),
        'a': ('adduct toes 3–5 and flex them at the metatarsophalangeal joints', 'khép các ngón chân III–V và gấp ở khớp bàn – đốt', [FT, W, X]),
        'n': ('lateral plantar nerve', 'thần kinh gan chân ngoài', [FT, W]),
        'b': ('plantar metatarsal arteries', 'các động mạch gan đốt bàn chân', ['sp-foot-muscles', 'ttuhsc-leg-foot'])},
    'dorsal_interossei': {
        'o': ('the facing sides of adjacent metatarsals (each from two)', 'hai mặt đối diện nhau của hai xương đốt bàn chân kề nhau (mỗi cơ có nguyên ủy ở hai xương)', [FT, X, W]),
        'i': ('the proximal phalanges of toes 2–4', 'đốt gần các ngón chân II–IV', [FT, W]),
        'a': ('abduct toes 2–4 and flex them at the metatarsophalangeal joints', 'dạng các ngón chân II–IV và gấp ở khớp bàn – đốt', [FT, X]),
        'n': ('lateral plantar nerve', 'thần kinh gan chân ngoài', [FT, W]),
        'b': ('dorsal metatarsal arteries', 'các động mạch mu đốt bàn chân', ['ttuhsc-leg-foot', 'kh-dorsal-interossei-foot'])},
    # tendon and fascia: attachments and function only (no nerve or vessels of their own)
    'iliotibial_tract': {
        'o': ('the iliac crest, with fibres from tensor fasciae latae and gluteus maximus', 'mào chậu, nhận thớ của cơ căng mạc đùi và cơ mông lớn', ['tma-fascia-lata', X]),
        'i': ('the lateral condyle of the tibia', 'lồi cầu ngoài xương chày', ['tma-fascia-lata', GL]),
        'a': ('stabilises the hip and the lateral side of the knee', 'giữ vững khớp hông và mặt ngoài khớp gối', ['tma-fascia-lata', X])},
    'calcaneal_tendon': {
        'o': ('the united tendons of gastrocnemius and soleus', 'gân chung của cơ bụng chân và cơ dép', [PL, X]),
        'i': ('the calcaneal tuberosity', 'ụ gót', [PL, W]),
        'a': ('transmits the pull of the calf muscles to the heel, producing plantarflexion of the foot', 'truyền lực kéo của các cơ cẳng chân sau tới gót, làm gấp gan chân', [PL, X])},
}

# shared group statements where a single muscle's line above is shorter (gluteus medius/minimus: action, nerve, vessels)
for k in ('gluteus_medius', 'gluteus_minimus'):
    INFO[k].update({
        'a': ('abducts the thigh and rotates it medially', 'dạng đùi và xoay trong đùi', [GL, W]),
        'n': ('superior gluteal nerve', 'thần kinh mông trên', [GL, W]),
        'b': SUP_GLUT + ([GL, W],)})

TENDONS = {'iliotibial_tract', 'calcaneal_tendon'}

# ---- memory tips (person, 2026-12-18): only tips two sources share. Name meanings (VI view too: explaining a Latin
# name is allowed there) and circulating English mnemonics (English view only, like the bones' VAN tip).
SOURCES.update({
    'anatomyatlases-muscle-terminology': ('Muscular system terminology (Anatomy Atlases, Bergman et al.)', 'anatomyatlases', 'https://anatomyatlases.org/AnatomicVariants/MuscularSystem/Terminology.shtml', None),
    'meals-muscle-monikers-2': ('Muscle monikers, part II (Roy A. Meals, blog)', 'goodreads', 'https://www.goodreads.com/author_blog_posts/23775560-muscle-monikers-part-ii', None),
    'rp-pes-anserinus-mnemonic': ('Tendons of pes anserinus (mnemonic) (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/12728', None),
    'epomedicine-pes-anserinus': ('Pes anserinus mnemonic (Epomedicine)', 'epomedicine', 'https://epomedicine.com/medical-students/pes-anserinus-mnemonic', None),
    'rp-posterior-ankle-tendons-mnemonic': ('Posterior ankle tendons (mnemonic) (Radiopaedia)', 'radiopaedia', 'https://www.radiopaedia.org/articles/posterior-ankle-tendons-mnemonic?lang=us', None),
})
NAME_SRC = ['anatomyatlases-muscle-terminology', 'meals-muscle-monikers-2']

# muscle -> list of (kind, origin type, {vi, en} text, {vi, en} why, sources, langs)
def _name(vi, en, why_vi, why_en, src=NAME_SRC):
    return ('name', 'name-meaning', {'vi': vi, 'en': en}, {'vi': why_vi, 'en': why_en}, src, ['vi', 'en'])


TIPS = {
    'sartorius': [_name('Tên “sartorius” bắt nguồn từ tiếng Latin sartor, có nghĩa là thợ may; tên tiếng Việt “cơ may” dịch đúng nghĩa đó.',
                        'The name sartorius comes from the Latin sartor, a tailor.',
                        'Cơ gấp, dạng và xoay ngoài đùi, gấp gối: đúng tư thế ngồi xếp bằng của người thợ may ngày xưa.',
                        'It flexes, abducts and laterally rotates the hip and flexes the knee: the cross-legged pose of an old-time tailor.')],
    'gracilis': [_name('Tên “gracilis” trong tiếng Latin nghĩa là mảnh, thon; tên tiếng Việt “cơ thon” dịch đúng nghĩa đó.',
                       'Gracilis is Latin for slender.',
                       'Đây là cơ dài và mảnh nhất ở mặt trong đùi.', 'It is the long, slender muscle on the medial side of the thigh.')],
    'piriformis': [_name('Tên “piriformis” nghĩa là hình quả lê; tên tiếng Việt “cơ hình lê” dịch đúng nghĩa đó.',
                         'Piriformis means pear-shaped.',
                         'Cơ rộng ở xương cùng rồi thon dần tới mấu chuyển lớn, như một quả lê.',
                         'It is broad at the sacrum and narrows to the greater trochanter, like a pear.')],
    'gastrocnemius': [_name('Tên “gastrocnemius” nghĩa là “bụng của cẳng chân”; tên tiếng Việt “cơ bụng chân” giữ đúng ý đó.',
                            'Gastrocnemius means the belly of the leg.',
                            'Hai đầu cơ tạo thành phần phình to nhất ở bắp chân.', 'Its two heads form the bulge of the calf.')],
    'soleus': [_name('Tên “soleus” bắt nguồn từ tiếng Latin solea, có nghĩa là chiếc dép; tên tiếng Việt “cơ dép” dịch đúng nghĩa đó.',
                     'Soleus comes from the Latin solea, a sandal.',
                     'Cơ dẹt và rộng, nằm dưới cơ bụng chân, như một chiếc đế dép.', 'It is a flat, broad muscle deep to gastrocnemius, like the sole of a sandal.')],
    'lumbricals': [_name('Tên “lumbricals” bắt nguồn từ tiếng Latin lumbricus, có nghĩa là con giun đất; tên tiếng Việt “các cơ giun” dịch đúng nghĩa đó.',
                         'Lumbricals comes from the Latin lumbricus, an earthworm.',
                         'Bốn cơ nhỏ, dài và mảnh, bám vào các gân cơ gấp các ngón chân dài, trông như những con giun.',
                         'The four small, thin muscles on the long flexor tendons look like worms.')],
    'superior_gemellus': [_name('Tên “gemellus” nghĩa là sinh đôi; tên tiếng Việt “cơ sinh đôi” dịch đúng nghĩa đó.',
                                'Gemellus means twin.',
                                'Cơ sinh đôi trên và dưới là một cặp cơ nhỏ giống nhau, kẹp gân cơ bịt trong ở giữa.',
                                'The superior and inferior gemelli are a matched pair of small muscles on either side of the tendon of obturator internus.',
                                ['wp-gemelli', 'meals-muscle-monikers-2'])],
    'quadratus_femoris': [_name('Tên “quadratus” nghĩa là vuông; tên tiếng Việt “cơ vuông đùi” dịch đúng nghĩa đó.',
                                'Quadratus means square.', 'Cơ có hình gần vuông, đi ngang từ ụ ngồi tới xương đùi.',
                                'It is a roughly square muscle running across from the ischial tuberosity to the femur.')],
    'quadratus_plantae': [_name('Tên “quadratus” nghĩa là vuông; tên tiếng Việt “cơ vuông gan chân” dịch đúng nghĩa đó.',
                                'Quadratus means square.', 'Cơ có hình gần vuông ở gan chân.', 'It is a roughly square muscle in the sole.')],
}
TIPS['inferior_gemellus'] = [TIPS['superior_gemellus'][0]]

# circulating English mnemonics (shown in the English view only)
_SGT = ('rule', 'circulating-en',
        {'vi': 'Câu tiếng Anh “Say Grace before Tea”: S, G, T là cơ may (sartorius), cơ thon (gracilis), cơ bán gân (semitendinosus), ba gân tạo nên chân ngỗng ở mặt trong xương chày, từ trước ra sau.',
         'en': '“Say Grace before Tea”: sartorius, gracilis, semitendinosus, the three tendons of the pes anserinus on the medial surface of the tibia, from front to back.'},
        {'vi': 'Ba chữ cái giữ đúng thứ tự từ trước ra sau.', 'en': 'The three letters keep the front-to-back order.'},
        ['rp-pes-anserinus-mnemonic', 'epomedicine-pes-anserinus'], ['en'])
_TDH = ('rule', 'circulating-en',
        {'vi': 'Câu tiếng Anh “Tom, Dick And Very Nervous Harry”: các thành phần đi sau mắt cá trong, từ trước ra sau.',
         'en': '“Tom, Dick And Very Nervous Harry”: behind the medial malleolus, from front to back: tibialis posterior, flexor digitorum longus, posterior tibial artery, vein and tibial nerve, flexor hallucis longus.'},
        {'vi': 'Thứ tự các chữ cái giữ đúng thứ tự các thành phần.', 'en': 'The initials keep the structures in order.'},
        ['rp-posterior-ankle-tendons-mnemonic', 'wsu-posterior-leg'], ['en'])
for m in ('sartorius', 'gracilis', 'semitendinosus'):
    TIPS.setdefault(m, []).append(_SGT)
for m in ('tibialis_posterior', 'flexor_digitorum_longus', 'flexor_hallucis_longus'):
    TIPS.setdefault(m, []).append(_TDH)

# where no tip two sources share was found: the sources looked at
TIPS_SEARCHED = ['anatomyatlases-muscle-terminology', 'meals-muscle-monikers-2', 'openstax-ap2e-lower-limb-muscles',
                 'rp-pes-anserinus-mnemonic', 'epomedicine-pes-anserinus', 'rp-posterior-ankle-tendons-mnemonic']

# ---- the muscles no free model has (tools/muscles/own_pieces.py; their content: own_pieces_content.py)
SOURCES.update({
    'kh-psoas-minor-muscle': ('Psoas minor muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/psoas-minor-muscle', None),
    'wp-psoas-minor': ('Psoas minor muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Psoas_minor_muscle', 'CC BY-SA 4.0'),
    'elsevier-psoas-minor': ('Psoas minor (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-lower-limb/psoas-minor/21724', None),
    'rp-psoas-minor': ('Psoas minor muscle (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/psoas-minor?lang=us', None),
    'folia-2024-psoas-minor': ('Psoas minor in 30 cadavers (Folia Morphologica, 2024)', 'folia-morphologica', 'https://journals.viamedica.pl/folia_morphologica/article/view/99128', None),
    'pmc-5991928': ('Psoas minor muscle: a cadaveric morphometric study (PMC5991928)', 'pmc', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC5991928/', None),
    'dictionary-psoas': ('psoas (Dictionary.com)', 'dictionary', 'https://www.dictionary.com/browse/psoas', None),
    'wp-articularis-genus': ('Articularis genus muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Articularis_genus_muscle', 'CC BY-SA 4.0'),
    'elsevier-articularis-genus': ('Articularis genus muscle (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-lower-limb/articularis-genus-muscle/17517', None),
    'rp-articularis-genu': ('Articularis genu muscle (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/articularis-genu-muscle?lang=us', None),
    'pmc-6133144': ('Articularis genus, vastus intermedius and vastus medialis: a cadaver study (Grob et al. 2018, PMC6133144)', 'pmc', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC6133144/', None),
    'pubmed-22218383': ('Articularis genus: an anatomic and MRI study in cadavers (Woodley et al. 2012)', 'pubmed', 'https://pubmed.ncbi.nlm.nih.gov/22218383', None),
    'dictionary-articulary': ('articular (Dictionary.com)', 'dictionary', 'https://www.dictionary.com/browse/articulary', None),
    'dictionary-genu': ('genu (Dictionary.com)', 'dictionary', 'https://www.dictionary.com/browse/genu', None),
    'wiktionary-genu': ('genu (Wiktionary)', 'wiktionary', 'https://en.wiktionary.org/wiki/genu', 'CC BY-SA 4.0'),
    'tma-posterior-abdominal-wall': None,
})
INFO['psoas_minor'] = {
    'o': ('the bodies of T12 and L1 and the intervertebral disc between them', 'thân đốt sống ngực XII, thân đốt sống thắt lưng I và đĩa gian đốt sống ở giữa',
          ['kh-psoas-minor-muscle', 'elsevier-psoas-minor', 'wp-psoas-minor', 'folia-2024-psoas-minor']),
    'i': ('the pecten pubis and the iliopubic eminence of the hip bone', 'đường lược xương mu và gò chậu mu của xương chậu',
          ['kh-psoas-minor-muscle', 'elsevier-psoas-minor', 'wp-psoas-minor', 'folia-2024-psoas-minor']),
    'a': ('helps bend the trunk forward, weakly', 'góp phần gấp thân ra trước nhưng lực yếu', ['kh-psoas-minor-muscle', 'wp-psoas-minor', W]),
    'n': ('anterior ramus of the first lumbar nerve (L1)', 'nhánh trước thần kinh thắt lưng I (L1)', ['kh-psoas-minor-muscle', 'elsevier-psoas-minor', 'tma-posterior-abdominal-wall']),
    'b': ('mainly the lumbar arteries', 'chủ yếu là các động mạch thắt lưng', ['kh-psoas-minor-muscle', 'elsevier-psoas-minor', 'rp-psoas-minor'])}
INFO['articularis_genus'] = {
    'o': ('the anterior surface of the lower part of the femoral shaft, deep to vastus intermedius', 'mặt trước phần dưới thân xương đùi, nằm dưới cơ rộng giữa',
          ['elsevier-articularis-genus', 'wp-articularis-genus', 'rp-articularis-genu', 'pmc-6133144']),
    'i': ('the capsule of the knee joint at the suprapatellar bursa, above the patella', 'bao khớp gối, tại túi hoạt dịch trên xương bánh chè',
          ['pmc-6133144', 'elsevier-articularis-genus', 'rp-articularis-genu']),
    'a': ('pulls the suprapatellar bursa upwards when the knee extends', 'kéo túi hoạt dịch trên xương bánh chè lên trên khi duỗi gối',
          ['elsevier-articularis-genus', 'wp-articularis-genus', W]),
    'n': ('femoral nerve', 'thần kinh đùi', ['elsevier-articularis-genus', 'wp-articularis-genus', 'pmc-6133144']),
    'b': ('branches of the femoral artery', 'các nhánh của động mạch đùi', ['elsevier-articularis-genus', 'wp-articularis-genus', W])}
TIPS['psoas_minor'] = [_name('Tên “psoas” bắt nguồn từ tiếng Hy Lạp psoa, có nghĩa là cơ vùng thắt lưng, còn “minor” có nghĩa là bé hơn; tên tiếng Việt “cơ thắt lưng bé” dịch đúng nghĩa đó.',
                             'Psoas comes from the Greek psoa, a muscle of the loins; minor means the smaller one.',
                             'Cơ nhỏ và mảnh, nằm trước cơ thắt lưng lớn.', 'It is a small, slender muscle in front of psoas major.',
                             ['dictionary-psoas', 'wp-psoas-minor'])]
TIPS['articularis_genus'] = [_name('Tên “articularis genus” trong tiếng Latin nghĩa là “thuộc khớp gối”; tên tiếng Việt “cơ khớp gối” dịch đúng nghĩa đó.',
                                   'Articularis genus is Latin for “of the knee joint”.',
                                   'Cơ bám vào bao khớp gối và kéo bao lên khi duỗi gối.', 'It is attached to the capsule of the knee joint and pulls the capsule upwards as the knee extends.',
                                   ['dictionary-articulary', 'dictionary-genu', 'wiktionary-genu'])]

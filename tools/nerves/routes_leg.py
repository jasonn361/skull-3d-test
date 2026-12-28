"""Where the leg's nerves run, for tools/vessels/planes.py: the stretches Z-Anatomy has in another layer than the books.
The tables are those of tools/vessels/routes_leg.py, where every one of them is explained: ROUTES (way points of a
stretch, metres, app axes), THROUGH (muscles a nerve may run inside), ORDER (what it runs over and under), BESIDE and
ROWS (relations the check measures), EXCEPT (what the check accepts, with the reason).

The relations: VTT pages 360 to 364 (13.2.11 "Thần kinh chi dưới"); Y Hà Nội, "Thần kinh chi dưới" (testyhoc.vn); where
those two are silent, the nerve's own sources in data_leg.py. The way points were read off cross sections of this model
with its bones, muscles, ligaments and leg vessels."""

ROUTES = {
    # ---------------------------------------------------------------- lumbar plexus
    # Each lumbar nerve leaves the spine below its own vertebra. Z-Anatomy takes the femoral and the obturator nerve and the
    # lateral cutaneous nerve of the thigh from one level too high (L1 to L3). Both books: iliohypogastric and ilio-inguinal
    # nerve L1, with a branch of T12; genitofemoral L1 and L2; femoral and obturator nerve L2 to L4; lateral cutaneous nerve of
    # the thigh L2 and L3. The plexus lies inside psoas major, "giữa các phần bám vào mỏm ngang và vào thân đốt sống của cơ
    # thắt lưng lớn" (Y Hà Nội)
    # T12's branch comes down to L1 in front of the first transverse process; the nerve leaves psoas at its lateral border and
    # runs "trước cơ vuông thắt lưng, sau đó xuyên qua cơ ngang bụng rồi đi giữa cơ này và cơ chéo bụng trong"
    # (from the front of quadratus lumborum it leaves the belly between that muscle and the free edge of the diaphragm over it, under
    # the subcostal nerve, and then goes through transversus abdominis)
    'Iliohypogastric nerve.r#0': {'way': [
        'start', (-.0140, 1.1320, -.0380), (-.0230, 1.1230, -.0320), (-.0290, 1.1130, -.0295), (-.0325, 1.1030, -.0295), (-.0375, 1.0990, -.0300),
        (-.0460, 1.0945, -.0350), (-.0570, 1.0875, -.0418), (-.0626, 1.0806, -.0450), (-.0660, 1.0740, -.0467), (-.0702, 1.0680, -.0463),
        (-.0755, 1.0628, -.0442), (-.0795, 1.0550, -.0430)]},
    'Iliohypogastric nerve.r#1': {'on': {'end': (-.0325, 1.1030, -.0295)}, 'way': ['start', (-.0120, 1.1010, -.0290), (-.0210, 1.1020, -.0285), (-.0325, 1.1030, -.0295), 'end']},
    # just below it; "lúc đầu ở trước cơ vuông thắt lưng và cơ chậu rồi xuyên qua cơ ngang bụng ở gần đầu trước mào chậu. Tiếp đó
    # nó xuyên qua cơ chéo bụng trong ..., rồi đi qua ống bẹn tới lỗ bẹn nông": between internal and external oblique, above the
    # inguinal ligament, in front of the spermatic cord. Z-Anatomy runs it under the ligament with the femoral vessels
    'Ilio-inguinal nerve.r#0': {'on': {'start': (-.0325, 1.1030, -.0295)}, 'way': [
        'start', (-.0325, 1.1030, -.0295), (-.0380, 1.0930, -.0310), (-.0450, 1.0860, -.0360), (-.0580, 1.0750, -.0420), (-.0680, 1.0600, -.0415), (-.0760, 1.0450, -.0380),
        (-.0880, 1.0280, -.0270), (-.1010, 1.0120, -.0080), (-.1105, .9950, .0130), (-.1160, .9800, .0360), (-.1170, .9650, .0490), (-.1145, .9520, .0565),
        (-.1080, .9400, .0603), (-.0980, .9260, .0600), (-.0900, .9165, .0595), (-.0820, .9070, .0590), (-.0740, .8975, .0570), (-.0660, .8890, .0550), (-.0600, .8840, .0550),
        (-.0540, .8795, .0555), (-.0480, .8755, .0545), (-.0420, .8690, .0570), (-.0360, .8620, .0597), (-.0300, .8550, .0612), (-.0235, .8430, .0628),
        (-.0245, .8300, .0620), (-.0310, .8130, .0580), 'end']},
    # "thoát ra ở mặt trước cơ thắt lưng lớn. Nó đi xuống trên mặt trước cơ này"; the genital branch "đi vào ống bẹn qua lỗ bẹn
    # sâu", in the cord; the femoral branch "đi dưới dây chằng bẹn vào bao đùi và nằm ngoài động mạch đùi. Nó xuyên qua bao
    # đùi và mạc đùi" to the skin. Z-Anatomy runs both up to 14 mm in front of the muscle and medial to the artery
    'Genitofemoral nerve.r#0': {'on': {'start': ('Iliohypogastric nerve.r#1', (-.0210, 1.1020, -.0285))}, 'way': [
        'start', (-.0210, 1.1020, -.0285), (-.0290, 1.0900, -.0250), (-.0355, 1.0750, -.0215), (-.0400, 1.0590, -.0130), (-.0415, 1.0400, .0030), (-.0415, 1.0270, .0125), (-.0420, 1.0150, .0155), 'end']},
    # its second root, from L2 (it begins where the first line of the femoral nerve does)
    'Genitofemoral nerve.r#1': {'on': {'start': ('Femoral nerve.r#0', (-.0140, 1.0680, -.0240)), 'end': ('Genitofemoral nerve.r#0', (-.0395, 1.0590, -.0120))}, 'way': [
        'start', (-.0140, 1.0680, -.0240), (-.0240, 1.0665, -.0232), (-.0330, 1.0632, -.0190), (-.0395, 1.0590, -.0120), 'end']},
    'Femoral branch of genitofemoral nerve.r#0': {'on': {'start': (-.0420, 1.0150, .0155)}, 'way': [
        'start', (-.0420, 1.0150, .0155), (-.0445, .9950, .0178), (-.0470, .9800, .0186), (-.0505, .9650, .0190), (-.0545, .9500, .0192), (-.0585, .9350, .0222), (-.0600, .9200, .0290),
        (-.0598, .9000, .0375), (-.0588, .8850, .0405), (-.0582, .8750, .0440), (-.0590, .8650, .0480), (-.0598, .8550, .0530), (-.0602, .8450, .0585), (-.0600, .8320, .0590), (-.0565, .8150, .0570), (-.0520, .7980, .0540), 'end']},
    'Femoral branch of genitofemoral nerve.r#1': {'on': {'start': (-.0600, .8320, .0590)}, 'way': ['start', (-.0600, .8320, .0590), (-.0650, .8200, .0580), (-.0690, .8050, .0550), 'end']},
    'Genital branch of genitofemoral nerve.r#0': {'on': {'start': (-.0420, 1.0150, .0155)}, 'way': [
        'start', (-.0420, 1.0150, .0155), (-.0410, .9950, .0178), (-.0415, .9800, .0188), (-.0440, .9650, .0194), (-.0475, .9500, .0196), (-.0515, .9350, .0225), (-.0530, .9200, .0290),
        (-.0525, .9050, .0370), (-.0500, .8900, .0425), (-.0480, .8790, .0435), (-.0420, .8690, .0475), (-.0360, .8610, .0508), (-.0300, .8530, .0525), (-.0225, .8420, .0538), (-.0200, .8320, .0510)]},
    # across iliacus to the anterior superior iliac spine, "sau hoặc xuyên qua dây chằng bẹn, ở trong gai chậu trước - trên khoảng
    # 1 cm, rồi đi trước hoặc xuyên qua cơ may", beneath the fascia lata for the first 10 cm. Z-Anatomy runs it through the belly
    # cavity and out through the muscles of its wall
    'Lateral femoral cutaneous nerve.r#0': {'on': {'start': ('Femoral nerve.r#0', (-.0490, 1.0170, -.0125))}, 'way': [
        'start', (-.0490, 1.0170, -.0125), (-.0560, 1.0100, -.0085), (-.0660, 1.0020, -.0055), (-.0760, .9920, -.0060), (-.0860, .9820, -.0030), (-.0965, .9660, .0180), (-.1045, .9520, .0360),
        (-.1100, .9350, .0465), (-.1085, .9250, .0525), (-.1095, .9130, .0555), (-.1120, .9000, .0535), (-.1160, .8850, .0510), (-.1195, .8700, .0475), (-.1230, .8550, .0460)]},
    # "đi trong rãnh giữa cơ thắt lưng và cơ chậu" (VTT), out of psoas at the lower part of its lateral border (Y Hà Nội), under
    # the inguinal ligament, "ở ngoài động mạch đùi". Z-Anatomy leaves up to 23 mm between the nerve and psoas
    'Femoral nerve.r#0': {'way': [
        'start', (-.0140, 1.0680, -.0240), (-.0230, 1.0640, -.0225), (-.0320, 1.0560, -.0190), (-.0380, 1.0460, -.0160), (-.0435, 1.0330, -.0140), (-.0490, 1.0170, -.0125), (-.0540, 1.0040, -.0120),
        (-.0610, .9910, -.0110), (-.0680, .9800, -.0080), (-.0765, .9650, .0010), (-.0768, .9500, .0110), (-.0768, .9350, .0200), (-.0735, .9200, .0255), (-.0695, .9050, .0305)]},
    'Femoral nerve.r#1': {'on': {'end': (-.0540, 1.0040, -.0120)}, 'way': [
        'start', (-.0170, 1.0350, -.0190), (-.0270, 1.0290, -.0180), (-.0360, 1.0200, -.0165), (-.0450, 1.0110, -.0140), (-.0540, 1.0040, -.0120), 'end']},
    'Femoral nerve.r#2': {'on': {'end': (-.0680, .9800, -.0080)}, 'way': [
        'start', (-.0200, 1.0045, -.0250), (-.0310, .9990, -.0205), (-.0420, .9930, -.0175), (-.0550, .9870, -.0140), (-.0680, .9800, -.0080), 'end']},
    # "đi xuống và thoát ra ở bờ trong cơ thắt lưng lớn, ngang eo trên", on the side wall of the pelvis to the obturator groove
    'Obturator nerve.r#1': {'on': {'start': (-.0230, 1.0640, -.0225)}, 'way': [
        'start', (-.0230, 1.0640, -.0225), (-.0290, 1.0520, -.0205), (-.0340, 1.0400, -.0190), (-.0385, 1.0250, -.0180), (-.0425, 1.0100, -.0180), (-.0455, .9950, -.0190), (-.0458, .9800, -.0205),
        (-.0455, .9650, -.0235), (-.0465, .9500, -.0225), (-.0500, .9350, -.0145), (-.0545, .9180, -.0080), (-.0565, .9000, -.0030), (-.0520, .8850, -.0010), (-.0455, .8750, .0015), (-.0410, .8650, .0075)]},
    'Obturator nerve.r#0': {'on': {'start': ('Femoral nerve.r#1', (-.0270, 1.0290, -.0180)), 'end': (-.0455, .9950, -.0190)}, 'way': [
        'start', (-.0270, 1.0290, -.0180), (-.0330, 1.0180, -.0182), (-.0400, 1.0060, -.0182), (-.0455, .9950, -.0190), 'end']},
    'Obturator nerve.r#2': {'on': {'start': ('Femoral nerve.r#2', (-.0310, .9990, -.0205)), 'end': (-.0455, .9650, -.0235)}, 'way': [
        'start', (-.0310, .9990, -.0205), (-.0375, .9900, -.0212), (-.0425, .9780, -.0222), (-.0455, .9650, -.0235), 'end']},
    # ---------------------------------------------------------------- buttock and back of the thigh
    # it leaves "ở bờ dưới cơ hình lê, giữa cơ mông lớn và nhóm cơ ụ ngồi - xương mu - mấu chuyển", halfway between the
    # ischial tuberosity and the greater trochanter ("điểm B", VTT); then "đi sau cơ khép lớn và bị bắt chéo sau bởi đầu dài cơ
    # nhị đầu đùi" (Y Hà Nội). Z-Anatomy runs it through piriformis, behind the tuberosity and down inside biceps
    'Sciatic nerve.r#0': {'way': [
        (-.0496, .8968, -.0342), (-.0487, .8905, -.0367), (-.0475, .8850, -.0402), (-.0467, .8814, -.0443), (-.0472, .8797, -.0476), (-.0481, .8781, -.0505), (-.0493, .8764, -.0530),
        (-.0508, .8745, -.0553), (-.0528, .8712, -.0577), (-.0554, .8673, -.0597), (-.0640, .8580, -.0610),
        (-.0775, .8450, -.0592), (-.0845, .8320, -.0525), (-.0875, .8200, -.0478), (-.0885, .8080, -.0440), (-.0880, .7960, -.0405), (-.0870, .7840, -.0388),
        (-.0845, .7720, -.0335), (-.0815, .7600, -.0268), (-.0772, .7450, -.0218), (-.0715, .7200, -.0245), (-.0692, .6900, -.0268), (-.0684, .6600, -.0318),
        (-.0720, .6300, -.0300), (-.0768, .6000, -.0325), (-.0780, .5750, -.0345), (-.0772, .5560, -.0365)]},
    # its second sacral root comes from behind and joins it on its inner side, in front of piriformis
    'Sciatic nerve.r#2': {'on': {'end': (-.0456, .8834, -.0447)}, 'way': [
        (-.0366, .8992, -.0493), (-.0386, .8956, -.0482), (-.0406, .8922, -.0475), (-.0426, .8887, -.0467), (-.0442, .8857, -.0456), 'end']},
    # its lower branch goes "ngang qua cơ mông bé, phân nhánh vào cơ mông nhỡ, cơ mông bé và tận cùng ở cơ căng mạc đùi" (Y Hà
    # Nội): on between the two muscles to the deep surface of tensor fasciae latae. Z-Anatomy's ends half way
    'Superior gluteal nerve.r#2': {'way': [
        (-.1115, .9220, -.0350), (-.1147, .9267, -.0332), (-.1195, .9310, -.0300), (-.1250, .9335, -.0250), (-.1300, .9340, -.0175), (-.1328, .9335, -.0080), (-.1340, .9320, .0020),
        (-.1350, .9290, .0110), (-.1355, .9262, .0165), (-.1345, .9240, .0225), 'end']},
    # "nằm giữa cơ mông lớn và phía sau TK ngồi, nằm trên đầu dài cơ nhị đầu và xuyên qua lớp mạc ở gần hố khoeo" (VTT), beneath
    # the fascia lata on the way; Z-Anatomy runs it through gluteus maximus and leaves it 3 cm behind the hamstrings
    'Posterior femoral cutaneous nerve.r#0': {'way': [
        'start', (-.0418, .8960, -.0385), (-.0413, .8898, -.0424), (-.0412, .8864, -.0457), (-.0424, .8844, -.0489), (-.0443, .8831, -.0518), (-.0459, .8816, -.0547), (-.0469, .8797, -.0568),
        (-.0473, .8772, -.0583), (-.0471, .8740, -.0604), (-.0473, .8706, -.0628), (-.0550, .8580, -.0682), (-.0675, .8450, -.0685),
        (-.0750, .8320, -.0628), (-.0788, .8200, -.0590), (-.0792, .8080, -.0555), (-.0765, .7960, -.0568), (-.0735, .7840, -.0588), (-.0690, .7720, -.0612),
        (-.0675, .7600, -.0622), (-.0665, .7450, -.0612), (-.0665, .7200, -.0632), (-.0670, .6900, -.0678), (-.0675, .6600, -.0705), (-.0692, .6300, -.0712),
        (-.0705, .6000, -.0702), (-.0730, .5750, -.0698), (-.0745, .5550, -.0698), (-.0752, .5300, -.0710), (-.0755, .5000, -.0725), (-.0748, .4700, -.0760), (-.0740, .4450, -.0815), 'end']},
    # its roots: "do các sợi sau của các nhánh trước thần kinh Cg I, II và các sợi trước của các nhánh trước C II, III tạo nên"
    # (Y Hà Nội), all of them in front of piriformis. Z-Anatomy leads the posterior root out through the holes in the BACK of
    # the sacrum and round behind it, and begins two more lines on the fifth lumbar nerve (left out, tools/nerves/leg.py)
    'Posterior root of posterior femoral cutaneous nerve.r#0': {'on': {'end': ('Posterior femoral cutaneous nerve.r#0', (-.0410, .8863, -.0457))}, 'way': [
        'start', (-.0207, .9325, -.0384), (-.0270, .9255, -.0375), (-.0330, .9180, -.0375), (-.0385, .9100, -.0370), (-.0410, .9020, -.0390), (-.0419, .8953, -.0414), (-.0415, .8909, -.0436), (-.0410, .8863, -.0457), 'end']},
    'Posterior root of posterior femoral cutaneous nerve.r#1': {'on': {'end': ('Posterior root of posterior femoral cutaneous nerve.r#0', (-.0410, .9020, -.0390))}, 'way': [
        'start', (-.0166, .9225, -.0607), (-.0222, .9190, -.0555), (-.0295, .9140, -.0470), (-.0365, .9080, -.0410), (-.0410, .9020, -.0390), 'end']},
    'Anterior root of posterior femoral cutaneous nerve.r#2': {'on': {'end': ('Posterior femoral cutaneous nerve.r#0', (-.0418, .8960, -.0385))}, 'way': [
        (-.0222, .9165, -.0585), (-.0300, .9085, -.0520), (-.0370, .9010, -.0440), (-.0418, .8960, -.0385), 'end']},
    'Anterior root of posterior femoral cutaneous nerve.r#1': {'on': {'end': ('Anterior root of posterior femoral cutaneous nerve.r#2', (-.0370, .9010, -.0440))}, 'way': [
        'start', (-.0120, .9079, -.0800), (-.0167, .9060, -.0759), (-.0222, .9035, -.0690), (-.0290, .9010, -.0580), (-.0335, .9010, -.0495), (-.0370, .9010, -.0440), 'end']},
    # "đi từ ngành trước TK cùng 2, 3, 4, chui qua khuyết ngồi lớn ở bờ dưới cơ hình lê, rồi ôm lấy gai ngồi, quặt ngược vào
    # trong qua khuyết ngồi bé. TK đi cùng ĐM thẹn trong" (VTT): the three roots meet in front of the lower border of piriformis,
    # then over the upper border of the sacrospinous ligament, behind it and the ischial spine, forward on the inner side of
    # obturator internus (the pudendal canal). Z-Anatomy leaves out the turn round the spine and runs it forward along levator ani
    'Pudendal nerve.r#0': {'way': [
        (-.0167, .9013, -.0759), (-.0199, .8944, -.0729), (-.0265, .8898, -.0645), (-.0300, .8878, -.0608), (-.0332, .8855, -.0570), (-.0360, .8825, -.0532), (-.0388, .8790, -.0503),
        (-.0413, .8757, -.0490), (-.0428, .8731, -.0494), (-.0427, .8712, -.0514), (-.0422, .8688, -.0540), (-.0420, .8655, -.0556), (-.0425, .8612, -.0550), (-.0424, .8570, -.0530),
        (-.0405, .8500, -.0480), (-.0368, .8420, -.0390), (-.0355, .8340, -.0270),
        (-.0322, .8260, -.0130), (-.0195, .8180, .0010), (-.0150, .8165, .0080), (-.0111, .8183, .0149), (-.0091, .8207, .0228), 'end']},
    'Pudendal nerve.r#3': {'on': {'end': (-.0360, .8825, -.0532)}, 'way': [
        (-.0200, .9153, -.0661), (-.0230, .9016, -.0658), (-.0264, .8970, -.0621), (-.0290, .8925, -.0592), (-.0318, .8885, -.0562), (-.0342, .8850, -.0542), (-.0360, .8825, -.0532), 'end']},
    'Pudendal nerve.r#2': {'on': {'end': (-.0360, .8825, -.0532)}, 'way': [
        (-.0165, .8875, -.0790), (-.0225, .8850, -.0725), (-.0263, .8840, -.0650), (-.0300, .8832, -.0612), (-.0333, .8828, -.0570), (-.0360, .8825, -.0532), 'end']},
    # ---------------------------------------------------------------- front and inner side of the thigh
    # in the femoral triangle the nerve lies lateral to the artery ("nằm ngoài động mạch đùi") and divides at once. Its branch to
    # vastus medialis runs down with the saphenous nerve, lateral to the femoral vessels, into the muscle. Z-Anatomy leads all
    # of them across the front of the artery
    'Femoral nerve.r#0+': {'way': [
        (-.0680, .8450, .0420), (-.0740, .8320, .0425), (-.0770, .8180, .0370), (-.0790, .8000, .0310), (-.0775, .7800, .0300), (-.0765, .7600, .0310), (-.0755, .7400, .0320),
        (-.0735, .7150, .0330), (-.0690, .6900, .0365), (-.0650, .6700, .0350), (-.0618, .6480, .0275), 'end']},
    # "đi cùng ĐM đùi trong ống cơ khép, bắt chéo trước ĐM từ ngoài vào trong, ... xuyên qua mạc giữa cơ may và cơ thon ra nông"
    # (VTT, Y Hà Nội): lateral to the artery, across its front in the adductor canal, out under the skin between sartorius and
    # gracilis at the inner side of the knee
    'Saphenous nerve.r#0': {'way': [
        (-.0660, .8450, .0430), (-.0730, .8320, .0455), (-.0765, .8180, .0405), (-.0785, .8000, .0330), (-.0765, .7800, .0325), (-.0750, .7600, .0335), (-.0735, .7400, .0355), (-.0720, .7150, .0360),
        (-.0655, .7000, .0385), (-.0620, .6900, .0368), (-.0570, .6750, .0352), (-.0520, .6600, .0318), (-.0500, .6400, .0250), (-.0475, .6150, .0165)]},
    'Saphenous nerve.r#0+': {'way': [
        (-.0330, .4550, -.0290), (-.0312, .4470, -.0295), (-.0285, .4400, -.0290), (-.0275, .4320, -.0290), (-.0310, .4200, -.0270), (-.0350, .4080, -.0255), (-.0400, .3960, -.0240), (-.0442, .3860, -.0228), 'end']},
    # then with the great saphenous vein down the inner side of the leg and in front of the medial malleolus "tới tận khớp đốt
    # bàn - đốt ngón chân cái" (Y Hà Nội). Z-Anatomy's ends above the ankle
    'Saphenous nerve.r#1': {'on': {'start': ('Saphenous nerve.r#0', (-.0442, .3860, -.0228))}, 'way': [
        'start', (-.0442, .3860, -.0228), (-.0480, .3700, -.0212), (-.0520, .3550, -.0195), (-.0560, .3400, -.0188), (-.0590, .3200, -.0188), (-.0612, .3000, -.0190), (-.0634, .2800, -.0190), (-.0655, .2600, -.0188),
        (-.0680, .2400, -.0184), (-.0698, .2200, -.0186), (-.0712, .2000, -.0205)]},
    'Saphenous nerve.r#1+': {'way': [
        (-.0690, .1400, -.0190), (-.0668, .1200, -.0172), (-.0645, .1050, -.0155), (-.0600, .0920, -.0150), (-.0565, .0800, -.0050), (-.0555, .0700, .0080), (-.0560, .0600, .0220), (-.0575, .0500, .0360), (-.0600, .0400, .0520), (-.0625, .0300, .0660), 'end']},
    'Saphenous nerve.r#2': {'on': {'start': ('Saphenous nerve.r#0', (-.0442, .3860, -.0228))}, 'way': [
        'start', (-.0442, .3860, -.0228), (-.0440, .3780, -.0330), (-.0420, .3700, -.0440)]},
    # leaves it behind sartorius at the knee, comes through the muscle and passes below the patella over the patellar ligament.
    # Z-Anatomy's leaves 5 cm lower and runs below the tuberosity of the tibia
    'Infrapatellar branch of saphenous nerve.r#0': {'on': {'start': ('Saphenous nerve.r#0', (-.0312, .4470, -.0295))}, 'way': [
        'start', (-.0312, .4470, -.0295), (-.0310, .4400, -.0200), (-.0335, .4330, -.0120), (-.0430, .4250, -.0030), (-.0560, .4180, .0035), (-.0700, .4120, .0075), (-.0840, .4070, .0115), (-.0900, .4050, .0115), 'end']},
    # the medial cutaneous nerve of the thigh crosses in front of the artery at the point of the triangle; the short line
    # Z-Anatomy calls "Medial crural cutaneous branches of saphenous nerve" belongs to it (upper inner side of the thigh)
    'Anterior cutaneous branches of femoral nerve.r#0': {'way': [
        (-.0650, .8450, .0475), (-.0715, .8320, .0500), (-.0715, .8150, .0490), (-.0675, .8000, .0490), (-.0620, .7850, .0480), (-.0580, .7650, .0440), (-.0555, .7400, .0415), (-.0520, .7150, .0430),
        (-.0520, .6900, .0425), (-.0530, .6650, .0395), (-.0535, .6400, .0360)]},
    'Medial crural cutaneous branches of saphenous nerve.r#0': {'way': [
        (-.0665, .8480, .0500), (-.0630, .8400, .0570), (-.0560, .8320, .0580), (-.0480, .8230, .0560), (-.0420, .8130, .0530), (-.0360, .7980, .0490)]},
    # "xuyên qua cơ bịt ngoài và đi trước cơ khép lớn, sau cơ khép ngắn"
    'Posterior branch of obturator nerve.r#0': {'way': [
        (-.0405, .8540, .0150), (-.0395, .8460, .0165), (-.0430, .8360, .0170), (-.0470, .8230, .0185), (-.0475, .8080, .0165)]},
    # ---------------------------------------------------------------- back of the knee and calf
    # "ở hố khoeo TK chày nằm nông và ngoài nhất, rồi đến TM, ĐM khoeo": straight down the middle of the fossa, directly behind
    # the vessels at the joint line, then across them to their inner side, under the tendinous arch of soleus, between soleus
    # and the deep muscles with the posterior tibial artery, and across that to its lateral side. Z-Anatomy runs it through
    # soleus. (Between y .475 and .387 nerve, vein and artery were laid side by side together, tools/vessels/routes_leg.py)
    'Tibial nerve.r#0': {'way': [
        (-.0815, .5200, -.0405), (-.0845, .5050, -.0430), (-.0840, .4900, -.0495), (-.0808, .4750, -.0575), (-.0800, .4630, -.0623), (-.0795, .4510, -.0656), (-.0796, .4430, -.0669), (-.0795, .4350, -.0679),
        (-.0782, .4270, -.0678), (-.0772, .4190, -.0672), (-.0765, .4110, -.0662), (-.0761, .4030, -.0650), (-.0765, .3950, -.0630), (-.0781, .3870, -.0598), (-.0812, .3790, -.0548), (-.0860, .3710, -.0480),
        (-.0887, .3630, -.0445), (-.0879, .3550, -.0449), (-.0862, .3470, -.0473), (-.0857, .3390, -.0498), (-.0869, .3310, -.0518), (-.0890, .3230, -.0527), (-.0912, .3150, -.0520), (-.0930, .3070, -.0501)]},
    # "sau mắt cá trong, dưới mạc giữ gân gấp": behind the vessels, in front of flexor hallucis longus
    'Tibial nerve.r#0+': {'way': [
        (-.0745, .1250, -.0600), (-.0718, .1100, -.0610), (-.0690, .1000, -.0620), (-.0668, .0900, -.0610), (-.0643, .0800, -.0610), (-.0612, .0700, -.0650), (-.0612, .0600, -.0672), (-.0605, .0500, -.0650), 'end']},
    # "đi dọc theo bờ trong cơ nhị đầu đùi, đến chỏm xương mác thì vòng quanh cổ xương mác, chia làm 2 nhánh": at first on the inner
    # side of biceps, then between its tendon and the lateral head of gastrocnemius (Y Hà Nội)
    'Common fibular nerve.r#0': {'way': [
        (-.0835, .5200, -.0460), (-.0862, .5050, -.0515), (-.0940, .4900, -.0555), (-.1045, .4750, -.0590), (-.1130, .4600, -.0625), (-.1162, .4520, -.0630), (-.1190, .4460, -.0610), (-.1212, .4400, -.0600),
        (-.1215, .4280, -.0597), (-.1228, .4160, -.0580), (-.1232, .4040, -.0545), (-.1225, .3980, -.0522), (-.1205, .3900, -.0500), (-.1208, .3860, -.0465), (-.1205, .3850, -.0440), 'end']},
    # the medial sural cutaneous nerve in the groove between the two heads of gastrocnemius joins the communicating branch where
    # the upper and the middle third of the leg meet (Y Hà Nội); the sural nerve then runs with the small saphenous vein on the
    # outer side of the calcaneal tendon and behind the lateral malleolus. Z-Anatomy's runs on the inner side of the tendon
    'Medial sural cutaneous nerve.r#0': {'way': [
        (-.0790, .5050, -.0520), (-.0790, .4900, -.0590), (-.0790, .4750, -.0660), (-.0790, .4600, -.0725), (-.0785, .4480, -.0765), (-.0800, .4360, -.0810), (-.0810, .4240, -.0865), (-.0812, .4120, -.0905),
        (-.0815, .4020, -.0925), (-.0820, .3940, -.0950), (-.0825, .3860, -.0965), (-.0830, .3680, -.0995), (-.0795, .3000, -.0990), 'end']},
    'Sural nerve.r#0': {'on': {'start': ('Medial sural cutaneous nerve.r#0', (-.0795, .3000, -.0990))}, 'way': [
        'start', (-.0795, .3000, -.0990), (-.0810, .2500, -.0945), (-.0860, .2000, -.0860), (-.0885, .1750, -.0825), (-.0905, .1500, -.0795), (-.0915, .1250, -.0748), (-.0905, .1000, -.0715), (-.0915, .0850, -.0690)]},
    # it leaves together with the lateral sural cutaneous nerve ("chúng thường tách ra từ một thân chung") and crosses the lateral
    # head of gastrocnemius under the skin. Z-Anatomy's leaves behind the head of the fibula and runs through the muscle
    'Sural communicating branch of common fibular nerve.r#0': {
        'on': {'start': ('Common fibular nerve.r#0', (-.0930, .4920, -.0550)), 'end': ('Medial sural cutaneous nerve.r#0', (-.0795, .3000, -.0990))}, 'way': [
        'start', (-.0930, .4920, -.0550), (-.0975, .4800, -.0640), (-.1010, .4700, -.0685), (-.1040, .4600, -.0735), (-.1070, .4460, -.0795), (-.1080, .4340, -.0830), (-.1085, .4220, -.0875), (-.1080, .4100, -.0930),
        (-.1070, .3980, -.0960), (-.1050, .3800, -.1015), (-.1018, .3640, -.1045), (-.0965, .3450, -.1065), (-.0915, .3300, -.1070), (-.0838, .3100, -.1035), (-.0795, .3000, -.0990), 'end']},
    # ---------------------------------------------------------------- front of the leg and foot
    # through the front wall of the compartment and beneath extensor digitorum longus to the interosseous membrane; lateral to
    # the anterior tibial artery, in front of it at mid-leg, then lateral again; on the foot lateral to the dorsal artery
    'Deep fibular nerve.r#0': {'on': {'start': ('Common fibular nerve.r#0', (-.1205, .3850, -.0440))}, 'way': [
        (-.1062, .3550, -.0365), (-.1062, .3450, -.0358), (-.1057, .3300, -.0338), (-.1042, .3100, -.0322), (-.1032, .2900, -.0315), (-.1012, .2650, -.0300), (-.0990, .2450, -.0290),
        (-.0975, .2250, -.0302), (-.0965, .1750, -.0315), (-.0955, .1500, -.0275), (-.0910, .1250, -.0235), (-.0840, .1000, -.0190)]},
    'Deep fibular nerve.r#0+': {'way': [
        (-.0845, .0790, -.0057), (-.0845, .0700, .0060), (-.0840, .0672, .0200), (-.0835, .0578, .0340), (-.0795, .0460, .0550), 'end']},
    'Superficial fibular nerve.r#0': {'on': {'start': ('Common fibular nerve.r#0', (-.1205, .3850, -.0440))}, 'way': [(-.1120, .2250, -.0400)]},
    # ---------------------------------------------------------------- sole
    # both plantar nerves begin beneath abductor hallucis at the back of the medial malleolus. The medial one runs plantar of the
    # long flexor tendons, lateral to its artery, between abductor hallucis and flexor digitorum brevis; the lateral one between
    # flexor digitorum brevis and quadratus plantae. Z-Anatomy runs the medial one above the tendon of flexor hallucis longus
    'Medial plantar nerve.r#0': {'on': {'start': ('Tibial nerve.r#0', (-.0605, .0500, -.0650))}, 'way': [
        'start', (-.0605, .0500, -.0650), (-.0610, .0450, -.0580), (-.0622, .0405, -.0520), (-.0612, .0354, -.0440), (-.0628, .0350, -.0360), (-.0649, .0362, -.0260), (-.0672, .0360, -.0140), (-.0694, .0345, .0000)]},
    'Lateral plantar nerve.r#0': {'on': {'start': ('Tibial nerve.r#0', (-.0605, .0500, -.0650))}, 'way': [
        'start', (-.0605, .0500, -.0650), (-.0612, .0440, -.0580), (-.0628, .0375, -.0520), (-.0652, .0345, -.0440)]},
}

# What Z-Anatomy lacks, drawn whole: {object: {'lines': [way points of each line], 'r': radius}}; "built:<id>" is a piece of
# tools/nerves/leg.py, any other name gets the lines added to its own. An end joins the nerve it touches.
DRAWN = {
    # the sciatic nerve's first and last root (L4 to S3): the fourth lumbar nerve comes down the medial border of psoas to the
    # fifth, "Thân thắt lưng - cùng bao gồm một phần nhánh trước thần kinh thắt lưng IV và toàn bộ nhánh trước thần kinh thắt
    # lưng V ... đi vào chậu hông bé ở trước khớp cùng - chậu" (Y Hà Nội)
    'Sciatic nerve.r': {'lines': [
        [(-.0200, 1.0045, -.0265), (-.0265, .9960, -.0215), (-.0300, .9850, -.0200), (-.0318, .9750, -.0215), (-.0330, .9650, -.0245), (-.0345, .9560, -.0240)],
        [(-.0120, .9079, -.0800), (-.0170, .9050, -.0752), (-.0235, .9010, -.0675), (-.0310, .8965, -.0575), (-.0375, .8930, -.0500), (-.0425, .8890, -.0470)]]},
    # "ra khỏi chậu hông qua lỗ ngồi lớn ở dưới cơ hình quả lê và chia thành các nhánh đi vào mặt sâu cơ mông lớn" (Y Hà Nội),
    # medial to the sciatic nerve with the inferior gluteal vessels (VTT), over the upper border of the sacrospinous ligament
    'built:inferior_gluteal': {'lines': [
        [(-.0385, .8955, -.0482), (-.0391, .8920, -.0477), (-.0402, .8880, -.0476), (-.0409, .8852, -.0488), (-.0424, .8839, -.0520), (-.0436, .8823, -.0550), (-.0435, .8803, -.0571),
         (-.0432, .8778, -.0588), (-.0431, .8747, -.0610), (-.0440, .8715, -.0650), (-.0520, .8710, -.0715), (-.0600, .8740, -.0765), (-.0680, .8790, -.0800)],
        [(-.0440, .8715, -.0650), (-.0520, .8655, -.0720), (-.0640, .8610, -.0765), (-.0760, .8590, -.0785), (-.0850, .8590, -.0780)],
        [(-.0440, .8715, -.0650), (-.0452, .8620, -.0730), (-.0455, .8500, -.0760), (-.0450, .8380, -.0750), (-.0435, .8270, -.0740)]]},
    # the intermediate cutaneous nerve of the thigh: "các nhánh xuyên, đi xuyên qua cơ may và cảm giác da ở 2/3 dưới đùi trước"
    # (VTT), two branches from one stem (Y Hà Nội), under the skin of the front of the thigh as far as the knee
    'Anterior cutaneous branches of femoral nerve.r': {'lines': [
        [(-.0640, .8560, .0415), (-.0680, .8500, .0445), (-.0735, .8420, .0455), (-.0795, .8330, .0445), (-.0850, .8240, .0430), (-.0890, .8140, .0440), (-.0915, .8040, .0470), (-.0935, .7930, .0480),
         (-.0995, .7780, .0480), (-.1060, .7500, .0518), (-.1100, .7000, .0605), (-.1095, .6500, .0600), (-.1060, .6000, .0540), (-.1020, .5500, .0430), (-.0970, .5100, .0315), (-.0945, .4800, .0230), (-.0935, .4600, .0190)],
        [(-.0935, .7930, .0480), (-.0935, .7780, .0480), (-.0950, .7500, .0515), (-.0955, .7000, .0570), (-.0930, .6500, .0550), (-.0900, .6000, .0495), (-.0860, .5500, .0400), (-.0830, .5100, .0305), (-.0800, .4800, .0220), (-.0790, .4600, .0180)]]},
    # below piriformis, medial to the sciatic nerve; round the base of the ischial spine, lateral to the pudendal nerve, back in
    # through the lesser sciatic foramen to the pelvic surface of the muscle; on the way its branch to superior gemellus
    # (Wikipedia; UAMS)
    'built:to_obturator_internus': {'lines': [
        [(-.0468, .8950, -.0385), (-.0438, .8883, -.0420), (-.0424, .8856, -.0439), (-.0415, .8826, -.0461), (-.0420, .8794, -.0472), (-.0427, .8770, -.0494), (-.0430, .8752, -.0515),
         (-.0433, .8721, -.0525), (-.0442, .8687, -.0540), (-.0460, .8662, -.0552), (-.0478, .8650, -.0568),
         (-.0485, .8600, -.0545), (-.0462, .8560, -.0500), (-.0442, .8525, -.0440), (-.0428, .8490, -.0380), (-.0418, .8460, -.0335)]]},
    'built:to_superior_gemellus': {'lines': [[(-.0457, .8661, -.0545), (-.0475, .8673, -.0557), (-.0490, .8680, -.0553), (-.0515, .8690, -.0542)]]},
    # from the common fibular nerve in the back of the knee over the lateral head of gastrocnemius, under the skin (Gray's; UAMS)
    'built:lateral_sural_cutaneous': {'lines': [
        [(-.0870, .5050, -.0520), (-.0960, .4900, -.0590), (-.1040, .4750, -.0640), (-.1100, .4600, -.0690), (-.1145, .4420, -.0745), (-.1185, .4100, -.0850),
         (-.1240, .3700, -.0955), (-.1268, .3337, -.0980), (-.1312, .2990, -.0875)]]},
}

THROUGH = {
    # the plexus lies in psoas major, its nerves leave it at the front and at the sides
    'Iliohypogastric nerve.r': (('psoas_major', 1.140, 1.085), ('diaphragm', 1.140, 1.100), ('transversus_abdominis', 1.085, 1.050)),
    'Ilio-inguinal nerve.r': (('psoas_major', 1.110, 1.080), ('transversus_abdominis', .995, .960), ('internal_oblique', .965, .930)),
    'Genitofemoral nerve.r': ('psoas_major', 'diaphragm'),
    'Genital branch of genitofemoral nerve.r': (('cremaster', .905, .750),),
    'Lateral femoral cutaneous nerve.r#0': (('psoas_major', 1.030, .990),),
    'Femoral nerve.r#0': (('psoas_major', 1.080, .975),),
    'Femoral nerve.r#1': ('psoas_major',),
    'Femoral nerve.r#2': ('psoas_major',),
    'Obturator nerve.r': (('psoas_major', 1.080, .955),),
    'Posterior branch of obturator nerve.r': (('obturator_externus', .870, .800),),
    'Anterior cutaneous branches of femoral nerve.r#1': (('sartorius', .840, .798),),
    'Superior gluteal nerve.r#2': (('tensor_fasciae_latae', .935, .915),),
    'Infrapatellar branch of saphenous nerve.r': ('sartorius',),
    'Tibial nerve.r': (('soleus', .390, .362),),
    'Nerve to quadratus femoris muscle.r#1': ('hip_capsule',),                    # its branch to the hip joint
    # it comes out beneath the lower border of gluteus maximus, which lies on the long head of biceps in this model
    'Posterior femoral cutaneous nerve.r#0': (('gluteus_maximus', .805, .768),),
}

FRONT = (.55, 0.0, .83)      # the front of piriformis and of the sacrum beside it looks forward and inward

SOLE = (0, -1, 0)            # the sole looks down
DORSUM = (-.15, .94, .30)    # the back of the foot
AHEAD = (0, 0, 1)            # the front of the thigh
FLEXORS = ('flexor_hallucis_longus', 'flexor_digitorum_longus', 'quadratus_plantae', 'lumbricals', 'adductor_hallucis', 'flexor_hallucis_brevis', 'flexor_digiti_minimi_brevis')

ORDER = {
    # skin nerves lie on everything
    'Anterior cutaneous branches of femoral nerve.r#1': {'skin': AHEAD, 'over': '*', 'y': (0, .790)},
    'Anterior cutaneous branches of femoral nerve.r#2': {'skin': AHEAD, 'over': '*', 'y': (0, .790)},
    'Sural communicating branch of common fibular nerve.r': {'skin': (-.35, 0, -.94), 'over': ('gastrocnemius', 'plantaris', 'soleus')},
    'Medial dorsal cutaneous nerve of foot.r': {'skin': DORSUM, 'over': '*'},
    'Intermediate dorsal cutaneous nerve of foot.r': {'skin': DORSUM, 'over': '*'},
    'Dorsal digital branches of superficial fibular nerve.r': {'skin': DORSUM, 'over': '*'},
    'Sural nerve.r#1': {'skin': DORSUM, 'over': '*'},
    'Sural nerve.r#2': {'skin': DORSUM, 'over': '*'},
    # "nhánh trước đi trước cơ khép ngắn, sau cơ lược và cơ khép dài; nhánh sau ... trước cơ khép lớn, sau cơ khép ngắn"
    'Anterior branch of obturator nerve.r': {'skin': AHEAD, 'over': ('adductor_brevis',), 'under': ('pectineus', 'adductor_longus'), 'y': (.720, .840)},
    'Posterior branch of obturator nerve.r': {'skin': AHEAD, 'over': ('adductor_magnus',), 'under': ('adductor_brevis',), 'y': (.700, .835)},
    # the sole: on the long flexor tendons, beneath the first layer
    'Medial plantar nerve.r': {'skin': SOLE, 'over': FLEXORS, 'under': ('flexor_digitorum_brevis', 'abductor_hallucis')},
    'Lateral plantar nerve.r': {'skin': SOLE, 'over': FLEXORS, 'under': ('flexor_digitorum_brevis', 'abductor_hallucis')},
    'Common plantar digital branches of medial plantar nerve': {'skin': SOLE, 'over': FLEXORS, 'under': ('flexor_digitorum_brevis',)},
    'Common plantar digital branches of lateral plantar nerve.r': {'skin': SOLE, 'over': FLEXORS, 'under': ('flexor_digitorum_brevis',)},
}

BESIDE = [
    ('nerve.femoral', (.980, .885), 'muscle.psoas_major', 5.0, 'it runs in the groove between psoas major and iliacus'),
    ('nerve.femoral', (.965, .890), 'muscle.iliacus', 5.0, 'it runs in the groove between psoas major and iliacus'),
    ('nerve.lateral_femoral_cutaneous', (.940, .925), 'hip_bone', 14.0, 'it passes about 1 cm medial to the anterior superior iliac spine'),
    ('nerve.pudendal', (.872, .862), 'hip_bone', 8.0, 'it winds round the ischial spine'),
    ('Common fibular nerve.r#0', (.392, .387), 'fibula', 4.5, 'it winds round the neck of the fibula'),
    ('nerve.deep_fibular', (.345, .200), 'lig.interosseous_membrane_leg', 6.0, 'it runs down on the front of the interosseous membrane'),
]

OUT, IN, BACK = (-1, 0, 0), (1, 0, 0), (0, 0, -1)
ROWS = [
    (('y', .930), IN, ['muscle.iliacus', 'nerve.femoral', 'muscle.psoas_major'], 'the femoral nerve runs between iliacus and psoas major'),
    (('y', .960), IN, ['muscle.psoas_major', 'nerve.obturator'], 'the obturator nerve leaves psoas major at its medial border'),
    (('y', .915), (-.7, 0, -.7), ['muscle.gluteus_minimus', 'Superior gluteal nerve.r#2', 'muscle.gluteus_medius'], 'the superior gluteal nerve runs between gluteus minimus and medius'),
    (('y', .893), BACK, ['nerve.sciatic', 'muscle.piriformis'], 'the sciatic nerve lies in front of piriformis before it leaves below it'),
    (('y', .860), BACK, ['muscle.superior_gemellus', 'nerve.sciatic', 'nerve.posterior_femoral_cutaneous', 'muscle.gluteus_maximus'], 'the layers of the buttock'),
    (('y', .825), BACK, ['muscle.quadratus_femoris', 'nerve.sciatic', 'nerve.posterior_femoral_cutaneous', 'muscle.gluteus_maximus'], 'the layers of the buttock'),
    (('y', .815), IN, ['femur', 'nerve.sciatic', 'hip_bone'], 'the sciatic nerve passes between the greater trochanter and the ischial tuberosity'),
    (('y', .848), BACK, ['nerve.to_quadratus_femoris', 'muscle.inferior_gemellus', 'nerve.sciatic'], 'the nerve to quadratus femoris runs in front of the gemelli, the sciatic nerve behind them'),
    (('y', .835), IN, ['muscle.obturator_internus', 'nerve.pudendal', 'muscle.levator_ani'], 'the pudendal nerve runs in the canal on the inner side of obturator internus'),
    (('y', .690), BACK, ['muscle.adductor_magnus', 'nerve.sciatic', 'muscle.biceps_femoris', 'nerve.posterior_femoral_cutaneous'], 'the long head of biceps crosses behind the sciatic nerve; the skin nerve lies on it'),
    (('y', .500), OUT, ['nerve.tibial', 'nerve.common_fibular', 'muscle.biceps_femoris'], 'the common fibular nerve follows the inner border of biceps'),
    (('y', .430), IN, ['nerve.common_fibular', 'muscle.gastrocnemius'], 'the common fibular nerve lies on the outer side of the lateral head of gastrocnemius'),
    (('y', .300), AHEAD, ['muscle.gastrocnemius', 'muscle.soleus', 'nerve.tibial', 'muscle.tibialis_posterior'], 'the tibial nerve runs between soleus and tibialis posterior'),
    (('y', .250), (.86, 0, .5), ['muscle.fibularis_longus', 'nerve.superficial_fibular', 'muscle.extensor_digitorum_longus'], 'the superficial fibular nerve runs between the fibular muscles and extensor digitorum longus'),
    (('y', .120), OUT, ['muscle.calcaneal_tendon', 'nerve.sural'], 'the sural nerve runs on the outer side of the calcaneal tendon'),
    (('y', .070), BACK, ['fibula', 'nerve.sural'], 'the sural nerve passes behind the lateral malleolus'),
    (('y', .090), OUT, ['muscle.flexor_digitorum_longus', 'muscle.tibialis_posterior', 'nerve.tibial', 'muscle.flexor_hallucis_longus'], 'behind the medial malleolus the nerve lies between the tendons of flexor digitorum longus and flexor hallucis longus'),
    (('z', -.005), SOLE, ['muscle.flexor_hallucis_longus', 'nerve.medial_plantar', 'muscle.abductor_hallucis'], 'the medial plantar nerve lies beneath abductor hallucis, on the tendon of flexor hallucis longus'),
    (('z', -.015), SOLE, ['muscle.quadratus_plantae', 'nerve.lateral_plantar', 'muscle.flexor_digitorum_brevis'], 'the lateral plantar nerve runs between quadratus plantae and flexor digitorum brevis'),
]

EXCEPT = []


# Ligaments and joint capsules (planes.py holds every line of the region against them). What leaves the pelvis below piriformis
# goes round the upper border of the sacrospinous ligament; the pudendal nerve passes between it and the sacrotuberous one.
BANDS = {'deep_transverse_metatarsal': SOLE, 'sacrospinous': None, 'sacrotuberous': None, 'posterior_sacroiliac': (0, 0, 1)}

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
    'Iliohypogastric nerve.r#0': {'way': [
        'start', (-.0140, 1.1320, -.0380), (-.0230, 1.1230, -.0320), (-.0290, 1.1130, -.0295), (-.0325, 1.1030, -.0295), (-.0375, 1.0990, -.0300),
        (-.0460, 1.0945, -.0350), (-.0600, 1.0860, -.0430), (-.0745, 1.0700, -.0425), (-.0795, 1.0550, -.0430)]},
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
        (-.0496, .8950, -.0360), (-.0482, .8870, -.0400), (-.0488, .8800, -.0460), (-.0502, .8750, -.0525), (-.0540, .8690, -.0588), (-.0640, .8580, -.0610),
        (-.0775, .8450, -.0592), (-.0845, .8320, -.0525), (-.0875, .8200, -.0478), (-.0885, .8080, -.0440), (-.0880, .7960, -.0405), (-.0870, .7840, -.0388),
        (-.0845, .7720, -.0335), (-.0815, .7600, -.0268), (-.0772, .7450, -.0218), (-.0715, .7200, -.0245), (-.0692, .6900, -.0268), (-.0684, .6600, -.0318),
        (-.0720, .6300, -.0300), (-.0768, .6000, -.0325), (-.0780, .5750, -.0345), (-.0772, .5560, -.0365)]},
    # "nằm giữa cơ mông lớn và phía sau TK ngồi, nằm trên đầu dài cơ nhị đầu và xuyên qua lớp mạc ở gần hố khoeo" (VTT), beneath
    # the fascia lata on the way; Z-Anatomy runs it through gluteus maximus and leaves it 3 cm behind the hamstrings
    'Posterior femoral cutaneous nerve.r#0': {'way': [
        'start', (-.0418, .8960, -.0385), (-.0436, .8860, -.0445), (-.0452, .8785, -.0525), (-.0474, .8700, -.0632), (-.0550, .8580, -.0682), (-.0675, .8450, -.0685),
        (-.0750, .8320, -.0628), (-.0788, .8200, -.0590), (-.0792, .8080, -.0555), (-.0765, .7960, -.0568), (-.0735, .7840, -.0588), (-.0690, .7720, -.0612),
        (-.0675, .7600, -.0622), (-.0665, .7450, -.0612), (-.0665, .7200, -.0632), (-.0670, .6900, -.0678), (-.0675, .6600, -.0705), (-.0692, .6300, -.0712),
        (-.0705, .6000, -.0702), (-.0730, .5750, -.0698), (-.0745, .5550, -.0698), (-.0752, .5300, -.0710), (-.0755, .5000, -.0725), (-.0748, .4700, -.0760), (-.0740, .4450, -.0815), 'end']},
    # its roots: "do các sợi sau của các nhánh trước thần kinh Cg I, II và các sợi trước của các nhánh trước C II, III tạo nên"
    # (Y Hà Nội), all of them in front of piriformis. Z-Anatomy leads the posterior root out through the holes in the BACK of
    # the sacrum and round behind it, and begins two more lines on the fifth lumbar nerve (left out, tools/nerves/leg.py)
    'Posterior root of posterior femoral cutaneous nerve.r#0': {'on': {'end': ('Posterior femoral cutaneous nerve.r#0', (-.0436, .8860, -.0445))}, 'way': [
        'start', (-.0207, .9325, -.0384), (-.0270, .9255, -.0375), (-.0330, .9180, -.0375), (-.0385, .9100, -.0370), (-.0410, .9020, -.0390), (-.0425, .8920, -.0425), (-.0436, .8860, -.0445), 'end']},
    'Posterior root of posterior femoral cutaneous nerve.r#1': {'on': {'end': ('Posterior root of posterior femoral cutaneous nerve.r#0', (-.0410, .9020, -.0390))}, 'way': [
        'start', (-.0166, .9225, -.0607), (-.0222, .9190, -.0555), (-.0295, .9140, -.0470), (-.0365, .9080, -.0410), (-.0410, .9020, -.0390), 'end']},
    'Anterior root of posterior femoral cutaneous nerve.r#2': {'on': {'end': ('Posterior femoral cutaneous nerve.r#0', (-.0418, .8960, -.0385))}, 'way': [
        (-.0222, .9165, -.0585), (-.0300, .9085, -.0520), (-.0370, .9010, -.0440), (-.0418, .8960, -.0385), 'end']},
    'Anterior root of posterior femoral cutaneous nerve.r#1': {'on': {'end': ('Anterior root of posterior femoral cutaneous nerve.r#2', (-.0370, .9010, -.0440))}, 'way': [
        'start', (-.0120, .9079, -.0800), (-.0167, .9060, -.0759), (-.0222, .9035, -.0690), (-.0290, .9010, -.0580), (-.0335, .9010, -.0495), (-.0370, .9010, -.0440), 'end']},
    # "đi từ ngành trước TK cùng 2, 3, 4, chui qua khuyết ngồi lớn ở bờ dưới cơ hình lê, rồi ôm lấy gai ngồi, quặt ngược vào
    # trong qua khuyết ngồi bé. TK đi cùng ĐM thẹn trong" (VTT): the three roots meet in front of the lower border of piriformis,
    # then behind the ischial spine and the sacrospinous ligament, forward on the inner side of obturator internus (the
    # pudendal canal). Z-Anatomy leaves out the turn round the spine and runs it forward along levator ani
    'Pudendal nerve.r#0': {'way': [
        (-.0167, .9013, -.0759), (-.0199, .8944, -.0729), (-.0270, .8895, -.0640), (-.0335, .8865, -.0585), (-.0395, .8840, -.0525), (-.0405, .8790, -.0545),
        (-.0415, .8700, -.0590), (-.0415, .8660, -.0600), (-.0430, .8580, -.0540), (-.0405, .8500, -.0480), (-.0368, .8420, -.0390), (-.0355, .8340, -.0270),
        (-.0322, .8260, -.0130), (-.0195, .8180, .0010), (-.0150, .8165, .0080), (-.0111, .8183, .0149), (-.0091, .8207, .0228), 'end']},
    'Pudendal nerve.r#3': {'on': {'end': (-.0395, .8840, -.0525)}, 'way': [
        (-.0200, .9153, -.0661), (-.0230, .9016, -.0658), (-.0265, .8970, -.0620), (-.0300, .8930, -.0600), (-.0350, .8890, -.0560), (-.0395, .8840, -.0525), 'end']},
    'Pudendal nerve.r#2': {'on': {'end': (-.0395, .8840, -.0525)}, 'way': [
        (-.0165, .8875, -.0790), (-.0225, .8850, -.0725), (-.0300, .8835, -.0620), (-.0350, .8835, -.0560), (-.0395, .8840, -.0525), 'end']},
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
    # medial to the sciatic nerve with the inferior gluteal vessels (VTT)
    'built:inferior_gluteal': {'lines': [
        [(-.0385, .8955, -.0482), (-.0402, .8880, -.0475), (-.0408, .8820, -.0500), (-.0420, .8765, -.0560), (-.0440, .8715, -.0650), (-.0520, .8710, -.0715), (-.0600, .8740, -.0765), (-.0680, .8790, -.0800)],
        [(-.0440, .8715, -.0650), (-.0520, .8655, -.0720), (-.0640, .8610, -.0765), (-.0760, .8590, -.0785), (-.0850, .8590, -.0780)],
        [(-.0440, .8715, -.0650), (-.0452, .8620, -.0730), (-.0455, .8500, -.0760), (-.0450, .8380, -.0750), (-.0435, .8270, -.0740)]]},
    # below piriformis, medial to the sciatic nerve; round the base of the ischial spine, lateral to the pudendal nerve, back in
    # through the lesser sciatic foramen to the pelvic surface of the muscle; on the way its branch to superior gemellus
    # (Wikipedia; UAMS)
    'built:to_obturator_internus': {'lines': [
        [(-.0468, .8950, -.0385), (-.0450, .8880, -.0418), (-.0438, .8820, -.0460), (-.0436, .8760, -.0505), (-.0455, .8700, -.0555), (-.0478, .8650, -.0568),
         (-.0485, .8600, -.0545), (-.0462, .8560, -.0500), (-.0442, .8525, -.0440), (-.0428, .8490, -.0380), (-.0418, .8460, -.0335)]]},
    'built:to_superior_gemellus': {'lines': [[(-.0470, .8668, -.0565), (-.0490, .8680, -.0553), (-.0515, .8690, -.0542)]]},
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
}

FRONT = (.55, 0.0, .83)      # the front of piriformis and of the sacrum beside it looks forward and inward

ORDER = {}

BESIDE = []

ROWS = []

EXCEPT = []

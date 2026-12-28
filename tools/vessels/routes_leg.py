"""Where the leg's vessels run, for tools/vessels/planes.py: the stretches Z-Anatomy has in another layer than the books.

ROUTES: "<Z-Anatomy object>#<line>" -> {'way': [...], 'on': {...}, 'r': ...}
   way  points (x, y, z) in metres, app axes, in the order the source draws the line; 'start' / 'end' in front of or behind
        them when the new course goes right to that end of the line (it then joins its parent there; where no parent runs
        within 5 mm of that point, the end is free). They were read off horizontal cross sections of this
        model (bones, muscles, ligaments, nerves) at the heights given, so that the vessel has the neighbours the books
        name. planes.py settles the line afterwards, so a point need not be exact to the millimetre.
   on   an end that joins its parent vessel at another place than in the source: 'start' or 'end' -> a point near it
   r    a widest radius for the whole line (metres)
THROUGH: "<object>" or "<object>#<line>" -> muscles (or a joint capsule) it may run inside, because the books have it enter
   or pierce them, or '*' for all; (muscle, height, height) = only there. Every other one is kept clear.
ORDER: "<object>" or "<object>#<line>" -> {'skin': the direction to the skin ('bone' = away from the nearest bone, or a
   vector), 'over': muscles it runs on the skin side of ('*' = all), 'under': muscles it runs on the bone side of, 'but':
   muscles that '*' does not mean, 'y': the heights this holds for}. A tendon counts as its muscle.
BESIDE: textbook relations the check measures on the finished vessels:
   (vessel, (height, height), vessel / bone / muscle / ligament / nerve, at most this many mm from centre line to centre
   line or to the surface, the relation)
ROWS: the order in which the structures of a place lie: (('y', height) = the plane it is read in, the direction, the
   structures in that order, the relation)
BENDS: where a vessel turns sharply by nature: ("<object>" or "<object>#<line>", place, within this many mm, the degrees it
   may turn from the 6 mm before a point to the 6 mm after it, the reason). Everywhere else planes.py smooths a line that
   turns more than 35 degrees, unless Z-Anatomy's own line does so there.
EXCEPT: what the check accepts: (vessel, structure) with the reason beside it.

The relations: Y Hà Nội, "Mạch máu chi trên và mạch máu chi dưới" (testyhoc.vn), 2.1.1 to 2.1.9; Gray's 1918 through
Wikipedia; TeachMeAnatomy; VTT pages 173 to 176 ("các tĩnh mạch sâu chạy kèm theo các ĐM cùng tên")."""

ROUTES = {
    # ---------------------------------------------------------------- belly wall
    # up under the skin from the groin to the navel in one gentle line
    'Superficial epigastric vein.r#0': {'way': [(-.0268, .9640, .1058), (-.0290, .9500, .1030), (-.0332, .9370, .0980), (-.0378, .9245, .0910), (-.0410, .9113, .0849)]},
    # ---------------------------------------------------------------- thigh
    # past the cord, a hand's breadth below the groin: its own course in the source, on adductor longus. (The rule that lays
    # a vein of the skin on every muscle had drawn it 12 mm forward there, onto the cord; ORDER leaves the cord out now.)
    'Great saphenous vein.r#0': {'way': [(-.0367, .7035, .0333), (-.0364, .7120, .0345), (-.0362, .7218, .0360), (-.0361, .7304, .0373), (-.0359, .7390, .0387),
                                         (-.0355, .7487, .0401), (-.0347, .7607, .0418)]},
    # through the opening in adductor magnus, between its two parts, to the back of the femur; then close to the bone,
    # the capsule and popliteus: "ở trước, từ trên xuống dưới: diện khoeo xương đùi, bao khớp gối và cơ khoeo" (Y Hà Nội)
    # In the groin it lies in front of pectineus with the deep femoral vein in between (Gray's: "in front of the pectineus,
    # from which it is separated by the femoral vein and profunda vessels"), so there it is set 4 mm forward
    'Femoral artery.r#0': {'way': [
        (-.0505, .8560, .0490), (-.0560, .8480, .0515), (-.0612, .8400, .0525), (-.0655, .8320, .0502), (-.0682, .8240, .0465), (-.0708, .8120, .0415), (-.0728, .8000, .0382)]},
    'Femoral artery.r#0+': {'way': [(-.0582, .5720, -.0064), (-.0600, .5627, -.0134), 'end']},
    'Popliteal artery.r#0': {'way': [
        'start', (-.0600, .5627, -.0134), (-.0618, .5550, -.0190), (-.0660, .5400, -.0262), (-.0715, .5200, -.0315),
        (-.0742, .5000, -.0340), (-.0748, .4800, -.0390), (-.0758, .4700, -.0440), (-.0765, .4590, -.0498), (-.0769, .4510, -.0529),
        (-.0775, .4430, -.0551), (-.0780, .4350, -.0567), (-.0789, .4270, -.0584), (-.0797, .4190, -.0605), (-.0809, .4110, -.0618),
        (-.0830, .4030, -.0615), (-.0858, .3950, -.0600), (-.0890, .3870, -.0568), (-.0934, .3790, -.0520), (-.0955, .3744, -.0502), 'end']},
    # behind the artery, between it and the tibial nerve, a little lateral above the knee: "tĩnh mạch khoeo ở sau và ngoài
    # động mạch, thần kinh chày ở sau và ngoài tĩnh mạch" (Y Hà Nội); medial to it at its beginning (Gray's). At the joint
    # line the three lie one behind the other between the heads of gastrocnemius; below it the nerve crosses to the inner side
    'Femoral vein.r#0': {'way': ['start', (-.0652, .5685, -.0140), (-.0655, .5800, -.0060)]},
    'Popliteal vein.r#0': {'way': [
        'start', (-.0825, .4091, -.0674), (-.0827, .4190, -.0655), (-.0819, .4270, -.0634), (-.0804, .4350, -.0621), (-.0793, .4430, -.0608),
        (-.0783, .4510, -.0590), (-.0776, .4590, -.0564), (-.0779, .4670, -.0525), (-.0786, .4750, -.0480), (-.0790, .4830, -.0438), (-.0795, .5000, -.0380),
        (-.0775, .5200, -.0345), (-.0718, .5400, -.0295), (-.0664, .5550, -.0240), (-.0652, .5685, -.0140), 'end']},
    # "Động mạch đi xuống ... trên bề mặt của cơ lược và cơ khép ngắn ...; từ đây, nó đi xuống trong khe giữa cơ khép dài và
    # cơ khép lớn" (Y Hà Nội); its last branch pierces adductor magnus
    'Deep femoral artery.r#0': {'way': [(-.0875, .7000, .0003), (-.0840, .6700, -.0020), (-.0802, .6400, -.0048), (-.0786, .6200, -.0060), (-.0774, .6040, -.0085)]},
    # in front of its artery, behind adductor longus (Z-Anatomy runs it down the middle of vastus medialis)
    'Deep femoral vein.r#0': {'way': [
        'start', (-.0735, .5960, -.0030), (-.0738, .6100, -.0024), (-.0755, .6400, -.0013), (-.0780, .6700, .0022),
        (-.0815, .7000, .0075), (-.0880, .7300, .0088), (-.0895, .7600, .0125), (-.0885, .7800, .0168),
        (-.0868, .8000, .0205), (-.0840, .8120, .0245), (-.0777, .8235, .0310), (-.0730, .8290, .0362), (-.0675, .8330, .0415),
        (-.0610, .8362, .0465), (-.0550, .8385, .0490), 'end']},
    # "chạy ra ngoài ở sau cơ thẳng đùi" (Y Hà Nội), in front of iliopsoas; the descending branch "chạy xuống ở sau cơ thẳng
    # đùi", along the front border of vastus lateralis, and joins the knee's network inside that muscle
    'Lateral circumflex femoral artery.r#0': {'way': ['start', (-.0740, .8309, .0258), (-.0825, .8300, .0270), (-.0912, .8285, .0217), (-.0962, .8262, .0125), (-.1035, .8210, .0062)]},
    'Lateral circumflex femoral veins.r#0': {'way': [(-.1042, .8252, .0070), (-.0985, .8290, .0125), (-.0932, .8325, .0210), (-.0860, .8370, .0278), (-.0735, .8425, .0332), (-.0625, .8468, .0364), (-.0520, .8500, .0400)]},
    'Descending branch of lateral circumflex femoral artery#0': {'on': {'start': (-.0962, .8262, .0125)}, 'way': [
        'start', (-.0962, .8262, .0125), (-.0985, .8180, .0072), (-.1090, .8000, .0058), (-.1205, .7800, .0113), (-.1245, .7600, .0172),
        (-.1290, .7300, .0235), (-.1315, .7000, .0322), (-.1305, .6700, .0352), (-.1275, .6400, .0362), (-.1225, .6000, .0345),
        (-.1170, .5800, .0335), (-.1135, .5600, .0325), (-.1095, .5400, .0288), (-.1100, .5250, .0200), (-.1125, .5120, .0080)]},
    # "chạy vòng ra sau quanh xương đùi ở giữa cơ thắt lưng - chậu và cơ lược", its deep branch "ở trước cơ vuông đùi" (Y Hà
    # Nội); "between the pectineus and psoas major, then between the obturator externus and adductor brevis" (Gray's). Its
    # vein goes with it, then on upwards between psoas major and pectineus and over the upper outer border of pectineus,
    # behind the femoral nerve and artery, to the femoral vein (Z-Anatomy runs it through pectineus)
    'Medial circumflex femoral artery.r#0': {'way': [
        'start', (-.0718, .8336, .0279), (-.0680, .8290, .0272), (-.0625, .8230, .0225), (-.0610, .8180, .0120), (-.0630, .8130, .0000),
        (-.0665, .8112, -.0110), (-.0720, .8125, -.0195), (-.0770, .8190, -.0238), (-.0815, .8290, -.0278), (-.0870, .8360, -.0288),
        (-.0925, .8415, -.0297), (-.0970, .8480, -.0282), (-.1001, .8537, -.0234)]},
    'Medial circumflex femoral veins.r#0': {'on': {'end': (-.0440, .8520, .0480)}, 'way': [
        (-.1021, .8613, -.0220), (-.0990, .8545, -.0262), (-.0935, .8450, -.0302), (-.0880, .8392, -.0292), (-.0828, .8325, -.0282), (-.0780, .8232, -.0258),
        (-.0735, .8160, -.0220), (-.0680, .8142, -.0130), (-.0645, .8155, -.0010), (-.0622, .8205, .0115), (-.0632, .8262, .0222),
        (-.0645, .8325, .0265), (-.0654, .8380, .0293), (-.0656, .8433, .0312), (-.0655, .8480, .0323), (-.0645, .8517, .0342),
        (-.0618, .8543, .0370), (-.0578, .8552, .0398), (-.0530, .8545, .0420), (-.0480, .8530, .0448), 'end']},
    # ---------------------------------------------------------------- knee
    # "dưới mặt sâu của các cơ và dây chằng quanh khớp: các động mạch gối trên vòng quanh xương đùi ở trên các lồi cầu, các
    # động mạch gối dưới vòng quanh đầu trên xương chày" (Y Hà Nội)
    'Superior medial genicular artery.r#2': {'way': ['start', (-.0745, .5059, -.0345), (-.0655, .5030, -.0300), (-.0555, .4975, -.0212), (-.0535, .4900, -.0130), (-.0570, .4800, -.0010), (-.0580, .4680, .0050)]},
    'Inferior medial genicular artery.r#0': {'on': {'end': (-.0778, .4370, -.0590)}, 'way': [
        (-.0590, .4110, -.0050), (-.0500, .4080, -.0180), (-.0425, .4062, -.0310), (-.0425, .4060, -.0440), (-.0465, .4065, -.0508),
        (-.0525, .4060, -.0548), (-.0585, .4058, -.0580), (-.0640, .4068, -.0603), (-.0690, .4095, -.0614), (-.0728, .4145, -.0619),
        (-.0752, .4220, -.0618), (-.0768, .4300, -.0605), (-.0778, .4370, -.0590), 'end']},
    'Inferior lateral genicular artery.r#0': {'on': {'start': (-.0785, .4320, -.0600)}, 'way': [
        'start', (-.0785, .4320, -.0600), (-.0865, .4325, -.0580), (-.0960, .4305, -.0555), (-.1085, .4275, -.0480), (-.1150, .4268, -.0360),
        (-.1160, .4280, -.0230), (-.1135, .4315, -.0100), (-.1085, .4375, .0005)]},
    # with the inferior medial genicular artery, below the joint (Z-Anatomy runs it through the capsule and the medial meniscus)
    'Genicular veins.r#1': {'way': [
        'start', (-.0785, .4390, -.0618), (-.0755, .4305, -.0622), (-.0729, .4228, -.0630), (-.0706, .4160, -.0631), (-.0674, .4118, -.0624),
        (-.0632, .4092, -.0612), (-.0578, .4082, -.0590), (-.0518, .4084, -.0560), (-.0456, .4088, -.0520), (-.0410, .4084, -.0445), (-.0408, .4086, -.0310)]},
    'Genicular veins.r#2': {'way': ['start', (-.0792, .4440, -.0606), (-.0870, .4378, -.0595), (-.0970, .4355, -.0570), (-.1095, .4325, -.0495), (-.1165, .4315, -.0370), (-.1178, .4322, -.0230), (-.1165, .4330, -.0090)]},
    'Genicular veins.r#3': {'way': ['start', (-.0800, .5070, -.0365), (-.0880, .5030, -.0340), (-.0960, .4990, -.0325), (-.1060, .4945, -.0275)]},
    # ---------------------------------------------------------------- lower leg, front
    # on the front of the interosseous membrane beside the deep fibular nerve, between tibialis anterior and extensor
    # digitorum longus, lower down extensor hallucis longus; on the front of the tibia in the lower third; the tendon of
    # extensor hallucis longus crosses it at the ankle (Y Hà Nội). It comes to the front through the opening the membrane
    # has at its upper end
    'Anterior tibial artery.r#0': {'way': [
        'start', (-.0800, .0850, -.0148), (-.0808, .0960, -.0172), (-.0835, .1080, -.0195), (-.0862, .1200, -.0218), (-.0895, .1350, -.0262),
        (-.0930, .1500, -.0310), (-.0955, .1700, -.0336), (-.0955, .2000, -.0344), (-.0950, .2200, -.0333), (-.0945, .2500, -.0291),
        (-.0962, .2700, -.0275), (-.0970, .2900, -.0265), (-.0975, .3100, -.0262), (-.0990, .3300, -.0268), (-.1010, .3450, -.0280),
        (-.1030, .3550, -.0292), (-.1042, .3640, -.0318), (-.1035, .3710, -.0355), (-.1012, .3760, -.0418), (-.0975, .3792, -.0475), (-.0922, .3812, -.0532), 'end'],
        'on': {'end': (-.0922, .3812, -.0532)}},
    'Anterior tibial veins.r#0': {'way': [
        (-.0935, .1300, -.0262), (-.0988, .1500, -.0296), (-.1005, .1700, -.0325), (-.1002, .2000, -.0330), (-.1003, .2200, -.0312), (-.1008, .2500, -.0283),
        (-.1003, .2700, -.0276), (-.1003, .2900, -.0280), (-.1012, .3100, -.0280), (-.1032, .3300, -.0288), (-.1045, .3450, -.0303), (-.1060, .3560, -.0318),
        (-.1040, .3650, -.0355), (-.0995, .3695, -.0398), (-.0945, .3725, -.0445), (-.0894, .3755, -.0494), (-.0869, .3790, -.0526),
        (-.0837, .3870, -.0595), (-.0823, .3950, -.0646), (-.0822, .4030, -.0672), (-.0825, .4091, -.0674), 'end']},
    'Dorsalis pedis artery.r#0': {'way': [(-.0800, .0700, .0125), (-.0818, .0752, .0000), (-.0815, .0790, -.0080), (-.0800, .0850, -.0148), 'end']},
    # ---------------------------------------------------------------- lower leg, back
    # behind tibialis posterior, then flexor digitorum longus, in front of soleus, the tibial nerve lateral to it (Y Hà
    # Nội); its vein between it and the nerve, the order the books teach behind the medial malleolus (tibialis posterior,
    # flexor digitorum longus, artery, vein, nerve, flexor hallucis longus). It ends "ở điểm cách đều mắt cá trong và củ gót
    # trong", beneath abductor hallucis, on the skin side of the flexor tendons (Z-Anatomy runs it on their bone side)
    'Posterior tibial artery.r#0': {'way': [
        'start', (-.0955, .3744, -.0502), (-.0963, .3710, -.0497), (-.0958, .3630, -.0495), (-.0936, .3550, -.0493), (-.0916, .3470, -.0480),
        (-.0897, .3390, -.0465), (-.0871, .3310, -.0456), (-.0845, .3230, -.0450), (-.0823, .3150, -.0447), (-.0806, .3070, -.0449), (-.0793, .2990, -.0456), (-.0765, .2700, -.0470),
        (-.0752, .2500, -.0478), (-.0735, .2200, -.0530), (-.0728, .2000, -.0545), (-.0702, .1700, -.0580), (-.0678, .1500, -.0602),
        (-.0640, .1200, -.0618), (-.0636, .1050, -.0612), (-.0615, .0980, -.0625), (-.0598, .0880, -.0626), (-.0580, .0780, -.0622), (-.0566, .0680, -.0632),
        (-.0556, .0600, -.0642), (-.0563, .0520, -.0632), (-.0583, .0450, -.0600), (-.0597, .0415, -.0560), 'end']},
    'Posterior tibial veins.r#0': {'way': [
        'start', (-.0592, .0405, -.0592), (-.0585, .0450, -.0626), (-.0572, .0520, -.0660), (-.0576, .0600, -.0672), (-.0592, .0680, -.0662),
        (-.0614, .0780, -.0648), (-.0636, .0880, -.0648), (-.0650, .0980, -.0648), (-.0660, .1050, -.0632), (-.0682, .1200, -.0615), (-.0727, .1500, -.0600), (-.0752, .1700, -.0583), (-.0772, .2000, -.0550),
        (-.0778, .2200, -.0535), (-.0808, .2500, -.0485), (-.0815, .2700, -.0465), (-.0847, .2990, -.0475), (-.0858, .3070, -.0476), (-.0876, .3150, -.0472), (-.0899, .3230, -.0470),
        (-.0927, .3310, -.0474), (-.0954, .3390, -.0474), (-.0971, .3470, -.0464), (-.0970, .3550, -.0446), (-.0950, .3630, -.0438), (-.0917, .3710, -.0462), (-.0894, .3755, -.0494), 'end'],
        'on': {'end': (-.0894, .3755, -.0494)}},
    # "đi chếch ra ngoài tới xương mác rồi đi xuống, lúc đầu giữa cơ chày sau và cơ gấp ngón cái dài, sau đó dưới sự che phủ của
    # cơ gấp ngón cái dài", then behind the lower tibiofibular joint (Y Hà Nội); Z-Anatomy runs it behind that muscle, in soleus
    'Fibular artery.r#0': {'way': [
        'start', (-.0955, .3744, -.0502), (-.0985, .3640, -.0487), (-.1000, .3560, -.0485), (-.1012, .3450, -.0485), (-.1013, .3100, -.0484), (-.1012, .2900, -.0450),
        (-.1000, .2700, -.0432), (-.0992, .2500, -.0425), (-.0968, .2200, -.0408), (-.0950, .2000, -.0402), (-.0928, .1700, -.0408),
        (-.0936, .1500, -.0408), (-.0928, .1350, -.0440), (-.0925, .1200, -.0480), (-.0918, .1050, -.0590), (-.0918, .0900, -.0640)]},
    # its perforating branch: "xuyên qua màng gian cốt ở trên mắt cá ngoài khoảng 5 cm để đi vào ngăn mạc cẳng chân trước"
    'Fibular artery.r#1': {'on': {'start': (-.0925, .1200, -.0480)}, 'way': [
        'start', (-.0925, .1200, -.0480), (-.0945, .1130, -.0435), (-.0962, .1065, -.0365), (-.0985, .0980, -.0285), (-.1005, .0880, -.0235), 'end']},
    'Fibular artery.r#3': {'way': ['start', (-.0934, .1450, -.0415), (-.0955, .1380, -.0600), (-.1000, .1250, -.0630), 'end']},
    'Fibular artery.r#4': {'way': ['start', (-.0934, .1780, -.0405), (-.0975, .1720, -.0570), (-.1045, .1560, -.0600), (-.1080, .1380, -.0500), 'end']},
    'Fibular veins.r#0': {'r': .0016, 'way': [
        (-.0875, .0900, -.0655), (-.0882, .1050, -.0625), (-.0898, .1200, -.0535), (-.0905, .1350, -.0498), (-.0915, .1500, -.0456), (-.0888, .1700, -.0432),
        (-.0905, .2000, -.0428), (-.0925, .2200, -.0425), (-.0953, .2500, -.0430), (-.0950, .2700, -.0448), (-.0970, .2900, -.0490), (-.0990, .3100, -.0528),
        (-.0985, .3300, -.0530), (-.0975, .3450, -.0515), (-.0955, .3560, -.0468), 'end'], 'on': {'end': (-.0955, .3580, -.0455)}},
    # ---------------------------------------------------------------- foot
    # "lúc đầu động mạch nằm giữa xương gót và cơ giạng ngón cái, sau đó giữa cơ gấp các ngón chân ngắn và cơ vuông gan chân"
    'Lateral plantar artery.r#0': {'way': [
        'start', (-.0597, .0415, -.0560), (-.0602, .0370, -.0508), (-.0628, .0335, -.0452), (-.0670, .0310, -.0388), (-.0702, .0292, -.0335),
        (-.0738, .0260, -.0285), (-.0790, .0242, -.0252), (-.0870, .0230, -.0222), (-.0950, .0215, -.0180), (-.1033, .0206, -.0113), 'end']},
    'Lateral plantar veins.r#0': {'way': [
        'start', (-.1023, .0157, -.0111), (-.0940, .0200, -.0155), (-.0860, .0222, -.0195), (-.0775, .0236, -.0225), (-.0722, .0256, -.0258), (-.0688, .0282, -.0312),
        (-.0655, .0300, -.0372), (-.0615, .0320, -.0448), (-.0598, .0355, -.0528), (-.0592, .0405, -.0592), 'end']},
    # "lúc đầu nó được che phủ bởi cơ giạng ngón cái, sau đó đi giữa cơ này và cơ gấp các ngón chân ngắn" (Y Hà Nội), "dọc theo
    # phía trong gân gấp ngón chân cái dài" (VTT p.176), on the inner side of its nerve. Z-Anatomy keeps it above abductor
    # hallucis, against the bones, all the way to the toe. Its superficial branch goes on in that cleft and then between
    # abductor hallucis and flexor hallucis brevis to the inner border of the great toe
    'Medial plantar artery.r#0': {'way': [
        'start', (-.0673, .0363, .0095), (-.0671, .0378, .0050), (-.0664, .0383, .0000), (-.0652, .0383, -.0050), (-.0640, .0381, -.0095),
        (-.0631, .0376, -.0145), (-.0630, .0373, -.0220), (-.0618, .0369, -.0290), (-.0601, .0366, -.0360),
        (-.0588, .0362, -.0430), (-.0588, .0382, -.0505), (-.0597, .0415, -.0560), 'end']},
    'Superficial branch of medial plantar artery.r#0': {'way': [
        (-.0625, .0298, .0554), (-.0630, .0297, .0500), (-.0634, .0290, .0440), (-.0637, .0285, .0370), (-.0640, .0286, .0310), (-.0645, .0299, .0255),
        (-.0652, .0318, .0205), (-.0662, .0335, .0160), (-.0671, .0350, .0125), (-.0673, .0363, .0095), 'end']},
    'Medial plantar veins.r#0': {'way': [
        (-.0610, .0272, .0552), (-.0628, .0266, .0450), (-.0632, .0262, .0370), (-.0628, .0269, .0300), (-.0637, .0284, .0250), (-.0648, .0299, .0200),
        (-.0661, .0317, .0150), (-.0670, .0340, .0100), (-.0665, .0358, .0045), (-.0655, .0366, -.0020), (-.0651, .0362, -.0085),
        (-.0652, .0355, -.0145), (-.0652, .0348, -.0220), (-.0640, .0342, -.0290), (-.0622, .0337, -.0360),
        (-.0608, .0332, -.0435), (-.0598, .0355, -.0528), (-.0592, .0405, -.0592), 'end']},
    # The deep arch of the sole. Z-Anatomy has it across the bases of the metatarsals, where the long plantar ligament ends on
    # them and the oblique head of adductor hallucis arises: there is no way between the two. Measured on 20 feet it crosses
    # the fourth metatarsal 18.6 +- 4.1 mm in front of its joint with the tarsus, the third 21.0 +- 3.3 mm, the second 23.0 +-
    # 3.4 mm, and lies 2.8, 2.2 and 0.5 mm beneath their lower surface (J Foot Ankle Res 2018; 11: 57, doi
    # 10.1186/s13047-018-0300-3); "in the middle third of the foot in all specimens" (Clin Anat 2005; 18: 434, doi
    # 10.1002/ca.20126). From the end of the lateral plantar artery it runs forward beneath the base of the fifth metatarsal,
    # turns inwards across the fourth, third and second metatarsal, on the interossei and above the oblique head of adductor
    # hallucis, and meets the deep plantar artery at the hind end of the first space, close under the second metatarsal
    # (check() below measures it against those numbers). From there Z-Anatomy's line goes on to the medial plantar artery:
    # back along the base of the first metatarsal, beneath the tendon of fibularis longus, to where it ran.
    'Plantar arch.r#0': {'way': [
        (-.1022, .0221, -.0071), (-.1023, .0228, -.0028), (-.1029, .0249, .0027), (-.1046, .0246, .0060), (-.1062, .0245, .0090), (-.1070, .0245, .0110),
        (-.1073, .0256, .0160), (-.1067, .0271, .0210), (-.1043, .0301, .0271), (-.1012, .0344, .0327), (-.0962, .0379, .0341), (-.0912, .0430, .0359),
        (-.0872, .0444, .0356), (-.0852, .0448, .0334), (-.0838, .0432, .0306), (-.0828, .0412, .0275), (-.0822, .0394, .0248), (-.0818, .0383, .0225),
        (-.0806, .0360, .0175), (-.0790, .0357, .0123)]},
    # the deep plantar artery comes down through the hind end of the first space and meets the arch beneath it
    'Deep plantar artery.r#0': {'way': ['start', (-.0872, .0444, .0356), (-.0854, .0466, .0346), (-.0836, .0494, .0326), (-.0827, .0517, .0331)]},
    # the four plantar metatarsal arteries leave the arch where it now crosses their spaces, and three of their branches
    # that go up between the bones leave it at the hind end of their space
    'Plantar metatarsal arteries.r#0': {'way': ['start', (-.0872, .0444, .0356), (-.0860, .0412, .0386), (-.0846, .0366, .0425)]},
    'Plantar metatarsal arteries.r#1': {'way': ['start', (-.1012, .0344, .0327), (-.0995, .0329, .0419)]},
    'Plantar metatarsal arteries.r#2': {'way': ['start', (-.1067, .0271, .0210), (-.1066, .0280, .0310)]},
    'Plantar metatarsal arteries.r#3': {'way': ['start', (-.1070, .0245, .0110), (-.1102, .0230, .0198)]},
    'Perforating branches of plantar metatarsal arteries.r#4': {'way': ['start', (-.1043, .0301, .0271), (-.1045, .0376, .0297)]},
    'Perforating branches of plantar metatarsal arteries.r#2': {'way': ['start', (-.0962, .0379, .0341), (-.0974, .0396, .0388)]},
    'Perforating branches of plantar metatarsal arteries.r#6': {'way': ['start', (-.1046, .0246, .0060), (-.1061, .0265, .0117)]},
    # The venous arch runs with the arterial one ("các tĩnh mạch sâu chạy kèm theo các ĐM cùng tên", VTT), on its sole side:
    # there is room for it there all along, and the plantar metatarsal veins, which come from the front and from below, end in
    # it beneath the places where their arteries leave the arch. Behind the first space it lies on the inner side of the
    # artery, as it did, and goes on to the medial plantar veins.
    'Plantar venous arch.r#0': {'way': [
        (-.0797, .0357, .0053), (-.0788, .0364, .0160), (-.0798, .0370, .0210), (-.0816, .0374, .0248), (-.0829, .0388, .0276), (-.0839, .0408, .0306),
        (-.0853, .0424, .0333), (-.0872, .0420, .0355), (-.0912, .0406, .0358), (-.0962, .0355, .0340), (-.1012, .0320, .0325), (-.1043, .0277, .0270),
        (-.1066, .0248, .0210), (-.1071, .0233, .0160), (-.1068, .0222, .0110), (-.1045, .0223, .0060), (-.1029, .0225, .0027), (-.1025, .0205, -.0028),
        (-.1024, .0194, -.0071), (-.10232, .01797, -.01111), 'end']},
    'Plantar metatarsal veins.r#0': {'way': [(-.0831, .0361, .0425), (-.0844, .0386, .0390), (-.0859, .0406, .0368), (-.0872, .0420, .0355), 'end']},
    'Plantar metatarsal veins.r#1': {'way': [(-.0992, .0303, .0396), (-.1000, .0313, .0356), (-.1012, .0320, .0325), 'end']},
    'Plantar metatarsal veins.r#2': {'way': [(-.1059, .0263, .0294), (-.1062, .0256, .0250), (-.1066, .0248, .0210), 'end']},
    'Plantar metatarsal veins.r#3': {'way': [(-.1102, .0207, .0220), (-.1088, .0214, .0165), (-.1068, .0222, .0110), 'end']},
    # three veins that go up between the bones with those branches (the source has them among the intercapitular veins)
    # left the plantar metatarsal veins where these ended in the arch: they leave the arch now, and pass the artery in front
    # of it (the last one on its inner side)
    'Intercapitular veins of foot.r#4': {'way': ['start', (-.0962, .0355, .0340), (-.0973, .0365, .0367)]},
    'Intercapitular veins of foot.r#6': {'way': ['start', (-.1043, .0277, .0270), (-.1046, .0315, .0296), (-.1047, .0359, .0308)]},
    'Intercapitular veins of foot.r#7': {'way': ['start', (-.1045, .0223, .0060), (-.1030, .0248, .0072), (-.1024, .0276, .0086), (-.1057, .0290, .0134)]},
    # ---------------------------------------------------------------- buttock
    # "đi qua khuyết ngồi lớn tới vùng mông" below piriformis; "đi xuống giữa mấu chuyển lớn và củ ngồi cùng với các thần kinh
    # ngồi và bì đùi sau, ở trước cơ mông lớn, tới tận phần trên của đùi" (Y Hà Nội), medial to the sciatic nerve, over the
    # upper border of the sacrospinous ligament: the artery on it, the vein between the sciatic nerve and the inferior gluteal one
    'Inferior gluteal artery.r#0': {'way': [
        (-.0405, .9000, -.0315), (-.0414, .8915, -.0360), (-.0407, .8860, -.0388), (-.0405, .8815, -.0425), (-.0413, .8776, -.0454), (-.0430, .8755, -.0477),
        (-.0445, .8743, -.0504), (-.0452, .8726, -.0529), (-.0452, .8696, -.0570), (-.0456, .8661, -.0605), (-.0462, .8620, -.0640), (-.0480, .8480, -.0680),
        (-.0520, .8300, -.0688), (-.0553, .8180, -.0660), (-.0575, .8090, -.0640), 'end']},
    'Inferior gluteal veins.r#0': {'way': [
        'start', (-.0535, .8090, -.0655), (-.0515, .8180, -.0675), (-.0482, .8300, -.0702), (-.0442, .8480, -.0695), (-.0428, .8602, -.0668), (-.0422, .8655, -.0632),
        (-.0420, .8708, -.0582), (-.0431, .8752, -.0558), (-.0439, .8783, -.0549), (-.0439, .8806, -.0533), (-.0421, .8822, -.0501), (-.0404, .8834, -.0466), (-.0394, .8858, -.0434),
        (-.0387, .8885, -.0413), (-.0372, .9000, -.0345)]},
    # the deep branch "đi giữa các cơ mông nhỡ và nhỏ" with the superior gluteal nerve
    'Superior gluteal artery.r#3': {'way': ['start', (-.0622, .9178, -.0527), (-.0672, .9225, -.0445), (-.0745, .9310, -.0388), (-.0800, .9420, -.0362), (-.0850, .9549, -.0335), 'end']},
    'Superior gluteal artery.r#4': {'way': ['start', (-.0622, .9178, -.0527), (-.0690, .9180, -.0440), (-.0780, .9190, -.0396), (-.0850, .9180, -.0390), 'end']},
    # its trunk meets that of the inferior gluteal veins a little below the internal iliac vein (Z-Anatomy ends it in a hook)
    'Superior gluteal veins.r#0': {'on': {'end': (-.0270, .9385, -.0148)}, 'way': [(-.0283, .9298, -.0254), (-.0281, .9330, -.0224), (-.0276, .9360, -.0186), 'end']},
    'Superior gluteal veins.r#3': {'way': ['start', (-.0835, .9545, -.0362), (-.0780, .9410, -.0395), (-.0725, .9300, -.0420), (-.0650, .9210, -.0480), (-.0599, .9158, -.0539), 'end']},
    'Superior gluteal veins.r#4': {'way': ['start', (-.0845, .9150, -.0400), (-.0770, .9155, -.0408), (-.0680, .9150, -.0460), (-.0599, .9158, -.0539), 'end']},
}

THROUGH = {
    # "descends in the substance of the vastus medialis" (Gray's, of the descending genicular artery's articular branch)
    'Superior medial genicular artery.r#0': ['vastus_medialis'],
    'Superior medial genicular artery.r#1': ['vastus_medialis'],
    'Superior medial genicular artery.r#2': ['vastus_medialis'],                  # (deep to it, on the bone, where the muscle lies on the bone)
    'Genicular veins.r': ['vastus_medialis', 'vastus_lateralis', 'tibialis_anterior'],
    'Patellar anastomosis.r': ['tibialis_anterior', 'vastus_lateralis', 'vastus_medialis'],   # (the recurrent artery "ascends in the tibialis anterior")
    'Deep femoral artery.r': ['adductor_magnus'],                                 # its end, the fourth perforating artery
    'Lateral circumflex femoral artery.r': ['vastus_lateralis', 'vastus_intermedius'],        # "xuyên qua cơ rộng ngoài"
    'Lateral circumflex femoral veins.r': ['vastus_lateralis', 'vastus_intermedius'],
    'Descending branch of lateral circumflex femoral artery': ['vastus_lateralis'],           # "tiếp nối trong cơ này"
    # they pass beneath the tendinous arch between the two heads of soleus, where the model's muscle has no opening
    'Popliteal artery.r': [('soleus', .390, .362)], 'Posterior tibial artery.r': [('soleus', .390, .362)], 'Anterior tibial artery.r': [('soleus', .390, .362)],
    'Popliteal vein.r': [('soleus', .390, .362)], 'Posterior tibial veins.r': [('soleus', .390, .362)], 'Anterior tibial veins.r': [('soleus', .390, .362)],
    'built:circumflex_fibular_branch': ['soleus', 'fibularis_longus'],            # round the neck of the fibula, where both arise from the bone
    'built:perforating_arteries': '*',                                            # they pierce the adductors at the linea aspera
    'built:perforating_veins': '*',
    'Middle genicular artery.r': ['gastrocnemius', 'plantaris'],                  # (the sural arteries: they end in these muscles)
    'built:middle_genicular_artery': ['knee_capsule', 'oblique_popliteal', 'posterior_cruciate'],   # it pierces both to the cruciate ligaments
    'Fibular artery.r#3': '*', 'Fibular artery.r#4': '*',                         # muscular branches
    'Superior gluteal artery.r': ['gluteus_medius', 'gluteus_maximus', 'gluteus_minimus'],
    'Superior gluteal veins.r': ['gluteus_medius', 'gluteus_maximus', 'gluteus_minimus'],
    'Inferior gluteal artery.r#1': '*', 'Inferior gluteal artery.r#2': '*',       # muscular branches
    'Inferior gluteal veins.r#1': '*', 'Inferior gluteal veins.r#2': '*',
    'Obturator artery.r': ['obturator_externus', 'obturator_internus'],
    'Perforating branches of plantar metatarsal arteries.r': ['dorsal_interossei', 'plantar_interossei'],
    'Plantar metatarsal arteries.r': ['dorsal_interossei', 'plantar_interossei'],
    'Dorsal metatarsal arteries.r': ['dorsal_interossei'],
    'Deep plantar artery.r': ['dorsal_interossei'],                               # "giữa hai đầu cơ gian cốt mu chân thứ nhất"
    'Intercapitular veins of foot.r': '*',                                        # (from the sole to the back of the foot between the metatarsal heads)
}

# the back of the foot looks up, forward and a little to the side; the sole looks down
BACK, SOLE = (-.15, .94, .30), (0.0, -1.0, 0.0)
EXTENSORS = ['extensor_digitorum_longus', 'extensor_digitorum_brevis', 'extensor_hallucis_longus', 'extensor_hallucis_brevis', 'fibularis_tertius', 'tibialis_anterior']
INTEROSSEI = ['dorsal_interossei', 'plantar_interossei']
FLEXORS = ['flexor_digitorum_longus', 'flexor_digitorum_brevis', 'quadratus_plantae', 'lumbricals', 'adductor_hallucis', 'flexor_hallucis_longus']

ORDER = {
    # under the skin, so on everything: "các tĩnh mạch nông: nằm trong lớp mỡ dưới da" (VTT, Y Hà Nội)
    'Great saphenous vein.r': {'skin': 'bone', 'over': '*', 'but': ['cremaster']},     # (the cord hangs down in front of the thigh, 6 to 12 mm from the vein: no muscle it runs on)
    'Small saphenous vein.r': {'skin': 'bone', 'over': '*', 'y': (0.0, .400)},     # (then it goes in between the heads of gastrocnemius)
    'Dorsal venous arch of foot.r': {'skin': BACK, 'over': '*'},
    'Dorsal metatarsal veins.r': {'skin': BACK, 'over': '*'},
    'Dorsal digital veins of foot.r': {'skin': BACK, 'over': EXTENSORS},
    'Superficial epigastric artery.r': {'skin': 'bone', 'over': '*'},
    'Superficial epigastric vein.r': {'skin': 'bone', 'over': '*'},
    'Superficial external pudendal artery.r': {'skin': 'bone', 'over': '*'},
    'External pudendal veins.r': {'skin': 'bone', 'over': '*'},
    # the back of the foot: on the bones and the dorsal interossei, beneath the tendons
    'Dorsalis pedis artery.r': {'skin': BACK, 'under': ['extensor_hallucis_brevis']},
    'Lateral tarsal artery.r': {'skin': BACK, 'under': ['extensor_digitorum_brevis', 'extensor_hallucis_brevis', 'extensor_digitorum_longus', 'fibularis_tertius']},
    'Arcuate artery.r': {'skin': BACK, 'under': EXTENSORS},
    'Dorsal metatarsal arteries.r': {'skin': BACK, 'over': INTEROSSEI, 'under': EXTENSORS},
    # the sole: the deep arch and its branches on the interossei, beneath the flexor tendons and adductor hallucis
    'Plantar arch.r': {'skin': SOLE, 'over': INTEROSSEI, 'under': FLEXORS},
    'Plantar venous arch.r': {'skin': SOLE, 'over': INTEROSSEI, 'under': FLEXORS},
    'Plantar metatarsal arteries.r': {'skin': SOLE, 'over': INTEROSSEI, 'under': FLEXORS},
    'Plantar metatarsal veins.r': {'skin': SOLE, 'over': INTEROSSEI, 'under': FLEXORS},
    'Plantar metatarsal veins.r#2': {'skin': SOLE, 'over': INTEROSSEI, 'under': [m for m in FLEXORS if m != 'adductor_hallucis']},     # (beside it)
    'Lateral plantar artery.r': {'skin': SOLE, 'over': ['quadratus_plantae', 'flexor_digitorum_longus'], 'under': ['flexor_digitorum_brevis', 'abductor_hallucis']},
    'Lateral plantar veins.r': {'skin': SOLE, 'over': ['quadratus_plantae', 'flexor_digitorum_longus'], 'under': ['flexor_digitorum_brevis', 'abductor_hallucis']},
}

BESIDE = [
    ('artery.anterior_tibial', (.350, .190), 'lig.interosseous_membrane_leg', 5.0, 'its upper two thirds run on the front of the interosseous membrane'),
    ('artery.anterior_tibial', (.360, .120), 'nerve.deep_fibular', 10.0, 'it runs with the deep fibular nerve'),
    ('vein.anterior_tibial', (.360, .130), 'artery.anterior_tibial', 12.0, 'a deep vein runs with the artery of its name'),
    ('artery.fibular', (.330, .130), 'fibula', 8.0, 'it runs down beside the fibula'),
    ('vein.fibular', (.340, .060), 'artery.fibular', 9.0, 'a deep vein runs with the artery of its name'),
    ('vein.posterior_tibial', (.360, .060), 'artery.posterior_tibial', 9.0, 'a deep vein runs with the artery of its name'),
    ('artery.posterior_tibial', (.340, .120), 'nerve.tibial', 14.0, 'it runs with the tibial nerve'),
    ('vein.popliteal', (.555, .400), 'artery.popliteal', 9.0, 'the vein lies on the artery'),
    ('vein.femoral', (.880, .570), 'artery.femoral', 16.0, 'the vein lies beside, then behind the artery'),
    ('vein.deep_femoral', (.815, .610), 'artery.deep_femoral', 12.0, 'a deep vein runs with the artery of its name'),
    ('Great saphenous vein.r#0', (.360, .095), 'nerve.saphenous', 8.0, 'the saphenous nerve runs with it down the leg'),
    ('vein.small_saphenous', (.260, .080), 'nerve.sural', 9.0, 'the sural nerve runs with it'),
]

OUT, IN, AHEAD = (-1, 0, 0), (1, 0, 0), (0, 0, 1)
# where a vessel turns sharply by nature
BENDS = [
    ('Genicular veins.r#1', (-.0674, .4089, -.0616), 12, 55, 'down behind the inner condyle of the tibia, then forward below it'),
    ('Plantar arch.r#0', (-.0872, .0444, .0356), 9, 110, 'the arch ends at the hind end of the first space, in the deep plantar artery; the line turns back there'),
    ('Plantar venous arch.r#0', (-.0872, .0420, .0355), 9, 110, 'it turns with the artery'),
]

ROWS = [
    (('y', .845), IN, ['nerve.femoral', 'artery.femoral', 'vein.femoral'], 'in the femoral triangle, from the outer to the inner side: nerve, artery, vein'),
    (('y', .780), IN, ['nerve.saphenous', 'artery.femoral'], 'the saphenous nerve enters the adductor canal on the outer side of the artery'),
    (('y', .640), IN, ['artery.femoral', 'nerve.saphenous'], 'in the adductor canal the saphenous nerve crosses the artery to its inner side'),
    (('y', .860), IN, ['nerve.sciatic', 'artery.inferior_gluteal'], 'the inferior gluteal vessels lie medial to the sciatic nerve'),
    (('y', .500), (.6, 0, .8), ['nerve.tibial', 'vein.popliteal', 'artery.popliteal'], 'in the back of the knee, from the skin inwards: nerve, vein, artery'),
    (('y', .443), AHEAD, ['nerve.tibial', 'vein.popliteal', 'artery.popliteal'], 'at the joint line the three lie one behind the other'),
    (('y', .400), OUT, ['nerve.tibial', 'vein.popliteal', 'artery.popliteal'], 'below the joint the nerve has crossed to the inner side'),
    (('y', .300), OUT, ['artery.posterior_tibial', 'nerve.tibial'], 'the tibial nerve has crossed the artery to its outer side'),
    (('y', .090), OUT, ['muscle.flexor_digitorum_longus', 'artery.posterior_tibial', 'vein.posterior_tibial', 'nerve.tibial', 'muscle.flexor_hallucis_longus'],
     'behind the medial malleolus: flexor digitorum longus, artery, vein, nerve, flexor hallucis longus'),
    (('y', .300), OUT, ['artery.anterior_tibial', 'nerve.deep_fibular'], 'the deep fibular nerve lies on the outer side of the artery'),
    (('z', .000), OUT, ['artery.dorsalis_pedis', 'nerve.deep_fibular'], 'on the foot the deep fibular nerve lies on the outer side of the artery'),
    (('z', -.010), OUT, ['artery.medial_plantar', 'nerve.medial_plantar'], 'the medial plantar nerve lies on the outer side of its artery'),
    (('z', -.018), OUT, ['nerve.lateral_plantar', 'artery.lateral_plantar'], 'the lateral plantar nerve lies on the inner side of its artery'),
    (('y', .120), OUT, ['muscle.calcaneal_tendon', 'vein.small_saphenous'], 'the small saphenous vein ascends on the outer side of the calcaneal tendon'),
    (('y', .085), AHEAD, ['tibia', 'vein.great_saphenous'], 'the great saphenous vein ascends in front of the medial malleolus'),
]

EXCEPT = []


# They lie on the ligaments and joint capsules, not in them. In the sole the vessels pass the ligament between the heads of
# the metatarsals and the ends of the long plantar ligament on their lower side; the inferior lateral genicular artery and
# its vein go beneath the fibular collateral ligament. The inferior gluteal vessels go round the upper border of the
# sacrospinous ligament.
BANDS = {'sacrospinous': None, 'sacrotuberous': None, 'deep_transverse_metatarsal': SOLE, 'long_plantar': SOLE, 'plantar_metatarsal': SOLE, 'plantar_tarsometatarsal': SOLE,
         ('Inferior lateral genicular artery.r#0', 'fibular_collateral'): IN}


# The deep plantar arch against the bones (J Foot Ankle Res 2018; 11: 57, 20 feet): for the second, third and fourth
# metatarsal, how far in front of the bone's joint with the tarsus the arch crosses it (mm, mean and standard deviation), and
# how far beneath the bone's lower surface it lies there
ARCH = {2: (23.0, 3.4, 0.5, 0.7), 3: (21.0, 3.3, 2.2, 1.5), 4: (18.6, 4.1, 2.8, 1.8)}


def check(world, lines):
    """What planes.py does not see: the deep plantar arch crosses the metatarsals where it was measured (within one standard
    deviation), and no further beneath them than two."""
    import numpy as np
    bad = []
    _, P, R, _ = lines['artery.deep_plantar_arch_r'][0]
    for k, (far, sd, deep, spread) in ARCH.items():
        name = f'metatarsal_{k}_r'
        mesh = world.bones.m.mesh(name)
        V = np.asarray(mesh.vertices)
        c = V.mean(0)
        u = np.linalg.svd(V - c, full_matrices=False)[2][0]
        u = u if u[2] > 0 else -u                                              # (along the bone, towards the toe)
        h = (V - c) @ u
        back = np.where(h < h.min() + 0.0035)[0]
        joint = h[back[np.asarray(mesh.vertex_normals)[back] @ u < -0.5]].mean()   # (its face for the tarsus looks back along it)
        side = np.cross(u, (0, 1, 0))
        along = (P - c) @ u
        on = np.where((along > joint - 0.005) & (along < h.max()))[0]
        i = on[np.abs((P[on] - c) @ side).argmin()]                            # (seen from the sole: where the arch passes the bone's middle line)
        d = (along[i] - joint) * 1000
        gap = (world.bones.m(name).closest(P[i:i + 1])[1][0] - R[i]) * 1000
        if abs(d - far) > sd:
            bad.append(f'artery.deep_plantar_arch crosses metatarsal {k} {d:.1f} mm in front of its joint with the tarsus (measured {far} +- {sd})')
        if gap > deep + 2 * spread:
            bad.append(f'artery.deep_plantar_arch lies {gap:.1f} mm beneath metatarsal {k} (measured {deep} +- {spread})')
    return bad

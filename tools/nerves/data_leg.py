"""Leg nerves: names, groups, facts and the muscles each supplies (phase H step 1b, 2026-12-18).

Vietnamese names (names only, no copied text). The VTT lecture's readable part stops before the lower limb, so the
names follow the agreement of other Vietnamese sources (the person's rule):
  D   "Đại cương hệ vận động" teaching notes (Google Docs 1UyL1z_B4wvU-beBczLLD_ZGSOi5Wznrf, sections on the gluteal
      region, thigh, leg and foot)
  LC  Long Châu, "Đám rối thần kinh thắt lưng là gì" (lumbar plexus branches)
  LCM Long Châu, "Tổn thương thần kinh mác" (thần kinh hông khoeo ngoài)
  VM  Vinmec, "Gây mê phẫu thuật và tổn thương thần kinh chi dưới"
  HP  Tạp chí Khoa học Sức khỏe (ĐH Y Dược Hải Phòng), popliteal sciatic block study (thần kinh hông to, gan bàn chân)
  APP the app's own checked names (content/lower_limb, content/pelvis entities)
A name with one source is kept as a label (person 2026-12-16: single-source VI names are fine as labels).

English facts, each from two independent sources that agree (ids in content/sources.json):
  uams-nerves-lower-limb (UAMS nerve tables), tma-lumbar-plexus, tma-sacral-plexus, tma-tibial-nerve,
  tma-common-fibular-nerve, tma-gluteal-muscles, tma-foot-muscles, and the Wikipedia article of each nerve (wp-...).
  YHN Y Hà Nội "Thần kinh chi dưới" (testyhoc.vn, read 2026-12-18): sural (thần kinh bắp chân), nhánh nối mác,
      thần kinh bì mu chân trung gian, and most of the names above.
"""


# the region (tools/nerves/build_content.py leg)
MID = 'lower_limb_nerves'
BONE_REGION = 'lower_limb'
MUSCLE_CARDS = ['content/lower_limb_muscles/cards.json']
TREE_LABEL = {'vi': 'Thần kinh chi dưới', 'en': 'Nerves of the lower limb'}
REGION_NODE = ('n_lower_limb', {'vi': 'Chi dưới', 'en': 'Lower limb'})
AFTER = ('lower_limb_muscles', 'lower_limb_ligaments')
GROUP_HOME = 'hip'
TIPS_CHECKED = ['wp-anatomy-mnemonics', 'tma-lumbar-plexus', 'tma-sacral-plexus']
LICENCE_NOTE = 'Nerve thickness, the stretches Z-Anatomy has in another layer than the textbooks, and three nerves (inferior gluteal, nerve to obturator internus, lateral sural cutaneous) rebuilt from sources (tools/nerves).'
EXTRA_BRANCH = [('sural', 'medial_sural_cutaneous'), ('sural', 'common_fibular')]

# plexus groups (textbook grouping: plexus > nerve > branches)
GROUPS = [
    ('n_lumbar_plexus', 'đám rối thắt lưng', 'lumbar plexus', 'plexus lumbalis',
     ['iliohypogastric', 'ilioinguinal', 'genitofemoral', 'lateral_femoral_cutaneous', 'femoral', 'saphenous', 'obturator']),
    ('n_sacral_plexus', 'đám rối cùng', 'sacral plexus', 'plexus sacralis',
     ['superior_gluteal', 'inferior_gluteal', 'to_piriformis', 'to_obturator_internus', 'to_quadratus_femoris',
      'posterior_femoral_cutaneous', 'pudendal', 'sciatic', 'tibial', 'medial_sural_cutaneous', 'medial_plantar', 'lateral_plantar',
      'common_fibular', 'lateral_sural_cutaneous', 'sural', 'superficial_fibular', 'deep_fibular']),
]
GROUP_FACTS = {
    'n_lumbar_plexus': ({'vi': 'Đám rối thắt lưng do nhánh trước của các thần kinh gai sống thắt lưng I đến IV (L1–L4) tạo nên.',
                         'en': 'The lumbar plexus is formed by the anterior rami of the first to fourth lumbar spinal nerves (L1–L4).'},
                        ['uams-nerves-lower-limb', 'tma-lumbar-plexus']),
    'n_sacral_plexus': ({'vi': 'Đám rối cùng được tạo nên bởi thân thắt lưng cùng (L4–L5) và nhánh trước của các thần kinh gai sống cùng I đến IV (S1–S4).',
                         'en': 'The sacral plexus is formed by the lumbosacral trunk (L4–L5) and the anterior rami of the first to fourth sacral spinal nerves (S1–S4).'},
                        ['uams-nerves-lower-limb', 'tma-sacral-plexus']),
}

# nerve: (vi, [còn gọi], en, Latin TA98, home region of the leg, parent (branch_of) or None)
NAMES = {
    'iliohypogastric': ('thần kinh chậu hạ vị', [], 'iliohypogastric nerve', 'n. iliohypogastricus', 'hip', None),     # LC
    'ilioinguinal': ('thần kinh chậu bẹn', [], 'ilio-inguinal nerve', 'n. ilioinguinalis', 'hip', None),               # LC, D
    'genitofemoral': ('thần kinh sinh dục đùi', [], 'genitofemoral nerve', 'n. genitofemoralis', 'hip', None),         # LC, D
    'lateral_femoral_cutaneous': ('thần kinh bì đùi ngoài', ['thần kinh đùi bì ngoài'], 'lateral femoral cutaneous nerve',
                                  'n. cutaneus femoris lateralis', 'thigh', None),                                    # LC, VM; D (đùi bì ngoài)
    'femoral': ('thần kinh đùi', [], 'femoral nerve', 'n. femoralis', 'thigh', None),                                  # LC, D, VM, HP
    'saphenous': ('thần kinh hiển', [], 'saphenous nerve', 'n. saphenus', 'leg', 'femoral'),                           # D
    'obturator': ('thần kinh bịt', [], 'obturator nerve', 'n. obturatorius', 'thigh', None),                           # APP, LC, D, VM
    'superior_gluteal': ('thần kinh mông trên', [], 'superior gluteal nerve', 'n. gluteus superior', 'hip', None),     # D
    'inferior_gluteal': ('thần kinh mông dưới', [], 'inferior gluteal nerve', 'n. gluteus inferior', 'hip', None),     # D
    'to_piriformis': ('thần kinh cơ hình lê', [], 'nerve to piriformis', 'n. musculi piriformis', 'hip', None),
    'to_obturator_internus': ('thần kinh cơ bịt trong', [], 'nerve to obturator internus', 'n. musculi obturatorii interni', 'hip', None),
    'to_quadratus_femoris': ('thần kinh cơ vuông đùi', [], 'nerve to quadratus femoris', 'n. musculi quadrati femoris', 'hip', None),
    'posterior_femoral_cutaneous': ('thần kinh bì đùi sau', ['thần kinh đùi bì sau', 'thần kinh hông bé'], 'posterior femoral cutaneous nerve',
                                    'n. cutaneus femoris posterior', 'thigh', None),                                  # D (both orders, hông bé)
    'pudendal': ('thần kinh thẹn', [], 'pudendal nerve', 'n. pudendus', 'hip', None),                                  # D
    'sciatic': ('thần kinh ngồi', ['thần kinh tọa', 'thần kinh hông to'], 'sciatic nerve', 'n. ischiadicus', 'thigh', None),  # APP; HP (tọa, hông to)
    'tibial': ('thần kinh chày', [], 'tibial nerve', 'n. tibialis', 'leg', 'sciatic'),                                 # D, VM, HP
    'medial_sural_cutaneous': ('thần kinh bì bắp chân trong', [], 'medial sural cutaneous nerve', 'n. cutaneus medialis surae', 'leg', 'tibial'),  # D
    'medial_plantar': ('thần kinh gan chân trong', ['thần kinh gan bàn chân trong'], 'medial plantar nerve', 'n. plantaris medialis', 'foot', 'tibial'),  # D; HP
    'lateral_plantar': ('thần kinh gan chân ngoài', ['thần kinh gan bàn chân ngoài'], 'lateral plantar nerve', 'n. plantaris lateralis', 'foot', 'tibial'),  # D; HP
    'common_fibular': ('thần kinh mác chung', ['thần kinh hông khoeo ngoài'], 'common fibular nerve', 'n. fibularis communis', 'knee', 'sciatic'),  # APP, D, HP; LCM
    'lateral_sural_cutaneous': ('thần kinh bì bắp chân ngoài', [], 'lateral sural cutaneous nerve', 'n. cutaneus lateralis surae', 'leg', 'common_fibular'),  # D
    'sural': ('thần kinh bắp chân', [], 'sural nerve', 'n. suralis', 'leg', None),
    'superficial_fibular': ('thần kinh mác nông', [], 'superficial fibular nerve', 'n. fibularis superficialis', 'leg', 'common_fibular'),  # D, HP
    'deep_fibular': ('thần kinh mác sâu', [], 'deep fibular nerve', 'n. fibularis profundus', 'leg', 'common_fibular'),  # D, HP
}

# branches kept inside a nerve's part, shown as its landmarks: Z-Anatomy object -> (id, vi, en)
BRANCHES = {
    'Femoral branch of genitofemoral nerve.r': ('femoral_branch', 'nhánh đùi thần kinh sinh dục đùi', 'femoral branch of the genitofemoral nerve'),
    'Genital branch of genitofemoral nerve.r': ('genital_branch', 'nhánh sinh dục thần kinh sinh dục đùi', 'genital branch of the genitofemoral nerve'),
    'Anterior cutaneous branches of femoral nerve.r+Medial crural cutaneous branches of saphenous nerve.r': ('anterior_cutaneous_branches', 'các nhánh bì trước thần kinh đùi', 'anterior cutaneous branches of the femoral nerve'),
    'Infrapatellar branch of saphenous nerve.r': ('infrapatellar_branch', 'nhánh dưới bánh chè', 'infrapatellar branch of the saphenous nerve'),   # D
    'Saphenous nerve.r#2,3': ('medial_crural_cutaneous_branches', 'các nhánh bì cẳng chân trong', 'medial crural cutaneous branches'),  # D
    'Anterior branch of obturator nerve.r': ('anterior_branch', 'nhánh trước thần kinh bịt', 'anterior branch of the obturator nerve'),
    'Posterior branch of obturator nerve.r': ('posterior_branch', 'nhánh sau thần kinh bịt', 'posterior branch of the obturator nerve'),
    'built:to_superior_gemellus': ('branch_superior_gemellus', 'nhánh cho cơ sinh đôi trên', 'branch to superior gemellus'),
    'Anterior root of posterior femoral cutaneous nerve.r#1,2': ('anterior_root', 'rễ trước thần kinh bì đùi sau', 'anterior root of the posterior femoral cutaneous nerve'),
    'Posterior root of posterior femoral cutaneous nerve.r#0,1': ('posterior_root', 'rễ sau thần kinh bì đùi sau', 'posterior root of the posterior femoral cutaneous nerve'),
    'Common plantar digital branches of medial plantar nerve': ('common_plantar_digital', 'các thần kinh gan ngón chân chung (của thần kinh gan chân trong)', 'common plantar digital nerves of the medial plantar nerve'),
    'Proper plantar digital branches of medial plantar nerve.r': ('proper_plantar_digital', 'các thần kinh gan ngón chân riêng (của thần kinh gan chân trong)', 'proper plantar digital nerves of the medial plantar nerve'),
    'Common plantar digital branches of lateral plantar nerve.r': ('common_plantar_digital', 'các thần kinh gan ngón chân chung (của thần kinh gan chân ngoài)', 'common plantar digital nerves of the lateral plantar nerve'),
    'Proper plantar digital branches of lateral plantar nerve.r': ('proper_plantar_digital', 'các thần kinh gan ngón chân riêng (của thần kinh gan chân ngoài)', 'proper plantar digital nerves of the lateral plantar nerve'),
    'Sural communicating branch of common fibular nerve.r': ('sural_communicating_branch', 'nhánh nối mác', 'sural communicating branch'),
    'Medial dorsal cutaneous nerve of foot.r': ('medial_dorsal_cutaneous', 'thần kinh bì mu chân trong', 'medial dorsal cutaneous nerve'),   # D
    'Intermediate dorsal cutaneous nerve of foot.r': ('intermediate_dorsal_cutaneous', 'thần kinh bì mu chân trung gian', 'intermediate dorsal cutaneous nerve'),  # D
    'Dorsal digital branches of superficial fibular nerve.r': ('dorsal_digital', 'các thần kinh mu ngón chân (của thần kinh mác nông)', 'dorsal digital nerves of the superficial fibular nerve'),
    'Muscular branches of deep fibular nerve.r': ('muscular_branches', 'các nhánh cơ thần kinh mác sâu', 'muscular branches of the deep fibular nerve'),
    'Dorsal digital branches of deep fibular nerve.r': ('dorsal_digital', 'các thần kinh mu ngón chân (của thần kinh mác sâu)', 'dorsal digital nerves of the deep fibular nerve'),
}

# origin facts: (vi, en, sources)
ORIGIN = {
    'iliohypogastric': ('Thần kinh chậu hạ vị tách từ đám rối thắt lưng, rễ L1 (có thêm sợi từ T12).',
                        'The iliohypogastric nerve arises from the lumbar plexus (root L1, with fibres from T12).', ['tma-lumbar-plexus', 'wp-iliohypogastric-nerve']),
    'ilioinguinal': ('Thần kinh chậu bẹn tách từ đám rối thắt lưng, rễ L1.',
                     'The ilio-inguinal nerve arises from the lumbar plexus (root L1).', ['tma-lumbar-plexus', 'wp-ilioinguinal-nerve']),
    'genitofemoral': ('Thần kinh sinh dục đùi tách từ đám rối thắt lưng, rễ L1–L2.',
                      'The genitofemoral nerve arises from the lumbar plexus (roots L1–L2).', ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    'lateral_femoral_cutaneous': ('Thần kinh bì đùi ngoài tách từ đám rối thắt lưng, rễ L2–L3.',
                                  'The lateral femoral cutaneous nerve arises from the lumbar plexus (roots L2–L3).', ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    'femoral': ('Thần kinh đùi tách từ đám rối thắt lưng, rễ L2–L4.',
                'The femoral nerve arises from the lumbar plexus (roots L2–L4).', ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    'saphenous': ('Thần kinh hiển là nhánh tận cảm giác của thần kinh đùi.',
                  'The saphenous nerve is a sensory terminal branch of the femoral nerve.', ['uams-nerves-lower-limb', 'wp-saphenous-nerve']),
    'obturator': ('Thần kinh bịt tách từ đám rối thắt lưng, rễ L2–L4.',
                  'The obturator nerve arises from the lumbar plexus (roots L2–L4).', ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    'superior_gluteal': ('Thần kinh mông trên tách từ đám rối cùng, rễ L4–S1.',
                         'The superior gluteal nerve arises from the sacral plexus (roots L4–S1).', ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    'inferior_gluteal': ('Thần kinh mông dưới tách từ đám rối cùng, rễ L5–S2.',
                         'The inferior gluteal nerve arises from the sacral plexus (roots L5–S2).', ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    'to_piriformis': ('Thần kinh cơ hình lê là một nhánh nhỏ của đám rối cùng.',
                      'The nerve to piriformis is a small branch of the sacral plexus.', ['tma-sacral-plexus', 'wp-nerve-to-piriformis']),
    'to_obturator_internus': ('Thần kinh cơ bịt trong tách từ đám rối cùng, rễ L5–S2.',
                              'The nerve to obturator internus arises from the sacral plexus (roots L5–S2).', ['uams-nerves-lower-limb', 'wp-nerve-to-obturator-internus']),
    'to_quadratus_femoris': ('Thần kinh cơ vuông đùi tách từ đám rối cùng, rễ L4–S1.',
                             'The nerve to quadratus femoris arises from the sacral plexus (roots L4–S1).', ['uams-nerves-lower-limb', 'wp-nerve-to-quadratus-femoris']),
    'posterior_femoral_cutaneous': ('Thần kinh bì đùi sau tách từ đám rối cùng, rễ S1–S3.',
                                    'The posterior femoral cutaneous nerve arises from the sacral plexus (roots S1–S3).', ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    'pudendal': ('Thần kinh thẹn tách từ đám rối cùng, rễ S2–S4.',
                 'The pudendal nerve arises from the sacral plexus (roots S2–S4).', ['tma-sacral-plexus', 'wp-pudendal-nerve']),
    'sciatic': ('Thần kinh ngồi tách từ đám rối cùng, rễ L4–S3.',
                'The sciatic nerve arises from the sacral plexus (roots L4–S3).', ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    'tibial': ('Thần kinh chày là một trong hai nhánh tận của thần kinh ngồi, tách ra ở đỉnh hố khoeo.',
               'The tibial nerve is one of the two terminal branches of the sciatic nerve, arising at the apex of the popliteal fossa.', ['tma-tibial-nerve', 'uams-nerves-lower-limb']),
    'common_fibular': ('Thần kinh mác chung là một trong hai nhánh tận của thần kinh ngồi, tách ra ở đỉnh hố khoeo.',
                       'The common fibular nerve is one of the two terminal branches of the sciatic nerve, arising at the apex of the popliteal fossa.', ['tma-common-fibular-nerve', 'uams-nerves-lower-limb']),
    'medial_sural_cutaneous': ('Thần kinh bì bắp chân trong là nhánh của thần kinh chày.',
                               'The medial sural cutaneous nerve is a branch of the tibial nerve.', ['uams-nerves-lower-limb', 'wp-medial-sural-cutaneous-nerve']),
    'medial_plantar': ('Thần kinh gan chân trong là nhánh tận của thần kinh chày.',
                       'The medial plantar nerve is a terminal branch of the tibial nerve.', ['uams-nerves-lower-limb', 'wp-medial-plantar-nerve']),
    'lateral_plantar': ('Thần kinh gan chân ngoài là nhánh tận của thần kinh chày.',
                        'The lateral plantar nerve is a terminal branch of the tibial nerve.', ['uams-nerves-lower-limb', 'wp-lateral-plantar-nerve']),
    'lateral_sural_cutaneous': ('Thần kinh bì bắp chân ngoài là nhánh của thần kinh mác chung.',
                                'The lateral sural cutaneous nerve is a branch of the common fibular nerve.', ['uams-nerves-lower-limb', 'tma-common-fibular-nerve']),
    'sural': ('Thần kinh bắp chân do thần kinh bì bắp chân trong hợp với nhánh nối mác của thần kinh mác chung tạo nên.',
              'The sural nerve is formed by the union of the medial sural cutaneous nerve with the sural communicating branch of the common fibular nerve.', ['uams-nerves-lower-limb', 'wp-sural-nerve']),
    'superficial_fibular': ('Thần kinh mác nông là nhánh tận của thần kinh mác chung, tách ra ở cổ xương mác.',
                            'The superficial fibular nerve is a terminal branch of the common fibular nerve, arising at the neck of the fibula.', ['tma-common-fibular-nerve', 'wp-superficial-fibular-nerve']),
    'deep_fibular': ('Thần kinh mác sâu là nhánh tận của thần kinh mác chung, tách ra ở cổ xương mác.',
                     'The deep fibular nerve is a terminal branch of the common fibular nerve, arising at the neck of the fibula.', ['tma-common-fibular-nerve', 'wp-deep-fibular-nerve']),
}

# function facts: what it supplies (vi, en, sources)
FUNCTION = {
    'iliohypogastric': ('Thần kinh chậu hạ vị vận động cơ chéo bụng trong và cơ ngang bụng, đồng thời chi phối cảm giác cho da vùng mông phía trên ngoài và vùng trên xương mu.',
                        'The iliohypogastric nerve supplies internal oblique and transversus abdominis, and the skin of the upper lateral part of the buttock and of the suprapubic region.',
                        ['tma-lumbar-plexus', 'wp-iliohypogastric-nerve']),
    'ilioinguinal': ('Thần kinh chậu bẹn vận động cơ chéo bụng trong và cơ ngang bụng, đồng thời chi phối cảm giác cho da phần trên của mặt trong đùi và da phần trước của vùng sinh dục ngoài.',
                     'The ilio-inguinal nerve supplies internal oblique and transversus abdominis, and the skin of the upper medial part of the thigh and of the anterior part of the external genitalia.',
                     ['tma-lumbar-plexus', 'wp-ilioinguinal-nerve']),
    'genitofemoral': ('Thần kinh sinh dục đùi vận động cơ bìu (nhánh sinh dục), đồng thời chi phối cảm giác cho da phần trước của bìu và da phần trên của mặt trước đùi (nhánh đùi).',
                      'The genitofemoral nerve supplies cremaster (genital branch), and the skin of the anterior part of the scrotum and of the upper anterior part of the thigh (femoral branch).',
                      ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    'lateral_femoral_cutaneous': ('Thần kinh bì đùi ngoài là thần kinh cảm giác đơn thuần, chi phối da mặt ngoài đùi.',
                                  'The lateral femoral cutaneous nerve is purely sensory and supplies the skin of the lateral aspect of the thigh.',
                                  ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    'femoral': ('Thần kinh đùi vận động cơ tứ đầu đùi, cơ may và cơ lược, đồng thời chi phối cảm giác cho da mặt trước đùi.',
                'The femoral nerve supplies quadriceps femoris, sartorius and pectineus, and the skin of the anterior aspect of the thigh.',
                ['uams-nerves-lower-limb', 'wp-femoral-nerve']),
    'saphenous': ('Thần kinh hiển là thần kinh cảm giác đơn thuần, chi phối da mặt trong cẳng chân và bờ trong bàn chân.',
                  'The saphenous nerve is purely sensory and supplies the skin of the medial aspect of the leg and the medial side of the foot.',
                  ['uams-nerves-lower-limb', 'wp-saphenous-nerve']),
    'obturator': ('Thần kinh bịt vận động các cơ khép đùi, cơ thon và cơ bịt ngoài, đồng thời chi phối cảm giác cho da mặt trong đùi.',
                  'The obturator nerve supplies the adductors of the thigh, gracilis and obturator externus, and the skin of the medial aspect of the thigh.',
                  ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    'superior_gluteal': ('Thần kinh mông trên vận động cơ mông nhỡ, cơ mông bé và cơ căng mạc đùi; không có nhánh cảm giác da.',
                         'The superior gluteal nerve supplies gluteus medius, gluteus minimus and tensor fasciae latae; it has no cutaneous branch.',
                         ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    'inferior_gluteal': ('Thần kinh mông dưới vận động cơ mông lớn; không có nhánh cảm giác da.',
                         'The inferior gluteal nerve supplies gluteus maximus; it has no cutaneous branch.',
                         ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    'to_piriformis': ('Thần kinh cơ hình lê vận động cơ hình lê.',
                      'The nerve to piriformis supplies piriformis.', ['tma-gluteal-muscles', 'wp-nerve-to-piriformis']),
    'to_obturator_internus': ('Thần kinh cơ bịt trong vận động cơ bịt trong và cơ sinh đôi trên.',
                              'The nerve to obturator internus supplies obturator internus and superior gemellus.',
                              ['uams-nerves-lower-limb', 'wp-nerve-to-obturator-internus']),
    'to_quadratus_femoris': ('Thần kinh cơ vuông đùi vận động cơ vuông đùi và cơ sinh đôi dưới.',
                             'The nerve to quadratus femoris supplies quadratus femoris and inferior gemellus.',
                             ['uams-nerves-lower-limb', 'wp-nerve-to-quadratus-femoris']),
    'posterior_femoral_cutaneous': ('Thần kinh bì đùi sau là thần kinh cảm giác đơn thuần, chi phối da phần dưới mông và mặt sau đùi.',
                                    'The posterior femoral cutaneous nerve is purely sensory and supplies the skin of the lower part of the buttock and the posterior aspect of the thigh.',
                                    ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    'pudendal': ('Thần kinh thẹn vận động các cơ đáy chậu, cơ thắt ngoài hậu môn và cơ thắt ngoài niệu đạo, đồng thời chi phối cảm giác cho da vùng đáy chậu và cơ quan sinh dục ngoài.',
                 'The pudendal nerve supplies the perineal muscles and the external anal and urethral sphincters, and the skin of the perineum and the external genitalia.',
                 ['tma-sacral-plexus', 'wp-pudendal-nerve']),
    'sciatic': ('Thần kinh ngồi vận động các cơ vùng đùi sau và phần ụ ngồi của cơ khép lớn; qua hai nhánh tận, thần kinh ngồi chi phối cẳng chân và bàn chân.',
                'The sciatic nerve supplies the hamstrings and the hamstring part of adductor magnus; through its two terminal branches it supplies the leg and foot.',
                ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    'tibial': ('Thần kinh chày vận động các cơ vùng cẳng chân sau và hầu hết các cơ gan chân, đồng thời chi phối cảm giác cho da gan chân.',
               'The tibial nerve supplies the muscles of the posterior compartment of the leg and most of the muscles of the sole, and the skin of the sole.',
               ['tma-tibial-nerve', 'uams-nerves-lower-limb']),
    'common_fibular': ('Thần kinh mác chung vận động đầu ngắn cơ nhị đầu đùi; qua thần kinh mác nông và mác sâu, thần kinh mác chung chi phối các cơ khu cẳng chân ngoài, khu cẳng chân trước và mu chân.',
                       'The common fibular nerve supplies the short head of biceps femoris; through the superficial and deep fibular nerves it supplies the muscles of the lateral and anterior compartments of the leg and the dorsum of the foot.',
                       ['tma-common-fibular-nerve', 'tma-sacral-plexus']),
    'medial_sural_cutaneous': ('Thần kinh bì bắp chân trong là thần kinh cảm giác đơn thuần, chi phối da mặt sau cẳng chân.',
                               'The medial sural cutaneous nerve is purely sensory and supplies the skin of the posterior aspect of the leg.',
                               ['uams-nerves-lower-limb', 'wp-medial-sural-cutaneous-nerve']),
    'medial_plantar': ('Thần kinh gan chân trong vận động cơ dạng ngón chân cái, cơ gấp các ngón chân ngắn, cơ gấp ngón chân cái ngắn và cơ giun thứ nhất, đồng thời chi phối cảm giác cho da phần trong gan chân.',
                       'The medial plantar nerve supplies abductor hallucis, flexor digitorum brevis, flexor hallucis brevis and the first lumbrical, and the skin of the medial part of the sole.',
                       ['uams-nerves-lower-limb', 'wp-medial-plantar-nerve']),
    'lateral_plantar': ('Thần kinh gan chân ngoài vận động cơ vuông gan chân, cơ dạng ngón chân út, cơ gấp ngón chân út ngắn, cơ khép ngón chân cái, các cơ gian cốt và ba cơ giun ngoài, đồng thời chi phối cảm giác cho da phần ngoài gan chân và ngón út.',
                        'The lateral plantar nerve supplies quadratus plantae, abductor digiti minimi, flexor digiti minimi brevis, adductor hallucis, the interossei and the lateral three lumbricals, and the skin of the lateral part of the sole and the little toe.',
                        ['wp-lateral-plantar-nerve', 'tma-foot-muscles']),
    'lateral_sural_cutaneous': ('Thần kinh bì bắp chân ngoài là thần kinh cảm giác đơn thuần, chi phối da mặt ngoài cẳng chân.',
                                'The lateral sural cutaneous nerve is purely sensory and supplies the skin of the lateral aspect of the leg.',
                                ['uams-nerves-lower-limb', 'tma-common-fibular-nerve']),
    'sural': ('Thần kinh bắp chân là thần kinh cảm giác đơn thuần, chi phối da phần dưới mặt sau ngoài cẳng chân và bờ ngoài bàn chân.',
              'The sural nerve is purely sensory and supplies the skin of the lower part of the posterior aspect of the leg and the lateral side of the foot.',
              ['uams-nerves-lower-limb', 'wp-sural-nerve']),
    'superficial_fibular': ('Thần kinh mác nông vận động cơ mác dài và cơ mác ngắn, đồng thời chi phối cảm giác cho da phần dưới mặt ngoài cẳng chân và phần lớn mu chân.',
                            'The superficial fibular nerve supplies fibularis longus and fibularis brevis, and the skin of the lower lateral part of the leg and most of the dorsum of the foot.',
                            ['tma-common-fibular-nerve', 'wp-superficial-fibular-nerve']),
    'deep_fibular': ('Thần kinh mác sâu vận động các cơ khu cẳng chân trước và các cơ mu chân, đồng thời chi phối cảm giác cho da kẽ ngón chân thứ nhất.',
                     'The deep fibular nerve supplies the muscles of the anterior compartment of the leg and of the dorsum of the foot, and the skin of the first web space.',
                     ['wp-deep-fibular-nerve', 'uams-nerves-lower-limb']),
}

# muscle -> nerve (relation innervated_by), each pair with two sources
SUPPLY = [
    ('gluteus_maximus', 'inferior_gluteal', ['tma-gluteal-muscles', 'uams-nerves-lower-limb']),
    ('gluteus_medius', 'superior_gluteal', ['tma-gluteal-muscles', 'uams-nerves-lower-limb']),
    ('gluteus_minimus', 'superior_gluteal', ['tma-gluteal-muscles', 'uams-nerves-lower-limb']),
    ('tensor_fasciae_latae', 'superior_gluteal', ['tma-gluteal-muscles', 'uams-nerves-lower-limb']),
    ('piriformis', 'to_piriformis', ['tma-gluteal-muscles', 'wp-nerve-to-piriformis']),
    ('obturator_internus', 'to_obturator_internus', ['tma-gluteal-muscles', 'uams-nerves-lower-limb']),
    ('superior_gemellus', 'to_obturator_internus', ['tma-gluteal-muscles', 'uams-nerves-lower-limb']),
    ('inferior_gemellus', 'to_quadratus_femoris', ['tma-gluteal-muscles', 'uams-nerves-lower-limb']),
    ('quadratus_femoris', 'to_quadratus_femoris', ['tma-gluteal-muscles', 'uams-nerves-lower-limb']),
    ('obturator_externus', 'obturator', ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    ('iliacus', 'femoral', ['tma-lumbar-plexus', 'wp-iliacus']),
    ('sartorius', 'femoral', ['uams-nerves-lower-limb', 'wp-femoral-nerve']),
    ('rectus_femoris', 'femoral', ['uams-nerves-lower-limb', 'wp-femoral-nerve']),
    ('vastus_lateralis', 'femoral', ['uams-nerves-lower-limb', 'wp-femoral-nerve']),
    ('vastus_medialis', 'femoral', ['uams-nerves-lower-limb', 'wp-femoral-nerve']),
    ('vastus_intermedius', 'femoral', ['uams-nerves-lower-limb', 'wp-femoral-nerve']),
    ('pectineus', 'femoral', ['uams-nerves-lower-limb', 'wp-femoral-nerve']),
    ('adductor_longus', 'obturator', ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    ('adductor_brevis', 'obturator', ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    ('adductor_magnus', 'obturator', ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    ('adductor_magnus', 'sciatic', ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    ('gracilis', 'obturator', ['tma-lumbar-plexus', 'uams-nerves-lower-limb']),
    ('biceps_femoris', 'sciatic', ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    ('semitendinosus', 'sciatic', ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    ('semimembranosus', 'sciatic', ['tma-sacral-plexus', 'uams-nerves-lower-limb']),
    ('short_head_of_biceps_femoris', 'common_fibular', ['tma-common-fibular-nerve', 'tma-sacral-plexus']),
    ('tibialis_anterior', 'deep_fibular', ['tma-common-fibular-nerve', 'wp-deep-fibular-nerve']),
    ('extensor_digitorum_longus', 'deep_fibular', ['tma-common-fibular-nerve', 'wp-deep-fibular-nerve']),
    ('extensor_hallucis_longus', 'deep_fibular', ['tma-common-fibular-nerve', 'wp-deep-fibular-nerve']),
    ('fibularis_tertius', 'deep_fibular', ['wp-deep-fibular-nerve', 'wp-fibularis-tertius']),
    ('extensor_digitorum_brevis', 'deep_fibular', ['tma-foot-muscles', 'wp-deep-fibular-nerve']),
    ('extensor_hallucis_brevis', 'deep_fibular', ['tma-foot-muscles', 'wp-deep-fibular-nerve']),
    ('fibularis_longus', 'superficial_fibular', ['tma-common-fibular-nerve', 'wp-superficial-fibular-nerve']),
    ('fibularis_brevis', 'superficial_fibular', ['tma-common-fibular-nerve', 'wp-superficial-fibular-nerve']),
    ('gastrocnemius', 'tibial', ['tma-tibial-nerve', 'uams-nerves-lower-limb']),
    ('soleus', 'tibial', ['tma-tibial-nerve', 'uams-nerves-lower-limb']),
    ('plantaris', 'tibial', ['tma-tibial-nerve', 'uams-nerves-lower-limb']),
    ('popliteus', 'tibial', ['tma-tibial-nerve', 'uams-nerves-lower-limb']),
    ('tibialis_posterior', 'tibial', ['tma-tibial-nerve', 'uams-nerves-lower-limb']),
    ('flexor_digitorum_longus', 'tibial', ['tma-tibial-nerve', 'uams-nerves-lower-limb']),
    ('flexor_hallucis_longus', 'tibial', ['tma-tibial-nerve', 'uams-nerves-lower-limb']),
    ('abductor_hallucis', 'medial_plantar', ['tma-foot-muscles', 'wp-medial-plantar-nerve']),
    ('flexor_digitorum_brevis', 'medial_plantar', ['tma-foot-muscles', 'wp-medial-plantar-nerve']),
    ('flexor_hallucis_brevis', 'medial_plantar', ['tma-foot-muscles', 'wp-medial-plantar-nerve']),
    ('lumbricals', 'medial_plantar', ['tma-foot-muscles', 'wp-medial-plantar-nerve']),
    ('lumbricals', 'lateral_plantar', ['tma-foot-muscles', 'wp-lateral-plantar-nerve']),
    ('abductor_digiti_minimi', 'lateral_plantar', ['tma-foot-muscles', 'wp-lateral-plantar-nerve']),
    ('quadratus_plantae', 'lateral_plantar', ['tma-foot-muscles', 'wp-lateral-plantar-nerve']),
    ('adductor_hallucis', 'lateral_plantar', ['tma-foot-muscles', 'wp-lateral-plantar-nerve']),
    ('flexor_digiti_minimi_brevis', 'lateral_plantar', ['tma-foot-muscles', 'wp-lateral-plantar-nerve']),
    ('dorsal_interossei', 'lateral_plantar', ['tma-foot-muscles', 'wp-lateral-plantar-nerve']),
    ('plantar_interossei', 'lateral_plantar', ['tma-foot-muscles', 'wp-lateral-plantar-nerve']),
]
# (lumbricals: the first by the medial plantar nerve, the lateral three by the lateral plantar nerve)
SUPPLY_NOTE = {('lumbricals', 'medial_plantar'): ('cơ giun thứ nhất', 'the first lumbrical'),
               ('lumbricals', 'lateral_plantar'): ('ba cơ giun ngoài', 'the lateral three lumbricals'),
               ('adductor_magnus', 'obturator'): ('phần cơ khép của cơ khép lớn', 'the adductor part of adductor magnus'),
               ('adductor_magnus', 'sciatic'): ('phần ụ ngồi (phần gân kheo) của cơ khép lớn', 'the hamstring part of adductor magnus'),
               ('biceps_femoris', 'sciatic'): ('đầu dài cơ nhị đầu đùi', 'the long head of biceps femoris')}

# places along a nerve's course, painted where the nerve is nearest a bone landmark (Core): (nerve, id, vi, en,
# bone landmark id(s) whose painted spot it passes, the bone facts that say so (already cross-checked in content/))
COURSE = [
    ('sciatic', 'below_piriformis', 'đoạn thần kinh ngồi qua khuyết ngồi lớn', 'sciatic nerve at the greater sciatic notch',
     ['hip_bone.greater_sciatic_notch'], ['f.hip_bone.greater_sciatic_notch.piriformis']),
    ('obturator', 'obturator_groove', 'đoạn thần kinh bịt qua rãnh bịt', 'obturator nerve in the obturator groove',
     ['hip_bone.obturator_groove'], ['f.hip_bone.obturator_groove.passage']),
    ('common_fibular', 'fibular_neck', 'đoạn thần kinh mác chung vòng quanh cổ xương mác', 'common fibular nerve around the neck of the fibula',
     ['fibula.neck'], ['f.fibula.neck.nerve']),
    ('tibial', 'behind_medial_malleolus', 'đoạn thần kinh chày sau mắt cá trong', 'tibial nerve behind the medial malleolus',
     ['tibia.medial_malleolus'], []),
    ('pudendal', 'ischial_spine', 'đoạn thần kinh thẹn vòng quanh gai ngồi', 'pudendal nerve around the ischial spine',
     ['hip_bone.ischial_spine'], []),
]
# extra facts for the course places that have no bone fact yet: (id, nerve, vi, en, sources)
COURSE_FACTS = {
    'behind_medial_malleolus': ('Thần kinh chày đi sau và dưới mắt cá trong, qua ống cổ chân dưới mạc giữ gân gấp.',
                                'The tibial nerve passes behind and below the medial malleolus, through the tarsal tunnel under the flexor retinaculum.',
                                ['tma-tibial-nerve', 'tma-tarsal-tunnel']),
    'ischial_spine': ('Thần kinh thẹn ra khỏi chậu hông qua lỗ ngồi lớn, vòng quanh gai ngồi và dây chằng cùng gai ngồi rồi vào lại qua lỗ ngồi bé.',
                      'The pudendal nerve leaves the pelvis through the greater sciatic foramen, passes around the ischial spine and sacrospinous ligament, and re-enters through the lesser sciatic foramen.',
                      ['tma-sacral-plexus', 'wp-pudendal-nerve']),
}

SOURCES = [
    {'id': 'uams-nerves-lower-limb', 'title': 'Nerves of the lower limb (anatomy tables)', 'publisher': 'University of Arkansas for Medical Sciences',
     'url': 'https://medicine.uams.edu/neuroscience/education/medical-school-courses/human-structure-module/anatomy-tables/nerve-tables/nerves-of-the-lower-limb/'},
    {'id': 'tma-sacral-plexus', 'title': 'The Sacral Plexus', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/lower-limb/nerves/sacral-plexus/'},
    {'id': 'tma-tibial-nerve', 'title': 'The Tibial Nerve', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/lower-limb/nerves/tibial-nerve/'},
    {'id': 'tma-gluteal-muscles', 'title': 'Muscles of the Gluteal Region', 'publisher': 'teachmeanatomy', 'url': 'https://teachmeanatomy.info/lower-limb/muscles/gluteal-region/'},
    {'id': 'wp-iliohypogastric-nerve', 'title': 'Iliohypogastric nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Iliohypogastric_nerve'},
    {'id': 'wp-ilioinguinal-nerve', 'title': 'Ilioinguinal nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Ilioinguinal_nerve'},
    {'id': 'wp-femoral-nerve', 'title': 'Femoral nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Femoral_nerve'},
    {'id': 'wp-saphenous-nerve', 'title': 'Saphenous nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Saphenous_nerve'},
    {'id': 'wp-nerve-to-piriformis', 'title': 'Nerve to piriformis', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Nerve_to_piriformis'},
    {'id': 'wp-nerve-to-obturator-internus', 'title': 'Nerve to obturator internus', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Nerve_to_obturator_internus'},
    {'id': 'wp-nerve-to-quadratus-femoris', 'title': 'Nerve to quadratus femoris', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Nerve_to_quadratus_femoris'},
    {'id': 'wp-inferior-gluteal-nerve', 'title': 'Inferior gluteal nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Inferior_gluteal_nerve'},
    {'id': 'wp-lateral-sural-cutaneous-nerve', 'title': 'Lateral sural cutaneous nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Lateral_sural_cutaneous_nerve'},
    {'id': 'wp-pudendal-nerve', 'title': 'Pudendal nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Pudendal_nerve'},
    {'id': 'wp-medial-sural-cutaneous-nerve', 'title': 'Medial sural cutaneous nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Medial_sural_cutaneous_nerve'},
    {'id': 'wp-medial-plantar-nerve', 'title': 'Medial plantar nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Medial_plantar_nerve'},
    {'id': 'wp-lateral-plantar-nerve', 'title': 'Lateral plantar nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Lateral_plantar_nerve'},
    {'id': 'wp-sural-nerve', 'title': 'Sural nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Sural_nerve'},
    {'id': 'wp-superficial-fibular-nerve', 'title': 'Superficial fibular nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Superficial_fibular_nerve'},
    {'id': 'wp-deep-fibular-nerve', 'title': 'Deep fibular nerve', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Deep_fibular_nerve'},
    {'id': 'pmc-bae-2022-lower-limb-nerve-csa', 'title': 'Bae & An 2022: reference values of lower-extremity nerve cross-sectional area (Medicine, Baltimore)', 'publisher': 'PubMed Central', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC9239665'},
    {'id': 'pmc-2018-lower-limb-nerve-us-reference', 'title': 'Estimation of ultrasound reference values for the lower limb peripheral nerves in adults', 'publisher': 'PubMed Central', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC5895347'},
    {'id': 'pmc-chen-2018-sciatic-csa', 'title': 'Chen et al. 2018: sciatic nerve cross-sectional area reference values (J Med Ultrasound)', 'publisher': 'PubMed Central', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC6029205'},
    {'id': 'pmc-rusu-2020-femoral-sciatic', 'title': 'Rusu, Curcean & Dudea 2020: femoral and sciatic nerves by ultrasound and MRI (Med Pharm Rep)', 'publisher': 'PubMed Central', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC7664720'},
    {'id': 'vi-dai-cuong-he-van-dong', 'title': 'Đại cương hệ vận động (bài giảng, Google Docs)', 'publisher': 'docs.google.com', 'url': 'https://docs.google.com/document/d/1UyL1z_B4wvU-beBczLLD_ZGSOi5Wznrf', 'lang': 'vi'},
    {'id': 'longchau-dam-roi-that-lung', 'title': 'Đám rối thần kinh thắt lưng là gì? (Long Châu)', 'publisher': 'nhathuoclongchau.com.vn', 'url': 'https://nhathuoclongchau.com.vn/bai-viet/dam-roi-than-kinh-that-lung-la-gi-cach-dieu-tri-nhu-the-nao.html', 'lang': 'vi'},
    {'id': 'longchau-than-kinh-mac', 'title': 'Tổn thương thần kinh mác (Long Châu)', 'publisher': 'nhathuoclongchau.com.vn', 'url': 'https://nhathuoclongchau.com.vn/bai-viet/ton-thuong-than-kinh-mac-dau-hieu-nhan-biet-va-bien-phap-chan-doan.html', 'lang': 'vi'},
    {'id': 'vinmec-than-kinh-chi-duoi', 'title': 'Gây mê phẫu thuật và tổn thương thần kinh chi dưới (Vinmec)', 'publisher': 'vinmec.com', 'url': 'https://www.vinmec.com/vie/bai-viet/gay-me-phau-thuat-va-ton-thuong-kinh-chi-duoi-vi', 'lang': 'vi'},
    {'id': 'hpmu-gay-te-than-kinh-ngoi', 'title': 'Gây tê thần kinh ngồi ở khoeo dưới hướng dẫn siêu âm (Tạp chí Khoa học Sức khỏe, ĐH Y Dược Hải Phòng)', 'publisher': 'vjol.info.vn', 'url': 'https://vjol.info.vn/khoahocsuckhoe-HPMU/article/download/116813/97577', 'lang': 'vi'},
]

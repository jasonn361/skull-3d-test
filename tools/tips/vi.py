"""The Vietnamese page's own memory aids (data; tools/tips/build.py writes them into the packs).

The person's rule (2026-12-28): a memory tip of the Vietnamese page is made in Vietnamese. It works with Vietnamese words, sounds
or first letters of the VTT book's terms; no English mnemonic is quoted, translated or explained there. Where no good one can be
made, the card shows none. The other good kind tells where a Latin or English name comes from and ties its meaning to the part,
like the person's own example, the clavicle: the little key that turns in its lock.

AIDS   each aid once: the text, why it holds, what it refers to, the books behind its fact (two that agree) and its cards.
ALSO   an aid that already stands on a card of one pack and fits cards of others too.
WORDS  the Vietnamese words of tips that the packs hold for both languages: the two are written each for itself.
CUT    tips that this page does not show, with the reason.
"""
READER = 'Reader of all Vietnamese tips, 2026-12-29'      # who judged them (197 tips, tools/wording/README.md)

VTT = 'vtt-bai-giang-giai-phau-2026'
EYE = ['superior_rectus', 'inferior_rectus', 'medial_rectus', 'lateral_rectus', 'superior_oblique', 'inferior_oblique', 'levator_palpebrae_superioris']
CUFF = ['muscle.supraspinatus', 'muscle.infraspinatus', 'muscle.teres_minor', 'muscle.subscapularis']
HAND = ['muscle.flexor_pollicis_brevis', 'muscle.opponens_pollicis', 'muscle.abductor_pollicis_brevis', 'muscle.lumbricals_hand']
AXILLARY = 'f.upper_limb_vessels.artery_axillary.'
LEG = 'lower_limb_muscles/muscle.'

AIDS = [
    {'id': 'vi.erector_spinae',
     'cards': ['back_muscles/muscle.iliocostalis', 'back_muscles/muscle.longissimus', 'back_muscles/muscle.spinalis'],
     'text': '“Ngoài sườn, trong gai, giữa hai là dài”: ba cột của cơ dựng sống. Cơ chậu sườn ở ngoài, cơ gai ở trong, cơ dài ở giữa.',
     'why': 'Cơ chậu sườn bám vào các xương sườn nên nằm ngoài cùng. Cơ gai bám vào các mỏm gai nên nằm sát đường giữa. Cơ dài nằm giữa hai cơ này.',
     'refers': [], 'sources': [VTT, 'kh-erector-spinae', 'wp-erector-spinae']},
    {'id': 'vi.intertubercular_sulcus',
     'cards': ['back_muscles/muscle.latissimus_dorsi', 'upper_limb/humerus.intertubercular_sulcus', 'upper_limb_muscles/muscle.pectoralis_major',
               'upper_limb_muscles/muscle.teres_major'],
     'text': '“Ngực ngoài, tròn trong, lưng rộng giữa dòng”: cơ ngực lớn bám vào mép ngoài rãnh gian củ, cơ tròn lớn bám vào mép trong, cơ lưng rộng bám vào đáy rãnh.',
     'why': '“Ngực” và “ngoài” cùng bắt đầu bằng ng, “tròn” và “trong” cùng bắt đầu bằng tr. Rãnh gian củ như một dòng nước: cơ lưng rộng ở giữa dòng, hai cơ kia ở hai bên bờ.',
     'refers': ['f.humerus.intertubercular_sulcus.latissimus_dorsi', 'f.humerus.crest_of_greater_tubercle.pectoralis_major', 'f.humerus.crest_of_lesser_tubercle.teres_major'],
     'sources': [VTT, 'tma-humerus', 'kh-humerus']},
    {'id': 'vi.extensor_retinaculum_foot',
     'cards': [LEG + 'superior_extensor_retinaculum', LEG + 'inferior_extensor_retinaculum', LEG + 'tibialis_anterior', LEG + 'extensor_hallucis_longus',
               LEG + 'extensor_digitorum_longus', LEG + 'fibularis_tertius', 'lower_limb_vessels/artery.anterior_tibial', 'lower_limb_nerves/nerve.deep_fibular'],
     'text': '“Chị Cả Đi Thăm Ngoại Bệnh”: các thành phần đi dưới mạc giữ gân duỗi ở trước cổ chân, từ trong ra ngoài.',
     'why': 'Ch – Chị: gân cơ chày trước\nC – Cả: gân cơ duỗi ngón chân cái dài\nĐ – Đi: động mạch chày trước\nTh – Thăm: thần kinh mác sâu\nNg – Ngoại: gân cơ duỗi các ngón chân dài\nB – Bệnh: gân cơ mác ba\n'
            'C là ngón Cái, Ng là các Ngón. Câu này đi thành cặp với “Chị Ngân Đi Tàu Thăm Cậu” ở sau mắt cá trong.',
     'refers': ['f.m.superior_extensor_retinaculum.beneath', 'f.m.inferior_extensor_retinaculum.beneath'],
     'sources': ['els-superior-extensor-retinaculum', 'wp-superior-extensor-retinaculum', 'knowmedge-anterior-leg']},
    {'id': 'vi.femoral_triangle',
     'cards': ['lower_limb_vessels/artery.femoral', 'lower_limb_vessels/vein.femoral', 'lower_limb_nerves/nerve.femoral'],
     'text': '“Thích Đi Tắm Biển”: các thành phần trong tam giác đùi, từ ngoài vào trong. Thần kinh đùi, động mạch đùi, tĩnh mạch đùi, hạch bạch huyết.',
     'why': 'Th – Thích: thần kinh đùi\nĐ – Đi: động mạch đùi\nT – Tắm: tĩnh mạch đùi\nB – Biển: các hạch bạch huyết\nĐi tắm biển thì cởi áo từ ngoài vào trong; câu này cũng đọc từ ngoài vào trong.',
     'refers': ['f.lower_limb_vessels.artery_femoral.femoral_triangle'], 'sources': ['tyh-mach-mau-chi', 'tma-femoral-triangle']},
    {'id': 'vi.phrenic_roots',
     'cards': ['thorax_muscles/muscle.diaphragm'],
     'text': '“Cổ ba, bốn, năm: hít thở quanh năm”: thần kinh hoành, dây thần kinh vận động cơ hoành, tách từ các thần kinh cổ C3, C4 và C5.',
     'why': 'Chữ “năm” dùng hai lần: một là số của C5, hai là “quanh năm”, vì cơ hoành làm việc không nghỉ ngày nào.',
     'refers': [], 'sources': ['tyh-tinh-mach-dau-co', 'kh-phrenic-nerve', 'tma-phrenic-nerve']},
    {'id': 'vi.diaphragm_openings',
     'cards': ['thorax_muscles/muscle.diaphragm'],
     'text': '“Tám tĩnh, mười thực, mười hai động”: ba lỗ lớn của cơ hoành. Lỗ tĩnh mạch chủ ngang đốt sống ngực VIII, lỗ thực quản ngang đốt X, lỗ động mạch chủ ngang đốt XII.',
     'why': 'Hãy nghĩ đến một ngày chủ nhật: tám giờ còn nằm yên (tĩnh), mười giờ mới ăn (thực), mười hai giờ mới vận động (động).',
     'refers': ['muscle.diaphragm.caval_opening', 'muscle.diaphragm.oesophageal_hiatus', 'muscle.diaphragm.aortic_hiatus',
                'f.diaphragm.caval_opening.identity', 'f.diaphragm.oesophageal_hiatus.identity', 'f.diaphragm.aortic_hiatus.identity'],
     'sources': ['tyh-co-mac-co-than', 'tma-diaphragm', 'wp-diaphragm']},
    {'id': 'vi.rotator_cuff',
     'cards': ['upper_limb_muscles/' + m for m in CUFF],
     'text': '“Trà Dâu, Trà Dừa”: bốn cơ chóp xoay. Cơ trên gai, cơ dưới gai, cơ tròn bé, cơ dưới vai.',
     'why': 'Tr – Trà: cơ trên gai\nD – Dâu: cơ dưới gai\nTr – Trà: cơ tròn bé\nD – Dừa: cơ dưới vai\nBa cơ đầu bám vào củ lớn xương cánh tay, theo thứ tự từ trên xuống; cơ cuối cùng bám riêng vào củ bé.',
     'refers': [], 'sources': ['kh-rotator-cuff', 'wp-rotator-cuff', 'tyh-trat-khop-vai']},
    {'id': 'vi.interossei_hand',
     'cards': ['upper_limb_muscles/muscle.dorsal_interossei_hand', 'upper_limb_muscles/muscle.palmar_interossei'],
     'text': '“Mu mở, gan gom”: các cơ gian cốt mu tay dạng (mở) các ngón tay, các cơ gian cốt gan tay khép (gom) các ngón tay.',
     'why': 'Hai chữ m đi với nhau, hai chữ g đi với nhau. Thử xòe các ngón tay rồi khép lại: xòe là nhờ các cơ gian cốt mu tay, khép là nhờ các cơ gian cốt gan tay.',
     'refers': ['f.upper_limb_muscles.dorsal_interossei_hand.action', 'f.upper_limb_muscles.palmar_interossei.action'],
     'sources': ['tma-hand-muscles', 'openstax-ap-11-5']},
    {'id': 'vi.interossei_foot',
     'cards': [LEG + 'dorsal_interossei', LEG + 'plantar_interossei'],
     'text': '“Mu mở, gan gom”: các cơ gian cốt mu chân dạng (mở) các ngón chân, các cơ gian cốt gan chân khép (gom) các ngón chân.',
     'why': 'Hai chữ m đi với nhau, hai chữ g đi với nhau. Bàn tay cũng theo câu này: cơ gian cốt mu tay dạng, cơ gian cốt gan tay khép.',
     'refers': ['f.m.dorsal_interossei.a', 'f.m.plantar_interossei.a'], 'sources': ['tma-foot-muscles', 'openstax-ap2e-lower-limb-muscles']},
    {'id': 'vi.median_hand_muscles',
     'cards': ['upper_limb_muscles/' + m for m in HAND] + ['upper_limb_nerves/nerve.median'],
     'text': '“Gà Đi Dạo Giữa sân”: các cơ ở bàn tay do thần kinh giữa chi phối. Cơ gấp ngón cái ngắn, cơ đối ngón cái, cơ dạng ngón cái ngắn, hai cơ giun I và II.',
     'why': 'G – Gà: cơ gấp ngón cái ngắn\nĐ – Đi: cơ đối ngón cái\nD – Dạo: cơ dạng ngón cái ngắn\nGi – Giữa: cơ giun I và II\nChữ “Giữa” còn nhắc luôn tên thần kinh: thần kinh giữa.',
     'refers': [], 'sources': [VTT, 'yhn-than-kinh-chi-tren', 'gpnotebook-loaf-muscles']},
    {'id': 'vi.cubital_fossa',
     'cards': ['upper_limb_muscles/muscle.bicipital_aponeurosis', 'upper_limb_vessels/artery.brachial', 'upper_limb_nerves/nerve.median'],
     'text': '“Gọi Điện Thoại”: các thành phần trong hố khuỷu (phía trước khớp khuỷu), từ ngoài vào trong. Gân cơ nhị đầu cánh tay, động mạch cánh tay, thần kinh giữa.',
     'why': 'G – Gọi: gân cơ nhị đầu cánh tay\nĐ – Điện: động mạch cánh tay\nTh – Thoại: thần kinh giữa\nGọi điện thoại thì phải gấp khuỷu, và hố khuỷu nằm ngay ở nếp gấp ấy.',
     'refers': ['f.upper_limb_muscles.bicipital_aponeurosis.function', 'f.upper_limb_vessels.artery_brachial.pulse'], 'sources': ['tma-cubital-fossa', 'osmosis-cubital-fossa']},
    {'id': 'vi.axillary_branches',
     'cards': ['upper_limb_vessels/artery.axillary'],
     'text': '“Đoạn mấy, bấy nhiêu nhánh”: động mạch nách có ba đoạn; đoạn thứ nhất cho một nhánh, đoạn thứ hai cho hai nhánh, đoạn thứ ba cho ba nhánh.',
     'why': 'Đoạn thứ nhất: động mạch ngực trên.\nĐoạn thứ hai: động mạch cùng vai ngực, động mạch ngực ngoài.\nĐoạn thứ ba: động mạch dưới vai, động mạch mũ cánh tay trước, động mạch mũ cánh tay sau.\n'
            'Cơ ngực bé bắt chéo phía trước, chia động mạch thành ba đoạn: trên, sau và dưới cơ này.',
     'refers': [AXILLARY + x for x in ('above_pectoralis_minor', 'behind_pectoralis_minor', 'below_pectoralis_minor')],
     'sources': ['uams-arteries-upper-limb', 'tma-upper-limb-arteries', 'wp-axillary-artery']},
    {'id': 'vi.thoracoacromial_branches',
     'cards': ['upper_limb_vessels/artery.thoracoacromial'],
     'text': '“Con Đường Dài Ngoằng”: bốn nhánh của động mạch cùng vai ngực. Nhánh cùng vai, nhánh đòn, nhánh delta, nhánh ngực.',
     'why': 'C – Con: nhánh cùng vai\nĐ – Đường: nhánh đòn\nD – Dài: nhánh delta\nNg – Ngoằng: nhánh ngực\nĐường thì dài ngoằng, còn thân của động mạch này lại rất ngắn: vừa tách ra đã chia bốn nhánh.',
     'refers': ['f.upper_limb_vessels.artery_thoracoacromial.function'], 'sources': ['tyh-mach-mau-chi', 'uams-arteries-upper-limb', 'wp-thoracoacromial-artery']},
    {'id': 'vi.eye_muscle_nerves',
     'cards': ['head_muscles/muscle.' + m for m in EYE] + ['head_nerves/nerve.oculomotor', 'head_nerves/nerve.trochlear', 'head_nerves/nerve.abducens'],
     'text': '“Ngoài sáu, chéo trên bốn, còn lại ba”: cơ thẳng ngoài do thần kinh VI chi phối, cơ chéo trên do thần kinh IV, các cơ nhãn cầu còn lại do thần kinh III.',
     'why': 'Tên các dây thần kinh cũng nói như vậy. Thần kinh vận nhãn ngoài (VI) đi tới cơ thẳng ngoài. Thần kinh ròng rọc (IV) đi tới cơ chéo trên, cơ có gân vòng qua ròng rọc. '
            'Thần kinh vận nhãn (III) lo mọi cơ còn lại, kể cả cơ nâng mi trên.',
     'refers': [f'f.muscle.{m}.nerve' for m in EYE], 'sources': ['tyh-mat', 'tma-extraocular', 'wp-list-muscles']},
    {'id': 'vi.hip_bone_parts',
     'cards': ['lower_limb/hip_bone', 'pelvis/hip_bone'],
     'text': '“Cánh trên, ngồi sau, mu trước”: ba phần của xương chậu. Xương cánh chậu ở trên, xương ngồi ở sau dưới, xương mu ở trước dưới.',
     'why': 'Tên nào cũng nói lên chỗ của phần ấy: cánh xòe ra ở trên, ngồi xuống thì chạm ghế ở phía sau, còn xương mu nằm ở phía trước, dưới bụng.',
     'refers': ['hip_bone.ilium', 'hip_bone.ischium', 'hip_bone.pubis', 'f.hip_bone.three_parts', 'f.hip_bone.ilium.identity', 'f.hip_bone.ischium.identity', 'f.hip_bone.pubis.identity'],
     'sources': ['tyh-xuong-khop-chi-duoi', 'wp-hip-bone', 'tma-hip-bone']},
    {'id': 'vi.leg_bones_strength',
     'cards': ['lower_limb/tibia', 'lower_limb/fibula'],
     'text': '“Chày chắc, mác mảnh”: xương chày to khỏe, chịu lực cho cẳng chân; xương mác mảnh, không phải là xương chịu lực chính.',
     'why': '“Chày” và “chắc” cùng bắt đầu bằng ch, “mác” và “mảnh” cùng bắt đầu bằng m.',
     'refers': ['f.tibia.weight_bearing', 'f.region.leg.fibula_light'], 'sources': ['dt-xuong-khop-chi-duoi', 'kh-tibia', 'tma-tibia', 'kh-fibula', 'tma-fibula']},
    {'id': 'vi.leg_bones_side',
     'cards': ['lower_limb/tibia', 'lower_limb/fibula'],
     'text': '“Chày trong nhà, mác ngoài cửa”: xương chày ở phía trong cẳng chân, xương mác ở phía ngoài.',
     'why': 'Cái chày để giã gạo trong nhà; ngọn mác là vũ khí của người lính gác ngoài cửa.',
     'refers': ['f.tibia.medial_bone', 'f.fibula.identity'], 'sources': ['tyh-xuong-khop-chi-duoi', 'kh-fibula', 'wp-fibula', 'tma-fibula']},
    {'id': 'vi.cruciate_fingers', 'kind': 'do-it',
     'cards': ['lower_limb/femur.intercondylar_fossa', 'lower_limb_ligaments/lig.anterior_cruciate', 'lower_limb_ligaments/lig.posterior_cruciate'],
     'text': 'Bắt chéo ngón giữa lên trên ngón trỏ, rồi úp bàn tay ấy lên đầu gối cùng bên: ngón giữa chỉ hướng của dây chằng chéo trước, ngón trỏ chỉ hướng của dây chằng chéo sau.',
     'why': 'Ngón giữa nằm trên và chếch vào trong, như dây chằng chéo trước nằm phía trước, đi từ lồi cầu ngoài xuống dưới và vào trong. Ngón trỏ nằm dưới và chếch ra ngoài, như dây chằng chéo sau nằm phía sau, đi từ lồi cầu trong xuống dưới và ra ngoài.',
     'refers': ['f.femur.intercondylar_fossa.acl', 'f.femur.intercondylar_fossa.pcl'], 'sources': ['epomedicine-cruciate-mnemonics', 'tma-femur', 'kh-femur']},
    {'id': 'vi.toe_phalanges', 'cards': ['lower_limb/phalanges'],
     'text': '“Cái hai, khác ba”: ngón chân cái chỉ có hai đốt, các ngón khác có ba đốt, giống hệt bàn tay.',
     'why': 'Ngón cái ở tay và ở chân cùng một luật: thiếu đốt giữa, chỉ có đốt gần và đốt xa. Học một lần là nhớ cho cả hai.',
     'refers': ['f.phalanges.big_toe_two'], 'sources': [VTT, 'kh-phalanges-of-the-foot', 'wp-toe']},
    {'id': 'vi.vomer_name', 'kind': 'name', 'type': 'name-meaning', 'label': 'Nghĩa của tên',
     'cards': ['skull/vomer'],
     'text': 'Tên Latin vomer có nghĩa là lưỡi cày; tiếng Việt gọi xương này là lá mía.',
     'why': 'Lưỡi cày và lá mía đều mỏng và dẹt. Xương này cũng vậy: một mảnh xương mỏng dựng đứng trên đường giữa, tạo nên phần sau dưới của vách mũi.',
     'refers': ['f.vomer.name', 'f.vomer.identity', 'f.vomer.septum'], 'sources': ['wp-vomer', 'kh-vomer']},
    {'id': 'vi.foramen_magnum',
     'cards': ['skull/occipital_bone.foramen_magnum'],
     'text': '“Hành Mùi Đầy Phở”: bốn thành phần chính đi qua lỗ lớn xương chẩm. Hành não, màng não, các động mạch đốt sống, rễ tủy của các thần kinh phụ.',
     'why': 'H – Hành: hành não\nM – Mùi: màng não\nĐ – Đầy: các động mạch đốt sống\nPh – Phở: rễ tủy của các thần kinh phụ\nChữ “Hành” trong tô phở chính là “hành” trong hành não.',
     'refers': ['f.occipital_bone.foramen_magnum', 'f.occipital_bone.foramen_magnum.lm_contents'], 'sources': ['tma-cranial-foramina', 'wp-foramen-magnum', 'kh-occipital-bone']},
    {'id': 'vi.superior_orbital_fissure',
     'cards': ['skull/sphenoid_bone.superior_orbital_fissure'],
     'text': '“Ba, bốn, năm, sáu rủ nhau qua khe”: các thần kinh sọ đi qua khe ổ mắt trên vào ổ mắt là dây III, dây IV, nhánh mắt của dây V (V1) và dây VI.',
     'why': 'Bốn số liền nhau, chỉ cần nhớ thêm rằng dây V chỉ góp nhánh thứ nhất. Ba dây III, IV và VI vận động các cơ nhãn cầu; nhánh mắt thu nhận cảm giác.',
     'refers': ['f.sphenoid_bone.superior_orbital_fissure.lm_contents'], 'sources': ['kh-sphenoid-bone', 'wp-superior-orbital-fissure', 'tyh-12-than-kinh-so']},
    {'id': 'vi.vertebra_counts',
     'cards': ['vertebral_column/cervical_vertebrae', 'vertebral_column/thoracic_vertebrae', 'vertebral_column/lumbar_vertebrae'],
     'text': '“Bảy ngày, mười hai tháng, năm ngón”: 7 đốt sống cổ, 12 đốt sống ngực, 5 đốt sống thắt lưng.',
     'why': 'Một tuần có bảy ngày, một năm có mười hai tháng, một bàn tay có năm ngón: ba con số quen thuộc, xếp đúng thứ tự từ cổ xuống thắt lưng.',
     'refers': ['f.cervical_vertebrae.seven', 'f.thoracic_vertebrae.twelve', 'f.lumbar_vertebrae.five'], 'sources': ['tyh-xuong-khop-than', 'tma-cervical-spine', 'tma-thoracic-spine', 'tma-lumbar-spine']},
]

# home card and id of an aid that a pack holds already: the further cards it fits, with the fact it covers there
ALSO = [
    ('lower_limb/tibia.medial_malleolus', 'tibia.medial_malleolus.r1.vi',
     [LEG + 'flexor_retinaculum_foot', LEG + 'tibialis_posterior', LEG + 'flexor_digitorum_longus', LEG + 'flexor_hallucis_longus', 'lower_limb_vessels/artery.posterior_tibial',
      'lower_limb_vessels/vein.posterior_tibial', 'lower_limb_nerves/nerve.tibial'], ['f.m.flexor_retinaculum_foot.beneath']),
    ('lower_limb/femur.popliteal_surface', 'femur.popliteal_surface.r1.vi',
     ['lower_limb_vessels/artery.popliteal', 'lower_limb_vessels/vein.popliteal', 'lower_limb_nerves/nerve.tibial'], []),
    ('lower_limb/femur.intercondylar_fossa', 'femur.intercondylar_fossa.t4.vi',
     ['lower_limb_ligaments/lig.anterior_cruciate', 'lower_limb_ligaments/lig.posterior_cruciate'], []),
    ('lower_limb/tibia.medial_surface', 'tibia.medial_surface.t1.vi', [LEG + 'sartorius', LEG + 'gracilis', LEG + 'semitendinosus'], []),
]

# tip id -> what the Vietnamese page says there. A name tip ties the meaning of the name to the bone in the hand.
NAMED = 'Nhiều cơ vùng lưỡi, hầu, cổ và thanh quản được đặt tên theo hai chỗ bám.'
SUPRAHYOID = {
    'text': '“Nhớ Trâm Hay Cười”: bốn cơ trên móng. Cơ nhị thân, cơ trâm móng, cơ hàm móng, cơ cằm móng.',
    'why': 'Nh – Nhớ: cơ nhị thân\nTr – Trâm: cơ trâm móng\nH – Hay: cơ hàm móng\nC – Cười: cơ cằm móng\nTên cô Trâm chính là chữ “trâm” trong trâm móng. Cả bốn cơ đều bám vào xương móng và nằm ở phía trên xương này.',
    'caveat': 'Cơ nhị thân bám vào xương móng qua một quai sợi ôm lấy gân giữa của cơ này.'}
RETINACULUM = {
    'text': 'Tên “retinaculum” bắt nguồn từ tiếng Latin retinere, có nghĩa là giữ lại: mạc giữ là dải băng giữ các gân.',
    'why': 'Mạc giữ các gân nằm sát xương khi khớp cử động, như dây đồng hồ giữ mặt đồng hồ sát cổ tay.'}
WORDS = {
    # after the clavicle tip: the name leads to the bone
    'scaphoid.t1': {
        'text': 'Tên scaphoid bắt nguồn từ tiếng Hy Lạp, có nghĩa là hình chiếc thuyền; tiếng Việt cũng gọi là xương thuyền.',
        'why': 'Lòng thuyền là mặt khớp lõm của xương: chỏm tròn của xương cả nằm trong đó, như người khách ngồi trong thuyền.'},
    'lunate.t1': {
        'text': 'Tên lunate bắt nguồn từ tiếng Latin luna, mặt trăng; tiếng Việt cũng gọi là xương nguyệt.',
        'why': 'Nhìn nghiêng, xương cong như trăng lưỡi liềm, và chỗ lõm của vầng trăng ôm lấy chỏm xương cả.'},
    'triquetrum.t1': {
        'text': 'Tên triquetrum có nghĩa là “có ba góc”, hợp với hình tháp của xương này.',
        'why': 'Hình dung một hạt đậu đính trên mặt trước ngọn tháp: xương đậu nằm trên mặt trước của xương tháp.'},
    'pisiform.t1': {
        'text': 'Tên pisiform có nghĩa là hình hạt đậu; tiếng Việt gọi là xương đậu.',
        'why': 'Xương nhỏ và tròn như hạt đậu, nằm trong gân cơ gấp cổ tay trụ. Bạn sờ thấy hạt đậu này ngay dưới da, ở mặt gan tay của cổ tay, phía ngón út.'},
    'hamate.t1': {
        'text': 'Tên hamate bắt nguồn từ tiếng Latin hamus, cái móc; tiếng Việt gọi là xương móc.',
        'why': 'Cái móc nhô ra ở mặt gan tay của xương, phía ngón út; mạc giữ gân gấp bám vào chính cái móc này.'},
    'sacrum.t1': {
        'text': 'Tên sacrum bắt nguồn từ tiếng Latin os sacrum, có nghĩa là xương thiêng.',
        'why': 'Còn tên tiếng Việt chỉ luôn chỗ của xương: xương cùng nằm ở tận cùng của cột sống, dưới đó chỉ còn xương cụt.'},
    'coccyx.t1': {
        'text': 'Tên coccyx bắt nguồn từ tiếng Hy Lạp, có nghĩa là chim cúc cu, vì xương này trông giống mỏ chim cúc cu.',
        'why': 'Hình dung một cái mỏ chim nhỏ, cong ra trước, ở đầu dưới của cột sống.'},
    'sternum.t1': {
        'text': 'Tên sternum bắt nguồn từ tiếng Hy Lạp sternon, có nghĩa là ngực.',
        'why': 'Đặt tay lên giữa ngực là chạm vào xương này: xương ức nằm ngay dưới da, trên đường giữa.'},
    'xiphoid_process.t1': {
        'text': 'Tên xiphoid bắt nguồn từ tiếng Hy Lạp xiphos, có nghĩa là thanh kiếm; tiếng Việt cũng gọi là mỏm mũi kiếm.',
        'why': 'Cả xương ức như một thanh kiếm hướng mũi xuống dưới: cán ức là cán kiếm, thân xương ức là lưỡi kiếm, mỏm mũi kiếm là mũi kiếm.'},
    'humerus.trochlea.t1': {
        'text': 'Tên trochlea trong tiếng Latin có nghĩa là ròng rọc; tiếng Việt cũng gọi là ròng rọc xương cánh tay.',
        'why': 'Khi gấp khuỷu, khuyết ròng rọc của xương trụ trượt quanh ròng rọc này như sợi dây chạy trên bánh xe.'},
    'axis.t1': {
        'text': 'Tên axis trong tiếng Latin có nghĩa là cái trục; tiếng Việt cũng gọi là đốt trục.',
        'why': 'Khi lắc đầu, đốt đội mang theo đầu xoay quanh cái trục này.'},
    'axis.dens.t1': {
        'text': 'Dens trong tiếng Latin có nghĩa là răng: mỏm này nhô lên như một chiếc răng, nên tiếng Việt gọi là răng đốt trục.',
        'why': 'Chiếc răng đứng ngay sau cung trước đốt đội; khi lắc đầu, đốt đội xoay quanh chiếc răng ấy.'},
    # better said by the reader of 2026-12-29
    'sphenoid_bone.r2.vi': {
        'text': '“Khỉ Tròn Béo Gãi Râu”: các lỗ của hố sọ giữa. Khe ổ mắt trên, lỗ tròn, lỗ bầu dục, lỗ gai xếp từ trước ra sau; lỗ rách nằm ở phía trong.',
        'why': 'K – Khỉ: khe ổ mắt trên\nT – Tròn: lỗ tròn\nB – Béo: lỗ bầu dục\nG – Gãi: lỗ gai\nR – Râu: lỗ rách\nBốn lỗ đầu nằm trong xương bướm; lỗ rách nằm giữa xương bướm, xương thái dương và xương chẩm.'},
    'hyoid_bone.r1.vi': SUPRAHYOID, 'muscle.digastric.t2': SUPRAHYOID, 'muscle.stylohyoid.t2': SUPRAHYOID, 'muscle.mylohyoid.t2': SUPRAHYOID, 'muscle.geniohyoid.t2': SUPRAHYOID,
    'sphenoid_bone.optic_canal.r5.vi': {
        'text': 'Qua ống thị giác, thần kinh thị giác khoác áo màng cứng, dắt theo động mạch mắt.',
        'why': 'Người đi qua ống: thần kinh thị giác, trùng tên với ống.\nChiếc áo: bao màng cứng bọc quanh thần kinh.\nBạn đi cùng: động mạch mắt.'},
    'muscle.genioglossus.t1': {'why': NAMED}, 'muscle.hyoglossus.t1': {'why': NAMED}, 'muscle.stylopharyngeus.t1': {'why': NAMED},
    'muscle.sternocleidomastoid.t1': {'why': 'Ba chữ trong tên là ba chỗ bám: hai chỗ ở dưới (xương ức, xương đòn), một chỗ ở trên (mỏm chũm).'},
    **{i: RETINACULUM for i in ('muscle.flexor_retinaculum_hand.t1', 'muscle.extensor_retinaculum_hand.t2', 'muscle.superior_extensor_retinaculum.t2', 'muscle.inferior_extensor_retinaculum.t2',
                                'muscle.superior_fibular_retinaculum.t1', 'muscle.inferior_fibular_retinaculum.t1', 'muscle.flexor_retinaculum_foot.t2')},
    'muscle.extensor_retinaculum_hand.t1.vi': {
        'text': '“Hai, hai, một; hai, một, một”: số cơ có gân đi qua từng ngăn trong sáu ngăn, đếm từ phía ngón cái.',
        'why': 'Đọc liền như đọc số điện thoại: 221 – 211. Dãy số giữ đúng thứ tự sáu ngăn, từ ngoài vào trong.'},
    'femur.trochanteric_fossa.t1': {
        'text': 'Hố mấu chuyển còn có tên là “hố ngón tay”: một hố nhỏ nằm khuất ở mặt trong mấu chuyển lớn.',
        'why': 'Cái tên gợi một động tác: trên xương khô, ấn đầu ngón tay vào mặt trong mấu chuyển lớn là chạm vào hố.'},
    'tibia.t2': {
        'text': 'Tên tibia trong tiếng Latin cũng là tên của ống sáo: xương chày như một ống sáo dài trong cẳng chân.',
        'why': 'Tiếng Việt cũng gọi chỗ này bằng hình cái ống: ống chân, ống quyển.'},
    'tibia.medial_surface.t1.vi': {
        'text': '“Mẹ Thương Bé”: ba gân ở chân ngỗng, từ trước ra sau. Cơ may, cơ thon, cơ bán gân.',
        'why': 'M – Mẹ: cơ may\nTh – Thương: cơ thon\nB – Bé: cơ bán gân\nBa gân xếp theo thứ tự ấy ở phần trên mặt trong xương chày.'},
    'tarsals.t5': {
        'text': 'Chiếc ghe chở ba cái nêm, bên cạnh có cái hộp: xương ghe, ba xương chêm và xương hộp.',
        'why': 'Chêm là cái nêm. Các tên navicular, cuneiform, cuboid cũng dùng những hình ấy: chiếc thuyền nhỏ, hình cái nêm, giống khối vuông.'},
    'cuboid.t1': {
        'text': 'Xương hộp như một cái hộp vuông đặt ở bờ ngoài bàn chân.',
        'why': 'Tên cuboid cũng có nghĩa là giống khối vuông.'},
    'sesamoids_foot.t1': {
        'text': 'Xương vừng nhỏ như hạt vừng: hai “hạt vừng” nằm dưới gốc ngón chân cái.',
        'why': 'Tên sesamoid cũng có nghĩa là giống hạt vừng.'},
    'muscle.articularis_genus.t1': {
        'text': 'Tên nói luôn công việc: cơ khớp gối lo cho chính bao khớp gối, kéo bao lên khi duỗi gối.',
        'why': 'Cơ bám vào bao khớp gối. Tên Latin articularis genus cũng có nghĩa là “thuộc khớp gối”.'},
    'nose.septal_cartilage.t1': {
        'text': 'Vách mũi “trước mềm, sau cứng”: phía trước là sụn vách mũi, phía sau là xương (mảnh thẳng đứng xương sàng, xương lá mía).',
        'why': 'Lay nhẹ chóp mũi thì mũi lắc theo được, vì phần phía trước là sụn.'},
}

# Tips that do not help a Vietnamese student to remember (the reader's judgement, 2026-12-29). The page does not show them; an
# English one goes on standing on the English page.
CUT = {
    'facial.r2.vi': 'does the same as “Lão Xẩm Mải Hát Hò Khắp Góc Làng” and leaves the mandible out',
    'humerus.t1': '“shoulder or arm” gives no picture',
    'carpals.t1.vi': 'reads the distal row backwards, two words with Th side by side',
    'carpals.t2.vi': 'four words with Th for four bones; the plain names in two halves are shorter and surer',
    'muscle.palmar_aponeurosis.t1': 'explains the word, says nothing about the aponeurosis',
    'muscle.palmaris_brevis.t1': 'only translates the name',
    'hip_bone.acetabulum.t2': 'does the same as hip_bone.acetabulum.t1',
    'tibia.soleal_line.t1': 'only says the name again',
    'tibia.medial_surface.t4.vi': 'its sentence, the better one, now stands in tibia.medial_surface.t1.vi',
    'calcaneus.t1': 'everybody knows the heel',
    'metatarsals.t13.vi': 'harder than what it is to help with', 'phalanges.t13.vi': 'harder than what it is to help with',
    'phalanges.t1': 'the name hallux is not explained; vi.toe_phalanges stands in its place',
    'muscle.quadratus_plantae.t1': 'only says the name again',
    'muscle.plantar_aponeurosis.t1': 'only translates the name',
    'muscle.psoas_minor.t1': 'only translates the name',
    'muscle.palatopharyngeus.t1': 'only says the name again',
}
BOOKS = {}

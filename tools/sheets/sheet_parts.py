"""The retinacula and aponeuroses of the arm and the leg: names, place in the parts tree, facts, rows, memory tips.

One entry per part (the model has it as muscle.<id>_r). content.py writes it into the packs, landmarks.py paints the
places (MARKS), build.py makes the models.

  names    the VTT book (page in `vtt`), in sentence case; `alt` = "còn gọi", from the Hanoi textbook (testyhoc.vn);
           `alt_en` = "also called", said by two sources; `la` = the TA98 term
  place    where VTT teaches it: (the group or region of the parts tree, the part or group it stands after; None =
           first). The book's page decides: the retinacula of the ankle stand with the muscles whose tendons they hold
  lines    the card: (key, kind, vi, en, sources), two sources or more for every line, all read; `more` shows only
           under "Đầy đủ"
  kind     'tendon': the common tendon of muscles, with an origin and an insertion as the calcaneal tendon has them (all
           others are aponeuroses and retinacula)
  joins    what it is attached to: (relation type, far end, the key of the line that says it[, depth])
  onward   what goes on from it: (relation type, that part, the key of the line)
  under    what runs beneath it, said by the line `beneath` (or the one named in `under_line`), in the textbook's order;
           (part, n): in compartment n
  tips     (kind, vi, en, why vi, why en, sources). A mnemonic of English words is quoted in the Vietnamese view too,
           with each word explained; `tip_on` = the line that a tip on the name belongs to (else what it does)
"""
VTT = 'vtt-bai-giang-giai-phau-2026'
HAN_HAND, HAN_FOOT = 'tyh-co-cang-tay-ban-tay', 'tyh-co-cang-chan-ban-chan'     # the Hanoi textbook

HOLDS = ('name',
         'Tên “retinaculum” bắt nguồn từ tiếng Latin retinere, có nghĩa là giữ lại; tên tiếng Việt “mạc giữ” dịch đúng nghĩa đó.',
         'The name retinaculum is derived from the Latin retinere, to hold back.',
         'Mạc giữ các gân nằm sát xương khi khớp cử động.', 'The band holds the tendons against the bones while the joint moves.',
         ['merriam-webster-retinaculum', 'wp-fibular-retinacula'])


def words(phrase, said_vi, said_en, vi, en, why_vi, why_en, src):
    """A mnemonic of English words: the same sentence in both views, each word with the part it stands for."""
    return ('rule', f'“{phrase}” (giữ nguyên tiếng Anh): {said_vi}. {vi}.', f'{phrase}: {said_en}. {en}.', why_vi, why_en, src)


INITIALS = ('Các chữ cái đầu giữ đúng thứ tự các thành phần.', 'The initials keep the structures in order.')

ARM = {
    'bicipital_aponeurosis': dict(
        vi='trẽ cân cơ nhị đầu cánh tay', en='bicipital aponeurosis', vtt=86, alt=[], alt_en=['lacertus fibrosus'],
        la='aponeurosis musculi bicipitis brachii', home='arm', place=('m_arm_ant', 'muscle.biceps_brachii'),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: tách ra từ gân cơ nhị đầu cánh tay ở trước khuỷu, đi xuống dưới và vào trong, rồi lẫn vào mạc cẳng tay.',
             'Attachments: from the tendon of biceps brachii in front of the elbow, downwards and medially into the fascia of the forearm.',
             [VTT, 'wp-bicipital-aponeurosis', 'els-bicipital-aponeurosis']),
            ('function', 'function',
             'Chức năng: che phủ và bảo vệ động mạch cánh tay và thần kinh giữa ở hố khuỷu.',
             'Function: covers and protects the brachial artery and the median nerve in the cubital fossa.',
             ['wp-bicipital-aponeurosis', 'kh-bicipital-aponeurosis', 'els-bicipital-aponeurosis'])],
        more=[
            ('vein', 'clinical',
             'Tĩnh mạch giữa khuỷu, nơi hay lấy máu, nằm nông hơn trẽ cân này; động mạch cánh tay và thần kinh giữa nằm sâu hơn.',
             'The median cubital vein, a common site for taking blood, lies superficial to it; the brachial artery and the median nerve lie deep to it.',
             ['wp-bicipital-aponeurosis', 'els-bicipital-aponeurosis', 'tma-cubital-fossa'])],
        joins=[('origin', 'muscle.biceps_brachii', 'attachments')],
        under=['artery.brachial', 'nerve.median'], under_line='function',
        tips=[words('Really Need Beer To Be At My Nicest',
                    'các thành phần trong hố khuỷu, từ ngoài vào trong', 'the contents of the cubital fossa from lateral to medial',
                    'Radial Nerve (thần kinh quay), Biceps Tendon (gân cơ nhị đầu cánh tay), Brachial Artery (động mạch cánh tay), Median Nerve (thần kinh giữa)',
                    'Radial Nerve, Biceps Tendon, Brachial Artery, Median Nerve',
                    'Trẽ cân tách ra từ gân và phủ lên hai thành phần cuối: động mạch cánh tay và thần kinh giữa.',
                    'The aponeurosis arises from the tendon and covers the last two: the brachial artery and the median nerve.',
                    ['tma-cubital-fossa', 'osmosis-cubital-fossa'])]),
    'palmar_aponeurosis': dict(
        vi='cân gan tay', en='palmar aponeurosis', vtt=92, alt=[], alt_en=[],
        la='aponeurosis palmaris', home='hand', place=('hand', None),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: đỉnh dính vào mạc giữ gân gấp và gân cơ gan tay dài; nền chia thành bốn dải tới bốn ngón tay (trừ ngón cái), tận hết ở bao xơ của các gân gấp.',
             'Attachments: the apex joins the flexor retinaculum and the tendon of palmaris longus; the base divides into four bands, one to each finger (not the thumb), which end in the fibrous sheaths of the flexor tendons.',
             ['tma-hand-fascia', 'wp-palmar-aponeurosis', HAN_HAND]),
            ('function', 'function',
             'Chức năng: giúp bàn tay cầm nắm chắc và bảo vệ các gân gấp nằm bên dưới.',
             'Function: improves the grip of the hand and protects the flexor tendons beneath it.',
             ['kh-palmar-aponeurosis', 'tma-hand-fascia'])],
        more=[
            ('dupuytren', 'clinical',
             'Co cứng Dupuytren: cân gan tay dày lên và co ngắn dần, kéo các ngón tay gập lại; hay gặp nhất ở ngón nhẫn, rồi đến ngón út.',
             "Dupuytren's contracture: the palmar aponeurosis thickens and slowly shortens, pulling the fingers into flexion; the ring finger is affected most often, then the little finger.",
             ['tma-hand-fascia', 'wp-dupuytrens-contracture', 'medlineplus-dupuytren-contracture', 'msd-co-cung-dupuytren'])],
        joins=[('attaches_to', 'muscle.flexor_retinaculum_hand', 'attachments')],
        under=['muscle.flexor_digitorum_superficialis', 'muscle.flexor_digitorum_profundus'], under_line='function',
        tips=[('name',
               'Tên “aponeurosis” bắt nguồn từ tiếng Hy Lạp, chỉ phần của cơ chuyển thành gân; tiếng Việt gọi là “cân”.',
               'The name aponeurosis is derived from the Greek for the part of a muscle that becomes a tendon.',
               'Gân cơ gan tay dài tỏa rộng ra thành cân gan tay.', 'The tendon of palmaris longus spreads out into the palmar aponeurosis.',
               ['merriam-webster-aponeurosis', 'dictionary-aponeurosis'])]),
    'flexor_retinaculum_hand': dict(
        vi='mạc giữ gân gấp', en='flexor retinaculum of the hand', vtt=93, alt=['hãm gân gấp'], alt_en=['transverse carpal ligament'],
        la='retinaculum musculorum flexorum', home='hand', place=('hand', 'muscle.palmar_aponeurosis'),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: phía trong vào xương đậu và móc xương móc; phía ngoài vào củ xương thuyền và củ xương thang.',
             'Attachments: medially, the pisiform and the hook of the hamate; laterally, the tubercles of the scaphoid and the trapezium.',
             [VTT, HAN_HAND, 'tma-carpal-tunnel', 'wp-flexor-retinaculum-hand']),
            ('beneath', 'course',
             'Đi dưới mạc, trong ống cổ tay: các gân cơ gấp các ngón nông và cơ gấp các ngón sâu, gân cơ gấp ngón cái dài và thần kinh giữa.',
             'Beneath it, in the carpal tunnel: the tendons of flexor digitorum superficialis and flexor digitorum profundus, the tendon of flexor pollicis longus and the median nerve.',
             ['tma-carpal-tunnel', 'wp-carpal-tunnel', 'kh-carpal-tunnel']),
            ('function', 'function',
             'Chức năng: cùng các xương cổ tay tạo thành ống cổ tay; giữ các gân gấp không bật ra ngoài khi gấp cổ tay.',
             'Function: forms the carpal tunnel with the carpal bones and prevents the flexor tendons from bowstringing when the wrist is flexed.',
             [VTT, 'tma-hand-fascia'])],
        more=[
            ('carpal_tunnel_syndrome', 'clinical',
             'Hội chứng ống cổ tay: thần kinh giữa bị chèn ép trong ống, gây tê và đau ở vùng do thần kinh này chi phối. Khi phải mổ, mạc giữ gân gấp được cắt để giải ép.',
             'Carpal tunnel syndrome: the median nerve is compressed in the tunnel, with numbness and pain in the area it supplies. When surgery is needed, the flexor retinaculum is divided to relieve the pressure.',
             ['tma-carpal-tunnel', 'wp-flexor-retinaculum-hand'])],
        joins=[('attaches_to', 'scaphoid.tubercle', 'attachments'), ('attaches_to', 'trapezium.tubercle', 'attachments'),
               ('attaches_to', 'pisiform', 'attachments'), ('attaches_to', 'hamate.hook', 'attachments'), ('forms', 'space.carpal_tunnel', 'function')],
        under=['muscle.flexor_digitorum_superficialis', 'muscle.flexor_digitorum_profundus', 'muscle.flexor_pollicis_longus', 'nerve.median'],
        through='space.carpal_tunnel',
        tips=[HOLDS]),
    'extensor_retinaculum_hand': dict(
        vi='mạc giữ gân các cơ duỗi', en='extensor retinaculum of the hand', vtt=95, alt=['hãm gân duỗi'], alt_en=[],
        la='retinaculum musculorum extensorum', home='hand', place=('hand', 'm_hand_middle'),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: phía ngoài vào đầu dưới xương quay; phía trong vào xương tháp và xương đậu.',
             'Attachments: laterally, the lower end of the radius; medially, the triquetrum and the pisiform.',
             ['els-extensor-retinaculum-wrist', 'rp-extensor-retinaculum-wrist']),
            ('beneath', 'course',
             'Đi dưới mạc, trong sáu ngăn từ ngoài vào trong: 1. cơ dạng ngón cái dài và cơ duỗi ngón cái ngắn; 2. cơ duỗi cổ tay quay dài và cơ duỗi cổ tay quay ngắn; '
             '3. cơ duỗi ngón cái dài; 4. cơ duỗi các ngón và cơ duỗi ngón trỏ; 5. cơ duỗi ngón út; 6. cơ duỗi cổ tay trụ.',
             'Beneath it, in six compartments from lateral to medial: 1. abductor pollicis longus and extensor pollicis brevis; 2. extensor carpi radialis longus and extensor carpi radialis brevis; '
             '3. extensor pollicis longus; 4. extensor digitorum and extensor indicis; 5. extensor digiti minimi; 6. extensor carpi ulnaris.',
             ['tma-extensor-compartments-wrist', 'wp-extensor-compartments-wrist', 'epomedicine-wrist-extensor-compartments']),
            ('function', 'function',
             'Chức năng: giữ các gân duỗi sát cổ tay, không bật lên khi duỗi cổ tay.',
             'Function: holds the extensor tendons against the wrist and prevents them from bowstringing when the wrist is extended.',
             ['tma-hand-fascia', 'els-extensor-retinaculum-wrist'])],
        more=[
            ('de_quervain', 'clinical',
             'Viêm bao gân de Quervain: viêm các gân trong ngăn thứ nhất, gây đau và sưng ở cổ tay phía ngón cái.',
             "De Quervain's tenosynovitis: inflammation of the tendons in the first compartment, with pain and swelling on the radial side of the wrist.",
             ['tma-extensor-compartments-wrist', 'wp-extensor-compartments-wrist'])],
        joins=[('attaches_to', 'radius', 'attachments'), ('attaches_to', 'triquetrum', 'attachments'), ('attaches_to', 'pisiform', 'attachments')],
        under=[('muscle.abductor_pollicis_longus', 1), ('muscle.extensor_pollicis_brevis', 1), ('muscle.extensor_carpi_radialis_longus', 2), ('muscle.extensor_carpi_radialis_brevis', 2),
               ('muscle.extensor_pollicis_longus', 3), ('muscle.extensor_digitorum', 4), ('muscle.extensor_indicis', 4), ('muscle.extensor_digiti_minimi', 5), ('muscle.extensor_carpi_ulnaris', 6)],
        tips=[('rule',
               '2-2-1-2-1-1: số cơ có gân đi qua từng ngăn trong sáu ngăn, đếm từ phía ngón cái.',
               '2-2-1-2-1-1: the number of muscles whose tendons run in each of the six compartments, counted from the thumb side.',
               'Dãy số giữ đúng thứ tự sáu ngăn, từ ngoài vào trong.', 'The numbers keep the six compartments in order, from lateral to medial.',
               ['epomedicine-wrist-extensor-compartments', 'orthofixar-wrist-extensor-compartments']), HOLDS]),
}

BOTH_FIBULAR = ('Đi dưới mạc: gân cơ mác dài và gân cơ mác ngắn.', 'Beneath it: the tendons of fibularis longus and fibularis brevis.')

LEG = {
    'quadriceps_tendon': dict(
        vi='gân cơ tứ đầu đùi', en='quadriceps tendon', vtt=115, alt=[], alt_en=[],
        la=None, home='thigh', place=('m_thigh_ant', 'muscle.vastus_medialis'), kind='tendon',
        lines=[
            ('o', 'attachment',
             'Nguyên ủy: gân chung của cơ thẳng đùi, cơ rộng ngoài, cơ rộng trong và cơ rộng giữa.',
             'Origin: the united tendons of rectus femoris, vastus lateralis, vastus medialis and vastus intermedius.',
             [VTT, 'tma-anterior-thigh', 'wp-quadriceps-tendon']),
            ('i', 'attachment',
             'Bám tận: nền xương bánh chè.',
             'Insertion: the base of the patella.',
             ['tma-patella', 'kh-patella', 'wp-patella', 'wp-quadriceps-tendon']),
            ('a', 'function',
             'Chức năng: truyền lực kéo của cơ tứ đầu đùi tới xương bánh chè, làm duỗi cẳng chân tại khớp gối.',
             'Function: transmits the pull of quadriceps femoris to the patella, extending the knee.',
             [VTT, 'tma-anterior-thigh', 'wp-quadriceps-tendon']),
            ('continues', 'course',
             'Dưới xương bánh chè, gân tiếp tục thành dây chằng bánh chè, tới lồi củ chày.',
             'Below the patella it continues as the patellar ligament, to the tibial tuberosity.',
             [VTT, 'wp-patellar-tendon', 'tma-knee-joint'])],
        more=[
            ('layers', 'structure',
             'Gân có thể chia làm ba lớp: lớp nông là gân cơ thẳng đùi, lớp giữa là gân cơ rộng trong và cơ rộng ngoài, lớp sâu là gân cơ rộng giữa.',
             'It can be divided into three layers: a superficial layer from rectus femoris, a middle layer from vastus medialis and vastus lateralis, and a deep layer from vastus intermedius.',
             [VTT, 'fsm-knee-extensor-mechanism', 'waligora-2009-quadriceps-tendon']),
            ('sides', 'course',
             'Một số sợi của cơ rộng trong và cơ rộng ngoài đi dọc hai bờ xương bánh chè, tạo thành mạc giữ bánh chè trong và ngoài.',
             'Some fibres of vastus medialis and vastus lateralis run down beside the patella and form the medial and lateral patellar retinacula.',
             [VTT, 'wp-patellar-tendon']),
            ('rupture', 'clinical',
             'Khi đứt hoàn toàn gân cơ tứ đầu đùi, người bệnh không duỗi được khớp gối; tổn thương này hay gặp hơn sau 40 tuổi.',
             'Complete rupture of the quadriceps tendon: the knee cannot be extended; more common after the age of 40.',
             ['sp-quadriceps-tendon-rupture', 'fsm-knee-extensor-mechanism'])],
        joins=[*(('origin', f'muscle.{m}', 'o') for m in ('rectus_femoris', 'vastus_lateralis', 'vastus_medialis', 'vastus_intermedius')), ('insertion', 'patella.base', 'i')],
        onward=('continuation_of', 'lig.patellar', 'continues'),
        under=[], tip_on='o',
        tips=[('name',
               'Tên Latin “quadriceps” nghĩa là bốn đầu; tên tiếng Việt “tứ đầu” dịch đúng nghĩa đó.',
               'Quadriceps means “four-headed” in Latin.',
               'Bốn cơ cùng tận hết ở gân này: cơ thẳng đùi, cơ rộng ngoài, cơ rộng trong và cơ rộng giữa.', 'Four muscles end in this tendon: rectus femoris, vastus lateralis, vastus medialis and vastus intermedius.',
               ['wp-quadriceps', 'dictionary-quadriceps'])]),
    'superior_extensor_retinaculum': dict(
        vi='mạc giữ gân duỗi trên', en='superior extensor retinaculum', vtt=124, alt=['hãm gân cơ duỗi trên'], alt_en=['transverse crural ligament'],
        la='retinaculum musculorum extensorum superius', home='leg', place=('m_leg_ant', 'muscle.fibularis_tertius'),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: bắc ngang từ bờ trước xương mác sang bờ trước xương chày, ở đầu dưới hai xương, ngay trên khớp cổ chân.',
             'Attachments: extends from the anterior border of the fibula to the anterior border of the tibia at their lower ends, just above the ankle joint.',
             [HAN_FOOT, 'kh-fascias-leg-foot', 'els-superior-extensor-retinaculum']),
            ('beneath', 'course',
             'Đi dưới mạc, từ trong ra ngoài: gân cơ chày trước, gân cơ duỗi ngón chân cái dài, bó mạch chày trước, thần kinh mác sâu, gân cơ duỗi các ngón chân dài và cơ mác ba.',
             'Beneath it, from medial to lateral: the tendons of tibialis anterior and extensor hallucis longus, the anterior tibial vessels, the deep fibular nerve, and the tendons of extensor digitorum longus and fibularis tertius.',
             ['els-superior-extensor-retinaculum', 'wp-superior-extensor-retinaculum', 'wp-anatomy-mnemonics', 'knowmedge-anterior-leg']),
            ('function', 'function',
             'Chức năng: khi gấp mu chân, giữ các gân duỗi sát cổ chân, không để các gân này bật ra phía trước.',
             'Function: holds the extensor tendons against the ankle and keeps them from bowstringing forwards in dorsiflexion.',
             ['kh-fascias-leg-foot', 'els-superior-extensor-retinaculum'])],
        more=[
            ('superficial_fibular_nerve', 'course',
             'Thần kinh mác nông đi phía trước mạc này, không đi bên dưới.',
             'The superficial fibular nerve passes in front of it, not beneath it.',
             ['els-superior-extensor-retinaculum', 'rp-extensor-retinaculum-foot'])],
        joins=[('attaches_to', 'tibia.anterior_border', 'attachments'), ('attaches_to', 'fibula', 'attachments')],
        under=['muscle.tibialis_anterior', 'muscle.extensor_hallucis_longus', 'artery.anterior_tibial', 'vein.anterior_tibial', 'nerve.deep_fibular',
               'muscle.extensor_digitorum_longus', 'muscle.fibularis_tertius'],
        tips=[words('The Hospitals Are Not Dirty Places',
                    'các thành phần đi dưới mạc, từ trong ra ngoài', 'what runs beneath it, from medial to lateral',
                    'Tibialis anterior (cơ chày trước), extensor Hallucis longus (cơ duỗi ngón chân cái dài), anterior tibial Artery (động mạch chày trước), deep fibular Nerve (thần kinh mác sâu), '
                    'extensor Digitorum longus (cơ duỗi các ngón chân dài), Peroneus tertius (cơ mác ba)',
                    'Tibialis anterior, extensor Hallucis longus, anterior tibial Artery, deep fibular Nerve, extensor Digitorum longus, Peroneus tertius (fibularis tertius)',
                    *INITIALS, ['wp-anatomy-mnemonics', 'knowmedge-anterior-leg']), HOLDS]),
    'inferior_extensor_retinaculum': dict(
        vi='mạc giữ gân duỗi dưới', en='inferior extensor retinaculum', vtt=124, alt=['hãm gân cơ duỗi dưới'], alt_en=[],
        la='retinaculum musculorum extensorum inferius', home='leg', place=('m_leg_ant', 'muscle.superior_extensor_retinaculum'),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: hình chữ Y. Cuống bám ở phía ngoài vào mặt trên xương gót; nhánh trên bám vào mắt cá trong; nhánh dưới đi tới cân gan chân ở bờ trong bàn chân.',
             'Attachments: Y-shaped. The stem is attached laterally to the superior surface of the calcaneus; the upper limb is attached to the medial malleolus; the lower limb passes to the plantar aponeurosis at the medial border of the foot.',
             [HAN_FOOT, 'wp-inferior-extensor-retinaculum', 'els-inferior-extensor-retinaculum']),
            ('beneath', 'course',
             'Đi dưới mạc: gân cơ chày trước, gân cơ duỗi ngón chân cái dài, gân cơ duỗi các ngón chân dài, gân cơ mác ba và thần kinh mác sâu.',
             'Beneath it: the tendons of tibialis anterior, extensor hallucis longus, extensor digitorum longus and fibularis tertius, and the deep fibular nerve.',
             ['els-inferior-extensor-retinaculum', 'rp-extensor-retinaculum-foot']),
            ('function', 'function',
             'Chức năng: cùng mạc giữ gân duỗi trên giữ các gân duỗi sát cổ chân khi gấp mu chân.',
             'Function: with the superior extensor retinaculum, holds the extensor tendons against the ankle in dorsiflexion.',
             ['kh-fascias-leg-foot', 'els-inferior-extensor-retinaculum'])],
        more=[],
        joins=[('attaches_to', 'calcaneus', 'attachments'), ('attaches_to', 'tibia.medial_malleolus', 'attachments'), ('attaches_to', 'muscle.plantar_aponeurosis', 'attachments')],
        under=['muscle.tibialis_anterior', 'muscle.extensor_hallucis_longus', 'muscle.extensor_digitorum_longus', 'muscle.fibularis_tertius', 'nerve.deep_fibular'],
        tips=[words('Tom Hates Dick',
                    'ba gân ở trước cổ chân, từ trong ra ngoài', 'the three tendons in front of the ankle, from medial to lateral',
                    'Tibialis anterior (cơ chày trước), extensor Hallucis longus (cơ duỗi ngón chân cái dài), extensor Digitorum longus (cơ duỗi các ngón chân dài)',
                    'Tibialis anterior, extensor Hallucis longus, extensor Digitorum longus',
                    *INITIALS, ['rp-anterior-ankle-tendons-mnemonic', 'mskmri-ankle-tendons']), HOLDS]),
    'superior_fibular_retinaculum': dict(
        vi='mạc giữ các cơ mác trên', en='superior fibular retinaculum', vtt=126, alt=['hãm gân cơ mác trên'], alt_en=['superior peroneal retinaculum'],
        la='retinaculum musculorum fibularium superius', home='leg', place=('m_leg_lat', 'muscle.fibularis_brevis'),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: từ mắt cá ngoài đi xuống dưới và ra sau, tới mặt ngoài xương gót.',
             'Attachments: from the lateral malleolus downwards and backwards to the lateral surface of the calcaneus.',
             [HAN_FOOT, 'wp-fibular-retinacula', 'els-superior-fibular-retinaculum']),
            ('beneath', 'course', *BOTH_FIBULAR, [VTT, 'wp-fibular-retinacula', 'els-superior-fibular-retinaculum']),
            ('function', 'function',
             'Chức năng: giữ hai gân cơ mác sát mặt ngoài cổ chân, ở phía sau mắt cá ngoài.',
             'Function: holds the two fibular tendons against the lateral side of the ankle, behind the lateral malleolus.',
             [HAN_FOOT, 'wp-fibular-retinacula', 'els-superior-fibular-retinaculum'])],
        more=[],
        joins=[('attaches_to', 'fibula.lateral_malleolus', 'attachments'), ('attaches_to', 'calcaneus', 'attachments')],
        under=['muscle.fibularis_longus', 'muscle.fibularis_brevis'],
        tips=[HOLDS]),
    'inferior_fibular_retinaculum': dict(
        vi='mạc giữ các cơ mác dưới', en='inferior fibular retinaculum', vtt=126, alt=['hãm gân cơ mác dưới'], alt_en=['inferior peroneal retinaculum'],
        la='retinaculum musculorum fibularium inferius', home='leg', place=('m_leg_lat', 'muscle.superior_fibular_retinaculum'),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: phía trước nối tiếp với mạc giữ gân duỗi dưới; phía sau bám vào mặt ngoài xương gót.',
             'Attachments: in front it is continuous with the inferior extensor retinaculum; behind it is attached to the lateral surface of the calcaneus.',
             ['wp-fibular-retinacula', 'els-inferior-fibular-retinaculum']),
            ('beneath', 'course', *BOTH_FIBULAR, [VTT, 'wp-fibular-retinacula', 'els-inferior-fibular-retinaculum']),
            ('function', 'function',
             'Chức năng: giữ hai gân cơ mác sát mặt ngoài xương gót.',
             'Function: holds the two fibular tendons against the lateral surface of the calcaneus.',
             ['wp-fibular-retinacula', 'els-inferior-fibular-retinaculum'])],
        more=[
            ('trochlea', 'attachment',
             'Một số sợi bám vào ròng rọc mác, ngăn cách gân cơ mác ngắn ở trên với gân cơ mác dài ở dưới.',
             'Some of its fibres are attached to the fibular trochlea and separate the tendon of fibularis brevis above from that of fibularis longus below.',
             ['wp-fibular-retinacula', 'els-inferior-fibular-retinaculum', HAN_FOOT])],
        joins=[('attaches_to', 'muscle.inferior_extensor_retinaculum', 'attachments'), ('attaches_to', 'calcaneus', 'attachments'), ('attaches_to', 'calcaneus.fibular_trochlea', 'trochlea', 'extra')],
        under=['muscle.fibularis_longus', 'muscle.fibularis_brevis'],
        tips=[HOLDS]),
    'flexor_retinaculum_foot': dict(
        vi='mạc giữ gân gấp', en='flexor retinaculum of the foot', vtt=128, alt=['hãm gân gấp'], alt_en=[],
        la='retinaculum musculorum flexorum', home='leg', place=('m_leg_post', 'muscle.flexor_hallucis_longus'),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: từ mắt cá trong đi xuống dưới và ra sau, tới mặt trong xương gót.',
             'Attachments: from the medial malleolus downwards and backwards to the medial surface of the calcaneus.',
             [HAN_FOOT, 'tma-tarsal-tunnel', 'wp-flexor-retinaculum-foot']),
            ('beneath', 'course',
             'Đi dưới mạc, trong ống cổ chân, từ trước ra sau: gân cơ chày sau, gân cơ gấp các ngón chân dài, bó mạch chày sau, thần kinh chày và gân cơ gấp ngón chân cái dài.',
             'Beneath it, in the tarsal tunnel, from front to back: the tendons of tibialis posterior and flexor digitorum longus, the posterior tibial vessels, the tibial nerve and the tendon of flexor hallucis longus.',
             ['tma-tarsal-tunnel', 'wp-tarsal-tunnel']),
            ('function', 'function',
             'Chức năng: giữ các gân gấp ở phía sau mắt cá trong; cùng các xương tạo thành ống cổ chân.',
             'Function: holds the flexor tendons behind the medial malleolus and forms the roof of the tarsal tunnel.',
             [HAN_FOOT, 'tma-tarsal-tunnel', 'wp-tarsal-tunnel'])],
        more=[
            ('tarsal_tunnel_syndrome', 'clinical',
             'Hội chứng ống cổ chân: thần kinh chày bị chèn ép dưới mạc này, gây đau và tê gan chân.',
             'Tarsal tunnel syndrome: the tibial nerve is compressed beneath it, with pain and numbness in the sole.',
             ['tma-tarsal-tunnel', 'wp-flexor-retinaculum-foot'])],
        joins=[('attaches_to', 'tibia.medial_malleolus', 'attachments'), ('attaches_to', 'calcaneus', 'attachments')],
        under=['muscle.tibialis_posterior', 'muscle.flexor_digitorum_longus', 'artery.posterior_tibial', 'vein.posterior_tibial', 'nerve.tibial', 'muscle.flexor_hallucis_longus'],
        tips=[words('Tom, Dick And Very Nervous Harry',
                    'các thành phần đi dưới mạc, từ trước ra sau', 'what runs beneath it, from front to back',
                    'Tibialis posterior (cơ chày sau), flexor Digitorum longus (cơ gấp các ngón chân dài), Artery (động mạch chày sau), Vein (tĩnh mạch chày sau), Nerve (thần kinh chày), '
                    'flexor Hallucis longus (cơ gấp ngón chân cái dài)',
                    'Tibialis posterior, flexor Digitorum longus, posterior tibial Artery, posterior tibial Vein, tibial Nerve, flexor Hallucis longus',
                    *INITIALS, ['tma-tarsal-tunnel', 'wp-anatomy-mnemonics']), HOLDS]),
    'plantar_aponeurosis': dict(
        vi='cân gan chân', en='plantar aponeurosis', vtt=129, alt=[], alt_en=[],
        la='aponeurosis plantaris', home='foot', place=('foot', 'm_dorsum'),
        lines=[
            ('attachments', 'attachment',
             'Chỗ bám: phía sau vào mỏm trong ụ gót; phía trước chia thành năm dải tới năm ngón chân, tận hết ở bao xơ của các gân gấp.',
             'Attachments: behind, the medial process of the calcaneal tuberosity; in front it divides into five bands, one to each toe, which end in the fibrous sheaths of the flexor tendons.',
             ['els-plantar-aponeurosis', 'wp-plantar-fascia', HAN_FOOT]),
            ('function', 'function',
             'Chức năng: nâng đỡ các vòm dọc của bàn chân.',
             'Function: supports the longitudinal arches of the foot.',
             ['tma-foot-arches', 'els-plantar-aponeurosis', 'wp-plantar-fascia'])],
        more=[
            ('compartments', 'course',
             'Cùng hai vách gian cơ trong và ngoài, cân gan chân chia gan chân thành ba ô cơ.',
             'With the medial and lateral intermuscular septa it divides the sole into three compartments.',
             [VTT, 'els-plantar-aponeurosis']),
            ('plantar_fasciitis', 'clinical',
             'Viêm cân gan chân gây đau ở gót chân.',
             'Plantar fasciitis: inflammation of the plantar aponeurosis, with pain at the heel.',
             ['kh-fascias-leg-foot', 'wp-plantar-fascia'])],
        joins=[('attaches_to', 'calcaneus.medial_process', 'attachments')],
        under=[],
        tips=[('name',
               'Chữ “plantaris” trong tên Latin đến từ planta, nghĩa là gan chân; tên tiếng Việt “cân gan chân” dịch đúng nghĩa đó.',
               'Plantar comes from the Latin planta, the sole of the foot.',
               'Cân nằm ngay dưới da gan chân, từ gót tới các ngón.', 'It lies under the skin of the sole, from the heel to the toes.',
               ['dictionary-plantar', 'merriam-webster-planta'])]),
}

PARTS = {**ARM, **LEG}
PACK = {**{k: 'upper_limb_muscles' for k in ARM}, **{k: 'lower_limb_muscles' for k in LEG}}

ORDER = {1: ('thứ nhất', 'first'), 2: ('thứ hai', 'second'), 3: ('thứ ba', 'third'), 4: ('thứ tư', 'fourth'), 5: ('thứ năm', 'fifth'), 6: ('thứ sáu', 'sixth')}


def compartment(n):
    """('ngăn thứ nhất', 'first compartment')"""
    return f'ngăn {ORDER[n][0]}', f'{ORDER[n][1]} compartment'


def tendons(n, vi, en):
    many = ' and ' in en
    return dict(key=f'compartment_{n}', vi=f'{compartment(n)[0]} của mạc giữ gân các cơ duỗi', en=f'{compartment(n)[1]} of the extensor retinaculum of the hand', line='beneath',
                text=(f'{vi[0].upper() + vi[1:]} đi qua ngăn này.', f'The tendon{"s" if many else ""} of {en} run{"" if many else "s"} through it.'))


def band(key, sheet_vi, sheet_en, to_vi, to_en, toe):
    digit = ('ngón chân', 'toe') if toe else ('ngón tay', 'finger')
    return dict(key=key, depth='all', vi=f'dải của {sheet_vi} tới {to_vi}', en=f'band of the {sheet_en} to the {to_en}', line='attachments',
                text=(f'Tận hết ở bao xơ của các gân gấp {digit[0]} này.', f'Ends in the fibrous sheath of the flexor tendons of this {digit[1]}.'))


PALM, SOLE = ('cân gan tay', 'palmar aponeurosis'), ('cân gan chân', 'plantar aponeurosis')
NTH = {1: '1st', 2: '2nd', 3: '3rd', 4: '4th', 5: '5th'}
# The marks of the "Mốc" tab, painted by landmarks.py. A string is an attachment: the bone (named by the app's own name for
# it), or the place on it that is meant; a dict has its own name and sentence, said by the facts of `line`. The bands are
# full detail ("Đầy đủ"), all else is core.
MARKS = {
    'bicipital_aponeurosis': [
        dict(key='origin', vi='nguyên ủy trẽ cân cơ nhị đầu cánh tay', en='origin of the bicipital aponeurosis', line='attachments',
             text=('Trẽ cân tách ra từ gân cơ nhị đầu cánh tay ở trước khuỷu.', 'It leaves the tendon of biceps brachii in front of the elbow.')),
        dict(key='attachment_antebrachial_fascia', vi='chỗ bám trẽ cân cơ nhị đầu cánh tay vào mạc cẳng tay', en='attachment of the bicipital aponeurosis to the fascia of the forearm', line='attachments',
             text=('Trẽ cân lẫn vào mạc cẳng tay ở phía trong.', 'It joins the fascia of the forearm on the medial side.'))],
    'palmar_aponeurosis': [
        dict(key='attachment_flexor_retinaculum', vi='chỗ bám cân gan tay vào mạc giữ gân gấp', en='attachment of the palmar aponeurosis to the flexor retinaculum of the hand', line='attachments',
             text=('Đỉnh của cân dính vào mạc giữ gân gấp và gân cơ gan tay dài.', 'Its apex joins the flexor retinaculum and the tendon of palmaris longus.')),
        *(band(f'band_{n}', *PALM, f'ngón tay {r}', f'{f} finger', False) for n, r, f in ((2, 'II', 'index'), (3, 'III', 'middle'), (4, 'IV', 'ring'), (5, 'V', 'little')))],
    'flexor_retinaculum_hand': ['scaphoid.tubercle', 'trapezium.tubercle', 'pisiform', 'hamate.hook'],
    'extensor_retinaculum_hand': [
        'radius', 'triquetrum', 'pisiform',
        tendons(1, 'gân cơ dạng ngón cái dài và gân cơ duỗi ngón cái ngắn', 'abductor pollicis longus and extensor pollicis brevis'),
        tendons(2, 'gân cơ duỗi cổ tay quay dài và gân cơ duỗi cổ tay quay ngắn', 'extensor carpi radialis longus and extensor carpi radialis brevis'),
        tendons(3, 'gân cơ duỗi ngón cái dài', 'extensor pollicis longus'),
        tendons(4, 'gân cơ duỗi các ngón và gân cơ duỗi ngón trỏ', 'extensor digitorum and extensor indicis'),
        tendons(5, 'gân cơ duỗi ngón út', 'extensor digiti minimi'),
        tendons(6, 'gân cơ duỗi cổ tay trụ', 'extensor carpi ulnaris')],
    'superior_extensor_retinaculum': ['tibia', 'fibula'],
    'inferior_extensor_retinaculum': [
        dict(key='stem', vi='cuống mạc giữ gân duỗi dưới', en='stem of the inferior extensor retinaculum', line='attachments',
             text=('Cuống bám ở phía ngoài vào mặt trên xương gót.', 'The stem is attached laterally to the superior surface of the calcaneus.')),
        dict(key='upper_limb', vi='nhánh trên mạc giữ gân duỗi dưới', en='upper limb of the inferior extensor retinaculum', line='attachments',
             text=('Nhánh trên bám vào mắt cá trong.', 'The upper limb is attached to the medial malleolus.')),
        dict(key='lower_limb', vi='nhánh dưới mạc giữ gân duỗi dưới', en='lower limb of the inferior extensor retinaculum', line='attachments',
             text=('Nhánh dưới đi tới cân gan chân ở bờ trong bàn chân.', 'The lower limb passes to the plantar aponeurosis at the medial border of the foot.')),
        'calcaneus', 'tibia'],
    'superior_fibular_retinaculum': ['fibula', 'calcaneus'],
    'inferior_fibular_retinaculum': [
        dict(key='attachment_inferior_extensor_retinaculum', vi='chỗ bám mạc giữ các cơ mác dưới vào mạc giữ gân duỗi dưới',
             en='attachment of the inferior fibular retinaculum to the inferior extensor retinaculum', line='attachments',
             text=('Phía trước, mạc này nối tiếp với mạc giữ gân duỗi dưới.', 'In front it is continuous with the inferior extensor retinaculum.')),
        'calcaneus'],
    'flexor_retinaculum_foot': ['tibia', 'calcaneus'],
    'quadriceps_tendon': [
        dict(key='origin', vi='nguyên ủy gân cơ tứ đầu đùi', en='origin of the quadriceps tendon', line='o',
             text=('Tại đây cơ thẳng đùi, cơ rộng ngoài, cơ rộng trong và cơ rộng giữa tận hết thành gân chung.',
                   'Here rectus femoris, vastus lateralis, vastus medialis and vastus intermedius pass into their common tendon.')),
        dict(key='insertion', vi='bám tận gân cơ tứ đầu đùi', en='insertion of the quadriceps tendon', line='i',
             text=('Gân bám vào nền xương bánh chè.', 'The tendon is attached to the base of the patella.')),
        dict(key='superficial_layer', vi='lớp nông gân cơ tứ đầu đùi', en='superficial layer of the quadriceps tendon', line='layers', depth='extra',
             text=('Lớp nông là gân cơ thẳng đùi.', 'The superficial layer is the tendon of rectus femoris.')),
        dict(key='middle_layer', vi='lớp giữa gân cơ tứ đầu đùi', en='middle layer of the quadriceps tendon', line='layers', depth='extra',
             text=('Lớp giữa là gân cơ rộng trong và cơ rộng ngoài.', 'The middle layer is the tendons of vastus medialis and vastus lateralis.')),
        dict(key='deep_layer', vi='lớp sâu gân cơ tứ đầu đùi', en='deep layer of the quadriceps tendon', line='layers', depth='extra',
             text=('Lớp sâu là gân cơ rộng giữa.', 'The deep layer is the tendon of vastus intermedius.'))],
    'plantar_aponeurosis': ['calcaneus.medial_process', *(band(f'band_{n}', *SOLE, f'ngón chân {r}', f'{NTH[n]} toe', True) for n, r in ((1, 'I'), (2, 'II'), (3, 'III'), (4, 'IV'), (5, 'V')))],
}

# What each end of a sheet goes with in the Plays (motions.json "sheets", js/muscle_motion.js): which sheet of the part
# and which of its ends (laid.json), the bone, the muscles it is fixed to there, how far its hold goes against the others'.
# The wrist's strap stays on the radius up to the head of the ulna; the biceps sheet hangs between the biceps tendon and
# the forearm, whose fascia goes with the ulna. The flexor retinaculum of the hand and the two sheets of palm and sole lie on their bones
# all along: they go with the nearest of them, as every other soft part does.
HELD = {
    'bicipital_aponeurosis': [(0, 'start', None, ['biceps_brachii'], 1), (0, 'end', 'ulna', [], 1)],
    'extensor_retinaculum_hand': [(0, 'start', 'radius', [], 3), (0, 'end', 'triquetrum', [], 1)],
    'superior_extensor_retinaculum': [(0, 'start', 'fibula', [], 1), (0, 'end', 'tibia', [], 1)],
    'inferior_extensor_retinaculum': [(0, 'start', 'calcaneus', [], 1), (0, 'end', 'tibia', [], 1), (1, 'end', 'navicular', [], 1)],
    'superior_fibular_retinaculum': [(0, 'start', 'fibula', [], 1), (0, 'end', 'calcaneus', [], 1)],
    'inferior_fibular_retinaculum': [(0, 'end', 'calcaneus', [], 1)],
    'flexor_retinaculum_foot': [(0, 'start', 'tibia', [], 1), (0, 'end', 'calcaneus', [], 1)],
}
# a tendon that goes with the bones as a muscle does, and the bone it slides over: kept off that one (motions.json "sheets")
CLEAR = {'quadriceps_tendon': 'femur'}
# a muscle that ends on a sheet goes along with the bones of that one: palmaris longus, which has no bone of its own there, whole;
# the heads of the quadriceps, which arise from the femur, the more the nearer to their tendon (motions.json "onto")
ENDS_ON = {'palmaris_longus': ['flexor_retinaculum_hand'],
           **{m: ['quadriceps_tendon'] for m in ('rectus_femoris', 'vastus_lateralis', 'vastus_medialis', 'vastus_intermedius')}}

# id: (title, publisher, address[, language]); all read 2026-12-22
# "Spread apart": the tendon or sheet in which a muscle ends stays on that muscle, and goes where it goes
GOES_WITH = {'quadriceps_tendon': 'rectus_femoris', 'bicipital_aponeurosis': 'biceps_brachii'}

WIKI = 'https://en.wikipedia.org/wiki/'
KH = 'https://www.kenhub.com/en/library/anatomy/'
TMA = 'https://teachmeanatomy.info/upper-limb/'
ELS = 'https://www.elsevier.com/resources/anatomy/connective-tissue/fasciae/'
SOURCES = {
    'wp-quadriceps-tendon': ('Quadriceps tendon', 'wikipedia', WIKI + 'Quadriceps_tendon'),
    'fsm-knee-extensor-mechanism': ('Disorders of the extensor mechanism of the knee (Frontline Sports Medicine)', 'pressbooks', 'https://pressbooks.pub/frontlinesportsmed/chapter/disorders-of-the-extensor-mechanism-of-the-knee-2/'),
    'waligora-2009-quadriceps-tendon': ('Clinical anatomy of the quadriceps femoris and extensor apparatus of the knee (Waligora 2009)', 'pmc', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC2772911'),
    'sp-quadriceps-tendon-rupture': ('Quadriceps tendon rupture (StatPearls)', 'statpearls', 'https://www.statpearls.com/point-of-care/28133'),
    'dictionary-quadriceps': ('Quadriceps (Dictionary.com)', 'dictionary', 'https://www.dictionary.com/browse/quadriceps'),
    HAN_HAND: ('Cơ của các vùng cẳng tay và bàn tay', 'testyhoc', 'https://testyhoc.vn/co-cua-cac-vung-cang-tay-va-ban-tay', 'vi'),
    'wp-bicipital-aponeurosis': ('Bicipital aponeurosis', 'wikipedia', WIKI + 'Bicipital_aponeurosis'),
    'kh-bicipital-aponeurosis': ('Bicipital aponeurosis (Kenhub)', 'kenhub', KH + 'bicipital-aponeurosis'),
    'els-bicipital-aponeurosis': ('Bicipital aponeurosis (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-upper-limb/bicipital-aponeurosis/18233'),
    'tma-cubital-fossa': ('The cubital fossa (TeachMeAnatomy)', 'teachmeanatomy', TMA + 'areas/cubital-fossa/'),
    'osmosis-cubital-fossa': ('Cubital fossa (Osmosis)', 'osmosis', 'https://www.osmosis.org/answers/cubital-fossa'),
    'wp-palmar-aponeurosis': ('Palmar aponeurosis', 'wikipedia', WIKI + 'Palmar_aponeurosis'),
    'kh-palmar-aponeurosis': ('Palmar aponeurosis (Kenhub)', 'kenhub', KH + 'palmar-aponeurosis'),
    'tma-hand-fascia': ('Fascia and ligaments of the hand (TeachMeAnatomy)', 'teachmeanatomy', TMA + 'misc/fascia-and-ligaments-of-the-hand/'),
    'wp-dupuytrens-contracture': ("Dupuytren's contracture", 'wikipedia', WIKI + 'Dupuytren%27s_contracture'),
    'medlineplus-dupuytren-contracture': ('Dupuytren contracture (MedlinePlus)', 'medlineplus', 'https://medlineplus.gov/ency/article/001233.htm'),
    'msd-co-cung-dupuytren': ('Co cứng Dupuytren (MSD Manuals bản tiếng Việt)', 'msdmanuals',
                              'https://www.msdmanuals.com/vi/professional/rối-loạn-mô-cơ-xương-và-mô-liên-kết/bệnh-lý-bàn-tay/co-cứng-dupuytren', 'vi'),
    'wp-flexor-retinaculum-hand': ('Flexor retinaculum of the hand', 'wikipedia', WIKI + 'Flexor_retinaculum_of_the_hand'),
    'tma-carpal-tunnel': ('The carpal tunnel (TeachMeAnatomy)', 'teachmeanatomy', TMA + 'areas/carpal-tunnel/'),
    'els-extensor-retinaculum-wrist': ('Extensor retinaculum of wrist (Elsevier Complete Anatomy)', 'elsevier', ELS + 'extensor-retinaculum-of-wrist/17913'),
    'rp-extensor-retinaculum-wrist': ('Extensor retinaculum of the wrist (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/66625'),
    'tma-extensor-compartments-wrist': ('The extensor tendon compartments of the wrist (TeachMeAnatomy)', 'teachmeanatomy', TMA + 'areas/extensor-tendon-compartments-wrist/'),
    'wp-extensor-compartments-wrist': ('Extensor tendon compartments of the wrist', 'wikipedia', WIKI + 'Extensor_tendon_compartments_of_the_wrist'),
    'epomedicine-wrist-extensor-compartments': ('Wrist extensor compartments (Epomedicine)', 'epomedicine', 'https://epomedicine.com/medical-students/wrist-extensor-compartments'),
    'orthofixar-wrist-extensor-compartments': ('Extensor compartments of the wrist (OrthoFixar)', 'orthofixar', 'https://orthofixar.com/?p=33'),
    'wp-superior-extensor-retinaculum': ('Superior extensor retinaculum of foot', 'wikipedia', WIKI + 'Superior_extensor_retinaculum_of_foot'),
    'els-superior-extensor-retinaculum': ('Superior extensor retinaculum of ankle (Elsevier Complete Anatomy)', 'elsevier', ELS + 'superior-extensor-retinaculum-of-ankle/23155'),
    'wp-inferior-extensor-retinaculum': ('Inferior extensor retinaculum of the foot', 'wikipedia', WIKI + 'Inferior_extensor_retinaculum_of_the_foot'),
    'els-inferior-extensor-retinaculum': ('Inferior extensor retinaculum of ankle (Elsevier Complete Anatomy)', 'elsevier', ELS + 'inferior-extensor-retinaculum-of-ankle/23596'),
    'rp-extensor-retinaculum-foot': ('Extensor retinaculum of the foot (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/extensor-retinaculum-foot'),
    'kh-fascias-leg-foot': ('Fascias of the leg and foot (Kenhub)', 'kenhub', KH + 'fascias-of-the-leg-and-foot'),
    'knowmedge-anterior-leg': ('Anterior muscles of leg (mnemonic)', 'knowmedge', 'https://knowmedge.com/medical_mnemonics/Anatomy_mnemonics/Leg:-Anterior-Muscles-of-Leg/1145'),
    'rp-anterior-ankle-tendons-mnemonic': ('Anterior ankle tendons (mnemonic) (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/medial-ankle-tendons-mnemonic'),
    'mskmri-ankle-tendons': ('Ankle MRI: the anterior tendons (MSK MRI)', 'mskmri', 'https://mskmri.tistory.com/1213'),
    'wp-fibular-retinacula': ('Fibular retinacula', 'wikipedia', WIKI + 'Fibular_retinacula'),
    'els-superior-fibular-retinaculum': ('Superior fibular retinaculum (Elsevier Complete Anatomy)', 'elsevier', ELS + 'superior-fibular-retinaculum/23314'),
    'els-inferior-fibular-retinaculum': ('Inferior fibular retinaculum (Elsevier Complete Anatomy)', 'elsevier', ELS + 'inferior-fibular-retinaculum/23879'),
    'wp-flexor-retinaculum-foot': ('Flexor retinaculum of the foot', 'wikipedia', WIKI + 'Flexor_retinaculum_of_the_foot'),
    'wp-tarsal-tunnel': ('Tarsal tunnel', 'wikipedia', WIKI + 'Tarsal_tunnel'),
    'els-plantar-aponeurosis': ('Plantar aponeurosis (Elsevier Complete Anatomy)', 'elsevier', ELS + 'plantar-aponeurosis/21470'),
    'wp-plantar-fascia': ('Plantar fascia', 'wikipedia', WIKI + 'Plantar_fascia'),
    'merriam-webster-retinaculum': ('Retinaculum (Merriam-Webster)', 'merriam-webster', 'https://www.merriam-webster.com/dictionary/retinaculum'),
    'merriam-webster-aponeurosis': ('Aponeurosis (Merriam-Webster)', 'merriam-webster', 'https://www.merriam-webster.com/dictionary/aponeurosis'),
    'merriam-webster-planta': ('Planta (Merriam-Webster)', 'merriam-webster', 'https://www.merriam-webster.com/dictionary/planta'),
    'dictionary-aponeurosis': ('Aponeurosis (Dictionary.com)', 'dictionary', 'https://www.dictionary.com/browse/Aponeurosis'),
    'dictionary-plantar': ('Plantar (Dictionary.com)', 'dictionary', 'https://www.dictionary.com/browse/plantar'),
}

"""Joints, membranes and ligaments of the larynx (thread "Add ligaments to the whole body", 2026-12-18). Out of the spine's data file
since the layer is a region of its own (split by textbook region, tools/regions/split_pack.py); its models still come out of the spine's build
(tools/ligaments/larynx.py, tools/ligaments/refit/split_larynx.py).

Names: ykhoa.org "Giải phẫu số 22: thanh quản" (VTT has no larynx chapter). Grouping as that text: the joints, the
membranes, the ligaments of the larynx. Models: tools/ligaments/larynx.py + two misnamed Z-Anatomy objects (see
tools/muscles/regions/vertebral_column_ligament.py). Bones: the larynx cartilages (member region larynx_cartilages)
and the hyoid (skull).
"""
from common import S, wp

MID, BONES_REGION = 'larynx_ligaments', 'larynx_cartilages'
DATA_VERSION = '2026-12-23.1'   # the two small joints of the larynx, the ceratocricoid ligament
MORE_BONE_REGIONS = ['skull']
LAYER_OF = ['skull']
TITLE = ('Các khớp, màng và dây chằng thanh quản', 'Joints, membranes and ligaments of the larynx')
YK = 'vn-ykhoa-thanh-quan'
TMA_LX = 'tma-larynx-ligaments'
WSU = 'wsu-larynx'
THY, CRI, ARY, EPI, HYO = 'larynx.thyroid_cartilage', 'larynx.cricoid_cartilage', 'larynx.arytenoid_cartilage', 'larynx.epiglottis', 'hyoid_bone'
TREE = {'larynx': [
    ('lg_larynx_joints', 'các khớp thanh quản', 'joints of the larynx', ['cricothyroid_capsule', 'ceratocricoid', 'cricoarytenoid_capsule']),
    ('lg_larynx_membranes', 'các màng thanh quản', 'membranes of the larynx', ['thyrohyoid_membrane', 'quadrangular_membrane', 'conus_elasticus']),
    ('lg_larynx_ligaments', 'các dây chằng thanh quản', 'ligaments of the larynx',
     ['median_thyrohyoid', 'lateral_thyrohyoid', 'median_cricothyroid', 'vestibular', 'vocal', 'thyroepiglottic', 'hyoepiglottic', 'cricotracheal']),
]}

L = {}
L.update({
    'thyrohyoid_membrane': dict(
        vi='màng giáp móng', en='thyrohyoid membrane', la='membrana thyrohyoidea', draft=True, src=[YK], bones=[THY, HYO],
        A=('The thyrohyoid membrane runs from the upper border of the thyroid cartilage to the hyoid bone (the upper margin of the posterior surface of its body and its greater horns).',
           'Màng giáp móng đi từ bờ trên sụn giáp tới xương móng (bờ trên mặt sau thân và sừng lớn).',
           ['wp-thyrohyoid-membrane', TMA_LX, YK], [THY, HYO + '.body', HYO + '.greater_horn']),
        F=('Its thinner lateral parts transmit the superior laryngeal vessels and the internal branch of the superior laryngeal nerve.',
           'Phần bên mỏng của màng cho bó mạch thanh quản trên và nhánh trong thần kinh thanh quản trên đi qua.',
           ['wp-thyrohyoid-membrane', TMA_LX, WSU])),
    'median_thyrohyoid': dict(
        vi='dây chằng giáp móng giữa', en='median thyrohyoid ligament', la='lig. thyrohyoideum medianum', draft=True, src=[YK], bones=[THY, HYO],
        A=('The median thyrohyoid ligament is the thick middle part of the thyrohyoid membrane, between the thyroid cartilage and the body of the hyoid bone.',
           'Dây chằng giáp móng giữa là phần dày ở giữa của màng giáp móng, giữa sụn giáp và thân xương móng.',
           ['wp-median-thyrohyoid-ligament', TMA_LX, YK], [THY, HYO + '.body']),
        F=('It is the thickest part of the thyrohyoid membrane.', 'Đây là phần dày nhất của màng giáp móng.',
           ['wp-median-thyrohyoid-ligament', TMA_LX])),
    'lateral_thyrohyoid': dict(
        vi='dây chằng giáp móng bên', en='lateral thyrohyoid ligament', la='lig. thyrohyoideum laterale', draft=True, src=[YK], bones=[THY, HYO],
        A=('The lateral thyrohyoid ligament is the thickened posterior border of the thyrohyoid membrane, from the tip of the superior horn of the thyroid cartilage to the tip of the greater horn of the hyoid bone.',
           'Dây chằng giáp móng bên là bờ sau dày lên của màng giáp móng, đi từ đầu sừng trên sụn giáp tới đầu sừng lớn xương móng.',
           ['wp-lateral-thyrohyoid-ligament', 'els-lateral-thyrohyoid'], [THY + '.superior_horn', HYO + '.greater_horn']),
        F=('It often contains a small cartilaginous nodule, the triticeal cartilage.', 'Trong dây chằng thường có một nhân sụn nhỏ là sụn thóc.',
           ['wp-lateral-thyrohyoid-ligament', YK])),
    'conus_elasticus': dict(
        vi='nón đàn hồi', en='conus elasticus', la='conus elasticus', alt=['màng nhẫn thanh âm'], draft=True, src=[YK], bones=[CRI, THY],
        A=('The conus elasticus runs from the upper border of the cricoid cartilage up to the vocal ligament, attached in front to the thyroid cartilage and behind to the vocal process of the arytenoid.',
           'Nón đàn hồi đi từ bờ trên sụn nhẫn lên tới dây chằng thanh âm, phía trước bám vào sụn giáp, phía sau bám vào mỏm thanh âm sụn phễu.',
           ['wp-cricothyroid-ligament', TMA_LX, YK], [CRI, THY, ARY + '.vocal_process']),
        F=('Its free upper edge is thickened to form the vocal ligament.', 'Bờ trên tự do của nón dày lên tạo thành dây chằng thanh âm.',
           ['wp-cricothyroid-ligament', TMA_LX, WSU, YK])),
    'median_cricothyroid': dict(
        vi='dây chằng nhẫn giáp', en='median cricothyroid ligament', la='lig. cricothyroideum medianum', draft=True, src=[YK], bones=[CRI, THY],
        A=('The median cricothyroid ligament is the thick anterior part of the cricothyroid ligament, connecting the arch of the cricoid cartilage to the lower border of the thyroid cartilage.',
           'Dây chằng nhẫn giáp là phần trước dày của nón đàn hồi, nối cung sụn nhẫn với bờ dưới sụn giáp.',
           ['wp-cricothyroid-ligament', TMA_LX, YK], [CRI + '.arch', THY]),
        F=('It is the membrane incised in an emergency cricothyrotomy to open the airway.', 'Đây là màng được rạch khi mở màng nhẫn giáp cấp cứu để khai thông đường thở.',
           ['wp-cricothyroid-ligament', WSU])),
    'quadrangular_membrane': dict(
        vi='màng tứ giác', en='quadrangular membrane', la='membrana quadrangularis', draft=True, src=[YK], bones=[EPI, ARY, THY],
        A=('The quadrangular membrane extends between the lateral margin of the epiglottis (and the angle of the thyroid cartilage) in front and the arytenoid cartilage behind.',
           'Màng tứ giác căng từ bờ bên sụn nắp thanh môn (và góc sụn giáp) ở phía trước đến sụn phễu ở phía sau.',
           ['wp-quadrangular-membrane', TMA_LX, YK], [EPI, ARY, THY]),
        F=('Its free lower edge is thickened to form the vestibular ligament.', 'Bờ dưới tự do của màng dày lên tạo thành dây chằng tiền đình.',
           ['wp-quadrangular-membrane', TMA_LX, WSU])),
    'vestibular': dict(
        vi='dây chằng tiền đình', en='vestibular ligament', la='lig. vestibulare', draft=True, src=[YK], bones=[THY, ARY],
        A=('The vestibular ligament runs from the internal surface of the angle of the thyroid cartilage to the anterolateral surface of the arytenoid cartilage, a little above the vocal process.',
           'Dây chằng tiền đình đi từ mặt trong góc sụn giáp tới mặt trước ngoài sụn phễu, ở trên mỏm thanh âm một chút.',
           ['wp-vestibular-fold', WSU], [THY, ARY]),
        F=('Covered with mucous membrane, it forms the vestibular fold (the false vocal cord).', 'Dây chằng được niêm mạc phủ, tạo nên nếp tiền đình (dây thanh giả).',
           ['wp-vestibular-fold', TMA_LX, WSU])),
    'vocal': dict(
        vi='dây chằng thanh âm', en='vocal ligament', la='lig. vocale', draft=True, src=[YK], bones=[THY, ARY],
        A=('The vocal ligament runs from the internal surface of the angle of the thyroid cartilage to the vocal process of the arytenoid cartilage.',
           'Dây chằng thanh âm đi từ mặt trong góc sụn giáp tới mỏm thanh âm sụn phễu.',
           ['wp-cricothyroid-ligament', WSU, YK], [THY, ARY + '.vocal_process']),
        F=('Covered with mucous membrane, it forms the vocal fold, which vibrates to produce the voice.', 'Dây chằng được niêm mạc phủ, tạo nên nếp thanh âm; nếp này rung lên để phát ra tiếng.',
           [WSU, 'wp-vocal-cords'])),
    'thyroepiglottic': dict(
        vi='dây chằng giáp nắp', en='thyro-epiglottic ligament', la='lig. thyroepiglotticum', draft=True, src=[YK], bones=[EPI, THY],
        A=('The thyro-epiglottic ligament connects the stalk of the epiglottis to the internal surface of the thyroid cartilage.',
           'Dây chằng giáp nắp nối cuống sụn nắp thanh môn với mặt trong sụn giáp.',
           ['els-thyroepiglottic', YK], [EPI + '.stalk', THY]),
        F=('It anchors the lower end of the epiglottis to the thyroid cartilage.', 'Dây chằng giữ đầu dưới sụn nắp thanh môn vào sụn giáp.',
           ['els-thyroepiglottic', YK])),
    'hyoepiglottic': dict(
        vi='dây chằng móng nắp', en='hyo-epiglottic ligament', la='lig. hyoepiglotticum', draft=True, src=[YK], bones=[EPI, HYO],
        A=('The hyo-epiglottic ligament connects the anterior surface of the epiglottis to the upper border of the body of the hyoid bone.',
           'Dây chằng móng nắp nối mặt trước sụn nắp thanh môn với bờ trên thân xương móng.',
           ['wp-hyoepiglottic-ligament', TMA_LX, YK], [EPI, HYO + '.body']),
        F=('In direct laryngoscopy, lifting the base of the tongue pulls the epiglottis forward through this ligament.',
           'Khi soi thanh quản trực tiếp, nâng đáy lưỡi sẽ kéo sụn nắp thanh môn ra trước qua dây chằng này.',
           ['wp-hyoepiglottic-ligament', 'litfl-direct-laryngoscopy'])),
    'cricotracheal': dict(
        vi='dây chằng nhẫn khí quản', en='cricotracheal ligament', la='lig. cricotracheale', draft=True, src=[YK], bones=[CRI],
        A=('The cricotracheal ligament connects the lower border of the cricoid cartilage to the upper border of the first tracheal ring.',
           'Dây chằng nhẫn khí quản nối bờ dưới sụn nhẫn với bờ trên vòng sụn khí quản thứ nhất.',
           ['wp-cricotracheal-ligament', YK, WSU], [CRI]),
        F=('It connects the larynx to the trachea.', 'Dây chằng nối thanh quản với khí quản.', [TMA_LX, WSU])),
    'cricothyroid_capsule': dict(
        vi='bao khớp nhẫn giáp', en='capsule of the cricothyroid joint', la='capsula articularis cricothyroidea', draft=True, src=[YK], bones=[THY, CRI],
        A=('The capsule surrounds the cricothyroid joint, between the inferior horn of the thyroid cartilage and the lateral surface of the cricoid cartilage.',
           'Bao khớp bọc khớp nhẫn – giáp, giữa sừng dưới sụn giáp và mặt bên sụn nhẫn.',
           ['wp-cricothyroid-joint', WSU, YK], [THY + '.inferior_horn', CRI]),
        F=('The joint allows the thyroid cartilage to tilt on the cricoid cartilage, altering the tension and length of the vocal folds.',
           'Khớp cho phép sụn giáp nghiêng trên sụn nhẫn, làm thay đổi độ căng và độ dài của nếp thanh âm.',
           ['wp-cricothyroid-joint', WSU])),
    # (2026-12-23) no object in the source atlas: tools/ligaments/refit/fit/fit_larynx_joints.py. TA98 A06.2.03.008, under the cricothyroid joint
    'ceratocricoid': dict(
        vi='dây chằng sừng nhẫn', en='ceratocricoid ligament', la='lig. ceratocricoideum', draft=True, bones=[THY, CRI],
        A=('The ceratocricoid ligament consists of three small bands on each side, in front of, beside and behind the cricothyroid joint, running from the edges of the inferior horn of the thyroid cartilage to the lateral and posterior surfaces of the cricoid cartilage.',
           'Dây chằng sừng nhẫn gồm ba dải nhỏ ở mỗi bên, nằm phía trước, phía bên và phía sau khớp nhẫn – giáp, đi từ các bờ của sừng dưới sụn giáp tới mặt bên và mặt sau sụn nhẫn.',
           ['kh-larynx-two-joints', 'entokey-larynx-function'], [THY + '.inferior_horn', CRI]),
        F=('It reinforces the capsule of the cricothyroid joint and limits gliding of the two cartilages on each other.',
           'Dây chằng tăng cường bao khớp nhẫn giáp và hạn chế hai sụn trượt lên nhau.',
           ['imaios-ceratocricoid', 'entokey-larynx-function'])),
    'cricoarytenoid_capsule': dict(
        vi='bao khớp nhẫn phễu', en='capsule of the crico-arytenoid joint', la='capsula articularis cricoarytenoidea', draft=True, src=[YK], bones=[ARY, CRI],
        A=('The capsule surrounds the crico-arytenoid joint, between the base of the arytenoid cartilage and the upper border of the lamina of the cricoid cartilage.',
           'Bao khớp bọc khớp nhẫn – phễu, giữa đáy sụn phễu và bờ trên mảnh sụn nhẫn.',
           ['wp-cricoarytenoid-joint', WSU, YK], [ARY + '.base', CRI + '.lamina']),
        F=('The joint allows the arytenoid cartilage to rotate and glide, opening and closing the vocal folds.',
           'Khớp cho phép sụn phễu xoay và trượt, làm mở và khép nếp thanh âm.',
           ['wp-cricoarytenoid-joint', WSU])),
})
SOURCES = [
    S(YK, 'Giải phẫu số 22: thanh quản (ykhoa.org)', 'ykhoa.org', 'https://ykhoa.org/giai-phau-so-22-thanh-quan', lang='vi'),
    S(TMA_LX, 'Laryngeal ligaments and folds (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/viscera/larynx/ligaments-folds'),
    S(WSU, 'The larynx (WSU gross anatomy textbook)', 'wsu', 'https://learning.medicine.wsu.edu/gross-anatomy/textbook/36-larynx'),
    S('els-lateral-thyrohyoid', 'Lateral thyrohyoid ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/respiratory-system/upper-respiratory-system/lateral-thyrohyoid-ligament/19426'),
    S('els-thyroepiglottic', 'Thyroepiglottic ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/respiratory-system/upper-respiratory-system/thyroepiglottic-ligament/17338'),
    S('kh-larynx-two-joints', 'Cricoarytenoid and cricothyroid joints (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/cricoarytenoid-and-cricothyroid-joints'),
    S('entokey-larynx-function', 'Laryngeal function and speech production (Ento Key)', 'entokey', 'https://entokey.com/laryngeal-function-and-speech-production/'),
    S('imaios-ceratocricoid', 'Ceratocricoid ligament (IMAIOS e-Anatomy)', 'imaios', 'https://www.imaios.com/en/e-anatomy/anatomical-structures/ceratocricoid-ligament-1159840'),
    S('litfl-direct-laryngoscopy', 'Direct laryngoscopy (LITFL)', 'litfl', 'https://litfl.com/direct-laryngoscopy/'),
] + wp('Thyrohyoid membrane', 'Median thyrohyoid ligament', 'Lateral thyrohyoid ligament', 'Cricothyroid ligament', 'Quadrangular membrane',
       'Vestibular fold', 'Vocal cords', 'Hyoepiglottic ligament', 'Cricotracheal ligament', 'Cricothyroid joint', 'Cricoarytenoid joint')
TIPS_SEARCHED = ['tma-vertebral-column', 'kh-joints-ligaments-vertebral-column', 'kh-vertebral-column'] + [TMA_LX, WSU, YK]

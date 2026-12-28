"""What each landmark of the chest organs is: the lines on its card (tools/organs/landmark_data.py lists the landmarks,
build_content.py writes these as facts "f.<card id>.<kind>", landmarks.py puts them on the cards).

Every line rests on two sources that say the same and was read in both: the Võ Trường Toản lecture first, then the
Y Hà Nội chapters, TeachMeAnatomy, Wikipedia, Kenhub. Where the books differ (a cusp's size, the number of narrowings
of the oesophagus, whether the part beside the spine belongs to the medial or the costal surface) the line says only
what they share."""
from data import F, VTT, CH, VA, SU, PE, TB, LU, PL, OE, YT, YP, YK, YO, W

SOURCES = [
    {'id': 'wp-coronary-sulcus', 'title': 'Coronary sulcus (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Coronary_sulcus'},
    {'id': 'wp-anterior-interventricular-sulcus', 'title': 'Anterior interventricular sulcus (Wikipedia)', 'publisher': W,
     'url': 'https://en.wikipedia.org/wiki/Anterior_interventricular_sulcus'},
    {'id': 'wp-crista-terminalis', 'title': 'Crista terminalis (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Crista_terminalis'},
    {'id': 'wp-chordae-tendineae', 'title': 'Chordae tendineae (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Chordae_tendineae'},
    {'id': 'wp-pericardial-sinus', 'title': 'Pericardial sinus (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Pericardial_sinus'},
    {'id': 'wp-root-of-the-lung', 'title': 'Root of the lung (Wikipedia)', 'publisher': W, 'url': 'https://en.wikipedia.org/wiki/Root_of_the_lung'},
    {'id': 'wp-bronchopulmonary-segment', 'title': 'Bronchopulmonary segment (Wikipedia)', 'publisher': W,
     'url': 'https://en.wikipedia.org/wiki/Bronchopulmonary_segment'},
    {'id': 'kh-thymus', 'title': 'Thymus (Kenhub)', 'publisher': 'kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/thymus'},
    {'id': 'umn-cardiac-valve-nomenclature', 'title': 'Cardiac valve nomenclature (Atlas of Human Cardiac Anatomy, University of Minnesota)',
     'publisher': 'University of Minnesota', 'url': 'https://www.vhlab.umn.edu/atlas/anatomy-tutorial/cardiac-valve-nomenclature.shtml'},
]
SEG, KV, UM = 'wp-bronchopulmonary-segment', 'kh-heart-valves', 'umn-cardiac-valve-nomenclature'

# card id: its lines, the first one says what or where it is
LINES = {
    # ---------------------------------------------------------------- the heart from outside
    'organ.heart.sternocostal_surface': [F(
        'Mặt ức sườn của tim hướng ra trước, nằm sau xương ức và các sụn sườn; phần lớn mặt này do tâm thất phải tạo nên.',
        'The sternocostal surface of the heart faces forwards and lies behind the sternum and the costal cartilages; most of it is formed by the right ventricle.', VTT, YT, SU)],
    'organ.heart.diaphragmatic_surface': [F(
        'Mặt hoành của tim hướng xuống dưới, nằm trên cơ hoành.',
        'The diaphragmatic surface of the heart faces downwards and rests on the diaphragm.', VTT, YT), F(
        'Rãnh vành chia mặt này thành phần tâm nhĩ hẹp và phần tâm thất rộng hơn.',
        'It is formed mainly by the two ventricles, which the coronary sulcus separates from the atria.', VTT, YT)],
    'organ.heart.left_pulmonary_surface': [F(
        'Mặt phổi của tim hướng sang trái, áp vào phổi trái; mặt này do tâm thất trái và tiểu nhĩ trái tạo nên.',
        'The left pulmonary surface of the heart faces to the left and lies against the left lung; it is formed mainly by the left ventricle.', VTT, YT)],
    'organ.heart.base': [F(
        'Đáy tim hướng ra sau và sang phải, do mặt sau của hai tâm nhĩ tạo nên.',
        'The base of the heart faces backwards and to the right; it is formed mainly by the left atrium and, to a lesser extent, by the right atrium.', VTT, YT)],
    'organ.heart.apex': [F(
        'Đỉnh tim hướng ra trước và sang trái, nằm ngay sau thành ngực, ngang mức khoang gian sườn V bên trái.',
        'The apex of the heart is formed by the left ventricle; it is directed downwards, forwards and to the left and lies behind the left fifth intercostal space.', VTT, YT)],
    'organ.heart.apical_notch': [F(
        'Khuyết đỉnh tim nằm ở bên phải đỉnh tim, là nơi rãnh gian thất trước và rãnh gian thất sau gặp nhau.',
        'The notch of the cardiac apex lies to the right of the apex, where the anterior and the posterior interventricular sulci meet.',
        VTT, 'wp-anterior-interventricular-sulcus')],
    'organ.heart.coronary_sulcus': [F(
        'Rãnh vành chạy vòng quanh tim, ngăn cách các tâm nhĩ với các tâm thất.',
        'The coronary sulcus encircles the heart and separates the atria from the ventricles.', VTT, SU, 'wp-coronary-sulcus'), F(
        'Trong rãnh vành có động mạch vành phải, nhánh mũ của động mạch vành trái và xoang tĩnh mạch vành.',
        'It contains the right coronary artery, the circumflex branch of the left coronary artery and the coronary sinus.', VTT, SU)],
    'organ.heart.anterior_interventricular_sulcus': [F(
        'Rãnh gian thất trước chạy trên mặt ức sườn của tim, ngăn cách tâm thất phải với tâm thất trái.',
        'The anterior interventricular sulcus runs on the sternocostal surface of the heart and separates the right ventricle from the left ventricle.', VTT, YT, SU), F(
        'Trong rãnh có nhánh gian thất trước của động mạch vành trái và tĩnh mạch vành lớn.',
        'It contains the anterior interventricular branch of the left coronary artery and the great cardiac vein.', VTT, SU)],
    'organ.heart.posterior_interventricular_sulcus': [F(
        'Rãnh gian thất sau chạy trên mặt hoành của tim, ngăn cách tâm thất phải với tâm thất trái.',
        'The posterior interventricular sulcus runs on the diaphragmatic surface of the heart and separates the right ventricle from the left ventricle.', VTT, YT), F(
        'Trong rãnh có nhánh gian thất sau của động mạch vành phải và tĩnh mạch tim giữa.',
        'It contains the posterior interventricular branch of the right coronary artery and the middle cardiac vein.', VTT, SU)],
    'organ.heart.interatrial_sulcus': [F(
        'Rãnh gian nhĩ chạy dọc ở đáy tim, ngăn cách tâm nhĩ phải với tâm nhĩ trái.',
        'The interatrial groove separates the right atrium from the left atrium; it is only faintly marked on the posterior surface of the heart and is hidden anteriorly by the ascending aorta and the pulmonary trunk.', VTT, YT)],
    # ---------------------------------------------------------------- the chambers
    'organ.right_atrium.auricle': [F(
        'Tiểu nhĩ phải là một túi cơ nhô ra trước từ tâm nhĩ phải.',
        'The right auricle is a muscular pouch that projects forwards from the right atrium.', VTT, CH)],
    'organ.right_atrium.sulcus_terminalis': [F(
        'Rãnh tận cùng nằm ở mặt ngoài của tâm nhĩ phải, tương ứng với mào tận cùng ở mặt trong.',
        'The sulcus terminalis lies on the external surface of the right atrium and corresponds to the crista terminalis on the internal surface.', VTT, 'wp-crista-terminalis')],
    'organ.right_atrium.opening_superior_vena_cava': [F(
        'Qua lỗ này, tĩnh mạch chủ trên đổ vào phần trên của tâm nhĩ phải.',
        'Through this opening the superior vena cava drains into the superior part of the right atrium.', VTT, YT, CH)],
    'organ.right_atrium.opening_inferior_vena_cava': [F(
        'Qua lỗ này, tĩnh mạch chủ dưới đổ vào phần dưới của tâm nhĩ phải.',
        'Through this opening the inferior vena cava drains into the inferior part of the right atrium.', VTT, YT, CH)],
    'organ.left_atrium.auricle': [F(
        'Tiểu nhĩ trái nhô ra trước từ tâm nhĩ trái và ôm lấy gốc thân động mạch phổi.',
        'The left auricle projects forwards from the left atrium and overlaps the root of the pulmonary trunk.', VTT, CH)],
    'organ.left_atrium.openings_pulmonary_veins': [F(
        'Qua các lỗ này, mỗi bên hai lỗ, bốn tĩnh mạch phổi đổ vào tâm nhĩ trái.',
        'Through these openings, two on each side, the four pulmonary veins drain into the left atrium.', VTT, YT, CH)],
    'organ.right_ventricle.conus_arteriosus': [F(
        'Nón động mạch là phần tâm thất phải thu hẹp dần về phía lỗ thân động mạch phổi.',
        'The conus arteriosus is the part of the right ventricle that narrows towards the opening of the pulmonary trunk.', VTT, YT)],
    'organ.right_ventricle.opening_pulmonary_trunk': [F(
        'Lỗ thân động mạch phổi dẫn từ tâm thất phải vào thân động mạch phổi, có van thân động mạch phổi đậy.',
        'The opening of the pulmonary trunk leads from the right ventricle into the pulmonary trunk and is guarded by the pulmonary valve.', VTT, YT, VA)],
    'organ.right_ventricle.right_atrioventricular_orifice': [F(
        'Lỗ nhĩ thất phải thông tâm nhĩ phải với tâm thất phải, có van ba lá đậy.',
        'The right atrioventricular orifice connects the right atrium with the right ventricle and is guarded by the tricuspid valve.', VTT, CH, VA)],
    'organ.left_ventricle.aortic_orifice': [F(
        'Lỗ động mạch chủ dẫn từ tâm thất trái vào động mạch chủ lên, có van động mạch chủ đậy.',
        'The aortic orifice leads from the left ventricle into the ascending aorta and is guarded by the aortic valve.', VTT, VA)],
    'organ.left_ventricle.left_atrioventricular_orifice': [F(
        'Lỗ nhĩ thất trái thông tâm nhĩ trái với tâm thất trái, có van hai lá đậy.',
        'The left atrioventricular orifice connects the left atrium with the left ventricle and is guarded by the mitral valve.', VTT, CH, VA)],
    # ---------------------------------------------------------------- the valves
    'organ.tricuspid_valve.anterior_leaflet': [F(
        'Lá trước là một trong ba lá của van ba lá và thường là lá lớn nhất.',
        'The anterior leaflet is one of the three leaflets of the tricuspid valve, and usually the largest.', KV, UM)],
    'organ.tricuspid_valve.posterior_leaflet': [F(
        'Lá sau là một trong ba lá của van ba lá; các thừng gân nối bờ tự do của lá với các cơ nhú của tâm thất phải.',
        'The posterior leaflet is one of the three leaflets of the tricuspid valve; tendinous cords connect its free margin to the papillary muscles of the right ventricle.',
        VTT, VA, 'wp-tricuspid-valve')],
    'organ.tricuspid_valve.septal_leaflet': [F(
        'Lá vách là lá của van ba lá nằm về phía vách gian thất.',
        'The septal leaflet is the leaflet of the tricuspid valve that lies towards the interventricular septum.', VTT, KV)],
    'organ.mitral_valve.anterior_leaflet': [F(
        'Lá trước là lá của van hai lá nằm về phía lỗ động mạch chủ.',
        'The anterior leaflet is the leaflet of the mitral valve that lies towards the aortic orifice.', 'wp-mitral-valve', KV, UM)],
    'organ.mitral_valve.posterior_leaflet': [F(
        'Lá sau là lá của van hai lá nằm về phía thành bên của tâm thất trái.',
        'The posterior leaflet is the leaflet of the mitral valve that lies towards the lateral wall of the left ventricle.', VTT, UM)],
    'organ.heart.tendinous_cords': [F(
        'Các thừng gân nối các lá van ba lá và van hai lá với các cơ nhú của tâm thất.',
        'The tendinous cords connect the leaflets of the tricuspid and mitral valves to the papillary muscles of the ventricles.', VTT, YT, VA, 'wp-chordae-tendineae'), F(
        'Các thừng gân giữ cho lá van không lật lên tâm nhĩ khi tâm thất co.',
        'They prevent the leaflets from everting into the atrium when the ventricle contracts.', VA, 'wp-chordae-tendineae')],
    'organ.pulmonary_valve.anterior_cusp': [F(
        'Trong ba van bán nguyệt của van thân động mạch phổi, van này nằm ở phía trước.',
        'Of the three semilunar cusps of the pulmonary valve, this one lies anteriorly.', VTT, VA)],
    'organ.pulmonary_valve.right_cusp': [F(
        'Trong ba van bán nguyệt của van thân động mạch phổi, van này nằm ở bên phải.',
        'Of the three semilunar cusps of the pulmonary valve, this one lies on the right.', VTT, VA)],
    'organ.pulmonary_valve.left_cusp': [F(
        'Trong ba van bán nguyệt của van thân động mạch phổi, van này nằm ở bên trái.',
        'Of the three semilunar cusps of the pulmonary valve, this one lies on the left.', VTT, VA)],
    'organ.aortic_valve.right_cusp': [F(
        'Động mạch vành phải tách ra ngay phía trên van bán nguyệt này.',
        'The right coronary artery arises just above this cusp.', VTT, VA)],
    'organ.aortic_valve.left_cusp': [F(
        'Động mạch vành trái tách ra ngay phía trên van bán nguyệt này.',
        'The left coronary artery arises just above this cusp.', VTT, VA)],
    'organ.aortic_valve.posterior_cusp': [F(
        'Đây là van bán nguyệt duy nhất của van động mạch chủ không có động mạch vành tách ra ở phía trên.',
        'This is the only cusp of the aortic valve with no coronary artery arising above it.', VA, 'wp-aortic-valve')],
    'organ.heart.semilunar_nodules': [F(
        'Cục van bán nguyệt là chỗ dày lên ở giữa bờ tự do của mỗi van bán nguyệt.',
        'The nodule of a semilunar cusp is the thickening at the middle of its free margin.', VTT, VA)],
    # ---------------------------------------------------------------- pericardium
    'organ.pericardium.fibrous_pericardium': [F(
        'Ngoại tâm mạc sợi là lớp ngoài, dày và chắc, của ngoại tâm mạc; lớp này dính vào cơ hoành và liên tiếp với lớp áo ngoài của các mạch máu lớn.',
        'The fibrous pericardium is the thick, tough outer layer of the pericardium; it is attached to the diaphragm and is continuous with the outer coat of the great vessels.', VTT, PE, YT)],
    'organ.pericardium.transverse_sinus': [F(
        'Xoang ngang ngoại tâm mạc là khe nằm sau động mạch chủ lên và thân động mạch phổi, trước tĩnh mạch chủ trên.',
        'The transverse pericardial sinus is the passage behind the ascending aorta and the pulmonary trunk and in front of the superior vena cava.', VTT, SU, 'wp-pericardial-sinus')],
    'organ.pericardium.oblique_sinus': [F(
        'Xoang chếch ngoại tâm mạc là túi cùng nằm sau tâm nhĩ trái, giữa các tĩnh mạch phổi phải và trái.',
        'The oblique pericardial sinus is the blind recess behind the left atrium, between the right and the left pulmonary veins.', VTT, 'wp-pericardial-sinus')],
    # ---------------------------------------------------------------- the lungs
    'organ.lung.costal_surface': [F(
        'Mặt sườn của phổi lồi, áp vào mặt trong của thành ngực.',
        'The costal surface of the lung is convex and lies against the internal surface of the thoracic wall.', VTT, YP, LU)],
    'organ.lung.mediastinal_surface': [F(
        'Mặt trung thất của phổi lõm, hướng về trung thất; rốn phổi nằm ở mặt này.',
        'The mediastinal surface of the lung is concave and faces the mediastinum; the hilum of the lung lies on this surface.', VTT, YP)],
    'organ.lung.vertebral_part': [F(
        'Phần cột sống là phần phổi áp vào mặt bên của cột sống ngực.',
        'The vertebral part is the part of the lung that lies against the lateral aspect of the thoracic vertebral column.', VTT, YP)],
    'organ.lung.diaphragmatic_surface': [F(
        'Mặt hoành của phổi lõm, úp lên vòm hoành.',
        'The diaphragmatic surface of the lung is concave and rests on the dome of the diaphragm.', VTT, YP, LU), F(
        'Qua cơ hoành, mặt này của phổi phải nằm trên gan, còn mặt này của phổi trái nằm trên đáy vị của dạ dày.',
        'The diaphragm separates this surface of the right lung from the liver, and that of the left lung from the liver, the stomach and the spleen.', VTT, YP)],
    'organ.lung.interlobar_surface': [F(
        'Mặt gian thùy là mặt nơi các thùy phổi áp vào nhau, ở các khe gian thùy.',
        'The interlobar surface is the surface along which the lobes of the lung face each other in the fissures.', VTT, YP)],
    'organ.lung.apex': [F(
        'Đỉnh phổi nhô lên nền cổ qua lỗ trên của lồng ngực, cao hơn xương đòn khoảng 3 cm.',
        'The apex of the lung extends into the root of the neck through the superior thoracic aperture, 2 to 3 cm above the medial third of the clavicle.', VTT, YP)],
    'organ.lung.anterior_border': [F(
        'Bờ trước của phổi ngăn cách mặt sườn với mặt trung thất ở phía trước.',
        'The anterior border of the lung separates the costal surface from the mediastinal surface anteriorly.', VTT, YP, LU), F(
        'Ở phổi phải, bờ trước chạy xuống tới sụn sườn VI; ở phổi trái, bờ trước tới sụn sườn IV thì vòng ra ngoài, tạo nên khuyết tim.',
        'In the right lung the anterior border descends to the sixth costal cartilage; in the left lung it turns laterally at the fourth costal cartilage, forming the cardiac notch.', VTT, YP)],
    'organ.lung.inferior_border': [F(
        'Bờ dưới của phổi vây quanh mặt hoành, ngăn cách mặt hoành với mặt sườn và mặt trung thất.',
        'The inferior border of the lung surrounds the diaphragmatic surface and separates it from the costal and the mediastinal surfaces.', VTT, YP, LU)],
    'organ.lung.posterior_border': [F(
        'Bờ sau của phổi là nơi mặt sườn gặp mặt trung thất ở phía sau.',
        'The posterior border of the lung is where the costal surface meets the mediastinal surface posteriorly.', VTT, LU)],
    'organ.lung.oblique_fissure': [F(
        'Khe chếch ngăn cách thùy dưới với thùy trên và thùy giữa ở phổi phải, với thùy trên ở phổi trái.',
        'The oblique fissure separates the inferior lobe from the superior and middle lobes in the right lung, and from the superior lobe in the left lung.', VTT, YP, 'wp-lung')],
    'organ.right_lung.horizontal_fissure': [F(
        'Khe ngang ngăn cách thùy trên với thùy giữa của phổi phải; phổi trái không có khe này.',
        'The horizontal fissure separates the superior lobe from the middle lobe of the right lung; the left lung has no horizontal fissure.', VTT, YP, LU)],
    'organ.lung.hilum': [F(
        'Rốn phổi là nơi các thành phần của cuống phổi đi qua: phế quản chính, động mạch phổi, các tĩnh mạch phổi, các mạch phế quản, mạch bạch huyết và thần kinh.',
        'The hilum is the area through which the structures of the root of the lung pass: the main bronchus, the pulmonary artery, the pulmonary veins, the bronchial vessels, lymphatic vessels and nerves.',
        VTT, YP, 'wp-root-of-the-lung'), F(
        'Ở rốn phổi phải, động mạch phổi nằm trước phế quản chính; ở rốn phổi trái, động mạch phổi nằm trên phế quản chính.',
        'At the hilum of the right lung the pulmonary artery lies in front of the main bronchus; at the hilum of the left lung it lies above the main bronchus.', VTT, YP)],
    'organ.lung.pulmonary_ligament': [F(
        'Dây chằng phổi là nếp màng phổi chạy từ rốn phổi xuống dưới.',
        'The pulmonary ligament is the fold of pleura that extends downwards from the hilum of the lung.', VTT, 'wp-root-of-the-lung')],
    'organ.right_lung.cardiac_impression': [F(
        'Ấn tim là chỗ lõm do tim ấn vào mặt trung thất của phổi phải, nông hơn hố tim của phổi trái.',
        'The cardiac impression is the depression formed by the heart on the mediastinal surface of the right lung; it is shallower than that of the left lung.', VTT, 'wp-lung')],
    'organ.left_lung.cardiac_impression': [F(
        'Hố tim là chỗ lõm do tim ấn vào mặt trung thất của phổi trái, sâu hơn ấn tim của phổi phải vì tim lệch sang trái.',
        'The cardiac impression is the depression formed by the heart on the mediastinal surface of the left lung; it is deeper than that of the right lung because the heart lies more to the left.',
        VTT, 'wp-lung')],
    'organ.left_lung.cardiac_notch': [F(
        'Khuyết tim là chỗ khuyết ở phần dưới bờ trước của phổi trái, nơi tim áp vào.',
        'The cardiac notch is the indentation in the lower part of the anterior border of the left lung, against which the heart lies.', YP, LU)],
    'organ.left_lung.lingula': [F(
        'Lưỡi của phổi trái là phần lồi ra ở phía trước dưới của thùy trên, tương ứng với thùy giữa của phổi phải.',
        'The lingula of the left lung is the projection of the anteroinferior part of the superior lobe; it corresponds to the middle lobe of the right lung.', VTT, 'wp-lung')],
    'organ.lung.groove_subclavian_artery': [F(
        'Đây là vết ấn của động mạch dưới đòn ở mặt trung thất của phổi, phía trên rốn phổi và gần đỉnh phổi.',
        'This is the impression of the subclavian artery on the mediastinal surface of the lung, above the hilum and near the apex.', VTT, 'wp-lung')],
    'organ.lung.groove_brachiocephalic_vein': [F(
        'Đây là vết ấn của tĩnh mạch cánh tay đầu ở mặt trung thất của phổi, phía trên rốn phổi.',
        'This is the impression of the brachiocephalic vein on the mediastinal surface of the lung, above the hilum.', VTT, 'wp-lung')],
    'organ.right_lung.groove_azygos_vein': [F(
        'Đây là vết ấn của tĩnh mạch đơn ở mặt trung thất của phổi phải, sát rốn phổi.',
        'This is the impression of the azygos vein on the mediastinal surface of the right lung, close to the hilum.', VTT, 'wp-lung')],
    'organ.right_lung.groove_oesophagus': [F(
        'Đây là vết ấn của thực quản ở mặt trung thất của phổi phải, phía sau rốn phổi.',
        'This is the impression of the oesophagus on the mediastinal surface of the right lung, behind the hilum.', VTT, 'wp-lung')],
    'organ.left_lung.groove_aorta': [F(
        'Đây là vết ấn của động mạch chủ ở mặt trung thất của phổi trái: cung động mạch chủ ở trên rốn phổi, động mạch chủ xuống ở phía sau rốn phổi.',
        'This is the impression of the aorta on the mediastinal surface of the left lung: the aortic arch above the hilum, the descending aorta behind it.', VTT, 'wp-lung')],
    # ---------------------------------------------------------------- pleura
    'organ.pleura.costal': [F(
        'Màng phổi sườn lót mặt trong của thành ngực.',
        'The costal pleura lines the internal surface of the thoracic wall.', VTT, YP, PL)],
    'organ.pleura.mediastinal': [F(
        'Màng phổi trung thất phủ mặt bên của trung thất.',
        'The mediastinal pleura covers the lateral surface of the mediastinum.', VTT, YP, PL)],
    'organ.pleura.diaphragmatic': [F(
        'Màng phổi hoành phủ mặt trên của cơ hoành.',
        'The diaphragmatic pleura covers the superior surface of the diaphragm.', VTT, YP, PL)],
    'organ.pleura.cupula': [F(
        'Đỉnh màng phổi là phần màng phổi thành phủ lên đỉnh phổi.',
        'The cervical pleura is the part of the parietal pleura that covers the apex of the lung.', VTT, YP)],
    'organ.pleura.costodiaphragmatic_recess': [F(
        'Ngách sườn hoành là khe nằm giữa màng phổi sườn và màng phổi hoành, là nơi thấp nhất của ổ màng phổi.',
        'The costodiaphragmatic recess is the cleft between the costal and the diaphragmatic pleura; it is the lowest part of the pleural cavity.', VTT, YP), F(
        'Dịch trong ổ màng phổi đọng lại ở ngách này.',
        'Fluid in the pleural cavity collects in this recess.', PL, 'wp-pleura')],
    'organ.pleura.costomediastinal_recess': [F(
        'Ngách sườn trung thất là khe nằm giữa màng phổi sườn và màng phổi trung thất, chạy dọc bờ trước của phổi.',
        'The costomediastinal recess is the cleft between the costal and the mediastinal pleura, along the anterior border of the lung.', VTT, YP, PL)],
    # ---------------------------------------------------------------- oesophagus, thymus
    'organ.oesophagus_thoracic.aortic_constriction': [F(
        'Chỗ hẹp này nằm ở nơi cung động mạch chủ và phế quản chính trái bắt chéo thực quản.',
        'This narrowing lies where the aortic arch and the left main bronchus cross the oesophagus.', VTT, YO, OE)],
    'organ.oesophagus_thoracic.diaphragmatic_constriction': [F(
        'Chỗ hẹp này nằm ở nơi thực quản chui qua cơ hoành.',
        'This narrowing lies where the oesophagus passes through the diaphragm.', YO, OE, 'wp-esophagus')],
    'organ.oesophagus_cervical.cricoid_constriction': [F(
        'Chỗ hẹp này nằm ở đầu trên của thực quản, ngang mức sụn nhẫn.',
        'This narrowing lies at the upper end of the oesophagus, at the level of the cricoid cartilage.', VTT, YO, OE)],
    'organ.thymus.right_lobe': [F(
        'Tuyến ức có hai thùy nối với nhau ở đường giữa; đây là thùy phải.',
        'The thymus has two lobes, united in the midline; this is the right lobe.', 'wp-thymus', 'kh-thymus')],
    'organ.thymus.left_lobe': [F(
        'Tuyến ức có hai thùy nối với nhau ở đường giữa; đây là thùy trái.',
        'The thymus has two lobes, united in the midline; this is the left lobe.', 'wp-thymus', 'kh-thymus')],
}
for _eid in ('organ.oesophagus_thoracic.aortic_constriction', 'organ.oesophagus_thoracic.diaphragmatic_constriction', 'organ.oesophagus_cervical.cricoid_constriction'):
    LINES[_eid].append(F('Dị vật nuốt phải dễ mắc lại ở các chỗ hẹp của thực quản.',
                         'Swallowed foreign bodies tend to lodge at the narrowings of the oesophagus.', OE, 'wp-esophagus'))

# the trachea's wall, the same in both of its parts
for _tr in ('organ.trachea_thoracic', 'organ.trachea_cervical'):
    LINES[f'{_tr}.cartilages'] = [F(
        'Khí quản có 16 đến 20 vòng sụn hình chữ C, hở ở phía sau.',
        'The trachea has 16 to 20 C-shaped cartilages, which are open posteriorly.', VTT, YK, 'wp-trachea'), F(
        'Các vòng sụn giữ cho khí quản luôn mở.',
        'The cartilages keep the trachea open.', TB, 'wp-trachea')]
    LINES[f'{_tr}.annular_ligaments'] = [F(
        'Các dây chằng vòng nối các sụn khí quản kề nhau.',
        'The annular ligaments connect adjacent tracheal cartilages.', VTT, YK, 'wp-trachea')]
    LINES[f'{_tr}.membranous_wall'] = [F(
        'Thành màng đóng kín khoảng hở phía sau của các sụn khí quản; trong thành có cơ trơn khí quản.',
        'The membranous wall closes the posterior gap of the tracheal cartilages and contains the trachealis muscle.', VTT, YK, 'wp-trachea')]
LINES['organ.trachea_thoracic.carina'] = [F(
    'Cựa khí quản là gờ nằm giữa lỗ của hai phế quản chính, ở nơi khí quản chia đôi.',
    'The carina is the ridge between the openings of the two main bronchi, where the trachea divides.', VTT, TB)]

for _b in ('right', 'left'):
    LINES[f'organ.{_b}_main_bronchus.cartilages'] = [F(
        'Ở phế quản chính, sụn xếp thành vòng như ở khí quản.',
        'In the main bronchus the cartilages form rings, like those of the trachea.', TB, 'wp-bronchus'), F(
        'Các sụn giữ cho phế quản luôn mở.',
        'The cartilages keep the bronchus open.', TB, YP)]

# ---------------------------------------------------------------- segmental bronchi and the segments they supply
# (lobar bronchus and lobe, their names, then per segment: bronchus card, segment card, number, vi, en)
_BASAL = [('medial_basal', 7, 'đáy giữa', 'medial basal'), ('anterior_basal', 8, 'đáy trước', 'anterior basal'),
          ('lateral_basal', 9, 'đáy bên', 'lateral basal'), ('posterior_basal', 10, 'đáy sau', 'posterior basal')]
TREE = [
    ('right_superior_lobar_bronchus', 'right_lung_superior_lobe', 'thùy trên phải', 'thùy trên phổi phải', 'right superior lobar bronchus', 'superior lobe of the right lung',
     [('apical', 1, 'đỉnh', 'apical'), ('posterior', 2, 'sau', 'posterior'), ('anterior', 3, 'trước', 'anterior')]),
    ('right_middle_lobar_bronchus', 'right_lung_middle_lobe', 'thùy giữa phải', 'thùy giữa phổi phải', 'right middle lobar bronchus', 'middle lobe of the right lung',
     [('lateral', 4, 'bên', 'lateral'), ('medial', 5, 'giữa', 'medial')]),
    ('right_inferior_lobar_bronchus', 'right_lung_inferior_lobe', 'thùy dưới phải', 'thùy dưới phổi phải', 'right inferior lobar bronchus', 'inferior lobe of the right lung',
     [('superior', 6, 'đỉnh', 'superior')] + _BASAL),
    ('left_superior_lobar_bronchus', 'left_lung_superior_lobe', 'thùy trên trái', 'thùy trên phổi trái', 'left superior lobar bronchus', 'superior lobe of the left lung',
     [('apicoposterior', '1+2', 'đỉnh sau', 'apicoposterior'), ('anterior', 3, 'trước', 'anterior'),
      ('superior_lingular', 4, 'lưỡi trên', 'superior lingular'), ('inferior_lingular', 5, 'lưỡi dưới', 'inferior lingular')]),
    ('left_inferior_lobar_bronchus', 'left_lung_inferior_lobe', 'thùy dưới trái', 'thùy dưới phổi trái', 'left inferior lobar bronchus', 'inferior lobe of the left lung',
     [('superior', 6, 'đỉnh', 'superior')] + _BASAL),
]
for _b, _l, _bvi, _lvi, _ben, _len, _rows in TREE:
    for _k, _n, _vi, _en in _rows:
        LINES[f'organ.{_b}.{_k}'] = [F(
            f'Phế quản này là nhánh của phế quản {_bvi}, dẫn khí cho phân thùy {_vi} của {_lvi}.',
            f'This bronchus is a branch of the {_ben} and carries air to the {_en} segment of the {_len}.', VTT, YP, SEG)]
        LINES[f'organ.{_l}.{_k}_segment'] = [F(
            f"Phân thùy này của {_lvi} nhận khí từ phế quản phân thùy {_vi}{' của thùy dưới' if _n == 6 else ''} (B{_n}).",
            f"This segment of the {_len} receives its air from the {_en}{'' if 'lingular' in _en else ' segmental'} bronchus (B{_n}).", VTT, YP, SEG)]
LINES['organ.left_inferior_lobar_bronchus.medial_basal'].append(F(
    'Ở phổi trái, phế quản này thường tách ra chung một thân với phế quản phân thùy đáy trước (B8).',
    'In the left lung this bronchus usually arises by a common stem with the anterior basal segmental bronchus (B8).', YP, SEG))

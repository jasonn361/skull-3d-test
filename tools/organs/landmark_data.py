"""Landmarks of the chest organs: names, depth and the rule that finds each one (tools/organs/landmarks.py).

What is marked: every place the Võ Trường Toản lecture names on these organs or labels in its figures (heart 7.2.1,
figures 7.1 to 7.8; trachea 8.2.4, figure 8.11; lungs 8.2.5, figures 8.12 to 8.14; pleura 8.2.6, figure 8.16;
oesophagus 9.2.5), under the lecture's own name; its other names, and the Y Hà Nội chapters' where they differ, are the
"còn gọi" line. Core = labelled in the figures or a heading of its own; All = named in passing (the fields of the
segments on a lobe, whose bronchi are the labelled ones).
What lies inside a chamber (oval fossa, papillary muscles, the septum) is marked in the cut views, where it shows.

A row: (card id, part or parts, Vietnamese, [còn gọi], English, [other English names], Latin (TA98) or None, depth,
rule, options). Several parts: one card whose place runs over all of them. Options: zone=True for a whole side of an
organ (a wash under the other marks), contains=[ids] for what lies in it."""

RA, LA, RV, LV = 'organ.right_atrium', 'organ.left_atrium', 'organ.right_ventricle', 'organ.left_ventricle'
TV, MV, PV, AV = 'organ.tricuspid_valve', 'organ.mitral_valve', 'organ.pulmonary_valve', 'organ.aortic_valve'
PC, TR, OE, TH = 'organ.pericardium', 'organ.trachea_thoracic', 'organ.oesophagus_thoracic', 'organ.thymus'
RS, RM, RI = 'organ.right_lung_superior_lobe', 'organ.right_lung_middle_lobe', 'organ.right_lung_inferior_lobe'
LS, LI = 'organ.left_lung_superior_lobe', 'organ.left_lung_inferior_lobe'
MBR, MBL = 'organ.right_main_bronchus', 'organ.left_main_bronchus'
PL = ('organ.pleura_r', 'organ.pleura_l')
TRC, OEC = 'organ.trachea_cervical', 'organ.oesophagus_cervical'
HEART = (RV, LV, RA, LA)
LUNGS = (RS, RM, RI, LS, LI)

THORAX = [
    # ------------------------------------------------------------------ the heart: surfaces, base, apex, grooves
    ('organ.heart.sternocostal_surface', (RV, LV, RA, LA), 'mặt ức sườn của tim', ['mặt trước của tim'],
     'sternocostal surface of the heart', ['anterior surface of the heart'], 'Facies sternocostalis', 'core', 'heart_surface:front', {'zone': True}),
    ('organ.heart.diaphragmatic_surface', (LV, RV, RA, LA), 'mặt hoành của tim', ['mặt dưới của tim'],
     'diaphragmatic surface of the heart', ['inferior surface of the heart'], 'Facies diaphragmatica', 'core', 'heart_surface:down', {'zone': True}),
    ('organ.heart.left_pulmonary_surface', (LV, LA), 'mặt phổi của tim', ['mặt trái của tim'],
     'left pulmonary surface of the heart', ['left surface of the heart'], 'Facies pulmonalis sinistra', 'core', 'heart_surface:left', {'zone': True}),
    ('organ.heart.base', (LA, RA), 'đáy tim', ['nền tim'], 'base of the heart', [], 'Basis cordis', 'core', 'heart_surface:back', {'zone': True}),
    ('organ.heart.apex', LV, 'đỉnh tim', ['mỏm tim'], 'apex of the heart', [], 'Apex cordis', 'core', 'heart_apex', {}),
    ('organ.heart.apical_notch', (RV, LV), 'khuyết đỉnh tim', [], 'notch of the cardiac apex', ['apical notch'], 'Incisura apicis cordis', 'core', 'apical_notch', {}),
    ('organ.heart.coronary_sulcus', (RA, LA, RV, LV), 'rãnh vành', ['rãnh nhĩ thất'], 'coronary sulcus', ['atrioventricular groove'],
     'Sulcus coronarius', 'core', 'coronary_sulcus', {}),
    ('organ.heart.anterior_interventricular_sulcus', (RV, LV), 'rãnh gian thất trước', ['rãnh liên thất trước', 'rãnh dọc trước'],
     'anterior interventricular sulcus', ['anterior interventricular groove'], 'Sulcus interventricularis anterior', 'core', 'interventricular_sulcus:front', {}),
    ('organ.heart.posterior_interventricular_sulcus', (RV, LV), 'rãnh gian thất sau', ['rãnh liên thất sau', 'rãnh dọc dưới'],
     'posterior interventricular sulcus', ['posterior interventricular groove'], 'Sulcus interventricularis posterior', 'core', 'interventricular_sulcus:down', {}),
    ('organ.heart.interatrial_sulcus', (RA, LA), 'rãnh gian nhĩ', ['rãnh liên nhĩ'], 'interatrial groove', ['interatrial sulcus'], None, 'core', 'interatrial_sulcus', {}),
    # ------------------------------------------------------------------ the chambers
    ('organ.right_atrium.auricle', RA, 'tiểu nhĩ phải', [], 'right auricle', ['right atrial appendage'], 'Auricula dextra', 'core', 'auricle', {}),
    ('organ.right_atrium.sulcus_terminalis', RA, 'rãnh tận cùng', [], 'sulcus terminalis of the heart', ['terminal groove'], 'Sulcus terminalis cordis', 'core', 'sulcus_terminalis', {}),
    ('organ.right_atrium.opening_superior_vena_cava', RA, 'lỗ tĩnh mạch chủ trên', [], 'opening of the superior vena cava', [], 'Ostium venae cavae superioris', 'core',
     'opening:Superior vena cava', {}),
    ('organ.right_atrium.opening_inferior_vena_cava', RA, 'lỗ tĩnh mạch chủ dưới', [], 'opening of the inferior vena cava', [], 'Ostium venae cavae inferioris', 'core',
     'opening:Inferior vena cava (thoracic part)', {}),
    ('organ.left_atrium.auricle', LA, 'tiểu nhĩ trái', [], 'left auricle', ['left atrial appendage'], 'Auricula sinistra', 'core', 'auricle', {}),
    ('organ.left_atrium.openings_pulmonary_veins', LA, 'các lỗ tĩnh mạch phổi', [], 'openings of the pulmonary veins', [], 'Ostia venarum pulmonalium', 'core',
     'opening:Right superior pulmonary vein|Right inferior pulmonary vein|Left superior pulmonary vein|Left inferior pulmonary vein', {}),
    ('organ.right_ventricle.conus_arteriosus', RV, 'nón động mạch', ['phễu'], 'conus arteriosus', ['infundibulum'], 'Conus arteriosus', 'core', 'conus', {}),
    ('organ.right_ventricle.opening_pulmonary_trunk', RV, 'lỗ thân động mạch phổi', ['lỗ động mạch phổi'], 'opening of the pulmonary trunk', ['pulmonary orifice'],
     'Ostium trunci pulmonalis', 'core', 'root:pulmonary', {}),
    ('organ.right_ventricle.right_atrioventricular_orifice', RV, 'lỗ nhĩ thất phải', [], 'right atrioventricular orifice', ['tricuspid orifice'],
     'Ostium atrioventriculare dextrum', 'core', 'inlet:tricuspid', {}),
    ('organ.left_ventricle.aortic_orifice', LV, 'lỗ động mạch chủ', ['lỗ van động mạch chủ'], 'aortic orifice', ['opening of the aorta'], 'Ostium aortae', 'core', 'root:aortic', {}),
    ('organ.left_ventricle.left_atrioventricular_orifice', LV, 'lỗ nhĩ thất trái', [], 'left atrioventricular orifice', ['mitral orifice'],
     'Ostium atrioventriculare sinistrum', 'core', 'inlet:mitral', {}),
    # ------------------------------------------------------------------ the valves
    ('organ.tricuspid_valve.anterior_leaflet', TV, 'lá trước van ba lá', [], 'anterior leaflet of the tricuspid valve', ['anterior cusp of the tricuspid valve'], 'Cuspis anterior', 'core',
     'leaflet:anterior', {}),
    ('organ.tricuspid_valve.posterior_leaflet', TV, 'lá sau van ba lá', [], 'posterior leaflet of the tricuspid valve', ['posterior cusp of the tricuspid valve', 'inferior leaflet of the tricuspid valve'],
     'Cuspis posterior', 'core', 'leaflet:posterior', {}),
    ('organ.tricuspid_valve.septal_leaflet', TV, 'lá vách van ba lá', ['lá trong van ba lá'], 'septal leaflet of the tricuspid valve', ['septal cusp of the tricuspid valve'], 'Cuspis septalis', 'core',
     'leaflet:septal', {}),
    ('organ.mitral_valve.anterior_leaflet', MV, 'lá trước van hai lá', ['lá trong van hai lá'], 'anterior leaflet of the mitral valve', ['anterior cusp of the mitral valve'], 'Cuspis anterior', 'core',
     'leaflet:anterior', {}),
    ('organ.mitral_valve.posterior_leaflet', MV, 'lá sau van hai lá', ['lá ngoài van hai lá'], 'posterior leaflet of the mitral valve', ['posterior cusp of the mitral valve'], 'Cuspis posterior', 'core',
     'leaflet:posterior', {}),
    ('organ.heart.tendinous_cords', (TV, MV), 'thừng gân', [], 'tendinous cords', ['chordae tendineae'], 'Chordae tendineae', 'core', 'cords', {}),
    ('organ.pulmonary_valve.anterior_cusp', PV, 'van bán nguyệt trước của van thân động mạch phổi', [], 'anterior semilunar cusp of the pulmonary valve', ['anterior leaflet of the pulmonary valve'],
     'Valvula semilunaris anterior', 'core', 'cusp:Anterior', {}),
    ('organ.pulmonary_valve.right_cusp', PV, 'van bán nguyệt phải của van thân động mạch phổi', [], 'right semilunar cusp of the pulmonary valve', ['right leaflet of the pulmonary valve'],
     'Valvula semilunaris dextra', 'core', 'cusp:Right', {}),
    ('organ.pulmonary_valve.left_cusp', PV, 'van bán nguyệt trái của van thân động mạch phổi', [], 'left semilunar cusp of the pulmonary valve', ['left leaflet of the pulmonary valve'],
     'Valvula semilunaris sinistra', 'core', 'cusp:Left', {}),
    ('organ.aortic_valve.right_cusp', AV, 'van bán nguyệt phải của van động mạch chủ', [], 'right semilunar cusp of the aortic valve', ['right coronary leaflet'], 'Valvula semilunaris dextra', 'core',
     'cusp:Right', {}),
    ('organ.aortic_valve.left_cusp', AV, 'van bán nguyệt trái của van động mạch chủ', [], 'left semilunar cusp of the aortic valve', ['left coronary leaflet'], 'Valvula semilunaris sinistra', 'core',
     'cusp:Left', {}),
    ('organ.aortic_valve.posterior_cusp', AV, 'van bán nguyệt sau của van động mạch chủ', [], 'posterior semilunar cusp of the aortic valve', ['noncoronary leaflet'], 'Valvula semilunaris posterior', 'core',
     'cusp:Non', {}),
    ('organ.heart.semilunar_nodules', (PV, AV), 'cục van bán nguyệt', [], 'nodules of the semilunar cusps', [], 'Noduli valvularum semilunarium', 'all', 'nodules', {}),
    # ------------------------------------------------------------------ pericardium
    ('organ.pericardium.fibrous_pericardium', PC, 'ngoại tâm mạc sợi', [], 'fibrous pericardium', [], 'Pericardium fibrosum', 'core', 'pericardium_outside', {'zone': True}),
    ('organ.pericardium.transverse_sinus', PC, 'xoang ngang ngoại tâm mạc', [], 'transverse pericardial sinus', ['transverse sinus of the pericardium'], 'Sinus transversus pericardii', 'core',
     'transverse_sinus', {}),
    ('organ.pericardium.oblique_sinus', PC, 'xoang chếch ngoại tâm mạc', [], 'oblique pericardial sinus', ['oblique sinus of the pericardium'], 'Sinus obliquus pericardii', 'core', 'oblique_sinus', {}),
    # ------------------------------------------------------------------ trachea and bronchi
    ('organ.trachea_thoracic.cartilages', TR, 'sụn khí quản', ['vòng sụn khí quản'], 'tracheal cartilages', ['tracheal rings'], 'Cartilagines tracheales', 'core', 'rings', {}),
    ('organ.trachea_thoracic.annular_ligaments', TR, 'dây chằng vòng', [], 'annular ligaments of the trachea', [], 'Ligg. anularia', 'all', 'between_rings', {}),
    ('organ.trachea_thoracic.membranous_wall', TR, 'thành màng của khí quản', [], 'membranous wall of the trachea', [], 'Paries membranaceus', 'core', 'membranous_wall', {}),
    ('organ.trachea_thoracic.carina', TR, 'cựa khí quản', [], 'carina of the trachea', [], 'Carina tracheae', 'core', 'carina', {}),
    ('organ.right_main_bronchus.cartilages', MBR, 'sụn phế quản', [], 'bronchial cartilages', [], None, 'core', 'rings', {}),
    ('organ.left_main_bronchus.cartilages', MBL, 'sụn phế quản', [], 'bronchial cartilages', [], None, 'core', 'rings', {}),
    ('organ.right_superior_lobar_bronchus.apical', 'organ.right_superior_lobar_bronchus', 'phế quản phân thùy đỉnh (B1)', [], 'apical segmental bronchus (B1)', [], 'Bronchus segmentalis apicalis [B I]', 'core', 'bronchus:B1', {}),
    ('organ.right_superior_lobar_bronchus.posterior', 'organ.right_superior_lobar_bronchus', 'phế quản phân thùy sau (B2)', [], 'posterior segmental bronchus (B2)', [], 'Bronchus segmentalis posterior [B II]', 'core', 'bronchus:B2', {}),
    ('organ.right_superior_lobar_bronchus.anterior', 'organ.right_superior_lobar_bronchus', 'phế quản phân thùy trước (B3)', [], 'anterior segmental bronchus (B3)', [], 'Bronchus segmentalis anterior [B III]', 'core', 'bronchus:B3', {}),
    ('organ.right_middle_lobar_bronchus.lateral', 'organ.right_middle_lobar_bronchus', 'phế quản phân thùy bên (B4)', [], 'lateral segmental bronchus (B4)', [], 'Bronchus segmentalis lateralis [B IV]', 'core', 'bronchus:B4', {}),
    ('organ.right_middle_lobar_bronchus.medial', 'organ.right_middle_lobar_bronchus', 'phế quản phân thùy giữa (B5)', [], 'medial segmental bronchus (B5)', [], 'Bronchus segmentalis medialis [B V]', 'core', 'bronchus:B5', {}),
    ('organ.right_inferior_lobar_bronchus.superior', 'organ.right_inferior_lobar_bronchus', 'phế quản phân thùy đỉnh của thùy dưới (B6)', ['phế quản phân thùy trên của thùy dưới'], 'superior segmental bronchus (B6)', [], 'Bronchus segmentalis superior [B VI]', 'core', 'bronchus:B6', {}),
    ('organ.right_inferior_lobar_bronchus.medial_basal', 'organ.right_inferior_lobar_bronchus', 'phế quản phân thùy đáy giữa (B7)', [], 'medial basal segmental bronchus (B7)', [], 'Bronchus segmentalis basalis medialis', 'core', 'bronchus:B7', {}),
    ('organ.right_inferior_lobar_bronchus.anterior_basal', 'organ.right_inferior_lobar_bronchus', 'phế quản phân thùy đáy trước (B8)', [], 'anterior basal segmental bronchus (B8)', [], 'Bronchus segmentalis basalis anterior [B VIII]', 'core', 'bronchus:B8', {}),
    ('organ.right_inferior_lobar_bronchus.lateral_basal', 'organ.right_inferior_lobar_bronchus', 'phế quản phân thùy đáy bên (B9)', [], 'lateral basal segmental bronchus (B9)', [], 'Bronchus segmentalis basalis lateralis [B IX]', 'core', 'bronchus:B9', {}),
    ('organ.right_inferior_lobar_bronchus.posterior_basal', 'organ.right_inferior_lobar_bronchus', 'phế quản phân thùy đáy sau (B10)', [], 'posterior basal segmental bronchus (B10)', [], 'Bronchus segmentalis basalis posterior [B X]', 'core', 'bronchus:B10', {}),
    ('organ.left_superior_lobar_bronchus.apicoposterior', 'organ.left_superior_lobar_bronchus', 'phế quản phân thùy đỉnh sau (B1+2)', [], 'apicoposterior segmental bronchus (B1+2)', [], 'Bronchus segmentalis apicoposterior [B I+II]', 'core', 'bronchus:B1+2', {}),
    ('organ.left_superior_lobar_bronchus.anterior', 'organ.left_superior_lobar_bronchus', 'phế quản phân thùy trước (B3)', [], 'anterior segmental bronchus (B3)', [], 'Bronchus segmentalis anterior [B III]', 'core', 'bronchus:B3', {}),
    ('organ.left_superior_lobar_bronchus.superior_lingular', 'organ.left_superior_lobar_bronchus', 'phế quản phân thùy lưỡi trên (B4)', ['phế quản lưỡi trên'], 'superior lingular bronchus (B4)', [], 'Bronchus lingularis superior [B IV]', 'core', 'bronchus:B4', {}),
    ('organ.left_superior_lobar_bronchus.inferior_lingular', 'organ.left_superior_lobar_bronchus', 'phế quản phân thùy lưỡi dưới (B5)', ['phế quản lưỡi dưới'], 'inferior lingular bronchus (B5)', [], 'Bronchus lingularis inferior [B V]', 'core', 'bronchus:B5', {}),
    ('organ.left_inferior_lobar_bronchus.superior', 'organ.left_inferior_lobar_bronchus', 'phế quản phân thùy đỉnh của thùy dưới (B6)', ['phế quản phân thùy trên của thùy dưới'], 'superior segmental bronchus (B6)', [], 'Bronchus segmentalis superior [B VI]', 'core', 'bronchus:B6', {}),
    ('organ.left_inferior_lobar_bronchus.medial_basal', 'organ.left_inferior_lobar_bronchus', 'phế quản phân thùy đáy giữa (B7)', [], 'medial basal segmental bronchus (B7)', [], 'Bronchus segmentalis basalis medialis', 'core', 'bronchus:B7', {}),
    ('organ.left_inferior_lobar_bronchus.anterior_basal', 'organ.left_inferior_lobar_bronchus', 'phế quản phân thùy đáy trước (B8)', [], 'anterior basal segmental bronchus (B8)', [], 'Bronchus segmentalis basalis anterior [B VIII]', 'core', 'bronchus:B8', {}),
    ('organ.left_inferior_lobar_bronchus.lateral_basal', 'organ.left_inferior_lobar_bronchus', 'phế quản phân thùy đáy bên (B9)', [], 'lateral basal segmental bronchus (B9)', [], 'Bronchus segmentalis basalis lateralis [B IX]', 'core', 'bronchus:B9', {}),
    ('organ.left_inferior_lobar_bronchus.posterior_basal', 'organ.left_inferior_lobar_bronchus', 'phế quản phân thùy đáy sau (B10)', [], 'posterior basal segmental bronchus (B10)', [], 'Bronchus segmentalis basalis posterior [B X]', 'core', 'bronchus:B10', {}),
    # ------------------------------------------------------------------ the lungs: surfaces, borders, fissures, hilum
    ('organ.lung.costal_surface', LUNGS, 'mặt sườn của phổi', ['mặt ngoài của phổi'], 'costal surface of the lung', [], 'Facies costalis', 'core', 'lung_surface:W', {'zone': True}),
    ('organ.lung.mediastinal_surface', LUNGS, 'mặt trung thất của phổi', ['mặt trong của phổi'], 'mediastinal surface of the lung', ['medial surface of the lung'], 'Facies mediastinalis', 'core',
     'lung_surface:MV', {'zone': True}),
    ('organ.lung.vertebral_part', LUNGS, 'phần cột sống của mặt trung thất', [], 'vertebral part of the mediastinal surface', ['vertebral part of the lung surface'], 'Pars vertebralis', 'all', 'lung_surface:V', {}),
    ('organ.lung.diaphragmatic_surface', (RI, RM, LI, LS), 'mặt hoành của phổi', ['mặt dưới của phổi', 'đáy phổi'], 'diaphragmatic surface of the lung', ['base of the lung'], 'Facies diaphragmatica', 'core',
     'lung_surface:D', {'zone': True}),
    ('organ.lung.interlobar_surface', LUNGS, 'mặt gian thùy của phổi', [], 'interlobar surface of the lung', [], 'Facies interlobaris', 'all', 'lung_surface:F', {'zone': True}),
    ('organ.lung.apex', (RS, LS), 'đỉnh phổi', [], 'apex of the lung', [], 'Apex pulmonis', 'core', 'lung_apex', {}),
    ('organ.lung.anterior_border', (RS, RM, LS), 'bờ trước của phổi', [], 'anterior border of the lung', [], 'Margo anterior', 'core', 'lung_border:front', {}),
    ('organ.lung.inferior_border', (RI, RM, LI, LS), 'bờ dưới của phổi', [], 'inferior border of the lung', [], 'Margo inferior', 'core', 'lung_border:low', {}),
    ('organ.lung.posterior_border', (RS, RI, LS, LI), 'bờ sau của phổi', [], 'posterior border of the lung', [], None, 'core', 'lung_border:back', {}),
    ('organ.lung.oblique_fissure', LUNGS, 'khe chếch', [], 'oblique fissure of the lung', ['major fissure'], 'Fissura obliqua', 'core', 'fissure:oblique', {}),
    ('organ.right_lung.horizontal_fissure', (RS, RM), 'khe ngang', [], 'horizontal fissure of the right lung', ['minor fissure'], 'Fissura horizontalis pulmonis dextri', 'core', 'fissure:horizontal', {}),
    ('organ.lung.hilum', LUNGS, 'rốn phổi', [], 'hilum of the lung', [], 'Hilum pulmonis', 'core', 'hilum', {}),
    ('organ.lung.pulmonary_ligament', (RI, LI), 'dây chằng phổi', [], 'pulmonary ligament', [], 'Lig. pulmonale', 'core', 'pulmonary_ligament', {}),
    ('organ.right_lung.cardiac_impression', (RM, RS, RI), 'ấn tim', [], 'cardiac impression of the right lung', [], 'Impressio cardiaca', 'core', 'pressed:pericardium', {}),
    ('organ.left_lung.cardiac_impression', (LS, LI), 'hố tim', ['ấn tim của phổi trái'], 'cardiac impression of the left lung', [], 'Impressio cardiaca', 'core', 'pressed:pericardium', {}),
    ('organ.left_lung.cardiac_notch', LS, 'khuyết tim', [], 'cardiac notch of the left lung', [], 'Incisura cardiaca pulmonis sinistri', 'core', 'cardiac_notch', {}),
    ('organ.left_lung.lingula', LS, 'lưỡi của phổi trái', [], 'lingula of the left lung', [], 'Lingula pulmonis sinistri', 'core', 'lingula', {}),
    ('organ.lung.groove_subclavian_artery', (RS, LS), 'rãnh động mạch dưới đòn', [], 'groove for the subclavian artery', [], None, 'core', 'pressed:subclavian artery', {}),
    ('organ.lung.groove_brachiocephalic_vein', (RS, LS), 'rãnh tĩnh mạch cánh tay đầu', ['rãnh thân tĩnh mạch cánh tay đầu'], 'groove for the brachiocephalic vein', [], None, 'core', 'pressed:brachiocephalic vein', {}),
    ('organ.right_lung.groove_azygos_vein', (RS, RI), 'rãnh tĩnh mạch đơn', [], 'groove for the azygos vein', [], None, 'core', 'pressed:Azygos vein', {}),
    ('organ.right_lung.groove_oesophagus', (RI, RS), 'rãnh thực quản', ['ấn thực quản'], 'groove for the oesophagus', ['oesophageal impression'], None, 'core', 'pressed:oesophagus', {}),
    ('organ.left_lung.groove_aorta', (LS, LI), 'rãnh động mạch chủ', [], 'groove for the aorta', [], None, 'core', 'pressed:aort', {}),
    # ------------------------------------------------------------------ the segments on the lobes' surface
    ('organ.right_lung_superior_lobe.apical_segment', RS, 'phân thùy đỉnh', [], 'apical segment', [], 'Segmentum apicale [S I]', 'all', 'segment:1', {}),
    ('organ.right_lung_superior_lobe.posterior_segment', RS, 'phân thùy sau', [], 'posterior segment', [], 'Segmentum posterius [S II]', 'all', 'segment:2', {}),
    ('organ.right_lung_superior_lobe.anterior_segment', RS, 'phân thùy trước', [], 'anterior segment', [], 'Segmentum anterius [S III]', 'all', 'segment:3', {}),
    ('organ.right_lung_middle_lobe.lateral_segment', RM, 'phân thùy bên', [], 'lateral segment', [], 'Segmentum laterale [S IV]', 'all', 'segment:1', {}),
    ('organ.right_lung_middle_lobe.medial_segment', RM, 'phân thùy giữa', [], 'medial segment', [], 'Segmentum mediale [S V]', 'all', 'segment:2', {}),
    ('organ.right_lung_inferior_lobe.superior_segment', RI, 'phân thùy đỉnh của thùy dưới', ['phân thùy trên của thùy dưới'], 'superior segment', [], 'Segmentum superius [S VI]', 'all', 'segment:1', {}),
    ('organ.right_lung_inferior_lobe.medial_basal_segment', RI, 'phân thùy đáy giữa', [], 'medial basal segment', [], 'Segmentum basale mediale', 'all', 'segment:2', {}),
    ('organ.right_lung_inferior_lobe.anterior_basal_segment', RI, 'phân thùy đáy trước', [], 'anterior basal segment', [], 'Segmentum basale anterius [S VIII]', 'all', 'segment:3', {}),
    ('organ.right_lung_inferior_lobe.lateral_basal_segment', RI, 'phân thùy đáy bên', [], 'lateral basal segment', [], 'Segmentum basale laterale [S IX]', 'all', 'segment:4', {}),
    ('organ.right_lung_inferior_lobe.posterior_basal_segment', RI, 'phân thùy đáy sau', [], 'posterior basal segment', [], 'Segmentum basale posterius [S X]', 'all', 'segment:5', {}),
    ('organ.left_lung_superior_lobe.apicoposterior_segment', LS, 'phân thùy đỉnh sau', [], 'apicoposterior segment', [], 'Segmentum apicoposterius [S I+II]', 'all', 'segment:1', {}),
    ('organ.left_lung_superior_lobe.anterior_segment', LS, 'phân thùy trước', [], 'anterior segment', [], 'Segmentum anterius [S III]', 'all', 'segment:3', {}),
    ('organ.left_lung_superior_lobe.superior_lingular_segment', LS, 'phân thùy lưỡi trên', [], 'superior lingular segment', [], 'Segmentum lingulare superius [S IV]', 'all', 'segment:4', {}),
    ('organ.left_lung_superior_lobe.inferior_lingular_segment', LS, 'phân thùy lưỡi dưới', [], 'inferior lingular segment', [], 'Segmentum lingulare inferius [S V]', 'all', 'segment:5', {}),
    ('organ.left_lung_inferior_lobe.superior_segment', LI, 'phân thùy đỉnh của thùy dưới', ['phân thùy trên của thùy dưới'], 'superior segment', [], 'Segmentum superius [S VI]', 'all', 'segment:1', {}),
    ('organ.left_lung_inferior_lobe.medial_basal_segment', LI, 'phân thùy đáy giữa', [], 'medial basal segment', [], 'Segmentum basale mediale', 'all', 'segment:medial', {}),
    ('organ.left_lung_inferior_lobe.anterior_basal_segment', LI, 'phân thùy đáy trước', [], 'anterior basal segment', [], 'Segmentum basale anterius [S VIII]', 'all', 'segment:3', {}),
    ('organ.left_lung_inferior_lobe.lateral_basal_segment', LI, 'phân thùy đáy bên', [], 'lateral basal segment', [], 'Segmentum basale laterale [S IX]', 'all', 'segment:4', {}),
    ('organ.left_lung_inferior_lobe.posterior_basal_segment', LI, 'phân thùy đáy sau', [], 'posterior basal segment', [], 'Segmentum basale posterius [S X]', 'all', 'segment:5', {}),
    # ------------------------------------------------------------------ the pleura (a real pair: one card, both sides)
    ('organ.pleura.costal', PL, 'màng phổi sườn', [], 'costal pleura', ['costal part of the parietal pleura'], 'Pars costalis', 'core', 'pleura_surface:W', {'zone': True, 'pair': True}),
    ('organ.pleura.mediastinal', PL, 'màng phổi trung thất', [], 'mediastinal pleura', ['mediastinal part of the parietal pleura'], 'Pars mediastinalis', 'core', 'pleura_surface:M', {'zone': True, 'pair': True}),
    ('organ.pleura.diaphragmatic', PL, 'màng phổi hoành', [], 'diaphragmatic pleura', ['diaphragmatic part of the parietal pleura'], 'Pars diaphragmatica', 'core', 'pleura_surface:D', {'zone': True, 'pair': True}),
    ('organ.pleura.cupula', PL, 'đỉnh màng phổi', ['vòm màng phổi'], 'cervical pleura', ['cupula of the pleura', 'dome of the pleura'], 'Cupula pleurae', 'core', 'cupula', {'pair': True}),
    ('organ.pleura.costodiaphragmatic_recess', PL, 'ngách sườn hoành', ['góc sườn hoành'], 'costodiaphragmatic recess', [], 'Recessus costodiaphragmaticus', 'core', 'costodiaphragmatic_recess', {'pair': True}),
    ('organ.pleura.costomediastinal_recess', PL, 'ngách sườn trung thất', ['góc sườn trung thất'], 'costomediastinal recess', [], 'Recessus costomediastinalis', 'core', 'costomediastinal_recess', {'pair': True}),
    # ------------------------------------------------------------------ oesophagus, thymus
    ('organ.oesophagus_thoracic.aortic_constriction', OE, 'chỗ hẹp ngang cung động mạch chủ và phế quản chính trái', [], 'thoracic constriction of the oesophagus', ['aortobronchial constriction'],
     'Constrictio partis thoracicae', 'core', 'constriction:aorta', {}),
    ('organ.oesophagus_thoracic.diaphragmatic_constriction', OE, 'chỗ hẹp ở chỗ nối với tâm vị', ['chỗ hẹp ở nơi chui qua cơ hoành'], 'diaphragmatic constriction of the oesophagus', [],
     'Constrictio phrenica', 'core', 'constriction:hiatus', {}),
    ('organ.thymus.right_lobe', TH, 'thùy phải của tuyến ức', [], 'right lobe of the thymus', [], 'Lobus', 'core', 'thymus:right', {}),
    ('organ.thymus.left_lobe', TH, 'thùy trái của tuyến ức', [], 'left lobe of the thymus', [], 'Lobus', 'core', 'thymus:left', {}),
]

NECK = [
    ('organ.trachea_cervical.cartilages', TRC, 'sụn khí quản', ['vòng sụn khí quản'], 'tracheal cartilages', ['tracheal rings'], 'Cartilagines tracheales', 'core', 'rings', {}),
    ('organ.trachea_cervical.annular_ligaments', TRC, 'dây chằng vòng', [], 'annular ligaments of the trachea', [], 'Ligg. anularia', 'all', 'between_rings', {}),
    ('organ.trachea_cervical.membranous_wall', TRC, 'thành màng của khí quản', [], 'membranous wall of the trachea', [], 'Paries membranaceus', 'core', 'membranous_wall', {}),
    ('organ.oesophagus_cervical.cricoid_constriction', OEC, 'chỗ hẹp ngang sụn nhẫn', [], 'pharyngo-oesophageal constriction', ['cricoid constriction', 'upper oesophageal constriction'],
     'Constrictio pharyngooesophagealis', 'core', 'constriction:cricoid', {}),
]

ROWS = {'thorax': THORAX, 'neck': NECK}

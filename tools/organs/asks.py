#!/usr/bin/env python3
"""Practice questions about what the chest's organs do, what they are made of and what lies beside them: multiple choice and
fill-ins, beside the "name it", "tap it" and "which place is this" questions that tools/soft_questions makes for every layer.

Every question rests on one fact of a card (content/<member>/facts.json: checked, with sources that agree) and names it; it
says nothing that no card says. An answer that is a part or a place of the model is given by its id, so it always bears the
app's own name, and brings that part's own fact as the reason why it is wrong or right; an answer in words brings none.

  WHICH    (item, fact, vi, en, wrong ids)                  the item itself is the answer
  OTHER    (item, fact, vi, en, right id, wrong ids)        another part or place is the answer
  WORDS    (item, fact, vi, en, (vi, en) right, wrong ...)  the answers are words
  BLANK    (item, fact, vi, en, more names taken)           the item's own name is typed in
  NUMBER   (item, fact, vi, en, number, more forms taken)   a number is typed in
  segments()                                                bronchi and segments by their number, from the names on the cards

(fact: the end of the fact's id; "place>end" for a fact of another place of the same pack; "/tag" after it where one fact carries several questions.) A question's id is made of its kind, its item and that text: it stays the same when the words change, so the
answers given to it stay with it.

Run, after tools/soft_questions/build.py:  python3 tools/organs/asks.py     (--list: the questions as text, nothing written)"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TAG = 'tools/organs/asks'
MEMBERS = ('thorax_heart', 'heart_vessels', 'thorax_lymphatic', 'thorax_respiratory', 'thorax_digestive', 'neck_respiratory', 'neck_digestive')

RA, LA, RV, LV = ('organ.' + x for x in ('right_atrium', 'left_atrium', 'right_ventricle', 'left_ventricle'))
TV, MV, PV, AV = ('organ.' + x for x in ('tricuspid_valve', 'mitral_valve', 'pulmonary_valve', 'aortic_valve'))
PC, H, THYMUS, PLEURA = 'organ.pericardium', 'organ.heart.', 'organ.thymus', 'organ.pleura'
CS, AIS, PIS, IAG = (H + x for x in ('coronary_sulcus', 'anterior_interventricular_sulcus', 'posterior_interventricular_sulcus', 'interatrial_sulcus'))
AUR, AUL, CONUS, APEX = RA + '.auricle', LA + '.auricle', RV + '.conus_arteriosus', H + 'apex'
CHAMBERS, VALVES, SULCI = (RA, LA, RV, LV), (TV, MV, PV, AV), (CS, AIS, PIS, IAG)
RCA, LCA = 'artery.right_coronary', 'artery.left_coronary'
GCV, SINUS, ACV, MCV, SCV, PVL, OVL = ('vein.' + x for x in ('great_cardiac', 'coronary_sinus', 'anterior_cardiac', 'middle_cardiac', 'small_cardiac', 'posterior_of_left_ventricle', 'oblique_of_left_atrium'))
AIV, CX, LMB, DIAG, SEPT = (f'{LCA}.{x}' for x in ('anterior_interventricular_branch', 'circumflex_branch', 'left_marginal_branch', 'diagonal_branches', 'septal_branches'))
PIV, NODAL, RMB, RPL, RVB, RSEPT = (f'{RCA}.{x}' for x in ('posterior_interventricular_branch', 'sinuatrial_nodal_branch', 'right_marginal_branch', 'posterolateral_branches', 'right_ventricular_branches', 'septal_branches'))
TR, RMAIN, LMAIN = 'organ.trachea_thoracic', 'organ.right_main_bronchus', 'organ.left_main_bronchus'
B = {k: f'organ.{k}_lobar_bronchus' for k in ('right_superior', 'right_middle', 'right_inferior', 'left_superior', 'left_inferior')}
LOBE = {k: f"organ.{k.split('_')[0]}_lung_{k.split('_')[1]}_lobe" for k in B}
LUNG = 'organ.lung.'
SURFACES = tuple(LUNG + x for x in ('costal_surface', 'mediastinal_surface', 'diaphragmatic_surface', 'interlobar_surface'))
OBLIQUE, HORIZONTAL, HILUM = LUNG + 'oblique_fissure', 'organ.right_lung.horizontal_fissure', LUNG + 'hilum'
NOTCH, LINGULA, HEART_L = ('organ.left_lung.' + x for x in ('cardiac_notch', 'lingula', 'cardiac_impression')); HEART_R = 'organ.right_lung.cardiac_impression'
SAC = tuple(PLEURA + '.' + x for x in ('costal', 'mediastinal', 'diaphragmatic', 'cupula'))
LOW, FRONT = PLEURA + '.costodiaphragmatic_recess', PLEURA + '.costomediastinal_recess'
OES, OEC, TRC = 'organ.oesophagus_thoracic', 'organ.oesophagus_cervical', 'organ.trachea_cervical'


# names shown shorter among the answers, where the whole name would tell ("horizontal fissure of the right lung")
SHORT = {HORIZONTAL: ('khe ngang', 'horizontal fissure'), OBLIQUE: ('khe chếch', 'oblique fissure'), NOTCH: ('khuyết tim', 'cardiac notch'), LINGULA: ('lưỡi', 'lingula'), HEART_L: ('hố tim', 'cardiac impression'), HEART_R: ('ấn tim', 'cardiac impression'),
         HILUM: ('rốn phổi', 'hilum'), LUNG + 'apex': ('đỉnh phổi', 'apex')}


def but(items, one):
    return [x for x in items if x != one]


WHICH = [
    # the heart: chambers and valves
    (RA, 'function', 'Buồng tim nào nhận máu từ tĩnh mạch chủ trên, tĩnh mạch chủ dưới và xoang tĩnh mạch vành?', 'Which chamber of the heart receives blood from the superior vena cava, the inferior vena cava and the coronary sinus?', but(CHAMBERS, RA)),
    (LA, 'function', 'Buồng tim nào nhận máu giàu oxy từ bốn tĩnh mạch phổi?', 'Which chamber of the heart receives oxygen-rich blood from the four pulmonary veins?', but(CHAMBERS, LA)),
    (LA, 'next_to_oesophagus', 'Thực quản nằm ngay sau buồng tim nào?', 'The oesophagus lies directly behind which chamber of the heart?', but(CHAMBERS, LA)),
    (RV, 'function', 'Buồng tim nào bơm máu vào thân động mạch phổi?', 'Which chamber of the heart pumps blood into the pulmonary trunk?', but(CHAMBERS, RV)),
    (LV, 'function', 'Buồng tim nào bơm máu vào động mạch chủ?', 'Which chamber of the heart pumps blood into the aorta?', but(CHAMBERS, LV)),
    (LV, 'wall', 'Thành của tâm thất nào dày hơn?', 'Which ventricle has the thicker wall?', [RV]),
    (TV, 'function', 'Van tim nào đậy lỗ nhĩ thất phải?', 'Which heart valve guards the right atrioventricular orifice?', but(VALVES, TV)),
    (TV, 'function/closes', 'Van tim nào đóng lại khi tâm thất phải co?', 'Which heart valve closes when the right ventricle contracts?', but(VALVES, TV)),
    (MV, 'function', 'Van tim nào đậy lỗ nhĩ thất trái?', 'Which heart valve guards the left atrioventricular orifice?', but(VALVES, MV)),
    (MV, 'function/closes', 'Van tim nào đóng lại khi tâm thất trái co?', 'Which heart valve closes when the left ventricle contracts?', but(VALVES, MV)),
    (PV, 'function', 'Van tim nào mở khi tâm thất phải co?', 'Which heart valve opens when the right ventricle contracts?', but(VALVES, PV)),
    (AV, 'function', 'Van tim nào mở khi tâm thất trái co?', 'Which heart valve opens when the left ventricle contracts?', but(VALVES, AV)),
    # the heart: places
    (CS, 'identity', 'Rãnh nào của tim ngăn cách các tâm nhĩ với các tâm thất?', 'Which sulcus of the heart separates the atria from the ventricles?', but(SULCI, CS)),
    (AIS, 'identity', 'Rãnh nào chạy trên mặt ức sườn của tim, ngăn cách tâm thất phải với tâm thất trái?', 'Which sulcus runs on the sternocostal surface of the heart and separates the right ventricle from the left ventricle?', but(SULCI, AIS)),
    (PIS, 'identity', 'Rãnh nào chạy trên mặt hoành của tim, ngăn cách tâm thất phải với tâm thất trái?', 'Which sulcus runs on the diaphragmatic surface of the heart and separates the right ventricle from the left ventricle?', but(SULCI, PIS)),
    (AUL, 'identity', 'Cấu trúc nào nhô ra trước từ tâm nhĩ và ôm lấy gốc thân động mạch phổi?', 'Which structure projects forwards from an atrium and overlaps the root of the pulmonary trunk?', [AUR, CONUS, APEX]),
    (CONUS, 'identity', 'Phần nào của tâm thất phải thu hẹp dần về phía lỗ thân động mạch phổi?', 'Which part of the right ventricle narrows towards the opening of the pulmonary trunk?', [RV + '.right_atrioventricular_orifice', APEX, AUR]),
    (TV + '.anterior_leaflet', 'identity', 'Lá nào của van ba lá thường lớn nhất?', 'Which leaflet of the tricuspid valve is usually the largest?', [TV + '.posterior_leaflet', TV + '.septal_leaflet']),
    (MV + '.anterior_leaflet', 'identity', 'Lá nào của van hai lá nằm về phía lỗ động mạch chủ?', 'Which leaflet of the mitral valve lies towards the aortic orifice?', [MV + '.posterior_leaflet']),
    (MV + '.posterior_leaflet', 'identity', 'Lá nào của van hai lá nằm về phía thành bên của tâm thất trái?', 'Which leaflet of the mitral valve lies towards the lateral wall of the left ventricle?', [MV + '.anterior_leaflet']),
    (AV + '.right_cusp', 'identity', 'Động mạch vành phải tách ra ngay phía trên van bán nguyệt nào?', 'The right coronary artery arises just above which semilunar cusp?', [AV + '.left_cusp', AV + '.posterior_cusp', PV + '.right_cusp']),
    (AV + '.left_cusp', 'identity', 'Động mạch vành trái tách ra ngay phía trên van bán nguyệt nào?', 'The left coronary artery arises just above which semilunar cusp?', [AV + '.right_cusp', AV + '.posterior_cusp', PV + '.left_cusp']),
    (AV + '.posterior_cusp', 'identity', 'Van bán nguyệt nào của van động mạch chủ không có động mạch vành tách ra ở phía trên?', 'Which cusp of the aortic valve has no coronary artery arising above it?', [AV + '.right_cusp', AV + '.left_cusp']),
    (PC + '.transverse_sinus', 'identity', 'Xoang nào của ngoại tâm mạc nằm sau động mạch chủ lên và thân động mạch phổi, trước tĩnh mạch chủ trên?', 'Which pericardial sinus lies behind the ascending aorta and the pulmonary trunk and in front of the superior vena cava?', [PC + '.oblique_sinus']),
    (PC + '.oblique_sinus', 'identity', 'Xoang nào của ngoại tâm mạc là túi cùng nằm sau tâm nhĩ trái, giữa các tĩnh mạch phổi phải và trái?', 'Which pericardial sinus is the blind recess behind the left atrium, between the right and the left pulmonary veins?', [PC + '.transverse_sinus']),
    # the heart's own vessels
    (LCA, 'function', 'Động mạch vành nào cấp máu cho phần lớn vách gian thất?', 'Which coronary artery supplies most of the interventricular septum?', [RCA]),
    (GCV, 'origin', 'Tĩnh mạch nào bắt đầu ở đỉnh tim và đi lên trong rãnh gian thất trước?', 'Which vein begins at the apex of the heart and ascends in the anterior interventricular sulcus?', [MCV, SCV, PVL]),
    (SINUS, 'function', 'Mạch nào nhận phần lớn máu tĩnh mạch của tim?', 'Which vessel receives most of the heart’s venous blood?', [ACV, SCV, OVL]),
    (ACV, 'origin', 'Mạch nào của tim đổ thẳng vào tâm nhĩ phải, không qua xoang tĩnh mạch vành?', 'Which vessel of the heart opens directly into the right atrium, not through the coronary sinus?', [GCV, MCV, SCV]),
    (MCV, 'origin', 'Tĩnh mạch nào đi trong rãnh gian thất sau?', 'Which vein runs in the posterior interventricular sulcus?', [GCV, SCV, ACV]),
    (SCV, 'origin', 'Tĩnh mạch nào của tim đi cùng nhánh bờ phải của động mạch vành phải?', 'Which vein of the heart runs with the right marginal branch of the right coronary artery?', [GCV, MCV, OVL]),
    (RMB, 'right_marginal_branch', 'Nhánh nào của động mạch vành phải chạy dọc bờ dưới của tim về phía đỉnh tim?', 'Which branch of the right coronary artery runs along the inferior border of the heart towards the apex?', [PIV, NODAL, RPL]),
    (AIV, 'anterior_interventricular_branch', 'Nhánh nào của động mạch vành trái chạy tới khuyết đỉnh tim?', 'Which branch of the left coronary artery runs to the notch of the cardiac apex?', [CX, LMB, DIAG]),
    (CX, 'circumflex_branch', 'Nhánh nào của động mạch vành trái đi trong rãnh vành, vòng qua bờ trái ra mặt hoành của tim?', 'Which branch of the left coronary artery runs in the coronary sulcus round the left border to the diaphragmatic surface of the heart?', [AIV, LMB, DIAG]),
    (LMB, 'left_marginal_branch', 'Nhánh nào tách từ nhánh mũ và cấp máu cho tâm thất trái?', 'Which branch arises from the circumflex branch and supplies the left ventricle?', [DIAG, AIV, SEPT]),
    (DIAG, 'diagonal_branches', 'Những nhánh nào tách từ nhánh gian thất trước và cấp máu cho thành bên của tâm thất trái?', 'Which branches arise from the anterior interventricular branch and supply the lateral wall of the left ventricle?', [SEPT, LMB, CX]),
    (SCV + '.right_marginal_vein', 'right_marginal_vein', 'Tĩnh mạch nào chạy dọc bờ dưới của tim và đổ vào tĩnh mạch tim nhỏ?', 'Which vein runs along the inferior border of the heart and joins the small cardiac vein?', [GCV + '.left_marginal_vein', GCV + '.anterior_interventricular_vein', MCV]),
    # windpipe and bronchi
    (RMAIN, 'function', 'Phế quản chính nào ngắn hơn, rộng hơn và dốc hơn?', 'Which main bronchus is shorter, wider and more vertical?', [LMAIN]),
    (LMAIN, 'function', 'Phế quản chính nào dài hơn, hẹp hơn và nằm ngang hơn?', 'Which main bronchus is longer, narrower and less vertical?', [RMAIN]),
    (TR + '.membranous_wall', 'identity', 'Phần nào của khí quản đóng kín khoảng hở phía sau của các sụn khí quản?', 'Which part of the trachea closes the posterior gap of the tracheal cartilages?', [TR + '.annular_ligaments', TR + '.carina', TR + '.cartilages']),
    (TR + '.carina', 'identity', 'Cấu trúc nào là gờ nằm giữa lỗ của hai phế quản chính?', 'Which structure is the ridge between the openings of the two main bronchi?', [TR + '.annular_ligaments', TR + '.membranous_wall', TR + '.cartilages']),
    (TR + '.annular_ligaments', 'identity', 'Cấu trúc nào nối các sụn khí quản kề nhau?', 'Which structures connect adjacent tracheal cartilages?', [TR + '.membranous_wall', TR + '.carina', LUNG + 'pulmonary_ligament']),
    # lungs
    (SURFACES[0], 'identity', 'Mặt nào của phổi lồi, áp vào mặt trong của thành ngực?', 'Which surface of the lung is convex and lies against the internal surface of the thoracic wall?', but(SURFACES, SURFACES[0])),
    (SURFACES[1], 'identity', 'Rốn phổi nằm ở mặt nào của phổi?', 'On which surface of the lung does the hilum lie?', but(SURFACES, SURFACES[1])),
    (HORIZONTAL, 'identity', 'Khe gian thùy nào chỉ có ở phổi phải?', 'Which interlobar fissure is found only in the right lung?', [OBLIQUE]),
    (OBLIQUE, 'identity', 'Khe gian thùy nào có ở cả hai phổi?', 'Which interlobar fissure is present in both lungs?', [HORIZONTAL]),
    (HILUM, 'identity', 'Các thành phần của cuống phổi đi qua cấu trúc nào của phổi?', 'Through which area of the lung do the structures of its root pass?', [LUNG + 'apex', OBLIQUE, NOTCH]),
    (NOTCH, LUNG + 'anterior_border>more', 'Bờ trước của phổi trái vòng ra ngoài ở ngang sụn sườn IV, tạo nên cấu trúc nào?', 'The anterior border of the left lung turns laterally at the fourth costal cartilage. Which feature does it form there?', [LINGULA, HEART_L, HILUM]),
    (LINGULA, 'identity', 'Phần nào của phổi trái tương ứng với thùy giữa của phổi phải?', 'Which part of the left lung corresponds to the middle lobe of the right lung?', [NOTCH, HEART_L, LUNG + 'apex']),
    ('organ.right_lung.groove_azygos_vein', 'identity', 'Vết ấn nào nằm sát rốn phổi phải?', 'Which impression lies close to the hilum of the right lung?', [LUNG + 'groove_subclavian_artery', 'organ.left_lung.groove_aorta', HEART_R]),
    ('organ.left_lung.groove_aorta', 'identity', 'Vết ấn nào nằm ở phía trên và phía sau rốn phổi trái?', 'Which impression lies above and behind the hilum of the left lung?', ['organ.right_lung.groove_azygos_vein', 'organ.right_lung.groove_oesophagus', HEART_L]),
    # pleura
    (SAC[0], 'identity', 'Phần nào của màng phổi thành lót mặt trong của thành ngực?', 'Which part of the parietal pleura lines the internal surface of the thoracic wall?', but(SAC, SAC[0])),
    (LOW, 'more', 'Dịch trong ổ màng phổi đọng lại ở ngách nào?', 'In which recess does fluid in the pleural cavity collect?', [FRONT]),
    (FRONT, 'identity', 'Ngách màng phổi nào chạy dọc bờ trước của phổi?', 'Which pleural recess lies along the anterior border of the lung?', [LOW]),
    # gullet
    (OES + '.diaphragmatic_constriction', 'identity', 'Chỗ hẹp nào của thực quản nằm ở nơi thực quản chui qua cơ hoành?', 'Which narrowing of the oesophagus lies where it passes through the diaphragm?', [OES + '.aortic_constriction', OEC + '.cricoid_constriction']),
]

OTHER = [
    (H + 'sternocostal_surface', 'identity', 'Mặt ức sườn của tim phần lớn do buồng tim nào tạo nên?', 'Which chamber forms most of the sternocostal surface of the heart?', RV, but(CHAMBERS, RV)),
    (H + 'diaphragmatic_surface', 'more', 'Rãnh nào chia mặt hoành của tim thành phần tâm nhĩ và phần tâm thất?', 'Which sulcus divides the diaphragmatic surface of the heart into an atrial and a ventricular part?', CS, but(SULCI, CS)),
    (AIS, 'more', 'Tĩnh mạch nào đi trong rãnh gian thất trước?', 'Which vein runs in the anterior interventricular sulcus?', GCV, [MCV, SCV, ACV]),
    (RA + '.sulcus_terminalis', 'identity', 'Rãnh tận cùng nằm ở mặt ngoài của buồng tim nào?', 'On the external surface of which chamber of the heart does the sulcus terminalis lie?', RA, but(CHAMBERS, RA)),
    (GCV + '.left_marginal_vein', 'left_marginal_vein', 'Tĩnh mạch bờ trái của tim đổ vào tĩnh mạch nào?', 'Into which vein does the left marginal vein of the heart drain?', GCV, [SCV, MCV, ACV]),
    (PVL, 'origin', 'Tĩnh mạch sau của tâm thất trái đổ vào mạch nào?', 'Into which vessel does the posterior vein of the left ventricle drain?', SINUS, [GCV, SCV, ACV]),
    (LOBE['right_superior'], 'fissures', 'Khe nào ngăn cách thùy trên với thùy giữa của phổi phải?', 'Which fissure separates the superior lobe from the middle lobe of the right lung?', HORIZONTAL, [OBLIQUE]),
    (LOBE['right_middle'], 'fissures', 'Khe nào ngăn cách thùy giữa với thùy dưới của phổi phải?', 'Which fissure separates the middle lobe from the inferior lobe of the right lung?', OBLIQUE, [HORIZONTAL]),
    (B['right_middle'], 'function', 'Phế quản thùy giữa phải là nhánh của phế quản nào?', 'The right middle lobar bronchus is a branch of which bronchus?', RMAIN, [LMAIN, B['right_superior'], B['right_inferior']]),
    (LUNG + 'inferior_border', 'identity', 'Bờ dưới của phổi vây quanh mặt nào của phổi?', 'Which surface of the lung does its inferior border surround?', SURFACES[2], but(SURFACES, SURFACES[2])),
    (LOBE['left_superior'], 'fissures', 'Khe nào ngăn cách thùy trên với thùy dưới của phổi trái?', 'Which fissure separates the superior lobe from the inferior lobe of the left lung?', OBLIQUE, [HORIZONTAL]),
    (TR + '.carina', 'identity/division', 'Khí quản chia đôi ở ngang cấu trúc nào?', 'At which structure does the trachea divide?', TR + '.carina', [TR + '.membranous_wall', TR + '.annular_ligaments', HILUM]),
]

WORDS = [
    # the heart
    (MV, 'cusps', 'Van hai lá có những lá van nào?', 'Which leaflets does the mitral valve have?', ('lá trước và lá sau', 'anterior and posterior'), ('lá trước và lá vách', 'anterior and septal'), ('lá phải và lá trái', 'right and left'), ('lá sau và lá vách', 'posterior and septal')),
    (TV, 'cusps', 'Van ba lá có những lá van nào?', 'Which leaflets does the tricuspid valve have?', ('lá trước, lá sau và lá vách', 'anterior, posterior and septal'), ('lá trước, lá phải và lá trái', 'anterior, right and left'), ('lá sau, lá phải và lá trái', 'posterior, right and left'), ('lá trước, lá sau và lá trái', 'anterior, posterior and left')),
    (PV, 'cusps', 'Van thân động mạch phổi gồm những van bán nguyệt nào?', 'Which semilunar cusps form the pulmonary valve?', ('trước, phải và trái', 'anterior, right and left'), ('sau, phải và trái', 'posterior, right and left'), ('trước, sau và vách', 'anterior, posterior and septal'), ('trước, sau và trái', 'anterior, posterior and left')),
    (AV, 'cusps', 'Van động mạch chủ gồm những van bán nguyệt nào?', 'Which semilunar cusps form the aortic valve?', ('sau, phải và trái', 'posterior, right and left'), ('trước, phải và trái', 'anterior, right and left'), ('trước, sau và vách', 'anterior, posterior and septal'), ('trước, sau và phải', 'anterior, posterior and right')),
    (H + 'left_pulmonary_surface', 'identity', 'Mặt phổi của tim do những phần nào của tim tạo nên?', 'Which parts of the heart form its left pulmonary surface?', ('tâm thất trái và tiểu nhĩ trái', 'the left ventricle and the left auricle'), ('tâm thất phải và tiểu nhĩ trái', 'the right ventricle and the left auricle'), ('tâm thất trái và tiểu nhĩ phải', 'the left ventricle and the right auricle'), ('tâm nhĩ phải và tâm thất phải', 'the right atrium and the right ventricle')),
    (H + 'base', 'identity', 'Đáy tim do mặt sau của những buồng tim nào tạo nên?', 'The posterior surfaces of which chambers form the base of the heart?', ('hai tâm nhĩ', 'the two atria'), ('hai tâm thất', 'the two ventricles'), ('tâm nhĩ phải và tâm thất phải', 'the right atrium and the right ventricle'), ('tâm nhĩ trái và tâm thất trái', 'the left atrium and the left ventricle')),
    (APEX, 'identity', 'Đỉnh tim nằm ngang mức khoang gian sườn nào bên trái?', 'At the level of which left intercostal space does the apex of the heart lie?', ('khoang gian sườn V', 'fifth'), ('khoang gian sườn III', 'third'), ('khoang gian sườn IV', 'fourth'), ('khoang gian sườn VII', 'seventh')),
    (H + 'apical_notch', 'identity', 'Hai rãnh nào gặp nhau ở khuyết đỉnh tim?', 'Which two sulci meet at the notch of the cardiac apex?', ('rãnh gian thất trước và rãnh gian thất sau', 'the anterior and the posterior interventricular sulci'), ('rãnh vành và rãnh gian thất trước', 'the coronary and the anterior interventricular sulci'), ('rãnh vành và rãnh gian nhĩ', 'the coronary sulcus and the interatrial groove'), ('rãnh gian nhĩ và rãnh gian thất sau', 'the interatrial groove and the posterior interventricular sulcus')),
    (IAG, 'identity', 'Rãnh gian nhĩ chạy ở đâu trên tim?', 'Where on the heart does the interatrial groove run?', ('ở đáy tim', 'on the base'), ('ở mặt ức sườn', 'on the sternocostal surface'), ('ở mặt phổi', 'on the left pulmonary surface'), ('ở đỉnh tim', 'on the apex')),
    (LA + '.openings_pulmonary_veins', 'identity', 'Có bao nhiêu tĩnh mạch phổi đổ vào tâm nhĩ trái?', 'How many pulmonary veins drain into the left atrium?', ('bốn', 'four'), ('hai', 'two'), ('ba', 'three'), ('sáu', 'six')),
    (H + 'tendinous_cords', 'more', 'Các thừng gân có chức năng gì?', 'What is the function of the tendinous cords?', ('giữ cho lá van không lật lên tâm nhĩ khi tâm thất co', 'to prevent the leaflets from everting into the atrium when the ventricle contracts'), ('đóng các van bán nguyệt khi tâm thất giãn', 'to close the semilunar cusps when the ventricle relaxes'), ('dẫn máu từ tâm nhĩ xuống tâm thất', 'to carry blood from the atrium into the ventricle'), ('gắn tim vào cơ hoành', 'to attach the heart to the diaphragm')),
    (PC, 'function', 'Màng nào tạo thành túi bao quanh tim và gốc các mạch máu lớn?', 'Which membrane forms the sac around the heart and the roots of the great vessels?', ('ngoại tâm mạc', 'pericardium'), ('nội tâm mạc', 'endocardium'), ('màng phổi', 'pleura'), ('phúc mạc', 'peritoneum')),
    (PC, 'function/fluid', 'Lớp dịch mỏng trong túi ngoại tâm mạc có tác dụng gì?', 'What is the function of the thin film of fluid inside the pericardial sac?', ('làm giảm ma sát khi tim co bóp', 'to reduce friction as the heart beats'), ('nuôi dưỡng cơ tim', 'to nourish the myocardium'), ('đóng các van tim', 'to close the heart valves'), ('dẫn truyền xung động của tim', 'to conduct the cardiac impulse')),
    (PC + '.fibrous_pericardium', 'identity', 'Lớp nào của ngoại tâm mạc dính vào cơ hoành?', 'Which layer of the pericardium is attached to the diaphragm?', ('ngoại tâm mạc sợi', 'fibrous pericardium'), ('lá thành của ngoại tâm mạc thanh mạc', 'parietal layer of the serous pericardium'), ('lá tạng của ngoại tâm mạc thanh mạc', 'visceral layer of the serous pericardium')),
    # the heart's own vessels
    (RCA, 'origin', 'Động mạch vành phải tách từ mạch nào?', 'From which vessel does the right coronary artery arise?', ('động mạch chủ lên', 'ascending aorta'), ('cung động mạch chủ', 'aortic arch'), ('thân động mạch phổi', 'pulmonary trunk'), ('động mạch chủ xuống', 'descending aorta')),
    (LCA, 'origin', 'Động mạch vành trái chia thành hai nhánh nào?', 'Into which two branches does the left coronary artery divide?', ('nhánh gian thất trước và nhánh mũ', 'the anterior interventricular and the circumflex branches'), ('nhánh gian thất sau và nhánh bờ phải', 'the posterior interventricular and the right marginal branches'), ('nhánh mũ và nhánh gian thất sau', 'the circumflex and the posterior interventricular branches'), ('nhánh gian thất trước và nhánh bờ phải', 'the anterior interventricular and the right marginal branches')),
    (PIV, 'posterior_interventricular_branch', 'Ở phần lớn số người, nhánh gian thất sau tách từ động mạch nào?', 'From which artery does the posterior interventricular branch arise in most people?', ('động mạch vành phải', 'right coronary artery'), ('nhánh mũ', 'circumflex branch'), ('nhánh gian thất trước', 'anterior interventricular branch'), ('động mạch chủ lên', 'ascending aorta')),
    (NODAL, 'sinuatrial_nodal_branch', 'Ở khoảng 60% số người, nhánh nút xoang nhĩ tách từ động mạch nào?', 'From which artery does the sinuatrial nodal branch arise in about 60% of people?', ('động mạch vành phải', 'right coronary artery'), ('nhánh mũ', 'circumflex branch'), ('nhánh gian thất trước', 'anterior interventricular branch'), ('động mạch chủ lên', 'ascending aorta')),
    (SEPT, 'septal_branches', 'Các nhánh vách của nhánh gian thất trước cấp máu cho phần nào của vách gian thất?', 'Which part of the interventricular septum do the septal branches of the anterior interventricular branch supply?', ('hai phần ba trước', 'the anterior two thirds'), ('hai phần ba sau', 'the posterior two thirds'), ('một phần ba trước', 'the anterior third'), ('một phần ba sau', 'the posterior third')),
    (RSEPT, 'septal_branches', 'Các nhánh vách của nhánh gian thất sau cấp máu cho phần nào của vách gian thất?', 'Which part of the interventricular septum do the septal branches of the posterior interventricular branch supply?', ('một phần ba sau', 'the posterior third'), ('một phần ba trước', 'the anterior third'), ('hai phần ba sau', 'the posterior two thirds'), ('hai phần ba trước', 'the anterior two thirds')),
    (OVL, 'origin', 'Tĩnh mạch chếch của tâm nhĩ trái đổ vào phần nào của xoang tĩnh mạch vành?', 'Into which part of the coronary sinus does the oblique vein of the left atrium drain?', ('đầu trái', 'its left end'), ('đoạn giữa', 'its middle part'), ('đầu phải', 'its right end')),
    (SINUS, 'origin', 'Xoang tĩnh mạch vành đổ vào buồng tim nào?', 'Into which chamber of the heart does the coronary sinus open?', ('tâm nhĩ phải', 'right atrium'), ('tâm nhĩ trái', 'left atrium'), ('tâm thất phải', 'right ventricle'), ('tâm thất trái', 'left ventricle')),
    # thymus
    (THYMUS, 'function', 'Các tế bào lympho T trưởng thành ở cơ quan nào?', 'In which organ do T lymphocytes mature?', ('tuyến ức', 'thymus'), ('lách', 'spleen'), ('tuyến giáp', 'thyroid gland'), ('gan', 'liver')),
    (THYMUS, 'function/puberty', 'Sau tuổi dậy thì, tuyến ức thay đổi thế nào?', 'What happens to the thymus after puberty?', ('teo dần và được thay bằng mô mỡ', 'it gradually involutes and is replaced by adipose tissue'), ('tiếp tục lớn dần suốt đời', 'it continues to grow throughout life'), ('giữ nguyên kích thước', 'it remains the same size'), ('được thay bằng mô sụn', 'it is replaced by cartilage')),
    (THYMUS, 'next_to_pericardium', 'Phần dưới của tuyến ức nằm trước cấu trúc nào?', 'Which structure lies behind the lower part of the thymus?', ('ngoại tâm mạc', 'pericardium'), ('thực quản', 'oesophagus'), ('cột sống ngực', 'thoracic vertebral column'), ('cơ hoành', 'diaphragm')),
    (THYMUS + '.right_lobe', 'identity', 'Tuyến ức có mấy thùy?', 'How many lobes does the thymus have?', ('hai', 'two'), ('một', 'one'), ('ba', 'three'), ('năm', 'five')),
    (THYMUS + '.left_lobe', 'identity', 'Hai thùy của tuyến ức nối với nhau ở đâu?', 'Where are the two lobes of the thymus united?', ('ở đường giữa', 'in the midline'), ('ở sau khí quản', 'behind the trachea'), ('ở rốn phổi phải', 'at the hilum of the right lung'), ('trên cơ hoành', 'on the diaphragm')),
    # windpipe and bronchi
    (TR, 'next_to_oesophagus', 'Cấu trúc nào nằm sau khí quản?', 'Which structure lies behind the trachea?', ('thực quản', 'oesophagus'), ('tuyến ức', 'thymus'), ('xương ức', 'sternum'), ('thân động mạch phổi', 'pulmonary trunk')),
    (TR + '.cartilages', 'identity', 'Các sụn khí quản hở ở phía nào?', 'On which side are the tracheal cartilages open?', ('phía sau', 'posteriorly'), ('phía trước', 'anteriorly'), ('bên phải', 'on the right'), ('bên trái', 'on the left')),
    (TR + '.cartilages', 'more', 'Các sụn khí quản có chức năng gì?', 'What is the function of the tracheal cartilages?', ('giữ cho khí quản luôn mở', 'to keep the trachea open'), ('đẩy thức ăn xuống dạ dày', 'to move food towards the stomach'), ('trao đổi khí với máu', 'to exchange gases with the blood'), ('tạo ra âm thanh', 'to produce sound')),
    (RMAIN, 'o_right_bronchi', 'Phế quản chính phải chia thành bao nhiêu phế quản thùy?', 'Into how many lobar bronchi does the right main bronchus divide?', ('ba', 'three'), ('hai', 'two'), ('bốn', 'four'), ('năm', 'five')),
    (LMAIN, 'o_left_bronchi', 'Phế quản chính trái chia thành bao nhiêu phế quản thùy?', 'Into how many lobar bronchi does the left main bronchus divide?', ('hai', 'two'), ('ba', 'three'), ('bốn', 'four'), ('năm', 'five')),
    (RMAIN + '.cartilages', 'identity', 'Ở phế quản chính, sụn có hình dạng thế nào?', 'What form do the cartilages take in the main bronchus?', ('các vòng sụn như ở khí quản', 'rings, like those of the trachea'), ('các mảnh sụn rời, không đều', 'separate, irregular plates'), ('một ống sụn liền', 'one continuous tube'), ('không có sụn', 'the main bronchus has no cartilage')),
    (LMAIN + '.cartilages', 'more', 'Các sụn ở thành phế quản chính có chức năng gì?', 'What is the function of the cartilages in the wall of the main bronchus?', ('giữ cho phế quản luôn mở', 'to keep the bronchus open'), ('làm hẹp phế quản khi thở ra', 'to narrow the bronchus during expiration'), ('trao đổi khí với máu', 'to exchange gases with the blood'), ('tiết dịch màng phổi', 'to secrete pleural fluid')),
    # lungs
    (LOBE['right_superior'], 'function', 'Sự trao đổi khí trong một thùy phổi diễn ra ở đâu?', 'Where in a lobe of the lung does gas exchange take place?', ('trong các phế nang', 'in the alveoli'), ('trong các phế quản thùy', 'in the lobar bronchi'), ('trong ổ màng phổi', 'in the pleural cavity'), ('trong các động mạch phổi', 'in the pulmonary arteries')),
    (LOBE['right_middle'], 'function', 'Phổi phải có bao nhiêu thùy?', 'How many lobes does the right lung have?', ('ba', 'three'), ('hai', 'two'), ('bốn', 'four'), ('năm', 'five')),
    (LOBE['left_inferior'], 'function', 'Phổi trái có bao nhiêu thùy?', 'How many lobes does the left lung have?', ('hai', 'two'), ('ba', 'three'), ('bốn', 'four'), ('năm', 'five')),
    (SURFACES[2], 'more', 'Qua cơ hoành, mặt hoành của phổi phải nằm trên cơ quan nào?', 'Which organ lies below the diaphragmatic surface of the right lung, on the other side of the diaphragm?', ('gan', 'liver'), ('dạ dày', 'stomach'), ('lách', 'spleen'), ('thận phải', 'right kidney')),
    (SURFACES[2], 'more/left', 'Qua cơ hoành, mặt hoành của phổi trái nằm trên phần nào của dạ dày?', 'Which part of the stomach lies below the diaphragmatic surface of the left lung, on the other side of the diaphragm?', ('đáy vị', 'fundus'), ('thân vị', 'body'), ('hang vị', 'pyloric antrum'), ('môn vị', 'pylorus')),
    (LUNG + 'apex', 'identity', 'Đỉnh phổi nhô lên nền cổ qua lỗ nào?', 'Through which opening does the apex of the lung extend into the root of the neck?', ('lỗ trên của lồng ngực', 'superior thoracic aperture'), ('lỗ dưới của lồng ngực', 'inferior thoracic aperture'), ('lỗ tĩnh mạch chủ', 'caval opening'), ('khoang gian sườn I', 'first intercostal space')),
    (LUNG + 'anterior_border', 'more', 'Ở phổi trái, bờ trước vòng ra ngoài ở ngang sụn sườn nào?', 'At which costal cartilage does the anterior border of the left lung turn laterally?', ('sụn sườn IV', 'fourth'), ('sụn sườn II', 'second'), ('sụn sườn VI', 'sixth'), ('sụn sườn VIII', 'eighth')),
    (HILUM, 'more/right', 'Ở rốn phổi phải, động mạch phổi nằm ở đâu so với phế quản chính?', 'At the hilum of the right lung, where does the pulmonary artery lie in relation to the main bronchus?', ('phía trước', 'in front of it'), ('phía trên', 'above it'), ('phía sau', 'behind it'), ('phía dưới', 'below it')),
    (HILUM, 'more/left', 'Ở rốn phổi trái, động mạch phổi nằm ở đâu so với phế quản chính?', 'At the hilum of the left lung, where does the pulmonary artery lie in relation to the main bronchus?', ('phía trên', 'above it'), ('phía trước', 'in front of it'), ('phía sau', 'behind it'), ('phía dưới', 'below it')),
    (HEART_L, 'identity', 'Vì sao hố tim của phổi trái sâu hơn ấn tim của phổi phải?', 'Why is the cardiac impression deeper on the left lung than on the right lung?', ('vì tim lệch sang trái', 'because the heart lies more to the left'), ('vì phổi trái lớn hơn phổi phải', 'because the left lung is larger than the right'), ('vì phổi trái có ba thùy', 'because the left lung has three lobes'), ('vì phổi trái không có màng phổi', 'because the left lung has no pleura')),
    ('organ.right_lung.cardiac_impression', 'identity', 'Ấn tim nằm ở mặt nào của phổi phải?', 'On which surface of the right lung does the cardiac impression lie?', ('mặt trung thất', 'mediastinal surface'), ('mặt sườn', 'costal surface'), ('mặt hoành', 'diaphragmatic surface'), ('mặt gian thùy', 'interlobar surface')),
    ('organ.right_lung.groove_oesophagus', 'identity', 'Rãnh thực quản của phổi phải nằm ở đâu so với rốn phổi?', 'Where does the groove for the oesophagus lie in relation to the hilum of the right lung?', ('phía sau', 'behind it'), ('phía trước', 'in front of it'), ('phía trên', 'above it'), ('phía dưới', 'below it')),
    # pleura
    (PLEURA, 'function', 'Lớp dịch mỏng trong ổ màng phổi có tác dụng gì?', 'What is the function of the thin film of fluid in the pleural cavity?', ('giúp hai lá màng phổi trượt lên nhau khi thở', 'to allow the two layers of the pleura to glide over each other during breathing'), ('nuôi dưỡng nhu mô phổi', 'to nourish the lung tissue'), ('làm ấm không khí hít vào', 'to warm the inspired air'), ('trao đổi khí với máu', 'to exchange gases with the blood')),
    (SAC[1], PLEURA + '>function', 'Màng phổi trung thất thuộc lá nào của màng phổi?', 'To which layer of the pleura does the mediastinal pleura belong?', ('màng phổi thành', 'parietal pleura'), ('màng phổi tạng', 'visceral pleura')),
    (SAC[2], 'identity', 'Màng phổi hoành phủ mặt nào của cơ hoành?', 'Which surface of the diaphragm does the diaphragmatic pleura cover?', ('mặt trên', 'superior surface'), ('mặt dưới', 'inferior surface')),
    (SAC[3], 'identity', 'Đỉnh màng phổi thuộc lá nào của màng phổi?', 'To which layer of the pleura does the cervical pleura belong?', ('màng phổi thành', 'parietal pleura'), ('màng phổi tạng', 'visceral pleura')),
    (PLEURA, 'function/visceral', 'Lá nào của màng phổi phủ sát mặt ngoài của phổi?', 'Which layer of the pleura covers the lung?', ('màng phổi tạng', 'visceral pleura'), ('màng phổi thành', 'parietal pleura')),
    # gullet
    (OES, 'function', 'Thực quản chui qua cơ hoành ngang mức đốt sống nào?', 'At the level of which vertebra does the oesophagus pass through the diaphragm?', ('đốt sống ngực X', 'tenth thoracic vertebra'), ('đốt sống ngực VI', 'sixth thoracic vertebra'), ('đốt sống ngực XII', 'twelfth thoracic vertebra'), ('đốt sống thắt lưng II', 'second lumbar vertebra')),
    (OES, 'function/peristalsis', 'Thực quản đưa thức ăn xuống dạ dày nhờ gì?', 'How does the oesophagus carry food to the stomach?', ('các sóng nhu động', 'by waves of peristalsis'), ('sự co bóp của tim', 'by the beating of the heart'), ('áp suất trong khí quản', 'by the pressure in the trachea'), ('sự co của cơ hoành', 'by contraction of the diaphragm')),
    (OES + '.aortic_constriction', 'identity', 'Những cấu trúc nào bắt chéo thực quản ở chỗ hẹp nằm trong trung thất?', 'Which structures cross the oesophagus at its narrowing within the mediastinum?', ('cung động mạch chủ và phế quản chính trái', 'the aortic arch and the left main bronchus'), ('thân động mạch phổi và phế quản chính phải', 'the pulmonary trunk and the right main bronchus'), ('tĩnh mạch chủ trên và phế quản chính phải', 'the superior vena cava and the right main bronchus'), ('động mạch chủ lên và khí quản', 'the ascending aorta and the trachea')),
    (OES + '.diaphragmatic_constriction', 'more', 'Dị vật nuốt phải dễ mắc lại ở đâu trong thực quản?', 'Where in the oesophagus do swallowed foreign bodies tend to lodge?', ('ở các chỗ hẹp', 'at its narrowings'), ('ở đoạn rộng nhất', 'at its widest part'), ('ở giữa phần cổ', 'in the middle of its cervical part')),
    # the neck
    (TRC, 'function', 'Khí quản bắt đầu ở bờ dưới của sụn nào?', 'The trachea begins at the inferior border of which cartilage?', ('sụn nhẫn', 'cricoid cartilage'), ('sụn giáp', 'thyroid cartilage'), ('sụn phễu', 'arytenoid cartilage'), ('sụn nắp thanh môn', 'epiglottic cartilage')),
    (TRC, 'next_to_oesophagus', 'Ở cổ, thực quản nằm ở đâu so với khí quản?', 'In the neck, where does the oesophagus lie in relation to the trachea?', ('phía sau', 'behind it'), ('phía trước', 'in front of it'), ('bên phải', 'to the right of it'), ('bên trái', 'to the left of it')),
    (TRC + '.cartilages', 'more', 'Vì sao khí quản luôn mở?', 'What keeps the trachea open?', ('nhờ các vòng sụn', 'its cartilages'), ('nhờ cơ hoành', 'the diaphragm'), ('nhờ thực quản', 'the oesophagus'), ('nhờ dịch màng phổi', 'the pleural fluid')),
    (TRC + '.membranous_wall', 'identity', 'Cơ trơn khí quản nằm ở phần nào của thành khí quản?', 'In which part of the wall of the trachea does the trachealis muscle lie?', ('thành màng', 'membranous wall'), ('các vòng sụn', 'cartilages'), ('các dây chằng vòng', 'annular ligaments'), ('cựa khí quản', 'carina')),
    (TRC + '.annular_ligaments', 'identity', 'Các dây chằng vòng của khí quản nối những cấu trúc nào với nhau?', 'What do the annular ligaments of the trachea connect?', ('các sụn khí quản kề nhau', 'adjacent tracheal cartilages'), ('khí quản và thực quản', 'the trachea and the oesophagus'), ('hai phế quản chính', 'the two main bronchi'), ('khí quản và xương ức', 'the trachea and the sternum')),
    (OEC, 'function', 'Thực quản tiếp theo hầu ở ngang mức đốt sống cổ nào?', 'At the level of which cervical vertebra is the oesophagus continuous with the pharynx?', ('đốt sống cổ VI', 'sixth'), ('đốt sống cổ II', 'second'), ('đốt sống cổ III', 'third'), ('đốt sống cổ IV', 'fourth')),
    (OEC + '.cricoid_constriction', 'identity', 'Chỗ hẹp ở đầu trên của thực quản nằm ngang mức sụn nào?', 'At the level of which cartilage does the narrowing at the upper end of the oesophagus lie?', ('sụn nhẫn', 'cricoid cartilage'), ('sụn giáp', 'thyroid cartilage'), ('sụn phễu', 'arytenoid cartilage'), ('sụn nắp thanh môn', 'epiglottic cartilage')),
]

BLANK = [
    (RA, 'function', '____ nhận máu ít oxy từ tĩnh mạch chủ trên, tĩnh mạch chủ dưới và xoang tĩnh mạch vành.', 'The ____ receives oxygen-poor blood from the superior vena cava, the inferior vena cava and the coronary sinus.'),
    (LA, 'function', '____ nhận máu giàu oxy từ bốn tĩnh mạch phổi.', 'The ____ receives oxygen-rich blood from the four pulmonary veins.'),
    (RV, 'function', '____ bơm máu vào thân động mạch phổi để đưa máu lên phổi.', 'The ____ pumps blood into the pulmonary trunk, which carries it to the lungs.'),
    (LV, 'function', '____ bơm máu vào động mạch chủ để đưa máu đi nuôi cơ thể.', 'The ____ pumps blood into the aorta, which distributes it to the body.'),
    (TV, 'function', 'Van đậy lỗ nhĩ thất phải là ____.', 'The valve that guards the right atrioventricular orifice is the ____.'),
    (MV, 'function', 'Van đậy lỗ nhĩ thất trái là ____.', 'The valve that guards the left atrioventricular orifice is the ____.'),
    (PC, 'function', 'Túi sợi và thanh mạc bao quanh tim và gốc các mạch máu lớn là ____.', 'The fibroserous sac that encloses the heart and the roots of the great vessels is the ____.'),
    (H + 'sternocostal_surface', 'identity', 'Mặt của tim phần lớn do tâm thất phải tạo nên là ____.', 'The surface of the heart that is formed mostly by the right ventricle is the ____.', 'mặt ức sườn', 'sternocostal surface', 'mặt trước', 'anterior surface'),
    (H + 'diaphragmatic_surface', 'identity', 'Mặt của tim hướng xuống dưới là ____.', 'The surface of the heart that faces downwards is the ____.', 'mặt hoành', 'diaphragmatic surface', 'mặt dưới', 'inferior surface'),
    (H + 'base', 'identity', 'Phần của tim hướng ra sau và sang phải, do mặt sau của hai tâm nhĩ tạo nên, là ____.', 'The part of the heart that faces backwards and to the right and is formed by the posterior surfaces of the two atria is the ____.', 'base'),
    (APEX, 'identity', 'Phần của tim nằm ngang mức khoang gian sườn V bên trái, ngay sau thành ngực, là ____.', 'The part of the heart that lies at the level of the left fifth intercostal space, just behind the thoracic wall, is the ____.', 'apex'),
    (CS, 'identity', 'Rãnh chạy vòng quanh tim, ngăn cách các tâm nhĩ với các tâm thất, là ____.', 'The sulcus that encircles the heart and separates the atria from the ventricles is the ____.'),
    (AIS, 'identity', 'Rãnh chạy trên mặt ức sườn của tim, ngăn cách tâm thất phải với tâm thất trái, là ____.', 'The sulcus on the sternocostal surface of the heart that separates the right ventricle from the left ventricle is the ____.'),
    (PIS, 'identity', 'Rãnh chạy trên mặt hoành của tim, ngăn cách tâm thất phải với tâm thất trái, là ____.', 'The sulcus on the diaphragmatic surface of the heart that separates the right ventricle from the left ventricle is the ____.'),
    (AUR, 'identity', 'Túi cơ nhô ra trước từ tâm nhĩ phải là ____.', 'The muscular pouch that projects forwards from the right atrium is the ____.'),
    (AUL, 'identity', 'Phần nhô ra trước từ tâm nhĩ trái, ôm lấy gốc thân động mạch phổi, là ____.', 'The part that projects forwards from the left atrium and overlaps the root of the pulmonary trunk is the ____.'),
    (CONUS, 'identity', 'Phần tâm thất phải thu hẹp dần về phía lỗ thân động mạch phổi là ____.', 'The part of the right ventricle that narrows towards the opening of the pulmonary trunk is the ____.'),
    (H + 'tendinous_cords', 'identity', 'Các ____ nối các lá van ba lá và van hai lá với các cơ nhú của tâm thất.', 'The ____ connect the leaflets of the tricuspid and mitral valves to the papillary muscles of the ventricles.', 'chordae tendineae'),
    (H + 'semilunar_nodules', 'identity', 'Chỗ dày lên ở giữa bờ tự do của mỗi van bán nguyệt là ____.', 'The thickening at the middle of the free margin of a semilunar cusp is its ____.', 'nodule', 'nodule of the semilunar cusp'),
    (PC + '.fibrous_pericardium', 'identity', 'Lớp ngoài, dày và chắc, của ngoại tâm mạc là ____.', 'The thick, tough outer layer of the pericardium is the ____.'),
    (PC + '.transverse_sinus', 'identity', 'Khe nằm sau động mạch chủ lên và thân động mạch phổi, trước tĩnh mạch chủ trên, là ____.', 'The passage behind the ascending aorta and the pulmonary trunk and in front of the superior vena cava is the ____.', 'xoang ngang', 'transverse sinus'),
    (PC + '.oblique_sinus', 'identity', 'Túi cùng nằm sau tâm nhĩ trái, giữa các tĩnh mạch phổi phải và trái, là ____.', 'The blind recess behind the left atrium, between the right and the left pulmonary veins, is the ____.', 'xoang chếch', 'oblique sinus'),
    (SINUS, 'origin', 'Đoạn cuối giãn rộng của tĩnh mạch vành lớn là ____.', 'The dilated terminal part of the great cardiac vein is the ____.'),
    (MCV, 'origin', 'Tĩnh mạch đi trong rãnh gian thất sau cùng nhánh gian thất sau của động mạch vành phải là ____.', 'The vein that runs in the posterior interventricular sulcus with the posterior interventricular branch of the right coronary artery is the ____.'),
    (GCV, 'origin', 'Tĩnh mạch bắt đầu ở đỉnh tim, đi lên trong rãnh gian thất trước rồi theo rãnh vành, là ____.', 'The vein that begins at the apex of the heart, ascends in the anterior interventricular sulcus and then follows the coronary sulcus is the ____.'),
    (AIV, 'anterior_interventricular_branch', 'Nhánh của động mạch vành trái chạy tới khuyết đỉnh tim là ____.', 'The branch of the left coronary artery that runs to the notch of the cardiac apex is the ____.'),
    (CX, 'circumflex_branch', 'Nhánh của động mạch vành trái đi trong rãnh vành, vòng qua bờ trái ra mặt hoành của tim, là ____.', 'The branch of the left coronary artery that runs in the coronary sulcus round the left border to the diaphragmatic surface of the heart is the ____.'),
    (THYMUS, 'function', 'Cơ quan bạch huyết nơi các tế bào lympho T trưởng thành là ____.', 'The lymphoid organ in which T lymphocytes mature is the ____.'),
    (RMAIN, 'function', 'So với phế quản chính trái, ____ ngắn hơn, rộng hơn và dốc hơn.', 'Compared with the left main bronchus, the ____ is shorter, wider and more vertical.'),
    (LMAIN, 'function', 'So với phế quản chính phải, ____ dài hơn, hẹp hơn và nằm ngang hơn.', 'Compared with the right main bronchus, the ____ is longer, narrower and less vertical.'),
    (TR + '.membranous_wall', 'identity', 'Phần thành khí quản đóng kín khoảng hở phía sau của các sụn khí quản là ____.', 'The part of the wall of the trachea that closes the posterior gap of the tracheal cartilages is the ____.', 'thành màng', 'membranous wall'),
    (TR + '.carina', 'identity', 'Gờ nằm giữa lỗ của hai phế quản chính, ở nơi khí quản chia đôi, là ____.', 'The ridge between the openings of the two main bronchi, where the trachea divides, is the ____.', 'carina'),
    (SURFACES[3], 'identity', 'Mặt nơi các thùy phổi áp vào nhau là ____.', 'The surface along which the lobes of the lung face each other is the ____.', 'mặt gian thùy', 'interlobar surface'),
    (LUNG + 'vertebral_part', 'identity', 'Phần phổi áp vào mặt bên của cột sống ngực là ____.', 'The part of the lung that lies against the lateral aspect of the thoracic vertebral column is the ____.', 'phần cột sống', 'vertebral part'),
    (HORIZONTAL, 'identity', 'Khe ngăn cách thùy trên với thùy giữa của phổi phải là ____.', 'The fissure that separates the superior lobe from the middle lobe of the right lung is the ____.', 'horizontal fissure'),
    (OBLIQUE, 'identity', 'Khe ngăn cách thùy dưới với các thùy còn lại ở cả hai phổi là ____.', 'The fissure that separates the inferior lobe from the rest of the lung on both sides is the ____.', 'oblique fissure'),
    (HILUM, 'identity', 'Nơi các thành phần của cuống phổi đi qua là ____.', 'The area through which the structures of the root of the lung pass is the ____.', 'hilum'),
    (LUNG + 'pulmonary_ligament', 'identity', 'Nếp màng phổi chạy từ rốn phổi xuống dưới là ____.', 'The fold of pleura that extends downwards from the hilum of the lung is the ____.'),
    (NOTCH, LUNG + 'anterior_border>more', 'Bờ trước của phổi trái vòng ra ngoài ở ngang sụn sườn IV, tạo nên ____.', 'The anterior border of the left lung turns laterally at the fourth costal cartilage and forms the ____.', 'cardiac notch'),
    (LINGULA, 'identity', 'Phần lồi ra ở phía trước dưới của thùy trên phổi trái là ____.', 'The projection of the anteroinferior part of the superior lobe of the left lung is the ____.', 'lưỡi', 'lingula'),
    (LOW, 'identity', 'Nơi thấp nhất của ổ màng phổi, nằm giữa màng phổi sườn và màng phổi hoành, là ____.', 'The lowest part of the pleural cavity, between the costal and the diaphragmatic pleura, is the ____.'),
    (FRONT, 'identity', 'Khe nằm giữa màng phổi sườn và màng phổi trung thất, chạy dọc bờ trước của phổi, là ____.', 'The cleft between the costal and the mediastinal pleura, along the anterior border of the lung, is the ____.'),
]

NUMBER = [
    (APEX, 'identity', 'Đỉnh tim nằm ngang mức khoang gian sườn ____ bên trái.', 'The apex of the heart lies at the level of the left ____ intercostal space.', '5', 'V', 'năm', 'thứ năm', '5th', 'fifth'),
    (LA + '.openings_pulmonary_veins', 'identity', 'Có ____ tĩnh mạch phổi đổ vào tâm nhĩ trái.', '____ pulmonary veins drain into the left atrium.', '4', 'bốn', 'four'),
    (TR + '.cartilages', 'identity', 'Khí quản có ____ vòng sụn hình chữ C.', 'The trachea has ____ C-shaped cartilages.', '16–20', '16-20', '16 - 20', '16 đến 20', '16 to 20'),
    (LUNG + 'apex', 'identity', 'Đỉnh phổi cao hơn xương đòn khoảng ____ cm.', 'The apex of the lung lies about ____ cm above the clavicle.', '3', 'ba', 'three'),
    (RMAIN, 'o_right_bronchi', 'Phế quản chính phải chia thành ____ phế quản thùy.', 'The right main bronchus divides into ____ lobar bronchi.', '3', 'ba', 'three'),
    (LMAIN, 'o_left_bronchi', 'Phế quản chính trái chia thành ____ phế quản thùy.', 'The left main bronchus divides into ____ lobar bronchi.', '2', 'hai', 'two'),
    (OES, 'function', 'Thực quản chui qua cơ hoành ngang mức đốt sống ngực ____.', 'The oesophagus passes through the diaphragm at the level of the ____ thoracic vertebra.', '10', 'X', 'T10', 'N10', 'mười', 'thứ mười', '10th', 'tenth'),
    (OEC, 'function', 'Thực quản tiếp theo hầu ở ngang mức đốt sống cổ ____.', 'The oesophagus is continuous with the pharynx at the level of the ____ cervical vertebra.', '6', 'VI', 'C6', 'sáu', 'thứ sáu', '6th', 'sixth'),
    (TRC, 'function', 'Khí quản bắt đầu ở ngang mức đốt sống cổ ____.', 'The trachea begins at the level of the ____ cervical vertebra.', '6', 'VI', 'C6', 'sáu', 'thứ sáu', '6th', 'sixth'),
]


def segments(names, facts):
    """each segmental bronchus and each segment, asked by the bronchus' number (B1 to B10); the wrong answers are the others of the same lung,
    the nearest numbers first. (rows as WHICH, with the names the answers bear: the number itself is taken off them)"""
    rows = []
    for side, vi_side, en_side in (('right', 'phổi phải', 'right lung'), ('left', 'phổi trái', 'left lung')):
        tubes = [(k, re.search(r'\(B([\d+]+)\)', n['vi'])) for k, n in names.items() if k.startswith(f'organ.{side}_') and '_lobar_bronchus.' in k]
        tubes = {k: m[1] for k, m in tubes if m}; plain = {k: {x: re.sub(r' \(B[\d+]+\)', '', names[k][x]) for x in ('vi', 'en')} for k in tubes}
        for n in plain.values():                                                # ("superior lingular bronchus": the one name without "segmental" would tell)
            n['en'] = n['en'].replace('lingular bronchus', 'lingular segmental bronchus')
        parts = {k: re.search(r'\(B([\d+]+)\)', facts[k]['identity']['text']['vi'])[1] for k in names if k.startswith(f'organ.{side}_lung_') and k.endswith('_segment')}
        assert sorted(tubes.values()) == sorted(parts.values()), (side, tubes, parts)
        for of, shown, vi, en in ((tubes, plain, 'Ở {}, phế quản phân thùy nào mang số B{}?', 'In the {}, which segmental bronchus is numbered B{}?'),
                                  (parts, None, 'Ở {}, phân thùy nào nhận khí từ phế quản phân thùy B{}?', 'In the {}, which segment receives its air from the segmental bronchus B{}?')):
            order = sorted(of, key=lambda k: int(re.match(r'\d+', of[k])[0]))
            for i, k in enumerate(order):
                near = sorted((x for x in order if x != k), key=lambda x: (abs(order.index(x) - i), order.index(x)))[:3]
                rows.append((k, 'identity/number', vi.format(vi_side, of[k]), en.format(en_side, of[k]), near, {x: shown[x] for x in [k, *near]} if shown else None))
    return rows


def read(packs):
    """what each pack says: {pack: (its cards' names, their depth, {part or place: {end of the fact's id: fact}})}"""
    got = {}
    for m in packs:
        cards, checked = (json.load(open(os.path.join(ROOT, 'content', m, x + '.json'), encoding='utf-8'))[x] for x in ('cards', 'facts')); facts = {}
        for f in checked:
            if f['status'] == 'cross_checked':
                facts.setdefault(f['about'], {})[f['id'].rsplit('.', 1)[1]] = f
        got[m] = ({c['id']: {x: c['names'][x] for x in ('vi', 'en')} for c in cards}, {c['id']: c.get('depth', 'core') for c in cards}, facts)
    return got


def rows():
    """the questions of this file as rows: (kind of row, item, fact, vi, en, the rest)"""
    got = read(MEMBERS); names, facts = ({k: v for g in got.values() for k, v in g[i].items()} for i in (0, 2))
    return [(kind, *r) for kind, table in (('which', WHICH), ('other', OTHER), ('shown', segments(names, facts)), ('words', WORDS), ('blank', BLANK), ('number', NUMBER)) for r in table]


def build(packs=MEMBERS, asked=None, short=SHORT, lent=None, by=TAG):
    """({pack: its questions}, the names of all parts and places, the rows no pack could ask). A row is asked in every pack that has its item and
    its fact, under the same id; an answer that the pack has no card for is shown by the name it bears elsewhere (lent: names of still other packs)"""
    asked = asked or rows(); got = read(packs); every = {**(lent or {}), **{k: n for g in got.values() for k, n in g[0].items()}}; out, used = {}, set()
    for m, (names, depth, facts) in got.items():
        groups = {k: next(iter(v.values())) for k, v in facts.items() if k.startswith('o_')}      # (a group's own fact, for its members)
        out[m] = []

        def found(item, fact):
            place, _, end = fact.partition('/')[0].rpartition('>'); return facts.get(place or item, {}).get(end) or groups.get(end)

        def add(kind, template, item, fact, more):
            f = found(item, fact); q = {'item': item, 'depth': depth[item], 'id': f'{kind}.{template}:{item}:' + fact.replace('/', ':'), 'kind': kind, 'template': template, 'fact': f['id'], 'facts': [f['id']], **more, 'by': by}
            assert q['id'] not in {x['id'] for x in out[m]}, q['id']; out[m].append(q)

        def reason(key, fact):
            """the fact an answer brings: the question's own for the right one, else the first of that part, when this pack has it"""
            f = fact if fact else next((x for x in facts.get(key, {}).values()), None); return f['id'] if f else None

        def choice(item, fact, vi, en, right, wrong, shown=None, tail=''):
            f = found(item, fact); options = [right, *wrong]
            assert len(set(options)) == len(options) and len({(shown or every)[x]['vi'] for x in options}) == len(options), (item, options)
            add('mcq', 'identity', item, fact + tail, {'prompt': {'vi': vi, 'en': en}, 'options': options, 'answer': right, 'why': {x: reason(x, f if x == right else None) for x in options}})
            if shown or any(x in short or x not in names for x in options):
                out[m][-1]['option_names'] = {x: shown[x] if shown else dict(zip(('vi', 'en'), short[x])) if x in short else every[x] for x in options}
        for n, (row, item, fact, vi, en, *more) in enumerate(asked):
            if item not in names or not found(item, fact):
                continue
            used.add(n)
            if row == 'which':
                choice(item, fact, vi, en, item, *more)
            elif row == 'other':
                choice(item, fact, vi, en, *more, tail='' if '/' in fact else '/other')
            elif row == 'shown':
                choice(item, fact, vi, en, item, *more)
            elif row == 'words':
                keys = [f'w{i}' for i in range(len(more))]; assert len({x[0] for x in more}) == len({x[1] for x in more}) == len(more), item
                add('mcq', 'identity', item, fact if '/' in fact else fact + '/words', {'prompt': {'vi': vi, 'en': en}, 'options': keys, 'option_names': {k: {'vi': v, 'en': e} for k, (v, e) in zip(keys, more)}, 'answer': keys[0], 'why': {k: None for k in keys}})
            elif row == 'blank':
                add('fill', 'identity', item, fact, {'text': {'vi': vi, 'en': en}, **({'accept_text': more} if more else {})})
                for x, text in (('vi', vi), ('en', en)):                         # (the sentence must not give the name away)
                    assert text.count('____') == 1 and names[item][x].lower() not in text.lower(), (item, text)
            else:
                add('fill', 'number', item, fact, {'text': {'vi': vi, 'en': en}, 'answer': more[0], 'accept_text': more})
    return out, every, [r for n, r in enumerate(asked) if n not in used]


def write(out, every, by=TAG):
    """the questions into the packs' files (with --list: printed as text instead)"""
    total = {}
    for m, new in out.items():
        path = os.path.join(ROOT, 'content', m, 'questions.json'); Q = json.load(open(path, encoding='utf-8')); Q['questions'] = [q for q in Q['questions'] if q.get('by') != by] + new
        for q in new:
            total[q['kind']] = total.get(q['kind'], 0) + 1
            if '--list' in sys.argv:
                t = q.get('prompt') or q['text']; print(f"{q['id']}\n   {t['vi']}\n   {t['en']}")
                for k in q.get('options', []):
                    n = q.get('option_names', {}).get(k) or every[k]; print(f"      {'*' if k == q['answer'] else '-'} {n['vi']} | {n['en']}")
        if '--list' not in sys.argv:
            json.dump(Q, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(m, len(new), 'questions')
    print('together', total)


def main():
    out, every, left = build(); assert not left, left; write(out, every)


if __name__ == '__main__':
    main()

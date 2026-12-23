"""Right upper-limb ligaments and joint capsules (thread "Add ligaments to the whole body", 2026-12-18).

Names. Vietnamese: the Võ Trường Toản lecture first (its readable part has no upper-limb joints), then the
"Đại cương hệ vận động" course text (D: shoulder, elbow, distal radio-ulnar and wrist ligaments), Tâm Anh
"Khớp ức đòn" (sternoclavicular joint), Vinmec "Giải phẫu và dấu hiệu trật khớp cùng đòn" and "Vai trò của dây chằng
cùng quạ", and the app's own checked names. A capsule's name = "bao khớp" + the app's checked joint name. Names no
Vietnamese source gives (the small wrist and hand ligaments) are built the same way from the checked bone and joint
names and are marked draft (vi_draft). English: Terminologia Anatomica 1998; Latin: TA98 (tools/latin_names).

Facts: each has two independent sources that agree (TeachMeAnatomy joint pages, Wikipedia, Kenhub, Elsevier
Complete Anatomy, Dartmouth "Human anatomy" hand chapter, the Vietnamese sources above). Facts the upper limb already
holds as cross-checked (its relation rows) are reused by id, not repeated.

Part keys = tools/muscles/regions/upper_limb_ligament.py. Bones in BONES = the textbook bones each one holds (the
landmark tool paints where the model lies on them).
"""
from common import S, wp

MID, BONES_REGION = 'upper_limb_ligaments', 'upper_limb'
MORE_BONE_REGIONS = ['thorax']
TIPS_SEARCHED = ['rp-spinoglenoid-notch', 'tma-sternoclavicular-joint', 'tma-acromioclavicular-joint', 'tma-shoulder-joint', 'kh-shoulder-joint', 'tma-elbow-joint', 'tma-wrist-joint', 'kh-wrist-joint', 'kh-intercarpal-joints', 'kh-cmc-joints', 'tma-mcp-joint', 'tma-pip-joint']
TITLE = ('Dây chằng chi trên', 'Ligaments of the upper limb')

# Parts tree: upper-limb region node -> [(group card id or None, vi, en, [keys])]
TREE = {
    'shoulder': [
        ('joint.sternoclavicular', None, None, ['sternoclavicular_capsule', 'sternoclavicular_disc', 'anterior_sternoclavicular',
                                                'posterior_sternoclavicular', 'interclavicular', 'costoclavicular']),
        ('joint.acromioclavicular', None, None, ['acromioclavicular_capsule', 'acromioclavicular_disc', 'acromioclavicular', 'conoid', 'trapezoid']),
        ('joint.glenohumeral', None, None, ['shoulder_capsule', 'glenoid_labrum', 'coracohumeral', 'glenohumeral', 'transverse_humeral', 'coracoacromial']),
        (None, None, None, ['superior_transverse_scapular', 'inferior_transverse_scapular']),
    ],
    'forearm': [
        ('joint.elbow', None, None, ['elbow_capsule', 'ulnar_collateral_elbow', 'radial_collateral_elbow', 'annular_radius', 'quadrate']),
        (None, None, None, ['interosseous_membrane_forearm', 'oblique_cord']),
        ('joint.distal_radioulnar', None, None, ['distal_radioulnar_disc', 'dorsal_radioulnar', 'palmar_radioulnar']),
    ],
    'wrist': [
        ('joint.radiocarpal', None, None, ['wrist_capsule', 'radial_collateral_wrist', 'ulnar_collateral_wrist', 'dorsal_radiocarpal',
                                           'palmar_radiocarpal', 'palmar_ulnocarpal']),
        ('lg_intercarpal', 'các khớp gian cổ tay', 'intercarpal joints', ['dorsal_intercarpal', 'palmar_intercarpal', 'interosseous_intercarpal',
                                                                          'pisohamate', 'pisometacarpal']),
    ],
    'hand': [
        ('joint.carpometacarpal', None, None, ['dorsal_carpometacarpal', 'palmar_carpometacarpal']),
        ('lg_intermetacarpal', 'các khớp gian đốt bàn tay', 'intermetacarpal joints', ['dorsal_metacarpal', 'palmar_metacarpal', 'interosseous_metacarpal']),
        ('joint.metacarpophalangeal', None, None, ['metacarpophalangeal_capsules', 'collateral_metacarpophalangeal', 'deep_transverse_metacarpal']),
        ('joint.interphalangeal_hand', None, None, ['proximal_interphalangeal_capsules', 'distal_interphalangeal_capsules',
                                                    'collateral_interphalangeal_hand', 'palmar_interphalangeal']),
    ],
}
GROUP_SRC = {'lg_intercarpal': ['wp-wrist', 'vn-long-chau-co-tay'], 'lg_intermetacarpal': ['wp-wrist', 'els-dorsal-metacarpal']}

MC = ['metacarpal_2', 'metacarpal_3', 'metacarpal_4', 'metacarpal_5']
CARP = ['scaphoid', 'lunate', 'triquetrum', 'pisiform', 'trapezium', 'trapezoid', 'capitate', 'hamate']
PP = [f'proximal_phalanx_hand_{i}' for i in range(1, 6)]
MP = [f'middle_phalanx_hand_{i}' for i in range(2, 6)]
DP = [f'distal_phalanx_hand_{i}' for i in range(1, 6)]

# key: dict(vi, en, la (TA98, lower case as TA writes it), alt (còn gọi), draft, src (VI name sources),
#           bones (the bones it holds), A / F = (en, vi, [sources], [relation targets]) attachment / function fact,
#           A_ids = existing cross-checked fact ids that already say where it attaches (then no new A))
L = {
    # ---------------- sternoclavicular joint
    'sternoclavicular_capsule': dict(
        vi='bao khớp ức đòn', en='articular capsule of the sternoclavicular joint', la='capsula articularis', src=['vn-tam-anh-khop-uc-don'],
        bones=['clavicle', 'manubrium', 'cartilage.costal_1'],
        A=('The capsule of the sternoclavicular joint surrounds the joint and attaches around the edges of the joint surfaces of the clavicle and the manubrium.',
           'Bao khớp ức đòn bọc quanh khớp, bám quanh bờ các mặt khớp của xương đòn và cán ức.', ['tma-sternoclavicular-joint', 'vn-tam-anh-khop-uc-don'],
           ['clavicle.sternal_articular_surface', 'manubrium.clavicular_notch']),
        F=('The capsule is thick and strong, and it is thicker in front and behind than above and below.',
           'Bao khớp dày và chắc, ở trước và sau dày hơn ở trên và dưới.', ['tma-sternoclavicular-joint', 'vn-tam-anh-khop-uc-don'])),
    'sternoclavicular_disc': dict(
        vi='đĩa khớp ức đòn', en='articular disc of the sternoclavicular joint', la='discus articularis', alt=['đĩa sụn khớp ức đòn'], src=['vn-tam-anh-khop-uc-don'],
        bones=['clavicle', 'manubrium', 'cartilage.costal_1'],
        A=('The articular disc lies between the clavicle and the manubrium and divides the sternoclavicular joint into two compartments.',
           'Đĩa khớp nằm giữa xương đòn và cán ức, chia khớp ức đòn thành hai ổ khớp.', ['tma-sternoclavicular-joint', 'vn-tam-anh-khop-uc-don'],
           ['clavicle.sternal_end', 'manubrium.clavicular_notch']),
        F=('The disc lets the clavicle and the manubrium slide over each other and helps absorb forces passed from the clavicle to the sternum.',
           'Đĩa khớp giúp xương đòn và cán ức trượt lên nhau và góp phần hấp thụ lực truyền từ xương đòn xuống xương ức.', ['tma-sternoclavicular-joint', 'wp-sternoclavicular-joint'])),
    'anterior_sternoclavicular': dict(
        vi='dây chằng ức đòn trước', en='anterior sternoclavicular ligament', la='lig. sternoclaviculare anterius', src=['vn-tam-anh-khop-uc-don'],
        bones=['clavicle', 'manubrium'],
        A=('The anterior sternoclavicular ligament covers the front of the joint, running from the sternal end of the clavicle down and inwards to the manubrium.',
           'Dây chằng ức đòn trước phủ mặt trước khớp, chạy từ đầu ức xương đòn xuống dưới và vào trong tới cán ức.', ['vn-tam-anh-khop-uc-don', 'wp-sternoclavicular-joint'],
           ['clavicle.sternal_end', 'manubrium']),
        F=('It strengthens the front of the sternoclavicular joint capsule.', 'Dây chằng tăng cường mặt trước bao khớp ức đòn.',
           ['tma-sternoclavicular-joint', 'wp-sternoclavicular-joint'])),
    'posterior_sternoclavicular': dict(
        vi='dây chằng ức đòn sau', en='posterior sternoclavicular ligament', la='lig. sternoclaviculare posterius', src=['vn-tam-anh-khop-uc-don'],
        bones=['clavicle', 'manubrium'],
        A=('The posterior sternoclavicular ligament covers the back of the joint, between the sternal end of the clavicle and the manubrium.',
           'Dây chằng ức đòn sau phủ mặt sau khớp, giữa đầu ức xương đòn và cán ức.', ['vn-tam-anh-khop-uc-don', 'wp-sternoclavicular-joint'],
           ['clavicle.sternal_end', 'manubrium']),
        F=('It strengthens the back of the sternoclavicular joint capsule.', 'Dây chằng tăng cường mặt sau bao khớp ức đòn.',
           ['tma-sternoclavicular-joint', 'wp-sternoclavicular-joint'])),
    'interclavicular': dict(
        vi='dây chằng gian đòn', en='interclavicular ligament', la='lig. interclaviculare', src=['vn-tam-anh-khop-uc-don'],
        bones=['clavicle', 'manubrium'],
        A=('The interclavicular ligament joins the sternal ends of the two clavicles, passing across the top of the manubrium.',
           'Dây chằng gian đòn nối đầu ức của hai xương đòn, chạy ngang qua bờ trên cán ức.', ['tma-sternoclavicular-joint', 'wp-interclavicular-ligament', 'vn-tam-anh-khop-uc-don'],
           ['clavicle.sternal_end', 'manubrium.jugular_notch']),
        F=('It strengthens the top of the sternoclavicular joint capsule.', 'Dây chằng tăng cường phía trên bao khớp ức đòn.',
           ['tma-sternoclavicular-joint', 'wp-interclavicular-ligament'])),
    'costoclavicular': dict(
        known=True, bones=['clavicle', 'rib_1', 'cartilage.costal_1'],
        A=('The costoclavicular ligament joins the first rib and its costal cartilage to the underside of the clavicle near its sternal end.',
           'Dây chằng sườn đòn nối xương sườn I và sụn sườn I với mặt dưới xương đòn, gần đầu ức.', ['tma-sternoclavicular-joint', 'vn-tam-anh-khop-uc-don'],
           ['clavicle.costal_tuberosity', 'rib_1']),
        F=('The costoclavicular ligament is the main stabiliser of the sternoclavicular joint; it limits lifting of the shoulder girdle.',
           'Dây chằng sườn đòn là cấu trúc giữ vững chính của khớp ức đòn; nó hạn chế động tác nâng đai vai.', ['tma-sternoclavicular-joint', 'wp-costoclavicular-ligament'])),
    # ---------------- acromioclavicular joint (+ coracoclavicular)
    'acromioclavicular_capsule': dict(
        vi='bao khớp cùng vai đòn', en='articular capsule of the acromioclavicular joint', la='capsula articularis', src=['vn-vinmec-khop-cung-don'],
        bones=['clavicle', 'scapula'],
        A=('The capsule of the acromioclavicular joint encloses the joint surfaces of the acromion and the outer end of the clavicle.',
           'Bao khớp cùng vai đòn bọc các mặt khớp của mỏm cùng vai và đầu ngoài xương đòn.', ['tma-acromioclavicular-joint', 'vn-vinmec-khop-cung-don'],
           ['clavicle.acromial_facet', 'scapula.clavicular_facet']),
        F=('The capsule is thin; the acromioclavicular ligament strengthens it from above.', 'Bao khớp mỏng; dây chằng cùng đòn tăng cường cho nó ở phía trên.',
           ['tma-acromioclavicular-joint', 'vn-vinmec-khop-cung-don'])),
    'acromioclavicular_disc': dict(
        vi='đĩa khớp cùng vai đòn', en='articular disc of the acromioclavicular joint', la='discus articularis', draft=True,
        bones=['clavicle', 'scapula'],
        A=('A wedge of fibrocartilage hangs from the upper part of the acromioclavicular capsule, between the acromion and the clavicle.',
           'Một nêm sụn sợi treo từ phần trên bao khớp cùng vai đòn, nằm giữa mỏm cùng vai và xương đòn.', ['tma-acromioclavicular-joint', 'wp-acromioclavicular-joint'],
           ['clavicle.acromial_facet', 'scapula.clavicular_facet']),
        F=('The disc partly divides the acromioclavicular joint cavity.', 'Đĩa khớp chia không hoàn toàn ổ khớp cùng vai đòn.',
           ['tma-acromioclavicular-joint', 'wp-acromioclavicular-joint'])),
    'acromioclavicular': dict(
        vi='dây chằng cùng đòn', en='acromioclavicular ligament', la='lig. acromioclaviculare', alt=['dây chằng cùng vai đòn'], src=['vn-vinmec-khop-cung-don'],
        bones=['clavicle', 'scapula'],
        A=('The acromioclavicular ligament runs horizontally from the acromion to the outer end of the clavicle, over the top of the joint.',
           'Dây chằng cùng đòn chạy ngang từ mỏm cùng vai tới đầu ngoài xương đòn, phủ phía trên khớp.', ['tma-acromioclavicular-joint', 'wp-acromioclavicular-ligament'],
           ['scapula.acromion', 'clavicle.acromial_end']),
        F=('It strengthens the top of the capsule; its upper part is the main stabiliser of the acromioclavicular joint against front-to-back movement.',
           'Dây chằng tăng cường phía trên bao khớp; phần trên của nó giữ vững chính khớp cùng vai đòn theo chiều trước sau.', ['tma-acromioclavicular-joint', 'vn-vinmec-khop-cung-don'])),
    'conoid': dict(
        known=True, bones=['clavicle', 'scapula'],
        A=('The conoid ligament runs vertically from the coracoid process of the scapula up to the conoid tubercle of the clavicle.',
           'Dây chằng nón chạy thẳng đứng từ mỏm quạ xương vai lên củ nón xương đòn.', ['tma-acromioclavicular-joint', 'wp-conoid-ligament', 'vn-vinmec-khop-cung-don'],
           ['scapula.coracoid_process', 'clavicle.conoid_tubercle']),
        F=('With the trapezoid ligament it forms the coracoclavicular ligament, which holds the clavicle to the scapula and helps carry the weight of the upper limb.',
           'Cùng dây chằng thang, dây chằng nón tạo nên dây chằng quạ đòn, giữ xương đòn với xương vai và góp phần đỡ sức nặng chi trên.',
           ['tma-acromioclavicular-joint', 'wp-coracoclavicular-ligament'])),
    'trapezoid': dict(
        known=True, bones=['clavicle', 'scapula'],
        A=('The trapezoid ligament runs from the upper surface of the coracoid process to the trapezoid line on the underside of the clavicle.',
           'Dây chằng thang chạy từ mặt trên mỏm quạ tới đường thang ở mặt dưới xương đòn.', ['tma-acromioclavicular-joint', 'wp-trapezoid-ligament', 'vn-vinmec-khop-cung-don'],
           ['scapula.coracoid_process', 'clavicle.trapezoid_line']),
        F=('With the conoid ligament it forms the coracoclavicular ligament; if that ligament tears, the shoulder drops.',
           'Cùng dây chằng nón, dây chằng thang tạo nên dây chằng quạ đòn; khi dây chằng này đứt, vai sẽ sa xuống.',
           ['tma-acromioclavicular-joint', 'wp-coracoclavicular-ligament'])),
    # ---------------- shoulder joint
    'shoulder_capsule': dict(
        vi='bao khớp vai', en='articular capsule of the shoulder joint', la='capsula articularis', src=['vn-dai-cuong-he-van-dong'],
        bones=['scapula', 'humerus'],
        A=('The capsule of the shoulder joint attaches around the glenoid cavity of the scapula above and to the anatomical neck of the humerus below.',
           'Bao khớp vai ở trên bám quanh ổ chảo xương vai, ở dưới bám vào cổ giải phẫu xương cánh tay.', ['vn-dai-cuong-he-van-dong', 'kh-shoulder-joint'],
           ['scapula.glenoid_cavity', 'humerus.anatomical_neck']),
        F=('The capsule is lax, which lets the shoulder move widely (most of all in abduction) but makes it less stable.',
           'Bao khớp lỏng lẻo, giúp khớp vai cử động rộng (nhất là dạng) nhưng kém vững.', ['tma-shoulder-joint', 'wp-shoulder-joint'])),
    'glenoid_labrum': dict(
        known=True, bones=['scapula'],
        A=('The glenoid labrum is attached all around the rim of the glenoid cavity of the scapula.',
           'Sụn viền ổ chảo bám quanh vành ổ chảo xương vai.', ['wp-glenoid-labrum', 'tma-shoulder-joint', 'kh-glenohumeral-joint'], ['scapula.glenoid_cavity']),
        F=('The glenoid labrum is a rim of fibrocartilage around the glenoid cavity that deepens the socket.',
           'Sụn viền ổ chảo là vành sụn sợi quanh ổ chảo, làm ổ chảo sâu thêm.', ['tma-shoulder-joint', 'wp-glenoid-labrum', 'vn-dai-cuong-he-van-dong'])),
    'coracohumeral': dict(
        vi='dây chằng quạ cánh tay', en='coracohumeral ligament', la='lig. coracohumerale', src=['vn-dai-cuong-he-van-dong'],
        bones=['scapula', 'humerus'],
        A=('The coracohumeral ligament runs from the base of the coracoid process to the tubercles of the humerus.',
           'Dây chằng quạ cánh tay chạy từ nền mỏm quạ tới các củ xương cánh tay.', ['tma-shoulder-joint', 'kh-shoulder-joint', 'wp-coracohumeral-ligament'],
           ['scapula.coracoid_process', 'humerus.greater_tubercle']),
        F=('It supports the top of the shoulder joint capsule.', 'Dây chằng đỡ phần trên bao khớp vai.', ['tma-shoulder-joint', 'wp-coracohumeral-ligament'])),
    'glenohumeral': dict(
        vi='dây chằng ổ chảo cánh tay', en='glenohumeral ligaments', la='ligg. glenohumeralia', src=['vn-dai-cuong-he-van-dong', 'tyh-trat-khop-vai'],
        bones=['scapula', 'humerus'],
        A=('The glenohumeral ligaments (superior, middle and inferior) run from the edge of the glenoid cavity to the humerus, on the front of the capsule.',
           'Dây chằng ổ chảo cánh tay (gồm ba dây trên, giữa, dưới) chạy từ bờ ổ chảo tới xương cánh tay, ở mặt trước bao khớp.',
           ['tma-shoulder-joint', 'vn-dai-cuong-he-van-dong'], ['scapula.glenoid_cavity', 'humerus.anatomical_neck']),
        F=('They reinforce the front of the shoulder joint capsule.', 'Chúng tăng cường mặt trước bao khớp vai.', ['tma-shoulder-joint', 'kh-shoulder-joint'])),
    'transverse_humeral': dict(
        vi='dây chằng ngang cánh tay', en='transverse humeral ligament', la='lig. transversum humeri', draft=True,
        bones=['humerus'],
        A=('The transverse humeral ligament stretches across between the greater and lesser tubercles of the humerus.',
           'Dây chằng ngang cánh tay căng ngang giữa củ lớn và củ bé xương cánh tay.', ['tma-shoulder-joint', 'kh-shoulder-joint', 'wp-transverse-humeral-ligament'],
           ['humerus.greater_tubercle', 'humerus.lesser_tubercle']),
        F=('It holds the tendon of the long head of biceps in the intertubercular sulcus.', 'Dây chằng giữ gân đầu dài cơ nhị đầu cánh tay nằm trong rãnh gian củ.',
           ['kh-shoulder-joint', 'wp-transverse-humeral-ligament'])),
    'coracoacromial': dict(
        vi='dây chằng cùng quạ', en='coraco-acromial ligament', la='lig. coracoacromiale', src=['vn-dai-cuong-he-van-dong', 'vn-vinmec-day-chang-cung-qua'],
        bones=['scapula'],
        A=('The coraco-acromial ligament stretches between the coracoid process and the acromion of the scapula.',
           'Dây chằng cùng quạ căng giữa mỏm quạ và mỏm cùng vai.', ['tma-shoulder-joint', 'wp-coracoacromial-ligament'],
           ['scapula.coracoid_process', 'scapula.acromion']),
        F=('With the acromion and the coracoid process it forms an arch over the shoulder joint (the coraco-acromial arch).',
           'Cùng mỏm cùng vai và mỏm quạ, dây chằng tạo nên một vòm phía trên khớp vai (vòm cùng quạ).', ['tma-shoulder-joint', 'wp-coracoacromial-ligament'])),
    'superior_transverse_scapular': dict(
        known=True, bones=['scapula'],
        A=('The superior transverse scapular ligament bridges the suprascapular notch on the upper border of the scapula.',
           'Dây chằng ngang vai trên bắc ngang qua khuyết vai ở bờ trên xương vai.', ['wp-superior-transverse-scapular-ligament', 'wp-scapula', 'kh-scapula'],
           ['scapula.suprascapular_notch']),
        F=('It turns the suprascapular notch into a foramen; the suprascapular nerve passes below it and the suprascapular artery above it.',
           'Dây chằng biến khuyết vai thành một lỗ; thần kinh trên vai đi dưới dây chằng, động mạch trên vai đi trên.', ['wp-superior-transverse-scapular-ligament', 'kh-suprascapular-nerve'])),
    'inferior_transverse_scapular': dict(
        vi='dây chằng ngang vai dưới', en='inferior transverse scapular ligament', la='lig. transversum scapulae inferius', draft=True,
        bones=['scapula'],
        A=('The inferior transverse scapular ligament runs from the lateral border of the spine of the scapula to the back of the margin of the glenoid cavity, across the spinoglenoid notch.',
           'Dây chằng ngang vai dưới đi từ bờ ngoài gai vai tới phần sau bờ ổ chảo, bắc ngang qua khuyết gai ổ chảo.', ['wp-inferior-transverse-ligament-of-scapula', 'rp-spinoglenoid-notch'],
           ['scapula.spine', 'scapula.glenoid_cavity', 'scapula.spinoglenoid_notch']),
        F=('With the scapula it forms an opening through which the suprascapular nerve and vessels pass into the infraspinous fossa.',
           'Cùng với xương vai, dây chằng tạo thành một lỗ cho thần kinh và mạch trên vai đi qua vào hố dưới gai.', ['wp-inferior-transverse-ligament-of-scapula', 'rp-spinoglenoid-notch'])),
    # ---------------- elbow
    'elbow_capsule': dict(
        vi='bao khớp khuỷu', en='articular capsule of the elbow joint', la='capsula articularis', src=['vn-dai-cuong-he-van-dong'],
        bones=['humerus', 'ulna', 'radius'],
        A=('One capsule encloses both parts of the elbow joint and the proximal radio-ulnar joint, between the lower end of the humerus and the upper ends of the ulna and radius.',
           'Một bao khớp chung bọc cả hai phần của khớp khuỷu và khớp quay trụ trên, giữa đầu dưới xương cánh tay và đầu trên xương trụ, xương quay.',
           ['tma-elbow-joint', 'tma-radioulnar-joints'], ['humerus.condyle', 'ulna.trochlear_notch', 'radius.neck']),
        F=('The capsule is thickened on its two sides to form the collateral ligaments, which keep the joint stable as it bends and straightens.',
           'Bao khớp dày lên ở hai bên tạo thành các dây chằng bên, giữ vững khớp khi gấp và duỗi.', ['tma-elbow-joint', 'wp-elbow'])),
    'ulnar_collateral_elbow': dict(
        known=True, bones=['humerus', 'ulna'],
        A=('The ulnar collateral ligament of the elbow runs from the medial epicondyle of the humerus to the coronoid process and the olecranon of the ulna.',
           'Dây chằng bên trụ khớp khuỷu đi từ mỏm trên lồi cầu trong xương cánh tay tới mỏm vẹt và mỏm khuỷu xương trụ.',
           ['tma-elbow-joint', 'kh-elbow-joint', 'wp-ulnar-collateral-ligament-of-elbow-joint'], ['humerus.medial_epicondyle', 'ulna.coronoid_process', 'ulna.olecranon']),
        F=('It steadies the inner side of the elbow and resists forces that bend the forearm outwards; it is often torn when the elbow dislocates.',
           'Dây chằng giữ vững phía trong khớp khuỷu, chống lại lực bẻ cẳng tay ra ngoài; dây chằng thường bị rách khi trật khớp khuỷu.',
           ['tma-elbow-joint', 'wp-ulnar-collateral-ligament-of-elbow-joint'])),
    'radial_collateral_elbow': dict(
        known=True, bones=['humerus'],  # its lower end is on the annular ligament, not on the radius
        A=('The radial collateral ligament of the elbow runs down from the lateral epicondyle of the humerus and blends with the annular ligament around the head of the radius.',
           'Dây chằng bên quay khớp khuỷu đi xuống từ mỏm trên lồi cầu ngoài xương cánh tay và hòa vào dây chằng vòng quanh chỏm xương quay.',
           ['tma-elbow-joint', 'kh-elbow-joint', 'wp-radial-collateral-ligament-of-elbow-joint'], ['humerus.lateral_epicondyle']),
        F=('It steadies the outer side of the elbow joint.', 'Dây chằng giữ vững phía ngoài khớp khuỷu.', ['tma-elbow-joint', 'wp-radial-collateral-ligament-of-elbow-joint'])),
    'annular_radius': dict(
        known=True, bones=['ulna'],  # both ends; the head of the radius turns inside it
        A=('The annular ligament is attached to the front and back edges of the radial notch of the ulna and forms a collar around the head of the radius.',
           'Dây chằng vòng bám vào bờ trước và bờ sau khuyết quay xương trụ, tạo thành một vòng ôm quanh chỏm xương quay.',
           ['tma-radioulnar-joints', 'wp-annular-ligament-of-radius'], ['ulna.radial_notch']),
        F=('It holds the head of the radius against the ulna while letting it turn in pronation and supination.',
           'Dây chằng giữ chỏm xương quay áp vào xương trụ nhưng vẫn cho nó xoay khi sấp và ngửa.', ['tma-radioulnar-joints', 'wp-annular-ligament-of-radius'])),
    'quadrate': dict(
        vi='dây chằng vuông', en='quadrate ligament', la='lig. quadratum', src=['vn-dai-cuong-he-van-dong'],
        bones=['ulna', 'radius'],
        A=('The quadrate ligament runs from the lower edge of the radial notch of the ulna to the neck of the radius.',
           'Dây chằng vuông chạy từ bờ dưới khuyết quay xương trụ tới cổ xương quay.', ['els-quadrate-ligament', 'wp-quadrate-ligament'],
           ['ulna.radial_notch', 'radius.neck']),
        F=('It helps hold the head of the radius to the ulna and limits too much pronation and supination.',
           'Dây chằng góp phần giữ chỏm xương quay với xương trụ và hạn chế sấp, ngửa quá mức.', ['els-quadrate-ligament', 'wp-quadrate-ligament'])),
    # ---------------- forearm
    'interosseous_membrane_forearm': dict(
        known=True, bones=['radius', 'ulna'],
        A=('The interosseous membrane stretches between the interosseous borders of the radius and the ulna.',
           'Màng gian cốt căng giữa bờ gian cốt của xương quay và bờ gian cốt của xương trụ.', ['wp-interosseous-membrane-of-forearm', 'kh-radius-ulna', 'dartmouth-bha-ch6'],
           ['radius.interosseous_border', 'ulna.interosseous_border']),
        F=('The interosseous membrane joins the radius and the ulna, steadies them in pronation and supination, passes forces between them and gives attachment to forearm muscles.',
           'Màng gian cốt nối xương quay với xương trụ, giữ vững hai xương khi sấp ngửa, truyền lực giữa chúng và là chỗ bám của các cơ cẳng tay.',
           ['tma-radioulnar-joints', 'wp-interosseous-membrane-of-forearm'])),
    'oblique_cord': dict(
        vi='thừng chéo', en='oblique cord', la='chorda obliqua', draft=True,
        bones=['ulna', 'radius'],
        A=('The oblique cord is a small band from the outer side of the tuberosity of the ulna to the radius just below the radial tuberosity.',
           'Thừng chéo là một dải nhỏ đi từ phía ngoài lồi củ xương trụ tới xương quay, ngay dưới lồi củ quay.', ['els-oblique-cord', 'wp-oblique-cord'],
           ['ulna.tuberosity', 'radius.radial_tuberosity']),
        F=('Its fibres run at a right angle to those of the interosseous membrane; it adds little to the stability of the forearm.',
           'Các thớ của thừng chéo chạy vuông góc với thớ màng gian cốt; nó ít góp phần giữ vững cẳng tay.', ['els-oblique-cord', 'wp-oblique-cord'])),
    # ---------------- distal radio-ulnar joint
    'distal_radioulnar_disc': dict(
        vi='dây chằng tam giác', en='articular disc of the distal radio-ulnar joint', la='discus articularis', src=['vn-dai-cuong-he-van-dong'],
        bones=['radius', 'ulna'],
        A=('The articular disc is a triangular sheet of fibrocartilage stretched from the base of the ulnar styloid process to the lower edge of the ulnar notch of the radius.',
           'Dây chằng tam giác là một tấm sụn sợi căng từ nền mỏm trâm trụ tới bờ dưới khuyết trụ xương quay.', ['vn-dai-cuong-he-van-dong', 'wp-triangular-fibrocartilage'],
           ['ulna.styloid_process', 'radius.ulnar_notch']),
        F=('It binds the lower ends of the radius and ulna together and keeps the ulna from meeting the carpal bones.',
           'Dây chằng giữ chặt đầu dưới xương quay và xương trụ với nhau và ngăn xương trụ tiếp khớp với các xương cổ tay.', ['tma-wrist-joint', 'tma-radioulnar-joints'])),
    'dorsal_radioulnar': dict(
        vi='dây chằng quay trụ sau', en='dorsal radio-ulnar ligament', la=None, src=['vn-dai-cuong-he-van-dong'],
        bones=['radius', 'ulna'],
        A=('The dorsal radio-ulnar ligament crosses the back of the distal radio-ulnar joint, from the edge of the ulnar notch of the radius to the head of the ulna.',
           'Dây chằng quay trụ sau bắt ngang mặt sau khớp quay trụ dưới, từ bờ khuyết trụ xương quay tới chỏm xương trụ.', ['wp-distal-radioulnar-articulation', 'tma-radioulnar-joints'],
           ['radius.ulnar_notch', 'ulna.head']),
        F=('It strengthens the back of the distal radio-ulnar joint.', 'Dây chằng tăng cường mặt sau khớp quay trụ dưới.', ['tma-radioulnar-joints', 'wp-distal-radioulnar-articulation'])),
    'palmar_radioulnar': dict(
        vi='dây chằng quay trụ trước', en='palmar radio-ulnar ligament', la=None, src=['vn-dai-cuong-he-van-dong'],
        bones=['radius', 'ulna'],
        A=('The palmar radio-ulnar ligament crosses the front of the distal radio-ulnar joint, from the edge of the ulnar notch of the radius to the head of the ulna.',
           'Dây chằng quay trụ trước bắt ngang mặt trước khớp quay trụ dưới, từ bờ khuyết trụ xương quay tới chỏm xương trụ.', ['wp-distal-radioulnar-articulation', 'tma-radioulnar-joints'],
           ['radius.ulnar_notch', 'ulna.head']),
        F=('It strengthens the front of the distal radio-ulnar joint.', 'Dây chằng tăng cường mặt trước khớp quay trụ dưới.', ['tma-radioulnar-joints', 'wp-distal-radioulnar-articulation'])),
    # ---------------- wrist (radiocarpal) joint
    'wrist_capsule': dict(
        vi='bao khớp quay cổ tay', en='articular capsule of the wrist joint', la='capsula articularis', src=['vn-dai-cuong-he-van-dong'],
        bones=['radius', 'ulna', 'scaphoid', 'lunate', 'triquetrum'],
        A=('The capsule of the wrist joint attaches to the radius, the ulna and the bones of the proximal carpal row, at the margins of their joint surfaces.',
           'Bao khớp quay cổ tay bám vào xương quay, xương trụ và các xương hàng trên khối xương cổ tay, quanh bờ mặt khớp.', ['tma-wrist-joint', 'kh-wrist-joint'],
           ['radius.carpal_articular_surface', 'ulna.styloid_process', 'scaphoid', 'lunate', 'triquetrum']),
        F=('The capsule is lined by synovial membrane and is strengthened by the palmar and dorsal radiocarpal and the two collateral ligaments.',
           'Bao khớp được lót bởi màng hoạt dịch và được tăng cường bởi các dây chằng quay cổ tay gan tay, mu tay và hai dây chằng bên.',
           ['tma-wrist-joint', 'wp-wrist'])),
    'radial_collateral_wrist': dict(
        vi='dây chằng bên cổ tay quay', en='radial collateral ligament of the wrist joint', la='lig. collaterale carpi radiale', src=['vn-dai-cuong-he-van-dong'],
        bones=['radius', 'scaphoid', 'trapezium'],
        A=('The radial collateral ligament of the wrist runs from the radial styloid process to the scaphoid.',
           'Dây chằng bên cổ tay quay chạy từ mỏm trâm quay tới xương thuyền.', ['els-radial-collateral-wrist', 'wp-radial-collateral-ligament-of-wrist-joint'],
           ['radius.styloid_process', 'scaphoid']),
        F=('It strengthens the outer side of the wrist joint capsule.', 'Dây chằng tăng cường phía ngoài bao khớp quay cổ tay.', ['els-radial-collateral-wrist', 'wp-wrist'])),
    'ulnar_collateral_wrist': dict(
        known=True, bones=['ulna', 'triquetrum', 'pisiform'],
        A=('The ulnar collateral ligament of the wrist runs from the ulnar styloid process to the triquetrum and the pisiform.',
           'Dây chằng bên trụ cổ tay đi từ mỏm trâm trụ tới xương tháp và xương đậu.', ['tma-wrist-joint', 'wp-ulnar-collateral-ligament-of-wrist-joint', 'wp-ulna'],
           ['ulna.styloid_process', 'triquetrum', 'pisiform']),
        F=('It strengthens the inner side of the wrist joint capsule.', 'Dây chằng tăng cường phía trong bao khớp quay cổ tay.', ['tma-wrist-joint', 'wp-wrist'])),
    'dorsal_radiocarpal': dict(
        vi='dây chằng quay cổ tay mu tay', en='dorsal radiocarpal ligament', la='lig. radiocarpale dorsale', src=['vn-dai-cuong-he-van-dong'],
        bones=['radius', 'scaphoid', 'lunate', 'triquetrum'],
        A=('The dorsal radiocarpal ligament runs from the back of the lower end of the radius, down and inwards, to the backs of the scaphoid, lunate and triquetrum.',
           'Dây chằng quay cổ tay mu tay chạy từ mặt sau đầu dưới xương quay, xuống dưới và vào trong, tới mặt mu xương thuyền, xương nguyệt và xương tháp.',
           ['wp-dorsal-radiocarpal-ligament', 'kh-wrist-joint'], ['radius.dorsal_tubercle', 'scaphoid', 'lunate', 'triquetrum']),
        F=('It strengthens the back of the wrist joint and limits full flexion of the wrist.', 'Dây chằng tăng cường mặt sau khớp cổ tay và hạn chế gấp cổ tay tối đa.',
           ['kh-wrist-joint', 'wp-wrist'])),
    'palmar_radiocarpal': dict(
        vi='dây chằng quay cổ tay gan tay', en='palmar radiocarpal ligament', la='lig. radiocarpale palmare', src=['vn-dai-cuong-he-van-dong'],
        bones=['radius', 'scaphoid', 'lunate', 'capitate'],
        A=('The palmar radiocarpal ligament runs from the front of the lower end of the radius to both rows of carpal bones.',
           'Dây chằng quay cổ tay gan tay chạy từ mặt trước đầu dưới xương quay tới cả hai hàng xương cổ tay.', ['tma-wrist-joint', 'kh-wrist-joint', 'wp-palmar-radiocarpal-ligament'],
           ['radius.styloid_process', 'scaphoid', 'lunate', 'capitate']),
        F=('It strengthens the front of the wrist joint and makes the hand follow the forearm in supination.',
           'Dây chằng tăng cường mặt trước khớp cổ tay và làm bàn tay đi theo cẳng tay khi ngửa.', ['tma-wrist-joint', 'wp-palmar-radiocarpal-ligament'])),
    'palmar_ulnocarpal': dict(
        vi='dây chằng trụ cổ tay gan tay', en='palmar ulnocarpal ligament', la='lig. ulnocarpale palmare', draft=True,
        bones=['ulna', 'lunate', 'triquetrum', 'capitate'],
        A=('The palmar ulnocarpal ligament fans out from the ulnar styloid process and the articular disc to the lunate, triquetrum and capitate.',
           'Dây chằng trụ cổ tay gan tay tỏa ra từ mỏm trâm trụ và đĩa khớp tới xương nguyệt, xương tháp và xương cả.', ['els-palmar-ulnocarpal', 'wp-palmar-ulnocarpal-ligament', 'kh-wrist-joint'],
           ['ulna.styloid_process', 'lunate', 'triquetrum', 'capitate']),
        F=('It strengthens the front of the wrist joint capsule on the ulnar side.', 'Dây chằng tăng cường mặt trước bao khớp cổ tay ở phía trụ.',
           ['els-palmar-ulnocarpal', 'kh-wrist-joint'])),
    # ---------------- intercarpal joints
    'dorsal_intercarpal': dict(
        vi='dây chằng gian cổ tay mu tay', en='dorsal intercarpal ligaments', la='ligg. intercarpalia dorsalia', draft=True,
        bones=['scaphoid', 'lunate', 'triquetrum', 'trapezoid', 'capitate'],
        A=('The dorsal intercarpal ligaments cross the back of the carpus, from the scaphoid and trapezoid across the lunate to the triquetrum.',
           'Dây chằng gian cổ tay mu tay bắt ngang mặt mu khối xương cổ tay, từ xương thuyền và xương thang qua xương nguyệt tới xương tháp.', ['els-dorsal-intercarpal', 'kh-intercarpal-joints'],
           ['scaphoid', 'trapezoid', 'lunate', 'triquetrum']),
        F=('They hold the carpal bones together on the back of the wrist and steady the proximal row at the midcarpal joint.',
           'Chúng giữ các xương cổ tay với nhau ở mặt mu và giữ vững hàng trên tại khớp giữa cổ tay.', ['els-dorsal-intercarpal', 'wp-wrist'])),
    'palmar_intercarpal': dict(
        vi='dây chằng gian cổ tay gan tay', en='palmar intercarpal ligaments', la='ligg. intercarpalia palmaria', draft=True,
        bones=['scaphoid', 'lunate', 'triquetrum', 'trapezium', 'trapezoid', 'capitate', 'hamate'],
        A=('The palmar intercarpal ligaments are short bands across the palm side of the carpal bones; many fan out from the capitate to the scaphoid, lunate and triquetrum (the radiate carpal ligament).',
           'Dây chằng gian cổ tay gan tay là những dải ngắn bắt ngang mặt gan tay các xương cổ tay; nhiều dải tỏa ra từ xương cả tới xương thuyền, xương nguyệt và xương tháp (dây chằng tia cổ tay).',
           ['els-palmar-intercarpal', 'kh-intercarpal-joints', 'wp-radiate-carpal-ligament'], ['capitate', 'scaphoid', 'lunate', 'triquetrum', 'hamate', 'trapezium', 'trapezoid']),
        F=('They hold the carpal bones together and steady them at the midcarpal joint.', 'Chúng giữ các xương cổ tay với nhau và giữ vững chúng tại khớp giữa cổ tay.',
           ['els-palmar-intercarpal', 'wp-wrist'])),
    'interosseous_intercarpal': dict(
        vi='dây chằng gian cổ tay gian cốt', en='interosseous intercarpal ligaments', la='ligg. intercarpalia interossea', draft=True,
        bones=['scaphoid', 'lunate', 'triquetrum', 'trapezium', 'trapezoid', 'capitate', 'hamate'],
        A=('The interosseous intercarpal ligaments join the facing sides of neighbouring carpal bones in each row, such as the scaphoid and lunate, and the capitate and hamate.',
           'Dây chằng gian cổ tay gian cốt nối các mặt kề nhau của những xương cổ tay cạnh nhau trong cùng một hàng, như xương thuyền với xương nguyệt, xương cả với xương móc.',
           ['kh-intercarpal-joints', 'vn-davis-applied-anatomy'], ['scaphoid', 'lunate', 'capitate', 'hamate']),
        F=('In the proximal row they separate the midcarpal joint space from the wrist joint space.', 'Ở hàng trên, chúng ngăn cách ổ khớp giữa cổ tay với ổ khớp quay cổ tay.',
           ['kh-intercarpal-joints', 'kh-wrist-joint'])),
    'pisohamate': dict(
        vi='dây chằng đậu móc', en='pisohamate ligament', la='lig. pisohamatum', draft=True,
        bones=['pisiform', 'hamate'],
        A=('The pisohamate ligament joins the pisiform to the hook of the hamate.', 'Dây chằng đậu móc nối xương đậu với móc xương móc.',
           ['wp-pisohamate-ligament', 'els-pisohamate', 'kh-intercarpal-joints'], ['pisiform', 'hamate.hook']),
        F=('With the pisometacarpal ligament it steadies the pisiform; both continue the pull of the flexor carpi ulnaris tendon.',
           'Cùng dây chằng đậu đốt bàn, dây chằng giữ vững xương đậu; cả hai nối tiếp lực kéo của gân cơ gấp cổ tay trụ.', ['els-pisohamate', 'wp-pisohamate-ligament'])),
    'pisometacarpal': dict(
        vi='dây chằng đậu đốt bàn', en='pisometacarpal ligament', la='lig. pisometacarpale', draft=True,
        bones=['pisiform', 'metacarpal_5'],
        A=('The pisometacarpal ligament joins the pisiform to the base of the fifth metacarpal.', 'Dây chằng đậu đốt bàn nối xương đậu với nền xương đốt bàn tay V.',
           ['wp-pisometacarpal-ligament', 'els-pisometacarpal', 'kh-intercarpal-joints'], ['pisiform', 'metacarpal_5.base']),
        F=('It steadies the pisiform and continues the pull of the flexor carpi ulnaris tendon to the fifth metacarpal.',
           'Dây chằng giữ vững xương đậu và nối tiếp lực kéo của gân cơ gấp cổ tay trụ tới xương đốt bàn tay V.', ['els-pisometacarpal', 'wp-pisometacarpal-ligament'])),
    # ---------------- carpometacarpal joints
    'dorsal_carpometacarpal': dict(
        vi='dây chằng cổ tay đốt bàn tay mu tay', en='dorsal carpometacarpal ligaments', la='ligg. carpometacarpalia dorsalia', draft=True,
        bones=['trapezium', 'trapezoid', 'capitate', 'hamate'] + MC,
        A=('The dorsal carpometacarpal ligaments run on the back of the hand from the distal row of carpal bones to the bases of the second to fifth metacarpals.',
           'Dây chằng cổ tay đốt bàn tay mu tay chạy ở mu tay từ hàng dưới các xương cổ tay tới nền các xương đốt bàn tay II đến V.', ['kh-cmc-joints', 'els-dorsal-carpometacarpal'],
           ['trapezium', 'trapezoid', 'capitate', 'hamate', 'metacarpal_2.base', 'metacarpal_3.base', 'metacarpal_4.base', 'metacarpal_5.base']),
        F=('They are the strongest ligaments of the carpometacarpal joints and allow only small gliding movements there.',
           'Đây là các dây chằng chắc nhất của khớp cổ tay – đốt bàn tay, chỉ cho phép trượt nhẹ tại khớp.', ['kh-cmc-joints', 'els-dorsal-carpometacarpal'])),
    'palmar_carpometacarpal': dict(
        vi='dây chằng cổ tay đốt bàn tay gan tay', en='palmar carpometacarpal ligaments', la='ligg. carpometacarpalia palmaria', draft=True,
        bones=['trapezium', 'trapezoid', 'capitate', 'hamate'] + MC,
        A=('The palmar carpometacarpal ligaments run on the palm side from the distal row of carpal bones to the bases of the second to fifth metacarpals.',
           'Dây chằng cổ tay đốt bàn tay gan tay chạy ở mặt gan tay từ hàng dưới các xương cổ tay tới nền các xương đốt bàn tay II đến V.', ['kh-cmc-joints', 'els-palmar-carpometacarpal'],
           ['trapezium', 'trapezoid', 'capitate', 'hamate', 'metacarpal_2.base', 'metacarpal_3.base', 'metacarpal_4.base', 'metacarpal_5.base']),
        F=('They steady the carpometacarpal joints and allow only small gliding movements there.', 'Chúng giữ vững khớp cổ tay – đốt bàn tay, chỉ cho phép trượt nhẹ tại khớp.',
           ['kh-cmc-joints', 'els-palmar-carpometacarpal'])),
    # ---------------- intermetacarpal joints
    'dorsal_metacarpal': dict(
        vi='dây chằng đốt bàn tay mu tay', en='dorsal metacarpal ligaments', la='ligg. metacarpalia dorsalia', draft=True,
        bones=MC,
        A=('The dorsal metacarpal ligaments join the backs of the bases of the second to fifth metacarpals.', 'Dây chằng đốt bàn tay mu tay nối mặt mu nền các xương đốt bàn tay II đến V.',
           ['els-dorsal-metacarpal', 'wp-wrist'], [m + '.base' for m in MC]),
        F=('With the palmar and interosseous metacarpal ligaments they steady the joints between the metacarpal bases.',
           'Cùng các dây chằng đốt bàn tay gan tay và gian cốt, chúng giữ vững các khớp giữa nền các xương đốt bàn tay.', ['els-dorsal-metacarpal', 'wp-wrist'])),
    'palmar_metacarpal': dict(
        vi='dây chằng đốt bàn tay gan tay', en='palmar metacarpal ligaments', la='ligg. metacarpalia palmaria', draft=True,
        bones=MC,
        A=('The palmar metacarpal ligaments join the palm sides of the bases of the second to fifth metacarpals.', 'Dây chằng đốt bàn tay gan tay nối mặt gan tay nền các xương đốt bàn tay II đến V.',
           ['els-palmar-metacarpal', 'wp-wrist'], [m + '.base' for m in MC]),
        F=('With the dorsal and interosseous metacarpal ligaments they steady the joints between the metacarpal bases.',
           'Cùng các dây chằng đốt bàn tay mu tay và gian cốt, chúng giữ vững các khớp giữa nền các xương đốt bàn tay.', ['els-palmar-metacarpal', 'wp-wrist'])),
    'interosseous_metacarpal': dict(
        vi='dây chằng đốt bàn tay gian cốt', en='interosseous metacarpal ligaments', la='ligg. metacarpalia interossea', draft=True,
        bones=MC,
        A=('The interosseous metacarpal ligaments are short, strong fibres joining the facing sides of the bases of the second to fifth metacarpals.',
           'Dây chằng đốt bàn tay gian cốt là những thớ ngắn, chắc nối các mặt kề nhau của nền các xương đốt bàn tay II đến V.', ['els-interosseous-metacarpal', 'wp-wrist'],
           [m + '.base' for m in MC]),
        F=('With the dorsal and palmar metacarpal ligaments they steady the joints between the metacarpal bases.',
           'Cùng các dây chằng đốt bàn tay mu tay và gan tay, chúng giữ vững các khớp giữa nền các xương đốt bàn tay.', ['els-interosseous-metacarpal', 'wp-wrist'])),
    # ---------------- metacarpophalangeal joints
    'metacarpophalangeal_capsules': dict(
        vi='bao khớp đốt bàn – đốt ngón tay', en='articular capsules of the metacarpophalangeal joints', la='capsula articularis',
        bones=['metacarpal_1', 'metacarpal_2', 'metacarpal_3', 'metacarpal_4', 'metacarpal_5'] + PP,
        A=('Each metacarpophalangeal joint has a loose fibrous capsule attached close to the edges of the metacarpal head and the base of the proximal phalanx.',
           'Mỗi khớp đốt bàn – đốt ngón tay có một bao xơ lỏng, bám sát bờ chỏm xương đốt bàn và nền đốt ngón gần.', ['tma-mcp-joint', 'els-mcp-capsules'],
           ['metacarpal_2.head', 'proximal_phalanx_hand_2.base']),
        F=('The capsule is strengthened at the sides by the collateral ligaments and in front by the palmar ligament.',
           'Bao khớp được tăng cường ở hai bên bởi các dây chằng bên và ở phía trước bởi dây chằng gan tay.', ['tma-mcp-joint', 'dartmouth-bha-hand'])),
    'collateral_metacarpophalangeal': dict(
        vi='dây chằng bên khớp đốt bàn – đốt ngón tay', en='collateral ligaments of the metacarpophalangeal joints', la='ligg. collateralia',
        bones=['metacarpal_1', 'metacarpal_2', 'metacarpal_3', 'metacarpal_4', 'metacarpal_5'] + PP,
        A=('A collateral ligament lies on each side of every metacarpophalangeal joint, from the metacarpal head to the base of the proximal phalanx.',
           'Mỗi bên khớp đốt bàn – đốt ngón tay có một dây chằng bên, đi từ chỏm xương đốt bàn tới nền đốt ngón gần.', ['dartmouth-bha-hand', 'wp-metacarpophalangeal-joint'],
           ['metacarpal_2.head', 'proximal_phalanx_hand_2.base']),
        F=('They are the main stabilisers of the metacarpophalangeal joints and limit sideways movement.',
           'Đây là cấu trúc giữ vững chính của khớp đốt bàn – đốt ngón tay, hạn chế cử động sang bên.', ['tma-mcp-joint', 'wp-metacarpophalangeal-joint'])),
    'deep_transverse_metacarpal': dict(
        vi='dây chằng ngang sâu đốt bàn tay', en='deep transverse metacarpal ligament', la='lig. metacarpale transversum profundum', draft=True,
        bones=MC,
        A=('The deep transverse metacarpal ligament joins the palmar ligaments of the second to fifth metacarpophalangeal joints, across the heads of the four inner metacarpals.',
           'Dây chằng ngang sâu đốt bàn tay nối các dây chằng gan tay của khớp đốt bàn – đốt ngón tay II đến V, bắt ngang qua chỏm bốn xương đốt bàn tay phía trong.',
           ['tma-mcp-joint', 'dartmouth-bha-hand', 'wp-deep-transverse-metacarpal-ligament'], [m + '.head' for m in MC]),
        F=('It holds the four inner metacarpals together and steadies the metacarpophalangeal joints when gripping.',
           'Dây chằng giữ bốn xương đốt bàn tay phía trong với nhau và giữ vững khớp đốt bàn – đốt ngón tay khi cầm nắm.', ['tma-mcp-joint', 'dartmouth-bha-hand'])),
    # ---------------- interphalangeal joints
    'proximal_interphalangeal_capsules': dict(
        vi='bao khớp gian đốt ngón tay gần', en='articular capsules of the proximal interphalangeal joints of the hand', la='capsula articularis',
        bones=PP + MP,
        A=('Each proximal interphalangeal joint is surrounded by a small fibrous capsule between the head of the proximal phalanx and the base of the middle phalanx.',
           'Mỗi khớp gian đốt ngón tay gần được bọc bởi một bao xơ nhỏ giữa chỏm đốt ngón gần và nền đốt ngón giữa.', ['tma-pip-joint', 'els-ip-capsules'],
           ['proximal_phalanx_hand_2.head', 'middle_phalanx_hand_2.base']),
        F=('The capsule is lined by synovial membrane and strengthened by the collateral ligaments and the palmar plate.',
           'Bao khớp được lót bởi màng hoạt dịch và được tăng cường bởi các dây chằng bên và dây chằng gan tay.', ['tma-pip-joint', 'els-ip-capsules'])),
    'distal_interphalangeal_capsules': dict(
        vi='bao khớp gian đốt ngón tay xa', en='articular capsules of the distal interphalangeal joints of the hand', la='capsula articularis',
        bones=MP + DP + ['proximal_phalanx_hand_1'],
        A=('Each distal interphalangeal joint is enclosed by a capsule between the head of the middle phalanx (in the thumb, the proximal phalanx) and the base of the distal phalanx.',
           'Mỗi khớp gian đốt ngón tay xa được bọc bởi một bao khớp giữa chỏm đốt ngón giữa (ở ngón cái là đốt ngón gần) và nền đốt ngón xa.', ['els-ip-capsules', 'wp-interphalangeal-joints-of-the-hand'],
           ['middle_phalanx_hand_2.head', 'distal_phalanx_hand_2.base']),
        F=('The capsule has an outer fibrous and an inner synovial layer and is strengthened by the palmar and collateral ligaments.',
           'Bao khớp gồm lớp xơ ở ngoài và màng hoạt dịch ở trong, được tăng cường bởi dây chằng gan tay và các dây chằng bên.', ['els-ip-capsules', 'dartmouth-bha-hand'])),
    'collateral_interphalangeal_hand': dict(
        vi='dây chằng bên khớp gian đốt ngón tay', en='collateral ligaments of the interphalangeal joints of the hand', la='ligg. collateralia',
        bones=PP + MP + DP,
        A=('A collateral ligament lies on each side of every interphalangeal joint, from the head of one phalanx to the base of the next.',
           'Mỗi bên khớp gian đốt ngón tay có một dây chằng bên, đi từ chỏm đốt ngón trên tới nền đốt ngón dưới.', ['tma-pip-joint', 'dartmouth-bha-hand'],
           ['proximal_phalanx_hand_2.head', 'middle_phalanx_hand_2.base']),
        F=('They prevent the fingers from bending sideways at the interphalangeal joints.', 'Chúng ngăn ngón tay gập sang bên tại các khớp gian đốt.',
           ['tma-pip-joint', 'wp-interphalangeal-joints-of-the-hand'])),
    'palmar_interphalangeal': dict(
        vi='dây chằng gan tay khớp gian đốt ngón tay', en='palmar ligaments of the interphalangeal joints of the hand', la='ligg. palmaria', draft=True,
        bones=PP + MP + DP,
        A=('The palmar ligament (palmar plate) lies on the front of each interphalangeal joint and is fixed to the base of the more distal phalanx.',
           'Dây chằng gan tay (tấm gan tay) nằm ở mặt trước mỗi khớp gian đốt và bám vào nền đốt ngón ở dưới.', ['tma-pip-joint', 'wp-palmar-plate'],
           ['middle_phalanx_hand_2.base', 'distal_phalanx_hand_2.base']),
        F=('It limits overextension of the interphalangeal joints.', 'Dây chằng hạn chế duỗi quá mức các khớp gian đốt.', ['tma-pip-joint', 'wp-palmar-plate'])),
}

SOURCES = [
    S('tma-sternoclavicular-joint', 'The sternoclavicular joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/upper-limb/joints/sternoclavicular/'),
    S('tma-acromioclavicular-joint', 'The acromioclavicular joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/upper-limb/joints/acromioclavicular/'),
    S('tma-shoulder-joint', 'The shoulder joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/upper-limb/joints/shoulder/'),
    S('tma-elbow-joint', 'The elbow joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/upper-limb/joints/elbow-joint/'),
    S('tma-radioulnar-joints', 'The radioulnar joints (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/upper-limb/joints/radioulnar-joints/'),
    S('tma-wrist-joint', 'The wrist joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/upper-limb/joints/wrist-joint/'),
    S('tma-mcp-joint', 'The metacarpophalangeal joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/upper-limb/joints/metacarpophalangeal/'),
    S('tma-pip-joint', 'The proximal interphalangeal joint (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/upper-limb/joints/proximal-interphalangeal/'),
    S('kh-shoulder-joint', 'Shoulder joint (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/the-shoulder-joint'),
    S('kh-wrist-joint', 'Wrist joint (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/the-wrist-joint'),
    S('kh-intercarpal-joints', 'Intercarpal joints (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/intercarpal-joints'),
    S('kh-cmc-joints', 'Carpometacarpal (CMC) joints (Kenhub)', 'kenhub', 'https://kenhub.com/en/library/anatomy/carpometacarpal-cmc-joints'),
    S('kh-suprascapular-nerve', 'Suprascapular nerve (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/suprascapular-nerve'),
    S('dartmouth-bha-hand', 'Human anatomy, chapter 10: The hand (Dartmouth)', 'dartmouth', 'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_2/chapter_11.html'),
    S('vn-davis-applied-anatomy', 'Applied Anatomy: The Construction of the Human Body, Joints of the hand (G. G. Davis)', 'chestofbooks',
      'https://chestofbooks.com/health/anatomy/Human-Body-Construction/Joints-Of-The-Hand.html', lang='en'),
    S('els-quadrate-ligament', 'Quadrate ligament (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/quadrate-ligament/16589'),
    S('els-oblique-cord', 'Oblique cord (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/oblique-cord/19769'),
    S('els-radial-collateral-wrist', 'Radial collateral ligament of wrist joint (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/radial-collateral-ligament-of-wrist-joint/24513'),
    S('els-palmar-ulnocarpal', 'Palmar ulnocarpal ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb-left/palmar-ulnocarpal-ligament-left/16791'),
    S('els-dorsal-intercarpal', 'Dorsal intercarpal ligaments (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/dorsal-intercarpal-ligaments/22251'),
    S('els-palmar-intercarpal', 'Palmar intercarpal ligaments (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb-left/palmar-intercarpal-ligaments-left/23110'),
    S('els-pisohamate', 'Pisohamate ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/pisohamate-ligament/18179'),
    S('els-pisometacarpal', 'Pisometacarpal ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/pisometacarpal-ligament/22533'),
    S('els-dorsal-carpometacarpal', 'Dorsal carpometacarpal ligaments (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/dorsal-carpometacarpal-ligaments/21012'),
    S('els-palmar-carpometacarpal', 'Palmar carpometacarpal ligaments (Elsevier Complete Anatomy)', 'elsevier',
      'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/palmar-carpometacarpal-ligaments/16571'),
    S('els-dorsal-metacarpal', 'Dorsal metacarpal ligaments (Elsevier Complete Anatomy)', 'elsevier',
      'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/dorsal-metacarpal-ligaments/24070'),
    S('els-palmar-metacarpal', 'Palmar metacarpal ligaments (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/palmar-metacarpal-ligaments/16891'),
    S('els-interosseous-metacarpal', 'Interosseous metacarpal ligaments (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb-right/interosseous-metacarpal-ligaments-right/24345'),
    S('els-mcp-capsules', 'Articular capsules of metacarpophalangeal joints (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/articular-capsules-of-metacarpophalangeal-joints/24759'),
    S('els-ip-capsules', 'Articular capsules of distal interphalangeal joints of hand (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-upper-limb/articular-capsules-of-distal-interphalangeal-joints-of-hand/18569'),
    S('vn-dai-cuong-he-van-dong', 'Đại cương hệ vận động (tài liệu học giải phẫu)', 'google docs', 'https://docs.google.com/document/d/1UyL1z_B4wvU-beBczLLD_ZGSOi5Wznrf', lang='vi'),
    S('vn-tam-anh-khop-uc-don', 'Khớp ức đòn: vị trí, cấu tạo, chức năng (BVĐK Tâm Anh)', 'tam anh', 'https://tamanhhospital.vn/co-the-nguoi/khop-uc-don/', lang='vi', use='names'),
    S('vn-vinmec-khop-cung-don', 'Giải phẫu và dấu hiệu trật khớp cùng đòn (Vinmec)', 'vinmec', 'https://www.vinmec.com/vie/bai-viet/giai-phau-va-dau-hieu-trat-khop-cung-don-vi', lang='vi', use='names'),
    S('vn-vinmec-day-chang-cung-qua', 'Vai trò của dây chằng cùng quạ (Vinmec)', 'vinmec', 'https://www.vinmec.com/vie/bai-viet/vai-tro-cua-day-chang-cung-qua-vi', lang='vi', use='names'),
    S('vn-long-chau-co-tay', 'Cấu trúc giải phẫu cổ tay (Nhà thuốc Long Châu)', 'long chau', 'https://nhathuoclongchau.com.vn/bai-viet/cau-truc-giai-phau-co-tay.html', lang='vi', use='names'),
    S('rp-spinoglenoid-notch', 'Spinoglenoid notch (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/spinoglenoid-notch', licence='CC BY-NC-SA 3.0'),
    S('tyh-trat-khop-vai', 'Trật khớp vai (testyhoc.vn)', 'testyhoc', 'https://testyhoc.vn/trat-khop-vai', lang='vi'),
] + wp(
    'Sternoclavicular joint', 'Interclavicular ligament', 'Costoclavicular ligament', 'Acromioclavicular joint', 'Acromioclavicular ligament', 'Conoid ligament',
    'Trapezoid ligament', 'Coracoclavicular ligament', 'Coracoacromial ligament', 'Superior transverse scapular ligament', 'Inferior transverse ligament of scapula', 'Shoulder joint', 'Glenoid labrum',
    'Coracohumeral ligament', 'Transverse humeral ligament', 'Elbow', 'Ulnar collateral ligament of elbow joint', 'Radial collateral ligament of elbow joint',
    'Annular ligament of radius', 'Quadrate ligament', 'Interosseous membrane of forearm', 'Oblique cord', 'Distal radioulnar articulation', 'Triangular fibrocartilage',
    'Wrist', 'Radial collateral ligament of wrist joint', 'Dorsal radiocarpal ligament', 'Palmar radiocarpal ligament', 'Palmar ulnocarpal ligament',
    'Radiate carpal ligament', 'Pisohamate ligament', 'Pisometacarpal ligament', 'Metacarpophalangeal joint', 'Deep transverse metacarpal ligament',
    'Interphalangeal joints of the hand', 'Palmar plate', 'Ulnar collateral ligament of wrist joint')

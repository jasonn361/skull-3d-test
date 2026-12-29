"""Trunk muscles: names, textbook grouping and cross-checked facts (thread "Add trunk muscles", 2026-12-18).

Names (names only, no copied text): the app's own muscle names where the bone data already has them; else the
Vietnamese terms used by Long Châu "Giải phẫu cơ lưng" (LC1), Long Châu "Cấu tạo các lớp thành bụng" (LC2),
Long Châu "Cơ dựng sống" (LC3) and the "Đại cương hệ vận động" teaching notes (D). One source = vi_draft.
A name other sources use is kept as "còn gọi" (alt).

Grouping follows Terminologia Anatomica 1998 (A04.3 muscles of back, A04.4 muscles of thorax, A04.5 muscles of
abdomen, pelvic diaphragm, A09.5 perineal muscles) and the usual VI headings (lớp nông / lớp giữa / lớp sâu,
thành ngực, thành bụng trước bên / sau, hoành chậu, đáy chậu).

Facts: each says only what both (or all) listed sources agree on. Where sources differ (latissimus dorsi T6 or
T7; serratus posterior inferior to L2 or L3; internal intercostal origin/insertion wording) the fact is worded
at the level they share. Every fact: relation (origin | insertion | action | nerve | course), the bones it names
(for the relations tab and the origin/insertion marks: landmark or part ids, right side; the left side is the
mirror), vi/en text, sources (content/sources.json ids).
"""

# source ids (added to content/sources.json by build_content.py when missing)
SOURCES = {
    'tma-back-superficial': ('The superficial back muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/back/muscles/superficial/'),
    'tma-back-intermediate': ('The intermediate back muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/back/muscles/intermediate/'),
    'tma-back-intrinsic': ('The intrinsic back muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/back/muscles/intrinsic/'),
    'tma-thoracic-cage-muscles': ('Muscles of the thoracic cage (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/thorax/muscles/thoracic-cage/'),
    'tma-diaphragm': ('The diaphragm (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/thorax/muscles/diaphragm/'),
    'tma-pelvic-floor': None,  # already in sources.json
    'duke-abdominal-wall': ('Abdominal wall muscle tables (Duke University anatomy)', 'duke', 'https://anatomy.oit.duke.edu/siteParts/anatomyTables/labs/abdo_wall_tables.html'),
    'elsevier-external-anal-sphincter': ('External anal sphincter (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/perineal-muscles/external-anal-sphincter/17077'),
    'openstax-ap2e-axial-muscles': ('Anatomy and Physiology 2e, 11.4 Axial muscles of the head, neck and back; 11.5 abdominal wall and thorax (OpenStax)', 'openstax', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-4-axial-muscles-of-the-head-neck-and-back'),
    'physiopedia-semispinalis': ('Semispinalis (Physiopedia)', 'physiopedia', 'https://www.physio-pedia.com/Semispinalis'),
    'physiopedia-quadratus-lumborum': ('Quadratus lumborum (Physiopedia)', 'physiopedia', 'https://www.physio-pedia.com/Quadratus_Lumborum'),
    'wp-trapezius': None, 'wp-latissimus-dorsi': None, 'wp-rhomboid-major-muscle': None, 'wp-levator-scapulae-muscle': None,
    'wp-rectus-abdominis': None, 'wp-external-oblique': None, 'wp-internal-oblique': None, 'wp-transversus-abdominis': None,
    'wp-quadratus-lumborum': None,
    'wp-rhomboid-minor-muscle': ('Rhomboid minor muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Rhomboid_minor_muscle'),
    'wp-serratus-posterior-superior': ('Serratus posterior superior muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Serratus_posterior_superior_muscle'),
    'wp-serratus-posterior-inferior': ('Serratus posterior inferior muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Serratus_posterior_inferior_muscle'),
    'wp-splenius-capitis': ('Splenius capitis muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Splenius_capitis_muscle'),
    'wp-splenius-cervicis': ('Splenius cervicis muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Splenius_cervicis_muscle'),
    'wp-iliocostalis': ('Iliocostalis (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Iliocostalis'),
    'wp-longissimus': ('Longissimus (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Longissimus'),
    'wp-spinalis': ('Spinalis (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Spinalis'),
    'wp-semispinalis': ('Semispinalis muscles (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Semispinalis_muscles'),
    'wp-multifidus': ('Multifidus muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Multifidus_muscle'),
    'wp-rotatores': ('Rotatores muscles (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Rotatores_muscles'),
    'wp-interspinales': ('Interspinales muscles (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Interspinales_muscles'),
    'wp-intertransversarii': ('Intertransversarii (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Intertransversarii'),
    'wp-levatores-costarum': ('Levatores costarum muscles (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Levatores_costarum_muscles'),
    'wp-external-intercostal': ('External intercostal muscles (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/External_intercostal_muscles'),
    'wp-internal-intercostal': ('Internal intercostal muscles (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Internal_intercostal_muscles'),
    'wp-innermost-intercostal': ('Innermost intercostal muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Innermost_intercostal_muscle'),
    'wp-transversus-thoracis': ('Transversus thoracis muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Transversus_thoracis_muscle'),
    'wp-diaphragm': ('Thoracic diaphragm (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Thoracic_diaphragm'),
    'wp-pyramidalis': ('Pyramidalis muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Pyramidalis_muscle'),
    'wp-inguinal-ligament': ('Inguinal ligament (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Inguinal_ligament'),
    'wp-linea-alba': ('Linea alba (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Linea_alba_(abdomen)'),
    'wp-levator-ani': ('Levator ani (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Levator_ani'),
    'wp-coccygeus': ('Coccygeus muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Coccygeus_muscle'),
    'wp-external-anal-sphincter': ('External anal sphincter (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/External_anal_sphincter'),
    'wp-subcostales': ('Subcostales muscles (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Subcostales_muscles'),
    'wp-arcuate-line': ('Arcuate line of rectus sheath (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Arcuate_line_of_rectus_sheath'),
    'radiopaedia-arcuate-line': ('Arcuate line (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/arcuate-line'),
    'wp-cremaster': ('Cremaster muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Cremaster_muscle'),
    'radiopaedia-cremaster': ('Cremaster muscle (Radiopaedia)', 'radiopaedia', 'https://radiopaedia.org/articles/51944'),
    'dartmouth-bha-38': ('The perineal region and external genitalia (Dartmouth Human Anatomy, ch. 38)', 'dartmouth', 'https://humananatomy.host.dartmouth.edu/BHA/public_html/part_6/chapter_38.html'),
    'ttuhsc-perineum': ('Muscles of the pelvis and perineum (TTUHSC anatomy tables)', 'ttuhsc', 'https://anatomy.ttuhscep.edu/anatomytables/muscles_pelvis_perineum.html'),
}

# Parts tree: region (VI, EN) -> groups (id, vi, en, [members or (subgroup id, vi, en, [members])])
TREE = [
    ('t_back', 'Lưng', 'Back', [
        ('m_back_superficial', 'Các cơ lưng lớp nông', 'Superficial back muscles',
         ['trapezius', 'latissimus_dorsi', 'rhomboid_major', 'rhomboid_minor', 'levator_scapulae']),
        ('m_back_intermediate', 'Các cơ lưng lớp giữa', 'Intermediate back muscles',
         ['serratus_posterior_superior', 'serratus_posterior_inferior']),
        ('m_back_deep', 'Các cơ lưng lớp sâu', 'Deep (intrinsic) back muscles', [
            ('m_splenius', 'Các cơ gối', 'Splenius muscles', ['splenius_capitis', 'splenius_cervicis']),
            ('m_erector_spinae', 'Cơ dựng sống', 'Erector spinae', ['iliocostalis', 'longissimus', 'spinalis']),
            ('m_transversospinales', 'Các cơ ngang gai', 'Transversospinales', ['semispinalis', 'multifidus', 'rotatores']),
            ('m_segmental', 'Các cơ đốt sống', 'Segmental muscles', ['interspinales', 'intertransversarii']),
        ]),
    ]),
    ('t_thorax', 'Ngực', 'Thorax', [
        ('m_thoracic_wall', 'Các cơ thành ngực', 'Muscles of the thoracic wall',
         ['external_intercostals', 'internal_intercostals', 'innermost_intercostals', 'subcostales', 'transversus_thoracis', 'levatores_costarum']),
        (None, None, None, ['diaphragm']),
    ]),
    ('t_abdomen', 'Bụng', 'Abdomen', [
        ('m_abdominal_anterolateral', 'Các cơ thành bụng trước bên', 'Muscles of the anterolateral abdominal wall',
         ['rectus_abdominis', 'rectus_sheath', 'pyramidalis', 'external_oblique', 'inguinal_ligament', 'internal_oblique', 'cremaster', 'transversus_abdominis', 'linea_alba']),
        ('m_abdominal_posterior', 'Các cơ thành bụng sau', 'Muscles of the posterior abdominal wall', ['quadratus_lumborum']),
    ]),
    ('t_pelvic_floor', 'Đáy chậu', 'Pelvic floor and perineum', [
        ('m_pelvic_diaphragm', 'Hoành chậu', 'Pelvic diaphragm', ['levator_ani', 'coccygeus']),
        ('m_urogenital_triangle', 'Các cơ tam giác niệu dục', 'Muscles of the urogenital triangle', [
            ('m_superficial_perineal', 'Các cơ khoang đáy chậu nông', 'Superficial perineal pouch', ['superficial_transverse_perineal', 'bulbospongiosus', 'ischiocavernosus']),
            ('m_deep_perineal', 'Các cơ khoang đáy chậu sâu', 'Deep perineal pouch', ['deep_transverse_perineal', 'external_urethral_sphincter']),
        ]),
        ('m_anal_triangle', 'Các cơ vùng hậu môn', 'Muscle of the anal triangle', ['external_anal_sphincter']),
    ]),
]
# The segmental heading: OpenStax "segmental muscle group"; VI heading single-source (draft). Interspinales and
# intertransversarii are "the segmental muscles" in OpenStax A&P 2e 11.4.

# id -> (vi, [còn gọi], en, vi_checked, kind)   kind: muscle | aponeurosis (named band kept with its muscle)
NAMES = {
    'trapezius': ('cơ thang', [], 'trapezius', True, 'muscle'),                                   # app + LC1
    'latissimus_dorsi': ('cơ lưng rộng', ['cơ lưng to'], 'latissimus dorsi', True, 'muscle'),       # app + LC1
    'rhomboid_major': ('cơ trám lớn', ['cơ hình thoi lớn'], 'rhomboid major', True, 'muscle'),     # app; LC1 "cơ hình thoi"
    'rhomboid_minor': ('cơ trám bé', ['cơ hình thoi bé'], 'rhomboid minor', True, 'muscle'),
    'levator_scapulae': ('cơ nâng vai', [], 'levator scapulae', True, 'muscle'),                    # app + LC1
    'serratus_posterior_superior': ('cơ răng sau trên', [], 'serratus posterior superior', True, 'muscle'),  # LC1 + D? (LC1)
    'serratus_posterior_inferior': ('cơ răng sau dưới', [], 'serratus posterior inferior', True, 'muscle'),
    'splenius_capitis': ('cơ gối đầu', [], 'splenius capitis', False, 'muscle'),
    'splenius_cervicis': ('cơ gối cổ', [], 'splenius cervicis', False, 'muscle'),
    'iliocostalis': ('cơ chậu sườn', [], 'iliocostalis', True, 'muscle'),                           # LC1 + LC3
    'longissimus': ('cơ dài', ['cơ dài nhất'], 'longissimus', True, 'muscle'),                      # LC3; LC1 "cơ dài nhất"
    'spinalis': ('cơ gai', [], 'spinalis', True, 'muscle'),                                         # LC1 + LC3
    'semispinalis': ('cơ bán gai', [], 'semispinalis', True, 'muscle'),                             # app (bone facts) + LC1
    'multifidus': ('cơ nhiều chân', ['cơ đa chia'], 'multifidus', True, 'muscle'),                 # app; LC1 "cơ đa chia"
    'rotatores': ('các cơ xoay', [], 'rotatores', True, 'muscle'),                                  # LC1 + ...
    'interspinales': ('các cơ gian gai', [], 'interspinales', True, 'muscle'),
    'intertransversarii': ('các cơ gian ngang', [], 'intertransversarii', True, 'muscle'),
    'levatores_costarum': ('các cơ nâng sườn', [], 'levatores costarum', True, 'muscle'),
    'external_intercostals': ('các cơ gian sườn ngoài', [], 'external intercostal muscles', True, 'muscle'),
    'internal_intercostals': ('các cơ gian sườn trong', [], 'internal intercostal muscles', True, 'muscle'),
    'innermost_intercostals': ('các cơ gian sườn trong cùng', [], 'innermost intercostal muscles', False, 'muscle'),
    'transversus_thoracis': ('cơ ngang ngực', [], 'transversus thoracis', True, 'muscle'),
    'diaphragm': ('cơ hoành', [], 'diaphragm', True, 'muscle'),
    'rectus_abdominis': ('cơ thẳng bụng', ['cơ thẳng to'], 'rectus abdominis', True, 'muscle'),     # app + LC2
    'pyramidalis': ('cơ tháp', [], 'pyramidalis', False, 'muscle'),                                 # LC2
    'external_oblique': ('cơ chéo bụng ngoài', [], 'external oblique', True, 'muscle'),             # app + LC2
    'inguinal_ligament': ('dây chằng bẹn', [], 'inguinal ligament', True, 'aponeurosis'),           # D + app (leg data)
    'internal_oblique': ('cơ chéo bụng trong', [], 'internal oblique', True, 'muscle'),
    'transversus_abdominis': ('cơ ngang bụng', [], 'transversus abdominis', True, 'muscle'),
    'linea_alba': ('đường trắng', [], 'linea alba', False, 'aponeurosis'),                          # LC2
    'quadratus_lumborum': ('cơ vuông thắt lưng', [], 'quadratus lumborum', True, 'muscle'),
    'levator_ani': ('cơ nâng hậu môn', [], 'levator ani', True, 'muscle'),
    'coccygeus': ('cơ ngồi cụt', ['cơ cụt'], 'coccygeus', True, 'muscle'),
    'external_anal_sphincter': ('cơ thắt ngoài hậu môn', [], 'external anal sphincter', False, 'muscle'),
    # added 2026-12-18 (not in Z-Anatomy; built, see supplement.py). Names: Y Hà Nội "Các cơ và mạc của cổ và thân"
    # (testyhoc.vn, YHN), dieutri.vn "Giải phẫu cơ thân mình" (DT), YouMed "Tầng sinh môn" (YM), Vinmec "Tầng sinh
    # môn" / "Bìu" (VM), Tâm Anh "Bìu" (TA).
    'subcostales': ('các cơ dưới sườn', [], 'subcostales', True, 'muscle'),                              # YHN + DT
    'rectus_sheath': ('bao cơ thẳng bụng', [], 'rectus sheath', True, 'aponeurosis'),                    # YHN + vi.wikipedia
    'cremaster': ('cơ bìu', ['cơ treo bìu'], 'cremaster', True, 'muscle'),                                 # VM + TA ("lớp cơ bìu"); TA "cơ treo bìu"
    'bulbospongiosus': ('cơ hành hang', ['cơ hành xốp'], 'bulbospongiosus', True, 'muscle'),               # YM (2 pages); VM "cơ hành hang"
    'ischiocavernosus': ('cơ ngồi hang', [], 'ischiocavernosus', True, 'muscle'),                          # YM + VM
    'superficial_transverse_perineal': ('cơ ngang đáy chậu nông', ['cơ ngang nông'], 'superficial transverse perineal muscle', True, 'muscle'),  # YM; VM "cơ ngang nông"
    'deep_transverse_perineal': ('cơ ngang đáy chậu sâu', ['cơ ngang sâu'], 'deep transverse perineal muscle', True, 'muscle'),            # YM; VM "cơ ngang sâu"
    'external_urethral_sphincter': ('cơ thắt ngoài niệu đạo', ['cơ thắt niệu đạo'], 'external urethral sphincter', True, 'muscle'),  # VTT p. 337
}
# the parts each muscle model holds (Z-Anatomy pieces = TA subdivisions), shown as the muscle's own parts.
# VI: 'phần ngực/cổ/đầu' (not 'cơ dài cổ', which in VI is the longus colli)
SUBPARTS = {
    'trapezius': [('descending_part', 'phần xuống', 'descending part'), ('transverse_part', 'phần ngang', 'transverse part'), ('ascending_part', 'phần lên', 'ascending part')],
    'iliocostalis': [('lumborum', 'phần thắt lưng', 'iliocostalis lumborum'), ('thoracis', 'phần ngực', 'iliocostalis thoracis'), ('cervicis', 'phần cổ', 'iliocostalis cervicis')],
    'longissimus': [('thoracis', 'phần ngực', 'longissimus thoracis'), ('cervicis', 'phần cổ', 'longissimus cervicis'), ('capitis', 'phần đầu', 'longissimus capitis')],
    'spinalis': [('thoracis', 'phần ngực', 'spinalis thoracis'), ('cervicis', 'phần cổ', 'spinalis cervicis'), ('capitis', 'phần đầu', 'spinalis capitis')],
    'semispinalis': [('thoracis', 'phần ngực', 'semispinalis thoracis'), ('cervicis', 'phần cổ', 'semispinalis cervicis'), ('capitis', 'phần đầu', 'semispinalis capitis')],
    'multifidus': [('lumborum', 'phần thắt lưng', 'lumbar part'), ('thoracis', 'phần ngực', 'thoracic part'), ('cervicis', 'phần cổ', 'cervical part')],
    'interspinales': [('lumborum', 'phần thắt lưng', 'lumbar part'), ('thoracis', 'phần ngực', 'thoracic part'), ('cervicis', 'phần cổ', 'cervical part')],
    'levatores_costarum': [('breves', 'các cơ nâng sườn ngắn', 'levatores costarum breves'), ('longi', 'các cơ nâng sườn dài', 'levatores costarum longi')],
    'levator_ani': [('pubococcygeus', 'cơ mu cụt', 'pubococcygeus'), ('puboanalis', 'cơ mu trực tràng', 'puborectalis'), ('iliococcygeus', 'cơ chậu cụt', 'iliococcygeus'), ('tendinous_arch', 'cung gân cơ nâng hậu môn', 'tendinous arch of levator ani')],
}

S_TMA1, S_TMA2, S_TMA3 = 'tma-back-superficial', 'tma-back-intermediate', 'tma-back-intrinsic'
S_TMAT, S_TMAD, S_TMAP = 'tma-thoracic-cage-muscles', 'tma-diaphragm', 'tma-pelvic-floor'
S_DUKE, S_OS = 'duke-abdominal-wall', 'openstax-ap2e-axial-muscles'
# the Võ Trường Toản lecture and Y Hà Nội's lesson on the muscles of the neck and trunk: where an end follows the book
# (tools/relations/vtt_ends.py has the pages)
S_VTT, S_YHN = 'vtt-bai-giang-giai-phau-2026', 'tyh-co-mac-co-than'

# id -> [(relation, [bone targets], vi, en, [sources])]
F = {
    'trapezius': [
        ('origin', ['occipital_bone.external_occipital_protuberance', 'occipital_bone.superior_nuchal_line', 'vertebra_c7.spinous_process', 'vertebra_t1.spinous_process', 'vertebra_t12.spinous_process'],
         'Nguyên ủy: ụ chẩm ngoài, đường gáy trên, dây chằng gáy và các mỏm gai từ đốt sống cổ VII đến đốt sống ngực XII.',
         'Origin: the external occipital protuberance, the superior nuchal line, the nuchal ligament and the spinous processes of C7 to T12.', [S_TMA1, 'wp-trapezius']),
        ('insertion', ['clavicle', 'scapula.acromion', 'scapula.spine'],
         'Bám tận: 1/3 ngoài xương đòn, mỏm cùng vai và gai vai.',
         'Insertion: lateral third of the clavicle, acromion and spine of the scapula.', [S_TMA1, 'wp-trapezius']),
        ('action', [], 'Phần trên nâng xương vai, phần giữa kéo xương vai vào trong, phần dưới hạ xương vai; phần trên và dưới cùng xoay xương vai lên trên.',
         'Upper fibres elevate the scapula, middle fibres retract it, lower fibres depress it; upper and lower fibres together rotate it upwards.', [S_TMA1, 'wp-trapezius']),
        ('nerve', [], 'Thần kinh phụ (dây XI), cùng các sợi từ C3 và C4.', 'Accessory nerve (XI), with fibres from C3 and C4.', [S_TMA1, 'wp-trapezius']),
    ],
    'latissimus_dorsi': [
        ('origin', ['vertebra_t8.spinous_process', 'vertebra_t12.spinous_process', 'hip_bone.iliac_crest', 'rib_10_r', 'rib_11_r', 'rib_12_r'],
         'Nguyên ủy: mỏm gai các đốt sống ngực dưới, mạc ngực thắt lưng, mào chậu và các xương sườn dưới cùng.',
         'Origin: spinous processes of the lower thoracic vertebrae, thoracolumbar fascia, iliac crest and the lowest ribs.', [S_TMA1, 'wp-latissimus-dorsi']),
        ('insertion', ['humerus.intertubercular_sulcus'], 'Bám tận: đáy rãnh gian củ xương cánh tay.', 'Insertion: floor of the intertubercular sulcus of the humerus.', [S_TMA1, 'wp-latissimus-dorsi']),
        ('action', [], 'Duỗi, khép và xoay trong cánh tay.', 'Extends, adducts and medially rotates the arm.', [S_TMA1, 'wp-latissimus-dorsi']),
        ('nerve', [], 'Thần kinh ngực – lưng.', 'Thoracodorsal nerve.', [S_TMA1, 'wp-latissimus-dorsi']),
    ],
    'rhomboid_major': [
        ('origin', ['vertebra_t2.spinous_process', 'vertebra_t3.spinous_process', 'vertebra_t4.spinous_process', 'vertebra_t5.spinous_process'],
         'Nguyên ủy: mỏm gai các đốt sống ngực II đến V.', 'Origin: spinous processes of T2 to T5.', [S_TMA1, 'wp-rhomboid-major-muscle']),
        ('insertion', ['scapula.medial_border'], 'Bám tận: bờ trong xương vai, từ ngang gai vai xuống góc dưới.', 'Insertion: medial border of the scapula, from the level of the spine down to the inferior angle.', [S_TMA1, 'wp-rhomboid-major-muscle']),
        ('action', [], 'Kéo xương vai vào trong (về phía cột sống) và xoay xương vai.', 'Retracts the scapula and rotates it.', [S_TMA1, 'wp-rhomboid-major-muscle']),
        ('nerve', [], 'Thần kinh lưng vai.', 'Dorsal scapular nerve.', [S_TMA1, 'wp-rhomboid-major-muscle']),
    ],
    'rhomboid_minor': [
        ('origin', ['vertebra_c7.spinous_process', 'vertebra_t1.spinous_process'], 'Nguyên ủy: mỏm gai đốt sống cổ VII và đốt sống ngực I.', 'Origin: spinous processes of C7 and T1.', [S_TMA1, 'wp-rhomboid-minor-muscle']),
        ('insertion', ['scapula.medial_border'], 'Bám tận: bờ trong xương vai, ngang mức gai vai.', 'Insertion: medial border of the scapula at the level of its spine.', [S_TMA1, 'wp-rhomboid-minor-muscle']),
        ('action', [], 'Kéo xương vai vào trong (về phía cột sống) và xoay xương vai.', 'Retracts the scapula and rotates it.', [S_TMA1, 'wp-rhomboid-minor-muscle']),
        ('nerve', [], 'Thần kinh lưng vai.', 'Dorsal scapular nerve.', [S_TMA1, 'wp-rhomboid-minor-muscle']),
    ],
    'levator_scapulae': [
        ('origin', ['atlas.transverse_process', 'axis.transverse_process', 'vertebra_c3.transverse_process', 'vertebra_c4.transverse_process'],
         'Nguyên ủy: mỏm ngang các đốt sống cổ I đến IV.', 'Origin: transverse processes of C1 to C4.', [S_TMA1, 'wp-levator-scapulae-muscle']),
        ('insertion', ['scapula.medial_border', 'scapula.superior_angle'], 'Bám tận: phần trên bờ trong xương vai.', 'Insertion: upper part of the medial border of the scapula.', [S_TMA1, 'wp-levator-scapulae-muscle']),
        ('action', [], 'Nâng xương vai.', 'Elevates the scapula.', [S_TMA1, 'wp-levator-scapulae-muscle']),
        ('nerve', [], 'Thần kinh lưng vai.', 'Dorsal scapular nerve.', [S_TMA1, 'wp-levator-scapulae-muscle']),
    ],
    'serratus_posterior_superior': [
        # (the book, p. 69, and Y Hà Nội: from C6 to T2 to the first four ribs; other texts: C7 to T3, ribs 2 to 5)
        ('origin', ['vertebra_c6.spinous_process', 'vertebra_c7.spinous_process', 'vertebra_t1.spinous_process', 'vertebra_t2.spinous_process'],
         'Nguyên ủy: dây chằng gáy và mỏm gai các đốt sống từ cổ VI đến ngực II.', 'Origin: the nuchal ligament and the spinous processes of C6 to T2.', [S_VTT, S_YHN]),
        ('insertion', ['rib_1_r', 'rib_2_r', 'rib_3_r', 'rib_4_r'], 'Bám tận: bờ trên và mặt ngoài các xương sườn I đến IV.', 'Insertion: the superior borders and external surfaces of ribs 1 to 4.', [S_VTT, S_YHN]),
        ('action', [], 'Nâng các xương sườn trên.', 'Elevates the upper ribs.', [S_VTT, S_TMA2, 'wp-serratus-posterior-superior']),
        ('nerve', [], 'Các thần kinh gian sườn.', 'Intercostal nerves.', [S_TMA2, 'wp-serratus-posterior-superior']),
    ],
    'serratus_posterior_inferior': [
        ('origin', ['vertebra_t11.spinous_process', 'vertebra_t12.spinous_process', 'vertebra_l1.spinous_process', 'vertebra_l2.spinous_process'],
         'Nguyên ủy: mỏm gai các đốt sống ngực dưới cùng và thắt lưng trên, từ đốt sống ngực XI.', 'Origin: spinous processes of the lowest thoracic and upper lumbar vertebrae, from T11.', [S_TMA2, 'wp-serratus-posterior-inferior']),
        ('insertion', ['rib_9_r', 'rib_10_r', 'rib_11_r', 'rib_12_r'], 'Bám tận: các xương sườn IX đến XII.', 'Insertion: ribs 9 to 12.', [S_TMA2, 'wp-serratus-posterior-inferior']),
        ('action', [], 'Hạ các xương sườn IX đến XII.', 'Depresses ribs 9 to 12.', [S_TMA2, 'wp-serratus-posterior-inferior']),
        ('nerve', [], 'Các thần kinh gian sườn.', 'Intercostal nerves.', [S_TMA2, 'wp-serratus-posterior-inferior']),
    ],
    'splenius_capitis': [
        ('origin', ['vertebra_c7.spinous_process', 'vertebra_t1.spinous_process', 'vertebra_t2.spinous_process', 'vertebra_t3.spinous_process'],
         'Nguyên ủy: dây chằng gáy và mỏm gai các đốt sống từ cổ VII đến ngực III.', 'Origin: the nuchal ligament and the spinous processes of C7 to T3.', [S_TMA3, 'wp-splenius-capitis']),
        ('insertion', ['temporal_bone.mastoid_process', 'occipital_bone.superior_nuchal_line'], 'Bám tận: mỏm chũm xương thái dương và xương chẩm.', 'Insertion: mastoid process of the temporal bone and the occipital bone.', [S_TMA3, 'wp-splenius-capitis']),
        ('action', [], 'Một bên co: xoay đầu về cùng bên; hai bên co: ngửa đầu.', 'Acting alone, rotates the head to the same side; acting together, the two muscles extend the head.', [S_TMA3, 'wp-splenius-capitis']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống cổ III và IV.', 'Posterior rami of C3 and C4.', [S_TMA3, 'wp-splenius-capitis']),
    ],
    'splenius_cervicis': [
        ('origin', ['vertebra_t3.spinous_process', 'vertebra_t4.spinous_process', 'vertebra_t5.spinous_process', 'vertebra_t6.spinous_process'],
         'Nguyên ủy: mỏm gai các đốt sống ngực III đến VI.', 'Origin: spinous processes of T3 to T6.', [S_TMA3, 'wp-splenius-cervicis']),
        ('insertion', ['atlas.transverse_process', 'axis.transverse_process', 'vertebra_c3.transverse_process'], 'Bám tận: mỏm ngang các đốt sống cổ I đến III.', 'Insertion: transverse processes of C1 to C3.', [S_TMA3, 'wp-splenius-cervicis']),
        ('action', [], 'Một bên co: xoay cổ về cùng bên; hai bên co: ngửa cổ.', 'Acting alone, rotates the neck to the same side; acting together, the two muscles extend the neck.', [S_TMA3, 'wp-splenius-cervicis']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống cổ dưới.', 'Posterior rami of the lower cervical nerves.', [S_TMA3, 'wp-splenius-cervicis']),
    ],
    'iliocostalis': [
        ('origin', ['hip_bone.iliac_crest', 'sacrum'], 'Nguyên ủy: gân chung của cơ dựng sống ở vùng thắt lưng cùng.', 'Origin: the common tendon of erector spinae in the lumbosacral region.', [S_TMA3, 'wp-iliocostalis']),
        ('insertion', ['rib_6_r.angle', 'rib_9_r.angle', 'vertebra_c4.transverse_process', 'vertebra_c6.transverse_process'], 'Bám tận: góc các xương sườn và mỏm ngang các đốt sống cổ dưới.', 'Insertion: angles of the ribs and the transverse processes of the lower cervical vertebrae.', [S_TMA3, 'wp-iliocostalis']),
        ('action', [], 'Một bên co: nghiêng cột sống sang cùng bên; hai bên co: duỗi cột sống.', 'Acting alone, flexes the vertebral column laterally to the same side; acting together, the two muscles extend it.', [S_TMA3, 'wp-iliocostalis']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống.', 'Posterior rami of the spinal nerves.', [S_TMA3, 'wp-iliocostalis']),
    ],
    'longissimus': [
        ('origin', ['hip_bone.iliac_crest', 'sacrum'], 'Nguyên ủy: gân chung của cơ dựng sống và mỏm ngang các đốt sống.', 'Origin: the common tendon of erector spinae and the transverse processes of vertebrae.', [S_TMA3, 'wp-longissimus']),
        ('insertion', ['vertebra_t6.transverse_process', 'vertebra_c4.transverse_process', 'temporal_bone.mastoid_process'], 'Bám tận: mỏm ngang các đốt sống ngực và cổ, các xương sườn dưới và mỏm chũm.', 'Insertion: transverse processes of the thoracic and cervical vertebrae, the lower ribs and the mastoid process.', [S_TMA3, 'wp-longissimus']),
        ('action', [], 'Một bên co: nghiêng cột sống (và đầu) sang cùng bên; hai bên co: duỗi cột sống.', 'Acting alone, flexes the vertebral column (and head) laterally to the same side; acting together, the two muscles extend it.', [S_TMA3, 'wp-longissimus']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống.', 'Posterior rami of the spinal nerves.', [S_TMA3, 'wp-longissimus']),
    ],
    'spinalis': [
        ('origin', ['vertebra_l1.spinous_process', 'vertebra_t12.spinous_process'], 'Nguyên ủy: mỏm gai các đốt sống ngực dưới và thắt lưng trên.', 'Origin: spinous processes of the lower thoracic and upper lumbar vertebrae.', [S_TMA3, 'wp-spinalis']),
        ('insertion', ['vertebra_t2.spinous_process', 'axis.spinous_process'], 'Bám tận: mỏm gai các đốt sống ngực trên và các đốt sống cổ.', 'Insertion: spinous processes of the upper thoracic and the cervical vertebrae.', [S_TMA3, 'wp-spinalis']),
        ('action', [], 'Một bên co: nghiêng cột sống sang cùng bên; hai bên co: duỗi cột sống.', 'Acting alone, flexes the vertebral column laterally to the same side; acting together, the two muscles extend it.', [S_TMA3, 'wp-spinalis']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống.', 'Posterior rami of the spinal nerves.', [S_TMA3, 'wp-spinalis']),
    ],
    'semispinalis': [
        ('origin', ['vertebra_c4.transverse_process', 'vertebra_c7.transverse_process', 'vertebra_t6.transverse_process', 'vertebra_t10.transverse_process'], 'Nguyên ủy: mỏm ngang các đốt sống cổ dưới và ngực (C4 đến T10).', 'Origin: transverse processes of the lower cervical and the thoracic vertebrae (C4 to T10).', [S_TMA3, 'wp-semispinalis', 'physiopedia-semispinalis']),
        ('insertion', ['axis.spinous_process', 'vertebra_t4.spinous_process', 'occipital_bone'], 'Bám tận: mỏm gai các đốt sống cổ và ngực trên (cao hơn nguyên ủy 4 đến 6 đốt); phần đầu bám vào xương chẩm.', 'Insertion: spinous processes of the cervical and upper thoracic vertebrae (4 to 6 levels above the origin); the head part attaches to the occipital bone.', [S_TMA3, 'wp-semispinalis', 'physiopedia-semispinalis']),
        ('action', [], 'Duỗi đầu và cột sống; một bên co thì xoay sang bên đối diện.', 'Extends the head and vertebral column; acting alone, rotates them to the opposite side.', [S_TMA3, 'physiopedia-semispinalis']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống.', 'Posterior rami of the spinal nerves.', [S_TMA3, 'wp-semispinalis', 'physiopedia-semispinalis']),
    ],
    'multifidus': [
        ('origin', ['sacrum', 'hip_bone.posterior_superior_iliac_spine', 'vertebra_l3.mammillary_process'], 'Nguyên ủy: xương cùng, gai chậu sau trên, cân cơ dựng sống và các mỏm ngang, mỏm núm vú, mỏm khớp của đốt sống.', 'Origin: sacrum, posterior superior iliac spine, erector spinae aponeurosis and the processes (transverse, mammillary, articular) of the vertebrae.', [S_TMA3, 'wp-multifidus']),
        ('insertion', ['vertebra_l1.spinous_process', 'vertebra_t6.spinous_process', 'axis.spinous_process'], 'Bám tận: mỏm gai các đốt sống phía trên.', 'Insertion: spinous processes of the vertebrae above.', [S_TMA3, 'wp-multifidus']),
        ('action', [], 'Duỗi và nghiêng cột sống sang bên.', 'Extends the vertebral column and flexes it laterally.', [S_OS, 'wp-multifidus']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống.', 'Posterior rami of the spinal nerves.', [S_TMA3, 'wp-multifidus']),
    ],
    'rotatores': [
        ('origin', ['vertebra_t6.transverse_process'], 'Nguyên ủy: mỏm ngang đốt sống.', 'Origin: transverse process of a vertebra.', [S_TMA3, 'wp-rotatores']),
        ('insertion', ['vertebra_t5.lamina', 'vertebra_t5.spinous_process'], 'Bám tận: mảnh và mỏm gai đốt sống ở trên.', 'Insertion: lamina and spinous process of the vertebra above.', [S_TMA3, 'wp-rotatores']),
        ('action', [], 'Có nhiều thụ thể cảm giác bản thể, giúp nhận biết vị trí của các đốt sống.', 'Rich in proprioceptors: they sense the position of the vertebrae.', [S_TMA3, 'wp-rotatores']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống.', 'Posterior rami of the spinal nerves.', [S_TMA3, 'wp-rotatores']),
    ],
    'interspinales': [
        ('origin', ['vertebra_l3.spinous_process'], 'Nguyên ủy: mỏm gai một đốt sống.', 'Origin: the spinous process of one vertebra.', ['uams-back-muscles', 'luc-back-muscles', 'wp-interspinales']),
        ('insertion', ['vertebra_l2.spinous_process'], 'Bám tận: mỏm gai đốt sống ngay trên.', 'Insertion: the spinous process of the vertebra just above.', ['uams-back-muscles', 'luc-back-muscles', 'wp-interspinales']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống.', 'Posterior rami of the spinal nerves.', ['uams-back-muscles', 'luc-back-muscles', 'wp-interspinales']),
        ('action', [], 'Giữ vững cột sống.', 'Stabilise the vertebral column.', [S_TMA3, S_OS]),
    ],
    'intertransversarii': [
        ('origin', ['vertebra_l3.transverse_process'], 'Nguyên ủy: mỏm ngang một đốt sống.', 'Origin: the transverse process of one vertebra.', ['uams-back-muscles', 'luc-back-muscles', 'wp-intertransversarii']),
        ('insertion', ['vertebra_l2.transverse_process'], 'Bám tận: mỏm ngang đốt sống ngay trên.', 'Insertion: the transverse process of the vertebra just above.', ['uams-back-muscles', 'luc-back-muscles', 'wp-intertransversarii']),
        ('nerve', [], 'Các nhánh của thần kinh gai sống.', 'Rami of the spinal nerves.', ['uams-back-muscles', 'luc-back-muscles', 'wp-intertransversarii']),
        ('action', [], 'Giữ vững cột sống.', 'Stabilise the vertebral column.', [S_TMA3, S_OS, 'wp-intertransversarii']),
    ],
    'levatores_costarum': [
        ('origin', ['vertebra_c7.transverse_process', 'vertebra_t6.transverse_process', 'vertebra_t11.transverse_process'], 'Nguyên ủy: mỏm ngang các đốt sống từ cổ VII đến ngực XI.', 'Origin: transverse processes of C7 to T11.', [S_TMA3, 'wp-levatores-costarum']),
        ('insertion', ['rib_7_r', 'rib_12_r'], 'Bám tận: xương sườn ngay bên dưới.', 'Insertion: the rib just below.', [S_TMA3, 'wp-levatores-costarum']),
        ('action', [], 'Nâng các xương sườn.', 'Elevate the ribs.', [S_TMA3, 'wp-levatores-costarum']),
        ('nerve', [], 'Nhánh sau các thần kinh gai sống cùng đoạn.', 'Posterior rami of the spinal nerves at the same levels.', ['wp-levatores-costarum', 'uams-thorax-muscles', 'kh-levatores-costarum']),
    ],
    'external_intercostals': [
        ('origin', ['rib_5_r'], 'Nguyên ủy: bờ dưới một xương sườn.', 'Origin: the lower border of a rib.', [S_TMAT, 'wp-external-intercostal', 'uams-thorax-muscles', 'kh-intercostal-muscles']),
        ('insertion', ['rib_6_r'], 'Bám tận: bờ trên xương sườn ngay dưới.', 'Insertion: the upper border of the rib below.', [S_TMAT, 'wp-external-intercostal', 'uams-thorax-muscles', 'kh-intercostal-muscles']),
        ('action', [], 'Nâng các xương sườn khi hít vào.', 'Elevate the ribs during inspiration.', [S_TMAT, 'wp-external-intercostal', S_OS]),
        ('nerve', [], 'Các thần kinh gian sườn.', 'Intercostal nerves.', [S_TMAT, 'wp-external-intercostal']),
    ],
    'internal_intercostals': [
        ('origin', ['rib_5_r.costal_groove'], 'Nguyên ủy: rãnh sườn của một xương sườn.', 'Origin: the costal groove of a rib.', [S_TMAT, 'wp-internal-intercostal', 'kh-intercostal-muscles']),
        ('insertion', ['rib_6_r'], 'Bám tận: bờ trên xương sườn ngay dưới.', 'Insertion: the upper border of the rib below.', [S_TMAT, 'wp-internal-intercostal', 'kh-intercostal-muscles']),
        ('course', [], 'Nằm sâu dưới các cơ gian sườn ngoài; các thớ cơ chạy chéo theo hướng ngược lại.', 'Deep to the external intercostals, with fibres running in the opposite direction.', [S_TMAT, 'wp-internal-intercostal']),
        ('action', [], 'Giữ vững các xương sườn khi thở bình thường.', 'Stabilise the ribs during quiet breathing.', [S_TMAT, 'wp-internal-intercostal']),
        ('nerve', [], 'Các thần kinh gian sườn.', 'Intercostal nerves.', [S_TMAT, 'wp-internal-intercostal']),
    ],
    'innermost_intercostals': [
        ('origin', ['rib_5_r.costal_groove'], 'Nguyên ủy: rãnh sườn của một xương sườn.', 'Origin: the costal groove of a rib.', [S_TMAT, 'kh-intercostal-muscles']),
        ('insertion', ['rib_6_r'], 'Bám tận: bờ trên xương sườn ngay dưới.', 'Insertion: the upper border of the rib below.', [S_TMAT, 'wp-innermost-intercostal', 'kh-intercostal-muscles']),
        ('course', [], 'Lớp trong cùng của thành ngực, sâu hơn bó mạch thần kinh gian sườn.', 'The deepest layer of the thoracic wall, deep to the intercostal nerves and vessels.', [S_TMAT, 'wp-innermost-intercostal']),
        ('action', [], 'Hạ các xương sườn khi thở ra.', 'Depress the ribs during expiration.', [S_TMAT, 'wp-innermost-intercostal']),
        ('nerve', [], 'Các thần kinh gian sườn.', 'Intercostal nerves.', [S_TMAT, 'wp-innermost-intercostal']),
    ],
    'transversus_thoracis': [
        ('origin', ['sternum_body', 'xiphoid_process'], 'Nguyên ủy: mặt sau phần dưới xương ức và mỏm mũi kiếm.', 'Origin: the posterior surface of the lower part of the sternum and the xiphoid process.', [S_TMAT, 'wp-transversus-thoracis']),
        ('insertion', ['cartilage.costal_2_r', 'cartilage.costal_6_r'], 'Bám tận: các sụn sườn II đến VI.', 'Insertion: costal cartilages 2 to 6.', [S_TMAT, 'wp-transversus-thoracis']),
        ('action', [], 'Hạ các xương sườn.', 'Depresses the ribs.', [S_TMAT, 'wp-transversus-thoracis']),
        ('nerve', [], 'Các thần kinh gian sườn.', 'Intercostal nerves.', [S_TMAT, 'wp-transversus-thoracis']),
    ],
    'subcostales': [
        ('origin', ['rib_6.body', 'rib_9.body'], 'Nguyên ủy: mặt trong một xương sườn dưới.', 'Origin: the internal surface of a lower rib.', [S_TMAT, 'wp-subcostales']),
        ('insertion', ['rib_8.angle', 'rib_11.angle'], 'Bám tận: xương sườn thứ hai hoặc thứ ba bên dưới.', 'Insertion: the second or third rib below.', [S_TMAT, 'wp-subcostales']),
        ('course', [], 'Các bó cơ mỏng ở mặt trong thành ngực sau, rõ nhất ở phần dưới lồng ngực.', 'Thin slips on the internal surface of the posterior thoracic wall, best developed in the lower part of the thorax.', [S_TMAT, 'wp-subcostales']),
        ('action', [], 'Hạ các xương sườn khi thở ra.', 'Depress the ribs during expiration.', [S_TMAT, 'wp-subcostales']),
        ('nerve', [], 'Các thần kinh gian sườn.', 'Intercostal nerves.', [S_TMAT, 'uams-thorax-muscles', 'elsevier-subcostal-muscles']),
    ],
    'diaphragm': [
        ('origin', ['xiphoid_process', 'cartilage.costal_7_r', 'rib_12_r', 'vertebra_l1', 'vertebra_l2', 'vertebra_l3'],
         'Nguyên ủy: mỏm mũi kiếm, mặt trong 6 xương sườn dưới và sụn sườn, thân đốt sống thắt lưng (cột trụ phải tới L3, cột trụ trái tới L2).',
         'Origin: the xiphoid process, the internal surfaces of the lower six ribs and their cartilages, and the bodies of the lumbar vertebrae (right crus to L3, left crus to L2).', [S_TMAD, 'wp-diaphragm']),
        ('insertion', [], 'Bám tận: trung tâm gân.', 'Insertion: central tendon.', [S_TMAD, 'wp-diaphragm']),
        ('action', [], 'Cơ hô hấp chính: co lại và hạ xuống khi hít vào.', 'The principal muscle of respiration: it contracts and flattens during inspiration.', [S_TMAD, 'wp-diaphragm']),
        ('nerve', [], 'Thần kinh hoành.', 'Phrenic nerve.', [S_TMAD, 'wp-diaphragm']),
    ],
    'rectus_abdominis': [
        # (the book, p. 63: it arises above and ends on the pubis; the other texts name the same places the other way round)
        ('origin', ['xiphoid_process', 'cartilage.costal_5_r', 'cartilage.costal_6_r', 'cartilage.costal_7_r'], 'Nguyên ủy: mặt trước mỏm mũi kiếm và các sụn sườn V đến VII.', 'Origin: the anterior surface of the xiphoid process and costal cartilages 5 to 7.', [S_VTT, S_DUKE, 'wp-rectus-abdominis']),
        ('insertion', ['hip_bone.pubic_crest', 'joint.pubic_symphysis'], 'Bám tận: xương mu, ở mào mu và khớp mu.', 'Insertion: pubis, at the pubic crest and pubic symphysis.', [S_VTT, S_DUKE, 'wp-rectus-abdominis']),
        ('action', [], 'Gấp thân (gấp cột sống thắt lưng).', 'Flexes the trunk (lumbar spine).', [S_DUKE, 'wp-rectus-abdominis', S_OS]),
        ('nerve', [], 'Các thần kinh gian sườn VII đến XI và thần kinh dưới sườn.', 'Intercostal nerves 7 to 11 and the subcostal nerve.', [S_DUKE, 'wp-rectus-abdominis']),
    ],
    'rectus_sheath': [
        ('course', ['hip_bone.pubic_crest', 'xiphoid_process'], 'Bao xơ bọc cơ thẳng bụng, do cân các cơ bụng rộng tạo nên. Lá trước phủ suốt chiều dài cơ; lá sau chỉ có ở trên đường cung (khoảng giữa rốn và xương mu), dưới đó cơ nằm trên mạc ngang.',
         'The fibrous sheath around rectus abdominis, formed by the aponeuroses of the flat abdominal muscles. The anterior layer covers the whole muscle; the posterior layer is present only above the arcuate line (about midway between the umbilicus and the pubis), below which the muscle lies on the transversalis fascia.', ['wp-arcuate-line', 'radiopaedia-arcuate-line']),
    ],
    'pyramidalis': [
        ('origin', ['hip_bone.pubic_crest'], 'Nguyên ủy: mào mu, trước cơ thẳng bụng.', 'Origin: pubic crest, in front of rectus abdominis.', [S_DUKE, 'wp-pyramidalis']),
        ('insertion', [], 'Bám tận: đường trắng.', 'Insertion: linea alba.', [S_DUKE, 'wp-pyramidalis']),
        ('action', [], 'Làm căng đường trắng.', 'Tenses the linea alba.', [S_DUKE, 'wp-pyramidalis']),
        ('nerve', [], 'Thần kinh dưới sườn.', 'Subcostal nerve.', [S_DUKE, 'wp-pyramidalis']),
    ],
    'external_oblique': [
        ('origin', ['rib_5_r', 'rib_12_r'], 'Nguyên ủy: mặt ngoài 8 xương sườn dưới.', 'Origin: the external surfaces of the lower eight ribs.', [S_DUKE, 'wp-external-oblique']),
        ('insertion', ['hip_bone.iliac_crest', 'hip_bone.anterior_superior_iliac_spine', 'hip_bone.pubic_tubercle', 'hip_bone.pubic_crest'],
         'Bám tận: đường trắng, mào mu và củ mu, gai chậu trước trên và mào chậu.', 'Insertion: linea alba, pubic crest and tubercle, anterior superior iliac spine and iliac crest.', [S_DUKE, 'wp-external-oblique']),
        ('action', [], 'Gấp thân.', 'Flexes the trunk.', [S_DUKE, 'wp-external-oblique']),
        ('nerve', [], 'Các thần kinh gian sườn VII đến XI và thần kinh dưới sườn.', 'Intercostal nerves 7 to 11 and the subcostal nerve.', [S_DUKE, 'wp-external-oblique']),
    ],
    'inguinal_ligament': [
        ('course', ['hip_bone.anterior_superior_iliac_spine', 'hip_bone.pubic_tubercle'], 'Đi từ gai chậu trước trên tới củ mu; do bờ dưới cân cơ chéo bụng ngoài tạo nên.', 'Extends from the anterior superior iliac spine to the pubic tubercle; formed by the lower border of the aponeurosis of external oblique.', [S_DUKE, 'wp-inguinal-ligament']),
    ],
    'internal_oblique': [
        ('origin', ['hip_bone.iliac_crest'], 'Nguyên ủy: mạc ngực thắt lưng, mào chậu và dây chằng bẹn.', 'Origin: thoracolumbar fascia, iliac crest and inguinal ligament.', [S_DUKE, 'wp-internal-oblique']),
        ('insertion', ['rib_10_r', 'rib_11_r', 'rib_12_r', 'hip_bone.pubic_crest', 'hip_bone.pecten_pubis'], 'Bám tận: các xương sườn dưới, đường trắng, mào mu và đường lược xương mu.', 'Insertion: the lowest ribs, linea alba, pubic crest and pecten pubis.', [S_DUKE, 'wp-internal-oblique']),
        ('action', [], 'Nghiêng thân sang bên.', 'Flexes the trunk laterally.', [S_DUKE, S_OS]),
        ('nerve', [], 'Các thần kinh gian sườn dưới, thần kinh dưới sườn, thần kinh chậu hạ vị và chậu bẹn.', 'Lower intercostal, subcostal, iliohypogastric and ilio-inguinal nerves.', [S_DUKE, 'wp-internal-oblique']),
    ],
    'cremaster': [
        ('origin', [], 'Nguyên ủy: cơ chéo bụng trong.', 'Origin: internal oblique.', ['wp-cremaster', 'radiopaedia-cremaster']),
        ('insertion', [], 'Bám tận: các quai cơ bao quanh thừng tinh, xuống tới tinh hoàn (lớp bao tinh hoàn).', 'Insertion: loops around the spermatic cord, down to the testis (tunica vaginalis).', ['wp-cremaster', 'uams-abdomen-muscles']),
        ('action', [], 'Kéo tinh hoàn lên (điều hòa nhiệt độ).', 'Elevates the testis (temperature regulation).', ['wp-cremaster', 'radiopaedia-cremaster']),
        ('nerve', [], 'Nhánh sinh dục của thần kinh sinh dục đùi.', 'Genital branch of the genitofemoral nerve.', ['wp-cremaster', 'radiopaedia-cremaster']),
    ],
    'transversus_abdominis': [
        ('origin', ['cartilage.costal_7_r', 'rib_12_r', 'hip_bone.iliac_crest'], 'Nguyên ủy: sụn 6 xương sườn dưới, mạc ngực thắt lưng, mào chậu và dây chằng bẹn.', 'Origin: cartilages of the lower six ribs, thoracolumbar fascia, iliac crest and inguinal ligament.', [S_DUKE, 'wp-transversus-abdominis']),
        ('insertion', ['hip_bone.pubic_crest', 'hip_bone.pecten_pubis'], 'Bám tận: đường trắng, mào mu và đường lược xương mu.', 'Insertion: linea alba, pubic crest and pecten pubis.', [S_DUKE, 'wp-transversus-abdominis']),
        ('action', [], 'Ép các tạng trong ổ bụng.', 'Compresses the abdominal contents.', [S_OS, 'wp-transversus-abdominis']),
        ('nerve', [], 'Các thần kinh gian sườn dưới, thần kinh dưới sườn, thần kinh chậu hạ vị và chậu bẹn.', 'Lower intercostal, subcostal, iliohypogastric and ilio-inguinal nerves.', [S_DUKE, 'wp-transversus-abdominis']),
    ],
    'linea_alba': [
        ('course', ['xiphoid_process', 'joint.pubic_symphysis'], 'Dải xơ ở đường giữa thành bụng, từ mỏm mũi kiếm tới khớp mu; do cân của ba cơ bụng rộng ở hai bên đan vào nhau tạo nên.', 'A fibrous band in the midline of the abdominal wall, from the xiphoid process to the pubic symphysis, formed by the interlacing aponeuroses of the three flat abdominal muscles of the two sides.', [S_DUKE, 'wp-linea-alba']),
    ],
    'quadratus_lumborum': [
        ('origin', ['hip_bone.iliac_crest'], 'Nguyên ủy: phần sau mào chậu.', 'Origin: the posterior part of the iliac crest.', ['physiopedia-quadratus-lumborum', 'wp-quadratus-lumborum']),
        ('insertion', ['rib_12_r', 'vertebra_l1.transverse_process', 'vertebra_l2.transverse_process', 'vertebra_l3.transverse_process', 'vertebra_l4.transverse_process'], 'Bám tận: bờ dưới xương sườn XII và mỏm ngang các đốt sống thắt lưng.', 'Insertion: lower border of rib 12 and the transverse processes of the lumbar vertebrae.', ['physiopedia-quadratus-lumborum', 'wp-quadratus-lumborum']),
        ('action', [], 'Nghiêng cột sống sang bên.', 'Flexes the vertebral column laterally.', ['physiopedia-quadratus-lumborum', 'wp-quadratus-lumborum', S_OS]),
        ('nerve', [], 'Thần kinh dưới sườn và nhánh trước các thần kinh thắt lưng trên.', 'Subcostal nerve and anterior rami of the upper lumbar nerves.', ['physiopedia-quadratus-lumborum', 'wp-quadratus-lumborum']),
    ],
    'levator_ani': [
        ('origin', ['hip_bone.pubis', 'hip_bone.ischial_spine'], 'Nguyên ủy: mặt sau thân xương mu, cung gân cơ nâng hậu môn (trên mạc cơ bịt trong) và gai ngồi.', 'Origin: the posterior surface of the body of the pubis, the tendinous arch of levator ani (on the obturator fascia) and the ischial spine.', [S_TMAP, 'wp-levator-ani']),
        ('insertion', ['coccyx'], 'Bám tận: xương cụt, trung tâm gân đáy chậu (còn gọi là thể đáy chậu), dây chằng hậu môn cụt và cơ bên đối diện ở đường giữa.', 'Insertion: the coccyx, the perineal body, the anococcygeal ligament and the muscle of the opposite side in the midline.', [S_TMAP, 'wp-levator-ani']),
        ('action', [], 'Nâng đỡ các tạng trong chậu hông.', 'Supports the pelvic organs.', [S_TMAP, 'wp-levator-ani']),
        ('nerve', [], 'Thần kinh cơ nâng hậu môn (S4) và nhánh của thần kinh thẹn.', 'Nerve to levator ani (S4) and branches of the pudendal nerve.', [S_TMAP, 'wp-levator-ani']),
    ],
    'coccygeus': [
        ('origin', ['hip_bone.ischial_spine'], 'Nguyên ủy: gai ngồi.', 'Origin: the ischial spine.', [S_TMAP, 'wp-coccygeus']),
        ('insertion', ['sacrum', 'coccyx'], 'Bám tận: đầu dưới xương cùng và bờ xương cụt.', 'Insertion: the lower end of the sacrum and the border of the coccyx.', [S_TMAP, 'wp-coccygeus']),
        ('action', [], 'Kéo xương cụt ra trước.', 'Pulls the coccyx forwards.', [S_TMAP, 'wp-coccygeus']),
        ('nerve', [], 'Nhánh trước các thần kinh cùng IV và V.', 'Anterior rami of S4 and S5.', [S_TMAP, 'wp-coccygeus']),
    ],
    'bulbospongiosus': [
        ('origin', [], 'Nguyên ủy: trung tâm gân đáy chậu (còn gọi là thể đáy chậu) và đường đan giữa trên hành dương vật.', 'Origin: the perineal body and the midline raphe on the bulb of the penis.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('insertion', [], 'Bám tận: vật xốp (mặt trên) và màng đáy chậu.', 'Insertion: the corpus spongiosum (upper surface) and the perineal membrane.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('action', [], 'Ép hành dương vật để tống những giọt nước tiểu và tinh dịch cuối cùng ra ngoài.', 'Compresses the bulb of the penis, expelling the last drops of urine and semen.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('nerve', [], 'Thần kinh thẹn.', 'Pudendal nerve.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
    ],
    'ischiocavernosus': [
        ('origin', ['hip_bone.ischiopubic_ramus', 'hip_bone.ischial_tuberosity'], 'Nguyên ủy: ngành xương ngồi.', 'Origin: the ischial ramus.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('insertion', [], 'Bám tận: trụ dương vật.', 'Insertion: the crus of the penis.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('action', [], 'Ép trụ dương vật (vật hang).', 'Compresses the crus of the penis (corpus cavernosum).', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('nerve', [], 'Thần kinh thẹn.', 'Pudendal nerve.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
    ],
    'superficial_transverse_perineal': [
        ('origin', ['hip_bone.ischiopubic_ramus'], 'Nguyên ủy: ngành xương ngồi.', 'Origin: the ischial ramus.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('insertion', [], 'Bám tận: trung tâm gân đáy chậu (còn gọi là thể đáy chậu).', 'Insertion: the perineal body.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('action', [], 'Giữ vững trung tâm gân đáy chậu.', 'Stabilises the perineal body.', ['luc-pelvis-muscles', 'elsevier-superficial-transverse-perineal']),
        ('nerve', [], 'Thần kinh thẹn.', 'Pudendal nerve.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
    ],
    'deep_transverse_perineal': [
        ('origin', ['hip_bone.ischiopubic_ramus'], 'Nguyên ủy: ngành xương ngồi.', 'Origin: the ischial ramus.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('insertion', [], 'Bám tận: trung tâm gân đáy chậu (còn gọi là thể đáy chậu).', 'Insertion: the perineal body.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('action', [], 'Giữ vững trung tâm gân đáy chậu.', 'Supports the perineal body.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('nerve', [], 'Thần kinh thẹn.', 'Pudendal nerve.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
    ],
    'external_urethral_sphincter': [
        ('origin', ['hip_bone.ischiopubic_ramus'], 'Nguyên ủy: chỗ nối giữa ngành dưới xương mu và ngành xương ngồi.', 'Origin: the junction of the inferior pubic ramus and the ischial ramus.', ['luc-pelvis-muscles', 'wp-external-urethral-sphincter', 'dartmouth-bha-38']),
        ('insertion', [], 'Bám tận: các thớ cơ đi vòng quanh niệu đạo màng và hợp với các thớ bên đối diện ở đường giữa.', 'Insertion: its fibres encircle the membranous urethra and unite with those of the opposite side in the midline.', ['luc-pelvis-muscles', 'dartmouth-bha-38']),
        ('action', [], 'Thắt niệu đạo màng.', 'Constricts the membranous urethra.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
        ('nerve', [], 'Thần kinh thẹn.', 'Pudendal nerve.', ['dartmouth-bha-38', 'ttuhsc-perineum']),
    ],
    'external_anal_sphincter': [
        ('origin', ['coccyx'], 'Nguyên ủy: đỉnh xương cụt và dây chằng hậu môn cụt.', 'Origin: the tip of the coccyx and the anococcygeal ligament.', ['elsevier-external-anal-sphincter', 'wp-external-anal-sphincter', 'luc-pelvis-muscles']),
        ('insertion', [], 'Bám tận: trung tâm gân đáy chậu (còn gọi là thể đáy chậu).', 'Insertion: the perineal body.', ['elsevier-external-anal-sphincter', 'wp-external-anal-sphincter', 'luc-pelvis-muscles']),
        ('course', [], 'Vòng cơ quanh ống hậu môn.', 'A ring of muscle around the anal canal.', ['elsevier-external-anal-sphincter', 'wp-external-anal-sphincter']),
        ('action', [], 'Đóng ống hậu môn; luôn co nhẹ khi nghỉ.', 'Keeps the anal canal closed; it is slightly contracted at rest.', ['elsevier-external-anal-sphincter', 'wp-external-anal-sphincter']),
        ('nerve', [], 'Thần kinh hậu môn dưới (nhánh của thần kinh thẹn).', 'Inferior anal nerves (branches of the pudendal nerve).', ['elsevier-external-anal-sphincter', 'wp-external-anal-sphincter']),
    ],
}

# ---- blood supply (person 2026-12-18: every muscle card shows its blood supply). Muscle-table sources: UAMS
# Human Structure muscle tables (back, thorax, abdomen), Loyola LUMEN muscle tables (back, pelvis and perineum),
# StatPearls, Wikipedia, Physiopedia, Kenhub, Elsevier. Worded at the level the listed sources share; where one
# lists more vessels than the other, only the shared vessels are named ("..., among others" / "... cùng các nhánh
# lân cận" says the list is not complete).
SOURCES.update({
    'uams-back-muscles': ('Muscles of the back region (UAMS Human Structure anatomy tables)', 'uams', 'https://medicine.uams.edu/neurobiology/education/medical-school-courses/human-structure-module/anatomy-tables/muscle-tables/muscles-of-the-back-region/'),
    'uams-thorax-muscles': ('Muscles of the thorax (UAMS Human Structure anatomy tables)', 'uams', 'https://medicine.uams.edu/neurobiology/education/medical-school-courses/human-structure-module/anatomy-tables/muscle-tables/muscles-of-the-thorax'),
    'uams-abdomen-muscles': ('Muscles of the abdominal region (UAMS Human Structure anatomy tables)', 'uams', 'https://medicine.uams.edu/neurobiology/education/medical-school-courses/human-structure-module/anatomy-tables/muscle-tables/muscles-of-the-abdominal-region/'),
    'luc-back-muscles': ('Back muscle table (Loyola University Chicago, LUMEN gross anatomy)', 'loyola', 'https://www.stritch.luc.edu/lumen/meded/grossanatomy/homepage/muscletables/backmuscletable.pdf'),
    'luc-pelvis-muscles': ('Pelvis and perineum muscle table (Loyola University Chicago, LUMEN gross anatomy)', 'loyola', 'https://stritch.luc.edu/lumen/meded/grossanatomy/homepage/muscletables/pelvismuscletable.pdf'),
    'sp-back-muscles': ('Anatomy, back, muscles (StatPearls)', 'statpearls', 'https://www.statpearls.com/point-of-care/32133'),
    'sp-deep-back-muscles': ('Anatomy, back, muscles: deep (intrinsic) muscles (StatPearls, NBK537074)', 'statpearls', 'https://www.statpearls.com/point-of-care/34466'),
    'sp-abdominal-wall': ('Anatomy, abdomen and pelvis: anterolateral abdominal wall (StatPearls)', 'statpearls', 'https://www.statpearls.com/point-of-care/32104'),
    'sp-levator-ani': ('Anatomy, abdomen and pelvis: levator ani muscle (StatPearls)', 'statpearls', 'https://www.statpearls.com/articlelibrary/viewarticle/24225/'),
    'sp-pelvic-floor': ('Anatomy, abdomen and pelvis: pelvic floor (StatPearls)', 'statpearls', 'https://www.statpearls.com/point-of-care/18687'),
    'physiopedia-levator-scapulae': ('Levator scapulae (Physiopedia)', 'physiopedia', 'https://www.physio-pedia.com/Levator_Scapulae'),
    'physiopedia-rectus-abdominis': ('Rectus abdominis (Physiopedia)', 'physiopedia', 'https://www.physio-pedia.com/Rectus_Abdominis'),
    'physiopedia-transversus-abdominis': ('Transversus abdominis (Physiopedia)', 'physiopedia', 'https://www.physio-pedia.com/Transversus_Abdominis'),
    'kh-intercostal-muscles': ('Intercostal muscles (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/intercostal-muscles'),
    'kh-transversus-thoracis': ('Transversus thoracis muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/transversus-thoracis-muscle'),
    'kh-levatores-costarum': ('Levatores costarum muscles (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/levatores-costarum-muscles'),
    'kh-coccygeus': ('Coccygeus muscle (Kenhub)', 'kenhub', 'https://www.kenhub.com/en/library/anatomy/coccygeus-muscle'),
    'elsevier-subcostal-muscles': ('Subcostal muscles (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/muscles-of-thorax/subcostal-muscles/19306'),
    'elsevier-superficial-transverse-perineal': ('Superficial transverse perineal muscle (Elsevier Complete Anatomy)', 'elsevier', 'https://www.elsevier.com/resources/anatomy/muscular-system/perineal-muscles/superficial-transverse-perineal-muscle/24394'),
    'wp-external-urethral-sphincter': ('External sphincter muscle of male urethra (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/External_sphincter_muscle_of_male_urethra'),
    'wp-perineal-artery': ('Perineal artery (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Perineal_artery'),
    'wp-inferior-rectal-artery': ('Inferior rectal artery (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Inferior_rectal_artery'),
    'wp-bulbospongiosus': ('Bulbospongiosus muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Bulbospongiosus_muscle'),
    'wp-ischiocavernosus': ('Ischiocavernosus muscle (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/Ischiocavernosus_muscle'),
})
_SEG = ('Các động mạch đốt đoạn ở từng đoạn (động mạch cổ sâu, các động mạch gian sườn sau, động mạch dưới sườn và các động mạch thắt lưng).',
        'The segmental arteries at each level (deep cervical, posterior intercostal, subcostal and lumbar arteries).',
        ['uams-back-muscles', 'sp-deep-back-muscles', 'physiopedia-semispinalis'])
_SPLEN = ('Các nhánh của động mạch cổ sâu, cùng các nhánh lân cận.', 'Branches of the deep cervical artery, among others.', ['uams-back-muscles', 'luc-back-muscles'])
_ICA = ('Các động mạch gian sườn.', 'The intercostal arteries.')
_WALL = ('Các động mạch của thành bụng (các động mạch gian sườn dưới và thắt lưng, động mạch thượng vị trên và dưới, động mạch mũ chậu sâu).',
         'The arteries of the abdominal wall (lower intercostal and lumbar arteries, superior and inferior epigastric arteries, deep circumflex iliac artery).')
_PER = ('Động mạch đáy chậu (nhánh của động mạch thẹn trong).', 'The perineal artery (a branch of the internal pudendal artery).')
BLOOD = {
    'trapezius': ('Động mạch ngang cổ.', 'The transverse cervical artery.', ['sp-back-muscles', 'uams-back-muscles', 'luc-back-muscles']),
    'latissimus_dorsi': ('Động mạch ngực lưng.', 'The thoracodorsal artery.', ['sp-back-muscles', 'uams-back-muscles', 'luc-back-muscles']),
    'rhomboid_major': ('Động mạch vai sau.', 'The dorsal scapular artery.', ['sp-back-muscles', 'uams-back-muscles']),
    'rhomboid_minor': ('Động mạch vai sau.', 'The dorsal scapular artery.', ['sp-back-muscles', 'uams-back-muscles']),
    'levator_scapulae': ('Động mạch vai sau.', 'The dorsal scapular artery.', ['uams-back-muscles', 'physiopedia-levator-scapulae', 'luc-back-muscles']),
    'serratus_posterior_superior': ('Các động mạch gian sườn sau.', 'The posterior intercostal arteries.', ['uams-back-muscles', 'luc-back-muscles']),
    'serratus_posterior_inferior': ('Các động mạch gian sườn sau, cùng các nhánh lân cận.', 'The posterior intercostal arteries, among others.', ['uams-back-muscles', 'luc-back-muscles']),
    'splenius_capitis': _SPLEN, 'splenius_cervicis': _SPLEN,
    'iliocostalis': _SEG, 'longissimus': _SEG, 'spinalis': _SEG, 'semispinalis': _SEG, 'multifidus': _SEG,
    'rotatores': _SEG, 'interspinales': _SEG, 'intertransversarii': _SEG,
    'levatores_costarum': ('Các động mạch gian sườn sau.', 'The posterior intercostal arteries.', ['uams-thorax-muscles', 'kh-levatores-costarum']),
    'external_intercostals': _ICA + (['uams-thorax-muscles', 'wp-external-intercostal', 'kh-intercostal-muscles'],),
    'internal_intercostals': _ICA + (['uams-thorax-muscles', 'wp-internal-intercostal', 'kh-intercostal-muscles'],),
    'innermost_intercostals': _ICA + (['uams-thorax-muscles', 'wp-innermost-intercostal', 'kh-intercostal-muscles'],),
    'subcostales': _ICA + (['uams-thorax-muscles', 'elsevier-subcostal-muscles'],),
    'transversus_thoracis': ('Động mạch ngực trong.', 'The internal thoracic artery.', ['uams-thorax-muscles', 'kh-transversus-thoracis']),
    'diaphragm': ('Động mạch hoành trên, động mạch hoành dưới và động mạch cơ hoành.', 'The superior and inferior phrenic arteries and the musculophrenic artery.', ['uams-thorax-muscles', 'wp-diaphragm', 'uams-abdomen-muscles']),
    'rectus_abdominis': ('Động mạch thượng vị trên và động mạch thượng vị dưới.', 'The superior and inferior epigastric arteries.', ['wp-rectus-abdominis', 'physiopedia-rectus-abdominis', 'uams-abdomen-muscles']),
    'pyramidalis': ('Động mạch thượng vị dưới.', 'The inferior epigastric artery.', ['wp-pyramidalis', 'uams-abdomen-muscles']),
    'external_oblique': _WALL + (['uams-abdomen-muscles', 'sp-abdominal-wall'],),
    'internal_oblique': _WALL + (['uams-abdomen-muscles', 'sp-abdominal-wall'],),
    'transversus_abdominis': _WALL + (['uams-abdomen-muscles', 'sp-abdominal-wall', 'physiopedia-transversus-abdominis'],),
    'cremaster': ('Động mạch cơ bìu (nhánh của động mạch thượng vị dưới).', 'The cremasteric artery (a branch of the inferior epigastric artery).', ['wp-cremaster', 'uams-abdomen-muscles', 'luc-pelvis-muscles']),
    'quadratus_lumborum': ('Các động mạch thắt lưng và các nhánh lân cận.', 'The lumbar arteries, among others.', ['wp-quadratus-lumborum', 'uams-abdomen-muscles']),
    'levator_ani': ('Các nhánh của động mạch mông dưới và động mạch thẹn trong.', 'Branches of the inferior gluteal and internal pudendal arteries.', ['luc-pelvis-muscles', 'sp-levator-ani']),
    'coccygeus': ('Các nhánh của động mạch mông dưới và các nhánh lân cận.', 'Branches of the inferior gluteal artery, among others.', ['luc-pelvis-muscles', 'kh-coccygeus']),
    'bulbospongiosus': _PER + (['luc-pelvis-muscles', 'wp-bulbospongiosus', 'wp-perineal-artery'],),
    'ischiocavernosus': _PER + (['luc-pelvis-muscles', 'wp-ischiocavernosus', 'wp-perineal-artery'],),
    'superficial_transverse_perineal': _PER + (['luc-pelvis-muscles', 'wp-perineal-artery', 'elsevier-superficial-transverse-perineal'],),
    'deep_transverse_perineal': _PER + (['luc-pelvis-muscles', 'wp-perineal-artery'],),
    'external_urethral_sphincter': ('Các nhánh của động mạch thẹn trong.', 'Branches of the internal pudendal artery.', ['luc-pelvis-muscles', 'sp-pelvic-floor']),
    'external_anal_sphincter': ('Động mạch trực tràng dưới.', 'The inferior rectal artery.', ['luc-pelvis-muscles', 'wp-inferior-rectal-artery']),
}
for _m, (_vi, _en, _src) in BLOOD.items():
    F[_m].append(('blood', [], 'Mạch máu: ' + _vi[0].lower() + _vi[1:], 'Blood supply: ' + _en[0].lower() + _en[1:], _src))

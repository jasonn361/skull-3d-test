"""Trunk muscles (phase H, 2026-12-18, thread "Add trunk muscles"): part id <- Z-Anatomy object name(s)
(collection '4: Muscular system'), right side; the left side is built from the same names with '.l'.
Split with the other muscle threads by textbook chapter: back muscles (TA Musculi dorsi, incl. trapezius,
latissimus dorsi, rhomboids, levator scapulae, splenius, erector spinae, transversospinales; the suboccipital muscles go with the neck as TA98 groups them), thorax wall, abdomen, pelvic floor. The axilla walls (pectoralis major/minor, subclavius,
serratus anterior) go with the arm (VTT teaches them in vùng nách); TA neck muscles go with head and neck.
Z-Anatomy lacks semispinalis capitis (taken from BodyParts3D) and subcostales, rectus sheath, cremaster and the
perineal muscles other than the external anal sphincter (built from sources): tools/trunk_muscles/supplement.py
writes them into a copy of the blend (default /tmp/za/trunk_plus.blend), which run_all.sh then reads."""
_R = [
    # back, superficial (spinohumeral / spinoscapular)
    ('trapezius', ['Descending part of trapezius muscle', 'Transverse part of trapezius muscle', 'Ascending part of trapezius muscle']),
    ('latissimus_dorsi', ['Latissimus dorsi muscle']),
    ('rhomboid_major', ['Rhomboid major muscle']),
    ('rhomboid_minor', ['Rhomboid minor muscle']),
    ('levator_scapulae', ['Levator scapulae']),
    # back, intermediate (spinocostal)
    ('serratus_posterior_superior', ['Serratus posterior superior muscle']),
    ('serratus_posterior_inferior', ['Serratus posterior inferior muscle']),
    # back, deep (intrinsic)
    ('splenius_capitis', ['Splenius capitis muscle']),
    ('splenius_cervicis', ['Splenius colli muscle']),
    ('iliocostalis', ['Iliocostalis lumborum muscle', 'Iliocostalis thoracis muscle', 'Iliocostalis colli muscle']),
    ('longissimus', ['Longissimus thoracis muscle', 'Longissimus colli muscle', 'Longissimus capitis muscle']),
    ('spinalis', ['Spinalis thoracis muscle', 'Spinalis colli muscle', 'Spinalis capitis muscle']),
    ('semispinalis', ['Semispinalis thoracis muscle', 'Semispinalis colli muscle', 'Semispinalis capitis muscle']),
    ('multifidus', ['Multifidus lumborum muscle', 'Multifidus thoracis muscle', 'Multifidus colli muscle']),
    ('rotatores', ['Rotatores']),
    ('interspinales', ['Interspinales lumborum muscles', 'Interspinales thoracis muscles', 'Interspinales colli muscles']),
    ('intertransversarii', ['Ventral parts of lateral intertransversarii lumborum muscles', 'Dorsal parts of lateral intertransversarii lumborum muscles']),
    ('levatores_costarum', ['Levatores breves costarum', 'Levatores longi costarum']),
    # thorax wall
    ('external_intercostals', ['External intercostal muscles']),
    ('internal_intercostals', ['Internal intercostal muscles']),
    ('innermost_intercostals', ['Innermost intercostal muscles']),
    ('subcostales', ['Subcostales']),
    ('transversus_thoracis', ['Transversus thoracis muscle']),
    # abdomen
    ('rectus_abdominis', ['Rectus abdominis muscle']),
    ('rectus_sheath', ['Rectus sheath']),
    ('pyramidalis', ['Pyramidalis muscle']),
    ('external_oblique', ['External abdominal oblique muscle']),
    ('inguinal_ligament', ['Inguinal ligament']),
    ('internal_oblique', ['Internal abdominal oblique muscle']),
    ('cremaster', ['Cremaster muscle']),
    ('transversus_abdominis', ['Transversus abdominis muscle']),
    ('quadratus_lumborum', ['Quadratus lumborum muscle']),
    # pelvic floor
    ('levator_ani', ['Pubococcygeus muscle', 'Pubo-analis muscle', 'Iliococcygeus muscle', 'Tendinous arch of levator ani']),
    ('coccygeus', ['Coccygeus muscle']),
    # perineum (urogenital triangle), male
    ('superficial_transverse_perineal', ['Superficial transverse perineal muscle']),
    ('bulbospongiosus', ['Bulbospongiosus muscle']),
    ('ischiocavernosus', ['Ischiocavernosus muscle']),
    ('deep_transverse_perineal', ['Deep transverse perineal muscle']),
]
UNPAIRED = [
    ('diaphragm', ['Diaphragm']),
    ('linea_alba', ['Linea alba']),
    ('external_anal_sphincter', ['External anal sphincter.r', 'External anal sphincter.l']),   # one ring
    ('external_urethral_sphincter', ['External urethral sphincter']),
]
SOURCE_NAME = {'Iliocostalis colli muscle.l': 'Iliocostalis colli muscle'}   # (Z-Anatomy's left one has no '.l')
PARTS = []
for side in ('r', 'l'):
    PARTS += [(f'muscle.{pid}_{side}', [SOURCE_NAME.get(f'{n}.{side}', f'{n}.{side}') for n in names]) for pid, names in _R]
PARTS += [(f'muscle.{pid}', names) for pid, names in UNPAIRED]
BONES = ['models/vertebral_column/vertebral_column_{level}.glb', 'models/thorax/thorax_{level}.glb', 'models/pelvis/pelvis_{level}.glb']
# (a bigger budget than the leg: 82 parts, many broad sheets: intercostals, obliques, latissimus, diaphragm)
BUDGET = {'full': 135000, 'medium': 64000, 'low': 24000}
MIN = {'full': 450, 'medium': 260, 'low': 110}

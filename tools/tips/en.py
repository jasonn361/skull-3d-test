"""The English page's own memory tips (data; tools/tips/build.py writes them into the packs).

The person's rule (2026-12-28): the English page follows English books and never speaks of a Vietnamese book, name or way of
dividing. A name tip says what the Latin or Greek name means and ties the meaning to the part, like the person's own example, the
clavicle: the little key that turns in its lock. A tip whose point is a Vietnamese name stays on the Vietnamese page alone (CUT).
"""
AIDS = [
    {'id': 'en.talus_name', 'cards': ['lower_limb/talus'], 'kind': 'name', 'type': 'name-meaning', 'label': 'What the name means',
     'text': 'Talus is Latin for ankle: it is the bone held between the two malleoli in the ankle joint.',
     'why': 'The tibia and the fibula grip it like a fork, and the whole weight of the body passes through it to the foot.',
     'refers': ['f.talus.parts'], 'sources': ['dictionary-talus', 'wp-talus', 'tma-foot-bones']},
]
ALSO = []

ATTACHMENTS = 'Many muscles of the tongue, pharynx, neck and larynx are named after their two attachments.'
WORDS = {
    'hip_bone.t2': {
        'text': 'Pelvis is Latin for basin: the two hip bones, the sacrum and the coccyx form the bowl.',
        'why': 'Picture the bowl: it holds the pelvic organs, and the weight of the trunk passes through it to the lower limbs.'},
    'hip_bone.ilium.t1': {
        'text': 'The wide upper part of the ilium is its ala, Latin for wing: it spreads out at each side of the hips.',
        'why': 'A wing opened at the top: the ilium is the uppermost and largest part of the hip bone.'},
    'hip_bone.obturator_foramen.t1': {
        'text': 'Obturator comes from the Latin obturare, to close up: this large opening below the acetabulum is almost closed by the obturator membrane.',
        'why': 'Only a small gap stays open at the top, the obturator canal, for the obturator nerve and vessels.'},
    'femur.linea_aspera.t1': {
        'text': 'Linea aspera is Latin for rough line: it is the rough ridge on the posterior surface of the femoral shaft.',
        'why': 'Run a finger along it on a dry femur and you feel the rough line.'},
    'tibia.t2': {'why': 'Remember the flute and you have the name of the long shin bone.'},
    'tarsals.t5': {
        'text': 'A boat carries three wedges, and a cube lies beside them: the navicular (little boat), the three cuneiforms (wedges) and the cuboid (cube).',
        'why': 'Each name is a picture of the bone\'s shape. The boat lies behind the wedges, the cube on their lateral side.'},
    'calcaneus.t1': {
        'text': 'Calcaneus comes from the Latin word for heel: it is the heel bone.',
        'why': 'When you walk, the calcaneus takes your weight as the heel strikes the ground.'},
    'calcaneus.sustentaculum_tali.t1': {
        'text': 'Sustentaculum tali is Latin for “support of the talus”: a shelf on the medial side of the calcaneus that supports part of the talus.',
        'why': 'Remember what the name means and you remember what lies on top of the shelf: the talus.'},
    'navicular.t1': {'caveat': None},
    'cuboid.t1': {
        'text': 'The cuboid is named after its shape, roughly a cube. It lies on the lateral border of the foot.',
        'why': 'Picture a cube with the calcaneus behind it and the fourth and fifth metatarsals in front.'},
    'medial_cuneiform.t1': {'why': 'Cuneiform comes from the Latin for wedge; “medial” and the great toe put it in place.'},
    'sesamoids_foot.t1': {
        'text': 'Sesamoid means like a sesame seed: two small seeds beneath the base of the great toe.',
        'why': 'The name gives you the size: most sesamoids are small, and they lie within tendons.'},
    'scapula.coracoid_process.t1': {'why': 'You can feel the tip of the beak just below the lateral third of the clavicle.'},
    'scaphoid.t1': {
        'text': 'Scaphoid comes from the Greek skaphos, a boat: the bone is hollowed out like one.',
        'why': 'The head of the capitate lies in the hollow like a passenger in the boat.'},
    'lunate.t1': {
        'text': 'Lunate comes from the Latin luna, the moon: seen from the side, the bone is a crescent.',
        'why': 'The hollow of the crescent holds the head of the capitate.'},
    'triquetrum.t1': {'why': 'Picture a pea stuck on the pyramid: the pisiform lies on the palmar surface of the triquetrum.'},
    'pisiform.t1': {
        'text': 'Pisiform means pea-shaped: it is the small round bone in the tendon of flexor carpi ulnaris.',
        'why': 'You can feel the pea just under the skin on the palmar side of the wrist, towards the little finger.'},
    'hamate.t1': {
        'text': 'Hamate comes from the Latin hamus, a hook: a hook projects from the palmar side of the bone.',
        'why': 'The flexor retinaculum is attached to this hook, on the little-finger side of the carpal tunnel.'},
    'sphenoid_bone.r2': {
        'text': 'Old Rotund Owls Spin Lazily: the openings of the middle cranial fossa. Superior Orbital fissure, foramen Rotundum, Ovale and Spinosum from front to back; the foramen Lacerum lies medial to them.'},
    'muscle.genioglossus.t1': {'why': ATTACHMENTS}, 'muscle.hyoglossus.t1': {'why': ATTACHMENTS},
    'muscle.stylopharyngeus.t1': {'why': ATTACHMENTS}, 'muscle.palatopharyngeus.t1': {'why': ATTACHMENTS},
    'muscle.sternocleidomastoid.t1': {'why': 'The three parts of the name are its three attachments: two below, on the sternum and the clavicle, and one above, on the mastoid process.'},
    'humerus.trochlea.t1': {'why': 'The trochlear notch of the ulna turns on it as a rope runs over a pulley.'},
    'axis.dens.t1': {
        'text': 'Dens is Latin for tooth: the peg of the axis stands up like a tooth.',
        'why': 'The tooth stands behind the anterior arch of the atlas, and the atlas turns around it when you shake your head.'},
    # shown in Vietnamese alone: no English words in the packs
    'carpals.t6': {'text': None, 'why': None},
    'hip_bone.t1': {'text': None, 'why': None, 'caveat': None}, 'hip_bone.ischial_tuberosity.t2': {'text': None, 'why': None, 'caveat': None}, 'talus.t1': {'text': None, 'why': None},
}

CUT = {
    'hip_bone.t1': 'the fan is a picture of the Vietnamese books',
    'hip_bone.ischial_tuberosity.t2': 'explains the Vietnamese name of the hamstrings',
    'talus.t1': 'the snail is the Vietnamese name; en.talus_name stands in its place',
}

BOOKS = {
    'hip_bone.t2': ['dictionary-pelvis', 'merriam-webster-pelvis'],
    'hip_bone.ilium.t1': ['tma-hip-bone', 'wp-hip-bone'],
    'hip_bone.auricular_surface.t1': ['grays-hip-bone', 'kh-hip-bone'],
    'hip_bone.lunate_surface.t1': ['kh-hip-bone'],
    'hip_bone.obturator_foramen.t1': ['merriam-webster-obturator', 'anatomyalmanac-obturator', 'kh-hip-bone'],
    'hip_bone.iliopubic_eminence.t1': ['kh-hip-bone'],
    'femur.head.t2': ['wheeless-femur'],
    'femur.trochanteric_fossa.t1': ['freedictionary-trochanteric-fossa'],
    'femur.linea_aspera.t1': ['wp-linea-aspera'],
    'tibia.superior_articular_surface.t1': ['wp-medial-meniscus', 'wp-lateral-meniscus'],
    'calcaneus.t1': ['dictionary-calcaneus', 'tma-foot-bones'],
    'calcaneus.sustentaculum_tali.t1': ['wiktionary-sustentaculum', 'merriam-webster-sustentaculum-tali', 'els-sustentaculum-tali'],
    'cuboid.t1': ['tma-foot-bones', 'kh-cuboid'],
    'medial_cuneiform.t1': ['kh-cuneiform'], 'lateral_cuneiform.t1': ['kh-cuneiform'],
    'sesamoids_foot.t1': ['dictionary-sesamoid'],
    'scapula.coracoid_process.t1': ['tma-scapula'],
    'scaphoid.t1': ['kh-capitate-bone'], 'lunate.t1': ['kh-capitate-bone'],
    'triquetrum.t1': ['wp-pisiform-bone'], 'pisiform.t1': ['tma-hand-bones'], 'hamate.t1': ['tma-hand-bones'],
    'sacrum.t1': ['dictionary-sacrum'], 'coccyx.t1': ['dictionary-coccyx'],
    'sternum.t1': ['dartmouth-etymology-chest-wall'], 'xiphoid_process.t1': ['dartmouth-etymology-chest-wall'],
    'axis.t1': ['merriam-webster-axis', 'kh-axis'], 'axis.dens.t1': ['merriam-webster-dens'],
    'vertebra_l3.pars_interarticularis.t1': ['umem-scottie-dog'],
}

# Tips that waited in the packs as drafts for a second source, and are shown from 2026-12-29 on
SHOWN = ['sacrum.t1', 'coccyx.t1', 'sternum.t1', 'xiphoid_process.t1', 'humerus.trochlea.t1', 'axis.t1', 'axis.dens.t1', 'vertebra_l3.pars_interarticularis.t1']

RESERVED = 'all rights reserved; read and cite only'
SOURCES = [      # pages that no other part of the app cites yet
    {'id': i, 'title': title, 'publisher': publisher, 'url': url, 'lang': 'en', 'use': 'cite', 'licence': RESERVED} for i, title, publisher, url in (
        ('dictionary-pelvis', 'Pelvis (Dictionary.com)', 'dictionary', 'https://www.dictionary.com/browse/pelvis'),
        ('merriam-webster-pelvis', 'Pelvis (Merriam-Webster)', 'merriam-webster', 'https://www.merriam-webster.com/dictionary/Pelvis'),
        ('merriam-webster-obturator', 'Obturator (Merriam-Webster)', 'merriam-webster', 'https://www.merriam-webster.com/dictionary/obturator'),
        ('anatomyalmanac-obturator', 'Obturator (Anatomy Almanac)', 'anatomyalmanac', 'https://anatomyalmanac.blogspot.com/2007/09/obturator-comes-from-latin-obturare-to.html'),
        ('freedictionary-trochanteric-fossa', 'Digital fossa, trochanteric fossa (The Free Dictionary, medical)', 'thefreedictionary', 'https://medical-dictionary.thefreedictionary.com/digital+fossa'),
        ('wheeless-femur', 'Anatomy of the femur (Wheeless\' Textbook of Orthopaedics)', 'wheeless', 'https://www.wheelessonline.com/bones/femur/anatomy-of-femur/'),
        ('wiktionary-sustentaculum', 'sustentaculum (Wiktionary)', 'wiktionary', 'https://www.wiktionary.com/wiki/sustentaculum'),
        ('merriam-webster-sustentaculum-tali', 'Sustentaculum tali (Merriam-Webster Medical)', 'merriam-webster', 'https://www.merriam-webster.com/medical/sustentaculum%20tali'),
        ('dictionary-sacrum', 'Sacrum (Dictionary.com)', 'dictionary', 'https://www.dictionary.com/browse/sacrum'),
        ('dictionary-coccyx', 'Coccyx (Dictionary.com)', 'dictionary', 'https://www.dictionary.com/browse/coccyx'),
        ('merriam-webster-axis', 'Axis (Merriam-Webster)', 'merriam-webster', 'https://www.merriam-webster.com/dictionary/axis'),
        ('merriam-webster-dens', 'Dens (Merriam-Webster Medical)', 'merriam-webster', 'https://www.merriam-webster.com/medical/dens'),
        ('dartmouth-etymology-chest-wall', 'Etymology of chest wall terms (Basic Human Anatomy, Dartmouth)', 'dartmouth', 'https://humananatomy.host.dartmouth.edu/BHA/public_html/resources/etymology/chest_wall.htm'),
        ('umem-scottie-dog', 'Spondylolysis (UMEM Educational Pearls, University of Maryland School of Medicine)', 'university of maryland', 'https://www.medschool.umaryland.edu/em/cme/umem-educational-pearls/?id=1134'),
        ('els-sustentaculum-tali', 'Sustentaculum tali (Elsevier Complete Anatomy)', 'elsevier', 'https://elsevier.com/resources/anatomy/skeletal-system/appendicular-skeleton/sustentaculum-tali/19357'),
    )
] + [{'id': 'wp-linea-aspera', 'title': 'Linea aspera (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Linea_aspera', 'lang': 'en', 'use': 'adapt', 'licence': 'CC BY-SA 4.0'}]

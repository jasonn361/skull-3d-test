"""Head muscles (both sides real), the Muscles layer of the skull: part id <- Z-Anatomy object name(s)
(collection '4: Muscular system'). Groups: Terminologia Anatomica + VTT lecture (tools/head_neck/data.py).
Order = node order in every GLB and manifest.json. Neck muscles: neck_muscle.py."""
_PAIRED = [
    # extra-ocular muscles (cơ ngoài nhãn cầu)
    ('levator_palpebrae_superioris', ['Levator palpebrae superioris']),
    ('superior_rectus', ['Superior rectus muscle']),
    ('inferior_rectus', ['Inferior rectus muscle']),
    ('medial_rectus', ['Medial rectus muscle']),
    ('lateral_rectus', ['Lateral rectus muscle']),
    ('superior_oblique', ['Superior oblique muscle']),
    ('inferior_oblique', ['Inferior oblique muscle']),
    ('common_tendinous_ring', ['Common tendinous ring']),
    # epicranius
    ('frontalis', ['Frontalis muscle']),
    ('occipitalis', ['Occipitalis muscle']),
    ('temporoparietalis', ['Temporoparietalis muscle']),
    ('epicranial_aponeurosis', ['Epicranial aponeurosis']),
    # facial muscles
    ('procerus', ['Procerus muscle']),
    ('nasalis', ['Nasalis muscle']),
    ('depressor_septi_nasi', ['Depressor septi nasi']),
    ('orbicularis_oculi', ['Orbital part of orbicularis oculi', 'Palpebral part of orbicularis oculi']),
    ('corrugator_supercilii', ['Corrugator supercilii']),
    ('levator_labii_superioris_alaeque_nasi', ['Levator nasolabialis']),
    ('levator_labii_superioris', ['Levator labii superioris']),
    ('zygomaticus_minor', ['Zygomaticus minor muscle']),
    ('zygomaticus_major', ['Zygomaticus major muscle']),
    ('levator_anguli_oris', ['Levator anguli oris']),
    ('risorius', ['Risorius muscle']),
    ('depressor_anguli_oris', ['Depressor anguli oris']),
    ('depressor_labii_inferioris', ['Depressor labii inferioris']),
    ('mentalis', ['Mentalis muscle']),
    ('orbicularis_oris', ['Orbicularis oris muscle']),
    ('buccinator', ['Bucinator']),
    # masticatory muscles
    ('temporalis', ['Temporalis muscle']),
    ('masseter', ['Superficial part of masseter', 'Deep part of masseter']),
    ('lateral_pterygoid', ['Superior head of lateral pterygoid muscle', 'Inferior head of lateral pterygoid muscle']),
    ('medial_pterygoid', ['Medial pterygoid muscle']),
    # tongue
    ('genioglossus', ['Genioglossus muscle']),
    ('hyoglossus', ['Hyoglossus muscle']),
    # suprahyoid muscles (mandible/skull to hyoid: with the skull, which holds the hyoid)
    ('digastric', ['Anterior belly of digastric muscle', 'Intermediate tendon of digastric muscle', 'Posterior belly of digastric muscle']),
    ('stylohyoid', ['Stylohyoid muscle']),
    ('mylohyoid', ['Mylohyoid muscle']),
    ('geniohyoid', ['Geniohyoid muscle']),
]
PARTS = []
for _n, _objs in _PAIRED:
    for _s in ('r', 'l'):
        PARTS.append((f'muscle.{_n}_{_s}', [f'{o}.{_s}' for o in _objs]))
BONES = ['models/skull_{level}.glb', 'models/vertebral_column/vertebral_column_{level}.glb',
         'models/thorax/thorax_{level}.glb', 'models/upper_limb/upper_limb_{level}.glb']
BUDGET = {'full': 56000, 'medium': 28000, 'low': 11000}
MIN = {'full': 300, 'medium': 180, 'low': 100}

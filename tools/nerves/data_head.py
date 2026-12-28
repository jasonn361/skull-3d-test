"""Head and neck nerves: the 12 cranial nerves (nerves step 4, 2026-12-18), both sides real.

Vietnamese names (names only, no copied text): Y Hà Nội "12 dây thần kinh sọ" (tyh-12-than-kinh-so, testyhoc.vn:
thần kinh khứu giác ... hạ thiệt, thần kinh giạng (the skull's checked name "thần kinh vận nhãn ngoài" is kept, giạng as còn gọi), thần kinh lưỡi – hầu, thần kinh mắt / hàm trên / hàm dưới, thần kinh
huyệt răng dưới, thần kinh cằm, thần kinh cơ hàm móng, thần kinh lưỡi, thần kinh má, thừng nhĩ, nhánh thái dương / gò má /
má / bờ hàm dưới / cổ). Older or other names as "còn gọi" (thần kinh vận nhãn ngoài, thiệt – hầu, phế vị, tam thoa).

English facts, each from two independent sources that agree: YHN (the same facts in Vietnamese), Kenhub "The 12 cranial
nerves", Wikipedia "Cranial nerves" (exit table) and the branch pages (lingual, buccal, mylohyoid, mental, chorda
tympani, facial, trigeminal, olfactory, vestibular). Skull openings: the skull's own checked facts.
The head and neck muscles (their own layer, not yet on main) get their nerve links when that layer lands.
The three cranial nerve memory tips hidden on the skull since 2026-12-14 now live on the "Các thần kinh sọ" card.
"""
import json, subprocess, os

MID = 'head_nerves'
BONE_REGION = 'skull'
BONE_MANIFEST = 'models/manifest.json'
MUSCLE_CARDS = []
TREE_LABEL = {'vi': 'Thần kinh sọ', 'en': 'Cranial nerves'}
REGION_NODE = ('n_head', {'vi': 'Đầu và cổ', 'en': 'Head and neck'})
AFTER = ('skull',)
GROUP_HOME = 'cranial'
SIDES = ('r', 'l')
REG_GROUP = 'head'
TIPS_CHECKED = ['wp-anatomy-mnemonics', 'kh-mnemonics', 'kh-12-cranial-nerves', 'tyh-12-than-kinh-so']
LICENCE_NOTE = ('The vagus nerve is shown down to the root of the neck; the facial nerve\'s branches are named by where they '
                'end (tools/nerves/head_build.py).')
COURSE_ANY_PIECE = True

YH, KC, WC = 'tyh-12-than-kinh-so', 'kh-12-cranial-nerves', 'wp-cranial-nerves'
WT = 'wp-trigeminal-nerve'

ROM = {'olfactory': 'I', 'optic': 'II', 'oculomotor': 'III', 'trochlear': 'IV', 'trigeminal': 'V', 'abducens': 'VI', 'facial': 'VII',
       'vestibulocochlear': 'VIII', 'glossopharyngeal': 'IX', 'vagus': 'X', 'accessory': 'XI', 'hypoglossal': 'XII'}
ORDER = ['olfactory', 'optic', 'oculomotor', 'trochlear', 'trigeminal', 'ophthalmic', 'maxillary', 'mandibular', 'abducens', 'facial',
         'vestibulocochlear', 'glossopharyngeal', 'vagus', 'accessory', 'hypoglossal']

GROUPS = [('n_cranial_nerves', 'các thần kinh sọ', 'cranial nerves', 'nervi craniales', ORDER)]
GROUP_FACTS = {'n_cranial_nerves': ({'vi': 'Có 12 đôi thần kinh sọ, được đánh số từ I đến XII theo thứ tự thoát ra khỏi não, từ trước ra sau.',
                                     'en': 'There are 12 pairs of cranial nerves, numbered I to XII in the order they leave the brain, from front to back.'},
                                    [YH, KC])}


def _n(vi, alt, en, la, parent=None, home='cranial'):
    return (vi, alt, en, la, home, parent)


NAMES = {
    'olfactory': _n('thần kinh khứu giác', ['thần kinh sọ I'], 'olfactory nerve', 'nervus olfactorius [I]'),
    'optic': _n('thần kinh thị giác', ['thần kinh sọ II'], 'optic nerve', 'nervus opticus [II]'),
    'oculomotor': _n('thần kinh vận nhãn', ['thần kinh sọ III'], 'oculomotor nerve', 'nervus oculomotorius [III]'),
    'trochlear': _n('thần kinh ròng rọc', ['thần kinh sọ IV'], 'trochlear nerve', 'nervus trochlearis [IV]'),
    'trigeminal': _n('thần kinh sinh ba', ['thần kinh sọ V', 'thần kinh tam thoa'], 'trigeminal nerve', 'nervus trigeminus [V]'),
    'ophthalmic': _n('thần kinh mắt', ['V1'], 'ophthalmic nerve', 'nervus ophthalmicus [Va; V1]', 'trigeminal'),
    'maxillary': _n('thần kinh hàm trên', ['V2'], 'maxillary nerve', 'nervus maxillaris [Vb; V2]', 'trigeminal', 'facial'),
    'mandibular': _n('thần kinh hàm dưới', ['V3'], 'mandibular nerve', 'nervus mandibularis [Vc; V3]', 'trigeminal', 'facial'),
    'abducens': _n('thần kinh vận nhãn ngoài', ['thần kinh sọ VI', 'thần kinh giạng'], 'abducens nerve', 'nervus abducens [VI]'),
    'facial': _n('thần kinh mặt', ['thần kinh sọ VII'], 'facial nerve', 'nervus facialis [VII]'),
    'vestibulocochlear': _n('thần kinh tiền đình – ốc tai', ['thần kinh sọ VIII'], 'vestibulocochlear nerve', 'nervus vestibulocochlearis [VIII]'),
    'glossopharyngeal': _n('thần kinh lưỡi – hầu', ['thần kinh sọ IX', 'thần kinh thiệt hầu'], 'glossopharyngeal nerve', 'nervus glossopharyngeus [IX]'),
    'vagus': _n('thần kinh lang thang', ['thần kinh sọ X', 'thần kinh phế vị'], 'vagus nerve', 'nervus vagus [X]'),
    'accessory': _n('thần kinh phụ', ['thần kinh sọ XI'], 'accessory nerve', 'nervus accessorius [XI]'),
    'hypoglossal': _n('thần kinh hạ thiệt', ['thần kinh sọ XII'], 'hypoglossal nerve', 'nervus hypoglossus [XII]'),
}

# landmark pieces inside a part (keys with the right side; the left side's are looked up the same way)
BRANCHES = {
    'built:olfactory_filaments_r': ('olfactory_filaments', 'các sợi thần kinh khứu giác', 'olfactory nerve fibres'),
    'Anterior division of mandibular nerve.r': ('anterior_division', 'thân trước thần kinh hàm dưới', 'anterior division of the mandibular nerve'),
    'Posterior division of mandibular nerve.r': ('posterior_division', 'thân sau thần kinh hàm dưới', 'posterior division of the mandibular nerve'),
    'Buccal nerve.r': ('buccal_nerve', 'thần kinh má', 'buccal nerve'),
    'Lingual nerve.r': ('lingual_nerve', 'thần kinh lưỡi', 'lingual nerve'),
    'Inferior alveolar nerve.r': ('inferior_alveolar_nerve', 'thần kinh huyệt răng dưới', 'inferior alveolar nerve'),
    'Nerve to mylohyoid muscle.r': ('nerve_to_mylohyoid', 'thần kinh cơ hàm móng', 'nerve to mylohyoid'),
    'Mental nerve.r': ('mental_nerve', 'thần kinh cằm', 'mental nerve'),
    'Chorda tympani.r': ('chorda_tympani', 'thừng nhĩ', 'chorda tympani'),
    'built:facial_temporal_r': ('temporal_branches', 'các nhánh thái dương của thần kinh mặt', 'temporal branches of the facial nerve'),
    'built:facial_zygomatic_r': ('zygomatic_branches', 'các nhánh gò má của thần kinh mặt', 'zygomatic branches of the facial nerve'),
    'built:facial_buccal_r': ('buccal_branches', 'các nhánh má của thần kinh mặt', 'buccal branches of the facial nerve'),
    'built:facial_marginal_mandibular_r': ('marginal_mandibular_branch', 'nhánh bờ hàm dưới của thần kinh mặt', 'marginal mandibular branch of the facial nerve'),
    'built:facial_cervical_r': ('cervical_branch', 'nhánh cổ của thần kinh mặt', 'cervical branch of the facial nerve'),
    'Vestibular nerve.r': ('vestibular_nerve', 'thần kinh tiền đình', 'vestibular nerve'),
}
LINE_MARKS = []

_EXIT = {
    'olfactory': ('qua mảnh sàng của xương sàng', 'through the cribriform plate of the ethmoid bone'),
    'optic': ('qua ống thị giác', 'through the optic canal'),
    'oculomotor': ('qua khe ổ mắt trên', 'through the superior orbital fissure'),
    'trochlear': ('qua khe ổ mắt trên', 'through the superior orbital fissure'),
    'ophthalmic': ('qua khe ổ mắt trên', 'through the superior orbital fissure'),
    'maxillary': ('qua lỗ tròn', 'through the foramen rotundum'),
    'mandibular': ('qua lỗ bầu dục', 'through the foramen ovale'),
    'abducens': ('qua khe ổ mắt trên', 'through the superior orbital fissure'),
    'facial': ('qua lỗ trâm – chũm', 'through the stylomastoid foramen'),
    'glossopharyngeal': ('qua lỗ tĩnh mạch cảnh', 'through the jugular foramen'),
    'vagus': ('qua lỗ tĩnh mạch cảnh', 'through the jugular foramen'),
    'accessory': ('qua lỗ tĩnh mạch cảnh', 'through the jugular foramen'),
    'hypoglossal': ('qua ống thần kinh hạ thiệt', 'through the hypoglossal canal'),
}
ORIGIN = {}
for n, (vi, en) in _EXIT.items():
    nvi, nen = NAMES[n][0], NAMES[n][2]
    if n == 'olfactory':
        ORIGIN[n] = ('Thần kinh khứu giác bắt đầu ở niêm mạc phần trên ổ mũi và đi lên ' + vi + ' tới hành khứu.',
                     'The olfactory nerve starts in the mucosa of the upper nasal cavity and passes up ' + en + ' to the olfactory bulb.', [YH, KC, WC])
    elif n == 'optic':
        ORIGIN[n] = ('Thần kinh thị giác bắt nguồn từ võng mạc và đi từ ổ mắt vào hộp sọ ' + vi + '.',
                     'The optic nerve arises from the retina and passes from the orbit into the skull ' + en + '.', [YH, KC, WC])
    elif n in ('ophthalmic', 'maxillary', 'mandibular'):
        ORIGIN[n] = (f'{nvi[0].upper() + nvi[1:]} là một nhánh của thần kinh sinh ba, tách từ hạch sinh ba và ra khỏi sọ {vi}.',
                     f'The {nen} is a division of the trigeminal nerve; it leaves the trigeminal ganglion and the skull {en}.', [YH, KC, WC])
    else:
        ORIGIN[n] = (f'{nvi[0].upper() + nvi[1:]} (thần kinh sọ {ROM[n]}) ra khỏi sọ {vi}.',
                     f'The {nen} (cranial nerve {ROM[n]}) leaves the skull {en}.', [YH, KC, WC])
ORIGIN['trigeminal'] = ('Thần kinh sinh ba (thần kinh sọ V) đi ra ở mặt trước – bên cầu não, bằng một rễ cảm giác lớn và một rễ vận động nhỏ; rễ cảm giác có hạch sinh ba.',
                        'The trigeminal nerve (cranial nerve V) emerges from the anterolateral surface of the pons as a large sensory root and a small motor root; the sensory root bears the trigeminal ganglion.',
                        [YH, WT])
ORIGIN['vestibulocochlear'] = ('Thần kinh tiền đình – ốc tai (thần kinh sọ VIII) đi vào ống tai trong; thần kinh này không ra khỏi sọ.',
                               'The vestibulocochlear nerve (cranial nerve VIII) enters the internal acoustic meatus; it does not leave the skull.',
                               [YH, KC])

FUNCTION = {
    'olfactory': ('Thần kinh khứu giác là thần kinh cảm giác của khứu giác (ngửi).', 'The olfactory nerve is the sensory nerve of smell.', [YH, KC]),
    'optic': ('Thần kinh thị giác là thần kinh cảm giác của thị giác (nhìn).', 'The optic nerve is the sensory nerve of sight.', [YH, KC]),
    'oculomotor': ('Thần kinh vận nhãn vận động cơ nâng mi trên, cơ thẳng trên, thẳng dưới, thẳng trong và cơ chéo dưới; các sợi tự chủ của thần kinh này tới cơ thể mi và cơ thắt đồng tử.',
                   'The oculomotor nerve supplies levator palpebrae superioris, the superior, inferior and medial recti and inferior oblique; its autonomic fibres pass to the ciliary muscle and the sphincter of the pupil.',
                   [YH, KC]),
    'trochlear': ('Thần kinh ròng rọc vận động cơ chéo trên.', 'The trochlear nerve supplies superior oblique.', [YH, KC]),
    'trigeminal': ('Thần kinh sinh ba là thần kinh cảm giác chính của mặt và vận động các cơ nhai.',
                   'The trigeminal nerve is the main sensory nerve of the face and supplies the muscles of mastication.', [YH, KC, WT]),
    'ophthalmic': ('Thần kinh mắt chi phối cảm giác cho nhãn cầu, mi trên, da trán và một phần niêm mạc mũi.',
                   'The ophthalmic nerve carries sensation from the eyeball, the upper eyelid, the skin of the forehead and part of the nasal mucosa.', [YH, WT]),
    'maxillary': ('Thần kinh hàm trên chi phối cảm giác cho răng và lợi hàm trên, mi dưới, má, môi trên, ổ mũi và khẩu cái.',
                  'The maxillary nerve carries sensation from the upper teeth and gums, the lower eyelid, the cheek, the upper lip, the nasal cavity and the palate.', [YH, WT]),
    'mandibular': ('Thần kinh hàm dưới vận động các cơ nhai và chi phối cảm giác cho răng và lợi hàm dưới, môi dưới và cằm.',
                   'The mandibular nerve supplies the muscles of mastication and carries sensation from the lower teeth and gums, the lower lip and the chin.', [YH, WT]),
    'abducens': ('Thần kinh vận nhãn ngoài vận động cơ thẳng ngoài.', 'The abducens nerve supplies lateral rectus.', [YH, KC]),
    'facial': ('Thần kinh mặt vận động các cơ bám da mặt, chi phối vị giác cho hai phần ba trước lưỡi và chi phối sự tiết dịch của tuyến lệ, tuyến dưới hàm và tuyến dưới lưỡi.',
               'The facial nerve supplies the muscles of facial expression, carries taste from the anterior two thirds of the tongue and supplies secretomotor fibres to the lacrimal, submandibular and sublingual glands.',
               [YH, KC]),
    'vestibulocochlear': ('Thần kinh tiền đình – ốc tai là thần kinh cảm giác của thính giác (phần ốc tai) và thăng bằng (phần tiền đình).',
                          'The vestibulocochlear nerve is the sensory nerve of hearing (its cochlear part) and balance (its vestibular part).', [YH, KC]),
    'glossopharyngeal': ('Thần kinh lưỡi – hầu vận động cơ trâm hầu, chi phối cảm giác (kể cả vị giác) cho một phần ba sau lưỡi và hầu, và chi phối sự tiết dịch của tuyến mang tai.',
                         'The glossopharyngeal nerve supplies stylopharyngeus, carries sensation (including taste) from the posterior third of the tongue and the pharynx, and supplies secretomotor fibres to the parotid gland.',
                         [YH, KC]),
    'vagus': ('Thần kinh lang thang vận động các cơ của hầu và thanh quản và mang các sợi đối giao cảm tới các tạng ngực và bụng.',
              'The vagus nerve supplies the muscles of the pharynx and larynx and carries parasympathetic fibres to the organs of the thorax and abdomen.', [YH, KC]),
    'accessory': ('Thần kinh phụ vận động cơ ức đòn chũm và cơ thang.', 'The accessory nerve supplies sternocleidomastoid and trapezius.', [YH, KC]),
    'hypoglossal': ('Thần kinh hạ thiệt vận động các cơ lưỡi.', 'The hypoglossal nerve supplies the muscles of the tongue.', [YH, KC]),
}

# facts for named branches (landmark cards): (part name, branch id): (vi, en, sources)
BRANCH_FACTS = {
    ('mandibular', 'lingual_nerve'): ('Thần kinh lưỡi mang cảm giác chung cho hai phần ba trước lưỡi; các sợi vị giác của thừng nhĩ đi cùng thần kinh lưỡi.',
                                      'The lingual nerve carries general sensation from the anterior two thirds of the tongue; the taste fibres of the chorda tympani travel with it.',
                                      [YH, 'wp-lingual-nerve']),
    ('mandibular', 'inferior_alveolar_nerve'): ('Thần kinh huyệt răng dưới đi vào lỗ hàm dưới, chạy trong ống hàm dưới, cho các nhánh tới răng của hàm dưới và tận cùng ở lỗ cằm.',
                                                'The inferior alveolar nerve enters the mandibular foramen, runs in the mandibular canal giving branches to the lower teeth and ends at the mental foramen.',
                                                [YH, 'wp-inferior-alveolar-nerve']),
    ('mandibular', 'nerve_to_mylohyoid'): ('Thần kinh cơ hàm móng tách từ thần kinh huyệt răng dưới trước khi thần kinh huyệt răng dưới đi vào lỗ hàm dưới, rồi vận động cơ hàm móng và bụng trước cơ nhị thân.',
                                           'The nerve to mylohyoid leaves the inferior alveolar nerve before it enters the mandibular foramen and supplies mylohyoid and the anterior belly of digastric.',
                                           [YH, 'wp-nerve-to-mylohyoid']),
    ('mandibular', 'mental_nerve'): ('Thần kinh cằm chi phối cảm giác cho da cằm và môi dưới.', 'The mental nerve carries sensation from the skin of the chin and the lower lip.',
                                     [YH, 'wp-mental-nerve']),
    ('mandibular', 'buccal_nerve'): ('Thần kinh má chi phối cảm giác cho da và niêm mạc má.', 'The buccal nerve carries sensation from the skin and mucosa of the cheek.',
                                     [YH, 'wp-buccal-nerve']),
    ('facial', 'chorda_tympani'): ('Thừng nhĩ tách từ thần kinh mặt trong xương thái dương, đi theo thần kinh lưỡi, mang cảm giác vị giác của hai phần ba trước lưỡi và các sợi tới tuyến dưới hàm và tuyến dưới lưỡi.',
                                   'The chorda tympani leaves the facial nerve inside the temporal bone, joins the lingual nerve and carries taste from the anterior two thirds of the tongue and fibres to the submandibular and sublingual glands.',
                                   [YH, 'wp-chorda-tympani']),
    ('vestibulocochlear', 'vestibular_nerve'): ('Thần kinh tiền đình mang cảm giác thăng bằng từ các ống bán khuyên, soan nang và cầu nang.',
                                                'The vestibular nerve carries the sense of balance from the semicircular canals, the utricle and the saccule.',
                                                [YH, 'wp-vestibular-nerve']),
}
_FB = ('Trong tuyến mang tai, thần kinh mặt chia năm nhánh tận: các nhánh thái dương, gò má, má, nhánh bờ hàm dưới và nhánh cổ, vận động các cơ bám da mặt và cổ.',
       'Inside the parotid gland the facial nerve divides into five terminal branches, temporal, zygomatic, buccal, marginal mandibular and cervical, which supply the muscles of facial expression.',
       [YH, 'wp-facial-nerve'])
for b in ('temporal_branches', 'zygomatic_branches', 'buccal_branches', 'marginal_mandibular_branch', 'cervical_branch'):
    BRANCH_FACTS[('facial', b)] = _FB

SUPPLY = []
SUPPLY_NOTE = {}

# places at the skull openings: (nerve, id, vi, en, [skull landmarks; {s} = side, unsided ones are mirrored], [their facts])
_SO = (['sphenoid_bone.superior_orbital_fissure'], ['f.sphenoid_bone.superior_orbital_fissure.lm_contents'])
_JF = (['jugular_foramen@temporal_bone_{s}'], ['f.jugular_foramen.lm_contents'])
_IAM = (['temporal_bone.internal_acoustic_meatus@temporal_bone_{s}'], ['f.temporal_bone.internal_acoustic_meatus.lm_contents'])


def _c(n, cid, place_vi, place_en, marks_facts):
    nvi, nen = NAMES[n][0], NAMES[n][2]
    return (n, cid, f'đoạn {nvi} qua {place_vi}', f'{nen} at the {place_en}', marks_facts[0], marks_facts[1])


COURSE = [
    _c('olfactory', 'cribriform_plate', 'mảnh sàng', 'cribriform plate', (['ethmoid_bone.cribriform_plate'], ['f.ethmoid_bone.cribriform_plate.lm_where'])),
    _c('optic', 'optic_canal', 'ống thị giác', 'optic canal', (['sphenoid_bone.optic_canal'], ['f.sphenoid_bone.optic_canal.lm_contents'])),
    _c('oculomotor', 'superior_orbital_fissure', 'khe ổ mắt trên', 'superior orbital fissure', _SO),
    _c('trochlear', 'superior_orbital_fissure', 'khe ổ mắt trên', 'superior orbital fissure', _SO),
    _c('ophthalmic', 'superior_orbital_fissure', 'khe ổ mắt trên', 'superior orbital fissure', _SO),
    _c('abducens', 'superior_orbital_fissure', 'khe ổ mắt trên', 'superior orbital fissure', _SO),
    _c('maxillary', 'foramen_rotundum', 'lỗ tròn', 'foramen rotundum', (['sphenoid_bone.foramen_rotundum'], ['f.sphenoid_bone.foramen_rotundum.lm_contents'])),
    _c('maxillary', 'infraorbital_foramen', 'lỗ dưới ổ mắt', 'infraorbital foramen', (['maxilla.infraorbital_foramen@maxilla_{s}'], ['f.maxilla.infraorbital_foramen'])),
    _c('mandibular', 'foramen_ovale', 'lỗ bầu dục', 'foramen ovale', (['sphenoid_bone.foramen_ovale'], ['f.sphenoid_bone.foramen_ovale.lm_contents'])),
    _c('mandibular', 'mandibular_foramen', 'lỗ hàm dưới', 'mandibular foramen', (['mandible.mandibular_foramen'], ['f.mandible.mandibular_foramen.lm_contents'])),
    _c('mandibular', 'mental_foramen', 'lỗ cằm', 'mental foramen', (['mandible.mental_foramen'], ['f.mandible.mental_foramen.lm_contents'])),
    _c('facial', 'internal_acoustic_meatus', 'ống tai trong', 'internal acoustic meatus', _IAM),
    _c('facial', 'stylomastoid_foramen', 'lỗ trâm – chũm', 'stylomastoid foramen', (['temporal_bone.stylomastoid_foramen@temporal_bone_{s}'], ['f.temporal_bone.stylomastoid_foramen.facial'])),
    _c('vestibulocochlear', 'internal_acoustic_meatus', 'ống tai trong', 'internal acoustic meatus', _IAM),
    _c('glossopharyngeal', 'jugular_foramen', 'lỗ tĩnh mạch cảnh', 'jugular foramen', _JF),
    _c('vagus', 'jugular_foramen', 'lỗ tĩnh mạch cảnh', 'jugular foramen', _JF),
    _c('accessory', 'jugular_foramen', 'lỗ tĩnh mạch cảnh', 'jugular foramen', _JF),
    _c('hypoglossal', 'hypoglossal_canal', 'ống thần kinh hạ thiệt', 'hypoglossal canal', (['occipital_bone.hypoglossal_canal'], ['f.occipital_bone.hypoglossal_canal.lm_contents'])),
]
COURSE_FACTS = {}
LANDMARK_FILES = ['models/skull/landmarks.json']
FACT_REGIONS = ['skull']

# nerve -> skull opening rows ("Liên quan", passes_through), with the skull's own checked facts
_PT = {'olfactory': [('ethmoid_bone.cribriform_plate', 'f.ethmoid_bone.cribriform_plate.lm_where')],
       'optic': [('sphenoid_bone.optic_canal', 'f.sphenoid_bone.optic_canal.lm_contents')],
       'oculomotor': [('sphenoid_bone.superior_orbital_fissure', _SO[1][0])], 'trochlear': [('sphenoid_bone.superior_orbital_fissure', _SO[1][0])],
       'ophthalmic': [('sphenoid_bone.superior_orbital_fissure', _SO[1][0])], 'abducens': [('sphenoid_bone.superior_orbital_fissure', _SO[1][0])],
       'maxillary': [('sphenoid_bone.foramen_rotundum', 'f.sphenoid_bone.foramen_rotundum.lm_contents'), ('maxilla.infraorbital_foramen', 'f.maxilla.infraorbital_foramen')],
       'mandibular': [('sphenoid_bone.foramen_ovale', 'f.sphenoid_bone.foramen_ovale.lm_contents'), ('mandible.mandibular_foramen', 'f.mandible.mandibular_foramen.lm_contents'),
                      ('mandible.mental_foramen', 'f.mandible.mental_foramen.lm_contents')],
       'facial': [('temporal_bone.internal_acoustic_meatus', _IAM[1][0]), ('temporal_bone.stylomastoid_foramen', 'f.temporal_bone.stylomastoid_foramen.facial')],
       'vestibulocochlear': [('temporal_bone.internal_acoustic_meatus', _IAM[1][0])],
       'glossopharyngeal': [('jugular_foramen', _JF[1][0])], 'vagus': [('jugular_foramen', _JF[1][0])], 'accessory': [('jugular_foramen', _JF[1][0])],
       'hypoglossal': [('occipital_bone.hypoglossal_canal', 'f.occipital_bone.hypoglossal_canal.lm_contents')]}
RELATIONS = [(n, 'passes_through', b, f) for n, rows in _PT.items() for b, f in rows]

SOURCES = [
    {'id': 'wp-lingual-nerve', 'title': 'Lingual nerve (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Lingual_nerve'},
    {'id': 'wp-nerve-to-mylohyoid', 'title': 'Mylohyoid nerve (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Nerve_to_mylohyoid'},
    {'id': 'wp-buccal-nerve', 'title': 'Buccal nerve (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Buccal_nerve'},
    {'id': 'wp-chorda-tympani', 'title': 'Chorda tympani (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Chorda_tympani'},
    {'id': 'wp-vestibular-nerve', 'title': 'Vestibular nerve (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Vestibular_nerve'},
    {'id': 'wp-facial-nerve', 'title': 'Facial nerve (Wikipedia)', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Facial_nerve'},
]


# memory tips: the three cranial nerve tips hidden from the skull (2026-12-14) move here, onto the group card; the facial
# branches and trigeminal exits tips are shared with their nerves (ids prefixed). Text as checked then.
def _old_tips():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    old = json.loads(subprocess.check_output(['git', '-C', root, 'show', '0af9e2d:content/skull/tips.json']))
    now = json.load(open(os.path.join(root, 'content/skull/tips.json')))
    return old['parts'], now['parts']


def tips():
    old, now = _old_tips()
    out = {}
    cn = [dict(t, subject='n_cranial_nerves', refers_to=['n_cranial_nerves']) for t in old['cranial']['tips'] if t['id'].split('.')[1] in ('r4', 'r5', 'r6')]
    out['n_cranial_nerves'] = cn
    for nerve, src, frm in (('facial', 'temporal_bone', old), ('trigeminal', 'sphenoid_bone', now)):   # (the facial one was hidden too)
        ts = [t for t in frm[src]['tips'] if t['id'].split('.')[1] == 'r1']
        new = lambda i: f'nerve.{nerve}.' + i.split('.', 1)[1]
        out['nerve.' + nerve] = [dict(t, id=new(t['id']), subject='nerve.' + nerve, refers_to=['nerve.' + nerve],
                                      **({'adapted_from': new(t['adapted_from'])} if t.get('adapted_from') else {})) for t in ts]
    return out

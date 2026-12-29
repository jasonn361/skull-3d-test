// What a written answer may be asked for in the daily review, the quizzes and the mock exam (person, 2026-12-28).
// A whole part (a bone, a tooth, a muscle, a nerve ...) always. Of the landmarks only those listed here: the main parts a
// textbook divides a bone into, the heads and bellies of a muscle, and the muscles and nerves of their own that the app shows
// as a place on a larger one. Every other landmark is multiple choice: grooves, tubercles, surfaces, borders and attachments
// lie on and beside each other, and a typed name could mean the one next to it.
//
// A new part (an organ, an inside view) that a textbook divides into main parts gets a line here; without one its landmarks
// are multiple choice, and each needs choices (tools/written_answers/check.mjs says which have none).
// Left out on purpose, because they share their ground with a listed part or with each other: the vertebral arch (pedicle and
// lamina), the condylar process of the mandible (head and neck), the wing of the ilium, the condyle of the humerus, the
// lateral part of the sacrum (its wing is the top of it), the head of a last finger or toe bone (its tuberosity).
//
// By part: the last word of the landmark's id ('femur.head'). Sources: the VTT book by its printed page, and Gray's Anatomy
// with Terminologia Anatomica for the English side.
const LONG = 'base body head';
const each = ( name, from, to, parts ) => Object.fromEntries( Array.from( { length: to - from + 1 }, ( _, i ) => [ name + ( from + i ), parts ] ) );

const LISTED = {
  // ---- arm (VTT 73 to 80): the shaft and the ends of a long bone; base, shaft and head of the metacarpals and phalanges
  clavicle: 'body sternal_end acromial_end',
  humerus: 'head body',
  radius: 'head neck body',
  ulna: 'head body',
  ...each( 'metacarpal_', 1, 5, LONG ),
  ...each( 'proximal_phalanx_hand_', 1, 5, LONG ),
  ...each( 'middle_phalanx_hand_', 2, 5, LONG ),
  ...each( 'distal_phalanx_hand_', 1, 5, 'base body' ),
  // ---- leg (VTT 98 to 107): the three bones the hip bone is made of; the talus has a head, a neck and a body
  hip_bone: 'ilium ischium pubis',
  femur: 'head neck body',
  tibia: 'body',
  fibula: 'head neck body',
  talus: 'head neck body',
  ...each( 'metatarsal_', 1, 5, LONG ),
  ...each( 'proximal_phalanx_', 1, 5, LONG ),
  ...each( 'middle_phalanx_', 2, 5, LONG ),
  ...each( 'distal_phalanx_', 1, 5, 'base body' ),
  // ---- trunk (VTT 43 to 53): body, pedicles and laminae of a vertebra; the atlas is two lateral masses and two arches; a rib
  // is a head, a neck and a body (the last two have no neck)
  atlas: 'anterior_arch posterior_arch lateral_mass',
  axis: 'body pedicle lamina',
  vertebra_c4: 'body pedicle lamina',
  vertebra_t8: 'body pedicle lamina',
  vertebra_l3: 'body pedicle lamina',
  ...each( 'rib_', 1, 10, 'head neck body' ),
  ...each( 'rib_', 11, 12, 'head body' ),
  // ---- skull (VTT 16 to 25): the parts each bone is divided into
  frontal_bone: 'orbital_part',
  occipital_bone: 'basilar_part squamous_part',
  ethmoid_bone: 'cribriform_plate perpendicular_plate labyrinth',
  sphenoid_bone: 'body greater_wing lesser_wing pterygoid_process',
  temporal_bone: 'squamous_part petrous_part tympanic_part',
  mandible: 'body ramus',
  maxilla: 'body frontal_process zygomatic_process alveolar_process palatine_process',
  palatine_bone: 'horizontal_plate perpendicular_plate',
  hyoid_bone: 'body greater_horn lesser_horn',
  tooth: 'crown neck root',
  // the ear bones (VTT 146) and the cartilages of the larynx (VTT 190)
  malleus: 'head neck handle',
  incus: 'body short_limb long_limb',
  stapes: 'head anterior_limb posterior_limb base',
  'larynx.thyroid_cartilage': 'lamina',
  'larynx.cricoid_cartilage': 'arch lamina',

  // ---- the heads and bellies of a muscle
  'muscle.biceps_brachii': 'long_head short_head',
  'muscle.triceps_brachii': 'long_head lateral_head medial_head',
  'muscle.pronator_teres': 'humeral_head ulnar_head',
  'muscle.flexor_carpi_ulnaris': 'humeral_head ulnar_head',
  'muscle.extensor_carpi_ulnaris': 'humeral_head ulnar_head',
  'muscle.flexor_digitorum_superficialis': 'humero_ulnar_head radial_head',
  'muscle.flexor_pollicis_brevis': 'superficial_head deep_head',
  'muscle.adductor_pollicis': 'oblique_head transverse_head',
  'muscle.gastrocnemius': 'medial_head lateral_head',
  'muscle.flexor_hallucis_brevis': 'medial_head lateral_head',
  'muscle.adductor_hallucis': 'oblique_head transverse_head',
  'muscle.lateral_pterygoid': 'superior_head inferior_head',
  'muscle.digastric': 'anterior_belly posterior_belly',

  // ---- muscles of their own, shown as a place on the muscle they make up
  'muscle.iliocostalis.muscle.iliocostalis': 'lumborum thoracis cervicis',
  'muscle.longissimus.muscle.longissimus': 'thoracis cervicis capitis',
  'muscle.spinalis.muscle.spinalis': 'thoracis cervicis capitis',
  'muscle.semispinalis.muscle.semispinalis': 'thoracis cervicis capitis',
  'muscle.levatores_costarum.muscle.levatores_costarum': 'breves longi',
  'muscle.levator_ani.muscle.levator_ani': 'pubococcygeus puboanalis iliococcygeus',

  // ---- nerves of their own, shown as a place on the nerve they come from
  'nerve.mandibular': 'buccal_nerve lingual_nerve inferior_alveolar_nerve nerve_to_mylohyoid mental_nerve',
  'nerve.facial': 'chorda_tympani',
  'nerve.vestibulocochlear': 'vestibular_nerve',
  'nerve.musculocutaneous': 'lateral_cutaneous_forearm',
  'nerve.median': 'anterior_interosseous',
  'nerve.radial': 'posterior_interosseous inferior_lateral_cutaneous_arm posterior_cutaneous_forearm',
  'nerve.axillary': 'superior_lateral_cutaneous_arm',
  'nerve.superficial_fibular': 'medial_dorsal_cutaneous intermediate_dorsal_cutaneous',
};

export const MAIN_PARTS = new Set( Object.entries( LISTED ).flatMap( ( [ part, names ] ) => names.split( ' ' ).map( ( n ) => part + '.' + n ) ) );

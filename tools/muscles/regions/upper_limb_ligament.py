"""Right upper-limb ligaments and joint capsules (thread "Add ligaments to the whole body", 2026-12-18):
part id <- Z-Anatomy object name(s) (collection '3: Joints'). Grouped by joint as the textbooks do
(tools/ligaments/data_upper_limb.py has the tree). Several small Z-Anatomy pieces that textbooks name as one
ligament are joined (palmar radiocarpal, palmar ulnocarpal, the intercarpal sets). Order = node order.
The radiate carpal ligament (bands from the capitate) is a part of its own, as in TA98 (A03.5.11.103). Left out: the
ulnopisiform ligament (Z-Anatomy has it only unpaired, off the right hand) and Z-Anatomy's pisotriquetral ligament (TA98
has no such ligament: it is the capsule of the pisiform joint). "(refit)": not in the source or not as the textbooks have
it, made by tools/ligaments/refit/fit/fit_hand.py and fit_plates.py (see tools/muscles/parts.py)."""
_P = [
    # sternoclavicular joint
    ('sternoclavicular_capsule', ['Articular capsule of sternoclavicular joint']),
    ('sternoclavicular_disc', ['Articular disc of sternoclavicular joint']),
    ('anterior_sternoclavicular', ['Anterior sternoclavicular ligament']),
    ('posterior_sternoclavicular', ['Posterior sternoclavicular ligament']),
    ('interclavicular', ['Interclavicular ligament']),
    ('costoclavicular', ['Costoclavicular ligament']),
    # acromioclavicular joint (+ the coracoclavicular ligament)
    ('acromioclavicular_capsule', ['Articular capsule of acromioclavicular joint']),
    ('acromioclavicular_disc', ['Articular disc of acromioclavicular joint']),
    ('acromioclavicular', ['Acromioclavicular ligament']),
    ('conoid', ['Conoid ligament']),
    ('trapezoid', ['Trapezoid ligament']),
    # ligaments of the scapula itself
    ('coracoacromial', ['Coraco-acromial ligament']),
    ('superior_transverse_scapular', ['Superior transverse scapular ligament']),
    ('inferior_transverse_scapular', ['Inferior transverse scapular ligament']),
    # shoulder (glenohumeral) joint
    ('shoulder_capsule', ['Articular capsule of glenohumeral joint']),
    ('glenoid_labrum', ['Glenoid labrum']),
    ('coracohumeral', ['Coracohumeral ligament']),
    ('glenohumeral', ['Superior glenohumeral ligament', 'Middle glenohumeral ligament', 'Inferior glenohumeral ligament']),
    ('transverse_humeral', ['Transverse humeral ligament']),
    # elbow joint
    ('elbow_capsule', ['Articular capsule of elbow joint']),
    ('ulnar_collateral_elbow', ['Ulnar collateral ligament']),
    ('radial_collateral_elbow', ['Radial collateral ligament']),
    ('annular_radius', ['Annular ligament of radius']),
    ('quadrate', ['Quadrate ligament']),
    # radio-ulnar joints
    ('interosseous_membrane_forearm', ['Interosseous membrane of forearm']),
    ('oblique_cord', ['Oblique cord']),
    ('distal_radioulnar_disc', ['Articular disc of distal radio-ulnar joint']),
    ('dorsal_radioulnar', ['Dorsal radio-ulnar ligament']),
    ('palmar_radioulnar', ['Palmar radio-ulnar ligament']),
    # wrist (radiocarpal) joint
    ('wrist_capsule', ['Articular capsule of radiocarpal joint']),
    ('radial_collateral_wrist', ['Radial collateral ligament of wrist joint']),
    ('ulnar_collateral_wrist', ['Ulnar collateral ligament of wrist joint']),
    ('dorsal_radiocarpal', ['Dorsal radiocarpal ligament']),
    ('palmar_radiocarpal', ['Radioscaphocapitate ligament', 'Radiocapitate ligament']),
    ('dorsal_ulnocarpal', ['Dorsal ulnocarpal ligament (refit)']),
    ('palmar_ulnocarpal', ['Ulnolunate ligament', 'Ulnotriquetral ligament', 'Ulnocapitate ligament']),
    # intercarpal joints
    ('dorsal_intercarpal', ['Dorsal intercarpal ligaments', 'Dorsal scaphotriquetral ligament']),
    ('radiate_carpal', ['Radiate carpal ligament']),
    ('palmar_intercarpal', ['Scaphocapitate ligament', 'Triquetrocapitate ligament', 'Palmar scaphotriquetral ligament', 'Palmar lunotriquetral ligament', 'Palmar capitohamate ligament',
                            'Palmar trapezoideocapitate ligament', 'Triquetrohamate ligament', 'Scaphotrapeziotrapezoidal ligament']),
    ('interosseous_intercarpal', ['Scapholunate interosseous ligament', 'Lunotriquetral interosseous ligament', 'Capitohamate interosseous ligament',
                                  'Trapeziotrapezoidal interosseous ligament', 'Trapezoideocapitate interosseous ligament']),
    ('pisohamate', ['Pisohamate ligament']),
    ('pisometacarpal', ['Pisometacarpal ligament']),
    # carpometacarpal and intermetacarpal joints
    ('dorsal_carpometacarpal', ['Dorsal carpometacarpal ligaments']),
    ('palmar_carpometacarpal', ['Palmar carpometacarpal ligaments']),
    ('interosseous_carpometacarpal', ['Interosseous carpometacarpal ligaments (refit)']),
    ('thumb_carpometacarpal_capsule', ['Articular capsule of carpometacarpal joint of thumb (refit)']),
    ('anterior_oblique_thumb', ['Anterior oblique ligament of thumb (refit)']),
    ('posterior_oblique_thumb', ['Posterior oblique ligament of thumb (refit)']),
    ('dorsoradial_thumb', ['Dorsoradial ligament of thumb (refit)']),
    ('first_intermetacarpal', ['First intermetacarpal ligament (refit)']),
    ('dorsal_metacarpal', ['Dorsal metacarpal ligaments']),
    ('palmar_metacarpal', ['Palmar metacarpal ligaments']),
    ('interosseous_metacarpal', ['Interosseous metacarpal ligaments']),
    # metacarpophalangeal joints
    ('metacarpophalangeal_capsules', ['Articular capsules of metacarpophalangeal joints']),
    ('collateral_metacarpophalangeal', ['Collateral metacarpophalangeal ligaments']),
    ('palmar_metacarpophalangeal', ['Palmar ligaments of metacarpophalangeal joints (refit)']),
    ('deep_transverse_metacarpal', ['Deep transverse metacarpal ligament']),
    # interphalangeal joints
    ('proximal_interphalangeal_capsules', ['Articular capsules of proximal interphalangeal joints']),
    ('distal_interphalangeal_capsules', ['Articular capsules of distal interphalangeal joints']),
    ('collateral_interphalangeal_hand', ['Collateral interphalangeal ligaments of hand']),
    ('palmar_interphalangeal', ['Palmar interphalangeal ligaments']),
]
PARTS = [(f'lig.{n}_r', [f'{o}.r' for o in objs]) for n, objs in _P]
BONES = ['models/upper_limb/upper_limb_{level}.glb', 'models/thorax/thorax_{level}.glb']
BUDGET = {'full': 48000, 'medium': 24000, 'low': 9600}
MIN = {'full': 160, 'medium': 100, 'low': 60}

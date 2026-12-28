"""Which painted areas of the bones are joint surfaces, and which sheets of cartilage lie on them (read by repaint.py).

A sheet is named without "cart." and without its side, a bone without its side.

CARDS      A joint's card ("joint.ankle") colours on each of its bones the ground of these sheets. Bones of the card that
           carry no sheet (the ribs' own cartilages) keep what they have.
LANDMARKS  A landmark that names a joint surface of its bone, or the part of the bone that ends in one (the head of a rib),
           and the sheet on it.

Where a landmark is not simply the whole ground of its sheets:
  facing(sheet, bone, ...)      only the part that looks at these bones: of all the bones that the sheet's own bone meets
                                there (MEETS), one of them has its cartilage nearest
  between(sheet, pair, ...)     the same for a card: on each bone what looks at the bones it is paired with
  toward(sheet, a, b)           only the part nearer to the point a than to the point b (right side; the left is its mirror image)
  touching(sheet, part, mm)     the sheet's ground, and the bone within so many mm of that part of the model (the first notch
                                of the manubrium holds its rib's cartilage without a joint surface)
  grown(sheet, mm)              the ground and so much of the bone round it
"""
SIDES = ('r', 'l')
CUN = ('medial_cuneiform', 'intermediate_cuneiform', 'lateral_cuneiform')
NECK = tuple(f'vertebra_c{i}' for i in range(3, 8))
CHEST = tuple(f'vertebra_t{i}' for i in range(1, 13))
LOINS = tuple(f'vertebra_l{i}' for i in range(1, 6))
SPINE = ('axis',) + NECK + CHEST + LOINS + ('sacrum',)


def facing(sheet, *bones):
    return {'sheets': (sheet,), 'facing': bones}


def between(sheet, *pairs):
    return {'sheets': (sheet,) if isinstance(sheet, str) else sheet, 'pairs': pairs}


def toward(sheet, a, b):
    return {'sheets': (sheet,), 'toward': (a, b)}


def touching(sheet, part, mm):
    return {'sheets': (sheet,), 'touching': (part, mm / 1000)}


def grown(sheet, mm):
    return {'sheets': (sheet,), 'grown': mm / 1000}


def ray(kind, i, hand=False):
    return f'{kind}_phalanx_{"hand_" if hand else ""}{i}'


# every two bones that one sheet joins (only for the sheets that a table below divides), and the sheets that lie on the
# other bone where they are not the same
MEETS = {
    'trochlea_of_talus': [('talus', 'tibia'), ('talus', 'fibula')],
    'subtalar': [('talus', 'calcaneus')],
    'talocalcaneonavicular': [('talus', 'navicular'), ('talus', 'calcaneus')],
    'cuneonavicular': [('navicular', c) for c in CUN],
    'tarsometatarsal': [('medial_cuneiform', 'metatarsal_1'), ('medial_cuneiform', 'metatarsal_2'), ('intermediate_cuneiform', 'metatarsal_2'),
                        ('lateral_cuneiform', 'metatarsal_2'), ('lateral_cuneiform', 'metatarsal_3'), ('lateral_cuneiform', 'metatarsal_4'),
                        ('cuboid', 'metatarsal_4'), ('cuboid', 'metatarsal_5')],
    'intermetatarsal': [(f'metatarsal_{i}', f'metatarsal_{i + 1}') for i in (2, 3, 4)],
    'interphalangeal_foot': [(ray('proximal', 1), ray('distal', 1))] + [p for i in range(2, 6) for p in (
        (ray('proximal', i), ray('middle', i)), (ray('middle', i), ray('distal', i)))],
    'intercarpal': [('scaphoid', 'lunate'), ('lunate', 'triquetrum'), ('trapezium', 'trapezoid'), ('trapezoid', 'capitate'), ('capitate', 'hamate'),
                    ('scaphoid', 'trapezium'), ('scaphoid', 'trapezoid'), ('scaphoid', 'capitate'), ('lunate', 'capitate'), ('lunate', 'hamate'),
                    ('triquetrum', 'hamate'), ('triquetrum', 'pisiform')],
    'carpometacarpal': [('trapezium', 'metacarpal_1'), ('trapezium', 'metacarpal_2'), ('trapezoid', 'metacarpal_2'), ('capitate', 'metacarpal_2'),
                        ('capitate', 'metacarpal_3'), ('capitate', 'metacarpal_4'), ('hamate', 'metacarpal_4'), ('hamate', 'metacarpal_5')],
    'costal_facets': [(f'vertebra_t{i}', f'rib_{k}') for i in range(1, 13) for k in ((i, i + 1) if i < 10 else (i,))],
    'zygapophysial': list(zip(SPINE, SPINE[1:])),
}
# A facet that stands so far from the one it meets that the neighbours round the corner are nearer (the trapezoid's for the
# scaphoid, 4 mm and more): it is known by the way it faces, on the right side, and by how many degrees another place may
# face elsewhere and still belong to it. {(sheet, bone): (the bone it meets, the way, degrees)}
FACES = {('intercarpal', 'trapezoid'): ('scaphoid', (0.27, 0.92, -0.29), 40)}
ACROSS = {'trochlea_of_talus': ('distal_tibia', 'lateral_malleolus'), 'costal_facets': ('heads_of_ribs',)}

TMT = MEETS['tarsometatarsal']
CARDS = {
    # --- leg
    'joint.knee': ('femoral_condyles', 'tibial_plateau', 'patella'),
    'joint.superior_tibiofibular': ('fibular_facet_of_tibia', 'head_of_fibula'),
    'joint.ankle': ('distal_tibia', 'lateral_malleolus', 'trochlea_of_talus'),
    'joint.subtalar': between(('subtalar', 'talocalcaneonavicular'), ('talus', 'calcaneus')),   # (its card: all three facets)
    'joint.talonavicular': between('talocalcaneonavicular', ('talus', 'navicular')),
    'joint.calcaneocuboid': ('calcaneocuboid',),
    'joint.cuneonavicular': ('cuneonavicular',),
    'joint.intercuneiform': ('intercuneiform',),
    'joint.cuneocuboid': ('cuneocuboid',),
    'joint.tarsometatarsal_1': between('tarsometatarsal', *[p for p in TMT if p[1] == 'metatarsal_1']),
    'joint.tarsometatarsal_2': between('tarsometatarsal', *[p for p in TMT if p[1] == 'metatarsal_2']),
    'joint.tarsometatarsal_3': between('tarsometatarsal', *[p for p in TMT if p[1] == 'metatarsal_3']),
    'joint.tarsometatarsal_4_5': between('tarsometatarsal', *[p for p in TMT if p[0] == 'cuboid']),
    **{f'joint.intermetatarsal_{i}_{i + 1}': between('intermetatarsal', (f'metatarsal_{i}', f'metatarsal_{i + 1}')) for i in (2, 3, 4)},
    **{f'joint.metatarsophalangeal_{i}': ('metatarsophalangeal',) for i in range(1, 6)},
    'joint.interphalangeal_foot_1': ('interphalangeal_foot',),
    **{f'joint.proximal_interphalangeal_{i}': between('interphalangeal_foot', (ray('proximal', i), ray('middle', i))) for i in range(2, 6)},
    **{f'joint.distal_interphalangeal_{i}': between('interphalangeal_foot', (ray('middle', i), ray('distal', i))) for i in range(2, 6)},
    # --- pelvis
    'joint.pubic_symphysis': ('symphysial_surface',),
    'joint.sacroiliac': ('auricular_surface_of_hip_bone', 'auricular_surface_of_sacrum'),
    # --- arm
    'joint.distal_radioulnar': ('ulnar_notch_of_radius', 'head_of_ulna'),
    'joint.radiocarpal': ('carpal_surface_of_radius', 'proximal_carpal_row'),
    'joint.intercarpal': between('intercarpal', *MEETS['intercarpal'][:5]),
    'joint.midcarpal': between('intercarpal', *MEETS['intercarpal'][5:11]),
    'joint.pisiform': between('intercarpal', *MEETS['intercarpal'][11:]),
    'joint.carpometacarpal': ('carpometacarpal',),
    'joint.carpometacarpal_thumb': between('carpometacarpal', ('trapezium', 'metacarpal_1')),
    'joint.intermetacarpal': ('intermetacarpal',),
    'joint.metacarpophalangeal': ('metacarpophalangeal',),
    'joint.interphalangeal_hand': ('interphalangeal_hand',),
    # --- spine, ribs, jaw
    'joint.atlanto_occipital': ('superior_articular_surface_of_atlas',),
    'joint.atlanto_axial_lateral': ('lateral_atlanto_axial',),
    'joint.atlanto_axial_median': ('facet_for_dens', 'dens'),
    'joint.facet': ('zygapophysial',),
    'joint.lumbosacral': between('zygapophysial', ('vertebra_l5', 'sacrum')),
    'joint.costovertebral': ('costal_facets', 'heads_of_ribs'),
    'joint.costotransverse': ('transverse_costal_facets', 'tubercles_of_ribs'),
    'joint.sternocostal': touching('costal_notches', 'cartilage.costal_1', 0.6),
    'joint.temporomandibular': ('mandibular_fossa', 'head_of_mandible'),
}
ELSEWHERE = {'joint.sternocostal@manubrium'}     # painted by tools/landmark_levels/cage.py

# the roof of the jaw's socket and the crest of the tubercle in front of it (joints_skull.py): the socket is hollow up to
# half way between them, the tubercle bulges from there on
ROOF, CREST = (-0.0480, 1.5812, 0.0055), (-0.0455, 1.5768, 0.0148)
# the front and the back of the dens, where its two facets are
FRONT, BACK = (0.0, 1.5449, -0.0033), (0.0, 1.5428, -0.0141)
# the two faces of the tibia's lower joint surface meet at an edge that runs from front to back: a place on the malleolus and one
# under the shaft, straight across it. VTT gives each face a name of its own (page 104), as Terminologia Anatomica does.
MALLEOLUS, SHAFT = (-0.0528, 0.0807, -0.0377), (-0.0702, 0.0901, -0.0409)
# the heel bone's middle and anterior facet, which the source marks as one surface with a waist: a place on either side of
# the waist, straight across it. The middle one lies on the sustentaculum tali (Gray 1918; Wikipedia), which ends there.
MIDDLE, ANTERIOR = (-0.0639, 0.0568, -0.0335), (-0.0688, 0.0554, -0.0304)

LANDMARKS = {
    # --- leg and pelvis
    'hip_bone.symphysial_surface': ('symphysial_surface',),
    'hip_bone.auricular_surface': ('auricular_surface_of_hip_bone',),
    'sacrum.auricular_surface': ('auricular_surface_of_sacrum',),
    'tibia.inferior_articular_surface': toward('distal_tibia', SHAFT, MALLEOLUS),
    'tibia.malleolar_articular_facet': toward('distal_tibia', MALLEOLUS, SHAFT),
    'fibula.malleolar_articular_facet': ('lateral_malleolus',),
    'talus.lateral_malleolar_facet': facing('trochlea_of_talus', 'fibula'),
    'calcaneus.posterior_talar_facet': ('subtalar',),
    'calcaneus.middle_talar_facet': toward('talocalcaneonavicular', MIDDLE, ANTERIOR),
    'calcaneus.anterior_talar_facet': toward('talocalcaneonavicular', ANTERIOR, MIDDLE),
    'navicular.talar_articular_surface': ('talocalcaneonavicular',),
    'cuboid.calcaneal_articular_surface': ('calcaneocuboid',),
    'cuboid.lateral_cuneiform_facet': ('cuneocuboid',),
    'lateral_cuneiform.cuboid_facet': ('cuneocuboid',),
    'medial_cuneiform.metatarsal_1_facet': facing('tarsometatarsal', 'metatarsal_1'),
    'medial_cuneiform.metatarsal_2_facet': facing('tarsometatarsal', 'metatarsal_2'),
    'intermediate_cuneiform.metatarsal_2_facet': ('tarsometatarsal',),
    'lateral_cuneiform.metatarsal_3_facet': facing('tarsometatarsal', 'metatarsal_3'),
    'cuboid.metatarsal_4_facet': facing('tarsometatarsal', 'metatarsal_4'),
    'cuboid.metatarsal_5_facet': facing('tarsometatarsal', 'metatarsal_5'),
    **{f'{c}.navicular_facet': ('cuneonavicular',) for c in CUN},
    **{f'navicular.{c}_facet': facing('cuneonavicular', c) for c in CUN},
    # --- arm
    'radius.ulnar_notch': ('ulnar_notch_of_radius',),
    'radius.carpal_articular_surface': ('carpal_surface_of_radius',),
    # --- skull
    'temporal_bone.mandibular_fossa': toward('mandibular_fossa', ROOF, CREST),
    'temporal_bone.articular_tubercle': toward('mandibular_fossa', CREST, ROOF),
    'occipital_bone.condyle': ('occipital_condyle',),
    # --- spine
    'atlas.superior_articular_surface': ('superior_articular_surface_of_atlas',),
    'atlas.inferior_articular_surface': ('lateral_atlanto_axial',),
    'atlas.facet_for_dens': ('facet_for_dens',),
    'axis.superior_articular_facet': ('lateral_atlanto_axial',),
    'axis.anterior_articular_facet_of_dens': toward('dens', FRONT, BACK),
    'axis.posterior_articular_facet_of_dens': toward('dens', BACK, FRONT),
    **{f'vertebra_t{i}.superior_costal_facet': facing('costal_facets', f'rib_{i}') for i in range(1, 10)},
    **{f'vertebra_t{i}.inferior_costal_facet': facing('costal_facets', f'rib_{i + 1}') for i in range(1, 10)},
    **{f'vertebra_t{i}.costal_facet': ('costal_facets',) for i in range(10, 13)},
    **{f'vertebra_t{i}.transverse_costal_facet': ('transverse_costal_facets',) for i in range(1, 11)},
    **{f'{v}.superior_articular_facet': facing('zygapophysial', SPINE[SPINE.index(v) - 1]) for v in LOINS},
    **{f'{v}.inferior_articular_facet': facing('zygapophysial', SPINE[SPINE.index(v) + 1]) for v in LOINS},
    # --- ribs and breastbone. The head is the thick end that carries the two facets with the ridge between them, the
    # tubercle the bump that carries the facet for the vertebra's transverse process and a rough part beside it (Gray 1918;
    # TeachMeAnatomy, "The ribs"); the ridge, the neck and the two facets of the second rib's head (one ground here) are painted
    # by tools/landmark_levels/cage.py, as are the notches of the manubrium. The first, eleventh and twelfth rib have fewer landmarks.
    **{f'rib_{i}_{s}.head': grown('heads_of_ribs', 3.5) for i in range(1, 13) for s in SIDES},
    **{f'rib_{i}_{s}.tubercle': grown('tubercles_of_ribs', 3.0) for i in range(1, 11) for s in SIDES},
    **{f'rib_{i}_{s}.articular_facets_of_head': ('heads_of_ribs',) for i in range(3, 10) for s in SIDES},
    'sternum_body.costal_notches': ('costal_notches',),
}

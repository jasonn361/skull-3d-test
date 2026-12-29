"""What tools/vtt_landmarks/build.py writes: the landmarks that the app's textbook (VTT) teaches and the app had none for
(2026-12-28), with their names, facts, sources and the rows of the Relations tab.

VTT = the lecture of the Võ Trường Toản university, by the pages of the printed book: ribs and breastbone p. 53 to 55, hip bone
p. 99, sacrum p. 50 and 51, femur p. 101, tibia p. 104, foot p. 106 and 107; the skull (SKULL below): frontal bone p. 16
and 17, occipital bone p. 17, sphenoid p. 18 to 20, parietal bone p. 20, temporal bone p. 22, cheekbone p. 24. Every fact has a second
source that agrees with it. The sentences are the app's own. Where the books of the two languages differ the English sentence follows the English books and the
Vietnamese one VTT (the person's rule, 2026-12-28): the heads of the metatarsals on which the arches of the foot rest, the navicular in the
transverse arch, the groove of the second rib, the plate of the ethmoid that the sphenoidal crest joins."""

VTT = 'vtt-bai-giang-giai-phau-2026'
AXIAL, LIMBS = (f'https://www.elsevier.com/resources/anatomy/skeletal-system/{x}-skeleton/' for x in ('axial', 'appendicular'))
READ = {'licence': 'all rights reserved; read and cite only', 'use': 'cite', 'lang': 'en'}


def elsevier(home, title, page):
    return {'id': 'elsevier-' + page.split('/')[0], 'title': f'{title} (Elsevier Complete Anatomy)', 'publisher': 'elsevier', 'url': home + page, **READ}


SOURCES = [
    elsevier(AXIAL, 'Second rib', 'second-rib/23320'), elsevier(AXIAL, 'Angle of second rib', 'angle-of-second-rib/16782'), elsevier(AXIAL, 'Tenth rib', 'tenth-rib/20248'),
    elsevier(AXIAL, 'Crest of neck of ninth rib', 'crest-of-neck-of-ninth-rib/21156'), elsevier(AXIAL, 'Transverse ridges of sternum', 'transverse-ridges-of-sternum/16725'),
    elsevier(AXIAL, 'Lateral part of sacrum', 'lateral-part-of-sacrum-right/22619'), elsevier(AXIAL, 'Lateral surface of sacrum', 'lateral-surface-of-sacrum-left/22012'),
    elsevier(LIMBS, 'Gluteal surface of ilium', 'gluteal-surface-of-ilium/22154'), elsevier(LIMBS, 'Pelvic surface of body of ischium', 'pelvic-surface-of-body-of-ischium/23331'),
    elsevier(LIMBS, 'Intercondylar line', 'intercondylar-line/18902'), elsevier(LIMBS, 'Medial malleolar facet', 'medial-malleolar-facet/18609'),
    elsevier(LIMBS, 'Tuberosity of first metatarsal bone', 'tuberosity-of-first-metatarsal-bone/22485'),
    *({'id': f'grays-{i}-1918', 'title': f"Gray's Anatomy (1918): {t} (theodora.com)", 'publisher': 'gray', 'url': f'https://theodora.com/anatomy/{p}.html', 'licence': 'public domain text', 'use': 'cite', 'lang': 'en'}
      for i, t, p in (('ribs', 'The Ribs', 'the_ribs'), ('sternum', 'The Sternum', 'the_sternum'), ('arches', 'Arches of the Foot', 'arches_of_the_foot'), ('zygomatic', 'The Zygomatic Bone', 'the_zygomatic_bone'))),
    {'id': 'gpnotebook-second-rib', 'title': 'Second rib', 'publisher': 'gpnotebook', 'url': 'https://gpnotebook.com/pages/uncategorised/second-rib', **READ},
    *({'id': 'radiopaedia-' + p, 'title': t, 'publisher': 'radiopaedia', 'url': 'https://radiopaedia.org/articles/' + p, 'licence': 'CC BY-NC-SA 3.0; read and cite only', 'use': 'cite', 'lang': 'en'}
      for t, p in (('Knee', 'knee'), ('Transverse arch of the foot', 'transverse-arch-of-the-foot'), ('Longitudinal arch of the foot', 'longitudinal-arch-of-the-foot'), ('Femoral anteversion', 'femoral-anteversion'), ('Sternal body', 'sternal-body'))),
    {'id': 'imaios-intercondylar-line', 'title': 'Intercondylar line (IMAIOS e-Anatomy)', 'publisher': 'imaios', 'url': 'https://www.imaios.com/en/e-anatomy/anatomical-structures/intercondylar-line-1155012', **READ},
    {'id': 'wp-arches-of-the-foot', 'title': 'Arches of the foot', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Arches_of_the_foot', 'licence': 'CC BY-SA 4.0', 'use': 'cite', 'lang': 'en'},
    {'id': 'wp-lower-extremity-of-femur', 'title': 'Lower extremity of femur', 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/Lower_extremity_of_femur', 'licence': 'CC BY-SA 4.0', 'use': 'cite', 'lang': 'en'},
    {'id': 'ao-modified-stoppa', 'title': 'Modified Stoppa approach to the acetabulum (AO Surgery Reference)', 'publisher': 'ao', 'url': 'https://surgeryreference.aofoundation.org/orthopedic-trauma/adult-trauma/acetabulum/approach/modified-stoppa-approach', **READ},
    {'id': 'msk-acetabulum', 'title': 'Anatomy of the acetabulum (Musculoskeletal Key)', 'publisher': 'musculoskeletalkey', 'url': 'https://musculoskeletalkey.com/2-1-anatomy-of-the-acetabulum', **READ},
    # --- the skull
    elsevier(AXIAL, 'Frontal angle of parietal bone', 'frontal-angle-of-parietal-bone/18735'), elsevier(AXIAL, 'Occipital angle of parietal bone', 'occipital-angle-of-parietal-bone/23933'),
    elsevier(AXIAL, 'Groove for superior sagittal sinus (frontal part)', 'groove-for-superior-sagittal-sinus-frontal-part/20941'),
    {'id': 'elsevier-zygomaticotemporal-nerve', 'title': 'Zygomaticotemporal nerve (Elsevier Complete Anatomy)', 'publisher': 'elsevier', 'url': 'https://www.elsevier.com/resources/anatomy/nervous-system/peripheral-nervous-system/zygomaticotemporal-nerve/24943', **READ},
    {'id': 'kh-superior-sagittal-sinus', 'title': 'Superior sagittal sinus (Kenhub)', 'publisher': 'kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/superior-sagittal-sinus', **READ},
    *({'id': 'wp-' + p.lower().replace('_', '-'), 'title': p.replace('_', ' '), 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/' + p, 'licence': 'CC BY-SA 4.0', 'use': 'cite', 'lang': 'en'}
      for p in ('Superior_sagittal_sinus', 'Arachnoid_granulation', 'Lateral_parts_of_occipital_bone', 'Zygomaticotemporal_nerve', 'Zygomatic_nerve')),
    *({'id': 'radiopaedia-' + i, 'title': t, 'publisher': 'radiopaedia', 'url': 'https://radiopaedia.org/articles/' + p, 'licence': 'CC BY-NC-SA 3.0; read and cite only', 'use': 'cite', 'lang': 'en'}
      for i, t, p in (('petrous-part', 'Petrous part of temporal bone', 'petrous-part-of-temporal-bone'), ('zygoma', 'Zygoma', 'zygoma-1'), ('arachnoid-granulation', 'Arachnoid granulation', '1818'))),
    elsevier(AXIAL, 'Sphenoidal crest', 'sphenoidal-crest/17268'), elsevier(AXIAL, 'Inferior surface of body of sphenoid bone', 'inferior-surface-of-body-of-sphenoid-bone/20276'),
    {'id': 'radiopaedia-body-of-sphenoid', 'title': 'Body of sphenoid', 'publisher': 'radiopaedia', 'url': 'https://radiopaedia.org/articles/body-of-sphenoid', 'licence': 'CC BY-NC-SA 3.0; read and cite only', 'use': 'cite', 'lang': 'en'}, elsevier(AXIAL, 'Scaphoid fossa', 'scaphoid-fossa-right/19131'), elsevier(AXIAL, 'Squamous part of frontal bone', 'squamous-part-of-frontal-bone/20267'),
    elsevier(AXIAL, 'Nasal part of frontal bone', 'nasal-part-of-frontal-bone/23837'), {'id': 'kh-medial-wall-nasal-cavity', 'title': 'Medial wall of the nasal cavity (Kenhub)', 'publisher': 'kenhub', 'url': 'https://www.kenhub.com/en/library/anatomy/medial-wall-of-the-nasal-cavity', **READ},
    *({'id': 'wp-' + p.lower().replace('_', '-'), 'title': p.replace('_', ' '), 'publisher': 'wikipedia', 'url': 'https://en.wikipedia.org/wiki/' + p, 'licence': 'CC BY-SA 4.0', 'use': 'cite', 'lang': 'en'} for p in ('Pterygoid_fossa', 'Scaphoid_fossa')),
    {'id': 'radiopaedia-pterygoid-processes', 'title': 'Pterygoid processes', 'publisher': 'radiopaedia', 'url': 'https://radiopaedia.org/articles/48274', 'licence': 'CC BY-NC-SA 3.0; read and cite only', 'use': 'cite', 'lang': 'en'},
    {'id': 'pmc-granular-foveolae-2023', 'title': 'Granular foveolae in the groove of the sigmoid sinus: an anatomical study (2023)', 'publisher': 'pmc', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC10125250', **READ},
    {'id': 'pmc-femoral-anteversion-2020', 'title': 'Femoral anteversion: significance and measurement (Journal of Anatomy, 2020)', 'publisher': 'pmc', 'url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC7542196', **READ},
    {'id': 'springer-quadrilateral-plate-2024', 'title': 'The quadrilateral plate of the acetabulum (Archives of Orthopaedic and Trauma Surgery, 2024)', 'publisher': 'springer', 'url': 'https://link.springer.com/article/10.1007/s00402-024-05698-4', **READ},
]

ROMAN = {2: 'II', 3: 'III', 4: 'IV', 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII', 9: 'IX', 10: 'X'}
NTH = {2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth', 6: 'sixth', 7: 'seventh', 8: 'eighth', 9: 'ninth', 10: 'tenth'}
OF = {2: 'secundae', 3: 'tertiae', 4: 'quartae', 5: 'quintae', 6: 'sextae', 7: 'septimae', 8: 'octavae', 9: 'nonae', 10: 'decimae'}

# id: names (vi, en, Latin, other Vietnamese names); kind, depth; its facts (the end of the id, the kind, vi, en, sources, more),
# the first says what it is; its card: how many of these facts stand in the first lines, and what it says beyond them (vi, en,
# facts, whether in the first lines); others: what the questions offer beside it, where the bone's own landmarks do not do
LANDMARKS = {}
# facts of cards that are there already, and the line that brings each to its card (True: in the first lines): card, fact, line
MORE = [
    ('rib_10.angle', ('distance', 'shape', 'Từ xương sườn II đến xương sườn X, khoảng cách từ góc sườn đến củ sườn tăng dần.', 'From the second to the tenth rib, the angle lies progressively farther from the tubercle.',
                      ['grays-ribs-1918', 'elsevier-angle-of-second-rib'])),
    ('femur.neck', ('anteversion', 'shape', 'Cổ xương đùi còn hướng ra trước, tạo với mặt phẳng đi qua hai lồi cầu một góc gọi là góc ngả trước.',
                    'The neck of the femur is also inclined anteriorly; the angle it forms with the plane of the two condyles is called the angle of anteversion.', [VTT, 'radiopaedia-femoral-anteversion', 'pmc-femoral-anteversion-2020'])),
]


def ribs():
    """The second and the tenth rib get what the third to the ninth have; all nine get the crest of the neck."""
    for i in range(2, 11):
        r, e, la = ROMAN[i], NTH[i], OF[i]
        LANDMARKS[f'rib_{i}.crest_of_neck'] = {
            'names': (f'mào cổ sườn {r}', f'crest of the neck of the {e} rib', f'crista colli costae {la}', ['mào cổ sườn']), 'kind': 'line', 'depth': 'all', 'after': 'neck',
            'facts': [('identity', 'identity', f'Mào cổ sườn {r} là gờ xương sắc ở bờ trên của cổ sườn {r}.', f'The crest of the neck of the {e} rib is the sharp ridge on the superior border of its neck.',
                       ['grays-ribs-1918', 'elsevier-crest-of-neck-of-ninth-rib', VTT])],
            'more': [('Dây chằng sườn – mỏm ngang trên bám vào mào cổ sườn.', 'The superior costotransverse ligament is attached to the crest of the neck.', ['f.rib_6.crest_of_neck.ligament'], False)]}
    LANDMARKS['rib_6.crest_of_neck']['facts'].append(('ligament', 'relation', 'Dây chằng sườn – mỏm ngang trên bám vào mào cổ sườn.', 'The superior costotransverse ligament is attached to the crest of the neck.',
                                                      ['grays-ribs-1918', 'elsevier-crest-of-neck-of-ninth-rib', 'wp-superior-costotransverse-ligament'])); LANDMARKS['rib_6.crest_of_neck']['more'] = []
    for i, own in ((2, 'elsevier-second-rib'), (10, 'elsevier-tenth-rib')):
        r, e, la = ROMAN[i], NTH[i], OF[i]
        LANDMARKS[f'rib_{i}.neck'] = {
            'names': (f'cổ sườn {r}', f'neck of the {e} rib', f'collum costae {la}', ['cổ sườn']), 'kind': 'area', 'depth': 'core', 'after': 'head',
            'facts': [('identity', 'identity', f'Cổ sườn {r} là đoạn dẹt nối đầu sườn với thân sườn, nằm sát phía trong củ sườn.', f'The neck of the {e} rib is the flat part that joins the head to the body, immediately medial to the tubercle.',
                       ['tma-ribs', 'kh-ribs', 'wp-rib-cage', own])], 'more': []}
        LANDMARKS[f'rib_{i}.tubercle'] = {
            'names': (f'củ sườn {r}', f'tubercle of the {e} rib', f'tuberculum costae {la}', ['củ sườn']), 'kind': 'point', 'depth': 'core', 'after': 'neck',
            'facts': [('identity', 'identity', f'Củ sườn {r} là mấu nhô ở mặt sau xương sườn, nơi cổ sườn nối với thân sườn.', f'The tubercle of the {e} rib is the prominence on the posterior surface of the rib, where the neck joins the body.',
                       ['tma-ribs', 'kh-ribs', own])],
            'more': [(f'Diện khớp của củ sườn tiếp khớp với mỏm ngang đốt sống ngực {r} tại khớp sườn – mỏm ngang.', f'Its facet articulates with the transverse process of the {e} thoracic vertebra at the costotransverse joint.',
                      ['f.rib_6.tubercle.costotransverse'], True)]}
    LANDMARKS['rib_2.articular_facets_of_head'] = {
        'names': ('diện khớp đầu sườn II', 'articular facets of the head of the second rib', 'facies articularis capitis costae secundae', ['mặt khớp đầu sườn II', 'diện khớp đầu sườn', 'mặt khớp đầu sườn']), 'kind': 'area', 'depth': 'all',
        'after': 'head',
        'facts': [('identity', 'identity', 'Hai diện khớp đầu sườn II tiếp khớp với thân đốt sống ngực I và thân đốt sống ngực II.', 'The two facets of the head of the second rib articulate with the bodies of the first and second thoracic vertebrae.',
                   ['kh-ribs', 'dartmouth-bha-thorax-skeleton', 'tma-ribs'])], 'more': []}
    LANDMARKS['rib_2.crest_of_head'] = {
        'names': ('mào đầu sườn II', 'crest of the head of the second rib', 'crista capitis costae secundae', ['mào đầu sườn']), 'kind': 'line', 'depth': 'core', 'after': 'articular_facets_of_head',
        'facts': [('identity', 'identity', 'Mào đầu sườn II là gờ nhỏ ngăn cách hai diện khớp của đầu sườn.', 'The crest of the head of the second rib is the small ridge between the two facets of its head.',
                   ['kh-ribs', 'wp-rib', 'elsevier-second-rib', VTT])],
        'more': [('Dây chằng trong khớp nối mào đầu sườn với đĩa gian đốt sống.', 'An intra-articular ligament connects the crest to the intervertebral disc.', ['f.rib_6.crest_of_head.ligament'], True)]}
    LANDMARKS['rib_2.angle'] = {
        'names': ('góc sườn II', 'angle of the second rib', 'angulus costae secundae', ['góc sườn']), 'kind': 'line', 'depth': 'core', 'after': 'tubercle',
        'facts': [('identity', 'identity', 'Góc sườn II là chỗ thân sườn uốn cong ra trước; góc này không rõ và nằm gần củ sườn.', 'The angle of the second rib is where the body turns forwards; it is slight and lies close to the tubercle.',
                   ['grays-ribs-1918', 'elsevier-angle-of-second-rib', 'kh-ribs'])],
        'more': [(MORE[0][1][2], MORE[0][1][3], ['f.rib_10.angle.distance'], False)]}
    LANDMARKS['rib_10.angle'] = {
        'names': ('góc sườn X', 'angle of the tenth rib', 'angulus costae decimae', ['góc sườn']), 'kind': 'line', 'depth': 'core', 'after': 'tubercle',
        'facts': [('identity', 'identity', 'Góc sườn X là chỗ thân sườn uốn cong ra trước, ở phía ngoài củ sườn.', 'The angle of the tenth rib is where the body turns forwards, lateral to the tubercle.',
                   ['kh-ribs', 'dartmouth-bha-thorax-skeleton', 'wp-rib-cage']), MORE.pop(0)[1]], 'more': []}
    LANDMARKS['rib_2.costal_groove'] = {
        'names': ('rãnh sườn II', 'costal groove of the second rib', 'sulcus costae secundae', ['rãnh sườn']), 'kind': 'line', 'depth': 'core', 'after': 'body',
        'facts': [('identity', 'identity', 'Rãnh sườn II là rãnh nông ở phần sau của mặt trong xương sườn.', 'The costal groove of the second rib is short and faint and lies on the posterior part of the internal surface.',
                   [VTT, 'gpnotebook-second-rib', 'grays-ribs-1918'])], 'more': []}
    LANDMARKS['rib_10.costal_groove'] = {
        'names': ('rãnh sườn X', 'costal groove of the tenth rib', 'sulcus costae decimae', ['rãnh sườn']), 'kind': 'line', 'depth': 'core', 'after': 'body',
        'facts': [('identity', 'identity', 'Rãnh sườn X chạy dọc bờ dưới, ở mặt trong thân sườn.', 'The costal groove of the tenth rib runs along the inferior border of the internal surface of the body.', ['tma-ribs', 'kh-ribs', VTT, 'elsevier-tenth-rib'])],
        'more': [('Tĩnh mạch, động mạch và thần kinh gian sườn nằm trong rãnh, theo thứ tự từ trên xuống.', 'The groove contains the intercostal vein, artery and nerve, in that order from above downwards.', ['f.rib_6.costal_groove.contents'], True)]}


ribs()

LANDMARKS.update({
    'sternum_body.transverse_ridges': {
        'names': ('các mào ngang của thân ức', 'transverse ridges of the body of the sternum', None, ['mào ngang']), 'kind': 'line', 'depth': 'all', 'after': 'costal_notches', 'others': ['sternum_body.costal_notches', 'manubrium.jugular_notch', 'manubrium.clavicular_notch'],
        'facts': [('identity', 'identity', 'Các mào ngang là ba gờ xương mờ chạy ngang mặt trước thân ức, ngang mức các khuyết sườn III, IV và V.',
                   'The transverse ridges are three faint ridges that cross the anterior surface of the body of the sternum, level with the third, fourth and fifth costal notches.', ['grays-sternum-1918', 'elsevier-transverse-ridges-of-sternum']),
                  ('fusion', 'development', 'Các mào ngang là vết tích của chỗ các đốt của thân ức dính liền với nhau.', 'The transverse ridges mark the lines along which the segments of the body of the sternum fused.',
                   [VTT, 'elsevier-transverse-ridges-of-sternum', 'radiopaedia-sternal-body'])], 'more': []},
    'hip_bone.gluteal_surface': {
        'names': ('diện mông', 'gluteal surface', 'facies glutea', ['mặt mông']), 'kind': 'area', 'depth': 'core', 'after': 'iliac_fossa',
        'facts': [('identity', 'identity', 'Diện mông là mặt ngoài của cánh chậu, nằm phía trên ổ cối.', 'The gluteal surface is the lateral surface of the wing of the ilium, above the acetabulum.', [VTT, 'elsevier-gluteal-surface-of-ilium', 'grays-hip-bone']),
                  ('lines', 'shape', 'Ba đường mông sau, trước và dưới chia diện mông thành bốn khu.', 'The posterior, anterior and inferior gluteal lines divide the gluteal surface into four areas.', [VTT, 'elsevier-gluteal-surface-of-ilium', 'grays-hip-bone'])],
        'first': 2,
        'more': [('Cơ mông lớn có nguyên ủy ở khu sau đường mông sau, cơ mông nhỡ ở khu giữa đường mông sau và đường mông trước, còn cơ mông bé ở khu giữa đường mông trước và đường mông dưới.',
                  'Gluteus maximus arises behind the posterior gluteal line, gluteus medius between the posterior and anterior gluteal lines, and gluteus minimus between the anterior and inferior gluteal lines.',
                  ['f.hip_bone.posterior_gluteal_line.gluteus_maximus', 'f.hip_bone.ilium.gluteus_medius', 'f.hip_bone.ilium.gluteus_minimus'], False)]},
    'hip_bone.quadrilateral_surface': {
        'names': ('diện vuông', 'quadrilateral surface', None, []), 'kind': 'area', 'depth': 'all', 'after': 'acetabular_notch',
        'facts': [('identity', 'identity', 'Diện vuông là vùng xương phẳng ở mặt trong xương chậu, nằm dưới đường cung và ứng với đáy ổ cối.',
                   'The quadrilateral surface is the flat area on the medial surface of the hip bone, below the arcuate line and opposite the floor of the acetabulum.', [VTT, 'msk-acetabulum', 'springer-quadrilateral-plate-2024']),
                  ('obturator_internus', 'attachment', 'Cơ bịt trong có một phần nguyên ủy ở diện vuông.', 'Obturator internus takes part of its origin from the quadrilateral surface.',
                   ['elsevier-pelvic-surface-of-body-of-ischium', 'ao-modified-stoppa', VTT], {'relation': 'origin', 'object': {'vi': 'cơ bịt trong', 'en': 'obturator internus'}})], 'more': []},
    'sacrum.lateral_part': {
        'names': ('phần bên xương cùng', 'lateral part of the sacrum', 'pars lateralis ossis sacri', []), 'kind': 'area', 'depth': 'core', 'after': 'ala',
        'facts': [('identity', 'identity', 'Phần bên là phần xương cùng nằm ngoài các lỗ cùng, do các mỏm ngang dính liền với nhau tạo nên.',
                   'The lateral part is the part of the sacrum lateral to the sacral foramina, formed by the fused transverse processes.', ['elsevier-lateral-part-of-sacrum-right', 'kh-sacrum', VTT]),
                  ('taper', 'shape', 'Phần bên rộng ở trên và hẹp dần xuống dưới.', 'The lateral part is broad above and narrows below.', ['elsevier-lateral-part-of-sacrum-right', 'wp-sacrum', VTT]),
                  ('upper_half', 'shape', 'Nửa trên của mặt bên có diện tai ở phía trước và lồi củ cùng ở phía sau.', 'On the upper half of its lateral surface lie the auricular surface in front and the sacral tuberosity behind.',
                   [VTT, 'wp-sacrum', 'elsevier-lateral-surface-of-sacrum-left']),
                  ('lower_half', 'relation', 'Dây chằng cùng ụ ngồi và dây chằng cùng gai ngồi bám vào nửa dưới mỏng của phần bên.', 'The sacrotuberous and sacrospinous ligaments are attached to the thin lower half of the lateral part.',
                   [VTT, 'wp-sacrum', 'elsevier-lateral-surface-of-sacrum-left'])], 'first': 2, 'more': []},
    'femur.intercondylar_line': {
        'names': ('đường gian lồi cầu', 'intercondylar line', 'linea intercondylaris', []), 'kind': 'line', 'depth': 'all', 'after': 'intercondylar_fossa',
        'facts': [('identity', 'identity', 'Đường gian lồi cầu là gờ xương chạy ngang giữa hai lồi cầu, ở mặt sau đầu dưới xương đùi.',
                   'The intercondylar line is a transverse ridge between the two condyles on the posterior surface of the distal end of the femur.', ['elsevier-intercondylar-line', 'imaios-intercondylar-line', VTT]),
                  ('between', 'relation', 'Đường gian lồi cầu ngăn cách hố gian lồi cầu ở dưới với diện khoeo ở trên.', 'The intercondylar line separates the intercondylar fossa below from the popliteal surface above.', [VTT, 'imaios-intercondylar-line', 'wp-lower-extremity-of-femur']),
                  ('capsule', 'relation', 'Phần sau của bao khớp gối bám vào đường gian lồi cầu.', 'The posterior part of the capsule of the knee joint is attached to the intercondylar line.', ['imaios-intercondylar-line', 'radiopaedia-knee'])], 'more': []},
    'tibia.malleolar_articular_facet': {
        'names': ('diện khớp mắt cá xương chày', 'articular facet of the medial malleolus', 'facies articularis malleoli medialis', ['diện khớp mắt cá trong', 'diện khớp mắt cá']), 'kind': 'area', 'depth': 'core',
        'after': 'medial_malleolus',
        'facts': [('identity', 'identity', 'Diện khớp mắt cá xương chày là mặt khớp ở mặt ngoài mắt cá trong.', 'The articular facet of the medial malleolus is the articular surface on the lateral aspect of the malleolus.',
                   [VTT, 'elsevier-medial-malleolar-facet', 'wp-tibia']),
                  ('talus', 'articulation', 'Diện khớp mắt cá xương chày tiếp khớp với diện mắt cá trong của xương sên tại khớp cổ chân.', 'The articular facet of the medial malleolus articulates with the medial malleolar facet of the talus at the ankle joint.',
                   [VTT, 'elsevier-medial-malleolar-facet', 'wp-malleolus'])], 'first': 2, 'more': []},
    'metatarsal_1.tuberosity': {
        'names': ('lồi củ xương đốt bàn chân I', 'tuberosity of the first metatarsal', 'tuberositas ossis metatarsi I', ['lồi củ xương bàn chân I']), 'kind': 'point', 'depth': 'core', 'after': 'base', 'others': ['metatarsal_5.tuberosity', 'navicular.tuberosity', 'calcaneus.tuberosity'],
        'facts': [('identity', 'identity', 'Lồi củ xương đốt bàn chân I là chỗ nhô ở mặt gan chân của nền xương đốt bàn chân I.', 'The tuberosity of the first metatarsal is the projection on the plantar surface of the base of the first metatarsal.',
                   [VTT, 'elsevier-tuberosity-of-first-metatarsal-bone', 'wp-first-metatarsal']),
                  ('fibularis_longus', 'attachment', 'Gân cơ mác dài bám tận vào lồi củ xương đốt bàn chân I.', 'The tendon of fibularis longus inserts on the tuberosity of the first metatarsal.',
                   ['elsevier-tuberosity-of-first-metatarsal-bone', 'wp-first-metatarsal'], {'relation': 'insertion', 'object': {'vi': 'cơ mác dài', 'en': 'fibularis longus'}})], 'first': 2, 'more': []},
    # --- the arches of the foot: each is one place that several bones share
    'foot.medial_longitudinal_arch': {
        'names': ('vòm dọc bàn chân, phần trong', 'medial longitudinal arch of the foot', 'arcus pedis longitudinalis, pars medialis', ['vòm dọc trong']), 'kind': 'area', 'depth': 'core', 'whole': 'calcaneus', 'view': [1.5708, 1.45], 'others': ['foot.lateral_longitudinal_arch', 'foot.transverse_arch', 'talus.trochlea'],
        'facts': [('identity', 'identity', 'Phần trong của vòm dọc bàn chân gồm xương gót, xương sên, xương ghe, ba xương chêm và các xương đốt bàn chân I, II và III.',
                   'The medial longitudinal arch of the foot is formed by the calcaneus, the talus, the navicular, the three cuneiforms and the first, second and third metatarsals.', [VTT, 'tma-foot-arches', 'kh-arches-of-the-foot', 'wp-arches-of-the-foot']),
                  ('higher', 'shape', 'Phần trong của vòm dọc bàn chân cao hơn phần ngoài; đỉnh của phần này là xương sên.', 'The medial longitudinal arch is higher than the lateral arch, and the talus lies at its summit.', [VTT, 'grays-arches-1918', 'tma-foot-arches']),
                  ('ends', 'relation', 'Phần trong của vòm dọc bàn chân tựa lên mặt đất ở củ gót phía sau và chỏm xương đốt bàn chân I phía trước.', 'The medial arch rests on the calcaneal tuberosity behind and on the heads of the first, second and third metatarsals in front.', [VTT, 'grays-arches-1918', 'kh-arches-of-the-foot', 'radiopaedia-longitudinal-arch-of-the-foot'])],
        'more': [('Cơ chày sau nâng đỡ phần trong của vòm dọc; khi gân cơ này suy yếu, bàn chân có thể bị bẹt.', 'Tibialis posterior supports this arch; failure of its tendon may cause flat foot.', ['f.navicular.tuberosity.arch'], False)]},
    'foot.lateral_longitudinal_arch': {
        'names': ('vòm dọc bàn chân, phần ngoài', 'lateral longitudinal arch of the foot', 'arcus pedis longitudinalis, pars lateralis', ['vòm dọc ngoài']), 'kind': 'area', 'depth': 'core', 'whole': 'calcaneus', 'view': [-1.5708, 1.45], 'others': ['foot.medial_longitudinal_arch', 'foot.transverse_arch', 'talus.trochlea'],
        'facts': [('identity', 'identity', 'Phần ngoài của vòm dọc bàn chân gồm xương gót, xương hộp và các xương đốt bàn chân IV và V.',
                   'The lateral longitudinal arch of the foot is formed by the calcaneus, the cuboid and the fourth and fifth metatarsals.', [VTT, 'tma-foot-arches', 'kh-arches-of-the-foot', 'wp-arches-of-the-foot']),
                  ('flat', 'shape', 'Phần ngoài của vòm dọc bàn chân thấp hơn phần trong và nằm sát mặt đất khi đứng.', 'The lateral longitudinal arch is lower than the medial arch and lies close to the ground in standing.', ['tma-foot-arches', 'kh-arches-of-the-foot']),
                  ('ends', 'relation', 'Phần ngoài của vòm dọc bàn chân tựa lên mặt đất ở củ gót phía sau và chỏm xương đốt bàn chân V phía trước.', 'The lateral arch rests on the calcaneal tuberosity behind and on the heads of the fourth and fifth metatarsals in front.', [VTT, 'kh-arches-of-the-foot', 'radiopaedia-longitudinal-arch-of-the-foot']),
                  ('fibularis_longus', 'relation', 'Gân cơ mác dài nâng đỡ phần ngoài của vòm dọc bàn chân.', 'The tendon of fibularis longus supports the lateral longitudinal arch.', ['kh-arches-of-the-foot', 'tma-foot-arches'])], 'more': []},
    'foot.transverse_arch': {
        'names': ('vòm ngang bàn chân', 'transverse arch of the foot', 'arcus pedis transversus proximalis', ['vòm ngang']), 'kind': 'area', 'depth': 'core', 'whole': 'medial_cuneiform', 'view': [0.2, 2.7], 'others': ['foot.medial_longitudinal_arch', 'foot.lateral_longitudinal_arch', 'talus.trochlea'],
        'facts': [('identity', 'identity', 'Vòm ngang bàn chân được tạo nên bởi ba xương chêm, xương ghe, xương hộp và năm xương đốt bàn chân.',
                   'The transverse arch of the foot is formed by the three cuneiforms, the cuboid and the bases of the five metatarsals.', [VTT, 'tma-foot-arches', 'kh-arches-of-the-foot', 'wp-arches-of-the-foot', 'radiopaedia-transverse-arch-of-the-foot']),
                  ('fibularis_longus', 'relation', 'Gân cơ mác dài chạy chéo qua gan chân và giữ độ cong của vòm ngang.', 'The tendon of fibularis longus crosses the sole obliquely and maintains the curve of the transverse arch.',
                   ['kh-arches-of-the-foot', 'wp-arches-of-the-foot', 'tma-foot-arches'])],
        'more': [('Nhờ có hình nêm, ba xương chêm góp phần tạo nên vòm ngang.', 'The wedge shape of the cuneiforms helps to form the transverse arch.', ['f.tarsals.transverse_arch'], False)]},
})
# --- the skull. wash: a large area, painted thinly under the others; bones: one landmark on several bones, a record on each; drawn: the
# model has no opening there, and the card says so
LANDMARKS.update({
    'parietal_bone.frontal_angle': {
        'names': ('góc trán xương đỉnh', 'frontal angle of parietal bone', 'angulus frontalis', []), 'kind': 'point', 'pin': ((-5.0, 1700.6, 16.7), (-0.015, 0.965, 0.261)), 'depth': 'all', 'after': 'mastoid_angle',
        'facts': [('identity', 'identity', 'Góc trán là góc trước trên của xương đỉnh, nơi bờ dọc giữa và bờ trán gặp nhau.', 'The frontal angle is the anterosuperior angle of the parietal bone, where its sagittal and frontal borders meet.',
                   ['kh-parietal-bone', 'elsevier-frontal-angle-of-parietal-bone']),
                  ('bregma', 'relation', 'Góc trán nằm ở điểm bregma, nơi đường khớp dọc và đường khớp vành gặp nhau; ở trẻ nhỏ, thóp trước nằm tại đây.',
                   'The frontal angle lies at bregma, where the sagittal and coronal sutures meet; in an infant the anterior fontanelle lies here.', ['kh-parietal-bone', 'wp-parietal-bone', 'wp-fontanelle'])], 'first': 2, 'more': []},
    'parietal_bone.occipital_angle': {
        'names': ('góc chẩm xương đỉnh', 'occipital angle of parietal bone', 'angulus occipitalis', []), 'kind': 'point', 'pin': ((-6.0, 1656.4, -94.1), (-0.13, 0.353, -0.927)), 'depth': 'all', 'after': 'frontal_angle',
        'facts': [('identity', 'identity', 'Góc chẩm có dạng tròn, là góc sau trên của xương đỉnh, nơi bờ dọc giữa và bờ chẩm gặp nhau.',
                   'The occipital angle is the rounded posterosuperior angle of the parietal bone, where its sagittal and occipital borders meet.', ['kh-parietal-bone', 'elsevier-occipital-angle-of-parietal-bone', 'wp-parietal-bone']),
                  ('lambda', 'relation', 'Góc chẩm nằm ở điểm lambda, nơi đường khớp dọc và đường khớp lambda gặp nhau; ở trẻ nhỏ, thóp sau nằm tại đây.',
                   'The occipital angle lies at lambda, where the sagittal and lambdoid sutures meet; in an infant the posterior fontanelle lies here.', ['kh-parietal-bone', 'wp-parietal-bone', 'wp-fontanelle'])], 'first': 2, 'more': []},
    'parietal_bone.groove_superior_sagittal_sinus': {
        'names': ('rãnh xoang tĩnh mạch dọc trên', 'groove for superior sagittal sinus', 'sulcus sinus sagittalis superioris', []), 'kind': 'line', 'depth': 'core', 'after': 'parietal_foramen',
        'bones': ('parietal_bone_r', 'parietal_bone_l', 'frontal_bone', 'occipital_bone'), 'others': ['temporal_bone.groove_sigmoid_sinus', 'occipital_bone.groove_transverse_sinus', 'grooves_middle_meningeal_artery'],
        'facts': [('identity', 'identity', 'Rãnh xoang tĩnh mạch dọc trên là rãnh nông ở mặt trong vòm sọ, chạy theo đường giữa từ xương trán, qua bờ dọc giữa của hai xương đỉnh, đến xương chẩm.',
                   'The groove for the superior sagittal sinus is a shallow groove on the internal surface of the calvaria that runs in the midline from the frontal bone, along the sagittal borders of the two parietal bones, to the occipital bone.',
                   ['elsevier-groove-for-superior-sagittal-sinus-frontal-part', 'kh-calvaria', 'wp-superior-sagittal-sinus', VTT]),
                  ('contents', 'relation', 'Rãnh này chứa xoang tĩnh mạch dọc trên; hai mép rãnh là chỗ bám của liềm đại não.', 'The groove lodges the superior sagittal sinus; its margins give attachment to the falx cerebri.',
                   ['elsevier-groove-for-superior-sagittal-sinus-frontal-part', 'kh-superior-sagittal-sinus', 'wp-superior-sagittal-sinus']),
                  ('wider', 'shape', 'Xoang tĩnh mạch dọc trên hẹp ở phía trước và rộng dần ra phía sau.', 'The superior sagittal sinus is narrow in front and widens as it runs backwards.', ['wp-superior-sagittal-sinus', 'kh-superior-sagittal-sinus'])], 'first': 2, 'more': []},
    'parietal_bone.granular_foveolae': {
        'names': ('hố nhỏ của hạt màng não', 'granular foveolae', 'foveolae granulares', ['lõm hạt']), 'kind': 'point', 'pin': ((-11.8, 1701.4, -7.1), (0.5, -0.85, -0.17)), 'depth': 'core', 'after': 'groove_superior_sagittal_sinus',
        'facts': [('identity', 'identity', 'Hố nhỏ của hạt màng não là những chỗ lõm nhỏ ở mặt trong xương đỉnh, gần bờ dọc giữa, dọc theo rãnh xoang tĩnh mạch dọc trên.',
                   'The granular foveolae are small pits on the internal surface of the parietal bone, near its sagittal border, alongside the groove for the superior sagittal sinus.', [VTT, 'kh-parietal-bone', 'kh-calvaria', 'wp-parietal-bone']),
                  ('contents', 'relation', 'Các hố nhỏ này chứa hạt màng não (còn gọi là hạt màng nhện), những nhú của màng nhện nhô vào xoang tĩnh mạch màng cứng.',
                   'The granular foveolae lodge the arachnoid granulations, outgrowths of the arachnoid mater that project into the dural venous sinuses.', ['kh-parietal-bone', 'wp-arachnoid-granulation', 'pmc-granular-foveolae-2023']),
                  ('age', 'development', 'Các hố nhỏ này rõ hơn ở người lớn tuổi.', 'The granular foveolae are more marked in older people.', ['wp-parietal-bone', 'radiopaedia-arachnoid-granulation'])], 'first': 2, 'more': []},
    'zygomatic_bone.zygomaticotemporal_foramen': {
        'names': ('lỗ gò má – thái dương', 'zygomaticotemporal foramen', 'foramen zygomaticotemporale', []), 'kind': 'point', 'depth': 'all', 'after': 'zygomaticofacial_foramen', 'drawn': True,
        'facts': [('identity', 'identity', 'Lỗ gò má – thái dương là một lỗ nhỏ ở mặt thái dương của xương gò má, gần nền mỏm trán.', 'The zygomaticotemporal foramen is a small opening on the temporal surface of the zygomatic bone, near the base of its frontal process.',
                   ['kh-zygomatic-bone', 'wp-zygomatic-bone', VTT]),
                  ('contents', 'relation', 'Thần kinh gò má – thái dương đi qua lỗ này từ ổ mắt vào hố thái dương.', 'The foramen transmits the zygomaticotemporal nerve from the orbit to the temporal fossa.',
                   ['kh-zygomatic-bone', 'wp-zygomaticotemporal-nerve', 'elsevier-zygomaticotemporal-nerve'])], 'first': 2, 'more': []},
    'zygomatic_bone.zygomatico_orbital_foramen': {
        'names': ('lỗ gò má – ổ mắt', 'zygomatico-orbital foramen', 'foramen zygomaticoorbitale', []), 'kind': 'point', 'depth': 'all', 'after': 'zygomaticotemporal_foramen', 'drawn': True,
        'facts': [('identity', 'identity', 'Lỗ gò má – ổ mắt là một lỗ nhỏ ở mặt ổ mắt của xương gò má, dẫn vào các ống xương đi tới lỗ gò má – mặt và lỗ gò má – thái dương.',
                   'The zygomatico-orbital foramen is a small opening on the orbital surface of the zygomatic bone that leads into the canals to the zygomaticofacial and zygomaticotemporal foramina.', ['kh-zygomatic-bone', 'radiopaedia-zygoma', VTT]),
                  ('contents', 'relation', 'Thần kinh gò má, hoặc hai nhánh gò má – mặt và gò má – thái dương của thần kinh này, đi từ ổ mắt vào xương qua lỗ này.',
                   'The foramen transmits the zygomatic nerve, or its zygomaticofacial and zygomaticotemporal branches, from the orbit into the bone.', ['wp-zygomatic-bone', 'wp-zygomatic-nerve', 'grays-zygomatic-1918'])], 'first': 2, 'more': []},
    'occipital_bone.lateral_part': {
        'names': ('phần bên xương chẩm', 'lateral part of occipital bone', 'pars lateralis', []), 'kind': 'area', 'pin': ((-28.1, 1556.1, -24.0), (-0.12, -0.95, -0.29)), 'depth': 'core', 'after': 'squamous_part', 'wash': True,
        'facts': [('identity', 'identity', 'Phần bên là phần của xương chẩm ở mỗi bên lỗ lớn xương chẩm, nằm giữa phần nền ở phía trước và phần trai ở phía sau.',
                   'The lateral part is the part of the occipital bone on each side of the foramen magnum, between the basilar part in front and the squamous part behind.', [VTT, 'kh-occipital-bone', 'wp-lateral-parts-of-occipital-bone', 'tma-occipital-bone']),
                  ('condyle', 'relation', 'Mặt dưới của phần bên có lồi cầu chẩm khớp với đốt đội; ống thần kinh hạ thiệt xuyên qua xương ở nền lồi cầu này.',
                   'The inferior surface of the lateral part bears the occipital condyle, which articulates with the atlas; the hypoglossal canal pierces the bone at the base of the condyle.', ['kh-occipital-bone', 'wp-lateral-parts-of-occipital-bone', 'tma-occipital-bone'])],
        'first': 2, 'more': []},
    'temporal_bone.anterior_surface_of_petrous_part': {
        'names': ('mặt trước xương đá', 'anterior surface of petrous part', 'facies anterior partis petrosae', ['mặt trước phần đá']), 'kind': 'area', 'depth': 'core', 'after': 'petrous_part', 'wash': True,
        'facts': [('identity', 'identity', 'Mặt trước xương đá hướng về hố sọ giữa và tạo nên phần sau của hố này.', 'The anterior surface of the petrous part faces the middle cranial fossa and forms its posterior part.', ['kh-temporal-bone', 'radiopaedia-petrous-part', 'wp-petrous-part']),
                  ('bears', 'relation', 'Ở mặt trước xương đá có lồi cung, trần hòm nhĩ và ấn thần kinh sinh ba.', 'The anterior surface of the petrous part bears the arcuate eminence, the tegmen tympani and the trigeminal impression.',
                   ['kh-temporal-bone', 'radiopaedia-petrous-part', 'wp-petrous-part'])], 'first': 2, 'more': []},
    'temporal_bone.posterior_surface_of_petrous_part': {
        'names': ('mặt sau xương đá', 'posterior surface of petrous part', 'facies posterior partis petrosae', ['mặt sau phần đá']), 'kind': 'area', 'depth': 'core', 'after': 'anterior_surface_of_petrous_part', 'wash': True,
        'facts': [('identity', 'identity', 'Mặt sau xương đá hướng về hố sọ sau và tạo nên phần trước của hố này.', 'The posterior surface of the petrous part faces the posterior cranial fossa and forms its anterior part.', ['kh-temporal-bone', 'radiopaedia-petrous-part', 'wp-petrous-part']),
                  ('meatus', 'relation', 'Gần giữa mặt sau xương đá có lỗ ống tai trong, nơi thần kinh mặt và thần kinh tiền đình – ốc tai đi qua.',
                   'Near the centre of the posterior surface of the petrous part is the opening of the internal acoustic meatus, which transmits the facial and vestibulocochlear nerves.', [VTT, 'kh-temporal-bone', 'radiopaedia-petrous-part'])], 'first': 2, 'more': []},
    'sphenoid_bone.sphenoidal_crest': {
        'names': ('mào bướm', 'sphenoidal crest', 'crista sphenoidalis', []), 'kind': 'line', 'depth': 'core', 'after': 'body', 'others': ['sphenoid_bone.sphenoidal_sinus_aperture', 'sphenoid_bone.tuberculum_sellae', 'sphenoid_bone.chiasmatic_sulcus'],
        'facts': [('identity', 'identity', 'Mào bướm là mào xương thẳng đứng ở đường giữa của mặt trước thân xương bướm.', 'The sphenoidal crest is a vertical ridge in the midline of the anterior surface of the body of the sphenoid.', ['elsevier-sphenoidal-crest', 'grays-skull-1918', VTT]),
                  ('septum', 'relation', 'Mào bướm tiếp khớp với xương sàng và góp phần tạo nên vách mũi.', 'The sphenoidal crest articulates with the perpendicular plate of the ethmoid and contributes to the nasal septum.',
                   ['elsevier-sphenoidal-crest', 'grays-skull-1918', 'kh-medial-wall-nasal-cavity']),
                  ('rostrum', 'relation', 'Ở phía dưới, mào bướm liên tiếp với mỏ xương bướm.', 'Inferiorly, the crest is continuous with the sphenoidal rostrum.', ['elsevier-sphenoidal-crest', 'grays-skull-1918'])], 'first': 2, 'more': []},
    # (not in VTT, but the cards of the crest and of the vomer name it: a landmark that a card names is on the model, the person's rule)
    'sphenoid_bone.sphenoidal_rostrum': {
        'names': ('mỏ xương bướm', 'sphenoidal rostrum', 'rostrum sphenoidale', []), 'kind': 'area', 'depth': 'all', 'after': 'sphenoidal_crest', 'pin': ((0.0, 1583.4, 31.4), (0.0, -0.87, 0.49)), 'others': ['sphenoid_bone.spine', 'sphenoid_bone.sphenoidal_sinus_aperture', 'sphenoid_bone.pterygoid_hamulus'],
        'facts': [('identity', 'identity', 'Mỏ xương bướm là mỏm xương nhọn hình tam giác ở đường giữa của mặt dưới thân xương bướm.', 'The sphenoidal rostrum is a triangular spine in the midline of the inferior surface of the body of the sphenoid.',
                   ['grays-skull-1918', 'radiopaedia-body-of-sphenoid', 'elsevier-inferior-surface-of-body-of-sphenoid-bone']),
                  ('vomer', 'relation', 'Mỏ xương bướm nằm trong rãnh ở bờ trên xương lá mía.', 'The rostrum fits into the groove on the superior border of the vomer.', ['grays-skull-1918', 'radiopaedia-body-of-sphenoid', 'wp-vomer']),
                  ('crest', 'relation', 'Ở phía trước, mỏ xương bướm liên tiếp với mào bướm.', 'Anteriorly, the rostrum is continuous with the sphenoidal crest.', ['grays-skull-1918', 'radiopaedia-body-of-sphenoid'])], 'first': 2, 'more': []},
    'sphenoid_bone.pterygoid_fossa': {
        'names': ('hố chân bướm', 'pterygoid fossa', 'fossa pterygoidea', []), 'kind': 'area', 'pin': ((-22.6, 1565.6, 26.4), (0.35, -0.05, -0.94)), 'depth': 'core', 'after': 'medial_pterygoid_plate',
        'facts': [('identity', 'identity', 'Hố chân bướm là hố nằm giữa mảnh trong và mảnh ngoài của mỏm chân bướm, mở ra phía sau.', 'The pterygoid fossa is the V-shaped fossa between the medial and lateral plates of the pterygoid process, open posteriorly.', ['wp-pterygoid-fossa', 'grays-skull-1918', 'radiopaedia-pterygoid-processes', VTT]),
                  ('contents', 'relation', 'Hố này chứa cơ chân bướm trong và cơ căng màn khẩu cái.', 'The pterygoid fossa contains medial pterygoid and tensor veli palatini.', ['wp-pterygoid-fossa', 'grays-skull-1918'])], 'first': 2, 'more': []},
    'sphenoid_bone.scaphoid_fossa': {
        'names': ('hố thuyền xương bướm', 'scaphoid fossa of sphenoid bone', 'fossa scaphoidea', []), 'kind': 'point', 'pin': ((-15.7, 1574.0, 21.2), (0.1, -0.25, -0.96)), 'depth': 'core', 'after': 'pterygoid_fossa',
        'facts': [('identity', 'identity', 'Hố thuyền là hố nhỏ, nông, hình bầu dục ở phần trên mảnh trong của mỏm chân bướm, phía trên hố chân bướm.', 'The scaphoid fossa is a small, shallow, oval depression on the upper posterior part of the medial pterygoid plate, above the pterygoid fossa.',
                   ['wp-scaphoid-fossa', 'grays-skull-1918', 'elsevier-scaphoid-fossa-right', VTT]),
                  ('tensor_veli_palatini', 'relation', 'Hố thuyền là chỗ bám của cơ căng màn khẩu cái.', 'Tensor veli palatini arises from the scaphoid fossa.', ['radiopaedia-pterygoid-processes', 'elsevier-scaphoid-fossa-right', 'wp-scaphoid-fossa', 'grays-skull-1918', VTT])], 'first': 2, 'more': []},
    'frontal_bone.squamous_part': {
        'names': ('trai trán', 'squamous part of frontal bone', 'squama frontalis', ['phần trai xương trán']), 'kind': 'area', 'pin': ((-14.0, 1650.0, 85.0), (-0.25, 0.25, 0.93)), 'depth': 'core', 'after': 'orbital_part', 'wash': True, 'others': ['frontal_bone.nasal_part', 'frontal_bone.orbital_part', 'frontal_bone.zygomatic_process'],
        'facts': [('identity', 'identity', 'Trai trán là phần lớn nhất của xương trán và tạo nên vùng trán.', 'The squamous part is the largest part of the frontal bone and forms the forehead.', ['kh-frontal-bone', 'elsevier-squamous-part-of-frontal-bone', 'grays-skull-1918']),
                  ('coronal', 'relation', 'Trai trán khớp với hai xương đỉnh tại đường khớp vành.', 'The squamous part articulates with the two parietal bones at the coronal suture.', ['elsevier-squamous-part-of-frontal-bone', 'kh-frontal-bone'])],
        'first': 2, 'more': [('Trong trai trán có xoang trán.', 'The squamous part contains the frontal sinus.', ['f.frontal_bone.frontal_sinus'], False)]},
    'frontal_bone.nasal_part': {
        'names': ('phần mũi xương trán', 'nasal part of frontal bone', 'pars nasalis', []), 'kind': 'area', 'pin': ((-3.5, 1606.6, 82.6), (-0.12, 0.05, 0.99)), 'depth': 'core', 'after': 'squamous_part', 'wash': True, 'others': ['frontal_bone.squamous_part', 'frontal_bone.orbital_part', 'frontal_bone.zygomatic_process'],
        'facts': [('identity', 'identity', 'Phần mũi là phần nhỏ của xương trán nhô xuống dưới, ở giữa hai bờ trên ổ mắt.', 'The nasal part is the small part of the frontal bone that projects downwards between the two supraorbital margins.', ['kh-frontal-bone', 'elsevier-nasal-part-of-frontal-bone', 'grays-skull-1918']),
                  ('articulations', 'relation', 'Phần mũi khớp với hai xương mũi và với mỏm trán của hai xương hàm trên.', 'The nasal part articulates with the two nasal bones and with the frontal processes of the maxillae.', ['kh-frontal-bone', 'elsevier-nasal-part-of-frontal-bone', 'grays-skull-1918']),
                  ('spine', 'relation', 'Gai mũi xương trán nhô ra từ giữa phần mũi.', 'The nasal spine projects from the middle of the nasal part.', ['kh-frontal-bone', 'elsevier-nasal-part-of-frontal-bone', 'grays-skull-1918'])], 'first': 2, 'more': []},
})
# Their names in Terminologia Anatomica (1998), each read on its page there (ifaa.unifr.ch, 2026-12-28; the code stands behind it); None:
# it has no term. tools/latin_names/manual.json gets them; its build.py holds them against the whole of TA98 when it runs again.
LATIN = {
    'crest_of_neck': 'crista colli costae', 'neck': 'collum costae', 'tubercle': 'tuberculum costae', 'angle': 'angulus costae', 'costal_groove': 'sulcus costae',      # A02.3.02.006, .005, .008, .010, .011
    'articular_facets_of_head': 'facies articularis capitis costae', 'crest_of_head': 'crista capitis costae', 'sternum_body.transverse_ridges': None,                   # .003, .004
    'hip_bone.gluteal_surface': 'facies glutea', 'hip_bone.quadrilateral_surface': None, 'sacrum.lateral_part': 'pars lateralis', 'femur.intercondylar_line': 'linea intercondylaris',     # A02.5.01.116, A02.2.05.006, A02.5.04.029
    'tibia.malleolar_articular_facet': 'facies articularis malleoli medialis', 'metatarsal_1.tuberosity': 'tuberositas ossis metatarsi primi [I]',                     # A02.5.06.022, A02.5.17.005
    'foot.transverse_arch': 'arcus pedis transversus proximalis',                                                                                                       # A01.2.08.031
    'parietal_bone.frontal_angle': 'angulus frontalis', 'parietal_bone.occipital_angle': 'angulus occipitalis', 'parietal_bone.groove_superior_sagittal_sinus': 'sulcus sinus sagittalis superioris', 'parietal_bone.granular_foveolae': 'foveolae granulares',
    'zygomatic_bone.zygomaticotemporal_foramen': 'foramen zygomaticotemporale', 'zygomatic_bone.zygomatico_orbital_foramen': 'foramen zygomaticoorbitale', 'occipital_bone.lateral_part': 'pars lateralis',
    'temporal_bone.anterior_surface_of_petrous_part': 'facies anterior partis petrosae', 'temporal_bone.posterior_surface_of_petrous_part': 'facies posterior partis petrosae',
    'sphenoid_bone.sphenoidal_crest': 'crista sphenoidalis', 'sphenoid_bone.sphenoidal_rostrum': 'rostrum sphenoidale', 'sphenoid_bone.pterygoid_fossa': 'fossa pterygoidea', 'sphenoid_bone.scaphoid_fossa': 'fossa scaphoidea', 'frontal_bone.squamous_part': 'squama frontalis', 'frontal_bone.nasal_part': 'pars nasalis',
}
PARTS_OF_ARCH = {'foot.medial_longitudinal_arch': 'arcus pedis longitudinalis, pars medialis', 'foot.lateral_longitudinal_arch': 'arcus pedis longitudinalis, pars lateralis'}      # A01.2.08.028 to .030: a rule in tools/latin_names/build.py
# the pages a bone's landmarks stand on (its own page first), the region of the picker they belong to there, the sides that are painted
PAGES = {
    'rib_2': {'thorax': (['thoracic_cage'], 'rl')}, 'rib_10': {'thorax': (['thoracic_cage'], 'rl')}, 'sternum_body': {'thorax': (['thoracic_cage'], '')},
    **{f'rib_{i}': {'thorax': (['thoracic_cage'], 'rl')} for i in range(3, 10)}, 'hip_bone': {'lower_limb': (['hip'], 'r'), 'pelvis': (['pelvis'], 'rl')},
    'sacrum': {'vertebral_column': (['sacrum_coccyx'], ''), 'pelvis': (['pelvis'], '')}, 'femur': {'lower_limb': (['knee', 'thigh'], 'r')}, 'tibia': {'lower_limb': (['ankle', 'leg'], 'r')},
    'metatarsal_1': {'lower_limb': (['foot'], 'r')}, 'foot': {'lower_limb': (['foot'], 'r')},
    'sphenoid_bone': {'skull': (['neurocranium'], '')}, 'frontal_bone': {'skull': (['neurocranium'], '')}, 'parietal_bone': {'skull': (['neurocranium'], 'rl')}, 'temporal_bone': {'skull': (['neurocranium'], 'rl')}, 'occipital_bone': {'skull': (['neurocranium'], '')}, 'zygomatic_bone': {'skull': (['facial_skeleton'], 'rl')},
}

# The rows of the Relations tab that named the whole bone or a place beside it until now: pack, row, the end that changes, its
# new end, and what else of the row changes with it.
MOVED = [
    *((pack, f'r.muscle.gluteus_{m}.origin.hip_bone.ilium', 'b', 'hip_bone.gluteal_surface', {}) for pack in ('lower_limb', 'pelvis') for m in ('medius', 'minimus')),
    ('lower_limb', 'r.muscle.fibularis_longus.insertion.metatarsal_1.base', 'b', 'metatarsal_1.tuberosity', {'fact': 'f.metatarsal_1.tuberosity.fibularis_longus', 'more_facts': ['f.metatarsals.fibularis_longus', 'f.cuboid.fibularis_longus_groove.tendon']}),
    ('lower_limb', 'r.tibia.medial_malleolus.at.joint.ankle', 'a', 'tibia.malleolar_articular_facet', {'fact': 'f.tibia.malleolar_articular_facet.talus', 'depth': 'core'}),
    ('thorax_ligaments', 'r.l.superior_costotransverse.rib_6.neck', 'b', 'rib_6.crest_of_neck', {}),
    ('thorax_nerves', 'r.nerve.intercostal_10.runs_on.rib_10', 'b', 'rib_10.costal_groove', {'fact': 'f.rib_6.costal_groove.contents'}),
]
# New rows: pack, id, type, a, b, depth, fact, what else; each stands after a given one.
ROWS = [
    *(('thorax', f'r.rib_{i}.tubercle.at.joint.costotransverse', 'articulates_at', f'rib_{i}.tubercle', 'joint.costotransverse', 'core', 'f.rib_6.tubercle.costotransverse', {'with': [f'vertebra_t{i}']}, f'r.rib_{i}.head.at.joint.costovertebral') for i in (2, 10)),
    *(('thorax', f'r.{x}.intercostal.runs_on.rib_10.costal_groove', 'runs_on', f'{x}.intercostal', 'rib_10.costal_groove', 'core', 'f.rib_6.costal_groove.contents', {}, 'r.artery.intercostal.runs_on.rib_9.costal_groove') for x in ('vein', 'artery')),
    *((pack, 'r.muscle.obturator_internus.origin.hip_bone.quadrilateral_surface', 'origin', 'muscle.obturator_internus', 'hip_bone.quadrilateral_surface', 'extra', 'f.hip_bone.quadrilateral_surface.obturator_internus', {},
       'r.muscle.obturator_internus.origin.hip_bone.obturator_foramen') for pack in ('lower_limb', 'pelvis')),
    ('skull', 'r.sphenoid_bone.sphenoidal_rostrum.at.joint.vomer_sphenoid', 'articulates_at', 'sphenoid_bone.sphenoidal_rostrum', 'joint.vomer_sphenoid', 'extra', 'f.sphenoid_bone.sphenoidal_rostrum.vomer', {}, 'r.sphenoid_bone.body.at.joint.vomer_sphenoid'),
    ('lower_limb', 'r.lig.knee_capsule.attaches_to.femur.intercondylar_line', 'attaches_to', 'lig.knee_capsule', 'femur.intercondylar_line', 'extra', 'f.femur.intercondylar_line.capsule', {}, None),
]
# Landmarks that are there already and stood under All, though the book's own figures label them: they belong to the first ones, Core.
# Figure 3.5 (p. 46) the two facets of the dens, 3.9 (p. 50) the intermediate sacral crest, 3.11 (p. 54) the crest of a rib's head and its body,
# 3.12 (p. 56) the first costal notch, 4.3 (p. 77) the grooves for the extensors on the radius. (Its surfaces and borders stay under All.)
CORE = ['axis.anterior_articular_facet_of_dens', 'axis.posterior_articular_facet_of_dens', 'sacrum.intermediate_sacral_crest', *(f'rib_{i}.crest_of_head' for i in range(3, 10)),
        'rib_2.body', 'rib_10.body', 'manubrium.costal_notches', 'radius.extensor_grooves']
# Typed answers: where on the bones does this muscle attach? The new place is a right answer too (fact of the question, the place
# it named until now, the new one).
TYPED = [('f.hip_bone.ilium.gluteus_medius', 'hip_bone.ilium', 'hip_bone.gluteal_surface'), ('f.hip_bone.ilium.gluteus_minimus', 'hip_bone.ilium', 'hip_bone.gluteal_surface'), ('f.metatarsals.fibularis_longus', 'metatarsal_1.base', 'metatarsal_1.tuberosity')]
# Which muscle attaches there? The new place's own fact, and three muscles that do not attach there (a fact of each).
ASKED = {
    'hip_bone.gluteal_surface': ('f.hip_bone.ilium.gluteus_medius', ('f.hip_bone.iliac_fossa.iliacus', 'f.femur.linea_aspera.adductor_longus', 'f.tibia.medial_surface.gracilis')),
    'metatarsal_1.tuberosity': ('f.metatarsal_1.tuberosity.fibularis_longus', ('f.metatarsal_5.tuberosity.fibularis_brevis', 'f.navicular.tuberosity.tibialis_posterior', 'f.calcaneus.tuberosity.gastrocnemius')),
}
# The other names that are right as a typed answer too (a highlighted landmark may still be named by typing).
ALSO_TYPED = {
    'sternum_body.transverse_ridges': ('transverse ridges of the sternum', 'transverse ridges'),
    'hip_bone.quadrilateral_surface': ('quadrilateral plate',),
    'tibia.malleolar_articular_facet': ('medial malleolar facet', 'malleolar articular facet', 'articular surface of the medial malleolus'),
    'metatarsal_1.tuberosity': ('lồi củ', 'tuberosity'),
    'foot.medial_longitudinal_arch': ('phần trong của vòm dọc bàn chân', 'phần trong của vòm dọc', 'medial longitudinal arch', 'medial arch of the foot', 'medial arch'),
    'foot.lateral_longitudinal_arch': ('phần ngoài của vòm dọc bàn chân', 'phần ngoài của vòm dọc', 'lateral longitudinal arch', 'lateral arch of the foot', 'lateral arch'),
    'foot.transverse_arch': ('transverse arch',),
    'parietal_bone.frontal_angle': ('góc trán', 'frontal angle'),
    'parietal_bone.occipital_angle': ('góc chẩm', 'occipital angle'),
    'parietal_bone.groove_superior_sagittal_sinus': ('rãnh xoang dọc trên', 'groove for the superior sagittal sinus', 'groove of the superior sagittal sinus', 'sagittal sulcus'),
    'parietal_bone.granular_foveolae': ('hố nhỏ của hạt màng nhện', 'lõm hạt màng nhện', 'granular pits'),
    'occipital_bone.lateral_part': ('phần bên', 'lateral part', 'condylar part', 'condylar part of the occipital bone'),
    'temporal_bone.anterior_surface_of_petrous_part': ('anterior surface of the petrous part', 'anterior surface of the petrous part of the temporal bone'),
    'temporal_bone.posterior_surface_of_petrous_part': ('posterior surface of the petrous part', 'posterior surface of the petrous part of the temporal bone'),
    'sphenoid_bone.sphenoidal_crest': ('crest of the sphenoid', 'crest of the sphenoid bone'),
    'sphenoid_bone.sphenoidal_rostrum': ('mỏ của thân xương bướm', 'mỏ thân xương bướm', 'mỏ bướm', 'rostrum of the sphenoid', 'rostrum of the sphenoid bone', 'rostrum'),
    'sphenoid_bone.scaphoid_fossa': ('hố thuyền', 'scaphoid fossa'),
    'frontal_bone.squamous_part': ('squamous part', 'squama of the frontal bone', 'frontal squama'),
    'frontal_bone.nasal_part': ('phần mũi', 'nasal part'),
}

"""The source objects of the chest organ layer (tools/organs): which Z-Anatomy objects are read (extract.py) and
which BodyParts3D pieces are used beside them.

Z-Anatomy (CC BY-SA 4.0) is built on BodyParts3D ((c) The Database Center for Life Science, CC BY-SA 2.1 Japan):
its meshes are lighter, smoothed copies of the BodyParts3D pieces of the same body, enlarged 1.03154 times and
shifted (BP_SCALE, BP_SHIFT below, found by fitting the heart wall; the leftover is about 0.1 mm). Where
Z-Anatomy dropped a piece or replaced real geometry with a schematic tube (the bronchial tree, the tendinous cords,
one papillary muscle), the BodyParts3D piece is used, moved into the app's coordinates with that fit. What neither
has is built by the steps here (the anterior leaflets of both atrioventricular valves, pericardium, pleura). BodyParts3D STL files: github.com/Kevin-Mattheus-Moerman/BodyParts3D
(assets/BodyParts3D_data/stl/<FMA id>.stl, millimetres, +Z up, +Y posterior)."""
import os
import numpy as np

WORK = os.environ.get('ORGANS_WORK') or '/tmp/organs_build'
BP3D = os.environ.get('BP3D') or '/tmp/bp3d/repo/assets/BodyParts3D_data/stl'
# every Z-Anatomy vessel curve with its radius, as the vessel layer's first step writes it (tools/vessels/dump_za.py)
VESSELS = os.environ.get('VESSELS_ZA') or '/tmp/vessels_za_lines.json'
BP_SCALE = 1.03154
BP_SHIFT = np.array([0.000773, 0.015006, -0.100624])   # metres, app coordinates


def safe(name):
    return name.replace(' ', '_').replace('/', '_').replace('?', 'Q').replace("'", '')


def bp_to_app(p):
    """BodyParts3D millimetres (x to the body's left, y posterior, z up) -> app metres."""
    p = np.asarray(p, dtype=np.float64)
    return BP_SCALE * np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1) * 0.001 + BP_SHIFT


def load_src(name, work=None):
    d = np.load(os.path.join(work or WORK, 'src', safe(name) + '.npz'))
    return d['v'], d['f'].astype(np.int64), d['mi']


def load_bp(fma):
    import trimesh
    m = trimesh.load(os.path.join(BP3D, fma + '.stl'), process=True)
    return bp_to_app(np.asarray(m.vertices)), np.asarray(m.faces, dtype=np.int64)


CHAMBERS = ['Right atrium', 'Left atrium', 'Right ventricle', 'Left ventricle']
LOBES = ['Superior lobe of right lung', 'Middle lobe of right lung', 'Inferior lobe of right lung',
         'Superior lobe of left lung', 'Inferior lobe of left lung']
AORTIC = ['Right coronary leaflet', 'Left coronary leaflet', 'Non-coronary leaflet']
PULMONARY = ['Anterior semilunar leaflet of pulmonary valve', 'Right semilunar leaflet of pulmonary valve',
             'Left semilunar leaflet of pulmonary valve']
ZA_AV = ['Inferior leaflet of right atrioventricular valve', 'Septal leaflet of right atrioventricular valve',
         'Posterior leaflet of left atrioventricular valve']
ZA_PAP = ['Anterior papillary muscle of right ventricle', 'Inferior papillary muscle of right ventricle',
          'Septal papillary muscle of right ventricle', 'Inferior papillary muscle of left ventricle']

# object -> the modifiers switched on/off before it is read (see extract.py)
MESHES = {n: {} for n in CHAMBERS + LOBES + AORTIC + PULMONARY + ZA_AV + ZA_PAP}
MESHES['Left atrium'] = {'on': ('SUBSURF',)}
MESHES.update({'Pleura': {'off': ('SOLIDIFY',)}, 'Trachea': {}, 'Pulmonary trunk': {}, 'Oesophagus': {},
               'Left lobe of thymus': {}, 'Right lobe of thymus': {}})

# the bronchial tree as Z-Anatomy names it: (object, the part it belongs to, its number in the textbooks or None).
# Two of its names in the left lower lobe do not fit where the branches go, so the number here is the segment they
# reach (measured on Z-Anatomy's and BodyParts3D's own segment areas): what it calls the medial basal bronchus runs
# down the back of the lobe beside the spine and ends in the posterior basal segment only (B10), what it calls the
# anteromedial basal one runs down the outer front side (B8).
BRONCHI = [
    ('Right main bronchus', 'right_main', None), ('Intermediate bronchus.r', 'right_main', None),
    ('Right superior lobar bronchus', 'right_superior', None),
    ('Apical segmental bronchus of right lung (BI)', 'right_superior', 'B1'),
    ('Posterior segmental bronchus of right lung (BII)', 'right_superior', 'B2'),
    ('Anterior segmental bronchus of right lung (BIII)', 'right_superior', 'B3'),
    ('Middle lobar bronchus.r', 'right_middle', None),
    ('Lateral segmental bronchus of right lung (BIV)', 'right_middle', 'B4'),
    ('Medial segmental bronchus of right lung (BV)', 'right_middle', 'B5'),
    ('Right inferior lobar bronchus', 'right_inferior', None),
    ('Superior segmental bronchus of right lung (BVI)', 'right_inferior', 'B6'),
    ('Medial basal segmental bronchus of right lung (BVII)', 'right_inferior', 'B7'),
    ('Anterior basal segmental bronchus of right lung (BVIII)', 'right_inferior', 'B8'),
    ('Lateral basal segmental bronchus of right lung (BIX)', 'right_inferior', 'B9'),
    ('Posterior basal segmental bronchus of right lung (BX)', 'right_inferior', 'B10'),
    ('Left main bronchus', 'left_main', None),
    ('Left superior lobar bronchus', 'left_superior', None),
    ('Apicoposterior segmental bronchus of left lung (BI+BII)', 'left_superior', 'B1+2'),
    ('Anterior segmental bronchus of left lung (BIII)', 'left_superior', 'B3'),
    ('Superior lingular segmental bronchus of left lung (BIV)', 'left_superior', 'B4'),
    ('Inferior lingular segmental bronchus of left lung (BV)', 'left_superior', 'B5'),
    ('Left inferior lobar bronchus', 'left_inferior', None),
    ('Superior segmental bronchus of left lung (BVI)', 'left_inferior', 'B6'),
    ('Medial basal segmental bronchus of left lung (BVII)', 'left_inferior', 'B10'),
    ('(Anteromedial basal segmental bronchus of left lung)', 'left_inferior', 'B8'),
    ('Anterior basal segmental bronchus of left lung (BVIII)', 'left_inferior', 'B8'),
    ('Lateral basal segmental bronchus of left lung (BIX)', 'left_inferior', 'B9'),
    ('Posterior basal segmental bronchus of left lung (BX)', 'left_inferior', 'B10'),
]
# The left medial basal segmental bronchus (B7), which neither source has: its middle lines [[x, y, z, width], ...] in
# millimetres. It leaves a common stem with the anterior basal bronchus and goes down and inward into the base of the lobe
# under the heart (Y Hà Nội 1.2: the lower lobe's front branch parts into the anterior and the medial basal bronchus);
# as wide as the right one, one side branch like the right one's, everywhere 2.8 mm or more under the lobe's surface.
LEFT_B7 = [
    [[78.6, 1283.6, -13.6, 5.6], [76.1, 1278.5, -12.4, 5.3], [73.3, 1272.7, -11.4, 4.9], [70.8, 1267.8, -10.9, 4.7],
     [67.5, 1262.2, -10.7, 4.3], [64.4, 1257.6, -10.6, 3.9], [60.1, 1252.7, -10.2, 3.4], [55.6, 1248.3, -9.6, 2.8]],
    [[68.5, 1263.8, -10.7, 4.0], [70.0, 1261.4, -7.7, 3.9], [71.8, 1258.5, -4.2, 3.8], [73.2, 1256.2, -1.3, 3.6],
     [74.7, 1253.5, 2.4, 3.4], [75.8, 1251.4, 5.6, 3.2], [77.0, 1249.0, 9.6, 3.0], [78.0, 1246.8, 13.6, 2.7]],
]
HEART_VESSELS = ['Right coronary artery', 'Right inferolateral branch of right coronary artery', 'Left coronary artery',
                 'Anterior interventricular artery', 'Septal branches of anterior interventricular artery',
                 'Circumflex artery of heart', 'Coronary sinus', 'Great cardiac vein', 'Middle cardiac vein',
                 'Inferior vein of left ventricle', "Inferior vein of left ventricle (//Posterior '')", '????????']
GREAT_VESSELS = ['Ascending aorta', 'Aortic arch', 'Bifurcation of pulmonary trunk', 'Superior vena cava',
                 'Inferior vena cava (thoracic part)', 'Right superior pulmonary vein', 'Right inferior pulmonary vein',
                 'Left superior pulmonary vein', 'Left inferior pulmonary vein', 'Left pulmonary artery', 'Right pulmonary artery']
# vessels the organs lie against (room.py): the heart's back wall and the thymus are fitted to them
NEIGHBOUR_VESSELS = ['Thoracic aorta', 'Azygos vein', 'Left brachiocephalic vein', 'Right brachiocephalic vein',
                     'Brachiocephalic trunk']
CURVES = [b[0] for b in BRONCHI] + HEART_VESSELS + GREAT_VESSELS + NEIGHBOUR_VESSELS + ['Oesophagus']

# BodyParts3D pieces (FMA ids)
BP = {
    'heart_wall': 'FMA7274', 'tricuspid': 'FMA7234', 'mitral': 'FMA7235', 'pulmonary_valve': 'FMA7246',
    'pap_rv_anterior': 'FMA7260', 'pap_rv_posterior': 'FMA7261', 'pap_rv_septal': 'FMA7262',
    'pap_lv_posterior': 'FMA7266', 'pap_lv': 'FMA9352nsn', 'trachea': 'FMA7394', 'bronchus': 'FMA7409',
    'oesophagus': 'FMA7131',
}

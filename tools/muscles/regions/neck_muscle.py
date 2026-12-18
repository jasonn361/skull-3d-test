"""Neck muscles (both sides real) and the laryngeal cartilages they attach to, the Muscles layer of the vertebral column
(person 2026-12-18: add the larynx with the neck muscles). Part id <- Z-Anatomy object name(s). The cartilages are
bone-layer parts in the same file (class bone, layer cartilage; set in tools/head_neck/build_content.py).
Back muscles (splenius, erector spinae, trapezius...) are the trunk's; the suboccipital muscles are here (TA98 A04.2.02)."""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'head_neck'))
from data import CARTILAGES as _CART
_PAIRED = [
    # neck
    ('platysma', ['Platysma']),
    ('sternocleidomastoid', ['Sternocleidomastoid muscle']),
    ('sternohyoid', ['Sternohyoid muscle']),
    ('omohyoid', ['Omohyoid muscle']),
    ('sternothyroid', ['Sternothyroid muscle']),
    ('thyrohyoid', ['Thyrohyoid muscle']),
    ('scalenus_anterior', ['Scalenus anterior muscle']),
    ('scalenus_medius', ['Scalenus medius muscle']),
    ('scalenus_posterior', ['Scalenus posterior muscle']),
    ('longus_colli', ['Longus colli muscle']),
    ('longus_capitis', ['Longus capitis muscle']),
    ('rectus_capitis_anterior', ['Rectus anterior capitis muscle']),
    ('rectus_capitis_lateralis', ['Rectus lateralis capitis muscle']),
    # suboccipital muscles (TA98 A04.2.02 lists them with the rectus capitis anterior/lateralis)
    ('rectus_capitis_posterior_major', ['Rectus posterior major capitis muscle']),
    ('rectus_capitis_posterior_minor', ['Rectus posterior minor capitis muscle']),
    ('obliquus_capitis_superior', ['Obliquus superior capitis muscle']),
    ('obliquus_capitis_inferior', ['Obliquus inferior capitis muscle']),
    # pharynx
    ('superior_pharyngeal_constrictor', ['Superior pharyngeal constrictor']),
    ('middle_pharyngeal_constrictor', ['Middle pharyngeal constrictor']),
    ('inferior_pharyngeal_constrictor', ['Inferior pharyngeal constrictor']),
    ('stylopharyngeus', ['Stylopharyngeus muscle']),
    ('palatopharyngeus', ['Palatopharyngeus muscle']),
    # larynx
    ('cricothyroid', ['Straight part of cricothyroid muscle', 'Oblique part of cricothyroid muscle']),
    ('posterior_crico_arytenoid', ['Posterior crico-arytenoid muscle']),
    ('lateral_crico_arytenoid', ['Lateral crico-arytenoid muscle']),
    ('thyro_arytenoid', ['External part of thyro-arytenoid muscle', 'Thyro-epiglottic part of thyro-arytenoid muscle']),
    ('oblique_arytenoid', ['Ary-epiglottic part of oblique arytenoid muscle']),
]
PARTS = []
for _n, _objs in _PAIRED:
    for _s in ('r', 'l'):
        PARTS.append((f'muscle.{_n}_{_s}', [f'{o}.{_s}' for o in _objs]))
PARTS.append(('muscle.transverse_arytenoid', ['Transverse arytenoid muscle']))
PARTS += [(pid, objs) for pid, objs, *_ in _CART]
BONES = ['models/skull_{level}.glb', 'models/vertebral_column/vertebral_column_{level}.glb',
         'models/thorax/thorax_{level}.glb', 'models/upper_limb/upper_limb_{level}.glb']
BUDGET = {'full': 44000, 'medium': 22000, 'low': 9000}
MIN = {'full': 300, 'medium': 180, 'low': 100}

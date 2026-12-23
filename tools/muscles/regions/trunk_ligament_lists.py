"""Part lists shared by vertebral_column_ligament.py, thorax_ligament.py, pelvis_ligament.py."""
DISCS = ['C2-C3', 'C3-C4', 'C4-C5', 'C5-C6', 'C6-C7', 'C7-T1'] + [f'T{i}-T{i + 1}' for i in range(1, 12)] + \
        ['T12-L1', 'L1-L2', 'L2-L3', 'L3-L4', 'L4-L5', 'L5-S1']
SPINE = [(f'lig.intervertebral_disc_{d.lower().replace("-", "_")}', [f'Intervertebral disc {d}', f'Nucleus pulposus {d}']) for d in DISCS] + [
    ('lig.anterior_longitudinal', ['Anterior longitudinal ligament']),
    ('lig.posterior_longitudinal', ['Posterior longitudinal ligament']),
    ('lig.ligamenta_flava', ['Ligamenta flava']),
    ('lig.interspinous', ['Interspinous ligaments']),
    ('lig.supraspinous', ['Supraspinous ligament']),
    ('lig.nuchal', ['Nuchal ligament']),
    ('lig.intertransverse_r', ['Intertransverse ligaments.r']),
    ('lig.intertransverse_l', ['Intertransverse ligaments.l']),
]
THORAX = []
for s in ('r', 'l'):
    THORAX += [
        (f'lig.radiate_head_of_rib_{s}', [f'Radiate ligament of head of rib.{s}']),
        (f'lig.intra_articular_costal_{s}', ['Intra-articular ligament of head of rib.r' if s == 'r' else 'Intra-articular ligament of head of rib']),
        (f'lig.costotransverse_{s}', [f'Costotransverse ligament.{s}']),
        (f'lig.external_intercostal_membrane_{s}', [f'External intercostal membrane.{s}']),
        (f'lig.internal_intercostal_membrane_{s}', [f'Internal intercostal membrane.{s}']),
        # (2026-12-19) built by tools/ligaments/thorax.py
        (f'lig.radiate_sternocostal_{s}', [f'Radiate sternocostal ligaments (built).{s}']),
        (f'lig.costoxiphoid_{s}', [f'Costoxiphoid ligaments (built).{s}']),
        (f'lig.superior_costotransverse_{s}', [f'Superior costotransverse ligaments (built).{s}']),
        (f'lig.lateral_costotransverse_{s}', [f'Lateral costotransverse ligaments (built).{s}']),
        (f'lig.lumbocostal_{s}', [f'Lumbocostal ligament (built).{s}']),
    ]
THORAX += [('lig.sternal_membrane', ['Sternal membrane (built)'])]
# shaped by tools/ligaments/refit/fit/fit_second_rib.py alone
THORAX += [(f'lig.intra_articular_sternocostal_{s}', [f'Intra-articular sternocostal ligament (refit).{s}']) for s in ('r', 'l')]
PELVIS = []
for s in ('r', 'l'):
    PELVIS += [
        (f'lig.anterior_sacroiliac_{s}', [f'Anterior sacro-iliac ligament.{s}']),
        (f'lig.interosseous_sacroiliac_{s}', [f'Interosseous sacro-iliac ligament.{s}']),
        (f'lig.posterior_sacroiliac_{s}', [f'Posterior sacro-iliac ligament.{s}']),
        (f'lig.iliolumbar_{s}', [f'Iliolumbar ligament.{s}']),
        (f'lig.sacrotuberous_{s}', [f'Sacrotuberous ligament.{s}']),
        (f'lig.sacrospinous_{s}', [f'Sacrospinous ligament.{s}']),
        (f'lig.obturator_membrane_{s}', [f'Obturator membrane.{s}']),
    ]
PELVIS += [
    ('lig.interpubic_disc', ['Interpubic disc', 'Pubic symphysis']),
    ('lig.superior_pubic', ['Superior pubic ligament']),
    ('lig.inferior_pubic', ['Inferior pubic ligament']),
    ('lig.sacrococcygeal', ['Sacrococcygeal symphysis']),
    ('lig.intercornual_r', ['Intercornual ligament.r']),
    ('lig.intercornual_l', ['Intercornual ligament.l']),
    # shaped on the app's own sacrum and coccyx, the source atlas has none of them (tools/ligaments/sacrococcygeal.py)
    ('lig.anterior_sacrococcygeal', ['Anterior sacrococcygeal ligament (built)']),
    ('lig.deep_posterior_sacrococcygeal', ['Deep posterior sacrococcygeal ligament (built)']),
    ('lig.superficial_posterior_sacrococcygeal', ['Superficial posterior sacrococcygeal ligament (built)']),
    ('lig.lateral_sacrococcygeal_r', ['Lateral sacrococcygeal ligament (built).r']),
    ('lig.lateral_sacrococcygeal_l', ['Lateral sacrococcygeal ligament (built).l']),
]

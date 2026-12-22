"""The pieces of the chest organ layer (tools/organs): id, the member it is built into, where its geometry comes
from, and how many triangles its detailed level keeps (the lighter levels are shared out by tools/muscles).

member thorax_organs  the organs of the chest, a layer of the thorax region (Lồng ngực)
member neck_organs    the neck parts of the trachea and oesophagus, a layer of the head and neck region
                      (person, 2026-12-22: the two tubes are split at the neck border; the pieces join when both
                      regions are shown)"""

# (id, member, source, triangles at the detailed level)
PIECES = [
    ('organ.right_atrium', 'thorax', 'heart:right_atrium', 8000),
    ('organ.left_atrium', 'thorax', 'heart:left_atrium', 8000),
    ('organ.right_ventricle', 'thorax', 'heart:right_ventricle', 10000),
    ('organ.left_ventricle', 'thorax', 'heart:left_ventricle', 10000),
    ('organ.tricuspid_valve', 'thorax', 'heart:tricuspid_valve', 7000),
    ('organ.mitral_valve', 'thorax', 'heart:mitral_valve', 5000),
    ('organ.pulmonary_valve', 'thorax', 'heart:pulmonary_valve', 2400),
    ('organ.aortic_valve', 'thorax', 'heart:aortic_valve', 2400),
    ('organ.pericardium', 'thorax', 'pericardium:pericardium', 5000),
    ('organ.trachea_thoracic', 'thorax', 'airway:trachea_thoracic', 6000),
    ('organ.right_main_bronchus', 'thorax', 'airway:right_main', 2500),
    ('organ.left_main_bronchus', 'thorax', 'airway:left_main', 2500),
    ('organ.right_superior_lobar_bronchus', 'thorax', 'airway:right_superior', 5500),
    ('organ.right_middle_lobar_bronchus', 'thorax', 'airway:right_middle', 3500),
    ('organ.right_inferior_lobar_bronchus', 'thorax', 'airway:right_inferior', 7500),
    ('organ.left_superior_lobar_bronchus', 'thorax', 'airway:left_superior', 7000),
    ('organ.left_inferior_lobar_bronchus', 'thorax', 'airway:left_inferior', 8000),
    ('organ.right_lung_superior_lobe', 'thorax', 'za:Superior lobe of right lung', 7000),
    ('organ.right_lung_middle_lobe', 'thorax', 'za:Middle lobe of right lung', 7000),
    ('organ.right_lung_inferior_lobe', 'thorax', 'za:Inferior lobe of right lung', 7000),
    ('organ.left_lung_superior_lobe', 'thorax', 'za:Superior lobe of left lung', 7000),
    ('organ.left_lung_inferior_lobe', 'thorax', 'za:Inferior lobe of left lung', 7000),
    ('organ.pleura_r', 'thorax', 'pleura:pleura_r', 5000),
    ('organ.pleura_l', 'thorax', 'pleura:pleura_l', 5000),
    ('organ.oesophagus_thoracic', 'thorax', 'oesophagus:thoracic', 4000),
    ('organ.thymus', 'thorax', 'za:Right lobe of thymus+Left lobe of thymus', 5000),
    ('organ.trachea_cervical', 'neck', 'airway:trachea_cervical', 3500),
    ('organ.oesophagus_cervical', 'neck', 'oesophagus:cervical', 1200),
]

SOURCE_NOTE = {
    'heart': 'Z-Anatomy heart wall (four open patches) closed into four solid chambers; aortic and pulmonary leaflets from Z-Anatomy; tricuspid and mitral valve with their cords and the anterior papillary muscle of the left ventricle from BodyParts3D (tools/organs/heart.py)',
    'airway': 'BodyParts3D trachea and bronchial tree, named after Z-Anatomy\'s bronchus curves, given a wall and cut into the named pieces (tools/organs/airway.py)',
    'pericardium': 'built around this heart and the roots of its great vessels (tools/organs/pericardium.py)',
    'pleura': 'built on this body\'s lungs, ribcage and diaphragm (tools/organs/pleura.py)',
    'oesophagus': 'Z-Anatomy Oesophagus, cut under the cricoid cartilage and at the superior thoracic aperture (tools/organs/build_raw.py)',
    'za': 'Z-Anatomy',
}


def of_member(member):
    import os
    skip = [k for k in (os.environ.get('ORGANS_SKIP') or '').split(',') if k]     # (trial runs before every piece exists)
    return [p for p in PIECES if p[1] == member and p[2].split(':')[0] not in skip]


def region_parts(member):
    """the PARTS list tools/muscles/config.py reads (tools/muscles/regions/<member>_organ.py)"""
    out = []
    for pid, _, src, _ in of_member(member):
        kind, name = src.split(':', 1)
        out.append((pid, ['built:' + name + ' (' + SOURCE_NOTE[kind] + ')'] if kind != 'za' else name.split('+')))
    return out

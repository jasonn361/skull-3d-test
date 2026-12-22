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
    ('organ.tricuspid_valve', 'thorax', 'valve:tricuspid', 13000),
    ('organ.mitral_valve', 'thorax', 'valve:mitral', 11500),
    ('organ.pulmonary_valve', 'thorax', 'heart:pulmonary_valve', 2400),
    ('organ.aortic_valve', 'thorax', 'heart:aortic_valve', 2400),
    ('organ.pericardium', 'thorax', 'pericardium:pericardium', 12000),
    ('organ.trachea_thoracic', 'thorax', 'airway:trachea_thoracic', 6000),
    ('organ.right_main_bronchus', 'thorax', 'airway:right_main', 2500),
    ('organ.left_main_bronchus', 'thorax', 'airway:left_main', 2500),
    ('organ.right_superior_lobar_bronchus', 'thorax', 'airway:right_superior', 5500),
    ('organ.right_middle_lobar_bronchus', 'thorax', 'airway:right_middle', 3500),
    ('organ.right_inferior_lobar_bronchus', 'thorax', 'airway:right_inferior', 7500),
    ('organ.left_superior_lobar_bronchus', 'thorax', 'airway:left_superior', 7000),
    ('organ.left_inferior_lobar_bronchus', 'thorax', 'airway:left_inferior', 8600),
    ('organ.right_lung_superior_lobe', 'thorax', 'lungs:Superior lobe of right lung', 11000),
    ('organ.right_lung_middle_lobe', 'thorax', 'lungs:Middle lobe of right lung', 11000),
    ('organ.right_lung_inferior_lobe', 'thorax', 'lungs:Inferior lobe of right lung', 11000),
    ('organ.left_lung_superior_lobe', 'thorax', 'lungs:Superior lobe of left lung', 11000),
    ('organ.left_lung_inferior_lobe', 'thorax', 'lungs:Inferior lobe of left lung', 11000),
    ('organ.pleura_r', 'thorax', 'pleura:right', 16000),
    ('organ.pleura_l', 'thorax', 'pleura:left', 16000),
    ('organ.oesophagus_thoracic', 'thorax', 'oesophagus:thoracic', 4000),
    ('organ.thymus', 'thorax', 'thymus:thymus_r+thymus_l', 5000),
    ('organ.trachea_cervical', 'neck', 'airway:trachea_cervical', 3500),
    ('organ.oesophagus_cervical', 'neck', 'oesophagus:cervical', 1200),
]
# kept exactly as built (their count above only stands in for the budgets of the lighter levels): the lobes'
# triangles are cut along the borders of the segment areas (lungs.py), which a later collapse would blur
AS_BUILT = {p[0] for p in PIECES if p[2].startswith('lungs:')}
# how a valve's count is shared among what it is put together from: the leaflets the source has, the front leaflet with
# its cords and the further cords built here (leaflets.py)
VALVE_SHARES = {'tricuspid': (7000, 5100, 900), 'mitral': (5000, 5600, 900)}

SOURCE_NOTE = {
    'heart': 'Z-Anatomy heart wall (four open patches) closed into four solid chambers and fitted to this chest; aortic and pulmonary leaflets from Z-Anatomy; one papillary muscle of the left ventricle from BodyParts3D (tools/organs/heart.py, room.py)',
    'valve': 'BodyParts3D leaflets with their cords (posterior and septal of the tricuspid valve, posterior of the mitral valve); the anterior leaflet, which neither BodyParts3D nor Z-Anatomy has, and the cords to the papillary muscles without any built here on the bare part of the ring (tools/organs/heart.py, room.py, leaflets.py)',
    'airway': 'BodyParts3D trachea and bronchial tree, named after Z-Anatomy\'s bronchus curves, given a wall and cut into the named pieces; the left medial basal segmental bronchus, which neither has, built here (tools/organs/airway.py)',
    'pericardium': 'built around this heart and the roots of its great vessels (tools/organs/pericardium.py)',
    'lungs': 'Z-Anatomy lung lobe, rebuilt as a closed solid cut to the room it has among its neighbours, its segment areas carried over (tools/organs/lungs.py)',
    'pleura': 'built on this body\'s lungs, ribcage and diaphragm (tools/organs/pleura.py)',
    'oesophagus': 'Z-Anatomy Oesophagus, cut under the cricoid cartilage and at the superior thoracic aperture (tools/organs/build_raw.py)',
    'thymus': 'Z-Anatomy thymus lobes, moved onto the pericardium and cut to the room between it, the lungs and the breastbone (tools/organs/thymus.py)',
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
        out.append((pid, ['built:' + name + ' (' + SOURCE_NOTE[kind] + ')']))
    return out

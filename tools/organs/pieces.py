"""The pieces of the chest organs (tools/organs): id, the member they are written into, where their geometry comes
from, and how many triangles their detailed level keeps (the lighter levels are shared out by tools/muscles).

A member holds the organs of one body system in one region: each system is a layer of its own (person, 2026-12-23:
"Split them into different systems please"; data.py names the systems after the textbook's chapters). The trachea and
the oesophagus are split at the neck border (person, 2026-12-22): their pieces join when both regions are shown.

The organs of one place are built together, whatever their system (one work folder, one bake: the shade one organ
casts on the next is worked out with all of them there), and written into the members' own models at the end."""

# the members, in the order of the layers, and the place their pieces are built at
PLACE = {
    'thorax_heart': 'thorax',            # (its own vessels: member heart_vessels, tools/vessels)
    'thorax_lymphatic': 'thorax',
    'thorax_respiratory': 'thorax',
    'thorax_digestive': 'thorax',
    'neck_respiratory': 'neck',
    'neck_digestive': 'neck',
}
# (id, member, source, triangles at the detailed level)
PIECES = [
    ('organ.right_atrium', 'thorax_heart', 'heart:right_atrium', 8000),
    ('organ.left_atrium', 'thorax_heart', 'heart:left_atrium', 8000),
    ('organ.right_ventricle', 'thorax_heart', 'heart:right_ventricle', 10000),
    ('organ.left_ventricle', 'thorax_heart', 'heart:left_ventricle', 10000),
    ('organ.tricuspid_valve', 'thorax_heart', 'valve:tricuspid', 13000),
    ('organ.mitral_valve', 'thorax_heart', 'valve:mitral', 11500),
    ('organ.pulmonary_valve', 'thorax_heart', 'heart:pulmonary_valve', 2400),
    ('organ.aortic_valve', 'thorax_heart', 'heart:aortic_valve', 2400),
    ('organ.pericardium', 'thorax_heart', 'pericardium:pericardium', 12000),
    ('organ.trachea_thoracic', 'thorax_respiratory', 'airway:trachea_thoracic', 6000),
    ('organ.right_main_bronchus', 'thorax_respiratory', 'airway:right_main', 4500),
    ('organ.left_main_bronchus', 'thorax_respiratory', 'airway:left_main', 4500),
    ('organ.right_superior_lobar_bronchus', 'thorax_respiratory', 'airway:right_superior', 5500),
    ('organ.right_middle_lobar_bronchus', 'thorax_respiratory', 'airway:right_middle', 3500),
    ('organ.right_inferior_lobar_bronchus', 'thorax_respiratory', 'airway:right_inferior', 7500),
    ('organ.left_superior_lobar_bronchus', 'thorax_respiratory', 'airway:left_superior', 7000),
    ('organ.left_inferior_lobar_bronchus', 'thorax_respiratory', 'airway:left_inferior', 8600),
    ('organ.right_lung_superior_lobe', 'thorax_respiratory', 'lungs:Superior lobe of right lung', 11000),
    ('organ.right_lung_middle_lobe', 'thorax_respiratory', 'lungs:Middle lobe of right lung', 11000),
    ('organ.right_lung_inferior_lobe', 'thorax_respiratory', 'lungs:Inferior lobe of right lung', 11000),
    ('organ.left_lung_superior_lobe', 'thorax_respiratory', 'lungs:Superior lobe of left lung', 11000),
    ('organ.left_lung_inferior_lobe', 'thorax_respiratory', 'lungs:Inferior lobe of left lung', 11000),
    ('organ.pleura_r', 'thorax_respiratory', 'pleura:right', 16000),
    ('organ.pleura_l', 'thorax_respiratory', 'pleura:left', 16000),
    ('organ.oesophagus_thoracic', 'thorax_digestive', 'oesophagus:thoracic', 4000),
    ('organ.thymus', 'thorax_lymphatic', 'thymus:thymus_r+thymus_l', 5000),
    ('organ.trachea_cervical', 'neck_respiratory', 'airway:trachea_cervical', 3500),
    ('organ.oesophagus_cervical', 'neck_digestive', 'oesophagus:cervical', 1200),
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


def of_place(place):
    import os
    skip = [k for k in (os.environ.get('ORGANS_SKIP') or '').split(',') if k]     # (trial runs before every piece exists)
    return [p for p in PIECES if PLACE[p[1]] == place and p[2].split(':')[0] not in skip]


def members_at(place):
    """{member: its parts} of a place, for tools/muscles/config.py (MEMBERS) and the steps after it"""
    out = {}
    for pid, member, *_ in of_place(place):
        out.setdefault(member, []).append(pid)
    return {m: out[m] for m in PLACE if m in out}


def region_parts(place):
    """the PARTS list tools/muscles/config.py reads (tools/muscles/regions/<place>_organ.py)"""
    out = []
    for pid, _, src, _ in of_place(place):
        kind, name = src.split(':', 1)
        out.append((pid, ['built:' + name + ' (' + SOURCE_NOTE[kind] + ')']))
    return out

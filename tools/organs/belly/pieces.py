"""The pieces of the belly's organs (tools/organs/belly): id, the member they are written into, the shapes they are put
together from (WORK/shapes/<name>.npz, made by the steps in README.md), and how many triangles their detailed level keeps.

One body system, the digestive one (VTT chapter IX teaches the spleen in it too), in two regions: what lies in the belly
proper is a layer of the thorax region, beside the belly wall and the diaphragm; the sigmoid colon, the rectum and the
anal canal lie in the pelvis (VTT p. 243). The organs of one place are built together (one bake), as in the chest."""

PLACE = {'abdomen_digestive': 'abdomen', 'pelvis_digestive': 'pelvis'}
# (id, member, shapes joined with +, triangles at the detailed level)
PIECES = [
    ('organ.oesophagus_abdominal', 'abdomen_digestive', 'gut:oesophagus_abdominal', 1400),
    ('organ.lesser_omentum', 'abdomen_digestive', 'sheet:lesser_omentum', 4500),
    ('organ.greater_omentum', 'abdomen_digestive', 'sheet:greater_omentum', 13000),
    ('organ.transverse_mesocolon', 'abdomen_digestive', 'sheet:transverse_mesocolon', 7500),
    ('organ.parietal_peritoneum', 'abdomen_digestive', 'lining:parietal', 14000),
    ('organ.stomach', 'abdomen_digestive', 'gut:stomach', 9000),
    ('organ.jejunum', 'abdomen_digestive', 'bowel:jejunum', 15000),
    ('organ.ileum', 'abdomen_digestive', 'bowel:ileum', 18000),
    ('organ.mesentery', 'abdomen_digestive', 'bowel:mesentery', 15000),
    ('organ.caecum', 'abdomen_digestive', 'gut:caecum', 4500),
    ('organ.appendix', 'abdomen_digestive', 'appendix:appendix+mesoappendix', 5000),
    ('organ.ascending_colon', 'abdomen_digestive', 'gut:ascending_colon', 10500),
    ('organ.transverse_colon', 'abdomen_digestive', 'gut:transverse_colon', 14500),
    ('organ.descending_colon', 'abdomen_digestive', 'gut:descending_colon', 9000),
    ('organ.duodenum', 'abdomen_digestive', 'gut:duodenum', 7000),
    ('organ.pancreas', 'abdomen_digestive', 'gland:pancreas', 10000),
    ('organ.spleen', 'abdomen_digestive', 'gland:spleen', 5000),
    ('organ.liver', 'abdomen_digestive', 'gland:liver', 15000),
    ('organ.falciform_ligament', 'abdomen_digestive', 'sheet:falciform', 4000),
    ('organ.coronary_ligament', 'abdomen_digestive', 'sheet:coronary', 4500),
    ('organ.right_hepatic_duct', 'abdomen_digestive', 'duct:right_hepatic_duct', 900),
    ('organ.left_hepatic_duct', 'abdomen_digestive', 'duct:left_hepatic_duct', 1200),
    ('organ.common_hepatic_duct', 'abdomen_digestive', 'duct:common_hepatic_duct', 1200),
    ('organ.gallbladder', 'abdomen_digestive', 'gland:gallbladder', 3000),
    ('organ.cystic_duct', 'abdomen_digestive', 'duct:cystic_duct', 1600),
    ('organ.bile_duct', 'abdomen_digestive', 'duct:bile_duct', 2200),
    ('organ.sigmoid_colon', 'pelvis_digestive', 'sigmoid:sigmoid_colon+sigmoid_mesocolon', 19000),
    ('organ.rectum', 'pelvis_digestive', 'gut:rectum', 6000),
    ('organ.anal_canal', 'pelvis_digestive', 'gut:anal_canal', 2000),
]
# how the triangles of a bowel with its own mesentery are shared between the two
SHARES = {'organ.appendix': (3200, 1800), 'organ.sigmoid_colon': (15000, 4000)}
# the sheets of peritoneum that cover other organs: away when the page opens, one switch puts them on (data.py SACS);
# they cast no contact shade on what they cover
SHEETS_ON_ORGANS = ['organ.lesser_omentum', 'organ.greater_omentum', 'organ.transverse_mesocolon', 'organ.parietal_peritoneum', 'organ.mesentery']

_BP = 'BodyParts3D, fitted to this body\'s diaphragm, belly wall and neighbours'
SOURCE_NOTE = {
    'gut': _BP + ' and cut where the textbook parts it (tools/organs/belly/gut.py)',
    'gland': _BP + ' (tools/organs/belly/gut.py)',
    'bowel': 'grown in the room this belly leaves, along the textbook\'s root, its length shortened (tools/organs/belly/fan.py)',
    'sheet': 'built between the lines the textbook attaches it to (tools/organs/belly/sheets.py)',
    'lining': 'built on this body\'s belly wall and organs (tools/organs/belly/lining.py)',
    'duct': 'built along the textbook\'s path (tools/organs/belly/ducts.py)',
    'appendix': 'BodyParts3D appendix with its mesentery built beside it (tools/organs/belly/gut.py, sheets.py)',
    'sigmoid': 'BodyParts3D colon, its pelvic loop laid out again in this pelvis, with its mesentery built behind it (tools/organs/belly/gut.py, sheets.py)',
}


def of_place(place):
    return [p for p in PIECES if PLACE[p[1]] == place]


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

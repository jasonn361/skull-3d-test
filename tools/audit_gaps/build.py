"""Textbook audit gaps (2026-12-17, thread "Fix the textbook audit gaps"; audit report
https://claude.ai/artifact/KUMPGAXJYNrmzeYU1w6u4L). Items a textbook teaches that the app named only on cards, or not
at all, now shown on the model (the person's rule: nothing card-only):

  spine     the four curvatures (đoạn cong cổ, ngực, thắt lưng, cùng cụt), the whole vertebral canal (ống sống),
            a cervical rib's place on C7 (variant); "also called: vertebra prominens" on C7
  ribcage   the costal margin (cung sườn), the infrasternal angle (góc dưới ức), neck and tubercle of the first rib
            (both sides)
  pelvis    the pelvic cavity (ổ chậu), on the lesser pelvis's inner walls
  arm       the two sesamoid bones of the thumb (their usual area, "position varies")
  leg       the os trigonum (xương tam giác; its usual area behind the talus, "position varies")

Whole items (a curvature, the canal, the margin) are cards with card.whole and a piece "<card>@<part>" on each bone,
as tools/joint_marks/build.py makes joints. Card text = checked facts with two sources only. Idempotent.

Run order: tools/pelvis/build_pelvis.py, tools/joint_marks/build.py, THIS, tools/leg_pelvis_view/build.py,
tools/practice_gaps/build.py.

    python3 tools/audit_gaps/build.py
"""
import json, os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'joint_marks'))
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
import build as JM  # noqa: E402  (tools/joint_marks/build.py)
from geom import region_from_field, region_area_mm2, field_of_mark, r5  # noqa: E402

ROOT = JM.ROOT
TAG = 'made by tools/audit_gaps/build.py'
LEVELS = JM.LEVELS
OUT = JM.OUT
read, write, write_landmarks, unit = JM.read, JM.write, JM.write_landmarks, JM.unit
NOTE = {'vi': 'Vị trí thay đổi tùy người.', 'en': 'Position varies from person to person.'}

SOURCES = [
    {'id': 'openstax-ap2e-vertebral-column', 'title': 'Anatomy and Physiology 2e, 7.3 The Vertebral Column (OpenStax)',
     'publisher': 'openstax', 'url': 'https://openstax.org/books/anatomy-and-physiology-2e/pages/7-3-the-vertebral-column',
     'licence': 'CC BY 4.0', 'use': 'adapt', 'lang': 'en'},
    {'id': 'openstax-ap2e-thoracic-cage', 'title': 'Anatomy and Physiology 2e, 7.4 The Thoracic Cage (OpenStax)',
     'publisher': 'openstax', 'url': 'https://openstax.org/books/anatomy-and-physiology-2e/pages/7-4-the-thoracic-cage',
     'licence': 'CC BY 4.0', 'use': 'adapt', 'lang': 'en'},
    {'id': 'vtt-bai-giang-giai-phau-2026', 'title': 'Bài giảng Giải phẫu, Khoa Y, ĐH Võ Trường Toản (2026)',
     'publisher': 'slideshare', 'url': 'https://www.slideshare.net/slideshow/287427502',
     'licence': 'internal lecture; names and facts read only, no text copied', 'use': 'cite', 'lang': 'vi'},
]

# new facts (each with two sources that agree; the checked words are in 'checked')
FACTS = {
    'vertebral_column': [
        {'id': 'f.column.curvatures.four', 'about': 'column.thoracic_curvature', 'kind': 'shape',
         'text': {'vi': 'Nhìn từ bên, cột sống có bốn đoạn cong: đoạn cổ và đoạn thắt lưng lồi về phía trước, đoạn ngực và đoạn cùng cụt lồi về phía sau.',
                  'en': 'Seen from the side, the vertebral column has four curvatures: the cervical and lumbar are convex anteriorly, the thoracic and sacral convex posteriorly.'},
         'refs': ['openstax-ap2e-vertebral-column', 'vtt-bai-giang-giai-phau-2026'],
         'checked': {'openstax-ap2e-vertebral-column': 'two primary curvatures (thoracic and sacrococcygeal curves) and two secondary curvatures (cervical and lumbar curves) ... Secondary curves are concave posteriorly, opposite in direction to the original fetal curvature',
                     'vtt-bai-giang-giai-phau-2026': 'Các đoạn cong của cột sống: nhìn nghiêng có 4 đoạn cong; đoạn cổ và thắt lưng lồi ra trước, đoạn ngực và cùng cụt lồi ra sau'}},
        {'id': 'f.column.curvatures.primary', 'about': 'column.thoracic_curvature', 'kind': 'development',
         'text': {'vi': 'Đoạn cong ngực và đoạn cong cùng cụt là các đoạn cong nguyên phát; đoạn cong cổ và đoạn cong thắt lưng là các đoạn cong thứ phát.',
                  'en': 'The thoracic and sacral curvatures are primary; the cervical and lumbar curvatures are secondary.'},
         'refs': ['openstax-ap2e-vertebral-column', 'kh-vertebral-column'],
         'checked': {'openstax-ap2e-vertebral-column': 'two primary curvatures (thoracic and sacrococcygeal curves) and two secondary curvatures (cervical and lumbar curves)',
                     'kh-vertebral-column': 'Kyphoses are primary curvatures while lordoses are secondary curvatures.'}},
        {'id': 'f.column.vertebral_canal.identity', 'about': 'column.vertebral_canal', 'kind': 'identity',
         'text': {'vi': 'Lỗ đốt sống của các đốt sống chồng lên nhau tạo nên ống sống, chứa và bảo vệ tủy sống.',
                  'en': 'The vertebral foramina of successive vertebrae together form the vertebral canal, which contains and protects the spinal cord.'},
         'refs': ['openstax-ap2e-vertebral-column', 'kh-vertebral-column'],
         'checked': {'openstax-ap2e-vertebral-column': 'the vertebral foramina of all of the vertebrae align to form the vertebral (spinal) canal, which serves as the bony protection and passageway for the spinal cord',
                     'kh-vertebral-column': 'The vertebral canal is the space throughout the spinal column that is enclosed by the vertebral foramina; the spinal cord travels through the vertebral canal'}},
        {'id': 'f.vertebra_c7.cervical_rib', 'about': 'vertebra_c7.cervical_rib', 'kind': 'variant',
         'text': {'vi': 'Một số người có thêm một xương sườn cổ, mọc từ đốt sống cổ VII.',
                  'en': 'Some individuals have an additional cervical rib arising from the seventh cervical vertebra.'},
         'same_as': ('thorax', 'f.region.thoracic_cage.cervical_rib')},
        {'id': 'f.vertebra_c7.cervical_rib_press', 'about': 'vertebra_c7.cervical_rib', 'kind': 'clinical',
         'text': {'vi': 'Xương sườn cổ có thể chèn ép động mạch dưới đòn hoặc đám rối thần kinh cánh tay, gây đau và tê tay.',
                  'en': 'A cervical rib may compress the subclavian artery or the brachial plexus, causing pain in the arm or numbness of the fingers.'},
         'same_as': ('thorax', 'f.region.thoracic_cage.cervical_rib_press')},
    ],
    'thorax': [
        {'id': 'f.rib_1.neck.identity', 'about': 'rib_1.neck', 'kind': 'identity',
         'text': {'vi': 'Cổ sườn là đoạn dẹt, thắt hẹp nằm ngay ngoài đầu sườn.',
                  'en': 'The neck of a rib is the narrowed, flattened part immediately lateral to its head.'},
         'refs': ['openstax-ap2e-thoracic-cage', 'wp-rib'],
         'checked': {'openstax-ap2e-thoracic-cage': 'Lateral to the head is the narrowed neck of the rib',
                     'wp-rib': 'The neck of the rib is a flattened part that extends laterally from the head'}},
        {'id': 'f.rib_1.tubercle.identity', 'about': 'rib_1.tubercle', 'kind': 'identity',
         'text': {'vi': 'Củ sườn là một mấu lồi nhỏ ở mặt sau xương sườn, phía ngoài cổ sườn.',
                  'en': 'The tubercle of a rib is a small prominence on the posterior surface of the rib, lateral to its neck.'},
         'refs': ['openstax-ap2e-thoracic-cage', 'wp-rib'],
         'checked': {'openstax-ap2e-thoracic-cage': 'A small bump on the posterior rib surface is the tubercle of the rib',
                     'wp-rib': 'A tubercle of rib on the posterior surface of the neck of the rib'}},
    ],
    'lower_limb': [
        {'id': 'f.talus.os_trigonum.identity', 'about': 'talus.os_trigonum', 'kind': 'variant',
         'text': {'vi': 'Củ ngoài của mỏm sau xương sên đôi khi không liền với xương sên mà tạo thành một xương nhỏ riêng, gọi là xương tam giác.',
                  'en': 'The lateral tubercle of the posterior process of the talus sometimes remains a separate small bone, the os trigonum.'},
         'refs': ['wp-os-trigonum', 'wp-talus'],
         'checked': {'wp-os-trigonum': 'represents a failure of fusion of the lateral tubercle of the posterior process of the talus bone',
                     'wp-talus': 'this process is sometimes separated ... and is then known as the os trigonum'}},
    ],
}

# cards: id -> (region, kind, depth, names, facts, view, extra)
CARDS = {
    'column.cervical_curvature': ('vertebral_column', 'area', 'core',
        {'vi': 'đoạn cong cổ', 'vi_alt': [], 'en': 'cervical curvature', 'vi_draft': True},
        ['f.column.curvatures.four', 'f.column.curvatures.primary'], [-1.5708, 1.45], {'whole': True}),
    'column.thoracic_curvature': ('vertebral_column', 'area', 'core',
        {'vi': 'đoạn cong ngực', 'vi_alt': [], 'en': 'thoracic curvature', 'vi_draft': True},
        ['f.thoracic_vertebrae.kyphosis', 'f.column.curvatures.four', 'f.column.curvatures.primary'], [-1.5708, 1.45], {'whole': True}),
    'column.lumbar_curvature': ('vertebral_column', 'area', 'core',
        {'vi': 'đoạn cong thắt lưng', 'vi_alt': [], 'en': 'lumbar curvature', 'vi_draft': True},
        ['f.lumbar_vertebrae.lordosis', 'f.vertebra_l3.body.deeper_front', 'f.column.curvatures.primary'], [-1.5708, 1.45], {'whole': True}),
    # (from the side alone the front of the sacrum hides behind its own edge)
    'column.sacral_curvature': ('vertebral_column', 'area', 'core',
        {'vi': 'đoạn cong cùng cụt', 'vi_alt': [], 'en': 'sacral curvature', 'vi_draft': True},
        ['f.column.curvatures.four', 'f.column.curvatures.primary'], [-1.2, 1.45], {'whole': True}),
    'column.vertebral_canal': ('vertebral_column', 'area', 'core',
        {'vi': 'ống sống', 'vi_alt': [], 'en': 'vertebral canal', 'vi_draft': False},
        ['f.column.vertebral_canal.identity', 'f.lumbar_vertebrae.cauda', 'f.sacrum.sacral_canal.identity'], [3.1416, 0.3], {'whole': True}),
    'vertebra_c7.cervical_rib': ('vertebral_column', 'area', 'all',
        {'vi': 'xương sườn cổ', 'vi_alt': [], 'en': 'cervical rib', 'vi_draft': True},
        ['f.vertebra_c7.cervical_rib', 'f.vertebra_c7.cervical_rib_press'], None, {}),
    'thoracic_cage.costal_margin': ('thorax', 'line', 'core',
        {'vi': 'cung sườn', 'vi_alt': [], 'en': 'costal margin', 'vi_draft': True},
        ['f.region.thoracic_cage.costal_margin', 'f.region.thoracic_cage.inferior_aperture'], [0.0, 1.45], {'whole': True}),
    'thoracic_cage.infrasternal_angle': ('thorax', 'area', 'core',
        {'vi': 'góc dưới ức', 'vi_alt': [], 'en': 'infrasternal angle', 'vi_draft': True},
        ['f.region.thoracic_cage.infrasternal_angle', 'f.xiphoid_process.xiphisternal_joint.angle'], [0.0, 1.45], {'whole': True}),
    'rib_1.neck': ('thorax', 'area', 'core',
        {'vi': 'cổ sườn I', 'vi_alt': ['cổ sườn'], 'en': 'neck of the first rib', 'la': 'collum costae primae', 'vi_draft': True},
        ['f.rib_1.neck.identity'], None, {}),
    'rib_1.tubercle': ('thorax', 'point', 'core',
        {'vi': 'củ sườn I', 'vi_alt': ['củ sườn'], 'en': 'tubercle of the first rib', 'la': 'tuberculum costae primae', 'vi_draft': True},
        ['f.rib_1.tubercle.identity', 'f.rib_6.tubercle.costotransverse'], None, {}),
    'pelvis.pelvic_cavity': ('pelvis', 'area', 'core',
        {'vi': 'ổ chậu', 'vi_alt': [], 'en': 'pelvic cavity', 'vi_draft': True},
        ['f.pelvis.lesser_pelvis.cavity'], [0.0, 0.6], {'whole': True}),
    'metacarpal_1.sesamoids': ('upper_limb', 'area', 'all',
        {'vi': 'xương vừng ngón cái', 'vi_alt': [], 'en': 'sesamoid bones of the thumb', 'vi_draft': True},
        ['f.metacarpal_1.sesamoids'], None, {}),
    'talus.os_trigonum': ('lower_limb', 'area', 'all',
        {'vi': 'xương tam giác', 'vi_alt': [], 'en': 'os trigonum', 'vi_draft': True},
        ['f.talus.os_trigonum.identity'], None, {}),
}
EN_ALT = {'column.cervical_curvature': ['cervical lordosis'], 'column.thoracic_curvature': ['thoracic kyphosis'],
          'column.lumbar_curvature': ['lumbar lordosis'], 'column.sacral_curvature': ['sacral kyphosis'],
          'thoracic_cage.costal_margin': ['costal arch'], 'vertebra_c7': ['vertebra prominens']}
VI_ALT = {'column.thoracic_curvature': ['đường cong gù ngực'], 'column.lumbar_curvature': ['đường cong ưỡn thắt lưng']}

SPINE_ALL = ['atlas'] + JM.SPINE
CERV = ['axis'] + [f'vertebra_c{i}' for i in range(3, 8)]
LUMB = [f'vertebra_l{i}' for i in range(1, 6)]


def front(part, lv):
    m = JM.part_mesh(part, lv)
    return np.where(m['n'][:, 2] > 0.3, -0.001, OUT)


def near_mid(fn, lim):
    def f(part, lv):
        out = fn(part, lv).copy()
        out[np.abs(JM.part_mesh(part, lv)['v'][:, 0]) > lim] = OUT
        return out
    return f

CANAL = {}
PX = 0.0004   # raster cell (m)


def canal_hole(part):
    """The vertebral foramen of one vertebra seen down the column: the vertebra's triangles drawn on a plane across
    the column's local direction (from the vertebra above to the one below); the empty cells that the outside cannot
    reach are holes, and the largest one is the foramen (a cervical transverse foramen is far smaller)."""
    if part in CANAL:
        return CANAL[part]
    from PIL import Image, ImageDraw
    from scipy import ndimage
    marks = JM.marks('vertebral_column')
    mid = lambda q: np.mean([a[:3] for a in marks[f'{q}.vertebral_foramen']['a']], axis=0)
    seq = SPINE_ALL
    i = seq.index(part)
    lo, hi = seq[max(i - 1, 0)], seq[min(i + 1, len(seq) - 1)]
    ax = unit(mid(lo) - mid(hi))
    e1 = unit(np.cross(ax, [0, 0, 1.0]))
    e2 = unit(np.cross(ax, e1))
    m = JM.part_mesh(part, 'full')
    uv = np.c_[m['v'] @ e1, m['v'] @ e2]
    o = uv.min(axis=0) - 0.003
    W, H = (np.ceil((uv.max(axis=0) - o + 0.003) / PX)).astype(int)
    img = Image.new('1', (int(W), int(H)), 0)
    dr = ImageDraw.Draw(img)
    pix = (uv - o) / PX
    for f in m['f']:
        dr.polygon([tuple(pix[j]) for j in f], fill=1, outline=1)
    solid = np.array(img, dtype=bool)
    lab, n = ndimage.label(~solid)
    border = set(np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    sizes = [(int((lab == k).sum()), k) for k in range(1, n + 1) if k not in border]
    assert sizes, part
    hole = lab == max(sizes)[1]
    dist = ndimage.distance_transform_edt(~hole) * PX
    ys, xs = np.nonzero(hole)
    c2 = np.array([xs.mean(), ys.mean()]) * PX + o
    CANAL[part] = (dist, o, e1, e2, c2, max(sizes)[0] * PX * PX * 1e6)
    return CANAL[part]


def canal(part, lv):
    dist, o, e1, e2, c2, _ = canal_hole(part)
    m = JM.part_mesh(part, lv)
    uv = np.c_[m['v'] @ e1, m['v'] @ e2]
    ij = np.clip(((uv - o) / PX).round().astype(int), 0, [dist.shape[1] - 1, dist.shape[0] - 1])
    d = dist[ij[:, 1], ij[:, 0]]
    f = d - 0.0012
    inward = unit(c2 - uv)
    n2 = np.c_[m['n'] @ e1, m['n'] @ e2]
    f[np.einsum('ij,ij->i', n2, inward) < 0.25] = OUT
    return f


ring_low = lambda p, lv: JM.thoracic_ring(p, lv, True)
mk = JM.mk
WHOLE = {
    'vertebral_column': {
        'column.cervical_curvature': ('core', JM.OUTER_R, [mk(v, [f'{v}.body']) for v in CERV]),
        'column.thoracic_curvature': ('core', JM.OUTER_R, [mk(v, [f'{v}.body']) for v in JM.TV]),
        'column.lumbar_curvature': ('core', JM.OUTER_R, [mk(v, [f'{v}.body']) for v in LUMB]),
        'column.sacral_curvature': ('core', JM.OUTER_R, [mk('sacrum', ['sacrum.pelvic_surface']), mk('coccyx', fn=front)]),
        'column.vertebral_canal': ('core', JM.BACK, [mk(v, fn=canal) for v in SPINE_ALL] + [mk('sacrum', ['sacrum.sacral_canal'])]),
    },
    'thorax': {
        'thoracic_cage.costal_margin': ('core', JM.FRONT, sum((JM.thorax_sides(lambda s, n=n: mk(f'cartilage.costal_{n}_{s}', fn=ring_low))
                                                               for n in (7, 8, 9, 10)), [])),
        'thoracic_cage.infrasternal_angle': ('core', JM.FRONT, [mk('xiphoid_process', ['xiphoid_process.xiphisternal_joint'])] +
                                             JM.thorax_sides(lambda s: mk(f'cartilage.costal_7_{s}', fn=near_mid(ring_low, 0.03)))),
    },
}


def centre_vertex(mf, f):
    inside = np.nonzero(f < 0)[0]
    c = mf['v'][inside].mean(axis=0)
    vi = inside[np.argmin(np.linalg.norm(mf['v'][inside] - c, axis=1))]
    return mf['v'][vi], mf['n'][vi]


def mark_from_fields(mesh_of, fields, z, k, c, sides=False):
    mkd = {'z': z, 'k': k, 'c': c}
    for lv in LEVELS:
        f = fields[lv]
        reg = region_from_field(mesh_of(lv), f, soft_mm=1.0)
        grow = 0
        while not reg and grow < 6:
            grow += 1
            reg = region_from_field(mesh_of(lv), f - grow * 0.001, soft_mm=1.0)
        assert reg, lv
        mkd[lv] = reg
    mf = mesh_of('full')
    f = fields['full']
    anchors = []
    if sides:
        for s in (-1, 1):
            g = f.copy()
            g[mf['v'][:, 0] * s <= 0] = OUT
            p, n = centre_vertex(mf, g)
            anchors.append([*r5(p), *[round(float(x), 3) for x in n]])
    else:
        p, n = centre_vertex(mf, f)
        anchors.append([*r5(p), *[round(float(x), 3) for x in n]])
    mkd['a'] = anchors
    mkd['mm2'] = round(region_area_mm2(mf, f), 1)
    return mkd


# ------------------------------------------------------------- single-bone items
def rib1_fields(side):
    rib = f'rib_1_{side}'
    tub = {lv: JM.tubercle_contact(rib, lv) for lv in LEVELS}
    mf = JM.part_mesh(rib, 'full')
    head = JM.mark_field('thorax', f'{rib}.head', rib, 'full')
    H = mf['v'][head < 0].mean(axis=0)
    T = mf['v'][tub['full'] < 0].mean(axis=0)
    ax = T - H
    L = np.linalg.norm(ax)
    u = ax / L
    neck = {}
    for lv in LEVELS:
        m = JM.part_mesh(rib, lv)
        d = m['v'] - H
        t = d @ u / L
        r = np.linalg.norm(d - np.outer(d @ u, u), axis=1)
        f = r - 0.0075
        f[(t < 0.25) | (t > 0.8)] = OUT
        hf = JM.mark_field('thorax', f'{rib}.head', rib, lv)
        f[hf < 0] = OUT
        f[tub[lv] < 0] = OUT
        neck[lv] = f
    return neck, tub


def c7_rib_fields():
    out = {}
    for lv in LEVELS:
        m = JM.part_mesh('vertebra_c7', lv)
        f = JM.mark_field('vertebral_column', 'vertebra_c7.transverse_process', 'vertebra_c7', lv).copy()
        xmax = np.abs(JM.part_mesh('vertebra_c7', 'full')['v'][:, 0]).max()
        f[np.abs(m['v'][:, 0]) < 0.72 * xmax] = OUT
        f[m['n'][:, 2] < -0.2] = OUT   # its front and tip, where a cervical rib joins
        out[lv] = f
    return out


def sesamoid_fields():
    d = unit([0.35, 0.0, 1.0])
    out = {}
    for lv in LEVELS:
        m = JM.part_mesh('metacarpal_1_r', lv)
        f = JM.mark_field('upper_limb', 'metacarpal_1.head', 'metacarpal_1_r', lv).copy()
        f[m['n'] @ d < 0.35] = OUT
        out[lv] = f
    return out


def trigonum_fields():
    return {lv: JM.mark_field('lower_limb', 'talus.lateral_tubercle', 'talus_r', lv) for lv in LEVELS}


# a typical area's drawn patch (as tools/leg_extras/build.py): centre then RINGS rings of SEGS points per level
RINGS, SEGS = 4, 32
TRI = {}


def tri(region, part, lv):
    key = (region, part, lv)
    if key not in TRI:
        m = JM.part_mesh(part, lv)
        TRI[key] = trimesh.Trimesh(m['v'], m['f'], process=False)
    return TRI[key]


def patch(region, part, c, n, along, a, b):
    across = unit(np.cross(n, along))
    pts = [c]
    for r in range(1, RINGS + 1):
        for j in range(SEGS):
            t = 2 * np.pi * j / SEGS
            pts.append(c + (r / RINGS) * (a * np.cos(t) * along + b * np.sin(t) * across))
    pts = np.array(pts)
    rec = {'part': part, 'n': [round(float(x), 3) for x in n], 'along': [round(float(x), 3) for x in along], 'a': [a, b]}
    for lv in LEVELS:
        mesh = tri(region, part, lv)
        q, _, _ = trimesh.proximity.closest_point(mesh, pts)
        rec[lv] = {'v': [round(float(x), 6) for p in q for x in p]}
    return rec


def ellipse_field(part, lv, c, n, along, a, b):
    m = JM.part_mesh(part, lv)
    d = m['v'] - c
    t = d @ along
    s = np.linalg.norm(d - np.outer(t, along) - np.outer(d @ n, n), axis=1)
    f = (np.sqrt((t / a) ** 2 + (s / b) ** 2) - 1) * b
    f[(m['n'] @ n) < 0.2] = OUT
    f[np.abs(d @ n) > 0.006] = OUT
    return f


SINGLE = {
    # card: (region, part, fields fn, k, sides, typical (a, b) in m or None)
    'vertebra_c7.cervical_rib': ('vertebral_column', 'vertebra_c7', c7_rib_fields, 1, True, None),
    'metacarpal_1.sesamoids': ('upper_limb', 'metacarpal_1_r', sesamoid_fields, 4, False, (0.006, 0.0045)),
    'talus.os_trigonum': ('lower_limb', 'talus_r', trigonum_fields, 4, False, (0.006, 0.0045)),
}


def facts_for(region, F):
    """New facts into the region's facts file (replacing an earlier run's); returns their ids."""
    src = {s['id'] for s in read('content/sources.json')['sources']}
    new = []
    for spec in FACTS.get(region, []):
        if 'same_as' in spec:
            pk, fid = spec['same_as']
            base = next(f for f in read(f'content/{pk}/facts.json')['facts'] if f['id'] == fid)
            assert base['status'] == 'cross_checked' and len(base['sources']) >= 2
            fact = json.loads(json.dumps(base))
            fact.update({'id': spec['id'], 'about': spec['about'], 'kind': spec['kind']})
            assert fact['text'] == spec['text']
        else:
            assert len(spec['refs']) >= 2 and all(r in src for r in spec['refs']), spec['id']
            fact = {'id': spec['id'], 'about': spec['about'], 'kind': spec['kind'], 'text': spec['text'], 'depth': 'core',
                    'status': 'cross_checked', 'sources': [{'ref': r} for r in spec['refs']],
                    'checked': {'anatomy': [{'ref': r, 'value': v} for r, v in spec['checked'].items()]}, 'neighbours': [],
                    'source': TAG}
        new.append(fact)
    ids = {f['id'] for f in new}
    F['facts'] = [f for f in F['facts'] if f['id'] not in ids] + new
    return ids


def card_for(cid, F, C):
    region, kind, depth, names, fids, view, extra = CARDS[cid]
    byid = {f['id']: f for f in F['facts']}
    facts = [byid[f] for f in fids]
    for f in facts:
        assert f.get('status') == 'cross_checked' and len(f.get('sources', [])) >= 2, f['id']
    home = None
    whole = extra.get('whole')
    if whole:
        specs = WHOLE.get(region, {}).get(cid, (None, None, []))[2]
        bones = []
        for s in specs:
            b = JM.content_id(s['part'])
            if b not in bones:
                bones.append(b)
        if region == 'pelvis':
            bones = ['hip_bone', 'sacrum']
        regions = []
        for b in bones:
            h = C.get(b, {}).get('home')
            if h and h not in regions:
                regions.append(h)
        part = bones[0]
    else:
        part = cid.split('.')[0]
        home = C.get(part, {}).get('home')
        regions = [home] if home else []
    card = {'id': cid, 'type': 'landmark', 'part': part, 'kind': kind, 'depth': depth, 'regions': regions, 'names': names,
            'text': {'core': [{'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]} for f in facts], 'extra': []},
            'facts': [f['id'] for f in facts], 'contains': [], 'source': TAG}
    if whole:
        card.update({'whole': True})
        if view:
            card['view'] = view
    return card


def main():
    src = read('content/sources.json')
    have = {s['id'] for s in src['sources']}
    src['sources'] += [s for s in SOURCES if s['id'] not in have]
    write(src, 'content/sources.json', spaced=True)
    I = read('content/index.json')
    A = read('content/alt_names.json')
    for region in ('vertebral_column', 'thorax', 'pelvis', 'upper_limb', 'lower_limb'):
        L = read(f'models/{region}/landmarks.json')
        R = read(f'models/{region}/landmark_regions.json')
        mine = {cid for cid, v in CARDS.items() if v[0] == region}
        L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
        for k in [k for k in R['marks'] if k.split('@')[0] in mine or (k.split('.', 1)[0].startswith('rib_1_') and k.split('.', 1)[1] in ('neck', 'tubercle'))]:
            del R['marks'][k]
        top = max(m['z'] for m in R['marks'].values())
        recs, patches = [], {}
        # whole items (joint-style pieces)
        if region in WHOLE:
            r2, m2, rep = JM.build_region(region, WHOLE[region])
            for r in r2:
                r['source_label'] = TAG
            recs += r2
            R['marks'].update(m2)
            print(region, ', '.join(f'{a} {b}' for a, b in rep))
        if region == 'pelvis':
            for part in ('hip_bone_r', 'hip_bone_l', 'sacrum'):
                base = R['marks'][f'pelvis.lesser_pelvis@{part}']
                lid = f'pelvis.pelvic_cavity@{part}'
                R['marks'][lid] = dict(json.loads(json.dumps(base)), z=JM.Z, k=JM.K, c=4)
                old = next(l for l in L['landmarks'] if l['id'] == f'pelvis.lesser_pelvis@{part}')
                recs.append({'id': lid, 'card': 'pelvis.pelvic_cavity', 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                             'p': old['p'], 'n': old['n'], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
        if region == 'thorax':
            for s in ('r', 'l'):
                neck, tub = rib1_fields(s)
                rib = f'rib_1_{s}'
                for name, fields, k, kind in (('neck', neck, 3, 'area'), ('tubercle', tub, 4, 'point')):
                    lid = f'{rib}.{name}'
                    top += 1
                    mkd = mark_from_fields(lambda lv, rib=rib: JM.part_mesh(rib, lv), fields, top, k, 9 if name == 'neck' else 2)
                    R['marks'][lid] = mkd
                    a = mkd['a'][0]
                    recs.append({'id': lid, 'part': rib, 'kind': kind, 'pos': 'G', 'card': f'rib_1.{name}', 'source_label': TAG,
                                 'p': a[:3], 'n': a[3:], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
                    print(lid, mkd['mm2'], 'mm2')
        for cid, (reg, part, fn, k, sides, typ) in SINGLE.items():
            if reg != region:
                continue
            fields = fn()
            top += 1
            mkd = mark_from_fields(lambda lv, part=part: JM.part_mesh(part, lv), fields, top, k, 6, sides=sides)
            a = mkd['a'][0]
            rec = {'id': cid, 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG, 'p': a[:3], 'n': a[3:],
                   'lod_gap_mm': {'medium': 0.0, 'low': 0.0}}
            if typ:
                c, n = np.array(a[:3]), unit(a[3:])
                along = unit(np.cross(np.cross(n, [0, 1, 0]), n))
                along = along if along[1] >= 0 else -along
                fl = {lv: ellipse_field(part, lv, c, n, along, *typ) for lv in LEVELS}
                mkd2 = mark_from_fields(lambda lv, part=part: JM.part_mesh(part, lv), fl, top, k, 6)
                mkd2['typical_area'] = True
                mkd2['ellipse'] = {'c': r5(c), 'n': [round(float(x), 3) for x in n], 'along': [round(float(x), 3) for x in along],
                                   'a_mm': typ[0] * 1000, 'b_mm': typ[1] * 1000}
                mkd = mkd2
                rec.update({'typical_area': True, 'note': NOTE})
                patches[cid] = patch(region, part, c, n, along, *typ)
            R['marks'][cid] = mkd
            recs.append(rec)
            print(cid, mkd['mm2'], 'mm2')
        L['landmarks'] += recs
        if region == 'pelvis':
            write(L, f'models/{region}/landmarks.json', spaced=True)
        else:
            write_landmarks(L, f'models/{region}/landmarks.json')
        write(R, f'models/{region}/landmark_regions.json')
        if patches:
            p = f'models/{region}/typical_area_patches.json'
            TP = read(p) if os.path.exists(os.path.join(ROOT, p)) else {
                'version': 1, 'section': region, 'rings': RINGS, 'segs': SEGS,
                'about': "typical areas (landmarks.json typical_area true): per landmark and level a surface patch, v = x,y,z flat (m, manifest frame), the centre then RINGS rings of SEGS points (the last ring the outline); a = the area's half sizes along 'along' and across (m); drawn soft by js/regions.js, lifted along n; made by tools/leg_extras/build.py and tools/audit_gaps/build.py",
                'marks': {}}
            TP['marks'].update(patches)
            write(TP, p)
        man = read(f'models/{region}/manifest.json')
        if isinstance(man.get('landmarks'), dict) and 'count' in man['landmarks']:
            man['landmarks']['count'] = len(L['landmarks'])
            with open(os.path.join(ROOT, f'models/{region}/manifest.json'), 'w', encoding='utf-8') as f:
                json.dump(man, f, ensure_ascii=False, indent=1)
        # content
        F = read(f'content/{region}/facts.json')
        facts_for(region, F)
        write(F, f'content/{region}/facts.json')
        Cf = read(f'content/{region}/cards.json')
        Cf['cards'] = [c for c in Cf['cards'] if c['id'] not in mine]
        C = {c['id']: c for c in Cf['cards']}
        Q = read(f'content/{region}/questions.json')
        Q['questions'] = [q for q in Q['questions'] if q['item'] not in mine]
        for cid in sorted(mine):
            card = card_for(cid, F, C)
            Cf['cards'].append(card)
            I['entities'][cid] = {'pack': region, 'layer': 'bone', 'vi': card['names']['vi'], 'en': card['names']['en'], 'in3d': True,
                                  'part': card['part'], 'region': True}
            if cid in ('rib_1.neck', 'rib_1.tubercle'):
                Q['questions'].append({'item': cid, 'depth': 'core', 'id': f'reveal.identity:{cid}', 'kind': 'reveal', 'template': 'identity',
                                       'facts': card['facts'][:1]})
                Q['questions'].append({'item': cid, 'depth': 'core', 'id': f'point_it.identity:{cid}', 'kind': 'point_it',
                                       'template': 'identity', 'facts': []})
            e = A['names'].setdefault(cid, {})
            if cid in VI_ALT:
                e['vi'] = VI_ALT[cid]
            if cid in EN_ALT:
                e['en'] = EN_ALT[cid]
            if not e:
                del A['names'][cid]
        write(Cf, f'content/{region}/cards.json')
        write(Q, f'content/{region}/questions.json')
    A['names'].setdefault('vertebra_c7', {})['en'] = EN_ALT['vertebra_c7']
    write(I, 'content/index.json', spaced=True)
    with open(os.path.join(ROOT, 'content/alt_names.json'), 'w', encoding='utf-8') as fh:
        json.dump(A, fh, ensure_ascii=False)


if __name__ == '__main__':
    main()

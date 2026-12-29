"""Landmarks of the skull and the hyoid bone: painted by the shape of the bones, by what they turn to their neighbours, and by
what runs through them in the app's own model, within the limits the sources give (GA: Gray's Anatomy, 1918; VTT: the Vo
Truong Toan lecture, p. 16 to 28; WP: Wikipedia; RP: Radiopaedia; KH: Kenhub; EL: Elsevier's Complete Anatomy; SP: StatPearls).
How each one is found stands with its rule.

Openings          each was held against the nerve or vessel that runs through it in the model (VTT p. 16 to 22, WP).
Places that vary  the usual area, "position varies": parietal foramen (PMC4701704; Folia Morphologica FM.a2021.0106), mastoid
                  foramen (Surg Radiol Anat 2023, s00276-023-03089-9; WP), zygomaticofacial foramen (s00276-023-03257-x;
                  Folia Morphologica 100537).
Temporal bone     the three parts between their fissures (GA, WP); the groove for the sigmoid sinus (GA, PMC5111328).
Middle meningeal  from the foramen spinosum outward and forward; the front branch runs to the pterion, the hind one back over
  artery          the squamous part (GA, WP, PMC7661066, VTT p. 20 and 22).
Occipital bone    the jugular tubercle over the hypoglossal canal (WP, RP); the pharyngeal tubercle 1 cm in front of the
                  foramen magnum (GA, WP).
Frontal bone      the sinuses 3 cm up and 2.5 cm out from the root of the nose (WP, PMC3867860); the hollow for the lacrimal gland
                  at the outer end of the orbit's roof (WP, EL).
Maxilla, palatine the two alveolar canals (WP, s00276-025-03569-0); the lesser palatine foramina behind the greater one
  bone            (GA, PMC6611956); the nasal spine and the pyramidal process (KH, RP).
Lower jaw         processes, borders and lines (KH, SP NBK532292, WP), the field behind the last molar (PMC11367063); the head is
                  the whole knob, the neck the narrow place below it (GA, WP).
Teeth             one hollow of the lower first molar whose area had shrunk to a scrap."""
import os, re, sys
from functools import lru_cache
import numpy as np
import trimesh
from scipy.ndimage import label
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solid import B, P, VIEWS, Scene, Solid, along, calmed, unit  # noqa: E402

PAGE = 'skull'
MIRROR = np.array([-1.0, 1, 1])
STEPS = {'tooth_36': 0.0002, 'tooth_46': 0.0002, 'frontal_bone': 0.0008, 'parietal_bone_r': 0.0008, 'parietal_bone_l': 0.0008, 'occipital_bone': 0.0007}
SIDES = ('parietal_bone_r', 'parietal_bone_l')
CASE = ['frontal_bone', 'parietal_bone_r', 'parietal_bone_l', 'temporal_bone_r', 'temporal_bone_l', 'occipital_bone', 'sphenoid_bone', 'ethmoid_bone']    # the bones round the brain
EYES = np.array([(0, 1.64, 0), (0, 1.60, -0.035), (0, 1.615, 0.045), *((s * x, y, z) for s in (1, -1) for x, y, z in ((0.03, 1.60, -0.04), (0.035, 1.60, 0.005), (0.04, 1.59, 0.01), (0.03, 1.585, -0.05), (0.045, 1.586, -0.045), (0.02, 1.578, -0.045)))])    # places in the brain's room


def bone(name):
    return Solid.of(PAGE, name, STEPS.get(name, 0.0005))


@lru_cache(None)
def turned(name):
    """The mirror image of a bone: the left parietal bone is a mesh of its own, the rules ask it as if it were a right one."""
    m = B.meshes(PAGE, 'full')[name]; v, f = m['v'] * MIRROR, m['f'][:, ::-1]; return Solid({'v': v, 'f': f, 'mesh': trimesh.Trimesh(v, f, process=False)}, STEPS.get(name, 0.0005))


@lru_cache(None)
def marks():
    return P.Page(PAGE)


def now(at):
    """The points of a landmark that is right as it is."""
    page = marks(); return bone(page.by[at]['part']).painted(page.marks[at]['full'])


# ---------------------------------------------------------------- where two bones meet, and the inside
def faces(V, others, most=0.003, wide=0.0025):
    """The ground of a bone that lies against its neighbours, with a band of its border. Where another bone lies nearer, the
    ground is that one's."""
    q = np.vstack([b.p for b in others]); d, i = cKDTree(q).query(V.p); room = V.tree_of_places.query(q)[0][i]; rest = np.full(len(V.p), np.inf)
    for name in B.meshes(PAGE, 'full'):
        W = None if name.startswith('tooth') else turned(name) if any(o is turned(n) for o in (V, *others) for n in SIDES) and name in SIDES else bone(name)
        if W is not None and W is not V and not any(W is o for o in others):
            rest = np.minimum(rest, W.tree_of_places.query(V.p, distance_upper_bound=0.006)[0])
    looks = ((q[i] - V.p) * V.n).sum(1) > 0.3 * d; near = (room < most) & (looks | (d < 0.0006)) & (d < rest + 0.0003); core = V.tidy(near & (d < room + 0.0012), piece=4e-6)
    return V.grown(core, wide, over=True) & (d < rest + 0.001)


@lru_cache(None)
def case():
    return Scene([(b, B.meshes(PAGE, 'full')[b]['v'], B.meshes(PAGE, 'full')[b]['f']) for b in CASE])


@lru_cache(None)
def inside(name):
    """What a bone turns to the brain: the points that a place in the brain's room sees past all the bones round it."""
    V = bone(name); out = np.zeros(len(V.p), bool)
    for eye in EYES:
        d = eye - V.p; far = np.linalg.norm(d, axis=1); d /= far[:, None]; i = np.where(((d * V.n).sum(1) > 0.05) & ~out)[0]
        out[i[case().cast(V.p[i] + V.n[i] * 2e-5, d[i])[0] > far[i]]] = True
    return V.even(V.tidy(out, hole=5e-5, largest=name != T), 0.001)


# ---------------------------------------------------------------- temporal bone
T = 'temporal_bone_r'
NOTCH = -22.4       # mm (z): the parietal notch, where the squamous border turns into the mastoid border


@lru_cache(None)
def temporal():
    """The bone's three parts, divided along the fissures between them, and the lines that other landmarks are measured from."""
    V = bone(T); mm = lambda *q: along(np.array(q, float) / 1000, 0.0003)
    back = V.traced('outside', [(-22.4, 1603.3), (-22.3, 1601), (-20.5, 1594), (-17.5, 1586), (-14, 1580.5), (-11.6, 1577)])                      # (petrosquamous line over the mastoid)
    roof = V.traced('outside', [(-11.6, 1577), (-10.4, 1580), (-8.5, 1582), (-5, 1582.6), (-3.2, 1581.4), (-1.6, 1580.4), (-0.6, 1579.6), (0.6, 1577.5), (1, 1575.5)])    # (the ear canal's roof is the squama's)
    front = []
    for x in np.arange(-51.8, -32.5, 0.6):                              # (the first place in front of the tympanic plate that looks down)
        z = np.arange(-1.5, 7, 0.1); o = np.column_stack([np.full(len(z), x), np.full(len(z), 1571.5), z]) / 1000; t, f = V.cast(o, np.array([0, 1.0, 0])); on = np.where(np.isfinite(t) & (V.mesh.face_normals[f][:, 1] < -0.55))[0]
        front += [o[on[0]] + [0, t[on[0]], 0]] if len(on) else []
    front = calmed(np.array(front), 1)
    hind = V.onto(mm((-32.6, 1570.2, 0), (-32.4, 1569.2, -1), (-33.5, 1568.9, -2.1), (-35.5, 1568.5, -1.8), (-38, 1567.5, -1.2), (-39.4, 1566.2, -1.8), (-39.2, 1565.2, -1.8), (-39.6, 1564.7, -1.8), (-41.5, 1564.6, -1.8), (-43.6, 1564.5, -2.1), (-44.2, 1565.4, -3), (-44.4, 1566, -4.2),
                     (-45.8, 1566.8, -5.9), (-47.5, 1567, -8), (-48.6, 1566.8, -10), (-51, 1566.5, -10.8), (-54, 1566.6, -10.8), (-56.2, 1567.2, -10.9)))    # (behind the sheath of the styloid process, then the tympanomastoid fissure)
    rear = V.traced('outside', [(-10.9, 1566), (-11.3, 1571), (-11.6, 1577)]); corner = V.traced('below', [(-33, 0.3), (-34.2, 4)])
    inner = V.traced('above', [(-34.6, 4.4), (-43, 1.5), (-50, -4), (-57, -11), (-66, -21), (-69.3, -22.6)])                          # (petrosquamous fissure)
    out = V.shared([V.joined(back[::-1], inner[::-1], corner[::-1]), V.joined(roof, front, hind, rear)],
                   {'squamous': [(-65, 1605, 5), (-45, 1600, 20)], 'petrous': [(-60, 1580, -25), (-28, 1582, -10)], 'tympanic': [(-52, 1570, -1)]})
    out['ridge'] = V.ridge(V.onto(mm((-13, 1583.2, 3), (-17, 1584.5, -1.5), (-22, 1586.5, -5), (-27, 1588.5, -8), (-31, 1590.5, -11), (-35, 1592.5, -14.5), (-40, 1593.2, -18.5), (-45, 1594, -21), (-49.5, 1595, -23), (-55, 1595, -28.5), (-57, 1595.5, -35), (-60, 1594, -40))), side=0.006, reach=0.004, step=0.002, rounds=4)
    return out


def temporal_part(which):
    return temporal()[which], 0.001


def fossa(which):
    """The inner face in front of (middle fossa) or behind (posterior fossa) the upper border of the petrous part."""
    V = bone(T); left = V.side(temporal()['ridge']) > 0; on = V.tidy(inside(T) & (left if which == 'middle' else ~left), hole=1e-4)
    under = V.n[:, 1] < -0.3; i = np.where(under)[0]; under[i] = np.isinf(V.cast(V.p[i] + V.n[i] * 1e-5, np.array([0, -1.0, 0]))[0]); return V.tidy(on & ~under, largest=True), 0.0015


def petrous_face(which):
    """The two faces of the petrous part that look into the cranial cavity, on both sides of its upper border: the anterior one
    as far as the fissure to the squamous part, the posterior one as far as the groove for the sigmoid sinus, where the inner
    face of the mastoid part begins (GA, KH, RP; VTT p. 22, figure 2.8)."""
    V = bone(T); on = fossa('middle' if which == 'anterior' else 'posterior')[0] & temporal()['petrous']
    if which == 'posterior':
        x, y, z = V.p.T; line = groove_line(T, SIGMOID, 0.007, 0.006); k = np.argsort(line[:, 1]); on &= z > np.interp(y, line[k, 1], line[k, 2]) + 0.0045
    return V.tidy(on, largest=True, hole=3e-5), 0.0015


NOTCH_LINE = np.array([(-57.8, 1569.7, -31.5), (-57, 1569, -29), (-53.8, 1567, -22.5), (-50.8, 1566, -17.5), (-48.6, 1565, -13.5)]) / 1000


def mastoid_process():
    """From the level of the ear canal's upper rim down: the outer face, and the outer wall of the mastoid notch."""
    V = bone(T); outer = V.p[:, 0] < np.interp(V.p[:, 2], NOTCH_LINE[:, 2], NOTCH_LINE[:, 0])
    out = V.framed('outside', [(-11.2, 1579), (-11, 1570), (-11.2, 1566.5), (-14.5, 1560), (-17, 1556), (-24, 1556), (-31, 1569), (-37.5, 1572), (-39, 1575), (-36.5, 1578.5), (-31, 1580.7), (-24, 1581.6), (-16, 1581.4)], None)
    low = V.framed('below', [(-48, -12.5), (-75, -11.5), (-75, -33), (-48, -33)], None) & (V.p[:, 1] < 1.576); return V.tidy((out | low) & outer & temporal()['petrous'], piece=1e-5, hole=1e-5), 0.0025


def mastoid_notch():
    V = bone(T); return V.strip(V.onto(along(NOTCH_LINE, 0.001)), 0.0022), 0.001


def zygomatic_process(which='process'):
    """From the root over the ear canal forward; the free bar all round. The zygomatic arch is the free bar alone, with the
    temporal process of the cheekbone."""
    V = bone(T); root = V.framed('outside', [(-8, 1590), (0, 1588.2), (8, 1585.3), (14, 1582.6), (20, 1581), (20, 1573), (14, 1576.5), (9.5, 1580), (6, 1579.7), (0, 1580.5), (-3, 1583), (-7, 1585.5), (-9, 1588)], 0.1)
    bar = (V.p[:, 2] > 0.018) & (V.p[:, 0] < -0.056) & (V.p[:, 1] < 1.5815); return V.tidy(bar if which == 'arch' else root | bar, piece=1e-5, hole=1e-5), 0.0015


def temporal_fossa_t():
    V = bone(T); return V.framed('outside', [(-26, 1600), (-5, 1588.5), (8, 1585.6), (14, 1582.9), (20, 1581.2), (45, 1581.2), (45, 1640), (-40, 1640), (-40, 1600)], 0) & temporal()['squamous'], 0.0015


def styloid():
    """The long spike, up to where it leaves the bone."""
    V = bone(T); tip, base = np.array([-38.8, 1549, 1]) / 1000, np.array([-41, 1566, -4.2]) / 1000; u = unit(base - tip); k = (V.p - tip) @ u; off = np.linalg.norm(V.p - tip - k[:, None] * u, axis=1)
    return temporal()['petrous'] & (k < np.linalg.norm(base - tip)) & (off < 0.006), 0.0008


def ellipse(middle, long, wide, way=(1, 0)):
    """An oval on a view (mm): its half sizes along a way and across it."""
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)[:, None]; u = unit(np.array(way, float)); return np.array(middle) + long * np.cos(a) * u + wide * np.sin(a) * np.array([-u[1], u[0]])


def pit(name, view, middle, r):
    """A round opening of this radius (mm) seen on a view."""
    return bone(name).framed(view, ellipse(middle, r, r), None), 0.0006


def through(name, view, at, wide):
    """The rim of an opening that a view looks straight through: the points that lie, on that view, no further than wide (mm)
    from what is seen of it. at: a place in it."""
    V = bone(name); d, axes = VIEWS[view]; d, axes = np.array(d, float), list(axes); r = np.arange(-15, 15, 0.2); a, b = np.meshgrid(at[0] + r, at[1] + r); q = np.zeros((a.size, 3)); q[:, axes] = np.column_stack([a.ravel(), b.ravel()]) / 1000
    free = np.abs(d) > 0.5; q[:, free] = (V.v.mean(0) + 0.3 * d)[free]; clear = label(np.isinf(V.cast(q, -d)[0]).reshape(a.shape))[0]; on = clear.ravel() == clear[len(r) // 2, len(r) // 2]
    return cKDTree(q[on][:, axes]).query(V.p[:, axes])[0] < wide / 1000


def bore(name, line, r, turn=0.25):
    """The walls of a canal: the points no further than r (mm) from its middle line that face it, and its rims."""
    V = bone(name); q = along(np.array(line, float) / 1000, 0.0003); d, i = cKDTree(q).query(V.p); u = unit(np.gradient(q, axis=0))[i]; w = q[i] - V.p; ends = (i > 0) & (i < len(q) - 1) | (np.abs((w * u).sum(1)) < 0.0004)
    return V.grown((d < r / 1000) & ((w * V.n).sum(1) > turn * d) & ends, 0.0007, over=True)


def temporal_seam(which):
    """The bone's border against each neighbour. The parietal one is squamous in front of the parietal notch, parietomastoid
    behind it; the sphenoid one is a suture as far as the spine of the sphenoid (from there on a fissure); the occipital one is
    divided by the jugular foramen."""
    V = bone(T); x, _, z = V.p.T * 1000
    if which in ('squamous', 'parietomastoid'):
        on = faces(V, [bone('parietal_bone_r')]) & ((z > NOTCH) == (which == 'squamous'))
    elif which == 'sphenosquamous':
        on = faces(V, [bone('sphenoid_bone')]) & (x < SPINE)
    elif which == 'temporozygomatic':
        on = faces(V, [bone('zygomatic_bone_r')])
    else:
        on = faces(V, [bone('occipital_bone')]) & ((x > -31) == (which == 'petro_occipital'))
    return V.tidy(on, piece=1e-5, hole=1e-5), 0.001


@lru_cache(None)
def groove_line(name, line, side, size):
    return bone(name).trough(np.array(line) / 1000, side, size)


def groove(name, line, wide, side, size=0.007):
    """A groove's floor and walls: a band along its deepest course."""
    V = bone(name); return V.grown(V.near(V.onto(along(groove_line(name, line, side, size), 0.0003)), 0.0008) & inside(name), wide - 0.0008), 0.0015


SIGMOID = ((-59.5, 1593.4, -39.2), (-55.7, 1582.9, -36.5), (-49.9, 1572.1, -31.4), (-45.6, 1567.7, -21.8))
SPINE = -31         # mm (x)


# ---------------------------------------------------------------- occipital bone
O = 'occipital_bone'
TRANSVERSE = [(-4, 1586.5, -79.5), (-20, 1587.5, -79.5), (-34, 1590, -74.5), (-43.5, 1591.1, -66.9), (-52.8, 1592.8, -59)]
CREST = np.array([(0, 1578, -74.2), (0, 1576.8, -73.3), (0, 1571.8, -69.9), (0, 1567.2, -65.8), (0, 1563.7, -60.9), (0, 1560.9, -55), (0, 1560.4, -51.6)]) / 1000
CROSS = np.array([0, 1.582, -0.077])
BASE_ENDS = [(-16, -2), (-12.6, -5), (-10.4, -9), (-9, -13)]       # mm (x, z): the line between the basilar and the right lateral part


def both(V, mask):
    """A set of points of a bone in the middle, with its mirror image."""
    return mask | mask[V.tree.query(V.tree.data * np.tile(MIRROR, 2))[1]]


@lru_cache(None)
def sulcus():
    """The groove for the right transverse sinus: its course, and its floor and walls."""
    V = bone(O); line = V.trough(np.array(TRANSVERSE) / 1000, 0.008); return line, V.grown(V.near(V.onto(along(line, 0.0003)), 0.0008) & inside(O), 0.0037)


def transverse_groove():
    V = bone(O); line, band = sulcus(); return both(V, band & (V.p[:, 0] < 0)), 0.0015


@lru_cache(None)
def under():
    """The inner face below the grooves for the transverse sinuses."""
    V = bone(O); line, _ = sulcus(); q = np.vstack([line * MIRROR, line[::-1]]) if line[0, 0] > line[-1, 0] else np.vstack([(line * MIRROR)[::-1], line])
    x, y, z = V.p.T; k = np.argsort(np.arctan2(q[:, 0], -q[:, 2])); a = np.arctan2(x, -z); height = np.interp(a, np.arctan2(q[:, 0], -q[:, 2])[k], q[k, 1]); return V.tidy(inside(O) & (y < height), hole=1e-4, largest=True)


def cerebellar_fossa():
    V = bone(O); x, _, z = V.p.T * 1000; floor = V.framed('above', [(-3, -52), (-12, -47.5), (-17.5, -39), (-21, -34.5), (-30, -32.5), (-37, -32.5), (-40.5, -38), (-43, -46), (-52, -51), (-60, -57), (-60, -90), (-3, -90)], None, seen=False)
    return both(V, V.tidy(under() & floor & ~sulcus()[1] & ~V.near(CREST, 0.004), largest=True)), 0.002


def occipital_part(which):
    """The parts that the bone grows together from: the squamous part, all behind the line at the sides of the foramen magnum;
    the basilar part in front of the foramen, as far as in front of the condyles; the two lateral parts between them, with the
    condyles, the hypoglossal canals and the jugular tubercles (GA, WP, KH, VTT p. 17)."""
    V = bone(O); squama = V.p[:, 2] < -0.037; q = np.array(BASE_ENDS); base = V.framed('above', [*q, *(q[::-1] * (-1, 1)), (16, 40), (-16, 40)], None, seen=False)
    return {'squamous': squama, 'basilar': base & ~squama, 'lateral': ~base & ~squama}[which], 0.001


def clivus_o():
    """The upper face of the basilar part, from the sphenoid down to the foramen magnum."""
    V = bone(O); return V.tidy(V.framed('above', [(-13, 14), (-12.6, 0), (-11.5, -9), (-8, -12), (8, -12), (11.5, -9), (12.6, 0), (13, 14)], 0.12) & inside(O), hole=3e-5, largest=True), 0.0015


def jugular_tubercle():
    """The swelling over the hypoglossal canal, on both sides."""
    V = bone(O); a = np.linspace(0, 2 * np.pi, 36, endpoint=False); u, w = np.array([-0.62, -0.78]), np.array([0.78, -0.62]); q = np.array([-18.6, -13.4]) + 6.5 * np.cos(a)[:, None] * u + 3.8 * np.sin(a)[:, None] * w
    return both(V, V.framed('above', q, None)), 0.0015


def vault_o():
    """The outer face above the external occipital protuberance and, at the side, the asterion."""
    V = bone(O); x, y, z = V.p.T * 1000; return V.tidy(V.framed('behind', [(-70, 1700), (70, 1700), (60, 1590), (0, 1588), (-60, 1590)], -0.2) & ~V.near(V.p[inside(O)], 0.0005), hole=3e-5, largest=True), 0.0015


def occipital_seam(which):
    V = bone(O); x = V.p[:, 0]
    if which == 'lambdoid':
        on = faces(V, [bone('parietal_bone_r'), bone('parietal_bone_l')])
    elif which == 'spheno_occipital':
        on = V.tidy(faces(V, [bone('sphenoid_bone')], most=0.006), hole=3e-4)
    else:
        on = faces(V, [bone('temporal_bone_r'), bone('temporal_bone_l')]) & ((np.abs(x) < 0.031) == (which == 'petro_occipital'))
    return V.tidy(on, piece=1e-5, hole=1e-5), 0.001


# ---------------------------------------------------------------- parietal bones
CORNERS = {'frontal': (-2, 1697, 22), 'occipital': (-2.9, 1654.5, -94)}     # mm: the upper angles
VAULT = np.array([0, 1.625, -0.01])         # the middle of the vault, for places along the midline: their direction from here (0 forward, 90 up)
MIDLINE = [(24, 2.0), (60, 2.5), (110, 3.5), (155, 5.0), (200, 5.0)]        # degrees, mm: where the groove along the midline begins, and half its width
def parietal(name):
    """A parietal bone and its fellow, both as seen from the first one's side."""
    return (bone(name), bone('parietal_bone_l')) if name.endswith('_r') else (turned(name), turned('parietal_bone_r'))


def outer(V):
    """What a bone of the vault turns outward."""
    c = np.array([0, 1.63, -0.02]); on = ((V.p - c) * V.n).sum(1) > 0.02; i = np.where(on)[0]; on[i] = V.cast(V.p[i] + V.n[i] * 1e-4, V.n[i])[0] > 0.05; return V.tidy(on, piece=3e-5, hole=3e-5)


def parietal_seam(which, name):
    V, fellow = parietal(name); z = V.p[:, 2] * 1000; by = {'coronal': 'frontal_bone', 'lambdoid': O, 'sphenoparietal': 'sphenoid_bone'}
    on = faces(V, [fellow if which == 'sagittal' else bone(by.get(which, T))])
    if which in ('squamous', 'parietomastoid'):
        on &= (z > NOTCH) == (which == 'squamous')
    return V.tidy(on, piece=1e-5, hole=1e-5), 0.001


def temporal_fossa_p(name):
    """The outer face below the superior temporal line."""
    V, _ = parietal(name); q = np.array(marks().by[f'parietal_bone.superior_temporal_line@{name}']['curve']['full'][0]).reshape(-1, 3) * 1000; q = q if q[0, 2] > q[-1, 2] else q[::-1]
    return V.framed('outside', [(60, q[0, 1]), *q[:, [2, 1]], (q[-1, 2] - 3, 1560), (60, 1560)], None, seen=False) & outer(V), 0.0015


def tuber(name):
    """The most convex place of the outer face, as far as it lies above the superior temporal line: VTT p. 21, figure 2.6, draws
    it above both temporal lines; Elsevier 18739 and Kenhub (parietal bone) say the middle of the outer face, where the bone
    bulges most. (It lay under both lines, near the squamous border.)"""
    V, _ = parietal(name); return V.near(V.traced('outside', [(-31.7, 1668.5), (-31.3, 1668.5)]), 0.009) & outer(V), 0.0015


def corner(which, name):
    """The upper angles of the bone, on both of its faces, as far as the two lower ones reach: where the borders meet, at the
    bregma and at the lambda (KH, EL, WP)."""
    V, _ = parietal(name); at = np.array(CORNERS[which]) / 1000; d = V.p - at; return V.tidy((np.linalg.norm(np.cross(d, unit(at - VAULT)), axis=1) < 0.008) & (np.linalg.norm(d, axis=1) < 0.014), largest=True), 0.001


def across(V):
    """The direction of a bone's points from the middle of the vault, along the midline (0 forward, 90 up), and which of them face it."""
    d = V.p - VAULT; return np.degrees(np.arctan2(d[:, 1], d[:, 2])) % 360, (V.n[:, 1:] * d[:, 1:]).sum(1) < -0.6 * np.linalg.norm(d[:, 1:], axis=1)


@lru_cache(None)
def midline():
    """Where the sagittal suture runs on the inner face, without its teeth: how far beside the middle (m) at each direction; in
    front of it and behind it back to the middle."""
    R, L = (bone(n) for n in SIDES); way, into = across(R); on = into & (np.abs(R.p[:, 0]) < 0.012) & (cKDTree(L.p).query(R.p, distance_upper_bound=0.0012)[0] < 0.0012); t, x = way[on], R.p[on, 0]
    at = np.arange(t.min(), t.max(), 1.0); w = np.exp(-((at[:, None] - t) / 5) ** 2 / 2); return np.array([at[0] - 25, *at, at[-1] + 15]), np.array([0, *(w @ x / w.sum(1)), 0])


def midline_groove(name):
    """The groove for the superior sagittal sinus, a band along the midline on the inner face of the vault: from where its two
    margins part above the frontal crest, along the sagittal borders of both parietal bones, half on each, to the internal
    occipital protuberance (KH, EL, VTT p. 20). On the model it is plain on the frontal bone and on the hind half of the
    parietal bones, flat near the vertex; it widens backward as the sinus does (WP), from 4 to 10 mm."""
    V = parietal(name)[0] if name in SIDES else bone(name); way, into = across(V); middle = np.interp(way, *midline()) * (-1 if name == SIDES[1] else 1); wide = np.interp(way, *np.transpose(MIDLINE)) / 1000
    on = into & (way > MIDLINE[0][0]) & (way < 270) & (np.abs(V.p[:, 0] - middle) < wide) & (V.p[:, 1] > CROSS[1] + 0.004); return V.tidy(on, piece=4e-6, hole=1e-5), 0.001


def corner_groove(which, name):
    """The groove that crosses the inner side of the mastoid angle, from the one for the transverse sinus on the occipital bone
    to the one for the sigmoid sinus on the temporal bone: the first half belongs to that one, the second to this."""
    V, _ = parietal(name); a, b = sulcus()[0][-1], groove_line(T, SIGMOID, 0.007, 0.006)[0]; line = V.onto(along(np.array([a, b]), 0.0003)); d = cKDTree(line).query(V.p)[1] < len(line) / 2
    inner = ((V.p - np.array([0, 1.63, -0.02])) * V.n).sum(1) < 0; on = V.grown(V.near(line, 0.0008) & inner, 0.0037); return on & (d == (which == 'transverse')), 0.001


# ---------------------------------------------------------------- frontal bone
F = 'frontal_bone'
ORBIT = [(-12.7, 79), (-20, 80.5), (-27, 80), (-34, 77.5), (-41, 73), (-46, 67), (-47.5, 61.5), (-46, 55.5), (-40, 49.5), (-32, 42.5), (-22, 38), (-12.7, 38)]    # mm (x, z): the roof of the right orbit from below, inside its rim
FLOOR = 1.624       # m (y): the floor of the anterior fossa turns into the forehead's inner face below this height
NASAL_TOP = [(0, 1609.5), (6, 1609), (10, 1607.8), (13.6, 1606.5)]      # mm (x, y): from the inner end of one orbit's upper rim to that of the other


@lru_cache(None)
def orbit_roof():
    V = bone(F); return V.framed('below', ORBIT, 0.05)


@lru_cache(None)
def frontal():
    """The bone's three parts (VTT p. 16; TA). The orbital part: the two plates between the orbits and the brain, on both faces,
    with the walls of the notch for the ethmoid bone. The nasal part: what reaches down between the inner ends of the orbits'
    upper rims, with the rough ground for the nasal bones and the maxillae and with the nasal spine (GA, KH). The squamous part:
    all the rest, the forehead inside and out."""
    V = bone(F); x, y, z = np.abs(V.p[:, 0]) * 1000, V.p[:, 1] * 1000, V.p[:, 2] * 1000; roof = both(V, orbit_roof()); over = V.opposite(roof, 0.02) & inside(F) & (y < FLOOR * 1000)
    nasal = V.tidy((x < 13.6) & (y < np.interp(x, *np.transpose(NASAL_TOP))) & (z > np.interp(x, [4, 6], [73.5, 69.5])) & ~roof, piece=2e-5, hole=1e-4)
    notch = (x < 14) & (z < 73.5) & (y < 1612); orbital = V.tidy((roof | over | notch) & ~nasal, piece=2e-5, hole=2e-4); return dict(orbital=orbital, nasal=nasal & ~orbital, squamous=~orbital & ~nasal)


def frontal_part(which):
    return frontal()[which], 0.002 if which == 'orbital' else 0.0015


def anterior_fossa_f():
    V = bone(F); return V.tidy(inside(F) & (V.p[:, 1] < FLOOR), hole=1e-4, largest=True), 0.002


def arch():
    """The low swelling over the inner half of the orbit's upper rim, from beside the glabella outward and up."""
    V = bone(F); return both(V, V.framed('front', [(-6, 1611), (-12, 1611.5), (-20, 1615.5), (-28, 1619.5), (-34, 1621.8), (-34.5, 1624.5), (-28, 1626), (-20, 1623), (-12, 1619.5), (-6, 1618)], 0)), 0.002


def frontal_sinus():
    """The usual ground of the two sinuses on the outer face: from the root of the nose 3 cm up and 2.5 cm out."""
    V = bone(F); return both(V, V.framed('front', [(-0.5, 1604), (-8, 1603), (-14, 1608), (-20, 1613.5), (-25, 1618), (-24, 1624), (-18, 1629), (-11, 1633), (-5, 1632), (-0.5, 1628)], 0.3) & outer(V)), 0.002


BROW = [(-47, 1605.2, 65), (-43.9, 1608.2, 69.9), (-41.3, 1610, 72.2), (-38.6, 1611.4, 74.2), (-35.7, 1612.4, 75.9), (-32.8, 1613, 77.2), (-29.8, 1613.4, 78), (-26.9, 1614.5, 78.3), (-24.3, 1613, 79.4), (-21.5, 1612.2, 79.8), (-18.9, 1611.2, 79.8), (-16.6, 1610.2, 79.2),
        (-14.3, 1608, 77.8), (-12.9, 1605, 75.4), (-12.3, 1602.4, 73.4)]        # mm: the edge of the right orbit on the frontal bone


def zygomatic_process_f():
    """The outer end of the orbit's upper rim, all round."""
    V = bone(F); x, y, z = V.p.T * 1000; return both(V, (x < -42.5) & (z > 50) & (y < 1609 + (-42.5 - x) * 0.9)), 0.0015


def temporal_fossa_f():
    """Behind the temporal line."""
    V = bone(F); return both(V, V.tidy(V.framed('outside', [(31, 1662), (38, 1656), (47, 1645), (55, 1632), (60, 1620), (58.5, 1611), (54, 1600), (20, 1600), (20, 1662)], 0.05) & outer(V), hole=3e-5, largest=True)), 0.0015


def vault_f():
    """The outer face down to the root of the nose and the upper rims of the orbits."""
    V = bone(F); rim = V.p[both(V, orbit_roof())]; low = V.near(rim, 0.0012) & (V.n[:, 1] < -0.2) | V.framed('below', [(-60, 58), (60, 58), (60, 30), (-60, 30)], 0.5) & (V.p[:, 1] < 1.625)
    return V.tidy((outer(V) | temporal_fossa_f()[0]) & ~both(V, orbit_roof()) & ~low & (V.p[:, 1] > 1.6035), hole=2e-4, largest=True), 0.002


def frontal_seam(which):
    V = bone(F); by = {'coronal': ['parietal_bone_r', 'parietal_bone_l'], 'sphenofrontal': ['sphenoid_bone'], 'frontonasal': ['nasal_bone_r', 'nasal_bone_l'], 'frontomaxillary': ['maxilla_r', 'maxilla_l'],
                       'frontozygomatic': ['zygomatic_bone_r', 'zygomatic_bone_l'], 'frontoethmoidal': ['ethmoid_bone'], 'frontolacrimal': ['lacrimal_bone_r', 'lacrimal_bone_l']}[which]
    return V.tidy(faces(V, [bone(b) for b in by]), piece=4e-6, hole=1e-5), 0.001


# ---------------------------------------------------------------- sphenoid bone
S = 'sphenoid_bone'
WEDGE = [(-19.2, 1575.8, 21), (-19.6, 1573, 23.4), (-20.4, 1569.5, 25.2), (-21, 1566, 27), (-21, 1562, 28), (-20.5, 1559, 29), (-21, 1556, 28.5)]      # mm: places between the plates of the right pterygoid process
LIMBUS = 29.6       # mm (z): the edge in front of the chiasmatic groove, the hind border of the flat top (jugum)
CREST_Z = 8.6       # mm (z): the top edge of the dorsum sellae


@lru_cache(None)
def sphenoid():
    """The bone's parts, for the right half: the pterygoid process with its canal, the lesser wing round the optic canal (above
    the superior orbital fissure), the greater wing beside the body, the body."""
    V = bone(S); x, y, z = V.p.T * 1000; x = -np.abs(x)
    process = (x > np.where(y > 1575, -25.5, -31)) & (x < -8.5) & (z > 16.8) & (y < 1581.5 + (z - 11) * 0.28)
    lesser = (x < -10) & (x > -44.8) & (z < np.where(x < -25.5, 39.4, 60)) & (y > np.interp(-x, [10, 17, 25.5, 35, 43.5, 46], [1597, 1598.5, 1604.3, 1610, 1614.8, 1617])) & (z > 19)
    greater = (x < -14.5 - (z - 10) * 0.15) & ~process & ~lesser
    return {name: V.even(m, 0.0008) for name, m in dict(process=process, lesser=lesser, greater=greater, body=~(process | lesser | greater)).items()}


def sphenoid_part(which):
    return sphenoid()[{'greater_wing': 'greater', 'lesser_wing': 'lesser', 'pterygoid_process': 'process', 'body': 'body'}[which]], 0.001


def plate(which):
    """The two plates of the pterygoid process, on each side of the fossa between them, below the canal."""
    V = bone(S); x, y, z = V.p.T * 1000; return sphenoid()['process'] & (y < 1576.5 + (z - 17) * 0.21) & ((np.abs(x) > 17) == (which == 'lateral')), 0.001


def pterygoid_fossa():
    """The wedge between the two plates, open backwards: what places inside it see of the plates and of the wall in front, down
    to the plates' lower ends (GA; WP; VTT p. 20). The medial plate's hind border bounds it, the lateral one's too."""
    V = bone(S); y = V.p[:, 1] * 1000; on = np.zeros(len(V.p), bool)
    for eye in WEDGE:
        on |= V.seen(np.array(eye) / 1000) & (np.abs(y - eye[1]) < 6)
    return both(V, V.tidy(on & sphenoid()['process'] & (V.p[:, 0] < 0) & (y > 1554.5) & (y < 1577.2) & ~scaphoid(), hole=3e-5, largest=True)), 0.0008


@lru_cache(None)
def scaphoid():
    """The oval field where the hind border of the medial plate broadens at its upper end, above and inside the pterygoid fossa,
    below the hind opening of the pterygoid canal (GA; WP; VTT p. 20). On the model it is flat."""
    V = bone(S); return V.tidy(V.framed('behind', ellipse((-15.7, 1574.0), 3.6, 1.6, (-0.3, 1)), 0.25) & sphenoid()['process'], largest=True)


def scaphoid_fossa():
    return both(bone(S), scaphoid()), 0.0006


def sphenoidal_crest():
    """The upright ridge in the middle of the body's front, from its upper edge down to the beak under it (GA; EL; VTT p. 18, 19)."""
    return bone(S).traced('front', [(0, 1603.6), (0, 1588.4)]), None


def sphenoidal_rostrum():
    """The three-sided spine in the middle of the body's underside, from the lower end of the crest backwards, that sits between the
    wings of the vomer (GA; Radiopaedia): broad in front, running out behind. The field where the vomer lies goes round it."""
    V = bone(S); return V.tidy(V.framed('below', [(-3.3, 37.2), (3.3, 37.2), (0.7, 21.5), (-0.7, 21.5)], 0.25) & (V.p[:, 1] < 1.5882), largest=True), 0.0008


def jugum():
    V = bone(S); return inside(S) & sphenoid()['body'] & (V.p[:, 2] * 1000 > LIMBUS)


def fossa_s(which):
    """The anterior fossa ends at the hind edges of the lesser wings and the edge in front of the chiasmatic groove, the middle
    one at the top edge of the dorsum sellae."""
    V = bone(S); front = inside(S) & (sphenoid()['lesser'] & (V.n[:, 1] > 0.05) | jugum())
    on = front if which == 'anterior' else inside(S) & ~front & ~sphenoid()['lesser'] & ~behind_dorsum(); return V.tidy(on, piece=2e-5, hole=3e-5), 0.001


def behind_dorsum():
    V = bone(S); x, y, z = V.p.T * 1000; return sphenoid()['body'] & (z < CREST_Z) & (y > 1583.5) & (V.n[:, 2] < 0.1) & (np.abs(x) < 10.5)


def saddle(which):
    """The Turkish saddle and its pieces, from the chiasmatic groove back to the dorsum."""
    V = bone(S); x, y, z = V.p.T * 1000; x = np.abs(x); top = sphenoid()['body'] & inside(S)
    on = {'sella_turcica': top & (x < 8.5) & (z < 23.8) & (z > CREST_Z - 1.6) & (y > 1592.2), 'dorsum_sellae': sphenoid()['body'] & (x < 9.5) & (z < 13.5) & (y > 1595.5), 'tuberculum_sellae': top & (x < 7) & (np.abs(z - 22.6) < 1.5) & (y > 1599),
          'chiasmatic_sulcus': top & (x < 10.5) & (z > 24) & (z < LIMBUS - 0.2)}[which]
    return V.tidy(on, piece=3e-6, hole=1e-5, largest=True), 0.0008


def carotid_sulcus():
    """The winding groove beside the body, over the root of the greater wing, from the foramen lacerum to inside the anterior
    clinoid process."""
    V = bone(S); line = V.onto(along(np.array([(-11.5, 1583.5, 8.5), (-12.6, 1587, 12), (-12.2, 1590.5, 16.5), (-11.3, 1594, 20.5), (-10.6, 1598.5, 23.2)]) / 1000, 0.0003)); return both(V, V.grown(V.near(line, 0.0008) & (V.p[:, 0] < 0), 0.002)) & ~sphenoid()['lesser'], 0.001


CREST_LINE = [(-48.5, 33.8), (-43, 36), (-38.5, 40), (-36.3, 44.5), (-35.6, 49.5)]          # mm (x, z): the infratemporal crest of the right greater wing from below


def outer_wing(which):
    """The outer faces of the greater wing: beside and above the infratemporal crest it looks outward (temporal fossa), behind
    and inside it down; the infratemporal fossa has the outer face of the lateral plate as its inner wall."""
    V = bone(S); x, y, z = V.p.T * 1000; wing = sphenoid()['greater'] & ~inside(S) & (x < 0)
    low = V.framed('below', [*CREST_LINE, (-30, 45), (-24, 39.5), (-20, 36), (-17, 30), (-16, 15), (-16.5, 10), (-22, 7.6), (-30, 6.6), (-36, 6.8), (-39, 14), (-41.3, 25), (-46, 30)], 0.05, seen=False) & (y < 1597) & ~((x < -38) & (z < 28) & (y > 1580.4))
    if which == 'temporal':
        orbital = V.framed('front', [(-43.4, 1618), (-44, 1605), (-41.2, 1597), (-39.2, 1590), (-36.5, 1585), (-33, 1584), (-20, 1584), (-14, 1592), (-14, 1620)], 0)
        return both(V, V.tidy(wing & ~low & ~orbital & (z > 30) & (V.n[:, 0] < 0.2), piece=3e-5, hole=3e-5)), 0.0015
    root = sphenoid()['process'] & (V.n[:, 0] < -0.1) & (x < -17) & (z < 36); return both(V, V.tidy(wing & low | root, piece=3e-5, hole=3e-5)), 0.0015


MENINGEAL = {S: [('above', [(-29.5, 9.5), (-32, 11), (-35.4, 12)]), ('inside', [(31.2, 1602), (32, 1606), (32.6, 1611), (33.2, 1617)])],
             'temporal_bone_r': [('above', [(-34.8, 12), (-41, 12.8), (-47, 12.5), (-50.5, 15)]), ('inside', [(16, 1588.5), (20, 1591.5), (25, 1596), (31.6, 1602)]), ('above', [(-47, 12.5), (-51, 8), (-54.6, 3), (-56.4, -1.9), (-57.6, -6), (-58.8, -10), (-60.7, -14), (-63.1, -18), (-64.8, -21.6)])],
             'parietal': [('inside', [(32, 1616), (30, 1621), (27, 1628), (24, 1638), (20.5, 1650), (16, 1662), (11, 1674), (6, 1686)]), ('inside', [(-22, 1599), (-24.5, 1605), (-29, 1613), (-36, 1625), (-44, 1637), (-50, 1649)])]}    # mm


def meningeal(name):
    """The grooves for the middle meningeal artery: from the foramen spinosum outward over the floor of the middle fossa; the
    front branch over the outer end of the greater wing to the lower front corner of the parietal bone and up behind the
    coronal suture; the back branch over the squamous part back to the parietal bone's lower border and on."""
    V, name = (parietal(name)[0], 'parietal') if name.startswith('parietal') else (bone(name), name); lines = [V.traced(view, line, eye=-0.046 if name == S and view == 'inside' else None) for view, line in MENINGEAL[name]]
    if name == T:
        lines[0] = V.joined(lines[0], lines.pop(1))
    return (lines + [q * MIRROR for q in lines] if name == S else lines), None


CHOANA = {S: ('behind', [(-13.2, 1553.5), (-12.2, 1557), (-12, 1561), (-13, 1567.5), (-11.8, 1573), (-10.5, 1577)])}      # mm


def choana(name):
    """The rim of the two rear openings of the nose: the hind borders of the medial plates."""
    V = bone(name); view, line = CHOANA[name]; return both(V, V.near(V.traced(view, line), 0.003) & (V.p[:, 0] < 0)), 0.001


def sinus_openings():
    """The two holes the model's sphenoid has where its sinuses open: the free edges of its mesh."""
    V = bone(S); at = np.unique(np.round(V.v, 7), axis=0, return_inverse=True)[1].ravel()[V.f]; e = np.sort(np.vstack([at[:, [0, 1]], at[:, [1, 2]], at[:, [2, 0]]]), 1); pair, first, n = np.unique(e, axis=0, return_index=True, return_counts=True)
    i = first[n == 1]; f, k = i % len(V.f), i // len(V.f); q = np.vstack([along(V.v[V.f[a, [b, (b + 1) % 3]]], 0.0003) for a, b in zip(f, k)]); q = q[(q[:, 2] > 0.030) & (np.abs(q[:, 0]) < 0.006)]; return V.grown(V.near(q, 0.0005), 0.0015, over=True), 0.0007


def sphenoidal_sinus():
    """The usual ground of the two sinuses on the outside of the body: its front, sides and underside as far back as under the
    saddle."""
    V = bone(S); x, y, z = V.p.T * 1000; return V.tidy(both(V, sphenoid()['body'] & (z > 17 + (y - 1580) * 0.25) & ~inside(S) & (y < 1602) & (np.abs(x) < 13.5) & (V.n[:, 1] < 0.8)), piece=3e-5, hole=1e-4), 0.0015


def clinoid(which):
    """The hind end of the lesser wing; the corner of the dorsum sellae."""
    V = bone(S); return (sphenoid()['lesser'] & (V.p[:, 2] < 0.0245) & (np.abs(V.p[:, 0]) < 0.0165) if which == 'anterior' else both(V, V.near(np.array([[-0.0066, 1.6012, 0.0084]]), 0.0028))), 0.0008


def orbital_fissure(which):
    V = bone(S); x, y, z = V.p.T * 1000
    if which == 'superior':
        return both(V, through(S, 'front', (-21, 1602.3), 2.2) & (z > 27) & (z < 42) & (V.n[:, 1] < 0.75)), 0.0008
    return both(V, V.grown(V.near(V.traced('front', [(-37.4, 1587.6), (-36.4, 1586), (-33, 1585.2), (-29, 1586.2), (-25, 1588), (-21, 1589.8)]), 0.0006), 0.0014)), 0.0008


def pterygopalatine_s():
    """The fossa's back wall: the front of the pterygoid process above the palatine bone, and the greater wing round the
    foramen rotundum."""
    V = bone(S); return both(V, V.framed('front', [(-15, 1566), (-13, 1570), (-11.6, 1580), (-11.4, 1588), (-12.4, 1593), (-15.4, 1595.6), (-19.8, 1594.8), (-22.6, 1588.6), (-26, 1583), (-23, 1580), (-20.4, 1573), (-19.8, 1566)], 0.15)), 0.0012


def under_body():
    """The strip of the body's underside that lies on the vomer's wings (straight above them: the model's vomer is too low)."""
    V = bone(S); x, y, z = V.p.T * 1000; return sphenoid()['body'] & (np.abs(x) < 5) & (z > 21.5) & (z < 36.5) & (y < 1589.5) & (V.n[:, 1] < -0.2), 0.0008


def sphenoid_seam(which):
    V = bone(S); by = {'sphenoparietal': ['parietal_bone_r', 'parietal_bone_l'], 'sphenofrontal': ['frontal_bone'], 'sphenosquamous': ['temporal_bone_r', 'temporal_bone_l'], 'spheno_occipital': [O], 'sphenozygomatic': ['zygomatic_bone_r', 'zygomatic_bone_l'],
                       'sphenoethmoidal': ['ethmoid_bone']}[which]
    on = faces(V, [bone(b) for b in by], most=0.006 if which == 'spheno_occipital' else 0.003)
    if which == 'sphenosquamous':
        on &= np.abs(V.p[:, 0]) * 1000 > -SPINE
    return V.tidy(on, piece=4e-6, hole=3e-4 if which == 'spheno_occipital' else 1e-5), 0.001


# ---------------------------------------------------------------- maxilla
X = 'maxilla_r'
RIM = [(-31.4, 1567.4, 71), (-28, 1571.6, 70.5), (-23, 1573, 72.7), (-18, 1575.7, 74.6), (-16, 1578, 75.2), (-13.4, 1583, 75.8), (-12.2, 1587, 75.5), (-12.2, 1591, 75.2), (-12, 1595, 75.4), (-12, 1599.5, 74.5)]    # mm: the edge of the orbit on the maxilla, from the cheekbone to the frontal bone
LOW = [(-33.5, 53.5), (-31.6, 50), (-29, 46), (-25, 43.3), (-20, 42.6), (-17, 43.6)]                                                                                             # mm (x, z): the hind border of the orbit's floor


@lru_cache(None)
def maxilla():
    """The bone's processes: the frontal one above a line from the orbit's lower rim to the upper corner of the nose's front
    opening; the zygomatic one outside the lowest place of the orbit's rim; the palatine one inside the tooth sockets' inner
    wall; the alveolar one below the floor of the nose, round the sockets; the rest is the body."""
    V = bone(X); x, y, z = V.p.T * 1000; frontal = (y > 1574 + np.clip(-8.5 - x, 0, 7) * 0.6) & (x > -17.5) & (z > 70.8)
    zygomatic = (x < -32.6) & (y > 1551.6) & ~frontal; plate = (x > -13.8) & (y < 1556) & (y > np.interp(z, [60, 70, 75, 79, 82, 86], [1540, 1540, 1540, 1540, 1542, 1551])) & (z < 88.5) & (z > 50) & ~sockets(X) & ~((V.n[:, 2] > 0.25) & (z > 78))
    alveolar = ((y < np.where(x > -13.8, 1552.3, 1552)) | sockets(X)) & ~zygomatic & ~plate; return dict(frontal=frontal, zygomatic=zygomatic, palatine=plate, alveolar=alveolar, body=~(frontal | zygomatic | plate | alveolar))


def maxilla_part(which):
    return bone(X).tidy(maxilla()[which], piece=1e-5, hole=1e-5), 0.001


def orbit_floor():
    V = bone(X); return V.tidy(V.framed('above', [*[(x, z) for x, _, z in RIM[:4]], (-19.4, 70), (-16.4, 66), (-15, 62), (-15.6, 54), (-16.6, 47), *LOW[::-1]], 0.3), hole=1e-5, largest=True), 0.001


def maxillary_sinus():
    """The walls of the hollow in the body."""
    V = bone(X); on = V.seen(np.array([-0.0215, 1.566, 0.056])) | V.seen(np.array([-0.019, 1.562, 0.058])) | V.seen(np.array([-0.020, 1.571, 0.055])); return V.tidy(on & (V.p[:, 0] < -0.0135), piece=1e-5, hole=3e-5, largest=True), 0.001


@lru_cache(None)
def infratemporal_x():
    """The body's hind face and the back of the zygomatic process, outside the gap that leads to the pterygopalatine fossa."""
    V = bone(X); on = V.framed('behind', [(-22.4, 1581), (-26, 1579), (-30, 1576), (-33.6, 1574), (-37, 1578), (-41, 1575.5), (-45, 1566), (-44, 1557), (-46, 1552), (-34, 1551.6), (-22.4, 1552)], -0.12) & (V.n[:, 1] < 0.6); return V.tidy(on & ~faces(V, [bone('zygomatic_bone_r')]), piece=2e-5, hole=3e-5, largest=True)


def pterygopalatine_x():
    """The upper inner part of the hind face, where the palatine bone leaves it free."""
    V = bone(X); return V.tidy(V.framed('behind', [(-13, 1583.5), (-20, 1583), (-22.4, 1579), (-22.4, 1566), (-21, 1560), (-17.5, 1560), (-13, 1564)], 0, seen=False) & (V.p[:, 2] < 0.0475) & ~faces(V, [bone('palatine_bone_r')], most=0.0012, wide=0.0008), piece=1e-5, hole=2e-5), 0.001


def nasal_notch():
    """The rim of the nose's front opening, from the end of the nasal bone to the anterior nasal spine."""
    V = bone(X); line = V.onto(along(np.array([(-8.6, 1574, 93.4), (-10.4, 1570.5, 89.5), (-12.6, 1566, 84), (-13.6, 1561.5, 81.4), (-12.6, 1557.6, 81), (-10, 1554.8, 81.8), (-6, 1553.2, 85.2), (-2.6, 1552.6, 87.4), (-0.4, 1552.4, 88)]) / 1000, 0.0003)); return V.near(line, 0.0017), 0.0008


def tear_groove(which):
    """The groove for the lacrimal sac between the front lacrimal crest and the lacrimal bone; the canal below it, which runs
    down the nose's side of the body in front of the sinus."""
    V = bone(X); x, y, z = V.p.T * 1000
    if which == 'sac':
        crest = np.array(RIM)[4:]; return V.tidy((y > 1575.6) & (y < 1592.5) & (V.n[:, 2] < 0.1) & (z < np.interp(y, crest[:, 1], crest[:, 2])) & (x < -9.5) & (z > 70), piece=2e-6, hole=1e-5, largest=True), 0.0006
    return V.tidy(V.framed('inside', [(73.6, 1575.6), (71.6, 1570), (71, 1561), (67.4, 1560.6), (63.6, 1564.6), (63.4, 1570), (66, 1573.6), (70, 1575)], None, seen=False) & (x > -20.5) & (V.n[:, 0] > -0.3) & (z > 62) & (z < 74), piece=2e-6, hole=1e-5, largest=True), 0.0007


@lru_cache(None)
def sockets(name):
    """The walls of the tooth sockets: what lies against a tooth and faces it."""
    V = bone(name); q = np.vstack([bone(n).p for n in B.meshes(PAGE, 'full') if n.startswith('tooth')])
    return V.tidy(V.looks_at(q, 0.0022, 0.2, 0.0003), piece=8e-6, hole=2e-5)


def maxilla_seam(which):
    V = bone(X); x, y, z = V.p.T * 1000
    if which in ('intermaxillary', 'median_palatine'):
        return (x > -0.7) & ((z > 79.5) == (which == 'intermaxillary')) & (V.n[:, 0] > 0.3), 0.0008
    by = {'nasomaxillary': 'nasal_bone_r', 'frontomaxillary': F, 'zygomaticomaxillary': 'zygomatic_bone_r', 'transverse_palatine': 'palatine_bone_r', 'lacrimomaxillary': 'lacrimal_bone_r', 'ethmoidomaxillary': 'ethmoid_bone', 'concha_maxilla': 'inferior_nasal_concha_r'}[which]
    on = faces(V, [bone(by)], **{'concha_maxilla': dict(most=0.002, wide=0.001), 'transverse_palatine': dict(wide=0.001)}.get(which, {}))
    if which == 'transverse_palatine':
        on &= (x > -15.5) & (y < 1555.5) & (z > 50)
    return V.tidy(on, piece=4e-6, hole=2e-5), 0.0008


def eminence():
    """The bulge over the root of the canine: the outer face straight outside the root's middle line."""
    V = bone(X); root = along(np.array([(-16.6, 1541.5, 81), (-15.4, 1546.2, 79.3), (-14.6, 1550.1, 78.6), (-14, 1557.5, 77.8)]) / 1000, 0.0004); out = unit(np.array([-0.62, 0, 0.78])); t = V.cast(root + out * 0.03, -out)[0]; line = (root + out * (0.03 - t[:, None]))[np.isfinite(t)]
    return V.near(line, 0.0026) & (V.n @ out > 0.2) & ~sockets(X), 0.001


def rim(name, line, side=0.006, reach=0.004):
    """The edge between two faces, found near a line of places (mm)."""
    V = bone(name); return V.ridge(V.onto(along(np.array(line) / 1000, 0.001)), side=side, reach=reach, step=0.002, rounds=4), None


def eye_ring(name, line, *how):
    """A bone's part of the ring round the opening of the orbit: the edge, and on both of its faces what lies close to it."""
    V = bone(name); on = V.near(along(rim(name, line, *how)[0], 0.0003), 0.0022); return both(V, on) if name == F else on, 0.001


# ---------------------------------------------------------------- zygomatic bone
Z, C = 'zygomatic_bone_r', 'inferior_nasal_concha_r'
CHEEK = [(-47.6, 1604, 64.5), (-49.4, 1597, 61.4), (-49.4, 1590, 60), (-48.8, 1583.5, 60.4), (-47, 1579.3, 62), (-43.6, 1575.8, 65.4), (-39, 1572.6, 68.4), (-34, 1570.4, 70.6)]    # mm: the edge of the orbit on the cheekbone


def zygomatic_part(which):
    """The three processes, cut off the four-cornered body where its borders bend; the face turned to the eye."""
    V = bone(Z); x, y, z = V.p.T * 1000
    on = {'frontal': y > 1581.5, 'temporal': (z < 46.6 + (y - 1570) * 0.12) & (x < -49), 'maxillary': (y < 1577.5) & ((z > 57.5 + (y - 1554) * 0.33) | (x > -46) & (z > 53)),
          'orbital': (V.seen(np.array([-0.026, 1.592, 0.060])) | V.seen(np.array([-0.024, 1.585, 0.064]))) & ((y > 1583) | (V.n[:, 1] > 0.12))}[which]
    return V.tidy(on, piece=1e-5, hole=1e-5, largest=True), 0.001


def zygomatic_seam(which):
    V = bone(Z); by = {'zygomaticomaxillary': X, 'frontozygomatic': F, 'temporozygomatic': T, 'sphenozygomatic': S}[which]; return V.tidy(faces(V, [bone(by)]), piece=4e-6, hole=2e-5), 0.0008


# ---------------------------------------------------------------- palatine bone
L = 'palatine_bone_r'
NOSE_END = [(-14.8, 1550.5, 43.5), (-12, 1550.5, 43.4), (-10, 1550.5, 42.8), (-7.5, 1550.5, 41.6), (-5, 1550.8, 40.2), (-3, 1551, 39.2), (-1.8, 1551.2, 39.2)]          # mm: the hind border of the hard palate
NOTCH_L = [(36.2, 1573.6), (38, 1573.6), (40, 1573.3), (40.8, 1571.6), (39.8, 1570), (38.2, 1569.6), (36.8, 1570.6), (35.6, 1572.8)]                                      # mm (z, y): the edges of the notch between the two upper processes


@lru_cache(None)
def palatine():
    """The L of the bone: the horizontal plate, the upright one with what stands on its top; the pyramidal process, which
    points back and outward from the corner between them; the orbital process, in front of the notch in the upper border."""
    V = bone(L); x, y, z = V.p.T * 1000; pyramid = (z < 46.4) & (y < 1557.9) & (x < -14.4 - np.clip(1556 - y, 0, 10) * 0.28)
    flat = (y < 1555.2) & (x > -19.5) & ~pyramid; orbital = (y > 1573) & (z > 35.8) & (x < -8); return dict(horizontal_plate=flat, pyramidal_process=pyramid, orbital_process=orbital, perpendicular_plate=~(flat | pyramid))


def palatine_part(which):
    return bone(L).tidy(palatine()[which], piece=5e-6, hole=5e-6), 0.0008


def palatine_seam(which):
    V = bone(L); x, y, z = V.p.T * 1000
    if which == 'median_palatine':
        return (x > -2.6) & (V.n[:, 0] > 0.5) & (y < 1555.5), 0.0007
    if which == 'transverse_palatine':
        return V.tidy(faces(V, [bone(X)], wide=0.001) & palatine()['horizontal_plate'] & (z > 50.5), piece=3e-6, hole=2e-5, largest=True), 0.0007
    if which == 'concha_palatine':
        return V.tidy(faces(V, [bone(C)], most=0.0006, wide=0.0009) & palatine()['perpendicular_plate'], piece=3e-6, hole=2e-5, largest=True), 0.0007
    return V.tidy(faces(V, [bone('ethmoid_bone')], most=0.002, wide=0.001), piece=2e-6, hole=1e-5), 0.0007


def nasal_crest():
    """The raised border on the upper side of the horizontal plate, on which the vomer stands."""
    V = bone(L); x, y, z = V.p.T * 1000; return (x > -4.4) & (y > 1552.8) & (y < 1556) & (V.n[:, 1] > 0.05), 0.0007


def pterygopalatine_l():
    """The fossa's inner wall: what the upright plate and the orbital process turn outward behind the upper jaw."""
    V = bone(L); at = V.framed('outside', [(35.8, 1573.5), (36.6, 1570.6), (37, 1565.5), (39.8, 1558.5), (48, 1557.5), (48, 1585), (35.8, 1585)], None, seen=False) & (V.n[:, 0] < -0.1) & (V.p[:, 0] < -0.0115)
    return V.tidy(at & ~faces(V, [bone(X)], most=0.0012, wide=0.0005), piece=1e-5, hole=1e-5), 0.0008


# ---------------------------------------------------------------- lacrimal, nasal bone, lower concha, vomer
J, N, W = 'lacrimal_bone_r', 'nasal_bone_r', 'vomer'
TEAR = np.array([(1573, 66.4), (1576, 66.6), (1578, 67.3), (1580.5, 67.5), (1583.5, 68.2), (1587, 69.2), (1591, 71.5), (1593, 72.4)])      # mm (y, z): the hind lacrimal crest


def tear_bone(which):
    """The groove in front of the hind lacrimal crest: above the canal's upper opening it holds the lacrimal sac, below it is
    the inner wall of the canal."""
    V = bone(J); x, y, z = V.p.T * 1000; on = V.framed('front', [(-20, 1572), (-9.9, 1572), (-9.6, 1577), (-10.6, 1583), (-10.6, 1592.5), (-20, 1592.5)], None) & (z > np.interp(y, *TEAR.T)) & (V.n[:, 0] < 0.55)
    return V.tidy(on & ((y > 1576.2) == (which == 'sac')), piece=2e-6, hole=1e-5), 0.0006


def small_seam(name, which):
    """The seams of the lacrimal and nasal bones and the lower concha: the ground close to each neighbour."""
    by = {'frontolacrimal': F, 'frontonasal': F, 'lacrimomaxillary': X, 'nasomaxillary': X, 'concha_maxilla': X, 'lacrimal_ethmoid': 'ethmoid_bone', 'concha_ethmoid': 'ethmoid_bone', 'concha_lacrimal': C if name == J else J, 'concha_palatine': L}[which]
    most = {'concha_lacrimal': 0.0028, 'concha_palatine': 0.0006, 'concha_ethmoid': 0.0012, 'concha_maxilla': 0.002}.get(which, 0.003); V = bone(name)
    return V.tidy(faces(V, [bone(by)], most=most, wide=0.0008), piece=1e-6, hole=1e-5), 0.0006


def inner_edge(which):
    """The nasal bone's inner border against its fellow; behind it the crest that the ethmoid bone's upright plate reaches."""
    V = bone(N); x, y, _ = V.p.T * 1000
    return ((x > -0.6) & (V.n[:, 0] > 0.3), 0.0006) if which == 'internasal' else (V.tidy((x > -2.4) & (V.n[:, 2] < 0) & (V.n[:, 0] < 0.5) & (y > 1589) & (y < 1599), largest=True), 0.0007)


def tear_process(which):
    """The lower concha's process to the lacrimal bone; its outer face closes the canal."""
    V = bone(C); x, y, z = V.p.T * 1000; on = (y > 1570.2 + np.abs(z - 67) * 0.3) & (z > 64.4) & (z < 70); return (on if which == 'lacrimal_process' else V.framed('outside', [(64.6, 1576), (64.6, 1568), (69.4, 1567.6), (70.4, 1571), (68, 1576)], 0)), 0.0006


@lru_cache(None)
def wings():
    """The two plates that spread from the vomer's upper hind end."""
    V = bone(W); x, y, z = V.p.T * 1000; x = np.abs(x); return V.tidy((z < 38.4) & ((V.n[:, 1] > 0.15) & (y > 1568.5) | (x > 1.9 + np.clip(1571 - y, 0, 4) * 0.5) & (y > 1566.5)), hole=1e-5)


def vomer(which):
    V = bone(W); x, y, z = V.p.T * 1000
    on = {'ala': wings(), 'vomer_sphenoid': wings() & (V.n[:, 1] > 0.3) & (z < 37.5), 'vomer_ethmoid': V.tidy(faces(V, [bone('ethmoid_bone')], most=0.002, wide=0.0008) & (z > 40.5), piece=2e-6, hole=1e-5), 'bony_nasal_septum': ~wings(),
          'vomer_maxilla_palatine': V.near(V.onto(along(np.array([(0, 1557.4, 43.5), (0, 1557.4, 48), (0, 1558.6, 54), (0, 1560, 62), (0, 1560.5, 70), (0, 1560.7, 76), (0, 1562, 80)]) / 1000, 0.0003)), 0.0018),
          'choanae': V.near(V.onto(along(np.array([(0, 1568.2, 23.6), (0, 1564.6, 31), (0, 1561.8, 36.6), (0, 1558, 42.4)]) / 1000, 0.0003)), 0.0022) & ~wings()}[which]
    return on, 0.0007


# ---------------------------------------------------------------- mandible
M = 'mandible'
UPPER = [(30, 1527), (34, 1525), (40, 1522), (46, 1519.5), (52, 1517), (60, 1514.8), (68.5, 1513.2), (76, 1511.5), (90, 1511)]      # mm (z, y): half the height of the body, just above the mental foramen
SULCUS = [(45.2, 1536), (46.2, 1531.5), (48.6, 1526.5), (51.4, 1521.5), (55.2, 1517), (61, 1512), (67, 1507.8), (72.4, 1504.4), (77, 1502)]      # mm (z, y): the oblique line, from the front border of the ramus to the mental tubercle
MYLO = [(36.6, 1525.6), (41, 1521.9), (46, 1517.8), (50, 1514.4), (55, 1509.6), (60, 1505.8), (65, 1504.3), (68.6, 1503.8)]                                                                                              # mm (z, y): the mylohyoid line on the inner face


def half(name, at):
    """What a rule says of the right half of a bone in the middle, on both halves."""
    V = bone(name); return both(V, at & (V.p[:, 0] < 0.0003))


@lru_cache(None)
def ramus():
    """The two branches: all behind a cut across the bone from behind the last molar down to the lower border in front of the
    angle, square to the course of the body."""
    V = bone(M); x, y, z = V.p.T * 1000; x = -np.abs(x); return -256.5 * (x + 41) + 181.75 * (y - 1512) - 275.5 * (z - 34) > 0


def jaw_part(which):
    """The body and the branches; on the body its upper half, the part that holds the teeth; on a branch the two
    processes, divided at the lowest place of the notch between them: the one to the joint as far down as a line from there
    square to the hind border."""
    V = bone(M); x, y, z = V.p.T * 1000; x = -np.abs(x)
    if which == 'alveolar_part':
        return V.tidy(~ramus() & (y > np.interp(z, *np.array(UPPER).T)), piece=1e-5, hole=1e-5), 0.0015
    return {'body': ~ramus(), 'ramus': ramus(), 'coronoid_process': ramus() & (y > 1557.6 - (z - 32) * 0.05) & (z > 32), 'condylar_process': ramus() & (z < 32) & (y > 1557.6 - (32 - z) * 0.2)}[which], 0.0012


def jaw_knob(which):
    """The head: the knob on top of the process to the joint, from pole to pole and behind, not only its joint surface; the
    neck: the narrow place below it, in front as far as the pit for the lateral pterygoid."""
    V = bone(M); x, y, z = V.p.T * 1000; head = y > 1566.5 + np.clip(z - 6, 0, 4) * 0.9; return jaw_part('condylar_process')[0] & (z < 17) & (head if which == 'head' else ~head & (y > 1559.5)), 0.001


def jaw_line(which):
    """The two ridges for muscles: the oblique line on the outer face, the mylohyoid line on the inner one."""
    V = bone(M); line = V.traced('outside', SULCUS) if which == 'oblique' else V.traced('inside', MYLO, eye=-0.004); return [line, line * MIRROR], None


def jaw_notch(at, over, places):
    """The hollow edge between the two processes of a branch, and the one in front below the process for the temporal muscle: in
    slices across the branch its edge (the highest, or the foremost place), and on both of its faces what lies close to that. (Drawn as
    a flat band, as they were, a thin edge shows it from one side only.)"""
    V = bone(M); q = V.p * 1000; right = q[:, 0] < -30; edge = []
    for a in places:
        s = np.flatnonzero(right & (np.abs(q[:, at] - a) < 0.5)); edge.append(V.p[s[q[s, over] > q[s, over].max() - 0.5]].mean(0))
    return half(M, V.near(along(calmed(np.array(edge), 2), 0.0003), 0.002)), 0.001


def jaw_face(view, outline, turn=0.1):
    """An outline (mm) on a view of the right half of the lower jaw; from the inside its other half is looked past."""
    V = bone(M); on = V.framed(view, outline, turn, seen=view not in ('inside', 'behind')); return half(M, on), 0.0012


def end_hollow(tooth):
    """The triangular hollow at the back end of the lower first molar's chewing surface: the ground round its pit, as far as the
    ridge along the edge (its area had shrunk to a scrap)."""
    V = bone(tooth); pit, edge = (np.array(marks().marks[f'teeth.lower_first_molar.distal_{k}@{tooth}']['full'][w][0]).reshape(-1, 6)[:, :3] for k, w in (('pit', 'd'), ('marginal_ridge', 'l')))
    return V.tidy(V.near(pit[:1], 0.00125) & ~V.strip(edge, 0.0003), largest=True), 0.0003


# ---------------------------------------------------------------- hyoid bone
def hyoid(which):
    """The body between the horns; the two small cones that stand where they meet, and the long horns behind them."""
    V = bone('hyoid_bone'); x, y, z = V.p.T * 1000; x = np.abs(x); small = (x > 11) & (y > 1500.7) & (z > 29.6); return {'body': x < 10.3, 'lesser_horn': small, 'greater_horn': (x >= 10.3) & ~small}[which], 0.0006


RULES = {
    r'temporal_bone\.(squamous|petrous|tympanic)_part@temporal_bone_r': temporal_part,
    r'space\.(middle|posterior)_cranial_fossa@temporal_bone_r': fossa, r'cranial_base@temporal_bone_r': lambda: (bone(T).tidy(fossa('middle')[0] | fossa('posterior')[0], hole=3e-5), 0.0015),
    r'temporal_bone\.(anterior|posterior)_surface_of_petrous_part(?:@temporal_bone_r|)': petrous_face,
    r'temporal_bone\.mastoid_process@temporal_bone_r': mastoid_process, r'temporal_bone\.mastoid_notch@temporal_bone_r': mastoid_notch, r'temporal_bone\.styloid_process@temporal_bone_r': styloid,
    r'temporal_bone\.zygomatic_process@temporal_bone_r': zygomatic_process, r'zygomatic_arch@temporal_bone_r': lambda: zygomatic_process('arch'), r'temporal_fossa@temporal_bone_r': temporal_fossa_t,
    r'temporal_bone\.stylomastoid_foramen@temporal_bone_r': lambda: pit(T, 'below', (-47, -10.2), 2.2),
    r'temporal_bone\.carotid_canal@temporal_bone_r': lambda: (bone(T).framed('below', [(-34.8, -6), (-33.8, -8.2), (-31, -8.6), (-28, -8), (-26.2, -6), (-26, -4), (-28, -3), (-31, -3), (-33.5, -4)], None), 0.0006),
    r'temporal_bone\.external_acoustic_meatus@temporal_bone_r': lambda: (bone(T).framed('outside', [(-11.4, 1577.5), (-11, 1581), (-9.5, 1583.8), (-5, 1584.1), (-2, 1580.9), (-1, 1579.2), (-1.4, 1576), (-3.3, 1573), (-5.8, 1570.2), (-8.8, 1567), (-10.4, 1566.8), (-11, 1571)], None), 0.001),
    r'temporal_bone\.petrous_ridge@temporal_bone_r': lambda: (bone(T).strip(temporal()['ridge'], 0.0013), 0.001),
    r'joint\.(squamous|parietomastoid|sphenosquamous|occipitomastoid|temporozygomatic)_suture@temporal_bone_r': temporal_seam, r'joint\.(petro_occipital)_fissure@temporal_bone_r': temporal_seam,
    r'temporal_bone\.groove_sigmoid_sinus@temporal_bone_r': lambda: groove(T, SIGMOID, 0.0045, 0.007, 0.006),
    r'joint\.(lambdoid|occipitomastoid)_suture@occipital_bone': occipital_seam, r'joint\.(spheno_occipital|petro_occipital)(?:_fissure|)@occipital_bone': occipital_seam,
    r'occipital_bone\.groove_transverse_sinus@occipital_bone': transverse_groove, r'occipital_bone\.cerebellar_fossa': cerebellar_fossa, r'(?:space\.posterior_cranial_fossa|cranial_base)@occipital_bone': lambda: (under(), 0.0015),
    r'occipital_bone\.(squamous|basilar|lateral)_part': occipital_part, r'clivus@occipital_bone': clivus_o, r'occipital_bone\.jugular_tubercle': jugular_tubercle, r'calvaria@occipital_bone': vault_o,
    # (single places on smooth bone, where the lighter models' triangles are too large for a round patch)
    r'point\.glabella': lambda: ((bone(F).onto([(0, 1.6214, 0.0871)]), 3.5), 'dots'), r'point\.inion': lambda: ((bone(O).onto([(0, 1.5868, -0.0961)]), 2.5), 'dots'),
    r'mandible\.superior_mental_spine': lambda: ((bone(M).onto([(0.002, 1.5087, 0.0709), (-0.002, 1.5087, 0.0709)]), 1.5), 'dots'),
    r'teeth\.lower_first_molar\.distal_triangular_fossa@(tooth_[34]6)': end_hollow,
    r'occipital_bone\.pharyngeal_tubercle': lambda: ((bone(O).traced('below', [(-0.2, 1), (0.2, 1)]).mean(0, keepdims=True), 2.8), 'dots'),
    r'occipital_bone\.internal_occipital_crest': lambda: (CREST, None), r'occipital_bone\.internal_occipital_protuberance': lambda: (bone(O).grown(bone(O).near(bone(O).onto(CROSS[None]), 0.0008), 0.0055), 0.001),
    r'joint\.(coronal|sagittal|lambdoid|squamous|parietomastoid|sphenoparietal)_suture@(parietal_bone_[rl])': parietal_seam, r'temporal_fossa@(parietal_bone_[rl])': temporal_fossa_p,
    r'parietal_bone\.parietal_tuber@(parietal_bone_[rl])': tuber, r'(?:occipital|temporal)_bone\.groove_(transverse|sigmoid)_sinus@(parietal_bone_[rl])': corner_groove, r'calvaria@(parietal_bone_[rl])': lambda name: (outer(parietal(name)[0]), 0.0015),
    r'joint\.(coronal|sphenofrontal|frontonasal|frontomaxillary|frontozygomatic|frontoethmoidal|frontolacrimal)_suture@frontal_bone': frontal_seam, r'frontal_bone\.(orbital|nasal|squamous)_part': frontal_part,
    r'(?:space\.anterior_cranial_fossa|cranial_base)@frontal_bone': anterior_fossa_f, r'frontal_bone\.zygomatic_process': zygomatic_process_f, r'temporal_fossa@frontal_bone': temporal_fossa_f,
    r'frontal_bone\.frontal_tuber': lambda: (both(bone(F), bone(F).near(bone(F).traced('front', [(-30.2, 1643.8), (-29.8, 1643.8)]), 0.010) & outer(bone(F))), 0.0015), r'frontal_bone\.superciliary_arch': arch, r'frontal_bone\.frontal_sinus': frontal_sinus,
    r'frontal_bone\.supraorbital_foramen': lambda: (both(bone(F), bone(F).near(np.array([[-0.0258, 1.6135, 0.0785]]), 0.0034)), 0.0008),
    r'frontal_bone\.lacrimal_gland_fossa': lambda: (both(bone(F), bone(F).framed('below', ellipse((-39.6, 65), 8.5, 5.5, (-0.75, -0.66)), None) & orbit_roof()), 0.0015),
    r'calvaria@frontal_bone': vault_f,
    r'orbital_margin@frontal_bone': lambda: eye_ring(F, BROW, 0.005, 0.0025), r'frontal_bone\.supraorbital_margin': lambda: ([line := rim(F, BROW, 0.005, 0.0025)[0], line * MIRROR], None),
    r'frontal_bone\.foramen_caecum': lambda: (bone(F).near(bone(F).onto([[0, 1.6035, 0.0705]]), 0.0028) & (bone(F).n[:, 2] < 0.3), 0.0008),
    r'joint\.(sphenoparietal|sphenofrontal|sphenosquamous|spheno_occipital|sphenozygomatic|sphenoethmoidal)(?:_suture|)@sphenoid_bone': sphenoid_seam, r'sphenoid_bone\.(greater_wing|lesser_wing|pterygoid_process|body)': sphenoid_part,
    r'sphenoid_bone\.pterygoid_fossa': pterygoid_fossa, r'sphenoid_bone\.scaphoid_fossa': scaphoid_fossa, r'sphenoid_bone\.sphenoidal_crest': sphenoidal_crest, r'sphenoid_bone\.sphenoidal_rostrum': sphenoidal_rostrum,
    r'sphenoid_bone\.(lateral|medial)_pterygoid_plate': plate, r'space\.(anterior|middle)_cranial_fossa@sphenoid_bone': fossa_s, r'cranial_base@sphenoid_bone': lambda: (inside(S), 0.0015), r'clivus@sphenoid_bone': lambda: (bone(S).tidy(behind_dorsum(), largest=True), 0.001),
    r'sphenoid_bone\.(sella_turcica|dorsum_sellae|tuberculum_sellae|chiasmatic_sulcus)': saddle, r'sphenoid_bone\.carotid_sulcus': carotid_sulcus, r'space\.(infratemporal)_fossa@sphenoid_bone': outer_wing, r'(temporal)_fossa@sphenoid_bone': outer_wing,
    r'grooves_middle_meningeal_artery@(sphenoid_bone|temporal_bone_r|parietal_bone_[rl])': meningeal, r'choanae@(sphenoid_bone)': choana, r'sphenoid_bone\.sphenoidal_sinus_aperture': sinus_openings, r'sphenoid_bone\.sphenoidal_sinus': sphenoidal_sinus,
    r'sphenoid_bone\.(anterior|posterior)_clinoid_process': clinoid, r'sphenoid_bone\.(superior)_orbital_fissure': orbital_fissure, r'(inferior)_orbital_fissure@sphenoid_bone': orbital_fissure, r'space\.pterygopalatine_fossa@sphenoid_bone': pterygopalatine_s,
    r'joint\.vomer_sphenoid@sphenoid_bone': under_body, r'sphenoid_bone\.pterygoid_canal': lambda: (both(bone(S), bore(S, [(-14.4, 1585.3, 33.5), (-14.4, 1579.4, 8)], 2.3)), 0.0006), r'sphenoid_bone\.foramen_rotundum': lambda: (both(bone(S), bore(S, [(-16.8, 1592.2, 23), (-16.4, 1591.8, 34.5)], 3.2)), 0.0008),
    r'sphenoid_bone\.optic_canal': lambda: (both(bone(S), bore(S, [(-10.6, 1604, 24.5), (-12.3, 1602.9, 31), (-16, 1601, 37)], 4.4)), 0.0008),
    r'maxilla\.(frontal|zygomatic|palatine|alveolar)_process@maxilla_r': maxilla_part, r'maxilla\.(body)@maxilla_r': maxilla_part, r'maxilla\.orbital_surface@maxilla_r': orbit_floor, r'space\.maxillary_sinus@maxilla_r': maxillary_sinus,
    r'space\.infratemporal_fossa@maxilla_r': lambda: (infratemporal_x(), 0.0015), r'space\.pterygopalatine_fossa@maxilla_r': pterygopalatine_x, r'piriform_aperture@maxilla_r': nasal_notch,
    r'lacrimal_bone\.lacrimal_(sac)_fossa@maxilla_r': tear_groove, r'nasolacrimal_(canal)@maxilla_r': tear_groove, r'(?:maxilla\.dental_alveoli|joint\.dentoalveolar)@(maxilla_r)': lambda name: (sockets(name), 0.0008),
    r'joint\.(nasomaxillary|frontomaxillary|zygomaticomaxillary|intermaxillary|median_palatine|transverse_palatine|lacrimomaxillary|ethmoidomaxillary)_suture@maxilla_r': maxilla_seam, r'joint\.(concha_maxilla)@maxilla_r': maxilla_seam,
    r'joint\.vomer_maxilla_palatine@maxilla_r': lambda: ((bone(X).p[:, 0] > -0.0022) & (bone(X).p[:, 1] > 1.5515) & (bone(X).p[:, 2] < 0.0785) & (bone(X).n[:, 1] > 0.1), 0.0007),
    r'maxilla\.anterior_nasal_spine@maxilla_r': lambda: (bone(X).near(np.array([[-0.0004, 1.5523, 0.0882]]), 0.0032), 0.0007), r'maxilla\.incisive_foramen@maxilla_r': lambda: (bone(X).framed('below', ellipse((0, 79), 3, 2.6), 0), 0.0006),
    r'maxilla\.maxillary_tuberosity@maxilla_r': lambda: (bone(X).closed(bone(X).framed('behind', [(-22.6, 1557.5), (-24, 1562), (-29.3, 1562), (-30.8, 1559), (-30.8, 1548.5), (-28.4, 1546.2), (-27, 1549), (-25, 1554)], 0), 0.002), 0.001),
    r'maxilla\.alveolar_canals@maxilla_r': lambda: ((bone(X).onto(np.array([(-27.2, 1563, 42), (-28.6, 1567, 42)]) / 1000), 1.0), 'dots'),
    r'inferior_orbital_fissure@maxilla_r': lambda: (bone(X).ridge(bone(X).traced('above', LOW), side=0.005, reach=0.003, step=0.002, rounds=3), None),
    r'hard_palate@maxilla_r': lambda: (bone(X).tidy(maxilla()['palatine'] & (bone(X).p[:, 1] < 1.5515) & (bone(X).n[:, 1] < 0.2) & ~((bone(X).p[:, 0] > -0.0009) & (bone(X).n[:, 0] > 0.6)), largest=True), 0.0012),
    r'maxilla\.canine_fossa@maxilla_r': lambda: (bone(X).framed('front', ellipse((-26, 1558.3), 5.8, 4.8, (0, 1)), 0), 0.0012), r'maxilla\.canine_eminence@maxilla_r': eminence,
    r'maxilla\.infraorbital_margin@maxilla_r': lambda: rim(X, RIM[:5]), r'orbital_margin@maxilla_r': lambda: eye_ring(X, RIM),
    r'point\.orbitale@maxilla_r': lambda: (bone(X).near(min(rim(X, RIM)[0], key=lambda q: q[1])[None], 0.003), 0.0007),
    r'temporal_bone\.mastoid_foramen@temporal_bone_r': lambda: ((np.array([-0.0551, 1.5701, -0.0411]), np.array([0.13, -0.88, 0.46]), 0.006, 0.0035), 'usual'),
    r'parietal_bone\.(frontal|occipital)_angle(?:@(parietal_bone_l))?': lambda which, name: corner(which, name or SIDES[0]), r'parietal_bone\.groove_superior_sagittal_sinus@(frontal_bone|occipital_bone|parietal_bone_[rl])': midline_groove,
    r'parietal_bone\.granular_foveolae(?:@(parietal_bone_l))?': lambda name: ((np.array([-0.0110, 1.6985, -0.0072]), np.array([0, 0.03, -1]), 0.013, 0.0045), 'usual'),
    r'parietal_bone\.parietal_foramen(?:@(parietal_bone_l))?': lambda name: ((np.array([-0.0067, 1.6878, -0.0708]), np.array([0, 1, 0.7]), 0.006, 0.003), 'usual'),
    r'zygomatic_bone\.zygomaticofacial_foramen@zygomatic_bone_r': lambda: ((np.array([-0.0502, 1.5747, 0.0598]), np.array([0, 1, 0]), 0.0035, 0.0025), 'usual'),
    r'zygomatic_bone\.zygomaticotemporal_foramen(?:@zygomatic_bone_r|)': lambda: ((np.array([-0.0465, 1.5782, 0.0544]), np.array([0, 1, 0]), 0.004, 0.003), 'usual'),
    r'zygomatic_bone\.zygomatico_orbital_foramen(?:@zygomatic_bone_r|)': lambda: ((np.array([-0.0430, 1.5788, 0.0592]), np.array([-0.3, 0.88, -0.37]), 0.0035, 0.0025), 'usual'),
    r'zygomatic_bone\.(temporal|frontal|maxillary)_process@zygomatic_bone_r': zygomatic_part, r'zygomatic_bone\.(orbital)_surface@zygomatic_bone_r': zygomatic_part, r'zygomatic_arch@zygomatic_bone_r': lambda: zygomatic_part('temporal'),
    r'joint\.(zygomaticomaxillary|frontozygomatic|temporozygomatic|sphenozygomatic)_suture@zygomatic_bone_r': zygomatic_seam, r'orbital_margin@zygomatic_bone_r': lambda: eye_ring(Z, CHEEK),
    r'inferior_orbital_fissure@zygomatic_bone_r': lambda: (bone(Z).onto(along(np.array([(-33.4, 1582.4, 46.8), (-34.4, 1580.8, 48), (-36.6, 1580, 51), (-38.6, 1577.4, 53.6)]) / 1000, 0.0003)), None),
    r'palatine_bone\.(horizontal_plate|perpendicular_plate|pyramidal_process|orbital_process)@palatine_bone_r': palatine_part, r'joint\.(median_palatine|transverse_palatine|palatoethmoidal)_suture@palatine_bone_r': palatine_seam,
    r'joint\.(concha_palatine)@palatine_bone_r': palatine_seam, r'joint\.vomer_maxilla_palatine@palatine_bone_r': nasal_crest, r'space\.pterygopalatine_fossa@palatine_bone_r': pterygopalatine_l,
    r'hard_palate@palatine_bone_r': lambda: (bone(L).tidy(palatine()['horizontal_plate'] & (bone(L).p[:, 1] < 1.5515) & (bone(L).p[:, 0] > -0.0158) & (bone(L).n[:, 1] < -0.2), hole=1e-5, largest=True), 0.0008),
    r'choanae@palatine_bone_r': lambda: (bone(L).near(bone(L).onto(along(np.array(NOSE_END) / 1000, 0.0003)), 0.0022) & palatine()['horizontal_plate'], 0.0008), r'palatine_bone\.posterior_nasal_spine(?:@palatine_bone_r|)': lambda: (bone(L).near(np.array([[-0.0018, 1.5512, 0.0392]]), 0.0026), 0.0006),
    r'sphenopalatine_foramen@palatine_bone_r': lambda: (bone(L).near(bone(L).traced('outside', NOTCH_L), 0.0014) & (bone(L).p[:, 0] > -0.0143), 0.0006), r'palatine_bone\.greater_palatine_foramen@palatine_bone_r': lambda: (bone(L).near(bone(L).onto([[-0.0153, 1.5492, 0.0506]]), 0.0027), 0.0006),
    r'palatine_bone\.lesser_palatine_foramina@palatine_bone_r': lambda: (bone(L).framed('below', ellipse((-18.4, 43), 3.4, 1.8, (-0.75, -0.66)), 0.2), 0.0006),
    r'lacrimal_bone\.lacrimal_(sac)_fossa@lacrimal_bone_r': tear_bone, r'nasolacrimal_(canal)@lacrimal_bone_r': tear_bone, r'lacrimal_bone\.lacrimal_hamulus@lacrimal_bone_r': lambda: (bone(J).near(np.array([[-0.0166, 1.5758, 0.0667]]), 0.0021), 0.0005),
    r'joint\.(frontolacrimal|lacrimomaxillary)_suture@lacrimal_bone_r': lambda which: small_seam(J, which), r'joint\.(lacrimal_ethmoid|concha_lacrimal)@lacrimal_bone_r': lambda which: small_seam(J, which),
    r'joint\.(frontonasal|nasomaxillary)_suture@nasal_bone_r': lambda which: small_seam(N, which), r'joint\.(internasal|nasal_ethmoid)(?:_suture|)@nasal_bone_r': inner_edge,
    r'piriform_aperture@nasal_bone_r': lambda: (bone(N).near(bone(N).onto(along(np.array([(0, 1583, 100), (-2.3, 1581.2, 99.3), (-5, 1577.6, 97.4), (-6.6, 1574.4, 95.6), (-7.6, 1574, 93.4)]) / 1000, 0.0003)), 0.0014), 0.0007),
    r'joint\.(concha_maxilla|concha_palatine|concha_lacrimal|concha_ethmoid)@inferior_nasal_concha_r': lambda which: small_seam(C, which), r'inferior_nasal_concha\.(lacrimal_process)@inferior_nasal_concha_r': tear_process, r'nasolacrimal_(canal)@inferior_nasal_concha_r': tear_process,
    r'joint\.(vomer_ethmoid|vomer_maxilla_palatine|vomer_sphenoid)@vomer': vomer, r'(choanae|bony_nasal_septum)@vomer': vomer, r'vomer\.(ala)': vomer,
    r'mandible\.(body|ramus|alveolar_part|coronoid_process|condylar_process)': jaw_part, r'mandible\.(head|neck)': jaw_knob, r'mandible\.(oblique|mylohyoid)_line': jaw_line, r'(?:mandible\.dental_alveoli|joint\.dentoalveolar@mandible)': lambda: (sockets(M), 0.0008),
    r'mandible\.mandibular_notch': lambda: jaw_notch(2, 1, np.arange(16.5, 42)), r'mandible\.coronoid_notch': lambda: jaw_notch(1, 2, np.arange(1534, 1555.5)),
    r'mandible\.angle': lambda: (half(M, np.hypot(bone(M).p[:, 1] - 1.5245, bone(M).p[:, 2] - 0.0135) < 0.0105), 0.0015),
    r'mandible\.mandibular_foramen': lambda: jaw_face('inside', ellipse((22.1, 1542.4), 4.3, 2.9, (-0.25, 1)), -0.6), r'mandible\.mental_foramen': lambda: jaw_face('outside', ellipse((68.5, 1510.4), 2.7, 2.7), None),
    r'mandible\.lingula': lambda: (half(M, bone(M).near(bone(M).traced('inside', [(24.7, 1540.8), (24.7, 1544), (24.4, 1547)], eye=-0.004), 0.0014)), 0.0005),
    r'mandible\.masseteric_tuberosity': lambda: jaw_face('outside', [(10, 1540), (13, 1542), (18, 1541), (23, 1537.5), (27, 1531), (28.5, 1525), (28.5, 1519.5), (23, 1520.5), (18, 1522), (13, 1525), (10.8, 1530)]),
    r'mandible\.pterygoid_tuberosity': lambda: jaw_face('inside', [(10, 1546), (13, 1545), (17, 1540), (22, 1536.8), (27, 1535.8), (27.8, 1532), (24.5, 1527.5), (20, 1525.5), (15.5, 1526.5), (12.5, 1531), (11, 1538)]),
    r'mandible\.sublingual_fossa': lambda: jaw_face('behind', [(-4, 1507), (-4, 1513.5), (-6, 1517), (-9, 1516.5), (-13, 1512.5), (-16.5, 1508.8), (-17, 1506.6), (-13, 1505.6), (-8, 1505.6)]),
    r'mandible\.submandibular_fossa': lambda: jaw_face('inside', [(36.5, 1522.5), (41, 1518.8), (46, 1514.8), (50, 1511.6), (55, 1507.2), (56, 1505), (52, 1505.8), (46, 1508), (40, 1511), (35, 1514.4), (33.6, 1518.5), (34.4, 1521.8)]),
    r'mandible\.digastric_fossa': lambda: jaw_face('behind', ellipse((-8.4, 1500.4), 5.4, 2.1, (-1, 0.08)), 0), r'mandible\.retromolar_triangle': lambda: jaw_face('above', [(-23.6, 41.4), (-28, 41.6), (-32.5, 43.4), (-34.6, 42.6), (-33, 38.8), (-31, 36), (-28, 36.6), (-24, 38.6)], 0.35),
    r'mandible\.mental_protuberance': lambda: jaw_face('front', [(1, 1511), (-1.2, 1510.6), (-4, 1507), (-6.6, 1502), (-7.4, 1497), (-6, 1495), (1, 1495)], 0.15), r'mandible\.mental_tubercle': lambda: (half(M, bone(M).near(bone(M).traced('front', [(-10.2, 1499.8), (-9.8, 1499.8)]), 0.0036)), 0.0008),
    r'hyoid_bone\.(body|greater_horn|lesser_horn)': hyoid,
    r'temporal_bone\.tegmen_tympani@temporal_bone_r': lambda: (bone(T).framed('above', [(-37, 0.6), (-40, 1.4), (-43, 1), (-47, -2), (-51.5, -6), (-52.5, -8.6), (-50, -9.6), (-46.5, -8), (-42.5, -5.4), (-38.5, -2.6)]), 0.001),
}


SIDES_TOO = {'palatine_bone.posterior_nasal_spine@palatine_bone_l': ('palatine_bone.posterior_nasal_spine', 'palatine_bone_l')}    # landmarks that only the right bone had
WIDTHS = {'frontal_bone.supraorbital_margin': 1.1, 'maxilla.infraorbital_margin': 1.1}     # mm: half the width of a line. (The two margins are parts of the ring, half as wide: both show)


def right(at):
    return at if at.endswith('parietal_bone_l') else re.sub(r'_l$', '_r', at)


def rule_of(at):
    return next(((rule, m.groups()) for form, rule in RULES.items() if (m := re.fullmatch(form, right(at)))), None)


def asked(rid, at):
    return rid == PAGE and rule_of(at) is not None


def shapes(part, ids, marks, rid):
    """(The bone, {id: (the points that make the landmark, how far its border is evened out)}). Something drawn has places instead
    of points: those of a line (None), 'dots' (and how far one reaches, mm), or its 'usual' area (its middle, the direction of its long axis, both half axes)."""
    V = bone(part); out = {}
    for at in ids:
        rule, given = rule_of(at); points, soft = rule(*given)
        if part.endswith('_l'):                         # (the left side is the right one's mirror image, but for the parietal bone)
            points = (points[0] * MIRROR, points[1]) if soft == 'dots' else (points[0] * MIRROR, points[1] * MIRROR, *points[2:]) if soft == 'usual' else [q * MIRROR for q in (points if np.ndim(points[0]) > 1 else [points])] if soft is None else points[(turned(part) if part == 'parietal_bone_l' else bone(part[:-1] + 'r')).tree.query(V.tree.data * np.tile(MIRROR, 2))[1]]
        out[at] = (points, soft)
    return V, out

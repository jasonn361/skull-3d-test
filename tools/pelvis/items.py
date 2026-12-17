# Pelvis view: the pelvis-wide items drawn on the model (2026-12-17). Each item lies on the bones it touches, one
# landmark record per bone ("<card>@<part>", as the skull's sutures), every one built per level of detail.
#   curves (js/curves.js tubes): the pelvic brim (linea terminalis) on the sacrum and both hip bones; the pubic arch
#     on both hip bones (the lower border of the ischiopubic rami)
#   painted regions (js/regions.js): pelvic inlet and outlet (bands along their bony rims), subpubic angle,
#     pubic symphysis, sacroiliac joint, sacrococcygeal joint, greater and lesser sciatic foramina (in the notches),
#     greater and lesser pelvis (washes on the walls above and below the brim)
import numpy as np

from geom import (LEVELS, decode_runs, dist_to_polyline, field_of_mark, nearest_vertex, region_area_mm2,
                  region_from_field, shortest_path, smooth_polyline, snap_and_lift)

PROMONTORY = np.array([-3.9e-05, 0.945962, -0.004089])   # sacrum.promontory, models/vertebral_column/landmarks.json
UP_FWD = np.array([0.0, 1.0, 1.0]) / np.sqrt(2)


def region_verts(mesh, packed):
    tri = decode_runs(packed['t'])
    return sorted(set(mesh['f'][tri].ravel().tolist()))


def side_of(points, sign):
    """Keep the points on one side of the midline (sign -1: right, x < 0)."""
    points = np.asarray(points)
    return points[(points[:, 0] * sign) > 0]


def brim_hip(M, marks, level, sign, joint_point=None):
    """The brim on one hip bone: from the arcuate line's back end (next to the auricular surface), along the arcuate
    line, over the iliopubic eminence, along the pecten pubis, to the pubic tubercle and along the pubic crest to the
    top of the symphysial surface. sign -1: the right bone (as stored), +1: the left (its mirror)."""
    part = 'hip_bone_r' if sign < 0 else 'hip_bone_l'
    mesh = M[level][part]
    v = mesh['v']

    def pts_of(mid):
        vids = region_verts(M[level]['hip_bone_r'], marks[mid][level])
        return M[level]['hip_bone_r']['v'][vids] * (np.array([-1, 1, 1]) if sign > 0 else 1)
    arc = pts_of('hip_bone.arcuate_line')
    pec = pts_of('hip_bone.pecten_pubis')
    crest = pts_of('hip_bone.pubic_crest')
    aur = pts_of('hip_bone.auricular_surface')
    sym = pts_of('hip_bone.symphysial_surface')
    # ends: the arcuate line's point nearest the auricular surface's front-top; the crest's point nearest the symphysis top
    aur_top = aur[np.argmax(aur[:, 1] + aur[:, 2])]
    start = arc[np.argmin(np.linalg.norm(arc - aur_top, axis=1))]
    sym_top = sym[np.argmax(sym[:, 1])]
    end = crest[np.argmin(np.linalg.norm(crest - sym_top, axis=1))]
    # cheap inside the three line regions, dear elsewhere
    on = np.zeros(len(v), bool)
    for pts in (arc, pec, crest):
        for p in pts:
            on[nearest_vertex(mesh, p)] = True
    cost = np.where(on, 1.0, 6.0)
    # through the pubic tubercle and the iliopubic eminence (from the right bone's anchors)
    way = [start] if joint_point is None else [np.asarray(joint_point)]
    for mid in ('hip_bone.iliopubic_eminence', 'hip_bone.pubic_tubercle'):
        a = np.array(marks[mid]['a'][0][:3]) * (np.array([-1, 1, 1]) if sign > 0 else 1)
        way.append(a)
    way.append(end)
    path = []
    for a, b in zip(way[:-1], way[1:]):
        seg = shortest_path(mesh, nearest_vertex(mesh, a), nearest_vertex(mesh, b), cost)
        path += seg if not path else seg[1:]
    return v[path]


def brim_sacrum(M, level, hip_ends):
    """The brim on the sacrum: the front-top margin of the base and of each ala, from the end of one hip bone's brim
    (at the sacroiliac joint) through the promontory to the other's. Per 1 mm slice across the body (x), the point
    of its upper part that lies furthest forward is on that margin. hip_ends: { -1: right end point, +1: left end point }."""
    mesh = M[level]['sacrum']
    v = mesh['v']
    reach = v[:, 2] + 0.25 * v[:, 1]                    # the front-most point, a little up
    upper = v[:, 1] > PROMONTORY[1] - 0.03             # of the upper part (the base and the alae, not the pelvic surface)
    x0, x1 = hip_ends[-1][0] + 0.001, hip_ends[1][0] - 0.001
    pts = []
    for x in np.arange(x0, x1, 0.001):
        sl = np.nonzero((np.abs(v[:, 0] - x) < 0.0012) & upper)[0]
        if len(sl):
            pts.append(v[sl[np.argmax(reach[sl])]])
    pts = np.array(pts)
    # a 7-point median of height and depth: single far points (a ridge of the base) do not pull the line
    k = 3
    med = pts.copy()
    for i in range(len(pts)):
        w = pts[max(0, i - k):i + k + 1]
        med[i, 1:] = np.median(w[:, 1:], axis=0)
    pts = med
    # the promontory itself on the line (its landmark), the line's middle point replaced by it
    mid = int(np.argmin(np.abs(pts[:, 0])))
    pts[mid] = v[nearest_vertex(mesh, PROMONTORY)]
    return pts


def arch_hip(M, marks, level, sign):
    """The pubic arch on one hip bone: the lower border of the ischiopubic ramus, from the bottom of the symphysial
    surface to the ischial tuberosity."""
    part = 'hip_bone_r' if sign < 0 else 'hip_bone_l'
    mesh = M[level][part]
    v, n = mesh['v'], mesh['n']
    mx = np.array([-1, 1, 1]) if sign > 0 else np.array([1, 1, 1])
    sym = M[level]['hip_bone_r']['v'][region_verts(M[level]['hip_bone_r'], marks['hip_bone.symphysial_surface'][level])] * mx
    start = sym[np.argmin(sym[:, 1])]
    tubs = M[level]['hip_bone_r']['v'][region_verts(M[level]['hip_bone_r'], marks['hip_bone.ischial_tuberosity'][level])] * mx
    tub = tubs[np.argmin(tubs[:, 1])]   # its lowest point
    # the lower border: normals facing down (and a little inward)
    down = np.clip(-n[:, 1], 0, 1)
    cost = 1.0 + 6.0 * (1 - down) ** 2
    path = shortest_path(mesh, nearest_vertex(mesh, start), nearest_vertex(mesh, tub), cost)
    return v[path]


def curve_points(mesh, raw):
    pts = smooth_polyline(raw, step=0.0015, rounds=8)
    lifted, _ = snap_and_lift(mesh, pts, 0.0004)
    return lifted


def auricular_front(M, marks, level):
    """The front-top corner of the right hip bone's auricular surface (the sacroiliac joint's front end)."""
    hr = M[level]['hip_bone_r']
    aur = hr['v'][region_verts(hr, marks['hip_bone.auricular_surface'][level])]
    return aur[np.argmax(aur[:, 1] + aur[:, 2])]


def brims(M, marks, level):
    """The three brim lines of one level: { part: raw points }. The sacrum's runs between the two sacroiliac joints
    (its ends: as far out as the front end of the hip bones' auricular surfaces); each hip bone's starts at the hip
    bone's point nearest the sacrum's end, so the ring is closed across each joint."""
    a = auricular_front(M, marks, level)
    ends = {-1: a, 1: a * np.array([-1, 1, 1])}
    sac = brim_sacrum(M, level, ends)
    out = {'sacrum': sac}
    for sign, part, end in ((-1, 'hip_bone_r', sac[0]), (1, 'hip_bone_l', sac[-1])):
        mesh = M[level][part]
        out[part] = brim_hip(M, marks, level, sign, joint_point=mesh['v'][nearest_vertex(mesh, end)])
    return out

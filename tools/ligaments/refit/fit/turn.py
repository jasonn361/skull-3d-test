"""turn.py level BONE KEEP PART.. | firm BONE PART X,Y,Z SHARE WIDE | lend REGION PART HOME FROM[+FROM] TO [RIDER ..] | even REGION LEVEL X,Y,Z SMOOTH WIDE PART.. | both REGION LEVEL PART.. : last touches to how ligaments go along with their bones. Only shares change (shapes/follow_REGION.npz; level and firm: the arm), no shape

    turn.py level radius_r annular_radius_r elbow_capsule_r radial_collateral_elbow_r
    turn.py firm ulna_r elbow_capsule_r -219.3,1096,-19 0.3 8
    turn.py lend lower_limb knee_capsule_r femur_r tibia_r+fibula_r patella_r oblique_popliteal_r arcuate_popliteal_r
    turn.py even lower_limb full -106,440,-6 9 15 lateral_patellar_retinaculum_r knee_capsule_r
    turn.py both lower_limb medium knee_capsule_r

level: how far the light models of a part turn with BONE is taken from the full model. The shares are worked out on every level for itself, and with the few points of a light model a wall can come out
going along with a turning bone far more than on the full one: the front of the elbow's capsule went a third of the way with the radius, sank into the joint when the forearm turned, and let the cartilage
through (74 mm2 on the medium level, none on the full one). BONE's share at each point becomes the full model's (even over WIDE), what it gives up goes to the bone the point follows beside it, and the
share of the bone above the joint stays: so the part bends as before. Close to the ligament KEEP the points stay as they were, their moves fit its own.
firm: round a place (mm, at rest) a wall goes along more with BONE, on every level: the points there give up SHARE of what the other bones have, less with the distance (a bell of this width, mm). The tip of
the ulna's coronoid process came through the front of the elbow's capsule when the elbow bent and the forearm turned at once.
lend: a wall between HOME and FROM takes its bending from a third bone, TO, where it lies on HOME's side of the joint and away from TO. The back of the knee's capsule lies on the condyles of the
femur and went a third of the way with the tibia: right when the knee bends, but when the shin turns the wall slid sideways over the condyles and their cartilage came through it (286 mm2 in one view).
The kneecap goes along when the knee bends and stays when the shin turns. So where HOME is nearer to the wall than FROM (all of it from SIDE mm nearer on) and TO is far (AWAY), each point gives what
it had of FROM's share, and TO takes it: for each share given, the share that carries the point nearest to where it went in the movements TO makes with FROM (worked out point by point between FIT;
the kneecap turns three quarters as far as the shin but slides down as well, so that comes out near one for one). HOME gets or gives the rest. The change is even along the wall (EVEN). Where it
would bring a point down to HOME's surface, lower than the point comes now in any movement of FROM (DOWN), the wall stays as it is, there and less with the distance: at the knee a few points at the
inner and outer side, where the wall lies close on the cartilage and the shin's turning never brought it down. That is looked at once: the places round them change by it, and looked at again it
takes from the wall what the turning shin needs.
RIDERs are the ligaments lying on that wall: where they lie within ON of its outer face they give and take the very shares the wall under them does, as far as they have them. So they stay on
the wall, and on each other, as they did. (Changed by the wall's rule on their own shares instead, a band that had more of the tibia than the wall under it rose off it when the knee bent, and the
tip of one band came through the band over it.)
Measured at the knee, what shows through from 26 sides in all poses, live > now: 4304 > 1265 mm2 on the full level, 2569 > 553 on the medium one; with the shin turned 2764 > 25 and 1674 > 7.
even: round a place (mm, at rest) the shares of a sheet and of the wall under it are evened over SMOOTH mm, less with the distance (a bell, WIDE mm), not where they lie on bone (HELD). Beside the outer
edge of the kneecap the shares went up and down from point to point. In the bent knee, where the kneecap comes down beside the condyle, wall and sheet were pushed into small folds there, and a fold of
the wall came through the sheet as a long strip (78 mm2 in one view, evened 18, after the raise by lift.py 3).
both: each point of the inner face takes the shares of the outer point across the wall from it (the two faces are the same net, 0.3 mm apart). The shares are worked out for each point by itself, and where
they change fast along the wall the faces came out with other ones: up to 0.5 apart on the medium knee capsule. In the bent knee the inner face stood out of the outer one there, and at the kneecap's inner
edge even out of the sheet on it (4 mm2 in one view). What one saw of it from outside at the full bend, all sides together: 4543 > 1041 mm2 on the medium model, 3496 > 1349 on the low one (that is what
one sees over the wall's edge). Points that denser.py added to the outer face alone have no partner and need none. On the full model the faces differ by 0.08 at most: left as it is.
Both faces of a wall go alike in the other four. SHAPES=<folder>: takes and writes the shape files there, for a try."""
import json, os, sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

AT = os.environ.get("SHAPES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "shapes"))
WIDE, NEAR = 2.5, (7.0, 14.0)  # mm: how even the full model's share is taken; to the first of these from KEEP nothing changes, from the second on all
SIDE, AWAY, ON = 8.0, (20.0, 35.0), (2.5, 5.0)  # lend, mm: where FROM is as near as HOME nothing changes, where HOME is nearer by this much all; nearer to TO than the first nothing changes, from the second on all; a rider's reach
EVEN = 6.0  # lend, mm: how even the change is along the wall (over a hollow of the bone, like the notch between the condyles, the place alone would change it in patches, and the wall tore there in bending)
FIT, DOWN = (0.7, 1.4), (0.3, 0.2)  # lend: between these TO's share for each share given is looked for; mm: a point the change brings nearer to HOME than the first, and lower than it comes now by the second, stays as it is
HELD = (0.3, 1.5)  # even, mm: as near to a bone as the first nothing changes, from the second on all
S, N, BONES, REGION = None, None, None, None


def use(region):
    """the shapes and shares of a region"""
    global S, N, BONES, REGION
    REGION = region
    S, N = np.load(f"{AT}/{region}.npz"), dict(np.load(f"{AT}/follow_{region}.npz"))
    BONES = json.loads(str(N["bones"]))
    return f"{AT}/follow_{region}.npz"


def step(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def read(level, part):
    """points (mm), the point of the outer face each belongs to, the normals there, and each point's shares (they are listed in another order than the shape's points)"""
    key = f"{level}|{part}"
    v, f, o = (S[f"{level}/{part}__{k}"] for k in "vfo")
    v, o = v.astype(float) * 1000, o == 1
    fo, top = f[o[f].all(1)], np.nonzero(o)[0]
    n = np.zeros_like(v)
    np.add.at(n, fo.ravel(), np.repeat(np.cross(v[fo[:, 1]] - v[fo[:, 0]], v[fo[:, 2]] - v[fo[:, 0]]), 3, axis=0))
    mate = np.where(o, np.arange(len(v)), top[cKDTree(v[top]).query(v)[1]])
    w = N[key + "|w"] / 65535.0
    x = np.zeros((len(v), len(BONES[key])))
    for j, a in enumerate((w[:, 0], w[:, 1], 1 - w.sum(1))):
        np.add.at(x, (np.arange(len(v)), N[key + "|i"][:, j].astype(int)), a)
    d, at = cKDTree(N[key + "|v"].astype(float)).query(v)
    assert d.max() < 0.03, f"{part}: its shares belong to another shape"
    return v, mate, n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None], x[at]


def write(level, part, v, was, x):
    key = f"{level}|{part}"
    by = np.abs(x - was).max(1)
    print(level, part[4:], f"{(by > 0.05).sum()} of {len(v)} points go otherwise, by a share of {by.max():.2f} at most")
    x = x[cKDTree(v).query(N[key + "|v"].astype(float))[1]]
    i = np.argsort(-x, axis=1, kind="stable")[:, :3]
    w = np.round(np.take_along_axis(x, i, 1)[:, :2] * 65535).astype(int)
    w[:, 1] = np.minimum(w[:, 1], 65535 - w[:, 0])
    N[key + "|i"], N[key + "|w"] = i.astype(N[key + "|i"].dtype), w.astype(N[key + "|w"].dtype)


def level(bone, keep, *parts):
    for part in ("lig." + p for p in parts):
        V, up, M, full = read("full", part)
        O = np.unique(up)
        for lv in ("medium", "low"):
            names = BONES[f"{lv}|{part}"]
            assert names == BONES[f"full|{part}"] and len(names) == 3, f"{part}: three bones, the same on every level"
            b, first = names.index(bone), 0  # (the bone above the joint is listed first)
            v, mate, n, was = read(lv, part)
            top = np.unique(mate)
            w = np.exp(-0.5 * (np.linalg.norm(v[top][:, None] - V[O][None], axis=2) / WIDE) ** 2) * np.maximum(n[top] @ M[O].T, 0) ** 4 + 1e-12
            new = was[:, b].copy()
            new[top] = (w @ full[O, b]) / w.sum(1)
            near = trimesh.Trimesh(S[f"{lv}/lig.{keep}__v"] * 1000.0, S[f"{lv}/lig.{keep}__f"], process=False)
            q = np.clip((trimesh.proximity.closest_point(near, v)[1] - NEAR[0]) / (NEAR[1] - NEAR[0]), 0, 1)
            new = was[:, b] + (np.minimum(new[mate], 1 - was[:, first]) - was[:, b]) * q * q * (3 - 2 * q)
            x = was.copy()
            x[:, b], x[:, 3 - b - first] = new, 1 - was[:, first] - new
            write(lv, part, v, was, x)


def firm(bone, part, place, share, wide):
    part, c = "lig." + part, np.array([float(x) for x in place.split(",")])
    for lv in ("full", "medium", "low"):
        v, mate, _, was = read(lv, part)
        g = (float(share) * np.exp(-0.5 * (np.linalg.norm(v - c, axis=1) / float(wide)) ** 2))[mate]
        x = was * (1 - g)[:, None]
        x[:, BONES[f"{lv}|{part}"].index(bone)] += g
        write(lv, part, v, was, x)


def lend(part, home, frm, to, *riders):
    import follow as F
    import follow_region as R
    from eng import Solid

    part, frm = "lig." + part, frm.split("+")
    mv, still = F.Moves(R.ROOT + "/content/joints.json"), np.eye(4)
    same = lambda a, b: np.abs(a - b).max() < 1e-9
    moves = [mv.bones(*x) for x in dict.fromkeys(tuple(x) for g in R.GROUPS[REGION].values() for x in g[1])]
    moves = [o for o in moves if not all(same(o.get(b, still), o.get(home, still)) for b in frm)]  # the movements of FROM against HOME,
    along = [o for o in moves if not same(o.get(to, still), o.get(home, still))]  # and those of them that TO makes as well
    for lv in ("full", "medium", "low"):
        B, C = R.bones(lv)
        solid = lambda bs: Solid([(np.asarray(x[0], float), np.asarray(x[1], np.int64)) for b in bs for x in [B[b], *C.get(b, [])]])
        places = [solid(bs) for bs in ([home], frm, [to])]
        key = f"{lv}|{part}"
        v, mate, _, was = read(lv, part)
        names = BONES[key]
        if to not in names:
            names.append(to)
            was = np.c_[was, np.zeros(len(was))]
        h, t, fs = names.index(home), names.index(to), [names.index(b) for b in frm if b in names]
        top = np.unique(mate)
        back = np.searchsorted(top, mate)
        posed = lambda x, o: F.pose(v[top], x[top], np.array([F.dq(o.get(b, still)) for b in names]))

        def given(c, k, own=None):
            """the shares once each point has given the part c of what it had of FROM, TO taking k for each share given and HOME the rest"""
            x = was.copy()
            for b in fs:
                give = was[:, b] * c
                if own is not None:  # (HOME cannot make up for more than it has: more than that only where the point itself lies on HOME's side, a wall on FROM must not fall behind FROM)
                    even = np.where(k > 1, x[:, h] / np.maximum(k - 1, 1e-9), np.inf)
                    give = np.minimum(give, even + own * np.maximum(give - even, 0))
                more = np.minimum(k * give, x[:, h] + give)
                x[:, b] -= give
                x[:, t] += more
                x[:, h] += give - more
            return x

        def lowest(x):
            """how high each point of the outer face stands over HOME, with its cartilage, where it comes nearest to it in the movements of FROM"""
            low = np.full(len(top), np.inf)
            for o in moves:
                M = np.linalg.inv(o.get(home, still))
                low = np.minimum(low, places[0].sd(posed(x, o) @ M[:3, :3].T + M[:3, 3])[0])
            return low

        dh, df, dt = (np.abs(s.sd(v[top])[0]) for s in places)
        own = step((dt - AWAY[0]) / (AWAY[1] - AWAY[0])) * step((df - dh) / SIDE)
        wall = cKDTree(v[top])
        near = wall.sparse_distance_matrix(wall, 3 * EVEN, output_type="coo_matrix").tocsr()
        near.data = np.exp(-0.5 * (near.data / EVEN) ** 2)
        near.setdiag(1.0)
        c = (near @ own) / np.asarray(near.sum(1)).ravel()
        # TO's share for each share given: the one that carries the point nearest to where it went, in the movements TO makes with FROM
        old, k, err = [posed(was, o) for o in along], np.ones(len(top)), np.full(len(top), np.inf)
        for q in np.linspace(*FIT, 15):
            x = given(c[back], np.full(len(v), q))
            e = np.max([np.linalg.norm(posed(x, o) - p, axis=1) for o, p in zip(along, old)], 0)
            k, err = np.where(e < err, q, k), np.minimum(e, err)
        g = was[top][:, fs].sum(1) * c + 1e-9
        k = (near @ (k * g)) / (near @ g)
        x = given(c[back], k[back], own[back])
        # where that would bring a point down to HOME's surface, lower than it comes now: there, and less with the distance, the wall stays as it is
        now, then = lowest(was), lowest(x)
        hurt = step((DOWN[0] - then) / DOWN[0]) * step((now - then) / DOWN[1])
        keep = 1 - np.asarray(near.multiply(hurt[None]).max(1).todense()).ravel()
        x = given((c * keep)[back], k[back], own[back])
        print(lv, part[4:], f"{to} takes {np.percentile(k, 10):.2f} to {np.percentile(k, 90):.2f} for each share given (the middle {np.median(k):.2f}); {(hurt > 0.5).sum()} points would come down to {home}, round them {(keep < 0.5).sum()} stay more than half as they are")
        write(lv, part, v, was, x)
        f = S[f"{lv}/{part}__f"].astype(np.int64)
        face, change = Solid([(v, f[np.isin(f, top).all(1)])]), x - was  # (the wall's outer face, and what each of its points gave and took)
        for rider in ("lig." + r for r in riders):
            key = f"{lv}|{rider}"
            v, mate, _, was = read(lv, rider)
            for b in names:
                if b not in BONES[key]:
                    BONES[key].append(b)
                    was = np.c_[was, np.zeros(len(was))]
            up = np.unique(mate)
            far, i, at = face.near(v[up])
            a, b, c3 = (face.v[face.f[i, j]] for j in range(3))
            w = np.stack([np.linalg.norm(np.cross(q - at, r - at), axis=1) for q, r in ((b, c3), (c3, a), (a, b))], 1)
            d = np.zeros((len(up), len(BONES[key])))
            d[:, [BONES[key].index(b) for b in names]] = np.einsum("ij,ijk->ik", w / w.sum(1)[:, None], change[face.f[i]]) * (1 - step((far - ON[0]) / (ON[1] - ON[0])))[:, None]
            d *= np.where(d < 0, was[up] / np.maximum(-d, 1e-12), 1).min(1).clip(0, 1)[:, None]  # (as far as it has the shares to give)
            x = np.maximum(was + d[np.searchsorted(up, mate)], 0)
            write(lv, rider, v, was, x / x.sum(1)[:, None])
    N["bones"] = np.array(json.dumps(BONES))


def even(lv, place, smooth, wide, *parts):
    import follow_region as R
    from eng import Solid

    c = np.array([float(x) for x in place.split(",")])
    bones = [(np.asarray(v, float), np.asarray(f, np.int64)) for v, f in R.bones(lv)[0].values()]
    bones = Solid([x for x in bones if np.linalg.norm(x[0] - c, axis=1).min() < 4 * float(wide)])
    for part in ("lig." + p for p in parts):
        v, mate, n, was = read(lv, part)
        top = np.unique(mate)
        back = np.searchsorted(top, mate)
        w = np.exp(-((np.linalg.norm(v[top][:, None] - v[top][None], axis=2) / float(smooth)) ** 2)) * np.clip(n[top] @ n[top].T, 0, 1) ** 2
        off = np.full(len(top), np.inf)
        np.minimum.at(off, back, bones.sd(v)[0])
        k = np.exp(-((np.linalg.norm(v[top] - c, axis=1) / float(wide)) ** 2)) * step((off - HELD[0]) / (HELD[1] - HELD[0]))
        x = np.maximum(was + (((w @ was[top]) / w.sum(1)[:, None] - was[top]) * k[:, None])[back], 0)
        write(lv, part, v, was, x / x.sum(1)[:, None])


def both(lv, *parts):
    from scipy.spatial import cKDTree

    for part in ("lig." + p for p in parts):
        v, _, _, was = read(lv, part)
        f, o = S[f"{lv}/{part}__f"].astype(np.int64), S[f"{lv}/{part}__o"] == 1
        i, j, inner = np.nonzero(~o)[0], np.nonzero(o)[0], f[(~o[f]).all(1)]
        near = j[cKDTree(v[j]).query(v[i], k=4)[1]]  # the wall's two faces are the same net: every inner point has one outer point across from it
        net, pair = {tuple(t) for t in np.sort(f[o[f].all(1)], axis=1).tolist()}, np.full(len(v), -1)
        pair[i] = near[:, 0]
        for _ in range(3):  # (where the wall lies in a fold the nearest point can belong to the next layer: the one that gives the same triangles)
            for a in np.nonzero(np.bincount(near[:, 0], minlength=len(v))[pair[i]] > 1)[0]:
                fan = inner[(inner == i[a]).any(1)]
                same = [sum(tuple(sorted(c if x == i[a] else pair[x] for x in t)) in net for t in fan.tolist()) for c in near[a]]
                pair[i[a]] = near[a][int(np.argmax(same))]
        x = was.copy()
        x[i] = was[pair[i]]
        write(lv, part, v, was, x)


if __name__ == "__main__":
    own = sys.argv[1] in ("lend", "even", "both")  # (these name the region)
    to = use(sys.argv[2] if own else "upper_limb")
    {"level": level, "firm": firm, "lend": lend, "even": even, "both": both}[sys.argv[1]](*sys.argv[3 if own else 2 :])
    np.savez_compressed(to, **N)

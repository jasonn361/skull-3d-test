"""place.py : the source ligaments of the arm go along with the wrist that was set right (tools/wrist: README.md, moved.py).
The source atlas, and the release whose models REFIT_SOURCE holds, have the hand 5 to 9 mm too far toward the little finger. carried(P) takes the places of a source ligament along: every bone carries what lies near it
by the shift of its middle, without its turn, so that what lies on the palm side of a wrist bone stays on the palm side; the forearm keeps its place, the hand goes as one piece. raws.py calls it.
python place.py OUT [IN]   the joint cartilage that needs room (IN, else REFIT_ROOM: *_cartilage_wanted_<level>.glb), every sheet moved with its bone > OUT (once only)"""

import os, sys, json, struct
import numpy as np, igl
from paths import REPO, SOURCE

sys.path.insert(0, os.path.join(REPO, "tools", "wrist"))
STAY = {f"lig.{k}_r" for k in ("distal_radioulnar_disc", "dorsal_radioulnar", "palmar_radioulnar")}  # between radius and ulna
LEFT_BEHIND, POWER, LEAST = 0.6, 3.0, 0.01  # mm added to every distance; how fast a bone lets go; smaller shares are none


def right(root=REPO):
    """whether the arm's bones of this checkout stand in their right place"""
    try:
        import moved
    except ImportError:  # (a checkout from before the correction)
        return False
    return moved.is_set_right(f"{root}/models/upper_limb/upper_limb_full.glb")


_bones = {}


def old_bones():
    """name of the group that moves as one: points, triangles (mm) in the old place, its shift"""
    if not _bones:
        import geo, moved

        A = geo.glb(f"{SOURCE}/models/upper_limb/upper_limb_full.glb")
        G = {}
        for k in A:
            b = k[:-2]
            g = b if b in moved.NEAR else "forearm" if b in moved.FOREARM else "hand"
            G.setdefault(g, []).append(A[k])
        for g, x in G.items():
            n = np.cumsum([0] + [len(v) for v, _ in x])
            shift = moved.NEAR[g][2] if g in moved.NEAR else (0, 0, 0) if g == "forearm" else moved.HAND
            _bones[g] = (np.vstack([np.asarray(v, float) for v, _ in x]), np.vstack([np.asarray(f, np.int64) + i for (_, f), i in zip(x, n)]), np.array(shift, float))
    return _bones


def carried(P):
    P = np.asarray(P, float)
    B = old_bones()
    d = np.array([np.sqrt(np.maximum(igl.point_mesh_squared_distance(P, v, f)[0], 0)) for v, f, _ in B.values()])
    w = 1 / (d + LEFT_BEHIND) ** POWER
    w = np.maximum(w / w.sum(0) - LEAST, 0)
    return P + (w / w.sum(0)).T @ np.array([s for _, _, s in B.values()])


def write(path, parts):
    """parts: name: (points in mm, triangles) > a plain .glb (metres)"""
    J = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=list(range(len(parts))))], nodes=[], meshes=[], accessors=[], bufferViews=[], buffers=[])
    buf = b""
    for i, (k, (v, f)) in enumerate(parts.items()):
        v, f = np.asarray(v, float) / 1000, np.asarray(f)
        a, b = v.astype("<f4").tobytes(), f.astype("<u4").tobytes()
        J["bufferViews"] += [dict(buffer=0, byteOffset=len(buf), byteLength=len(a)), dict(buffer=0, byteOffset=len(buf) + len(a), byteLength=len(b))]
        J["accessors"] += [
            dict(bufferView=2 * i, componentType=5126, count=len(v), type="VEC3", min=v.min(0).tolist(), max=v.max(0).tolist()),
            dict(bufferView=2 * i + 1, componentType=5125, count=f.size, type="SCALAR"),
        ]
        J["meshes"].append(dict(primitives=[dict(attributes=dict(POSITION=2 * i), indices=2 * i + 1)]))
        J["nodes"].append(dict(name=k, mesh=i))
        buf += a + b
    J["buffers"] = [dict(byteLength=len(buf))]
    j = json.dumps(J).encode()
    j += b" " * (-len(j) % 4)
    open(path, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(buf)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(buf), b"BIN\0") + buf)


def sheets(parts):
    """thin sheets that lie on the arm's bones in the old place: each piece goes with the bone it lies on, turn and all"""
    import geo, eng, moved

    A = {k: v for k, v in geo.glb(f"{SOURCE}/models/upper_limb/upper_limb_full.glb").items()}
    out = {}
    for k, (v, f) in parts.items():
        v, f = np.asarray(v, float).copy(), np.asarray(f, np.int64)
        w, g = geo.weld(v, f)
        lb = eng.bodies(len(w), g)
        from scipy.spatial import cKDTree

        at = lb[cKDTree(w).query(v)[1]]
        for i in np.unique(at):
            q = at == i
            m = v[q][:: max(1, q.sum() // 40)]
            b = min(A, key=lambda a: np.median(igl.point_mesh_squared_distance(m, np.asarray(A[a][0], float), np.asarray(A[a][1], np.int64))[0]))
            v[q] = moved.moved(v[q] / 1000, b) * 1000
        out[k] = (v, f)
    return out


if __name__ == "__main__":
    import geo
    from paths import ROOM

    out, src = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ROOM
    os.makedirs(out, exist_ok=True)
    assert os.path.abspath(out) != os.path.abspath(src), "into a folder of its own: every place may be moved once only"
    for lv in ("full", "medium", "low"):
        X = geo.glb(f"{src}/upper_limb_cartilage_wanted_{lv}.glb")
        write(f"{out}/upper_limb_cartilage_wanted_{lv}.glb", sheets(X))
        print(lv, len(X), "sheets moved with their bones")

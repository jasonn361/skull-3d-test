"""Loads the app's own models (world coordinates, metres -> mm) for the overlap work."""

import glob
import json, struct, numpy as np, os


def glb(path):
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20 : 20 + n])
    o = 20 + n
    bl = struct.unpack("<I", b[o : o + 4])[0]
    buf = b[o + 8 : o + 8 + bl]
    T = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
    C = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def acc(i):
        a = j["accessors"][i]
        v = j["bufferViews"][a["bufferView"]]
        t = T[a["componentType"]]
        c = C[a["type"]]
        off = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        st = v.get("byteStride") or 0
        sz = np.dtype(t).itemsize * c
        if st and st != sz:
            r = np.lib.stride_tricks.as_strided(np.frombuffer(buf, np.uint8, offset=off), (a["count"], sz), (st, 1)).copy()
            r = r.view(t).reshape(a["count"], c)
        else:
            r = np.frombuffer(buf, t, a["count"] * c, off).reshape(a["count"], c)
        if a.get("normalized"):
            r = r.astype(np.float64) / np.iinfo(t).max
        return r

    out = {}
    for nd in j["nodes"]:
        if "mesh" not in nd:
            continue
        V, F, base = [], [], 0
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            v = acc(p["attributes"]["POSITION"]).astype(np.float64)
            f = acc(p["indices"]).astype(np.int64).reshape(-1, 3)
            V.append(v)
            F.append(f + base)
            base += len(v)
        v = np.vstack(V)
        s = np.array(nd.get("scale", [1, 1, 1]))
        t = np.array(nd.get("translation", [0, 0, 0]))
        assert "rotation" not in nd and "matrix" not in nd
        out[nd["name"]] = ((v * s + t) * 1000.0, np.vstack(F))
    return out


from paths import SOURCE as ROOT, REPO  # noqa: E402

FILES = {"skull": "models/skull_%s.glb"}


def region(r, level="full", root=None):
    import glob

    root = root or ROOT
    if r == "upper_limb" and root == ROOT != REPO:
        import place

        root = REPO if place.right() else root  # (the wrist and the hand were set right after the release the sources are read from: the bones as they stand now)
    if r == "skull":
        return glb(f"{root}/models/skull_{level}.glb")
    fs = [f for f in glob.glob(f"{root}/models/{r}/*_{level}.glb") if not f.endswith(".mo.glb")]
    assert len(fs) == 1, fs
    return glb(fs[0])


def weld(v, f, tol=1e-3):
    k = np.round(v / tol).astype(np.int64)
    u, i, inv = np.unique(k, axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    g = inv[f]
    g = g[(g[:, 0] != g[:, 1]) & (g[:, 1] != g[:, 2]) & (g[:, 0] != g[:, 2])]
    return v[i], g

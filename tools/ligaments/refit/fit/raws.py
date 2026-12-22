"""raw source meshes, as used (cleaned): R(region) -> {id: dict(v mm, f, cap: faces added to close the mesh)}"""

from paths import BUILD
import numpy as np, trimesh

D = {
    "lower_limb": "ligaments_build",
    "upper_limb": "upper_limb_ligaments_build",
    "vertebral_column": "vertebral_column_ligaments_build",
    "thorax": "thorax_ligaments_build",
    "pelvis": "pelvis_ligaments_build",
    "skull": "skull_ligaments_build",
}


def raw(r):
    z = np.load(f"{BUILD}/{D[r]}/raw.npz")
    return {k[:-3]: (z[k] * 1000.0, z[k[:-3] + "__f"].astype(np.int64)) for k in z.files if k.endswith("__v")}


if __name__ == "__main__":
    for r in D:
        R = raw(r)
        row = []
        for k, (v, f) in R.items():
            e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
            _, c = np.unique(e, axis=0, return_counts=True)
            m = trimesh.Trimesh(v, f, process=False)
            nb = len(trimesh.graph.connected_components(m.edges, min_len=1))
            if (c == 1).any() or (c > 2).any():
                row.append(f"{k[4:]} f{len(f)} open{(c==1).sum()} nm{(c>2).sum()} b{nb}")
        print(r, len(R), "|", " ; ".join(row))

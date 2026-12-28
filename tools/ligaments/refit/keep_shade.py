"""keep_shade.py FILE.glb REV : after a model was built again, every part whose shape is the same as in REV gets REV's baked shading back, byte for byte.

The bake (tools/muscles/bake.py) draws its rays from one row of random numbers, part after part: with a few more points in one part every part after it gets another grain (2 % at most). Nothing to see, but then
all parts of the model differ from the live ones, and a comparison (what did this change touch?) says nothing any more. A part with other points, triangles or shares keeps its new shading. Run it for
each level that was built:
    for l in full medium low; do python3 tools/ligaments/refit/keep_shade.py models/lower_limb_ligaments/ligaments_$l.glb origin/main; done"""
import json
import struct
import subprocess
import sys

BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
SHADE = ("COLOR_0", "_AUX")


def table(b):
    """part -> list -> from which byte to which it lies in the file"""
    n = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20 : 20 + n])
    out = {}
    for x in j["nodes"]:
        if "mesh" not in x:
            continue
        p = j["meshes"][x["mesh"]]["primitives"][0]
        out[x["name"]] = o = {}
        for q, i in {**p["attributes"], "triangles": p["indices"]}.items():
            a = j["accessors"][i]
            v, one = j["bufferViews"][a["bufferView"]], WIDTH[a["type"]] * BYTES[a["componentType"]]
            assert v.get("byteStride", one) == one, f"{x['name']} {q}: lists that lie in one another are not read here"
            s = 28 + n + v.get("byteOffset", 0) + a.get("byteOffset", 0)
            o[q] = slice(s, s + a["count"] * one)
    return out


if __name__ == "__main__":
    path, rev = sys.argv[1:3]
    new, old = bytearray(open(path, "rb").read()), subprocess.run(["git", "show", f"{rev}:{path}"], capture_output=True, check=True).stdout
    A, B, kept, own = table(new), table(old), 0, []
    for k, a in A.items():
        b = B.get(k, {})
        if a.keys() != b.keys() or any(a[q].stop - a[q].start != b[q].stop - b[q].start for q in a) or any(new[a[q]] != old[b[q]] for q in a if q not in SHADE):
            own.append(k)
            continue
        for q in SHADE:
            if q in a:
                new[a[q]] = old[b[q]]
        kept += 1
    open(path, "wb").write(new)
    print(f"{path}: {kept} of {len(A)} parts have their old shading; {len(own)} keep the new one: {', '.join(own)[:600]}")

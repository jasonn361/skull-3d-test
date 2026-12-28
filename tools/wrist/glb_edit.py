# A GLB opened to change numbers in it where they stand: everything else in the file (order, triangles, names) stays as it is.
import json
import struct

import numpy as np

TYPE = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDE = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


class Glb:
    def __init__(self, path):
        self.path = path
        b = open(path, 'rb').read()
        n = struct.unpack('<I', b[12:16])[0]
        self.j = json.loads(b[20:20 + n])
        self.bin = bytearray(b[28 + n:28 + n + struct.unpack('<I', b[20 + n:24 + n])[0]])

    def view(self, i):
        """an accessor's numbers (rows x columns), to be read and written in place"""
        a = self.j['accessors'][i]
        v = self.j['bufferViews'][a['bufferView']]
        t = np.dtype(TYPE[a['componentType']])
        w = WIDE[a['type']]
        at = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        step = v.get('byteStride') or w * t.itemsize
        return np.ndarray((a['count'], w), t, self.bin, at, (step, t.itemsize))

    def parts(self):
        """name -> { attribute: numbers in place, 'tri': triangles, 'acc': the attributes' accessors }"""
        out = {}
        for n in self.j['nodes']:
            if 'mesh' not in n:
                continue
            p = self.j['meshes'][n['mesh']]['primitives'][0]
            out[n['name']] = {**{k: self.view(i) for k, i in p['attributes'].items()}, 'tri': self.view(p['indices']).reshape(-1, 3), 'acc': p['attributes']}
        return out

    def bounds(self):
        """the boxes the file keeps of its places, made again"""
        for a in self.j['accessors']:
            if 'min' in a and 'max' in a:
                x = self.view(self.j['accessors'].index(a))
                a['min'], a['max'] = [float(q) for q in x.min(0)], [float(q) for q in x.max(0)]

    def save(self, path=None):
        t = json.dumps(self.j, ensure_ascii=False, separators=(',', ':')).encode()
        t += b' ' * (-len(t) % 4)
        b = bytes(self.bin) + b'\0' * (-len(self.bin) % 4)
        with open(path or self.path, 'wb') as f:
            f.write(struct.pack('<4sII', b'glTF', 2, 28 + len(t) + len(b)) + struct.pack('<I4s', len(t), b'JSON') + t + struct.pack('<I4s', len(b), b'BIN\0') + b)

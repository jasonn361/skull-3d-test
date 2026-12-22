"""Borders read from the app's own models (tools/organs): where the neck parts of the trachea and oesophagus end
and their chest parts begin, and where both tubes start under the larynx.

  inlet plane   the superior thoracic aperture: through the front upper edge of the body of T1 and the jugular
                notch of the manubrium, level from side to side (it slopes down toward the front). A tube's
                piece above it is its neck part (shown with the head and neck), the piece below its chest part.
  cricoid       the oesophagus starts at the lower border of the cricoid cartilage; the trachea starts under the
                cricotracheal ligament (the lower end of that ligament in models/larynx_ligaments)."""
import os, json
import numpy as np
import trimesh

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def _geom(path, part):
    g = trimesh.load(os.path.join(ROOT, path), process=False).geometry[part]
    return np.asarray(g.vertices, dtype=np.float64)


def inlet_plane():
    """(point, unit normal toward the head) of the superior thoracic aperture"""
    t1 = _geom('models/vertebral_column/vertebral_column_full.glb', 'vertebra_t1')
    front = t1[(t1[:, 2] > t1[:, 2].max() - 0.004) & (np.abs(t1[:, 0]) < 0.012)]
    a = front[front[:, 1].argmax()]
    man = _geom('models/thorax/thorax_full.glb', 'manubrium')
    mid = man[np.abs(man[:, 0]) < 0.004]
    b = mid[mid[:, 1].argmax()]
    a = np.array([0.0, a[1], a[2]]); b = np.array([0.0, b[1], b[2]])
    n = np.cross([1.0, 0.0, 0.0], b - a)
    n /= np.linalg.norm(n)
    if n[1] < 0:
        n = -n
    return a, n, b


def _part_bbox(manifest, part):
    m = json.load(open(os.path.join(ROOT, manifest), encoding='utf-8'))
    return next(p['bbox'] for p in m['parts'] if p['id'] == part)


def cricoid_lower():
    return _part_bbox('models/larynx_cartilages/manifest.json', 'larynx.cricoid_cartilage')['min'][1]


def trachea_top():
    return _part_bbox('models/larynx_ligaments/manifest.json', 'lig.cricotracheal')['min'][1]


if __name__ == '__main__':
    a, n, b = inlet_plane()
    print('inlet plane: T1 edge', a.round(4).tolist(), 'jugular notch', b.round(4).tolist(), 'normal', n.round(3).tolist(),
          '| slope deg', round(float(np.degrees(np.arctan2(-n[2], n[1]))), 1))
    print('cricoid lower border y', cricoid_lower(), '| trachea top y', trachea_top())
    for z in (0.0, 0.005, 0.01, 0.015):
        print('  plane height at z', z, round(float(a[1] - n[2] * (z - a[2]) / n[1]), 4))

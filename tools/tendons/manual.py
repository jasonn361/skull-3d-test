"""Pale tendons: marks that do not come from the source model's 'Tendon' faces.
WHOLE: part ids (without _r/_l) that are tendon or aponeurosis all over.
RULES: part id (without _r/_l) -> f(points, normals, source mark, part id, region) -> mark per vertex (1 = tendon).
Every rule names the textbook figure its border follows. App coordinates: y up, z forward, right side = -x (metres)."""
import json, os
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
WHOLE = {'rectus_sheath'}
WHOLE = {'muscle.' + w for w in WHOLE}


def _bands():
    m = json.load(open(os.path.join(ROOT, 'models', 'thorax_muscles', 'manifest.json')))
    return (m.get('intersections') or {}).get('bands_y') or []


def rectus_abdominis(p, n, src, pid, region):
    """The model's own tendon faces at the two ends; between them the three tendinous intersections sit in the
    grooves carved by tools/trunk_muscles/intersections.py (levels from Gray's / Kenhub: xiphoid tip, umbilicus,
    midway), on the front of the muscle only (they are fused to the front of the sheath and seldom go right through)."""
    b = _bands()
    if not b:
        return src
    S = 0.006
    t = np.where((p[:, 1] > max(b) + 0.0045 + S) | (p[:, 1] < min(b) - 0.06), src, 0.0)
    for y in b:
        band = np.clip(0.5 + (0.0045 - np.abs(p[:, 1] - y)) / (2 * S), 0, 1) * np.clip(0.5 + (n[:, 2] - 0.2) / 0.4, 0, 1)
        t = np.maximum(t, band)
    return t


RULES = {}    # (rectus abdominis: the model's own tendon faces are its sculpted intersections; rectus_abdominis() above is unused)


def oblique_border(p):
    """Signed distance (metres, + on the aponeurosis) to the line where the flat muscles' fleshy fibres end.
    External oblique: the fibres become aponeurotic at about the midclavicular line and form the front of the rectus
    sheath (Gray's, as quoted by Wikipedia "Abdominal external oblique muscle"); each flat muscle forms its aponeurosis
    anteromedially, over the rectus (TeachMeAnatomy "The anterolateral abdominal wall"). Below the level of the anterior
    superior iliac spine the sheet is aponeurosis only (its lower edge is the inguinal ligament)."""
    ax = np.abs(p[:, 0]); y = p[:, 1]
    # the vertical border at about the midclavicular line, turning out to the anterior superior iliac spine in a curve
    X = 0.09 + 0.034 * np.clip((1.03 - y) / 0.08, 0, 1) ** 2
    d = np.maximum(X - ax, 0.95 - y)
    return np.minimum(d, np.minimum(p[:, 2] - 0.02, 1.25 - y))


def _oblique_aponeurosis(p, n, src, pid, region):
    return np.clip(0.5 + oblique_border(p) / (2 * 0.02), 0, 1)


RULES['muscle.external_oblique'] = _oblique_aponeurosis
RULES['muscle.internal_oblique'] = _oblique_aponeurosis
# transversus abdominis: its aponeurosis too lies anteromedially (TeachMeAnatomy, same page; Gray's: the fibres end in an
# aponeurosis towards the linea semilunaris); below the arcuate line it passes in front of the rectus, as the model shows
RULES['muscle.transversus_abdominis'] = _oblique_aponeurosis

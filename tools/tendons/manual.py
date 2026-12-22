"""Pale tendons: marks that do not come from the source model's 'Tendon' faces.
WHOLE: part ids (without _r/_l) that are tendon or aponeurosis all over.
RULES: part id (without _r/_l) -> f(points, normals, source mark, part id, region) -> mark per vertex (1 = tendon).
Every rule names the textbook figure its border follows. App coordinates: y up, z forward, right side = -x (metres)."""
import json, os
import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
WHOLE = {'rectus_sheath'}
WHOLE = {'muscle.' + w for w in WHOLE}


RECTUS_TOP = 1.19    # above the highest tendinous intersection (the model's own, at y 1.145)


def rectus_abdominis(p, n, src, pid, region):
    """The model's own tendon faces (its three sculpted tendinous intersections and the tendon at the pubis). Above the
    highest intersection the source marks loose patches of tendon on the slips to the costal cartilages; textbook
    figures (OpenStax "Major muscles of the body", Gray's fig. of the rectus) draw the muscle red up to its insertion,
    so the patches are left out there."""
    return src * np.clip((RECTUS_TOP + 0.01 - p[:, 1]) / 0.02, 0, 1)


RULES = {'muscle.rectus_abdominis': rectus_abdominis}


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

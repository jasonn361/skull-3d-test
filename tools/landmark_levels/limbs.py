"""Landmarks of the limb bones that were painted as a patch round one point, or came out in scraps: arm.py and leg.py hold the
rules bone by bone, shafts.py those for the borders and surfaces of the long bones. What hand and foot have in common stands here: the body of a small bone is what lies between its base and
its head, with nothing left bare (GA: Gray's Anatomy, 1918; OS: OpenStax, Anatomy and Physiology 2e, chapter 8)."""
import os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arm, leg, shafts  # noqa: E401, E402
from solid import Solid  # noqa: E402

SMALL = r'(proximal_|middle_|distal_)?(phalanx(_hand)?|metacarpal|metatarsal)_\d'
RULES = {arm.PAGE: {**arm.RULES, **shafts.ARM}, leg.PAGE: {**leg.RULES, **shafts.LEG}}
WIDTHS = {**leg.WIDTHS, **shafts.WIDTHS}
ONLY = {'space.popliteal_fossa': 'femur_r', 'joint.inferior_tibiofibular': 'fibula_r', 'joint.elbow': 'radius_r', 'joint.proximal_radioulnar': 'radius_r'}      # (the other bones' areas of these come from the joint surfaces)


def small_body(V, have):
    tuft = have('tuberosity') if V.name.startswith('distal') else False
    return V.tidy(~(have('base', 'head') | tuft), piece=5e-6, hole=1e-5), 0.0005


def rule_of(rid, at):
    k, _, part = at.partition('@')
    if rid not in RULES or ONLY.get(k, part) != part:
        return None
    return small_body if re.fullmatch(SMALL + r'\.body', k) else RULES[rid].get(k)


def asked(rid, at):
    return rule_of(rid, at) is not None


def shapes(part, ids, marks, rid):
    """(The bone, {id: (the points that make the landmark, how far its border is evened out)})."""
    V = Solid.of(rid, part); V.name = base = part[:-2]; new = {}

    def have(*names, of=V):
        """Which points lie in these landmarks as they are (or as they were just painted)."""
        out = np.zeros(len(of.p), bool)
        for k in (n if '@' in n else f'{base}.{n}' for n in names):
            if k in new and new[k][1] is not None:
                out |= new[k][0]
            elif 't' in marks.get(k, {}).get('full', {}):       # (a line has no ground of its own)
                out |= of.painted(marks[k]['full'])
        return out
    for at in sorted(ids):
        rule = rule_of(rid, at); new[at] = rule(V, have, part) if rid == arm.PAGE and at.startswith('space.') else rule(V, have)
    return V, new

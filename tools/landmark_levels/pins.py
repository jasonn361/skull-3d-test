"""A landmark's pin and the places of its name lie on its own painted area.

The tool that paints an area sets them. But where a part was moved or drawn anew and its landmarks were carried along by
place, one can end up beside its area: on the next bone of the finger, or where a ligament was before. This step puts every
pin and every name that lies further than AWAY from the area back on it: on the middle of the piece of it that is nearest.

Let be: what is drawn as a line, as dots or along a tube (their pins are points of their own) and the places that vary from
person to person (typical_area: drawn from patches of their own).

Run after levels.py, and after a part was moved, on all pages or on those named:
    /tmp/bvenv/bin/python tools/landmark_levels/pins.py [--check] ["upper_limb_ligaments "]     (--check: writes nothing)"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import levels  # noqa: E402
from levels import B, P, np  # noqa: E402

AWAY = 0.0015       # m: a pin or a name this far from its area lies beside it


def put_back(l, mark, model):
    """(the landmark's record, its area) with what lay beside the area put back on it, and how far off it was (m). l: the
    record, model: the page whose model has its part."""
    part = B.meshes(model, 'full')[l['part']]; g = P.stored(mark['full'], part['f'])
    if not (g < 0).any():
        return l, mark, 0
    now = P.Painted(part, g); off = lambda p: float(now.tree.query(p[:3])[0]); far = max(map(off, [l['p'], *mark['a']]))      # noqa: E731
    if far > AWAY:
        l, names = dict(l), [s if off(s) <= AWAY else sum(now.middle(s[:3]), []) for s in mark['a']]
        mark = {**mark, 'a': [s for i, s in enumerate(names) if s not in names[:i]]}
        if off(l['p']) > AWAY:
            P.pin(l, now, model, l['part'])
    return l, mark, far


def main(check=False, only=('',)):
    n = 0
    for rid, landmarks, _ in levels.pages():
        page = None; new = {}
        for l in landmarks:
            if not any(o in f'{rid} {l["id"]}' for o in only) or 'curve' in l:
                continue
            page = page or P.Page(rid); mark = page.marks.get(l['id'], {}); full = mark.get('full', {})
            model = rid if l['part'] in B.meshes(rid, 'full') else B.bone_home(l['part'])
            if 't' not in full or 'tube' in full or mark.get('typical_area') or model is None:
                continue
            record, area, far = put_back(l, mark, model)
            if far > AWAY:
                new[l['id']] = record, area; print(f'{rid} {l["id"]}: {far * 1e3:.1f} mm beside its area')
        if new and not check:
            page.write(new)
        n += len(new)
    print(f'{n} landmarks with a pin or a name beside their area' + ('' if check or not n else ', put back on it'))
    return n


if __name__ == '__main__':
    flags = sys.argv[1:]; check = '--check' in flags; n = main(check, [a for a in flags if not a.startswith('--')] or [''])
    sys.exit(1 if check and n else 0)

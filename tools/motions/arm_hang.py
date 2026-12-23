"""The arms go with the trunk, and hang down (2026-12-21; 2026-12-22 also forwards, and the left arm).

When the trunk bends the arms are not held to it: they hang. That is how side bending is measured in the clinic: the
distance the middle fingertip slides down the lateral thigh (BASMI "lateral spinal flexion", ASAS handbook; GPnotebook
"Clinical examination of the spine: movement and measurement"), and forward bending the same way, by how far the hanging
fingertips stay from the floor (Physiopedia "Fingertips to Floor Distance - Special Test"). Carried rigidly with the trunk, the hand instead
swings in towards the body and the forearm bones went into the femur (clip check, 8 mm); bending forwards, the arms stood
out behind the back.

So for every muscle whose Play bends the trunk the arm turns at the shoulder by the same angle the other way: it stays
hanging straight down. The turn is applied first, in the rest frame (glenohumeral order 81 comes before the spine's
83-99), and the trunk then carries the shoulder. Bending sideways away from an arm needs nothing: that arm rests along
the trunk. Written as arm_hang__<muscle> (to the side) and arm_hang__<muscle>_front.

The left arm: only the right one is modelled; the page makes the left one from it where the back's left muscles need its
bones (registry "bones_mirror", js/joined.js), and js/muscle_motion.js moving() carries it with the trunk. What
tools/motions/sternum.py works out for the right shoulder blade and arm (they go with the collarbone and glide on the
ribs) is here given to the left one: the mirror image of what the right one does in the Play of the muscle's fellow of
the other side. Written as left_arm__<muscle>_*.

Idempotent; run after tools/motions/sternum.py:   python3 tools/motions/arm_hang.py
"""
import json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shoulder import mirrored, other

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
LAYERS = ['thorax_muscles', 'back_muscles', 'pelvic_muscles', 'neck_muscles', 'upper_limb_muscles', 'lower_limb_muscles']   # (the leg's: psoas minor)
HANG, LEFT = 'arm_hang__', 'left_arm__'
NAME = {'side': {'vi': 'cánh tay buông thõng khi thân nghiêng', 'en': 'the arm hanging down as the trunk bends'},
        'front': {'vi': 'cánh tay buông thõng khi thân cúi hoặc duỗi', 'en': 'the arm hanging down as the trunk bends forwards or straightens'}}


def main():
    J = json.load(open(os.path.join(ROOT, 'content/joints.json'), encoding='utf-8'))['joints']
    R, L_ = 'glenohumeral_r', 'glenohumeral_l'
    for L in LAYERS:
        p = os.path.join(ROOT, f'content/{L}/motions.json')
        if not os.path.exists(p): continue
        d = json.load(open(p, encoding='utf-8'))
        for k in [k for k in d['motions'] if k.startswith((HANG, LEFT))]: del d['motions'][k]
        for ms in d['muscles'].values(): ms[:] = [x for x in ms if not x.startswith((HANG, LEFT))]
        lists = {mid: list(ms) for mid, ms in d['muscles'].items()}
        n = left = 0

        def give(mid, k, motion):
            d['motions'][k] = motion
            d['muscles'][mid].append(k)
            j = motion['joint']
            if j == L_ and j not in d['joints']: d['joints'][j] = {**mirrored(J[R]), 'card': J[R].get('card')}
            if j not in d['joints']: d['joints'][j] = {k: v for k, v in J[R].items() if k in ('card', 'pivot', 'axis', 'along', 'band', 'order', 'moving', 'bones')}
        for mid, ms in lists.items():
            name, side, front = mid[len('muscle.'):], [0.0, 0.0], [0.0, 0.0]
            for x in ms:
                m = d['motions'].get(x) or {}
                jt = d.get('joints', {}).get(m.get('joint')) or J.get(m.get('joint'), {})
                if 'humerus_r' not in jt.get('moving', []) or not m['joint'].startswith('intervertebral'): continue
                by = side if m.get('kind', '').startswith('lateral_flexion') else front if m.get('kind') in ('flexion', 'extension') else None
                if by is None: continue
                by[0] += m.get('from', 0); by[1] += m['to']
            if side[1] > side[0]:     # to the right: the right arm hangs
                give(mid, HANG + name, {'joint': R, 'axis': [0.0, 0.0, 1.0], 'from': 0, 'to': round(side[0] - side[1], 3), 'kind': 'follow', 'order': J[R]['order'], 'name': NAME['side']})
            elif side[1] < side[0]:   # to the left: the left one
                give(mid, LEFT + name + '_hang', {'joint': L_, 'axis': [0.0, 0.0, 1.0], 'from': 0, 'to': round(side[0] - side[1], 3), 'kind': 'follow', 'order': J[R]['order'], 'name': NAME['side']})
            if front != [0.0, 0.0]:   # forwards or backwards: both
                for j, k in ((R, HANG + name + '_front'), (L_, LEFT + name + '_front')):
                    give(mid, k, {'joint': j, 'axis': [1.0, 0.0, 0.0], 'from': round(0.0 - front[0], 3), 'to': round(0.0 - front[1], 3), 'kind': 'follow', 'order': J[R]['order'], 'name': NAME['front']})
            n += side[0] != side[1] or front != [0.0, 0.0]
            # the left shoulder blade and arm, as the right ones in the Play of its fellow (or, of a single muscle, in its own)
            mate = next((q for q in (re.sub(r'_r$', '_l', mid), re.sub(r'_l$', '_r', mid)) if q != mid and q in lists), mid)
            for x in lists[mate]:
                m = d['motions'].get(x) or {}
                if not x.startswith('sternum_follow__') or 'scapula_r' not in m.get('moving', []): continue
                give(mid, f'{LEFT}{name}_{x.rsplit("_", 1)[1]}', mirrored(m)); left += 1
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(f'{L}: the arms hang in {n} Plays, {left} moves of the left shoulder blade and arm')


if __name__ == '__main__':
    main()

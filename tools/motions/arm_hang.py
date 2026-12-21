"""The arm hangs down when the trunk bends to its side (2026-12-21).

When the trunk bends sideways the arm of that side is not held to the trunk: it hangs, and the hand slides down the
outside of the thigh. That is how side bending is measured in the clinic: the distance the middle fingertip slides
down the lateral thigh (BASMI "lateral spinal flexion", ASAS handbook; GPnotebook "Clinical examination of the spine:
movement and measurement"). Carried rigidly with the trunk, the hand instead swings in towards
the body and the forearm bones went into the femur (clip check, 8 mm).

So for every muscle whose Play bends the trunk towards the right (the side whose arm is a real part), the arm turns at
the shoulder by the same angle the other way: it stays hanging straight down. The turn is applied first, in the rest
frame (glenohumeral order 81 comes before the spine's 83-99), and the trunk then carries the shoulder. Bending away
from the arm needs nothing: the arm then rests along the trunk.

Written into the layer's motions.json as arm_hang__<muscle> (joint glenohumeral_r). Idempotent; run after
tools/motions/sternum.py:   python3 tools/motions/arm_hang.py
"""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
LAYERS = ['thorax_muscles', 'back_muscles', 'pelvic_muscles', 'neck_muscles', 'upper_limb_muscles']
PREFIX = 'arm_hang__'


def main():
    J = json.load(open(os.path.join(ROOT, 'content/joints.json'), encoding='utf-8'))['joints']
    gh = J['glenohumeral_r']
    for L in LAYERS:
        p = os.path.join(ROOT, f'content/{L}/motions.json')
        if not os.path.exists(p): continue
        d = json.load(open(p, encoding='utf-8'))
        for k in [k for k in d['motions'] if k.startswith(PREFIX)]: del d['motions'][k]
        n = 0
        for mid, ms in d['muscles'].items():
            ms[:] = [x for x in ms if not x.startswith(PREFIX)]
            s = 0.0
            for x in ms:
                m = d['motions'].get(x) or {}
                jt = d.get('joints', {}).get(m.get('joint')) or J.get(m.get('joint'), {})
                if m.get('kind', '').startswith('lateral_flexion') and 'humerus_r' in jt.get('moving', []):
                    s += m['to'] - m.get('from', 0)
            if s <= 0: continue  # bending away from the real arm: it rests along the trunk
            k = PREFIX + mid[len('muscle.'):]
            d['motions'][k] = {
                'joint': 'glenohumeral_r', 'axis': [0.0, 0.0, 1.0], 'from': 0, 'to': round(-s, 3),
                'kind': 'follow', 'order': gh['order'],
                'name': {'vi': 'cánh tay buông thõng khi thân nghiêng', 'en': 'the arm hanging down as the trunk bends'}}
            ms.append(k)
            n += 1
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(L, 'arm hangs in', n)


if __name__ == '__main__':
    main()

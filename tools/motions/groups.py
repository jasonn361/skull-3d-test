"""What a group's card plays (2026-12-22). Run after everything else that writes the layers' motions.json.

A group's card has a Play too ("the hamstrings", "the deep muscles of the back"). It played every movement that the most
members had in their lists: the right and the left splenius turned the head both ways at once, so nothing moved; the
muscles of the front of the axilla played three different movements on top of one another. Now a group plays the movement
most of its muscles share, as their main one or as one they help with, the way the muscle does it whose main movement it is:
  - the muscles that share it act, the others do not (the front of the thigh: the knee straightens, the sartorius rests);
  - of a pair the right one plays; when the movement is one of both sides (the back straightens) both act;
  - fingers and toes move side by side, each by its own muscle (all the fingers and the thumb close);
  - muscles that turn no joint (the perineum's, the lips') all act together;
  - no movement in common (one lifts ribs, the other lowers them): no Play on the group's card, each muscle has its own;
    but for TOGETHER, below.
Writes "plays": { group: { like: the muscle whose Play it is, motions, acting, from: where it is seen from } }. The group's row
takes that muscle's words.
    python3 tools/motions/groups.py      (idempotent)
"""
import json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CONTENT = os.path.join(ROOT, 'content')
DIGITS = r'^(mcp|pip|dip|ip|mtp)_'
# muscles that contract together though each moves something else: the floor of the pelvis rises and the coccyx goes forwards
# and upwards in one squeeze (Bø and others 2001, "Dynamic MRI of the pelvic floor muscles in an upright sitting position";
# J Phys Ther Sci 2018;30:544, PMC5908999, says the same of three earlier studies)
TOGETHER = {'m_pelvic_diaphragm': 'levator_ani_r'}
# where a group is seen from, when not from its muscle's own side ("seen_from", tools/motions/known.py): the perineum from
# below, as it is drawn in the books; from the front the pubic bones hide it
BELOW = [0, -0.92, 0.38, 0.5]
FROM = dict.fromkeys(['m_superficial_perineal', 'm_deep_perineal', 'm_urogenital_triangle', 'm_anal_triangle'], BELOW)


def group_play(d, ids, like=None):
    main = lambda i: d['muscles'].get(i, [])
    every = lambda i: main(i) + d.get('helps', {}).get(i, [])
    M = d['motions']

    def kind(m):
        """the joint and the way it turns, whichever finger, toe, rib or vertebra it is"""
        x = M.get(m, {})
        if x.get('kind') in ('posture', 'follow'): return None
        k = x.get('base_motion', m)
        k = re.sub(r'^(mcp|pip_hand|dip_hand|ip_hand)_\d_', 'finger_', k); k = re.sub(r'^(mtp|pip|dip|ip)_\d_', 'toe_', k)
        return re.sub(r'_[ctls]\d+(?=_)|_\d+(?=_)', '', k)

    def kinds(l):
        # (the shoulder blade and the collarbone go with the arm: a muscle that moves the arm is not known for that)
        at = lambda m: M.get(m, {}).get('joint', '')
        arm = any(at(m).startswith('glenohumeral') and kind(m) for m in l)
        return {kind(m) for m in l if not (arm and at(m).startswith(('acromioclavicular', 'sternoclavicular')))} - {None}
    one = [i for i in ids if main(i) and not (i.endswith('_l') and i[:-2] + '_r' in ids)]
    if not one: return None
    if like: return {'like': f'muscle.{like}', 'motions': list(dict.fromkeys(m for i in ids for m in main(i))), 'acting': [i for i in ids if main(i)]}
    if all(M.get(m, {}).get('kind') == 'contract' for i in one for m in main(i)):
        return {'like': one[0], 'motions': list(dict.fromkeys(m for i in ids for m in main(i))), 'acting': [i for i in ids if main(i)]}
    best = None
    for i in one:
        mine, off = kinds(main(i)), {M.get(m, {}).get('opposite') for m in main(i)} - {None}
        does = lambda o: {kind(m) for m in every(o)}
        share = [o for o in ids if mine <= does(o) and not set(every(o)) & off]
        first = [o for o in one if o in share and kinds(main(o)) & mine]
        n = len([o for o in one if o in share])
        if n < 2 and len(one) > 1: continue
        rank = (n, len(first), len(main(i)))
        if best is None or rank > best[0]: best = (rank, i, mine, share, first)
    if best is None: return None
    _, i, mine, share, first = best
    plays = list(main(i))
    for o in first: plays += [m for m in main(o) if re.match(DIGITS, m) and kind(m) in mine and m not in plays]
    return {'like': i, 'motions': plays, 'acting': share}


def main():
    for L in sorted(os.listdir(CONTENT)):
        p = os.path.join(CONTENT, L, 'motions.json')
        if not os.path.isfile(p): continue
        d = json.load(open(p, encoding='utf-8'))
        if not d.get('groups'): continue
        d['plays'] = {g: x for g, x in ((g, group_play(d, ids, TOGETHER.get(g))) for g, ids in d['groups'].items()) if x}
        for g, x in d['plays'].items():
            if g in FROM: x['from'] = FROM[g]
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        for g in d['groups']:
            x = d['plays'].get(g)
            print(L, g, f"like {x['like'][7:]}, {len(x['motions'])} turns ({', '.join(x['motions'][:3])}...), acting: {', '.join(i[7:] for i in x['acting'])}" if x else 'no movement in common')


if __name__ == '__main__': main()

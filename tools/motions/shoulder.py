"""The shoulder's own Plays, and the left arm's (2026-12-22). Run after primary.py, before range_check.py and drape.py.

1. The person, 2026-12-22: a Play shows the movement its muscle is best known for ("lats are for lat pull downs", "same
   for the pecs"), from where the muscle is long to where it is short. Two of those are not one joint's turn from rest,
   so they are put together here from the joints' own turns (content/joints.json: same points, same axes, inside the
   same ranges):
   - latissimus dorsi: the arm raised overhead comes down to the side; the shoulder blade, turned up and lifted with
     the raised arm, comes back with it (about 1 degree of the blade for 2 of the arm, as in life);
   - pectoralis major: the arm held out to the side at shoulder height is drawn forward across the chest; the shoulder
     blade starts drawn back and follows round the chest.
2. Only the right arm is modelled. The back's muscles are there on both sides, and the left ones moved the right arm.
   Their motions are the right ones' mirror images (ids ending in _l), and they move the arm's left twins, which the
   page makes from the right bones (registry "bones_mirror", js/joined.js).
3. A motion's "rests_on" names still bones that are shown with it where the view does not have them (js/muscle_motion.js
   set): the pectoralis major's Play shows the ribcage it comes from.
    python3 tools/motions/shoulder.py      (idempotent)
"""
import copy, json, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
ARM, BACK = 'upper_limb_muscles', 'back_muscles'
J = json.load(open(os.path.join(ROOT, 'content/joints.json'), encoding='utf-8'))
SC, AC, GH = 'sternoclavicular_r', 'acromioclavicular_r', 'glenohumeral_r'
AC_AXIS = J['joints'][AC]['axis']
LIFT, TURN = J['motions']['sternoclavicular_elevation']['pivot'], J['motions']['sternoclavicular_protraction']['pivot']


def part(joint, axis, fr, to, kind, vi, en, order, pivot=None, opposite=None, base=None):
    m = {'joint': joint, 'axis': axis, 'from': fr, 'to': to, 'kind': kind, 'name': {'vi': vi, 'en': en}, 'order': order, 'moving': J['joints'][joint]['moving']}
    if pivot: m['pivot'] = pivot
    if opposite: m['opposite'] = opposite
    if base: m['base_motion'] = base   # (tools/motions/range_check.py: whose range its end is held to)
    return m


# (the turn furthest out first: the arm at the shoulder joint, then the blade on the clavicle, then the clavicle)
DOWN = {
    'pulldown_gh': part(GH, [0.0, 0.0, 1.0], -95, 0, 'adduction', 'khép cánh tay', 'adduction of the arm', 81, None, 'glenohumeral_abduction', 'glenohumeral_adduction'),
    'pulldown_ac': part(AC, AC_AXIS, 24, 0, 'downward_rotation', 'xoay xương vai xuống dưới (góc dưới vào trong)', 'downward rotation of the scapula (inferior angle inwards)', 82, None, 'acromioclavicular_upward_rotation', 'acromioclavicular_downward_rotation'),
    'pulldown_sc': part(SC, [0.0, 0.0, 1.0], -24, 0, 'depression', 'hạ vai (hạ xương đòn)', 'depression of the shoulder girdle', 83, LIFT, 'sternoclavicular_elevation', 'sternoclavicular_depression'),
}
ACROSS = {
    # the arm held out at shoulder height all along (62 degrees at the shoulder joint, 14 each at the blade and the clavicle)
    'across_hold_gh': part(GH, [0.0, 0.0, 1.0], -62, -62, 'posture', 'giữ cánh tay ngang vai', 'the arm held at shoulder height', 80.9),
    'across_gh': part(GH, [0.0, 1.0, 0.0], -20, 75, 'horizontal_adduction', 'khép ngang cánh tay ra trước ngực', 'horizontal adduction of the arm', 81, None, 'glenohumeral_horizontal_abduction', 'glenohumeral_horizontal_adduction'),
    'across_hold_ac': part(AC, AC_AXIS, 14, 14, 'posture', 'giữ cánh tay ngang vai', 'the arm held at shoulder height', 82),
    'across_hold_sc': part(SC, [0.0, 0.0, 1.0], -14, -14, 'posture', 'giữ cánh tay ngang vai', 'the arm held at shoulder height', 83, LIFT),
    'across_sc': part(SC, [0.0, 1.0, 0.0], -7, 20, 'protraction', 'đưa vai ra trước', 'protraction of the shoulder girdle', 83.5, TURN, 'sternoclavicular_retraction', 'sternoclavicular_protraction'),
}
PLAYS = {   # muscle base id: its layer, its motions, the Play row's words
    'latissimus_dorsi': (BACK, DOWN, 'kéo cánh tay đang giơ cao xuống sát thân', 'pulls the raised arm down to the side'),
    'pectoralis_major': (ARM, ACROSS, 'kéo cánh tay đang dang ngang ra trước ngực', 'draws the outstretched arm across the chest'),
}
# who works with them: every muscle that has one of these movements, as its main action or as a helper
LIKE = {
    'pulldown_gh': ['glenohumeral_adduction', 'glenohumeral_extension'], 'pulldown_ac': ['acromioclavicular_downward_rotation'], 'pulldown_sc': ['sternoclavicular_depression'],
    'across_sc': ['sternoclavicular_protraction'],
}
# ... and by name: the coracobrachialis brings the arm forward and inward (its two movements above, together)
WITH = {'across_gh': ['coracobrachialis']}
RESTS_ON = {'across_sc': ['manubrium', 'sternum_body']}
# where each is seen best from (js/motion_ui.js, js/play_view.js): the direction the eye stands in, taken only when the muscle
# is hidden from where one looks; the picture is as wide as the movement needs (target, radius: only should that fail). The
# lats from behind and their own side, the pectoralis major from in front and a little above
FRAMES = {'pulldown_gh': {'target': [-0.2, 1.4, -0.03], 'radius': 1.7, 'view': 'back', 'from': [-0.4, 0.1, -1]},
          'across_hold_gh': {'target': [-0.25, 1.3, 0.05], 'radius': 1.5, 'view': 'front', 'from': [-0.15, 0.45, 1]}}
# the forearm bent by the biceps and its helpers: from in front and the outer side, where the biceps lies open
VIEWS = {'elbow_flexion': {'target': [-0.2, 1.13, 0.06], 'radius': 1.5, 'view': 'right', 'from': [-0.75, 0.1, 0.65]}}
LEFT = ['latissimus_dorsi', 'trapezius', 'rhomboid_major', 'rhomboid_minor', 'levator_scapulae']   # the back's muscles that move the arm or its girdle
# tools/motions/drape.py has worked out the shapes of these Plays (True: for both sides); some make the same turns as a joint's own button
# (tools/joints/build.py) and share its shapes
DRAPE = {'latissimus_dorsi': (BACK, True), 'pectoralis_major': (ARM, False), 'deltoid': (ARM, False), 'serratus_anterior': (ARM, False, 'sternoclavicular_protraction'),
         **{b: (BACK, True, 'sternoclavicular_elevation') for b in ('trapezius', 'levator_scapulae')}, **{b: (BACK, True, 'sternoclavicular_retraction') for b in ('rhomboid_major', 'rhomboid_minor')}}
# ... and those of the joints' own buttons (js/joint_motion.js) that move the shoulder girdle (its short turn downwards does without)
MOVES = [f'sternoclavicular_{m}' for m in ('elevation', 'depression', 'protraction', 'retraction', 'posterior_rotation')] + ['acromioclavicular_upward_rotation']

other = lambda b: re.sub(r'_r$', '_l', b)


def mirrored(x):
    """a motion or a joint of the right side as the left side's"""
    x = copy.deepcopy(x)
    for k in ('pivot', 'along', 'slide'):
        if k in x: x[k] = [-x[k][0], x[k][1], x[k][2]]
    if 'axis' in x: x['axis'] = [x['axis'][0], -x['axis'][1], -x['axis'][2]]   # (a turn seen in a mirror goes the other way)
    if x.get('joint'): x['joint'] = other(x['joint'])
    for k in ('moving', 'bones'):
        if k in x: x[k] = [other(b) for b in x[k]]
    for k in ('opposite', 'base_motion'):
        if x.get(k): x[k] += '_l'
    if x.get('frame', {}).get('from'): x['frame'] = {**x['frame'], 'from': [-x['frame']['from'][0], *x['frame']['from'][1:]]}
    if x.get('frame'): x['frame'] = {**x['frame'], 'target': [-x['frame']['target'][0], *x['frame']['target'][1:]], 'view': {'right': 'left'}.get(x['frame'].get('view'), x['frame'].get('view'))}
    x.pop('motions', None)
    return x


def path(layer): return os.path.join(ROOT, 'content', layer, 'motions.json')


def main():
    D = {L: json.load(open(path(L), encoding='utf-8')) for L in (ARM, BACK)}
    for d in D.values():   # (a second run starts from the lists without them)
        for l in d.setdefault('helps', {}).values(): l[:] = [m for m in l if m not in LIKE and m not in WITH]
    # the two Plays
    for b, (L, ms, vi, en) in PLAYS.items():
        d, pid = D[L], f'muscle.{b}_r'
        for i, m in ms.items(): d['motions'][i] = {**copy.deepcopy(m), **({'frame': FRAMES[i]} if i in FRAMES else {}), **({'rests_on': RESTS_ON[i]} if i in RESTS_ON else {})}
        was = [m for m in d['muscles'].get(pid, []) if m not in ms]
        d['helps'][pid] = list(dict.fromkeys(was + d['helps'].get(pid, [])))   # (what it played before it now helps with)
        d['muscles'][pid] = list(ms)
        d['labels'][pid] = {'vi': vi, 'en': en}
    for i, f in VIEWS.items(): D[ARM]['motions'][i]['frame'] = f
    # their helpers, each in its own layer's file
    for L, d in D.items():
        for pid in d['muscles']:
            if not pid.endswith('_r'): continue
            mine = d['muscles'][pid] + d['helps'].get(pid, [])
            for i in LIKE.keys() | WITH.keys():
                if i in mine: continue
                if any(x in mine for x in LIKE.get(i, [])) or pid[7:-2] in WITH.get(i, []): d['helps'].setdefault(pid, []).append(i)
            if pid in d['helps']: d['helps'][pid].sort(key=lambda x: (x in LIKE or x in WITH, x if x in LIKE or x in WITH else ''))
    # the left side
    d = D[BACK]
    for j in (SC, AC, GH): d['joints'][other(j)] = {**mirrored(d['joints'][j]), 'card': d['joints'][j].get('card')}
    for b in LEFT:
        r, l = f'muscle.{b}_r', f'muscle.{b}_l'
        for src in ('muscles', 'helps'):
            if r not in d[src]: continue
            mine = [m for m in d[src][r] if m in d['motions']]   # (not a Play of the arm's own file, which has no left twin: known.py)
            d[src][l] = [m + '_l' for m in mine]
            for m in mine:
                q = {**d['motions'][m]}; q.setdefault('moving', d['joints'][q['joint']]['moving'])
                d['motions'][m + '_l'] = mirrored(q)
        d['labels'][l] = d['labels'][r]
    for b, (L, both, *same) in DRAPE.items():
        for s in ('_r', '_l') if both else ('_r',): D[L].setdefault('drape', {})[f'muscle.{b}{s}'] = f'content/drape/{(same or [b])[0]}.json'
    D[ARM]['drape'].update({m: f'content/drape/{m}.json' for m in MOVES})
    for L, d in D.items():
        json.dump(d, open(path(L), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(L, {k: d['muscles'][k] for k in d['muscles'] if any(q in k for q in PLAYS)}, '\n  helps', {k[7:]: v for k, v in d['helps'].items() if any(x in LIKE or x in WITH or x.endswith('_l') for x in v)})


if __name__ == '__main__': main()

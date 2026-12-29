"""Shared pieces of tools/follow (README.md): the sets, model files in and out, the joints' turns, the hose as the app
moves it. Axes (app): x to the body's left, y up, z forward; metres."""
import base64, json, os, re, struct
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))

# A set = the nerves and vessels that are worked out together (they lie in one bundle and must not cross in a movement).
#   layers  (models folder, file stem): models/<folder>/<stem>_{full,medium,low}.glb; its middle lines are the lines.json
#           of its build (tools/nerves, tools/vessels: /tmp/<folder>_build by default, or --lines folder=WORK)
#   view    the app's view the muscles' movement is recorded in (record.mjs): every region round the set, bones and muscles
#   bones   the bone models of those regions (models/<region>/<region>_medium.glb)
#   plays   the muscle layers of those regions: what their Plays do (content/<layer>/motions.json)
#   apart   (parts, muscles), both as patterns of whole names: muscles that lie against the lines of these parts without
#           the lines running on them; they do not carry them
#   past    (parts, bones), both as patterns of whole names: bones that these parts only run past, however near, and that
#           have no share in how they go
#   joins   (bone, bones), the second as a pattern: bones that no joint of content/joints.json joins and that lines pass
#           between all the same
#   open    whether lines in the open (further than shares.OPEN from every bone) may go with any bone that is near: they
#           do in the wall of the belly, where a whole row of bones lies about equally far off. (Not so: they go with the
#           bone they have and those joined to it, there too.)
#   far     how far off a bone may lie that still has a share (metres; shares.FAR where nothing is said)
# (what runs through the armpit to the arm and the shoulder, from the neck on)
ARM_BUNDLE = (r'(artery|vein)\.(axillary|subscapular|circumflex_scapular|(anterior|posterior)_circumflex_humeral|(deep_)?brachial|basilic)_r'
              r'|nerve\.((superior|middle|inferior)_trunk|(lateral|medial|posterior)_cord|((upper|lower)_sub|supra|dorsal_)scapular'
              r'|musculocutaneous|median|ulnar|radial|axillary|medial_cutaneous_(arm|forearm))_r')
# what lies beyond the armpit has no part of the trunk's bones, though the hanging arm lies against the chest
ARM_BEYOND = (r'(artery|vein)\.((superior|inferior)_ulnar_collateral|(radial|middle)_collateral|radial|ulnar|\w*recurrent|\w*interosseous'
              r'|\w*palmar\w*|\w*digital\w*|\w*metacarpal|\w*_hand|princeps_pollicis|radialis_indicis|median_(antebrachial|cubital))_r')
SETS = {
    'lower_limb': {
        'layers': [('lower_limb_vessels', 'vessels'), ('lower_limb_nerves', 'nerves')],
        'view': 'mix-vertebral_column-thorax-pelvis-lower_limb--bone-muscle',
        'bones': ['lower_limb', 'pelvis', 'vertebral_column', 'thorax'],
        'plays': ['lower_limb_muscles', 'pelvic_muscles', 'back_muscles', 'thorax_muscles'],
        # the spermatic cord hangs down in front of the thigh, against the vein under the thigh's skin (the vessels'
        # own check accepts the two side by side: tools/vessels/routes_leg.py EXCEPT)
        'apart': [(r'vein\.great_saphenous_r', r'muscle\.cremaster_r')],
    },
    'upper_limb': {
        'layers': [('upper_limb_vessels', 'vessels'), ('upper_limb_nerves', 'nerves')],
        'view': 'mix-vertebral_column-thorax-upper_limb--bone-muscle',
        'bones': ['upper_limb', 'vertebral_column', 'thorax'],
        'plays': ['upper_limb_muscles', 'back_muscles', 'thorax_muscles'],
        # The arm's lines go with the bones of their own side and with the neck; the spine below the first thoracic vertebra
        # and the sternum carry none of them. What runs through the armpit to the arm hangs between the neck, the first rib,
        # the scapula and the humerus: the other ribs behind it (each of them moves by itself) carry the vessels and nerves
        # of the chest wall, and the clavicle in front of it rises off it when the shoulder is lifted. (What a trunk goes
        # with its branches have to be allowed too: they start with its shares.)
        'past': [(r'.*', r'.*_l|vertebra_(t([2-9]|1\d)|l\d)|sacrum|coccyx|manubrium|sternum_body|xiphoid_process'),
                 (ARM_BEYOND, r'rib_.*|vertebra_.*|clavicle_r'),
                 (ARM_BUNDLE + r'|vein\.cephalic_r', r'rib_([2-9]|1\d)_r'),
                 (ARM_BUNDLE + r'|(artery|vein)\.(superior_thoracic|lateral_thoracic|thoracodorsal)_r|nerve\.(long_thoracic|thoracodorsal)_r', r'clavicle_r')],
        # the scapula glides on the chest wall without a joint, and what comes from the neck or the armpit passes from the
        # one to the other; what lies on the chest wall passes from rib to rib; a disc and a ligament, not a joint, lie
        # between the ulna and the wrist, where the back branch of the ulnar nerve goes over to the hand
        'joins': [('scapula_r', r'rib_\d+_r|vertebra_(c\d|t1)'), ('ulna_r', r'(lunate|triquetrum|pisiform)_r')] + [(f'rib_{i}_r', f'rib_{i + 1}_r') for i in range(1, 12)],
        'open': False,
        'far': 0.15,
        # the armpit's front, back and inner wall do not carry what runs through it to the arm: the two big muscles that
        # reach from the trunk to the arm stretch when it is raised, the serratus anterior stays on the ribs, and the
        # vessels and nerves go with the humerus and the two muscles on its side of the armpit
        'apart': [(ARM_BUNDLE, r'muscle\.(pectoralis_major|latissimus_dorsi|serratus_anterior)_r')],
    },
    'trunk': {
        'layers': [('thorax_nerves', 'nerves')],
        'view': 'mix-vertebral_column-thorax-pelvis--bone-muscle',
        'bones': ['thorax', 'vertebral_column', 'pelvis'],
        'plays': ['thorax_muscles', 'back_muscles', 'pelvic_muscles'],
    },
}
LEVELS = ('full', 'medium', 'low')

CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
FOLLOW_I, FOLLOW_W, FOLLOW_AT = '_FOLLOW_I', '_FOLLOW_W', '_FOLLOW_AT'


def work_of(name):
    return f'/tmp/follow_{name}'


def digit_of(bone):
    """The finger or toe a bone belongs to (proximal_phalanx_hand_2_r: hand_2_r), '' for all but the phalanges."""
    m = re.fullmatch(r'(?:proximal|middle|distal)_phalanx_(.+)', bone)
    return m.group(1) if m else ''


def layers_of(name):
    """The set's layers that have models: (folder, stem)."""
    return [(d, s) for d, s in SETS[name]['layers'] if os.path.exists(os.path.join(ROOT, 'models', d, f'{s}_full.glb'))]


# ------------------------------------------------------------------ model files
def read_glb(path):
    with open(path, 'rb') as f:
        b = f.read()
    n = struct.unpack('<I', b[12:16])[0]
    j = json.loads(b[20:20 + n])
    off = 20 + n
    size = struct.unpack('<I', b[off:off + 4])[0]
    return j, b[off + 8:off + 8 + size]


def accessor(j, binc, i):
    a = j['accessors'][i]
    bv = j['bufferViews'][a['bufferView']]
    dt, c = CT[a['componentType']], NC[a['type']]
    if bv.get('byteStride') and bv['byteStride'] != np.dtype(dt).itemsize * c:
        raise SystemExit('interleaved buffer views are not expected here')
    arr = np.frombuffer(binc, dtype=dt, count=a['count'] * c, offset=bv.get('byteOffset', 0) + a.get('byteOffset', 0)).copy()
    return arr.reshape(-1, c) if c > 1 else arr


def nodes_of(j):
    """(part id, its primitive) of every part of the file."""
    for node in j['nodes']:
        if 'mesh' in node:
            yield (node.get('extras') or {}).get('part_id', node.get('name')), j['meshes'][node['mesh']]['primitives'][0]


def parts_of(path, normals=False):
    """{part id: {'v': points, 'f': triangles, ['n': normals], ['tube': its middle lines as tube_as_read gives them, with
    'bones', 'past' (the bones it only runs past) and 'at', each point's place on them]}}"""
    j, binc = read_glb(path)
    out = {}
    for pid, pr in nodes_of(j):
        at = pr['attributes']
        d = {'v': accessor(j, binc, at['POSITION']).astype(float), 'f': accessor(j, binc, pr['indices']).astype(np.int64).reshape(-1, 3)}
        if normals and 'NORMAL' in at:
            d['n'] = accessor(j, binc, at['NORMAL']).astype(float)
        ex = pr.get('extras') or {}
        if ex.get('follow') and ex.get('tube') and FOLLOW_AT in at:
            d['tube'] = {**tube_as_read(ex['tube']), 'bones': ex['follow'], 'past': ex.get('past', []), 'at': accessor(j, binc, at[FOLLOW_AT])}
        out[pid] = d
    return out


def note_sizes(folder):
    """The model files' sizes into the layer's manifest, where the app's device test and its loading times take them from."""
    path = os.path.join(ROOT, 'models', folder, 'manifest.json')
    text = open(path, encoding='utf-8').read()
    for level in json.loads(text)['levels'].values():
        text = text.replace(f'"bytes": {level["bytes"]},', f'"bytes": {os.path.getsize(os.path.join(ROOT, level["file"]))},', 1)
    open(path, 'w', encoding='utf-8').write(text)


def write_follow(path, tubes, keep=False):
    """Puts the middle lines into the file: tubes = {part id: {'bones': ids, 'past': ids, 'at': each point's place (float32:
    the station before it, plus how far on to the next), 'tube': as tube_as_stored gives it}}. What a part had before is taken
    out first (keep: only of the parts given, the others keep theirs); every other byte of the models is kept (each accessor
    is laid out again, one buffer view each, as tools/muscles/write_glb.mjs writes them)."""
    j, binc = read_glb(path)
    data = {i: accessor(j, binc, i) for i in range(len(j['accessors']))}
    for pid, pr in nodes_of(j):
        if keep and pid not in tubes:
            continue
        for k in (FOLLOW_I, FOLLOW_W, FOLLOW_AT):
            pr['attributes'].pop(k, None)
        if 'extras' in pr:
            for k in ('follow', 'tube', 'past'):
                pr['extras'].pop(k, None)
            if not pr['extras']:
                del pr['extras']
        if pid not in tubes:
            continue
        t = tubes[pid]
        n = j['accessors'][pr['attributes']['POSITION']]['count']
        at = np.asarray(t['at'])
        if at.shape != (n,) or at.dtype != np.float32:
            raise SystemExit(f'{pid}: places for {len(at)} points, the model has {n}')
        j['accessors'].append({'type': 'SCALAR', 'componentType': 5126, 'count': n, 'bufferView': None, 'byteOffset': 0})
        data[len(j['accessors']) - 1] = at
        pr['attributes'][FOLLOW_AT] = len(j['accessors']) - 1
        pr.setdefault('extras', {}).update(follow=list(t['bones']), tube=t['tube'])
        if t['past']:
            pr['extras']['past'] = list(t['past'])
    # only the accessors still in use, in their order
    used = sorted({i for _, pr in nodes_of(j) for i in [*pr['attributes'].values(), pr['indices']]})
    if any(k in j for k in ('animations', 'skins', 'images')):
        raise SystemExit('a model file with animations, skins or images is not expected here')
    new = {old: k for k, old in enumerate(used)}
    out, views, accs = bytearray(), [], []
    for old in used:
        a = dict(j['accessors'][old])
        was = j['bufferViews'][a['bufferView']] if a['bufferView'] is not None else {'target': 34962}
        out.extend(b'\0' * (-len(out) % 4))
        arr = np.ascontiguousarray(data[old])
        bv = {'buffer': 0, 'byteOffset': len(out), 'byteLength': arr.nbytes}
        if 'target' in was:
            bv['target'] = was['target']
        if was.get('byteStride'):
            bv['byteStride'] = was['byteStride']
        out.extend(arr.tobytes())
        views.append(bv)
        a['bufferView'], a['byteOffset'] = len(views) - 1, 0
        accs.append(a)
    out.extend(b'\0' * (-len(out) % 4))
    for _, pr in nodes_of(j):
        pr['attributes'] = {k: new[i] for k, i in pr['attributes'].items()}
        pr['indices'] = new[pr['indices']]
    j['accessors'], j['bufferViews'], j['buffers'] = accs, views, [{'byteLength': len(out)}]
    js = json.dumps(j, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(out)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A) + js)
        f.write(struct.pack('<II', len(out), 0x004E4942) + bytes(out))


def bones_of(name, level='medium'):
    """The bones (and costal cartilages) round the set: {id: {'v', 'f', 'n'}}; a bone that two regions hold is taken once."""
    out = {}
    for region in SETS[name]['bones']:
        for pid, d in parts_of(os.path.join(ROOT, 'models', region, f'{region}_{level}.glb'), normals=True).items():
            out.setdefault(pid, d)
    return out


def point_areas(v, f):
    """The area of surface each point stands for (a third of its triangles')."""
    a = np.linalg.norm(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]), axis=1) / 6
    out = np.zeros(len(v))
    for k in range(3):
        np.add.at(out, f[:, k], a)
    return out


# ------------------------------------------------------------------ the joints' turns (js/muscle_motion.js _turn, _plan)
def joints():
    return json.load(open(os.path.join(ROOT, 'content', 'joints.json'), encoding='utf-8'))


def turn_of(J, m, t=1.0, share=1.0):
    j = J['joints'][m['joint']]
    at = ((m.get('from') or 0) + ((m.get('to') or 0) - (m.get('from') or 0)) * t) * share
    M = np.eye(4)
    if m.get('slide'):
        M[:3, 3] = np.asarray(m['slide'], float) * at
        return M
    p = np.asarray(m.get('pivot') or j['pivot'], float)
    k = np.asarray(m.get('axis') or j['axis'], float)
    k = k / np.linalg.norm(k)
    a = np.radians(at)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * (K @ K)
    M[:3, :3] = R
    M[:3, 3] = p - R @ p
    return M


def together(J, ms, t=1.0, share=1.0):
    """{bone id: its 4x4 turn} when the movements ms are made together: in the joints' order, the furthest out first."""
    def order(m):
        own = m.get('order')
        return own if own is not None else J['joints'][m['joint']].get('order') or 0
    out = {}
    for m in sorted(ms, key=order):
        M = turn_of(J, m, t, share)
        for b in m.get('moving') or J['joints'][m['joint']].get('moving') or []:
            out[b] = M @ out[b] if b in out else M
    return out


def stage(t):
    return {1.0: 'at its end', 0.0: 'at its start'}.get(t, f'{t:.0%} of the way')


def turns_of(J, motion, t=1.0):
    """{bone id: its 4x4 turn} when the movement is held at t (js/joint_motion.js JointMotion, hold), with the movements
    it is made from (`with`)."""
    ids = dict.fromkeys([*(J['motions'][motion].get('with') or []), motion])
    return together(J, [J['motions'][i] for i in ids if J['motions'][i]['joint'] in J['joints']], t)


def plays_of(name, stages=(1.0, 0.0)):
    """{what plays: {bone id: its 4x4 turn}}: the Play of every muscle and of every group in the set's regions
    (js/muscle_motion.js) at these stages (1: its end, 0: its start, where it does not start from rest). A Play moves
    several joints at once: the sartorius bends hip and knee, turns the thigh outwards and draws it aside."""
    out = {}
    for layer in SETS[name]['plays']:
        J = json.load(open(os.path.join(ROOT, 'content', layer, 'motions.json')))
        scale = J.get('scale') or {}
        plays = {who: (ids, [who]) for who, ids in J['muscles'].items()}
        plays.update({who: (p['motions'], p['acting']) for who, p in (J.get('plays') or {}).items()})
        for who, (ids, acting) in plays.items():
            ms = [J['motions'][i] for i in ids if J['motions'][i].get('joint') in J['joints']]
            share = min([scale[a] for a in acting if scale.get(a, 0) > 0], default=1.0)
            for t in stages:
                turns = together(J, ms, t, share)
                if any(np.abs(M - np.eye(4)).max() > 1e-9 for M in turns.values()):
                    out[f'Play of {who} {stage(t)}'] = turns
    return out


# ------------------------------------------------------------------ the hose (js/follow_tube.js, js/follow_shares.js)
def dual(M):
    """4x4 turns (..., 4, 4) as dual quaternions (..., 8): w, x, y, z of the rotation, then of the way."""
    from scipy.spatial.transform import Rotation
    M = np.asarray(M, float)
    shape = M.shape[:-2]
    M = M.reshape(-1, 4, 4)
    q = Rotation.from_matrix(M[:, :3, :3]).as_quat()   # x, y, z, w
    w, x, y, z = q[:, 3], q[:, 0], q[:, 1], q[:, 2]
    tx, ty, tz = M[:, 0, 3], M[:, 1, 3], M[:, 2, 3]
    out = np.stack([w, x, y, z,
                    -0.5 * (tx * x + ty * y + tz * z),
                    0.5 * (tx * w + ty * z - tz * y),
                    0.5 * (-tx * z + ty * w + tz * x),
                    0.5 * (tx * y - ty * x + tz * w)], axis=1)
    return out.reshape(*shape, 8)


def blended(I, W, Q):
    """The turn of each point as js/follow_shares.js Blend blends it (n, 8): I (n, 3) the bones of each point, the heaviest
    first, W (n, 3) their shares (sum 1), Q (bones, 8) the bones' turns as dual quaternions."""
    qa, qb, qc = Q[I[:, 0]], Q[I[:, 1]], Q[I[:, 2]]
    sb = np.where(np.einsum('ij,ij->i', qa[:, :4], qb[:, :4]) < 0, -1.0, 1.0) * W[:, 1]
    sc = np.where(np.einsum('ij,ij->i', qa[:, :4], qc[:, :4]) < 0, -1.0, 1.0) * W[:, 2]
    q = qa * W[:, :1] + qb * sb[:, None] + qc * sc[:, None]
    return q / np.linalg.norm(q[:, :4], axis=1)[:, None]


def turned(V, q):
    """The directions V (n, 3) as the points' turns q (n, 8) turn them."""
    w, v = q[:, :1], q[:, 1:4]
    return V + 2 * np.cross(v, np.cross(v, V) + w * V)


def blend(P, I, W, Q, q=None):
    """The points P (n, 3) moved as js/follow_shares.js Blend.move does (q: their turns, if already blended)."""
    q = blended(I, W, Q) if q is None else q
    w, v, dw, d = q[:, :1], q[:, 1:4], q[:, 4:5], q[:, 5:8]
    u = np.cross(v, P) + w * P
    return P + 2 * (np.cross(v, u) + w * d - dw * v + np.cross(v, d))


def shares_as_stored(I, W):
    """The shares as the model file holds them: I (n, 3) int and W (n, 3) float, the heaviest first -> (n, 4) uint8 and
    (n, 2) uint16 (the third bone has the rest), and back as the app reads them (n, 3) float."""
    a = np.rint(W[:, 0] * 65535).astype(np.int64)
    b = np.minimum(np.rint(W[:, 1] * 65535).astype(np.int64), 65535 - a)
    b = np.where(W[:, 2] <= 0, 65535 - a, b)   # (two bones: nothing is left for a third)
    Iq = np.zeros((len(I), 4), np.uint8)
    Iq[:, :3] = I
    Wq = np.stack([a, b], axis=1).astype(np.uint16)
    return Iq, Wq


def shares_as_read(Iq, Wq):
    a, b = Wq[:, 0] / 65535, Wq[:, 1] / 65535
    return Iq[:, :3].astype(np.int64), np.stack([a, b, np.maximum(0, 1 - a - b)], axis=1)


def tube_as_stored(X, I, W, mean, lines):
    """A part's middle lines as the model file holds them (the primitive's extras.tube): X (n, 3) the stations, I (n, 3)
    and W (n, 3) their bones and shares, the heaviest first, mean (n) how much of the short way each takes, lines the
    number of stations of each line."""
    Iq, Wq = shares_as_stored(I, W)
    b64 = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
    if sum(lines) != len(X) or min(lines) < 2:
        raise SystemExit('a line of fewer than two stations, or lines that do not add up')
    return {'n': len(X), 'lines': [int(c) for c in lines], 'x': b64(np.asarray(X, '<f4')), 'i': b64(Iq), 'w': b64(Wq.astype('<u2')),
            'mean': b64(np.rint(np.clip(mean, 0, 1) * 255).astype(np.uint8))}


def tube_as_read(d):
    """... and as the app reads them: {'x' (n, 3), 'I' (n, 3), 'W' (n, 3), 'mean' (n), 'lines'}."""
    raw = lambda k, dt: np.frombuffer(base64.b64decode(d[k]), dtype=dt)
    I, W = shares_as_read(raw('i', np.uint8).reshape(-1, 4), raw('w', '<u2').reshape(-1, 2))
    return {'x': raw('x', '<f4').reshape(-1, 3).astype(float), 'I': I, 'W': W, 'mean': raw('mean', np.uint8) / 255, 'lines': list(d['lines'])}


def placed(X, I, W, mean, T, q=None):
    """Where the stations X go: round the joint with their bones (the blend of the turns) and, by as much as `mean` says,
    the short way (the mean of where each bone alone takes them). T (bones, 4, 4): the bones' turns."""
    P = blend(X, I, W, None, blended(I, W, dual(T)) if q is None else q)
    if not np.any(mean):
        return P
    Tk = T[I]
    M = np.einsum('nk,nkij,nj->ni', W, Tk[:, :, :3, :3], X) + np.einsum('nk,nki->ni', W, Tk[:, :, :3, 3])
    return P + np.asarray(mean)[:, None] * (M - P)


def beside_on_line(lines):
    """For every station the one before and the one after it on its line (itself at an end)."""
    n = int(sum(lines))
    first = np.repeat(np.cumsum(np.r_[0, lines[:-1]]), lines)
    last = np.repeat(np.cumsum(lines) - 1, lines)
    s = np.arange(n)
    return np.maximum(s - 1, first), np.minimum(s + 1, last)


def _rot(q, v):
    w, u = q[:, :1], q[:, 1:4]
    return v + 2 * np.cross(u, np.cross(u, v) + w * v)


def frames(X, I, W, mean, lines, T):
    """The stations moved and each ring's turn (n, 4: w, x, y, z), set square on the moved line."""
    q = blended(I, W, dual(T))
    P = placed(X, I, W, mean, T, q)
    prev, nxt = beside_on_line(lines)
    unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=1), 1e-300)[:, None]
    d = P[nxt] - P[prev]
    r, t = _rot(q, unit(X[nxt] - X[prev])), unit(d)
    c = np.column_stack([1 + np.einsum('ij,ij->i', r, t), np.cross(r, t)])
    cl = np.linalg.norm(c, axis=1)
    ok = (np.linalg.norm(d, axis=1) > 1e-12) & (cl > 1e-6)
    c = c / np.maximum(cl, 1e-300)[:, None]
    f = np.column_stack([c[:, 0] * q[:, 0] - np.einsum('ij,ij->i', c[:, 1:], q[:, 1:4]), c[:, :1] * q[:, 1:4] + q[:, :1] * c[:, 1:] + np.cross(c[:, 1:], q[:, 1:4])])
    return P, np.where(ok[:, None], f, q[:, :4])


def hose(V, t, T):
    """The points V of a part moved as js/follow_tube.js Hose.move does. t: the part's tube as parts_of gives it; T (its
    bones, 4, 4) the bones' turns."""
    P, f = frames(t['x'], t['I'], t['W'], t['mean'], t['lines'], T)
    s = np.floor(t['at']).astype(int)
    u = (t['at'] - s)[:, None]
    g = np.where(np.einsum('ij,ij->i', f[s], f[s + 1]) < 0, -u[:, 0], u[:, 0])[:, None]
    q = (1 - u) * f[s] + g * f[s + 1]
    q /= np.linalg.norm(q, axis=1)[:, None]
    return P[s] + u * (P[s + 1] - P[s]) + _rot(q, V - t['x'][s] - u * (t['x'][s + 1] - t['x'][s]))

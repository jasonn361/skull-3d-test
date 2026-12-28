"""The Plays of tensor tympani and stapedius: how the three ear bones move, and the shapes the two muscles take while they do.

WHICH WAY: as the VTT book has it (p. 147). Tensor tympani draws the handle of the malleus inwards; the heads of malleus and incus go
outwards and the long limb of the incus presses the stapes into the oval window. Stapedius pulls the stapes out of the oval window; the
long limb of the incus goes outwards, the body of the incus and the head of the malleus turn inwards, the handle of the malleus outwards.
HOW FAR: in life a tenth of a millimetre and less (TRUE, with the sources), too little to be seen. So the movement is drawn larger, by
one factor for each Play (FACTOR), and the label of the Play says so in both languages. Each factor is the largest round one at which the
bones stay in their joints and none goes into another (`--check` measures it): with a larger one the stapes would leave the oval window by
more than its base is thick.
HOW: the malleus turns about the axis of the ear bones (from its anterior process to the short limb of the incus). The incus holds on to it
where their joint faces meet, turns about its short limb and lets the malleus glide, so that its long limb goes no further than it does in
life (times the factor). The stapes is pressed straight into the window, or pulled out of it by its head, with the back of its base left
behind; it stays against the long limb. The two muscles go with the bones they end on and swell; they do so by shapes worked out here
(content/drape, played by js/muscle_drape.js): the bones are so near one another that a muscle's points could not tell which one they
belong to. The left ear is the right one's mirror image, as its bones are.
The three auricular muscles have no Play: in man they do nothing (VTT, p. 30); motions.json lists them as `static`.

    /tmp/v/bin/python -I tools/ear_muscles/plays.py             writes content/head_muscles/motions.json and content/drape/{tensor_tympani,stapedius}.json
    /tmp/v/bin/python -I tools/ear_muscles/plays.py --check     measures the joints all along both Plays, as written
Needs numpy, scipy, trimesh. After shape.py and after tools/head_neck/build_motions.py (that one writes the head's Plays from nothing)."""
import base64, json, os, sys
import numpy as np
import trimesh
from scipy.interpolate import RegularGridInterpolator
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import shape  # noqa: E402
from shape import MM, Body, unit  # noqa: E402

PACK = os.path.join(ROOT, 'content', 'head_muscles', 'motions.json')
# millimetres in life
TRUE = {
    'umbo_in': 0.1,        # tensor tympani: the tip of the malleus' handle goes in by about 0.1 mm (Huettenbrink 1989, 13 ears; Cho, Ravicz and Puria 2023: 0.12 mm at 100 mN)
    'stapes_in': 0.01,     # ... and the stapes by 0.01 mm at most, because the malleus glides on the incus (Huettenbrink)
    'stapes_back': 0.055,  # stapedius: the head of the stapes goes back by 0.05 mm (Huettenbrink), 0.06 mm (Pang and Peake 1985, in cats)
    'umbo_out': 0.05,      # ... and the tip of the handle goes out half as far as tensor tympani draws it in at the same pull (Cho, Ravicz and Puria)
    'incus_out': 0.01,     # ... the long limb with it, no more than the other muscle presses it in
}
FACTOR = {'tensor_tympani': 10, 'stapedius': 5}
SWELL = 0.35          # how much thicker the middle of the belly gets
HARD = 40             # how strongly the incus gives way where the malleus would go into it
STEPS = 3             # shapes written between rest and the end
BONES = ('malleus', 'incus', 'stapes')
WORDS = {     # the label of the Play; what each bone does in it
    'tensor_tympani': (('kéo cán xương búa vào trong, làm căng màng nhĩ', 'draws the handle of the malleus inwards and tenses the eardrum'), {
        'malleus': ('cán xương búa vào trong', 'the handle of the malleus inwards'), 'incus': ('thân xương đe ra ngoài', 'the body of the incus outwards'),
        'stapes': ('ấn xương bàn đạp vào cửa sổ bầu dục', 'the stapes pressed into the oval window')}),
    'stapedius': (('kéo xương bàn đạp ra khỏi cửa sổ bầu dục, làm chùng màng nhĩ', 'pulls the stapes out of the oval window and slackens the eardrum'), {
        'malleus': ('cán xương búa ra ngoài', 'the handle of the malleus outwards'), 'incus': ('thân xương đe vào trong', 'the body of the incus inwards'),
        'stapes': ('kéo xương bàn đạp ra khỏi cửa sổ bầu dục', 'the stapes pulled out of the oval window')}),
}
LARGER = ('chuyển động vẽ lớn gấp {} lần thực tế', 'movement drawn {} times larger than life')


# ------------------------------------------------------------------ the bones
def places():
    """the ear bones' landmarks on the right, mm"""
    return {x['id']: np.array(x['p']) / MM for x in json.load(open(os.path.join(ROOT, 'models', 'ear_bones', 'landmarks.json')))['landmarks'] if x['part'].endswith('_r')}


class Depth:
    """how deep a point lies in a bone (mm, outside less than nothing), read from a grid over the box lo to hi"""
    def __init__(self, bone, lo, hi, step=0.1):
        g = [np.arange(a, b + step, step) for a, b in zip(lo, hi)]; G = np.stack(np.meshgrid(*g, indexing='ij'), -1); P = G.reshape(-1, 3)
        d = np.concatenate([trimesh.proximity.signed_distance(bone, p) for p in np.array_split(P, len(P) // 2500 + 1)])
        self.f = RegularGridInterpolator(g, d.reshape(G.shape[:3]), bounds_error=False, fill_value=-9.0)

    def __call__(self, p): return self.f(p)


class Move:
    """a turn (rotation vector) about a point, and a shift after it"""
    def __init__(self, turn=(0, 0, 0), about=(0, 0, 0), shift=(0, 0, 0)): self.w, self.c, self.v = (np.array(x, float) for x in (turn, about, shift))
    def __call__(self, p): return Rotation.from_rotvec(self.w).apply(p - self.c) + self.c + self.v
    def back(self, p): return Rotation.from_rotvec(self.w).inv().apply(p - self.c - self.v) + self.c
    def part(self, t): return Move(self.w * t, self.c, self.v * t)

    def pure(self):
        """the same as a turn alone, about an axis through another point (what little of the shift goes along the axis is left out)"""
        a = np.linalg.norm(self.w)
        if a < 1e-6: return self
        n = self.w / a; v = self.v - n * (self.v @ n); return Move(self.w, self.c + (v + np.cross(n, v) / np.tan(a / 2)) / 2)


class Joint:
    """two bones where they meet: how deep each point near the joint lies in the other bone, wherever the two are"""
    def __init__(self, a, b, lo, hi, near=1.2, step=0.1):
        self.da, self.db = Depth(a, lo, hi, step), Depth(b, lo, hi, step)
        self.pa, self.pb = (v[(v > lo).all(1) & (v < hi).all(1)] for v in (a.vertices, b.vertices)); self.pa, self.pb = self.pa[self.db(self.pa) > -near], self.pb[self.da(self.pb) > -near]
        self.ra, self.rb = self(Move(), Move())

    def __call__(self, ma, mb): return self.db(mb.back(ma(self.pa))), self.da(ma.back(mb(self.pb)))

    def says(self, ma, mb, face=0.25):
        """(the deepest place, the narrowest gap, the share of the joint faces still facing each other within `face` mm)"""
        a, b = self(ma, mb); deep = max(a.max(), b.max()); return max(deep, 0), max(-deep, 0), ((a > -face).sum() + (b > -face).sum()) / ((self.ra > -face).sum() + (self.rb > -face).sum())


def joints(B):
    """malleus and incus, incus and stapes"""
    M, I, S = (B(f'{b}_r') for b in BONES); return Joint(M, I, np.array([-47, 1581.5, -8.0]), np.array([-42, 1586.5, -3.0])), Joint(I, S, np.array([-43.6, 1579.9, -10.4]), np.array([-40.6, 1583.0, -7.4]), 1.0, 0.06)


def turns():
    """{muscle: {bone: Move}} on the right side at the end of each Play, mm"""
    B, L = Body('r'), places(); M, I, S = (B(f'{b}_r') for b in BONES)
    umbo = M.vertices[M.vertices[:, 1].argmin()]; axis = unit(L['incus.short_limb'] - L['malleus.anterior_process']); hinge = L['malleus.anterior_process']; limb, tip = L['incus.short_limb'], L['incus.lenticular_process']
    arm = np.cross(axis, umbo - hinge)      # (the way the umbo goes at a turn about the axis)
    MI, IS = joints(B)
    inward = unit(L['stapes.base'] - L['stapes.head']); base = S.vertices[(S.vertices - L['stapes.base']) @ inward > -0.35]; mid = base.mean(0); n = np.linalg.eigh(np.cov((base - mid).T))[1]; into = n[:, 0] * np.sign(n[:, 0] @ inward)
    far = n[:, 2] * -np.sign(n[2, 2]); behind = mid + far * ((base - mid) @ far).max()      # (the back end of the base)

    def malleus(way): return Move(axis * way / np.linalg.norm(arm) * np.sign(arm[0]), hinge)

    def incus(m, way):
        """held by its short limb and by the malleus, its long limb `way` mm along `inward`: found step by step from rest"""
        x = np.zeros(6); near = MI.ra > -0.25, MI.rb > -0.25; k = np.sqrt(near[0].sum()) / 3
        for t in np.linspace(0.1, 1, 10):
            a = m.part(t)

            def off(x):
                i = Move(x[:3], limb, x[3:]); p, q = MI(a, i); w = x[:3] / max(np.linalg.norm(x[:3]), 1e-6)
                return np.r_[np.maximum(p[near[0]], -0.6) - MI.ra[near[0]], np.maximum(q[near[1]], -0.6) - MI.rb[near[1]], HARD * np.maximum(p - 0.036, 0), HARD * np.maximum(q - 0.036, 0), 6 * k * (i(tip) - tip - inward * way * t), 3 * k * x[3:], 9 * k * (x[3:] @ w)]
            x = least_squares(off, x, diff_step=1e-4, x_scale=0.05).x
        return Move(x[:3], limb, x[3:]).pure()

    def stapes(i, way):
        """pulled by its neck `way` mm, about upright on its base, whose back end is left behind as far as the joint with the incus allows"""
        neck = B.end; x = np.zeros(6); up = unit(np.cross(neck - behind, B.pull)); gap = max(IS.ra.max(), IS.rb.max())

        def off(x):
            s = Move(x[:3], behind, x[3:]); p, q = IS(i, s); d = s(neck) - neck; w = x[:3] / max(np.linalg.norm(x[:3]), 1e-6)
            return np.r_[6 * (np.linalg.norm(d + 1e-9) - way), 2 * (d - B.pull * (d @ B.pull)), 9 * (x[:3] - up * (x[:3] @ up)), 1.5 * x[3:], 9 * (x[3:] @ w), 4 * np.maximum(p - 0.02, 0), 4 * np.maximum(q - 0.02, 0),
                         8 * max(gap - 0.03 - p.max(), 0), 8 * max(gap - 0.03 - q.max(), 0), np.maximum(-0.12 - np.sort(p)[-12:], 0), np.maximum(-0.12 - np.sort(q)[-12:], 0)]
        x = least_squares(off, np.r_[up * way / 4, 0, 0, 0], diff_step=1e-4, x_scale=0.05).x; return Move(x[:3], behind, x[3:]).pure()

    f = FACTOR['tensor_tympani']; m = malleus(TRUE['umbo_in'] * f); T = {'malleus': m, 'incus': incus(m, TRUE['stapes_in'] * f), 'stapes': Move(shift=into * TRUE['stapes_in'] * f)}
    f = FACTOR['stapedius']; m = malleus(-TRUE['umbo_out'] * f); i = incus(m, -TRUE['incus_out'] * f); V = shape.stapedius(B)[0].mean(1); B.end, B.pull = V[-1], unit(V[-9] - V[-1])
    return {'tensor_tympani': T, 'stapedius': {'malleus': m, 'incus': i, 'stapes': stapes(i, TRUE['stapes_back'] * f)}}, (MI, IS)


# ------------------------------------------------------------------ the muscles
# the bone each ends on, and how far from its end (mm) it leaves the bone it is drawn through: the cochleariform process, the tip of the
# pyramidal eminence. Between there and the ear bone the tendon runs free
ENDS = {'tensor_tympani': ('malleus', 3.6), 'stapedius': ('stapes', 2.0)}
NEAR, POS, MAT = 4, 1e6, 8192.0      # js/muscle_drape.js: frames to a point; the written numbers' units here: 0.001 mm, 1/8192
MID = np.array([-0.036, 1.579, -0.005])      # the point the places are counted from (m): the usual tenth of a millimetre is too coarse for the ear


def along(V):
    """a body's middle line, how far along it each ring lies, and its way there"""
    C = V.mean(1); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; return C, s, unit(np.gradient(C, s, axis=0))


def drawn(V, move, free, swell):
    """the body while its bone has gone by `move`: its tendon runs straight from the place where it comes free to the bone, the whole body
    slides along by what the way is shorter now, and the rings of its belly grow by `swell`"""
    C, s, T = along(V); w = np.clip((s - s[-1] + free) / (free - 0.4), 0, 1)[:, None]; W = C + w * (move(C) - C); run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]
    at = s * run[-1] / s[-1]; N = np.stack([np.interp(at, run, W[:, i]) for i in range(3)], 1); D = unit(np.gradient(N, at, axis=0))
    r = np.linalg.norm(V - C[:, None], axis=2).mean(1); belly = np.clip((r / r.max() - 0.45) / 0.45, 0, 1); belly = belly * belly * (3 - 2 * belly); out = np.empty_like(V)
    for k in range(len(V)):
        x = np.cross(T[k], D[k]); turn = Rotation.from_rotvec(x / max(np.linalg.norm(x), 1e-9) * np.arctan2(np.linalg.norm(x), T[k] @ D[k])); out[k] = N[k] + turn.apply(V[k] - C[k]) * (1 + swell * belly[k])
    e = np.clip((s - s[-1] + 0.9) / 0.6, 0, 1)[:, None, None]; return out * (1 - e) + move(V.reshape(-1, 3)).reshape(V.shape) * e      # (the end holds on to its bone)


def frames(V, shapes, step=0.8):
    """small frames along the body (a 3 x 3 matrix and a place each) whose blend gives `shapes` (js/muscle_drape.js): resting places, one row
    of numbers for each shape, and how far off a point is at most (mm)"""
    C, s, _ = along(V); P = np.stack([np.interp(np.linspace(0, s[-1], int(s[-1] / step) + 1), s, C[:, i]) for i in range(3)], 1) * MM; p = np.round((P - MID) * POS); P = p / POS + MID; k = len(P)
    X = V.reshape(-1, 3) * MM; d, I = cKDTree(P).query(X, k=NEAR + 1); W = np.maximum(1 - d[:, :NEAR] / d[:, NEAR:], 0) ** 2 + 1e-9; W /= W.sum(1, keepdims=True); I = I[:, :NEAR]
    r, c = np.repeat(np.arange(len(X)), NEAR), I.ravel(); M = np.zeros((len(X), 4 * k)); np.add.at(M, (r, 4 * c + 3), W.ravel() * MM)
    for a in range(3): np.add.at(M, (r, 4 * c + a), W.ravel() * (X[r] - P[c])[:, a])
    j = np.arange(12 * k); one, x = np.repeat(np.arange(k), 12), np.tile(np.arange(3), 4 * k); even = np.zeros((12 * k, 4 * k)); beside = cKDTree(P).query(P, k=5)[1][:, 1:]
    even[j, 4 * one + x] = 2e-6; even[j, 4 * np.repeat(beside.ravel(), 3) + x] = -2e-6      # (frames side by side agree where nothing tells them apart)
    out, off = [], 0
    for Y in shapes:
        z = np.linalg.lstsq(np.vstack([M, even]), np.vstack([Y.reshape(-1, 3) * MM - MID, np.zeros((len(even), 3))]), rcond=None)[0].reshape(k, 4, 3)
        A, t = np.round(z[:, :3].transpose(0, 2, 1) * MAT), np.round(z[:, 3] * MM * POS); out.append(np.c_[A.reshape(k, 9), t])
        Z = np.einsum('vn,vnij,vnj->vi', W, (A / MAT)[I], X[:, None] - P[I]) + np.einsum('vn,vni->vi', W, (t / POS)[I]); off = max(off, np.linalg.norm(Z + MID - Y.reshape(-1, 3) * MM, axis=1).max() / MM)
    return p, np.stack(out), off


def play_file(muscle, moves):
    """content/drape/<muscle>.json: both muscles of the ear bones while this one contracts"""
    b64 = lambda a: base64.b64encode(np.ascontiguousarray(a.astype(np.int16)).tobytes()).decode(); parts = {}     # noqa: E731
    for n, (bone, free) in ENDS.items():
        V = getattr(shape, n)(Body('r'))[0]; S = [drawn(V, moves[bone].part(t), free, SWELL * t * (n == muscle)) for t in np.arange(1, STEPS + 1) / STEPS]; p, f, off = frames(V, S)
        assert max(abs(p).max(), abs(f).max()) < 32767; parts[f'muscle.{n}_r'] = {'n': len(p), 'p': b64(p), 'f': b64(f)}; print(f'  {muscle}: {n} {len(p)} frames, at most {off:.3f} mm off')
    with open(os.path.join(ROOT, 'content', 'drape', muscle + '.json'), 'w') as h:
        json.dump({'play': f'muscle.{muscle}_r', 'steps': [0, STEPS], 'back': False, 'unit': int(POS), 'at': [float(x) for x in MID], 'parts': parts}, h, separators=(',', ':'))


# ------------------------------------------------------------------ the file
OTHER = {'tensor_tympani': 'stapedius', 'stapedius': 'tensor_tympani'}
# where each is looked at from: the eye's direction, for the right ear, and how near to it one has to look from already for the view not to
# turn (the least cosine). From inside the head and above, where the whole muscle, the malleus' handle and the stapes lie side by side;
# what lies before them turns to glass (js/play_view.js, inBone)
FROM = {'tensor_tympani': [0.45, 0.6, 0.66, 0.5], 'stapedius': [0.69, 0.25, -0.69, 0.5]}
# the bones that stay solid because the muscle ends on them (tools/motions/attached.py): not the temporal bone, both muscles lie inside it
HOLDS = {'tensor_tympani': ['malleus', 'sphenoid_bone'], 'stapedius': ['stapes']}
STATIC = ['auricularis_anterior', 'auricularis_posterior', 'auricularis_superior']
r5 = lambda v, n=6: [round(float(x), n) for x in v]      # noqa: E731


def rows(T):
    """the joints and motions of both Plays, right and left, and what else motions.json says of the two muscles"""
    out = {k: {} for k in ('joints', 'motions', 'muscles', 'labels', 'drape', 'seen_from', 'fastened')}
    for side in 'rl':
        s = -1 if side == 'l' else 1; tail = '_l' if side == 'l' else ''
        for m, bones in T.items():
            label, does = WORDS[m]; pid = f'muscle.{m}_{side}'; note = [x.format(FACTOR[m]) for x in LARGER]
            for i, b in enumerate(BONES):
                k, a = bones[b], np.linalg.norm(bones[b].w); j, name = f'ear_{b}_{side}', f'{m}_{b}{tail}'; axis = k.w / a if a else np.array([0, 1.0, 0]); axis = [float(axis[0]), *(float(x) * s for x in axis[1:])]
                out['joints'].setdefault(j, {'card': None, 'mobility': 'slight', 'bones': [f'{b}_{side}'], 'pivot': r5(np.r_[s * k.c[0], k.c[1:]] * MM if a else [0, 0, 0]), 'axis': r5(axis, 4), 'along': [0.0, -1.0, 0.0], 'band': 0.002, 'order': 90 + i, 'moving': [f'{b}_{side}'],
                                              'note': 'the turns of the ear bones, drawn larger than life (tools/ear_muscles/plays.py)'})
                out['motions'][name] = {'joint': j, 'axis': r5(axis, 4), 'pivot': r5(np.r_[s * k.c[0], k.c[1:]] * MM) if a else out['joints'][j]['pivot'], 'from': 0, 'to': round(float(np.degrees(a)), 2) if a else 1, **({} if a else {'slide': r5(np.r_[s * k.v[0], k.v[1:]] * MM)}),
                                        'moving': [f'{b}_{side}'], 'opposite': f'{OTHER[m]}_{b}{tail}', 'larger': FACTOR[m], 'name': {'vi': does[b][0], 'en': does[b][1]}}
            out['muscles'][pid] = [f'{m}_{b}{tail}' for b in BONES]; out['labels'][pid] = {'vi': f'{label[0]} ({note[0]})', 'en': f'{label[1]} ({note[1]})'}; out['drape'][pid] = f'content/drape/{m}.json'
            out['seen_from'][pid] = [s * FROM[m][0], *FROM[m][1:]]; out['fastened'][pid] = [b if b == 'sphenoid_bone' else f'{b}_{side}' for b in HOLDS[m]]
    return out


def write():
    T, _ = turns(); d = json.load(open(PACK, encoding='utf-8'))
    for m, bones in T.items():
        play_file(m, bones)
    for k, v in rows(T).items():
        d.setdefault(k, {}).update(v)
    d['static'] = sorted(set(d.get('static', [])) | {f'muscle.{n}_{s}' for n in STATIC for s in 'rl'})
    with open(PACK, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, separators=(',', ':'))
    print('motions.json:', {m: d['muscles'][f'muscle.{m}_r'] for m in T})


def check():
    """both Plays as written: how far each bone goes, whether the joints hold and nothing goes into anything, all along"""
    d = json.load(open(PACK, encoding='utf-8')); B, L = Body('r'), places(); MI, IS = joints(B); bad = 0
    umbo = B('malleus_r').vertices[B('malleus_r').vertices[:, 1].argmin()]
    for m in FACTOR:
        M = {}
        for b in BONES:
            x = d['motions'][f'{m}_{b}']; M[b] = Move(shift=np.array(x['slide']) / MM) if 'slide' in x else Move(unit(np.array(x['axis'])) * np.radians(x['to']), np.array(x['pivot']) / MM)
        goes = {'umbo': M['malleus'](umbo) - umbo, 'stapes, head': M['stapes'](L['stapes.head']) - L['stapes.head'], 'stapes, base': M['stapes'](L['stapes.base']) - L['stapes.base'], 'incus, long limb': M['incus'](L['incus.lenticular_process']) - L['incus.lenticular_process']}
        print(f'{m}, {FACTOR[m]} times larger than life:', ', '.join(f'{k} {np.linalg.norm(v):.2f} mm (in life {np.linalg.norm(v) / FACTOR[m] * 1000:.0f} micrometres)' for k, v in goes.items()))
        for t in np.linspace(0, 1, 6):
            a, b = MI.says(M['malleus'].part(t), M['incus'].part(t)), IS.says(M['incus'].part(t), M['stapes'].part(t), 0.3); ok = max(a[0], b[0]) < 0.06 and max(a[1], b[1]) < 0.06 and min(a[2], b[2]) > 0.75; bad += not ok
            print(f'  at {t:.1f}: malleus and incus {a[0]:.3f} mm into one another, gap {a[1]:.3f}, {a[2]:.0%} of the faces meet; incus and stapes {b[0]:.3f}, gap {b[1]:.3f}, {b[2]:.0%}{"" if ok else "   TOO FAR"}')
    print('EAR PLAYS:', 'FAIL' if bad else 'PASS'); return bad


if __name__ == '__main__':
    sys.exit(1 if check() else 0) if '--check' in sys.argv else write()

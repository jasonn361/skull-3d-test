"""The heads of a muscle meet along one clean line.

The painter (tools/soft_landmarks/build.py) reads off the atlas which head a place belongs to: the one whose own model lies
nearest. Where two heads touch, their models come through each other by turns, so scraps of the one lie in the other and the
border has teeth. This step gives every scrap on the skin of the muscle to the head it lies in, and draws the border where two
heads have the same share of the skin round a place. That is asked along the skin, not across a gap, so the free end of a head
stays its own. Both heads are cut along the same line, on every level of detail. Muscles whose heads are closed bodies that lie
side by side need none of this.

Run after the painter, before labels.py; a second run changes nothing (the painter's heads say only yes or no at each corner of
a triangle, the ones made here how far the border is):
    /tmp/bvenv/bin/python tools/landmark_levels/head_borders.py [--check] ["upper_limb_muscles muscle.deltoid"]"""
import base64, os, sys
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.special import erfinv

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import levels  # noqa: E402
from solid import B, P, Solid, unit  # noqa: E402

STEP = 0.0015       # m: the points of a muscle lie about this far apart
# the muscles whose heads have such borders, and how far round a place its skin is asked (m): about a twentieth of a head's width
WIDE = {'deltoid': 0.006, 'biceps_brachii': 0.006, 'triceps_brachii': 0.006, 'gastrocnemius': 0.008, 'flexor_carpi_ulnaris': 0.0045,
        'flexor_digitorum_superficialis': 0.004, 'pronator_teres': 0.004, 'masseter': 0.004, 'iliocostalis': 0.0033, 'longissimus': 0.003,
        'flexor_hallucis_brevis': 0.002, 'orbicularis_oculi': 0.0016, 'adductor_pollicis': 0.0016, 'digastric': 0.0008}
SCRAP = 0.05        # a piece of a head on the skin is a scrap when it is smaller than this share of the head


def heads_of(page, part):
    """The landmarks that are the heads of a muscle."""
    muscle, side = (part[:-2], '@' + part if part[-1] == 'l' else '') if part[-2:] in ('_r', '_l') else (part, '')
    names = [h['id'] for h in B.read(f'content/{page.rid}/subparts.json').get(part, [])]
    return [k for h in names for k in (f'{muscle}.{h}{side}', h + side) if k in page.marks and page.by[k]['part'] == part]


def as_painted(mark):
    """Whether a head is still as the painter left it."""
    return len(np.unique(np.abs(np.frombuffer(base64.b64decode(mark['full']['g']), np.int8)))) < 3


class Skin:
    """The points of a muscle that nothing of itself lies over, and which of them are neighbours."""

    def __init__(self, s, wide, step=STEP):
        self.s = s; self.at = np.flatnonzero(s.cast(s.p + s.n * 5e-5, s.n)[0] > wide); self.p, self.n, self.a = s.p[self.at], s.n[self.at], s.a[self.at]
        self.tree = cKDTree(self.p); two = self.tree.query_pairs(1.7 * step, output_type='ndarray'); self.two = two[(self.n[two[:, 0]] * self.n[two[:, 1]]).sum(1) > 0.3]
        m = len(self.p); i, j = self.two.T; own = np.arange(m)
        self.share = coo_matrix((np.ones(2 * len(i) + m), (np.r_[i, j, own], np.r_[j, i, own])), shape=(m, m)).tocsr() @ diags(self.a)
        self.share = diags(1 / np.asarray(self.share.sum(1)).ravel()) @ self.share; self.rounds = max(1, round((wide / (0.85 * step)) ** 2))

    def without_scraps(self, whose, n):
        """whose: the head of each point (n: how many there are). Every scrap given to the head it borders on most, and how much that was (m2)."""
        whose, given = whose.copy(), 0.0; i, j = self.two.T
        for _ in range(9):
            same = whose[i] == whose[j]; piece = connected_components(coo_matrix((np.ones(same.sum()), self.two[same].T), shape=(len(whose),) * 2), directed=False)[1]
            size, head = np.bincount(piece, self.a), np.zeros(piece.max() + 1, int); head[piece] = whose; most = np.zeros(n); np.maximum.at(most, head, size)
            a, b = self.two[~same].T; border = coo_matrix((np.ones(2 * len(a)), (np.r_[piece[a], piece[b]], np.r_[whose[b], whose[a]])), shape=(len(size), n)).toarray()
            scrap = (size < SCRAP * np.bincount(whose, self.a, n)[head]) & (size < most[head]) & border.any(1)
            if not scrap.any():
                break
            scrap &= size <= np.median(size[scrap]); hit = scrap[piece]; whose[hit] = border.argmax(1)[piece[hit]]; given += size[scrap].sum()      # (the smaller ones first: a scrap may lie in a scrap)
        return whose, given

    def line(self, whose, n):
        """Each head's share of the skin round every point, the border between them drawn smooth."""
        for _ in range(6):
            for _ in range(2):
                share = np.eye(n)[whose]
                for _ in range(self.rounds):
                    share = self.share @ share
                whose = share.argmax(1)
            whose, given = self.without_scraps(whose, n)
            if not given:
                break
        return share


def fields(bone, skin, share, wide, k):
    """For each head how far the points of a model lie from its border (m, below nought inside)."""
    far, i = skin.tree.query(bone['v'], k=k); near = np.maximum(far[:, :1], skin.s.step); w = np.exp(-(far / near) ** 2 / 2) * np.maximum(np.einsum('ijk,ik->ij', skin.n[i], unit(bone['n'])), 0.01)
    x = np.einsum('ij,ijk->ik', w / w.sum(1, keepdims=True), share[i]); out = []
    for h in range(x.shape[1]):
        other = np.delete(x, h, 1).max(1); out.append(-wide * 2 ** 0.5 * erfinv(np.clip((x[:, h] - other) / (x[:, h] + other + 1e-12), -0.995, 0.995)))
    return out


def job(arg):
    """One muscle: its heads' records and areas made anew, and what to say of them."""
    rid, part, wide, ids, L, marks = arg; s = Solid(B.meshes(rid, 'full')[part], STEP); q = np.array([(s.w * P.stored(marks[k]['full'], s.f)[s.tri]).sum(1) for k in ids]); n = len(ids) + 1
    whose = np.where((q < 0).any(0), q.argmin(0), len(ids)); skin = Skin(s, wide); clean, given = skin.without_scraps(whose[skin.at], n)
    share, out, text = skin.line(clean, n), [], []; moved = skin.a[share.argmax(1) != whose[skin.at]].sum()
    g = {lv: fields(B.meshes(rid, lv)[part], skin, share, wide, 24) for lv in B.LEVELS}
    for h, k in enumerate(ids):
        l, mark = dict(L[k]), dict(marks[k]); full = B.meshes(rid, 'full')[part]; now = P.Painted(full, g['full'][h])
        for lv in B.LEVELS:
            mark[lv] = P.packed(B.meshes(rid, lv)[part], g[lv][h])
        size = s.a[(s.w * P.stored(mark['full'], s.f)[s.tri]).sum(1) < 0].sum() * 1e6; text.append(f'{k.split("@")[0].split(".")[-1]} {marks[k]["mm2"]:.0f} > {size:.0f}'); mark['mm2'] = round(size)
        mark['a'] = [a if now.holds(a[:3]) else sum(now.middle(a[:3]), []) for a in mark['a']]
        if not now.holds(l['p']):
            P.pin(l, now, rid, part)
        out.append((k, l, mark))
    return out, f'{part}: scraps {given * 1e6:.0f} mm2, in all {moved * 1e6:.0f} mm2 go to another head; ' + ', '.join(text)


def main(check=False, only=('',)):
    pages, jobs, n = {}, [], 0
    for rid in [rid for rid, _, _ in levels.pages() if rid.endswith('_muscles')]:
        page = pages[rid] = P.Page(rid)
        for part in dict.fromkeys(l['part'] for l in page.L['landmarks']):
            wide = WIDE.get(part.split('.')[1].removesuffix('_r').removesuffix('_l')); ids = heads_of(page, part) if wide and any(o in f'{rid} {part}' for o in only) else []
            if ids and any(as_painted(page.marks[k]) for k in ids):
                jobs.append((rid, part, wide, ids, page.by, page.marks))
    new = {}
    for (rid, *_), (found, text) in P.shared_out(job, jobs):
        print(rid, text)
        for k, l, mark in found:
            new.setdefault(rid, {})[k] = l, mark; n += 1
    for rid, d in new.items():
        if not check:
            pages[rid].write(d)
    print(f'{n} heads ' + ('would get' if check else 'got') + ' a clean border'); return n


if __name__ == '__main__':
    flags = sys.argv[1:]; n = main('--check' in flags, [a for a in flags if not a.startswith('--')] or [''])
    sys.exit(1 if '--check' in flags and n else 0)

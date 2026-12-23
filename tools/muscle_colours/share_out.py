"""Shares the muscle reds of "Colour by bone" out over all muscles, so that two muscles that touch, or that are seen side by
side, never have the same one, and the longer their border the clearer the difference. Left and right of a muscle get the same.

usage: python3 tools/muscle_colours/share_out.py CONTACTS.json SEEN.json OUT.json
  CONTACTS.json  contacts.py; SEEN.json  [[part, part, border in px], ...] counted in pictures from all sides
"""
import json, math, random, sys, collections

# salmon, rose, bright, brick, wine, maroon, brown-red: seven are the fewest that keep every pair that touches apart
REDS = ['#D98778', '#CB5F59', '#C43E2F', '#B35E4D', '#A23A40', '#8A2B2C', '#80463D']
DARK = {'#8A2B2C': 1.0, '#80463D': 0.8, '#D98778': 0.7}   # kept for small and deep muscles where possible (times the area seen)


def base(x): return x[:-2] if x[-2:] in ('_r', '_l') else x


def lab(h):
    r, g, b = (((int(h[i:i + 2], 16) / 255 + 0.055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 255 / 12.92 for i in (1, 3, 5))
    l, m, s = (x ** (1 / 3) for x in (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b))
    return 0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s


def far(a, b): return 100 * math.dist(lab(a), lab(b))


def edges(contacts, seen):
    """({pair: weight} of the muscles that touch, the same of those only seen side by side): a longer border weighs more"""
    pale = {base(x) for x in contacts['pale']}; out = []
    for rows, k in ((contacts['contacts'], 0.02), (seen, 0.2)):
        top = {}
        for a, b, m in rows:
            a, b = sorted((base(a), base(b)))
            if a != b and a not in pale and b not in pale: top[a, b] = max(top.get((a, b), 0), m)
        out.append({e: math.sqrt(k * m) + 0.5 for e, m in top.items()})
    touch, side = out
    return {e: w + side.get(e, 0) for e, w in touch.items()}, {e: w for e, w in side.items() if e not in touch}


def share(touch, side, names, area, seed=1, rounds=900000):
    rnd = random.Random(seed); K = len(REDS); D = [[far(a, b) for b in REDS] for a in REDS]
    # the cost of a pair falls with the difference (a difference of 11 is plenty); the same red is ruled out for muscles that touch (ban)
    near = [[max(0, (11 / max(D[i][j], 3)) ** 2 - 1) for j in range(K)] for i in range(K)]
    nb = collections.defaultdict(list)
    for E, hard in ((touch, 1), (side, 0)):
        for (a, b), w in E.items():
            w *= 1 if hard else 0.5
            C = [[w * near[i][j] for j in range(K)] for i in range(K)]
            nb[a].append((b, C, hard)); nb[b].append((a, C, hard))
    own = {n: [DARK.get(c, 0) * 150 * area.get(n, 0) for c in REDS] for n in names}
    col = {n: rnd.randrange(K) for n in names}; busy = [n for n in names if nb[n]]; T0, T1 = 60.0, 0.05
    for s in range(rounds):
        T = T0 * (T1 / T0) ** (s / rounds); ban = 60 + 2000 * s / rounds; n = rnd.choice(busy); c = rnd.randrange(K); o = col[n]
        if c == o: continue
        d = own[n][c] - own[n][o]
        for m, C, hard in nb[n]: k = col[m]; d += C[c][k] - C[o][k] + hard * ban * ((c == k) - (o == k))
        if d <= 0 or rnd.random() < math.exp(-d / T): col[n] = c
    cost = sum(own[n][col[n]] for n in names) + sum(C[col[n]][col[m]] + 5000 * hard * (col[n] == col[m]) for n in nb for m, C, hard in nb[n]) / 2
    return cost, {n: REDS[c] for n, c in col.items()}


def report(E, col):
    same = [e for e in E if col[e[0]] == col[e[1]]]; d = sorted((far(col[a], col[b]), a, b) for a, b in E)
    return same, d


if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    contacts, seen = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])); touch, side = edges(contacts, seen['pairs'])
    names = sorted({base(x) for x in contacts['parts']}); area = collections.defaultdict(float)
    for k, v in seen['area'].items(): area[base(k)] = max(area[base(k)], v / max(seen['area'].values()))
    with ProcessPoolExecutor() as ex: runs = list(ex.map(share, *zip(*[(touch, side, names, dict(area), s) for s in range(16)])))
    cost, col = min(runs, key=lambda r: r[0]); same, d = report(touch, col); beside, _ = report(side, col)
    print(len(touch), 'pairs touch, same red:', len(same), same[:9], '| only seen side by side', len(side), 'same red:', len(beside), '| cost', [round(r[0]) for r in runs])
    print('smallest differences:', [(round(x, 1), a[7:], b[7:]) for x, a, b in d[:4]], 'used', dict(collections.Counter(col.values())))
    json.dump({p: col[base(p)] for p in contacts['parts']}, open(sys.argv[3], 'w'), indent=0)

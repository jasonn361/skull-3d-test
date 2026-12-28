"""Two landmarks that lie side by side have colours that the eye tells apart.

The tools that make landmarks hand out the colours of the palette in turn ("c" in landmark_regions*.json), the same one on
every part that a card shows on. So now and then two that lie side by side came out alike, or as orange beside yellow, and
look like one place. This step gives some of them another colour: always the change that helps most, as long as one helps more
than it costs.

What counts is what one sees (js/regions.js): of two landmarks on the same ground the upper one, and where that is a wash (a
whole part of a bone, k 0 or less) its colour mixed with the one that shines through it or with the part's own. Two that lie
side by side should be GOOD apart, with all landmarks shown and with the core ones alone; what they fall short of that counts,
the more the longer their border is, and twice where the core ones alone show it. A wash and the landmark that shines through
it should not mix to a dull brown or gray, and two cards on the same part should not have the same colour, if it can be. A card
that takes another colour than it had costs STAY, so that most keep theirs. On cartilage, which is green, no landmark is green
or teal, and on a muscle none is red. Of the colours that would do about equally well a card takes the one whose hue is
farthest from those beside it and from its ground, and no dark one (TASTE): so the heads of a muscle are green and violet, not
light and dark green, which on a round muscle look like light and shade.

The colours themselves are set here (PALETTE), for every page. None of them is a blue that could be taken for the highlight:
a picked part has a blue line and a blue glow round it (js/viewer.js SEL_COLOR), and beside a blue suture or round a muscle
head painted blue it could not be seen, or seemed to fill it (tests/tissue_colours.mjs measures them).

A landmark has the same colour on both sides of the body, and on every page that has its bone, if they agreed before. The
teeth are let be: they have more places on one ground than there are colours. Nerves and vessels are lines, not areas (NOT),
and a typical area is drawn pale, over all the others.

Run after order.py, on all pages or on those named; a second run changes nothing:
    /tmp/bvenv/bin/python tools/landmark_levels/colours.py [--check] ["upper_limb "]     (--check: writes nothing)"""
import colorsys, glob, json, os, re, sys
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import levels, order  # noqa: E402
from levels import B, P, np  # noqa: E402
from solid import Solid  # noqa: E402

NOT = ('_nerves', '_vessels')
TOUCH = 0.0015      # m: two landmarks this close to each other lie side by side
LONG = 0.01         # m: a border this long or longer counts in full
GOOD, FAR = 0.16, 0.05      # so far apart (seen()) should be what one sees of two landmarks side by side, and the colours of two cards on one part
VIVID, WIDE = 0.12, 0.0001  # a wash and what shines through it should mix to a colour at least so far from gray; m2: a place this large or larger counts in full
BESIDE, ALIKE = 10, 20      # what a border between two of one colour counts beside two cards of one colour that do not touch, and what it counts besides
STAY = 1.0          # what it costs that a card gets another colour
TASTE, HUES = 0.3, 0.3      # what counts between colours that do about equally well, and how far apart two hues (lightness counts half) are far enough
PALETTE = ('#F0616D #0F6B6B #2FBF86 #F3A21B #9A6CF0 #F06FB3 #17B3C1 #93C535 #F07C38 #4F3DB8 #E7C320 #BD56C6 '
           '#74284C #A83A6A #7C2F8A #C86A93').split()     # the landmarks' own twelve, and four wine reds for the joints and sutures of the skull
OWN, MOST = 12, len(PALETTE)
GROUND = {'bone': '#F0E4CB', 'cartilage': '#93CEB0', 'muscle': '#C9675C'}    # what shines through a wash where nothing else does (js/viewer.js, js/tissue.js)
LOST = 0.09         # a colour this close to the muscle's (seen()) is hard to see on it


def rgb(colour):
    return np.array([int(colour[i:i + 2], 16) for i in (1, 3, 5)]) / 255


def seen(c):
    """Colours (red, green, blue) as the eye takes them (OKLab, Ottosson 2020): two that look alike lie close together."""
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    lms = np.cbrt(c @ np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566], [0.0883024619, 0.2817188376, 0.6299787005]]).T)
    return lms @ np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099], [0.0259040371, 0.7827717662, -0.8086757660]]).T


def lost(colour, ground):
    """A colour that cannot be seen well on that ground: on cartilage green and teal (js/tissue.js, clearOfCartilage: and blue,
    with which it would look picked), on a muscle red."""
    if ground == 'cartilage':
        return 75 <= colorsys.rgb_to_hsv(*rgb(colour))[0] * 360 <= 215
    return ground == 'muscle' and np.linalg.norm(seen(rgb(colour)) - seen(rgb(GROUND['muscle']))) < LOST


def ground_of(d):
    """What a part of a model list is made of (cartilage: js/tissue.js, isCartilage)."""
    return 'cartilage' if d.get('layer') == 'cartilage' or d.get('class', '').endswith('cartilage') else 'muscle' if d.get('layer') == 'muscle' else 'bone'


def palettes(check):
    """Every page has the colours of PALETTE; how many had others."""
    n = 0
    for p in sorted(glob.glob(os.path.join(B.ROOT, 'models/*/landmark_regions*.json'))):
        t = open(p, encoding='utf-8').read(); m = re.search(r'"palette": ?(\[[^\]]*\])', t); new = json.dumps(PALETTE[:len(json.loads(m[1]))], separators=(',', ':'))
        if json.loads(m[1]) != json.loads(new):
            n += 1; print(f'{os.path.relpath(p, B.ROOT)}: ' + ('has' if check else 'had') + ' other colours')
            if not check:
                open(p + '.new', 'w', encoding='utf-8').write(t[:m.start(1)] + new + t[m.end(1):]); os.replace(p + '.new', p)
    return n


def job(arg):
    """What one sees side by side on a part: {(upper, lower, upper, lower of the other): how much it counts}, the lower one None
    unless the upper one is a wash (then what shines through it, or the ground), and both None: a wash over a landmark as it
    is; and the landmarks there."""
    model, part, marks, core, ground = arg; s = Solid.of(model, part); names = sorted(marks, key=lambda k: marks[k]['z']); on = [order.ground(s, marks[k]) for k in names]; out = {}
    lower = [None, ground, *names]; n = len(lower)
    wash = np.array([marks[k].get('k', 1) <= 0 for k in names]); drawn = [i for i, k in enumerate(names) if 'line' not in marks[k]]
    stripes = lambda a, b: 1 if core[a] == core[b] else 0.5      # (one of two that differ in their stripes is told apart by them)
    for some, much in ((drawn, 1), ([i for i in drawn if core[names[i]]], 2)):
        top, low = np.full((2, len(s.p)), -1)
        for i in some:
            top[on[i]] = i
            if not wash[i]:
                low[on[i]] = i
        low[(top >= 0) & ~wash[top]] = -2; what = np.where(top < 0, -1, top * n + low + 2); tell = lambda c: (names[c // n], lower[c % n])
        for c in np.unique(what[top >= 0]):
            if c % n > 1:
                out[(*tell(c), None, None)] = max(out.get((*tell(c), None, None), 0), much * min(1, s.a[what == c].sum() / WIDE))
            x = s.near(s.p[what == c], TOUCH) & (top >= 0) & (top != c // n)
            for d in np.unique(what[x]):
                if c < d:
                    pair = (*tell(c), *tell(d)); out[pair] = max(out.get(pair, 0), much * stripes(pair[0], pair[2]) * max(0.1, min(1, s.a[x & (what == d)].sum() / TOUCH / LONG)))
        for i in (i for i, k in enumerate(names) if 'line' in marks[k] and (core[k] or much == 1)):      # (a line over all the others)
            for d in np.unique(what[on[i] & (top >= 0)]):
                pair = (names[i], None, *tell(d)); out[pair] = max(out.get(pair, 0), much / 2)
    return out, names


def suits(k, look, grounds):
    """The colours of a palette that a card may have. grounds: what it lies on."""
    few = range(len(look)) if len(look) <= OWN else range(OWN, len(look)) if k.split()[-1].startswith('joint.') else range(OWN)
    return [q for q in few if not any(lost(look[q], g) for g in grounds)] or list(few)


class Choice:
    """What one sees with each colour, alone, over another one or over the ground, and how much two of them side by side count."""

    def __init__(self, palette):
        own = np.array([rgb(c) for c in palette] + [rgb(palette[0])] * (MOST - len(palette))); under = np.vstack([own, [rgb(c) for c in GROUND.values()]]); self.wide = len(under)
        shown = seen(np.vstack([own, (own[:, None] / 2 + under[None] / 2).reshape(-1, 3)])); self.far = np.linalg.norm(shown[:, None] - shown[None], axis=2); dull = np.maximum(0, 1 - np.hypot(*shown[:, 1:].T) / VIVID) ** 2
        self.price = BESIDE * np.pad(np.maximum(0, 1 - self.far / GOOD) ** 2 + ALIKE / BESIDE * (self.far < 0.02), (0, 1)); self.price[-1, :-1] = self.price[:-1, -1] = BESIDE * dull
        self.far = np.pad(self.far, (0, 1), constant_values=9); self.same = np.maximum(0, 1 - self.far[:MOST, :MOST] / FAR) ** 2
        hue = shown * [0.5, 1, 1]; near = lambda a, b: np.maximum(0, 1 - np.linalg.norm(a[:, None] - b[None], axis=2) / HUES) ** 2; self.near = np.pad(near(hue, hue), (0, 1))
        self.stand = {g: near(hue[:MOST], seen(rgb(c))[None] * [0.5, 1, 1])[:, 0] + (shown[:MOST, 0] < 0.5) for g, c in GROUND.items()}

    def shown(self, upper, lower, now, k=None, q=None):
        """The number of what one sees where a card is the upper one (None: the last one, for a mixed colour as it is); of card k
        with the colours q."""
        if upper is None:
            return -1
        c = q if upper == k else now[upper]
        return c if lower is None else MOST + c * self.wide + (MOST + list(GROUND).index(lower) if lower in GROUND else q if lower == k else now[lower])


def chosen(cards, sides, mates, colour, look, lies, choice):
    """New colours for some of the cards. sides: {what one sees side by side (as job() tells it): how much it counts}; mates:
    {card: the others on its parts}; lies: {card: what it lies on}."""
    now, best, mine = dict(colour), {}, {}
    for side in sides:
        for k in {*side} & {*cards}:
            mine.setdefault(k, []).append(side)

    def weigh(k):
        may = np.array(suits(k, look[k], lies[k])); q = np.append(may, now[k]); others = [now[b] for b in mates[k]]
        cost = STAY * (q != colour[k]) + choice.same[q][:, others].sum(1); taste = np.max([choice.stand[g][q] for g in lies[k]], axis=0) + choice.near[q][:, others].sum(1) / 2
        for a, b, c, d in mine.get(k, ()):
            both = choice.shown(a, b, now, k, q), choice.shown(c, d, now, k, q); cost = cost + sides[a, b, c, d] * choice.price[both]; taste = taste + sides[a, b, c, d] * choice.near[both]
        gain = np.round(cost[-1] - cost[:-1] + 1000 * (now[k] not in may), 6); i = int(np.where(gain > 0, cost[:-1] + TASTE * taste[:-1], np.inf).argmin()); best[k] = (gain[i], int(may[i]))
    for k in cards:
        weigh(k)
    while best and best[k := max(cards, key=lambda k: (best[k][0], k))][0] > 0:
        now[k] = best[k][1]
        for b in {k, *mates[k]} & best.keys():
            weigh(b)
    return now


def main(check=False, only=('',)):
    other = palettes(check); pages = {rid: P.Page(rid) for rid, *_ in levels.pages() if not rid.endswith(NOT)}; card = lambda k: k.split('@')[0]; was, on, jobs = {}, {}, []
    for rid, page in pages.items():
        for k in sorted(page.marks, key=lambda k: '@' in k):    # (the right one of a pair, which has the plain name, comes first)
            was.setdefault((rid, card(k)), page.marks[k]['c'])
    for rid, k in was:
        on.setdefault(k, []).append(rid)
    # a card has one colour, on both sides of the body and on all pages that agree on it
    name = lambda rid, k: k if k is None or k in GROUND or len({was[r, k] for r in on[k]}) == 1 else f'{rid} {k}'; colour = {name(*at): c for at, c in was.items()}
    look, lies, sides, mates, n, both = {}, {}, {}, {}, 0, 0; defs = {}
    for rid, page in pages.items():
        parts = {}; palette = PALETTE[:len(next(iter(page.R.values()))['palette'])]; first = {c['id'] for c in B.read(f'content/{rid}/cards.json')['cards'] if c.get('depth') != 'all'}
        for l in page.L['landmarks']:
            mark = page.marks.get(l['id'], {}); full = mark.get('full', {}); model = rid if l['part'] in B.meshes(rid, 'full') else B.bone_home(l['part'])
            if not mark:
                continue
            k = name(rid, card(l['id'])); look[k] = palette
            if model and model not in defs:
                m = B.read(B.REG[model].get('manifest') or f'models/{model}/manifest.json'); defs[model] = {d['id']: d for d in m['parts'] + m.get('auxParts', [])}
            ground = ground_of(defs[model].get(l['part'], {})) if model else 'bone'; lies.setdefault(k, set()).add(ground)
            if model and not l['part'].startswith('tooth') and 'typical_area' not in mark and 'tube' not in full and {'t', 'l', 'd'} & set(full):
                marks, core, _ = parts.setdefault((model, l['part']), ({}, {}, ground)); marks[l['id']] = {**mark, **({'line': 1} if 'curve' in l else {})}; core[l['id']] = l.get('card', card(l['id'])) in first
        jobs += [(rid, model, part, *x) for (model, part), x in parts.items() if len(x[0]) > 1]
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count()), mp_context=get_context('fork')) as pool:
        for (rid, *_), (seen_there, names) in zip(jobs, pool.map(job, [j[1:] for j in jobs], chunksize=1)):
            at = {k: name(rid, card(k)) for k in names}
            for k in at.values():
                mates.setdefault(k, set()).update({*at.values()} - {k})
            for side, much in seen_there.items():
                side = tuple(at.get(x, x) for x in side)
                if side[0] != side[2]:
                    side = min(side, side[2:] + side[:2], key=str); sides[side] = max(sides.get(side, 0), much)
    mates = {k: mates.get(k, set()) for k in look}; asked = {name(rid, k) for rid, k in was if any(f'{rid} '.startswith(o) for o in only)}; choice = Choice(max(look.values(), key=len)); new = chosen(sorted(asked & set(mates)), sides, mates, colour, look, lies, choice)
    apart = lambda side, of: choice.far[choice.shown(*side[:2], of), choice.shown(*side[2:], of)]; count = lambda of: ', '.join(str(sum(apart(x, of) < d for x in sides)) for d in (0.05, 0.1, 0.15)); dull = lambda of: sum(choice.price[choice.shown(*x[:2], of), choice.shown(*x[2:], of)] > 1 for x in sides if None in x[::2])
    for k in sorted(k for k in colour if new[k] != colour[k]):
        near = min((x for x in sides if k in x), key=lambda x: apart(x, colour), default=None)
        print(f'{k}: {colour[k]} > {new[k]}' + (f', was {apart(near, colour):.2f} from {" on ".join(x for x in (near[2:] if k in near[:2] else near[:2]) if x)}, now {min(apart(x, new) for x in sides if k in x):.2f} from the nearest' if near else ''))
    print(f'side by side and closer than 0.05, 0.1, 0.15: {count(colour)} and now {count(new)} of {sum(None not in x[::2] for x in sides)}; dull: {dull(colour)} and now {dull(new)}'); colour = new
    for rid, page in pages.items():
        new = {k: (page.by[k], {**m, 'c': c}) for k, m in page.marks.items() if (c := colour[name(rid, card(k))]) != m['c'] and name(rid, card(k)) in asked}
        cards = {card(k) for k in new}; n += sum(colour[name(rid, k)] != was[rid, k] for k in cards); both += sum(colour[name(rid, k)] == was[rid, k] for k in cards)
        if new and not check:
            page.write(new)
    print(f'{n} cards ' + ('would get another colour' if check else 'got another colour') + f', {both} the same one on both sides')
    return n + both + other


if __name__ == '__main__':
    flags = sys.argv[1:]; check = '--check' in flags; n = main(check, [a for a in flags if not a.startswith('--')] or [''])
    sys.exit(1 if check and n else 0)

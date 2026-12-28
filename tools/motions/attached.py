"""What belongs to a muscle while it plays: motions.json "tendons" and "fastened".

The person, 2026-12-22: "Some of the tendons disappear when the animation play like the achilles heel". A Play knew the muscles
that work, are stretched or are pulled along, and the bones that move, but neither of these:

tendons: { a tendon that is a part of its own: [its muscles] }: the calcaneal tendon, the iliotibial tract, the epicranial
  aponeurosis, the linea alba ... turn no joint and have no Play. "Show only affected
  muscles" took the calcaneal tendon away from under the gastrocnemius. A part is one when all of it is marked as tendon
  (tools/tendons/REPORT.json). Its muscles are those that arise from it, insert on it or run out into it by the origin and
  insertion rows of the relations, and those that its own fact says form it or lie in it (COURSE).
fastened: { muscle: [bones] }: the bones and cartilages it arises from and inserts on, by the same rows and the facts behind
  them. A muscle pulls on both its ends, so neither goes see-through while it plays (js/play_view.js).
onto: { muscle: [such a tendon] }: a muscle that reaches no bone at one end, only the tendon it runs out into: it goes along with
  the bones that the tendon lies on. The tensor fasciae latae ends in the iliotibial tract, and its lower end stayed behind, up
  to 44 mm, when the thigh turned (2026-12-23). tools/sheets/content.py names the heads of the quadriceps the same way.

Both from the packs' relations.json and facts.json (two sources each); a row can stand in the bone's pack or in the muscle's.
usage: python3 tools/motions/attached.py        (any time after the layers' builders)"""
import glob, json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
COURSE = {
    'muscle.inguinal_ligament': ['muscle.external_oblique'],  # f.inguinal_ligament.course
}
ONTO = {'muscle.tensor_fasciae_latae': 'muscle.iliotibial_tract'}   # f.muscle.tensor_fasciae_latae.insertion
ENDS = ('origin', 'insertion')
bare = lambda i: re.sub(r'_[rl]$', '', i)
side = lambda i: i[-2:] if i[-2:] in ('_r', '_l') else ''


def load(p): return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def all_tendon(report):
    """the parts of tools/tendons/REPORT.json that are tendon from end to end"""
    return {i for parts in report.values() for i, r in parts.items() if r['tendon_share'] > 0.95}


def bones():
    """every bone and cartilage that is a part of a model"""
    out = set()
    for p in glob.glob(os.path.join(ROOT, 'models/**/manifest.json'), recursive=True):   # (models/manifest.json is the skull's)
        out |= {q['id'] for q in load(p)['parts'] if q.get('layer') in (None, 'bone', 'cartilage') and q.get('material') != 'tooth'}
    return out


def part_of(place, there):
    """the part a place lies on, without its side: hip_bone.iliac_crest, larynx.thyroid_cartilage.oblique_line, cartilage.costal_5_r"""
    names = place.split('.')
    for n in range(len(names), 0, -1):
        if bare('.'.join(names[:n])) in there: return bare('.'.join(names[:n]))


def main():
    pale, every = all_tendon(load('tools/tendons/REPORT.json')), bones()
    there = {bare(b) for b in every}
    packs = [os.path.dirname(p) for p in sorted(glob.glob(os.path.join(ROOT, 'content/*/relations.json')))]
    rows = [r for p in packs for r in load(os.path.join(p, 'relations.json'))['relations'] if r['type'] in ENDS]
    facts = [f for p in packs if os.path.exists(os.path.join(p, 'facts.json')) for f in load(os.path.join(p, 'facts.json'))['facts'] if f.get('relation') in ENDS]
    on = {}
    for r in rows: on.setdefault(r['a'], set()).add(part_of(r['b'], there))
    for f in facts:
        for a in [f['about']] if isinstance(f['about'], str) else f['about']: on.setdefault(a, set()).update(part_of(b, there) for b in f.get('bones') or [])
    for p in sorted(glob.glob(os.path.join(ROOT, 'content/*/motions.json'))):
        layer = os.path.basename(os.path.dirname(p)); d = load(p); was = json.dumps(d)
        parts = [q['id'] for q in load(f'models/{layer}/manifest.json')['parts']]
        of = {bare(i): set(COURSE.get(bare(i), [])) for i in parts if i in pale}
        for r in rows:
            for a, b in ((r['a'], r['b']), (r['b'], r['a'])):
                if a in of and b.startswith('muscle.') and b not in of: of[a].add(b)
        # (of the same side, where a tendon or a bone has one)
        tendons = {i: [m for m in parts if bare(m) in of[bare(i)] and side(i) in ('', side(m))] for i in parts if i in pale}
        fastened = {m: sorted(b for b in every if bare(b) in on.get(bare(m), ()) and (side(b) in ('', side(m)) or not side(m))) for m in d['muscles']}
        for k, v in (('tendons', tendons), ('fastened', fastened)):
            d.pop(k, None); v = {i: l for i, l in v.items() if l}
            if v: d[k] = v
        for m, t in ONTO.items():
            for x in parts:
                if bare(x) == m: d.setdefault('onto', {})[x] = [i for i in tendons if bare(i) == t and side(i) == side(x)]
        if json.dumps(d) != was: json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        for i, ms in d.get('tendons', {}).items(): print(f'{layer}: {i} of {", ".join(m.replace("muscle.", "") for m in ms)}')
        print(f'{layer}: on no bone: {", ".join(sorted({bare(m).replace("muscle.", "") for m in d["muscles"] if not fastened[m]})) or "none"}')


if __name__ == '__main__': main()

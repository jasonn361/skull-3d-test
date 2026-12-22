"""A view of several layers together plays what each layer's own view plays (2026-12-22).

Such a view merges its layers' motions.json into one, the later file's entries over the earlier one's (js/motion_ui.js, in the
order js/mix.js gives them). Two files with different entries of the same name then change one another's Plays: the three trunk
layers each held a copy of the others' motions, and once one was worked out anew, 20 muscles played otherwise with all layers
on than with their own alone. This compares every muscle's and every group's Play in both.

usage: python3 tools/motions/merge_check.py    last line: "MERGE CHECK: PASS|FAIL"
"""
import json, os, re, sys

ROOT = os.environ.get('SITE') or os.path.join(os.path.dirname(__file__), '..', '..')


def files():
    """the layers' motions files in the order js/mix.js puts the layers in: the registry's (index.html) mix_order, then the rest"""
    page = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    order = json.loads(re.search(r'"mix_order":(\[[^\]]*\])', page).group(1))
    has = list(dict.fromkeys(re.findall(r'"motions":"content/([a-z_]+)/motions\.json"', page)))
    return sorted(has, key=lambda l: order.index(l) if l in order else len(order) + has.index(l))


def plays(d):
    """what each Play does: its movements with their joints, all that js/muscle_motion.js reads of them"""
    def turn(i):
        m = {k: v for k, v in d['motions'].get(i, {}).items() if k not in ('frame', 'range')}
        j = d.get('joints', {}).get(m.get('joint'), {})
        return m | {k: m.get(k, j.get(k)) for k in ('pivot', 'axis', 'along', 'band', 'order', 'moving')}
    out = {k: [turn(i) for i in l] for k, l in d['muscles'].items()}
    return out | {k: [turn(i) for i in p['motions']] for k, p in d.get('plays', {}).items()} | {f'join {k}': j for k, j in d.get('joins', {}).items()}


def main():
    own = {l: json.load(open(os.path.join(ROOT, 'content', l, 'motions.json'), encoding='utf-8')) for l in files()}
    one = {}
    for d in own.values():
        for k, v in d.items():
            if isinstance(v, dict): one[k] = {**one.get(k, {}), **v}
    both, bad = plays(one), 0
    for l, d in own.items():
        for k, p in plays(d).items():
            if both[k] != p: bad += 1; print('FAIL', l, k)
    print('MERGE CHECK: ' + ('FAIL' if bad else 'PASS'))
    sys.exit(1 if bad else 0)


main()

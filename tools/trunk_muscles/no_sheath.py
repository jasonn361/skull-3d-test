"""The rectus sheath is not on the model any more (tools/trunk_muscles/free_rectus.py; person 2026-12-22: "remove the
sheath for the rectus abdominus"): what the packs say of it, after that.

  stays   its card, its names, its fact and its rows (content/index.json: in3d false, as for every thing that has words but
          no model), so that a note made on it keeps its name and the bones it is fastened to still say so
  new     a line on the card of the rectus abdominis: the sheath, its two layers, the arcuate line, and that the model
          leaves it out
  goes    from the parts list, from its group, from the movements, from the list of parts per region (the gate), and
          the five cards of the places where the model was fastened to the bones
Then the questions of the region are made again, without it:
    python3 tools/trunk_muscles/no_sheath.py && python3 tools/soft_questions/build.py thorax_muscles
Safe to run again. The layout of each file is kept."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'relations'))
from names import written  # noqa: E402

PACK = 'content/thorax_muscles/'
IT, SIDES = 'muscle.rectus_sheath', ('muscle.rectus_sheath_r', 'muscle.rectus_sheath_l')
LINE = {
    'vi': 'Cơ nằm trong bao cơ thẳng bụng, do cân các cơ bụng rộng tạo nên: lá trước phủ suốt chiều dài cơ, lá sau chỉ có ở trên đường cung (khoảng giữa rốn và xương mu). '
          'Mô hình không có bao này, để thấy rõ cơ.',
    'en': 'The muscle lies in the rectus sheath, formed by the aponeuroses of the flat abdominal muscles: the anterior layer covers the whole muscle, the posterior layer is present '
          'only above the arcuate line (about midway between the umbilicus and the pubis). The model leaves the sheath out so that the muscle can be seen.',
    'facts_in_text': [IT.replace('muscle.', 'f.') + '.course'],
}


def change(path, how):
    p = os.path.join(ROOT, path); text = open(p, encoding='utf-8').read(); doc = json.loads(text); how(doc); new = written(text, doc)
    if new != text:
        open(p, 'w', encoding='utf-8').write(new); print('  changed', path)


def out_of(o):
    """without the sheath's parts, wherever a list or a table names them (and what is named after them: "arm_hang__rectus_sheath_r_front")"""
    named = lambda x: isinstance(x, str) and re.search(r'(^|__|\.)rectus_sheath_[rl](_|$)', x)   # noqa: E731
    if isinstance(o, dict):
        for k in [k for k in o if named(k)]:
            del o[k]
        for v in o.values():
            out_of(v)
    elif isinstance(o, list):
        o[:] = [x for x in o if not named(x)]
        for v in o:
            out_of(v)


def cards(doc):
    doc['cards'] = [c for c in doc['cards'] if not (c.get('type') == 'landmark' and c.get('part') == IT)]
    core = next(c for c in doc['cards'] if c['id'] == 'muscle.rectus_abdominis')['text']['core']
    core[:] = [x for x in core if x['facts_in_text'] != LINE['facts_in_text']]
    core.insert(next(k for k, x in enumerate(core) if 'f.rectus_abdominis.tendinous_intersections' in x['facts_in_text']) + 1, LINE)


def entities(doc):
    for e in doc['entities']:
        if IT in (e.get('members') or []):
            e['members'].remove(IT)


def index(doc):
    doc['entities'][IT]['in3d'] = False


def regions(doc):
    for part in walk(doc):
        if IT in part:
            part.remove(IT)


def walk(o):
    if isinstance(o, list):
        yield o
    for v in o.values() if isinstance(o, dict) else o if isinstance(o, list) else ():
        yield from walk(v)


if __name__ == '__main__':
    for path, how in ((PACK + 'tree.json', out_of), (PACK + 'motions.json', out_of), (PACK + 'cards.json', cards), (PACK + 'entities.json', entities),
                      ('content/index.json', index), ('content/textbook_regions.json', regions)):
        change(path, how)

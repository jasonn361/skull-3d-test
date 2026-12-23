""""Name it" questions for a cartilage member with fewer than four parts (the nose has three): tools/soft_questions
asks "name it" only among four parts of the same pack, so here the other choices are the member's own other parts and
the neighbours named in the data file (NAME_IT_WITH: cards of the region they always load with, e.g. the nasal bone).
Only names; no text claims. Each question carries its own prompt, "Which part is highlighted?": the app's fixed prompt
would ask "Which cartilage ...", and that alone would rule out the neighbour among the choices that is no cartilage (the
nasal bone, an articular disc). Run after tools/soft_questions/build.py <member>:
    python3 tools/cartilage/questions.py nose
Idempotent: its questions carry "by": TAG and are replaced on every run; the others are left alone."""
import hashlib, importlib.util, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
TAG = 'tools/cartilage'
PROMPT = {'vi': 'Phần được tô sáng là phần nào?', 'en': 'Which part is highlighted?'}


def main(name):
    spec = importlib.util.spec_from_file_location('data_' + name, os.path.join(HERE, f'data_{name}.py'))
    D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    p = os.path.join(ROOT, 'content', D.MEMBER, 'questions.json')
    Q = json.load(open(p, encoding='utf-8'))
    Q['questions'] = [q for q in Q['questions'] if q.get('by') != TAG]
    have = {q['id'] for q in Q['questions']}
    index = json.load(open(os.path.join(ROOT, 'content/index.json'), encoding='utf-8'))['entities']
    extra = list(getattr(D, 'NAME_IT_WITH', []))
    for x in extra:
        if x not in index:
            sys.exit(f'NAME_IT_WITH: {x} is not an entity')
    made = 0
    for e in D.PARTS:
        qid = 'name_it.identity:' + e
        if qid in have:
            continue
        others = [x for x in D.PARTS if x != e] + extra
        if len(others) < 3:
            sys.exit(f'{e}: fewer than three other choices')
        opts = sorted(others[:3], key=lambda x: hashlib.md5((e + '|' + x).encode()).hexdigest())
        q = {'item': e, 'depth': 'core', 'id': qid, 'kind': 'name_it', 'template': 'identity', 'facts': [], 'prompt': dict(PROMPT),
             'options': [e] + opts, 'by': TAG}
        at = next((i for i, x in enumerate(Q['questions']) if x.get('item') == e), len(Q['questions']))
        Q['questions'].insert(at, q)
        made += 1
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(Q, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print(D.MEMBER, 'name it questions added', made, '| all', len(Q['questions']))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: questions.py <data name>')
    main(sys.argv[1])

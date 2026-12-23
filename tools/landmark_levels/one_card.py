"""One place, one card. A landmark that stood on two cards keeps one of them, and content/renames.json sends the other's id to
it ("scapula.glenoid_process": "scapula.lateral_angle"). The app reads whatever was made under the old id as the card's that
stays: review answers, tests, label pages, marked pages and 3D pictures (js/content.js nowId); the records themselves are never
changed. This takes the old card out of the files: its place and painted area, its card, facts, tips, Latin and search entry
and its own questions. Where it was a wrong choice of another landmark's question, choices.py puts another one.

What the old card said and the one that stays did not, and its names (content/alt_names.json; the typed answers its question
took) are moved by hand first. An old id that is no landmark is let be.

Run before shapes.py, and once more with --check after choices.py: it then names the files that still have an old id and
fails. A second run changes nothing:
    /tmp/bvenv/bin/python tools/landmark_levels/one_card.py [--check]"""
import glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from solid import B, P, rewrite  # noqa: E402

SHARED = ('content/index.json', 'content/alt_names.json', 'content/latin_names.json', 'tools/latin_names/auto.json')
LISTS = ('landmarks', 'contains', 'neighbours')     # (of a card, a card and a fact: the landmarks they name)


def files(*names):
    return [os.path.relpath(p, B.ROOT) for x in names for p in sorted(glob.glob(os.path.join(B.ROOT, x)))]


def there(p):
    return open(os.path.join(B.ROOT, p), encoding='utf-8').read()


def change(p, take):
    """A file as take() leaves it, written if that is another one."""
    d = B.read(p)
    if take(d):
        rewrite(d, p); print(f'{p}: taken out')


def rows(d, key, out):
    """A list without the rows that out() names. How many went."""
    have = d[key]; d[key] = [r for r in have if not out(r)]; return len(have) - len(d[key])


def models(old):
    """The places on the models and what is painted there, on every page and every level."""
    for home in dict.fromkeys(os.path.dirname(p) for p in files('models/*/landmarks.json')):
        page = P.Page(os.path.basename(home)) if any(k in there(f'{home}/landmarks.json') for k in old) else None
        gone = [k for k, l in page.by.items() if l.get('card', k.split('@')[0]) in old] if page else []
        if gone:
            page.L['landmarks'] = [l for l in page.L['landmarks'] if l['id'] not in gone]
            for r in page.R.values():
                r['marks'] = {k: m for k, m in r['marks'].items() if k not in gone}
            m = B.read(f'{home}/manifest.json'); m['landmarks']['count'] = len(page.L['landmarks']); page.write({}); rewrite(m, f'{home}/manifest.json'); print(f'{home}: {", ".join(gone)} taken off')


def content(home, old):
    def cards(d):
        n = rows(d, 'cards', lambda c: c['id'] in old)
        return n + sum(rows(c, x, old.__contains__) for c in d['cards'] for x in LISTS if x in c)

    def facts(d):
        n = rows(d, 'facts', lambda f: f['about'] in old)
        return n + sum(rows(f, x, old.__contains__) for f in d['facts'] for x in LISTS if x in f)

    for x, take in (('cards', cards), ('facts', facts), ('questions', lambda d: rows(d, 'questions', lambda q: q['item'] in old)), ('tips', lambda d: [d['parts'].pop(k) for k in old if k in d.get('parts', {})])):
        if os.path.exists(os.path.join(B.ROOT, p := f'{home}/{x}.json')) and any(k in there(p) for k in old):
            change(p, take)


def main(check=False):
    sent = B.read('content/renames.json')['renames']; cards = {c['id']: c['type'] for p in files('content/*/cards.json') for c in B.read(p)['cards']}
    old = {k for k, now in sent.items() if cards.get(k, cards.get(now)) == 'landmark'}
    lost = [f'{k}: the card it is sent to, {sent[k]}, is not there' for k in old if sent[k] not in cards]
    if not check and not lost:
        models(old)
        for home in files('content/*/'):
            content(home.rstrip('/'), old)
        for p in SHARED:
            change(p, lambda d: [t.pop(k) for t in (d.get('names', d.get('entities', d)),) for k in old if k in t])
    left = [f'{p}: still has {k}' for p in files('content/*/*.json', 'content/*.json', 'models/*/landmark*.json', 'tools/latin_names/*.json') if p != 'content/renames.json' for k in old if f'"{k}"' in there(p) or f'"{k}@' in there(p) or f':{k}"' in there(p)]
    print('\n'.join([*lost, *left, f'{len(old)} landmarks whose card was joined to another: ' + ('NOT DONE' if lost or left else 'done')]))
    return 1 if check and (lost or left) or lost else 0


if __name__ == '__main__':
    sys.exit(main('--check' in sys.argv[1:]))

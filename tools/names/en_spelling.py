"""English names in one form.

1. WORDS  a hyphen where two vowels meet, as Terminologia Anatomica (1998) writes it ("proximal
radio-ulnar joint", A03.5.09.004). Most of the app's names had it (atlanto-axial, coraco-acromial, thyro-arytenoid, the
sacro-iliac ligaments); these words stood both with it and without it, so that a joint and its own ligaments were
spelled in two ways (coordinator, 2026-12-28: "Decide by VTT and Terminologia Anatomica").

2. ARTICLE  "attachment of the dorsal radio-ulnar ligament to the radius": a ligament's name takes its article there, as in
the packs written later and inside a sentence (coordinator's reading, 2026-12-28). A muscle's name has none, nor has a
name with a number (intervertebral disc C2–C3).

Every English text takes these forms: names, labels, sentences, questions. An accepted typed answer keeps
the closed form beside it; the search and the typed answers take every name without its hyphen too (js/search_match.js,
js/questions.js), because many books write "sacroiliac". The words of a source (its title, a quotation) stay as they are.

tools/names/vtt_names.py runs this too, so one command follows any builder. Idempotent.

    python3 tools/names/en_spelling.py            writes what is left to do
    python3 tools/names/en_spelling.py --check    writes nothing; exit 1 with a list when something is left to do
"""
import glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtt_names import ROOT, load, low, save  # noqa: E402

WORDS = {
    'sacroiliac': 'sacro-iliac',
    'radioulnar': 'radio-ulnar',
    'humeroulnar': 'humero-ulnar',
    'cricoarytenoid': 'crico-arytenoid',
    'thyroepiglottic': 'thyro-epiglottic',
    'hyoepiglottic': 'hyo-epiglottic',
    'aryepiglottic': 'ary-epiglottic',
    'ilioinguinal': 'ilio-inguinal',
}
# (whole words of running text: not a piece of an id or of an address)
WORD = re.compile(r'(?<![\w./-])(' + '|'.join(WORDS) + r')(?![\w./-]*[_/])(?!\w)', re.I)


# (the names that tools/soft_landmarks/attach_names.py makes, and the questions that hold one; a disc named by its
# vertebrae takes no article: "attachment of intervertebral disc C2–C3 to the axis")
ARTICLE = re.compile(r'^((?:Tap: )?[Aa]ttachment of )(?:the )?(?=(.+) to the .)')
NUMBERED = re.compile(r'intervertebral disc [CTLS]\d')


def article(m):
    return m[1] + ('' if NUMBERED.match(m[2]) else 'the ')


def spell(s):
    def new(m):
        w = WORDS[m.group(1).lower()]
        return w[0].upper() + w[1:] if m.group(1)[0].isupper() else w
    return ARTICLE.sub(article, WORD.sub(new, s))


def walk(o):
    """Spells the English texts of one parsed file; True when something changed."""
    done = False
    if isinstance(o, list):
        for x in o:
            done |= walk(x)
    elif isinstance(o, dict):
        for k, v in o.items():
            if k == 'en' and isinstance(v, str):
                o[k] = spell(v)
                done |= o[k] != v
            elif k == 'accept_text' and isinstance(v, list):
                for x in [x for x in v if isinstance(x, str)]:
                    y = spell(x)
                    if y != x and low(y) not in map(low, v):
                        v.insert(v.index(x), y); done = True
            elif isinstance(v, (dict, list)) and k not in ('sources', 'quote'):
                done |= walk(v)
    return done


def report(check):
    """True when something was left to do (written, unless `check`)."""
    left = []
    files = sorted(glob.glob(os.path.join(ROOT, 'content', '**', '*.json'), recursive=True)) + sorted(glob.glob(os.path.join(ROOT, 'models', '*', 'manifest.json')))
    for p in files:
        name = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if name.endswith(('content/sources.json', 'search_abbr.json', 'relations_across.json', '_spread.json')) or name.startswith('content/drape/'):
            continue      # (the short forms are written by hand; relations_across is built by tools/relations/across.mjs)
        data, how = load(p)
        if walk(data):
            left.append(name)
            if not check:
                assert how, f'{name}: written in a way this tool does not know'
                save(p, data, how)
    print('\n'.join(('left to do: ' if check else 'done: ') + x for x in left))
    print(f'ENGLISH SPELLING: {"FAIL" if left and check else "PASS"}')
    return bool(left)


if __name__ == '__main__':
    sys.exit(1 if report('--check' in sys.argv) and '--check' in sys.argv else 0)

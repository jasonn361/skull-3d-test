"""Shared pieces of the wording tools: every text of the app's data files with its place in the file.

A data file is never parsed and written out again (the packs are one-line files and keep their layout): the
strings are found in the file's own text, and a changed one is put back in the same place.
"""
import glob
import json
import os
import re

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
HERE = os.path.dirname(os.path.abspath(__file__))
LANGS = ('vi', 'en')

# The data files the page reads. (Models' geometry files hold no sentences and are large: left out by name.)
DATA = ['content/**/*.json', 'models/*/landmarks.json', 'models/*/manifest.json', 'models/manifest.json']
# (content/index.json, entities.json, subparts.json and alt_names.json hold names only.)
SKIP = re.compile(r'(^|/)(content/drape/|content/sources\.json$|content/index\.json$)|_spread\.json$'
                  r'|(^|/)(latin_names|search_abbr|entities|subparts|alt_names)\.json$')

# A text under one of these keys is a name, a heading or a search word, not a sentence: the wording tools leave
# it alone (names follow the VTT book and Terminologia Anatomica; tools/names and tools/caps look after them).
NAME_KEYS = {'names', 'name', 'label', 'short', 'kind_name', 'object', 'title', 'accept_text', 'find', 'muscles',
             'item_names', 'parts', 'ui_text', 'la', 'vi_alt', 'en_alt', 'aka'}

_TOKEN = re.compile(r'"(?:[^"\\]|\\.)*"|[{}\[\],:]|[^\s{}\[\],:"]+')


def strings(text):
    """Every string value of a JSON text: (path, start, end, value). Keys are not values."""
    stack = []
    for m in _TOKEN.finditer(text):
        tok = m.group(0)
        c = tok[0]
        if c == '{':
            stack.append(['o', None, True])
        elif c == '[':
            stack.append(['a', 0, False])
        elif c in '}]':
            stack.pop()
        elif c == ',':
            top = stack[-1]
            if top[0] == 'o':
                top[2] = True
            else:
                top[1] += 1
        elif c == ':':
            stack[-1][2] = False
        elif c == '"':
            top = stack[-1] if stack else None
            if top and top[0] == 'o' and top[2]:
                top[1] = json.loads(tok)
            else:
                yield tuple(s[1] for s in stack), m.start(), m.end(), json.loads(tok)


def lang_of(path):
    """'vi' or 'en' when the string is a sentence of that language, else None."""
    keys = [k for k in path if isinstance(k, str)]
    if not keys or keys[-1] not in LANGS:
        return None
    named = [k for k in keys[:-1] if k in NAME_KEYS]
    if named and not (named == ['parts'] and 'tips' in keys):   # (tips.json keeps its tips under "parts": no names)
        return None
    return keys[-1]


def data_files(root=ROOT):
    out = []
    for pat in DATA:
        for p in glob.glob(os.path.join(root, pat), recursive=True):
            rel = os.path.relpath(p, root).replace(os.sep, '/')
            if not SKIP.search(rel):
                out.append(rel)
    return sorted(set(out))


def encode(value, like):
    """The JSON text of a string, written the way the string it replaces was (escaped letters or plain ones)."""
    return json.dumps(value, ensure_ascii='\\u' in like and not re.search(r'[^\x00-\x7f]', like))


# A fill-in whose blank hides the very words that changed cannot follow its sentence, and needs no change. A table
# says so by naming the text as its own new wording; fix.py then stops asking for it.
KEPT = {lang: set() for lang in LANGS}


def load_tables(here=HERE):
    """{'vi': {old: new}, 'en': {old: new}} from tables/<lang>-*.json. A new text is never itself an old one."""
    tables = {lang: {} for lang in LANGS}
    for p in sorted(glob.glob(os.path.join(here, 'tables', '*.json'))):
        lang = os.path.basename(p).split('-')[0]
        if lang not in tables:
            raise SystemExit('wording: a table must be named vi-… or en-…: ' + p)
        for old, new in json.load(open(p, encoding='utf-8')).items():
            if old in tables[lang] and tables[lang][old] != new:
                raise SystemExit('wording: two new texts for one old text in ' + p + ':\n  ' + old)
            tables[lang][old] = new
    for lang, table in tables.items():
        for old in list(table):  # a text changed twice: the first old text leads to the last new one
            seen, new = {old}, table[old]
            while new in table and new not in seen:
                seen.add(new)
                new = table[new]
            table[old] = new
        for old, new in list(table.items()):
            if old == new:   # "text": the same text. A built text that is right as it is (see KEPT)
                KEPT[lang].add(old)
                del table[old]
    return tables


# ---- texts built from a sentence -------------------------------------------------------------------------------
# The build tools make longer texts out of a card's sentence: "Xương chậu: " in front of it (joint cards, the
# reason shown after a wrong answer), or the sentence with a name or a number left blank ("Xương chậu: ____ là
# phần trên cùng …", a fill-in question). When the sentence is reworded, these follow it; nobody writes them twice.
BLANK = '____'
PREFIX = re.compile(r'^([^:.;!?]{2,70}: )(.+)$', re.S)
# First words that keep their capital when a sentence goes on after "Name: ".
PROPER = {'Latin', 'Hy', 'Gerdy', 'Jones', 'Gray', 'Greek', 'Vietnamese', 'English', 'Chopart', 'Lisfranc', 'Achilles',
          'Việt', 'Anh', 'Pott', 'Colles', 'Cooper', 'Poupart', 'Louis', 'Luschka', 'Bell', 'Erb', 'Klumpke'}


def lower_first(s):
    word = re.match(r'\w+', s)
    if not word or word.group(0) in PROPER or word.group(0)[1:] != word.group(0)[1:].lower() or len(word.group(0)) == 1 and word.group(0) not in ('A',):
        return s
    return s[:1].lower() + s[1:]


def upper_first(s):
    return s[:1].upper() + s[1:]


class Bases:
    """Finds the sentence a longer text was built from, among a set of sentences."""

    def __init__(self, sentences):
        self.all = set(sentences)
        self.heads, self.tails = {}, {}
        for s in self.all:
            self.heads.setdefault(s[:8].casefold(), []).append(s)
            self.tails.setdefault(s[-8:], []).append(s)

    def whole(self, body):
        """(sentence, lowered) when the body is a sentence as it is or with a small first letter."""
        if body in self.all:
            return body, False
        up = upper_first(body)
        if up != body and up in self.all:
            return up, True
        return None

    def blanked(self, body):
        """[(sentence, term, lowered)] for a body with one blank: the sentences it can have been made from."""
        if body.count(BLANK) != 1:
            return []
        left, right = body.split(BLANK)
        if len(left) >= 8:
            pool = self.heads.get(left[:8].casefold(), [])
        elif len(right) >= 8:
            pool = self.tails.get(right[-8:], [])
        else:
            pool = self.all
        out = []
        for s in pool:
            if len(s) <= len(left) + len(right) or not s.endswith(right):
                continue
            head = s[:len(left)]
            if head != left and not (left and head[1:] == left[1:] and head[:1].lower() == left[:1]):
                continue
            term = s[len(left):len(s) - len(right)] if right else s[len(left):]
            if term and len(term) <= 90 and not re.search(r'[.;!?] ', term):
                out.append((s, term, head != left))
        return out

    def of(self, text):
        """[(prefix, sentence, term or None, lowered)]: every way the text can have been built; [] when it was not."""
        out = []
        for prefix, body in ((('', text),) + ((PREFIX.match(text).groups(),) if PREFIX.match(text) else ())):
            if prefix or BLANK in body:
                hit = self.whole(body) if BLANK not in body else None
                if hit:
                    out.append((prefix, hit[0], None, hit[1]))
                out += [(prefix, s, term, low) for s, term, low in self.blanked(body)]
        return out


def pieces(text):
    """The sentences of a text of several sentences ("A. B."); [text] when it is one sentence."""
    out, last = [], 0
    for m in re.finditer(r'(?<=[.!?]) (?=\S)', text):
        if text[m.end()].isupper():
            out.append(text[last:m.start()])
            last = m.end()
    out.append(text[last:])
    return out


def rebuild(prefix, new, term, lowered, old):
    """The built text for the new sentence, or None when the blanked term is no longer there once."""
    if term is not None:
        places = [m.start() for m in re.finditer(re.escape(term), new)]
        if len(places) != 1:
            before = [m.start() for m in re.finditer(re.escape(term), old)]
            if len(places) != len(before) or len(before) < 2:
                return None
            # the same one of several: the blank stood at this place among them
            return None
        new = new[:places[0]] + BLANK + new[places[0] + len(term):]
    if lowered and not new.startswith(BLANK):
        new = lower_first(new)
    return prefix + new


class Rewriter:
    """The new wording of any text: by the tables, by a rule, or by the sentence it was built from."""

    def __init__(self, tables=None, rules=None, swaps=None):
        self.tables = tables if tables is not None else load_tables()
        if rules is None:
            import rules as rules_module
            rules, swaps = rules_module.RULES, rules_module.SWAPS
        self.rules = {lang: [(re.compile(p, re.S), r) for p, r in rules.get(lang, [])] for lang in LANGS}
        self.swaps = {lang: [(re.compile(p), r) for p, r in (swaps or {}).get(lang, [])] for lang in LANGS}
        self.bases = {lang: Bases(self.tables[lang]) for lang in LANGS}
        self.failed = []   # (lang, text, old sentence): a built text whose sentence changed and that could not follow

    def by_rule(self, lang, value):
        for pattern, repl in self.rules[lang]:
            if pattern.fullmatch(value):
                return pattern.sub(repl, value, count=1)
        return None

    def new(self, lang, value):
        """(new text, how) or (None, None); how is 'table', 'rule', 'built' or 'swap'."""
        made, how = self.reworded(lang, value)
        if made is None:   # an old text from before a swap: the tables know it by its swapped form
            swapped = self.swap(lang, value)
            if swapped != value:
                made, how = self.reworded(lang, swapped)
                if made is None:
                    made, how = swapped, 'swap'
        if made is None:
            return None, None
        made = self.swap(lang, made)
        return (made, how) if made != value else (None, None)

    def swap(self, lang, text):
        for pattern, repl in self.swaps[lang]:
            text = pattern.sub(repl, text)
        return text

    def reworded(self, lang, value):
        hit = self.tables[lang].get(value)
        if hit is not None:
            return hit, 'table'
        hit = self.by_rule(lang, value)
        if hit is not None and hit != value:
            # (a rule's result may have a wording of its own in the tables: the template sentence that was read later)
            return self.tables[lang].get(hit, self.tables[lang].get(self.swap(lang, hit), hit)), 'rule'
        ways = self.bases[lang].of(value)
        if ways:
            results = set()
            for prefix, old, term, lowered in ways:
                made = rebuild(prefix, self.tables[lang][old], term, lowered, old)
                if made is not None:
                    results.add(made)
            if len(results) == 1:
                made = results.pop()
                return (made, 'built') if made != value else (None, None)
            if value not in KEPT[lang]:
                self.failed.append((lang, value, ways[0][1]))
            return None, None
        parts = pieces(value)
        if len(parts) > 1:   # several sentences in one text: each follows its own table entry or rule
            made = [self.tables[lang].get(part) or self.reworded(lang, part)[0] or part for part in parts]
            if made != parts:
                return ' '.join(made), 'built'
        return None, None

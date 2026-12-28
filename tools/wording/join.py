#!/usr/bin/env python3
"""Joins two branches that both changed the app's data files, entry by entry.

    git merge --no-commit --no-ff origin/main      (inside your branch, nothing uncommitted)
    python3 tools/wording/join.py                  joins every .json file that git could not, and marks it as solved
    python3 tools/wording/join.py --dry            changes nothing, only says what would have to be looked at

Many packs are one line long, so for git a new card on one side and a reworded sentence on the other are one conflict
over the whole file. Taking one side whole loses the cards or the wording. Here each card, fact, question, relation,
name and sentence is taken from the side that changed it; what one side took out stays out. Where both sides changed
the same sentence and one of them only by the wording tables (tables/*.json), the other side's change is put into the
reworded sentence; where that cannot be done word for word, the other side's sentence is taken, because it says
something new, and wants its wording again. Every place that both sides changed is listed: read each of them.

Afterwards, in this order: python3 tools/wording/fix.py, python3 tools/names/vtt_names.py, node tools/relations/across.mjs,
then the checks of README.md ("A new or changed text").
"""
import difflib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import texts  # noqa: E402

BUILT = {'content/relations_across.json': 'node tools/relations/across.mjs'}   # built from the packs: made anew, not joined
FORMS = (dict(separators=(',', ':')), dict(), dict(indent=1), dict(indent=2), dict(indent=1, separators=(',', ': ')))
NUMBER = '\0'      # a number keeps the digits it was written with
GONE = object()


def git(*args):
    return subprocess.run(['git', *args], cwd=texts.ROOT, capture_output=True, check=True).stdout.decode('utf-8')


def read(raw):
    keep = lambda digits: NUMBER + digits
    return json.loads(raw, parse_float=keep, parse_int=keep, parse_constant=keep)


def write(data, form):
    kw, end = form
    return re.sub(r'"\\u0000([^"]*)"', r'\1', json.dumps(data, ensure_ascii=False, **kw)) + end


def form_of(raw):
    data = read(raw)
    for kw in FORMS:
        for end in ('', '\n'):
            if write(data, (kw, end)) == raw:
                return kw, end
    return None


def key_of(*lists):
    """The key that names every entry of these lists, each once ('id' mostly), or None."""
    for k in ('id', 'key', 'slug'):
        if all(all(isinstance(x, dict) and isinstance(x.get(k), str) for x in l) and len({x[k] for x in l}) == len(l) for l in lists):
            return k
    return None


def into(order, name, before):
    """Puts a new name after the nearest one that stands before it on its own side."""
    at = max((order.index(x) + 1 for x in before if x in order), default=0)
    order.insert(at, name)


def times(words, text):
    edge = r'(?<!\w)', r'(?!\w)'
    whole = (edge[0] if re.match(r'\w', words) else '') + re.escape(words) + (edge[1] if re.search(r'\w$', words) else '')
    return re.compile(whole), len(re.findall(whole, text))


def carry(before, after, reworded):
    """The change from before to after, made in the reworded sentence; None when its words do not stand there."""
    a, b = (re.findall(r'\s+|\w+|[^\w\s]', x) for x in (before, after))
    steps = []                            # where a change starts and ends in before and in after; None for what stayed
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == 'equal':
            if steps and i2 - i1 == 1 and i2 < len(a) and not a[i1].strip():
                continue                  # one space between two changed words: one change
            steps.append(None)
        elif steps and steps[-1]:
            steps[-1][1], steps[-1][3] = i2, j2
        else:
            steps.append([i1, i2, j1, j2])
    steps = [s for s in steps if s]
    ends = [0] + [s[1] for s in steps], [s[0] for s in steps] + [len(a)]
    swaps = []
    for n, (i1, i2, j1, j2) in enumerate(steps):
        # as few of the words round it as make it clear which place is meant, in both sentences
        for l, r in sorted(((l, r) for l in range(8) for r in range(8)), key=lambda x: (sum(x), x)):
            if i1 - l < ends[0][n] or i2 + r > ends[1][n + 1]:
                continue
            old, new = ''.join(a[i1 - l:i2 + r]), ''.join(b[j1 - l:j2 + r])
            if old.strip() and times(old, before)[1] == times(old, reworded)[1] == 1:
                swaps.append((old, new))
                break
        else:
            return None
    for old, new in swaps:
        whole, found = times(old, reworded)
        if found != 1:
            return None
        reworded = whole.sub(lambda m: new, reworded)
    return reworded


class Join:
    def __init__(self):
        self.look = []
        self.rewriter = texts.Rewriter()

    def worded(self, text, path):
        lang = texts.lang_of(path)
        return lang and self.rewriter.new(lang, text)[0] or text

    def one(self, base, ours, theirs, path):
        if ours == theirs or theirs == base:
            return ours
        if ours == base:
            return theirs
        if isinstance(ours, dict) and isinstance(theirs, dict):
            return self.dicts(base if isinstance(base, dict) else {}, ours, theirs, path)
        if isinstance(ours, list) and isinstance(theirs, list):
            return self.lists(base if isinstance(base, list) else [], ours, theirs, path)
        if isinstance(base, str) and isinstance(ours, str) and isinstance(theirs, str) and not base.startswith(NUMBER):
            new = self.worded(base, path)
            for mine, other in ((ours, theirs), (theirs, ours)):
                if mine == new:
                    text = self.worded(other, path)
                    if text == other:
                        text = carry(base, other, mine) or other
                    self.look.append((path, base, ours, theirs, 'taken as it was changed: WANTS ITS WORDING' if text == other else 'joined: ' + text))
                    return text
        self.look.append((path, base, ours, theirs, 'both changed it: OURS taken'))
        return ours

    def dicts(self, base, ours, theirs, path):
        order, names = list(ours), list(theirs)
        for i, k in enumerate(names):
            if k not in ours:
                into(order, k, names[:i])
        out = {}
        for k in order:
            self.put(out, k, base.get(k, GONE), ours.get(k, GONE), theirs.get(k, GONE), path + (k,))
        return out

    def put(self, out, k, b, o, t, path):
        if o is not GONE and t is not GONE:
            out[k] = self.one(None if b is GONE else b, o, t, path)
            return
        left = t if o is GONE else o
        if b is GONE:
            out[k] = left            # new on one side
        elif left != b:
            self.look.append((path, b, o, t, 'taken out on one side, changed on the other: KEPT'))
            out[k] = left

    def lists(self, base, ours, theirs, path):
        k = key_of(base, ours, theirs)
        if k:
            named = [{x[k]: x for x in l} for l in (base, ours, theirs)]
            return list(self.dicts(*named, path).values())
        words = all(isinstance(x, str) and not x.startswith(NUMBER) for l in (base, ours, theirs) for x in l)
        if words and all(len(set(l)) == len(l) for l in (base, ours, theirs)):
            out = [x for x in ours if x in theirs or x not in base]
            for i, x in enumerate(theirs):
                if x not in ours and x not in base:
                    into(out, x, theirs[:i])
            self.look.append((path, base, ours, theirs, 'a list both changed: what each side added or took out'))
            return out
        if len(base) == len(ours) == len(theirs) and all(isinstance(x, dict) for l in (base, ours, theirs) for x in l):
            return [self.one(b, o, t, path + (str(i),)) for i, (b, o, t) in enumerate(zip(base, ours, theirs))]
        self.look.append((path, base, ours, theirs, 'both changed it: OURS taken'))
        return ours


def short(x):
    if x is GONE:
        return '(not there)'
    return (x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)).replace(NUMBER, '')[:300]


def main(argv):
    dry = '--dry' in argv
    files = [f for f in git('diff', '--name-only', '--diff-filter=U', '-z').split('\0') if f]
    data = [f for f in files if f.endswith('.json')]
    if not data:
        print('no .json file in conflict (first: git merge --no-commit --no-ff origin/main)')
    bad = 0
    for f in data:
        try:
            base, ours, theirs = (git('show', ':%d:%s' % (n, f)) for n in (1, 2, 3))
        except subprocess.CalledProcessError:
            print('%s: new or gone on one side, solve it by hand' % f)
            bad += 1
            continue
        if f in BUILT:
            print('%s: ours taken, build it anew: %s' % (f, BUILT[f]))
            out = ours
        else:
            form = form_of(ours)
            if not form:
                print('%s: its layout is none of the known ones, solve it by hand' % f)
                bad += 1
                continue
            j = Join()
            out = write(j.one(*(read(x) for x in (base, ours, theirs)), ()), form)
            print('%s: joined, %d places to look at' % (f, len(j.look)))
            for path, b, o, t, what in j.look:
                print('    %s: %s\n        before: %s\n        ours:   %s\n        theirs: %s' % ('/'.join(path), what, short(b), short(o), short(t)))
        if not dry:
            with open(os.path.join(texts.ROOT, f), 'w', encoding='utf-8') as h:
                h.write(out)
            git('add', '--', f)
    left = [f for f in files if f not in data]
    if left:
        print('for you: ' + ' '.join(left))
    print('JOIN: %d of %d data files joined%s' % (len(data) - bad, len(data), ' (nothing written)' if dry else ''))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

#!/usr/bin/env python3
"""Notes and memory tips on things that books dispute, which the app no longer shows.

The person's rule: what books dispute is not shown. These two notes were stored as cross-checked facts, because
each only says how books name things; the coordinator ruled on 2026-12-28 that they go too and that the app shows
the VTT book's division alone:

- the tarsal bones in two rows (the Vietnamese books; VTT p.106: "Gồm 7 xương, xếp thành 2 hàng trước và sau") or
  in three (some English books): the fact f.tarsals.rows states the two rows as they are, without "Vietnamese
  textbooks describe" (its wording stands in tables/*-81-second-reading-2.json, so fix.py writes it), the card's
  line on three rows goes, and the source that describes three rows is no longer cited for the fact;
- ribs 8 to 12 all called false ribs by some books (the app follows VTT: false ribs 8 to 10, floating ribs 11 and
  12): the fact f.ribs_false.naming is marked "disputed", which hides its line and its bullet like those of every
  disputed fact (sentences() and factLines() in js/content.js);
- the two memory tips on the order in which the permanent teeth erupt ("Mama Is In Pain, Papa Can Make Medicine",
  "Lúc Con Còn Nhỏ, Nhà Nội Lo Lắng"): the order itself is disputed (f.teeth.eruption_order), so the tips that rest
  on it are marked "disputed" too, which hides them (tipLines() and tipsByRef in js/content.js show checked tips
  only). They stay in the file, and a note that a student made from them keeps its text. The tip for the deciduous
  teeth stays: its ages are not disputed.

A third kind (the person, 2026-12-28: "did i not say the vietnamese should have the memory tips adapted in Vietnamese? Why is
this just a translation from english to Vietnamese"): a memory tip of the Vietnamese page that quotes an English mnemonic
("... (giữ nguyên tiếng Anh)"), or only translates one ("Một quý bà đứng giữa hai ông lớn", the lady between two majors). It
helps nobody who learns in Vietnamese, so it is marked "retired", which hides it like every tip that is not "checked"; the
English page keeps the English mnemonic. A tip that works in Vietnamese words, sounds or first letters may take its place,
under an id of its own.

It changes the packs in place and keeps their layout; a second run changes nothing.

    python3 tools/wording/notes_out.py            make the changes
    python3 tools/wording/notes_out.py --check    change nothing; exit 1 when a note is back
Run it after fix.py whenever a pack was taken from an older copy, and after a tool that writes a pack's tips.json.
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def span(text, at):
    """(start, end) of the JSON object that begins at text[at] == '{'."""
    depth, i, quoted = 0, at, False
    while i < len(text):
        c = text[i]
        if quoted:
            if c == '\\':
                i += 1
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return at, i + 1
        i += 1
    raise ValueError('object not closed')


def objects(text, key, value):
    """The spans of every object of the file that holds "key": "value" as its first pair."""
    out, at = [], 0
    for lead in ('{"%s":"%s"' % (key, value), '{"%s": "%s"' % (key, value)):
        at = text.find(lead)
        while at >= 0:
            out.append(span(text, at))
            at = text.find(lead, at + 1)
    return out


def tarsal_fact(text):
    """f.tarsals.rows cites only the two books that describe two rows."""
    for a, b in objects(text, 'id', 'f.tarsals.rows'):
        obj = text[a:b]
        for ref in ('{"ref":"tma-foot-bones"}', '{"ref": "tma-foot-bones"}'):
            for form in (',' + ref, ', ' + ref):
                obj = obj.replace(form, '')
        text = text[:a] + obj + text[b:]
    return text


def tarsal_card(text):
    """The tarsal bones' card loses its line on three rows."""
    lead = '{"vi":"Một số sách tiếng Anh chia thành ba hàng'
    at = text.find(lead)
    if at < 0:
        return text
    a, b = span(text, at)
    if text[b:b + 1] == ',':
        b += 1
    elif text[a - 1:a] == ',':
        a -= 1
    return text[:a] + text[b:]


def ribs_fact(text):
    """f.ribs_false.naming is disputed."""
    for a, b in objects(text, 'id', 'f.ribs_false.naming'):
        obj = text[a:b]
        for form in ('"status":"cross_checked"', '"status": "cross_checked"'):
            obj = obj.replace(form, form.replace('cross_checked', 'disputed'))
        text = text[:a] + obj + text[b:]
    return text


# the fact each hidden tip rests on; the tip names it in refers_to, so that tools/wording/check.mjs sees why it is hidden
TIPS = {'teeth.r1': 'f.teeth.eruption_order', 'teeth.r1.vi': 'f.teeth.eruption_order'}


def tooth_tips(text):
    """The two tips on the order of eruption are disputed, like the fact they rest on."""
    for tip, fact in TIPS.items():
        for a, b in objects(text, 'id', tip):
            obj = text[a:b]
            for form in ('"status":"checked"', '"status": "checked"'):
                obj = obj.replace(form, form.replace('"checked"', '"disputed"'))
            if fact not in obj:
                for form in ('"refers_to":["teeth"', '"refers_to": ["teeth"'):
                    obj = obj.replace(form, form + ',"' + fact + '"')
            text = text[:a] + obj + text[b:]
    return text


QUOTED = 'giữ nguyên tiếng Anh'                                     # so these tips named their own English quote
TRANSLATED = {'humerus.intertubercular_sulcus.t1.vi'}               # an English mnemonic in Vietnamese words


def english(tip):
    """A tip of the Vietnamese page that is an English mnemonic, quoted or translated."""
    return tip.get('origin', {}).get('type') == 'adapted-vi' and (QUOTED in tip['text']['vi'] or tip['id'] in TRANSLATED)


def english_tips(text):
    """No English mnemonic on the Vietnamese page."""
    doc = json.loads(text)
    how = next(k for k in ({'separators': (',', ':')}, {}, {'indent': 1}) if json.dumps(doc, ensure_ascii=False, **k) == text.rstrip('\n'))
    for tip in [tip for part in doc['parts'].values() for tip in part['tips'] if english(tip) and tip['checked']['status'] == 'checked']:
        tip['checked']['status'] = 'retired'
    return json.dumps(doc, ensure_ascii=False, **how) + text[len(text.rstrip('\n')):]


def packs_of_tips():
    return sorted(os.path.relpath(p, ROOT) for p in glob.glob(os.path.join(ROOT, 'content', '*', 'tips.json')))


STEPS = [('content/lower_limb/facts.json', tarsal_fact), ('content/lower_limb/cards.json', tarsal_card), ('content/thorax/facts.json', ribs_fact),
         ('content/skull/tips.json', tooth_tips)] + [(p, english_tips) for p in packs_of_tips()]


def state():
    """What still shows a note: a list of findings, empty when both are out."""
    out = []
    facts = {f['id']: f for f in json.load(open(os.path.join(ROOT, 'content/lower_limb/facts.json'), encoding='utf-8'))['facts']}
    rows = facts['f.tarsals.rows']
    if 'ba hàng' in rows['text']['vi'] or 'three' in rows['text']['en']:
        out.append('f.tarsals.rows still tells of three rows (run tools/wording/fix.py first)')
    if any(s.get('ref') == 'tma-foot-bones' for s in rows.get('sources', [])):
        out.append('f.tarsals.rows still cites the source that describes three rows')
    for card in json.load(open(os.path.join(ROOT, 'content/lower_limb/cards.json'), encoding='utf-8'))['cards']:
        for row in card.get('text', {}).get('core', []) + card.get('text', {}).get('extra', []):
            if 'ba hàng' in row.get('vi', '') or 'three rows' in row.get('en', ''):
                out.append(f'card {card["id"]} still has the line on three rows')
    ribs = {f['id']: f for f in json.load(open(os.path.join(ROOT, 'content/thorax/facts.json'), encoding='utf-8'))['facts']}
    if ribs['f.ribs_false.naming'].get('status') != 'disputed':
        out.append('f.ribs_false.naming is not marked disputed')
    parts = json.load(open(os.path.join(ROOT, 'content/skull/tips.json'), encoding='utf-8'))['parts']
    tips = {t['id']: t for part in parts.values() for t in part['tips']}
    for tip, fact in TIPS.items():
        if tip not in tips:
            out.append(f'the tip {tip} is gone from content/skull/tips.json: it is hidden, not deleted')
        elif tips[tip]['checked']['status'] != 'disputed' or fact not in tips[tip]['refers_to']:
            out.append(f'the tip {tip} is not marked disputed, or does not name {fact}')
    for p in packs_of_tips():
        for part in json.load(open(os.path.join(ROOT, p), encoding='utf-8'))['parts'].values():
            out += [f'{p}: the Vietnamese tip {tip["id"]} is an English mnemonic and is shown' for tip in part['tips'] if english(tip) and tip['checked']['status'] == 'checked']
    return out


def main():
    check = '--check' in sys.argv
    changed = 0
    for rel, step in STEPS:
        p = os.path.join(ROOT, rel)
        text = open(p, encoding='utf-8').read()
        new = step(text)
        if new != text:
            json.loads(new)
            changed += 1
            if not check:
                open(p, 'w', encoding='utf-8').write(new)
                print('changed:', rel)
    left = state()
    for line in left:
        print(line)
    print('NOTES OUT: ' + ('FAIL' if left else 'PASS') + ' (tarsal bones: the two rows of the VTT book alone; the note on ribs 8 to 12, the two tips on the order of eruption and the Vietnamese tips that quote an English mnemonic: hidden)')
    sys.exit(1 if left else 0)


if __name__ == '__main__':
    main()

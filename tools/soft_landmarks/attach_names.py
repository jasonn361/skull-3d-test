#!/usr/bin/env python3
"""The names of the attachment landmarks ("chỗ bám <ligament> vào <bone>", tools/soft_landmarks/build.py).

The bone's name is the app's own name for that part and nothing else: its card's names, or, for a part with no
card of its own (the costal cartilages share the group card "sụn sườn"), the names of its entity in its
region's entities.json, which is what the parts list shows ("sụn sườn V"). A part with neither stops the build.
(2026-12-22: the builder fell back to the part's id, and 22 landmarks of the ribcage's ligaments, the rectus
sheath and the sternoclavicular joint went live as "chỗ bám ... vào cartilage.costal 5".)

No model work here, so it also runs where the builder cannot (no numpy, no trimesh):

    python3 tools/soft_landmarks/attach_names.py          check every attachment card of every pack: its name ends
                                                    with its bone's name as the app has it now; exit 1 if not
    python3 tools/soft_landmarks/attach_names.py --fix    rewrite the end of the names that do not (after a bone was
                                                    renamed, or a name was made before this rule); then run
                                                    tools/caps/check.mjs
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TAG = 'made by tools/soft_landmarks/build.py'
JOIN = {'vi': ' vào ', 'en': ' to the '}


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def bone_regions():
    """The regions whose parts a soft part attaches to (BONE_REGIONS of tools/soft_landmarks/build.py): the ready
    regions with bones and the member regions with cartilages (the larynx cartilages paint like bones). Not a
    view of several regions (members) and not an inside view (cut_of: a cut copy of a part, the femur's
    bone_tissue, the parietal's cut_flat_bone and every later one; a soft part is attached to the part itself)."""
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    reg = {r['id']: r for r in json.loads(re.search(r'var REG = (\{.*?\}); // registry', s).group(1))['regions']}
    return [k for k, r in reg.items() if (r.get('status') == 'ready' and set(r.get('layers', [])) & {'bone'}
                                          or r.get('status') == 'member' and 'cartilage' in r.get('layers', []))
            and not r.get('cut_of') and not r.get('members')]


def lower_first(s):
    """A name as it stands inside a sentence. A vertebra's code keeps its capital: "the C3 vertebra"
    (2026-12-22: 232 names said "c3 vertebra")."""
    return s if re.match(r'[A-Z]\d', s) else s[:1].lower() + s[1:]


_NAMES = {}


def bone_names(cid, regions):
    """(vi, en) of the bone or cartilage with this content id, in the regions given, lower case first."""
    key = tuple(regions)
    if key not in _NAMES:
        cards, ents = {}, {}
        for rid in regions:
            if os.path.exists(os.path.join(ROOT, 'content', rid, 'cards.json')):
                for c in read(f'content/{rid}/cards.json')['cards']:
                    cards.setdefault(c['id'], c.get('names') or {})
            if os.path.exists(os.path.join(ROOT, 'content', rid, 'entities.json')):
                for e in read(f'content/{rid}/entities.json').get('entities', []):
                    if e.get('names'):
                        ents.setdefault(e['id'], e['names'])
        _NAMES[key] = (cards, ents)
    cards, ents = _NAMES[key]
    n = cards.get(cid) or ents.get(cid) or {}
    if not n.get('vi') or not n.get('en'):
        raise SystemExit(f'soft_landmarks: "{cid}" has no name in the cards or entities of {", ".join(regions)}. '
                         'Give the part its names there; a landmark is never named after an id.')
    return lower_first(n['vi']), lower_first(n['en'])


def attachment_names(mvi, men, bvi, ben):
    """The names of the place where a soft part (mvi, men) is attached to a bone (bvi, ben)."""
    # (a disc named by its vertebrae takes no article: "attachment of intervertebral disc C2–C3 to the axis")
    the = '' if re.match(r'intervertebral disc [CTLS]\d', lower_first(men)) else 'the '
    return f'chỗ bám {lower_first(mvi)}{JOIN["vi"]}{bvi}', f'attachment of {the}{lower_first(men)}{JOIN["en"]}{ben}'


def stale():
    """[(file, card id, language, name now, name it should have)] of the attachment cards the builder made."""
    regions, out = bone_regions(), []
    for f in sorted(glob.glob(os.path.join(ROOT, 'content', '*', 'cards.json'))):
        rel = os.path.relpath(f, ROOT)
        for c in read(rel).get('cards', []):
            m = re.match(r'^(.+)\.attachment_(.+)$', c.get('id', ''))
            if not m or c.get('source') != TAG:
                continue
            bone = dict(zip(('vi', 'en'), bone_names(m.group(2), regions)))
            for lang in ('vi', 'en'):
                now = (c.get('names') or {}).get(lang) or ''
                if now.endswith(JOIN[lang] + bone[lang]):
                    continue
                head = now[:now.rfind(JOIN[lang])] if JOIN[lang] in now else None
                out.append((rel, c['id'], lang, now, None if head is None else head + JOIN[lang] + bone[lang]))
    return out


def main():
    rows = stale()
    if '--fix' not in sys.argv[1:]:
        for rel, cid, lang, now, want in rows:
            print(f'{rel} {cid} [{lang}]\n    {now!r}\n    should end with its bone\'s name: {want!r}')
        print(f'ATTACHMENT NAMES: FAIL ({len(rows)})' if rows else 'ATTACHMENT NAMES: PASS')
        sys.exit(1 if rows else 0)
    by_file = {}
    for rel, cid, lang, now, want in rows:
        if want is None:
            raise SystemExit(f'{rel} {cid} [{lang}]: {now!r} is not worded as an attachment; fix it by hand')
        by_file.setdefault(rel, []).append((now, want))
    for rel, pairs in by_file.items():
        # the text of the file is changed in place, so its layout stays as its builder wrote it
        text = open(os.path.join(ROOT, rel), encoding='utf-8').read()
        for now, want in pairs:
            a, b = json.dumps(now, ensure_ascii=False), json.dumps(want, ensure_ascii=False)
            if text.count(a) != 1:
                raise SystemExit(f'{rel}: {a} stands {text.count(a)} times in the file, expected once')
            text = text.replace(a, b)
        with open(os.path.join(ROOT, rel), 'w', encoding='utf-8') as f:
            f.write(text)
        print(f'{rel}: {len(pairs)} names')
    print(f'{len(rows)} names rewritten')


if __name__ == '__main__':
    main()

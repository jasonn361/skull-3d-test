"""Release check for soft-tissue layers (person, 2026-12-18: every new part ships with the bones' full
feature set at once). For every registry member region that holds a soft layer (muscle, ligament, nerve, vessel, or a
body system of organs: registry status "member" with "layer_of"), each of its parts must have:
- a card with a Vietnamese and an English name, the VTT book's where it has one; its other Vietnamese names
  (names.vi_alt) shown as "còn gọi" (a row in content/alt_names.json: python3 tools/names/vtt_names.py writes both);
- a Latin name (content/latin_names.json), unless listed with null in tools/latin_names/manual.json on purpose (no TA98 term);
- at least one landmark of its own (an id "<entity>.<...>" in some models/*/landmarks.json);
- practice questions (an item of the region's questions.json): "name it" and "tap it" at least;
- muscles: an action to play (the region's motions file, js/muscle_motion.js), a tendon by its muscle's; the Play
  row's own action words ("labels") and why it matters (content/muscle_roles.json); tests/motion_visible.mjs then
  checks in the app that every joint-moving muscle moves its bones;
- nerves and vessels: tools/follow/check.py and tests/motion_width.mjs then check that each goes with the bones as a tube
  that keeps its width;
- the info block (person, 2026-12-18), as facts in content/<region>/facts.json ("about": the entity) that the card's
  text shows (facts_in_text), each with two agreeing sources (status "cross_checked") or marked "sources_differ"
  (then hidden, as every disputed fact): muscle = origin + insertion (kind "attachment", relation "origin"/"insertion"),
  action ("function"), nerve ("innervation"), blood supply ("blood_supply"); ligament = its attachments ("attachment")
  + what it does ("function"); nerve = origin ("origin") + what it supplies ("function"); vessel = origin ("origin") +
  what it supplies ("function"); organ = "function" (by the card's type: a heart chamber stands in the vessels' layer
  and is an organ). A card's "subtype" narrows it: "tendon"/"fascia" = attachments +
  function, "aponeurosis"/"ring" = function only;
- muscles: the red of tools/muscle_colours/colours.json in the manifest ("Colour by bone": muscles that touch differ);
- memory tips looked for: content/<region>/tips.json has the entity under "parts" (its tips, each on a real source
  or on the card's facts, like the bones' tips) or under "checked" (the sources searched, where no real tip exists).
Exit 1 and a list when anything is missing.   python3 tools/layer_check.py [--quiet]
"""
import json, os, re, sys, glob
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'names'))
from vtt_names import unshown      # (the other names of a card that its "còn gọi" line does not show)
SOFT = {'muscle', 'ligament', 'nerve', 'vessel', 'lymphatic', 'respiratory', 'digestive'}      # (the last four: body systems, the organs' layers)
# muscles whose role no second source states (looked for in Wikipedia, TeachMeAnatomy, OpenStax): shown without one
ROLES_LOOKED = {'temporoparietalis'}


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def registry():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return json.loads(re.search(r'var REG = (\{.*?\}); // registry', s).group(1))


# the info block each kind of part must show (see the top)
INFO = {'muscle': ['origin', 'insertion', 'action', 'nerve', 'blood supply'],
        'ligament': ['attachments', 'function'], 'nerve': ['origin', 'supplies'], 'vessel': ['origin', 'supplies'], 'organ': ['function']}
NEED = {'origin': ('attachment', 'origin'), 'insertion': ('attachment', 'insertion'), 'attachments': ('attachment', None),
        'action': ('function', None), 'function': ('function', None), 'supplies': ('function', None),
        'nerve': ('innervation', None), 'blood supply': ('blood_supply', None)}


def matches(f, need):
    kind, rel = NEED[need]
    if need == 'origin' and f.get('kind') == 'origin':
        return True
    return f.get('kind') == kind and (rel is None or f.get('relation') == rel)


def ok(f, shown):
    if f.get('status') == 'sources_differ':
        return True
    return f.get('status') == 'cross_checked' and len(f.get('sources', [])) >= 2 and f['id'] in shown


def facts_by(rid):
    p = os.path.join(ROOT, f'content/{rid}/facts.json')
    out = {}
    if os.path.exists(p):
        d = json.load(open(p, encoding='utf-8'))
        fs = d.get('facts', [])
        for f in (fs.values() if isinstance(fs, dict) else fs):
            out.setdefault(re.sub(r'_[rl]$', '', f.get('about', '')), []).append(f)
    return out


def main():
    reg = registry()
    latin = read('content/latin_names.json')['names']
    other_names = read('content/alt_names.json')['names']
    no_latin = {k for k, v in read('tools/latin_names/manual.json').items() if v is None}   # (no TA98 term, on purpose)
    landmark_ids = set()
    for f in glob.glob(os.path.join(ROOT, 'models', '*', 'landmarks.json')):
        for l in json.load(open(f, encoding='utf-8')).get('landmarks', []):
            landmark_ids.add(l['id'])
    owners = {}
    for lid in landmark_ids:
        parts = lid.split('.')
        for k in range(2, len(parts)):
            owners['.'.join(parts[:k])] = True
    extra = json.load(open(os.path.join(ROOT, 'tools', 'soft_landmarks', 'attach_extra.json'), encoding='utf-8'))
    reds = read('tools/muscle_colours/colours.json')
    # (parts with no bony attachment of their own, listed with "attachments": []; parts with no action of their own,
    # listed in the motions file's "static": tendons, aponeuroses)
    no_marks = {k for k, v in extra.items() if isinstance(v, dict) and v.get('attachments') == []}
    problems, total = [], 0
    for r in reg['regions']:
        if r.get('status') != 'member' or not r.get('layer_of') or not SOFT & set(r.get('layers', [])):
            continue
        rid = r['id']
        man = read(r['manifest'])
        cards = {c['id']: c for c in read(f'content/{rid}/cards.json')['cards']}
        qs = read(f'content/{rid}/questions.json')['questions']
        kinds = {}
        for q in qs:
            kinds.setdefault(q['item'], set()).add(q['kind'])
        mot = read(r['motions']) if r.get('motions') else {}
        roles = read('content/muscle_roles.json')['roles'] if os.path.exists(os.path.join(ROOT, 'content/muscle_roles.json')) else {}
        motions, static = mot.get('muscles', {}), set(mot.get('static', []))
        facts = facts_by(rid)
        shown = {f for c in cards.values() for lv in ('core', 'extra') for line in c.get('text', {}).get(lv, []) for f in line.get('facts_in_text', [])}
        tips = read(f'content/{rid}/tips.json') if os.path.exists(os.path.join(ROOT, f'content/{rid}/tips.json')) else {}
        tipped = set(tips.get('parts', {})) | set(tips.get('checked', {}))
        for p in man['parts']:
            total += 1
            pid = p['id']
            eid = re.sub(r'_[rl]$', '', pid)
            miss = []
            c = cards.get(eid)
            if not c or not c['names'].get('vi') or not c['names'].get('en'):
                miss.append('names')
            elif unshown(c['names'], eid, other_names):
                miss.append('its other names as "còn gọi" (tools/names/vtt_names.py)')
            if eid not in latin and eid not in no_latin:
                miss.append('Latin')
            if eid not in owners and eid not in no_marks:
                miss.append('landmarks')
            if not {'name_it', 'point_it'} <= kinds.get(eid, set()):
                miss.append('questions')
            kind = (c or {}).get('type') or p.get('layer')
            sub = (c or {}).get('subtype')
            if sub in ('tendon', 'fascia'):
                kind = 'ligament'   # (a tendon or a fascial band: its attachments and what it does; no nerve or vessels of its own)
            elif sub in ('aponeurosis', 'ring'):
                kind = 'organ'      # (an aponeurosis or tendinous ring: what it does)
            for need in INFO.get(kind, []):
                if not any(ok(f, shown) for f in facts.get(eid, []) if matches(f, need)):
                    miss.append('info: ' + need)
            if kind in INFO and eid not in tipped:
                miss.append('memory tips looked for')
            if p.get('layer') == 'muscle' and pid not in motions and pid not in static and eid not in static:
                miss.append('animation')
            # (2026-12-22, the person: "The new one is good") in "Colour by bone" muscles that touch have different reds
            if p.get('material') == 'muscle' and p.get('color') != reds.get(eid):
                miss.append('its red (tools/muscle_colours/apply.py)')
            # (2026-12-18, the person: the Play row says what the muscle moves and why it matters) a muscle that moves a
            # joint shows its own action words (motions.json "labels", not every joint's movement), and every muscle
            # has its role (content/muscle_roles.json, tools/motions/check_roles.py) or is listed as looked for
            if p.get('layer') == 'muscle' and pid in motions:
                if any(mot.get('motions', {}).get(m, {}).get('kind') != 'contract' for m in motions[pid]) and pid not in mot.get('labels', {}):
                    miss.append('action label on the Play row')
                base = re.sub(r'^muscle\.', '', eid)
                if base not in roles and base not in ROLES_LOOKED:
                    miss.append('why it matters (tools/motions/roles.py)')
            if miss:
                problems.append((rid, eid, miss))
    # (2026-12-19) no joint turns past its range and no bone spins (tools/motions/range_check.py)
    # (2026-12-19, the person: "the fingers are clipping with each other") no bone runs into another while a muscle
    # plays (tools/motions/clip_check.py; a few minutes: NO_CLIP=1 skips it while working, never before a merge)
    import subprocess
    # (2026-12-23) three quick ones: "Make ligament and cartilage different colors" (the person), no class of the app with
    # two methods of one name (two branches that both added one join without a clash, and one of the two is lost), and the
    # shoulder's worked-out muscle shapes beside their bones between the written steps too
    for test, row in [('tissue_colours', ('colours', 'cartilage and ligaments', ['colours that are easy to tell apart'])),
                      ('one_name', ('js', 'the classes', ['a name of its own for every method'])),
                      ('drape_curve', ('js', 'worked-out muscle shapes', ['shapes that keep up with the bones']))]:
        r = subprocess.run(['node', os.path.join(ROOT, f'tests/{test}.mjs')], capture_output=True, text=True)
        if r.returncode:
            print(r.stdout or r.stderr)
            problems.append(row)
    # (2026-12-22) and several layers together play the same as each on its own (tools/motions/merge_check.py)
    checks = [('range', 'joint turns within range'), ('merge', 'the same Play in a view of several layers'), ('clip', 'no bone runs into another')]
    for name, what in checks[:-1] if os.environ.get('NO_CLIP') else checks:
        r = subprocess.run([sys.executable, os.path.join(ROOT, f'tools/motions/{name}_check.py')], capture_output=True, text=True)
        if not r.returncode:
            continue
        if f'{name.upper()} CHECK:' in r.stdout:
            print('\n'.join(l for l in r.stdout.splitlines() if l.startswith(('FAIL', 'OVER', name.upper()))))
            problems.append(('motions', name, [what]))
        else:   # (it stopped before it could check anything, as a rule for want of a Python package: that is no fault of a Play)
            print(f'tools/motions/{name}_check.py did not run: ' + (r.stderr.strip().splitlines() or ['no message'])[-1])
            print('  it needs: pip install numpy scipy trimesh embreex')
            problems.append(('motions', name, [f'a result: the check "{what}" did not run']))
    if problems:
        by = {}
        for rid, eid, miss in problems:
            for m in miss:
                by.setdefault((rid, m), []).append(eid)
        for (rid, m), ids in sorted(by.items()):
            print(f'{rid}: {len(ids)} without {m}' + ('' if '--quiet' in sys.argv else ': ' + ', '.join(ids)))
        print(f'LAYER CHECK: FAIL ({len(problems)} of {total} parts incomplete)')
        sys.exit(1)
    print(f'LAYER CHECK: PASS ({total} parts complete)')


main()

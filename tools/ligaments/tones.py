"""The colours of the ligament layer: nothing in it is green but what is cartilage (the person, 2026-12-23: "Make ligament
and cartilage different colors"). The textbook's figures draw ligaments and membranes white (VTT p. 191, 195) and every
cartilage and every disc in one colour of its own (p. 27 jaw joint, p. 52 rib cage and spine, p. 195 windpipe). There it
is light blue, and so it was here until 2026-12-28: beside the blue highlight it looked like a picked part.

- CARTILAGE: the menisci, the labra of shoulder and hip socket and the discs are cartilage that lies among the ligaments.
  Their class says so, they have the colour of every other cartilage (js/tissue.js), in "Colour by bone" too, and their
  card does not call them ligaments. (The international terminology files menisci, labra and all discs, the jaw joint's
  too, under skeletal cartilage: ifaa.unifr.ch, TAH10456.)
- LIGAMENT: ligaments and membranes: a white without a tint, set apart from the cream of bone.
- CAPSULE: a joint capsule is a bag round the whole joint and most of a joint's ligaments lie on it: in one tone the two
  run together into one shape (the person, 2026-12-22: "a gray blob in the hands"). A gray without a tint, so that what
  lies on it stands out.
- In "Colour by bone" each ligament has a white of its own (SHADES), so that two that lie side by side are told apart, and
  a capsule its gray. They had six greens there until cartilage became green (js/tissue.js).

The builders ask dress() for each part. For lists that are there already (after joining a branch, or with other colours):
    python3 tools/ligaments/tones.py [--check]
tests/tissue_colours.mjs checks that cartilage, ligaments, capsules and bone stay apart."""
import glob, json, os, re, sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
CARTILAGE = re.search(r"CARTILAGE_COLOUR = '(#\w{6})'", open(os.path.join(ROOT, 'js', 'tissue.js'), encoding='utf-8').read()).group(1)   # (one place for the colour of all cartilage)
LIGAMENT = '#EDEBE7'
CAPSULE = '#A8A49E'
SHADES = ['#F3F1ED', '#D2CDC4', '#E8E5DF', '#C8C2B8', '#DDD9D1', '#EDEBE7']     # (one after the other: neighbours differ by more than a shade)
GREENS = ['#5FA88A', '#4E9A7C', '#73B79A', '#3F8C70', '#86C2A8', '#2F7F62']     # (what they were: a list with them gets the whites in their place)
IS_CARTILAGE = re.compile(r'meniscus|labrum|_disc(_|$)|^lig\.sacrococcygeal$')   # (the last one is the disc between sacrum and coccyx)


def tone(key):
    """key: the part's id"""
    return CARTILAGE if IS_CARTILAGE.search(key) else CAPSULE if 'capsule' in key else LIGAMENT


def dress(part):
    """A part of a model list with its colours, and a cartilage with its class. color: its white in "Colour by bone" (or, in a
    list from before 2026-12-28, its green)."""
    out = {k: v for k, v in part.items()}
    out['natural'] = tone(part['id'])
    if IS_CARTILAGE.search(part['id']):
        out['class'], out['color'] = 'fibrocartilage', CARTILAGE
    elif out['natural'] == CAPSULE:
        out['color'] = CAPSULE
    elif part['color'] not in SHADES:
        out['color'] = SHADES[GREENS.index(part['color'])] if part['color'] in GREENS else LIGAMENT
    return out


def classes(parts):
    """What the classes are called on a card"""
    names = {'ligament': {'en': 'Ligaments', 'vi': 'Dây chằng'}, 'fibrocartilage': {'en': 'Cartilages', 'vi': 'Sụn'}}
    return {k: v for k, v in names.items() if any(p['class'] == k for p in parts)}


def main(check):
    old = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'models', '*_ligaments', 'manifest.json'))):
        text = open(path, encoding='utf-8').read(); m = json.loads(text)
        parts = [dress(p) for p in m['parts']]
        n = [p['id'] for p, q in zip(m['parts'], parts) if p != q] or ['classes'] * (m['classes'] != classes(parts))
        old += len(n)
        if n and not check:
            m['parts'], m['classes'] = parts, classes(parts)
            open(path, 'w', encoding='utf-8').write(json.dumps(m, ensure_ascii=False, indent=1) + ('\n' if text.endswith('\n') else ''))
        print(f'{os.path.basename(os.path.dirname(path))}: {len(n)} of {len(m["parts"])} parts {"have other colours" if check else "coloured again"}')
    return old


if __name__ == '__main__':
    if main('--check' in sys.argv) and '--check' in sys.argv:
        raise SystemExit('ligament colours: run python3 tools/ligaments/tones.py')

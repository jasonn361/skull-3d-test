"""The registry entries (index.html REG block) for the textbook region split (2026-12-19).
Reads tools/regions/specs/*.json: each destination gets the source entry's fields with its own files, its
"layer_of" (the existing region the textbook teaches it with) and "was": the member ids its parts were filed
under before (notes made then carry that id: js/sections.js holds() and js/notes_ui.js read it). A source
that is gone is replaced in place. MOVES: members that stay whole but are taught with another region.
    python3 tools/regions/registry.py      (idempotent)
"""
import copy, glob, json, os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
# the neck (Đầu mặt cổ: the head and neck are one textbook region) goes with the skull: neck muscles, larynx cartilages
MOVES = {'neck_muscles': ['skull'], 'larynx_cartilages': ['skull']}
PAT = re.compile(r'(var REG = )(\{.*?\})(; // registry)')


def main():
    p = os.path.join(ROOT, 'index.html')
    s = open(p, encoding='utf-8').read()
    m = PAT.search(s)
    reg = json.loads(m.group(2))
    regions = reg['regions']
    for f in sorted(glob.glob(os.path.join(ROOT, 'tools/regions/specs/*.json'))):
        spec = json.load(open(f, encoding='utf-8'))
        src = spec['src']
        at = next((i for i, r in enumerate(regions) if r['id'] == src), None)
        if at is None:  # already done: refresh the destinations
            at = next(i for i, r in enumerate(regions) if r['id'] in spec['dst'])
            tmpl = copy.deepcopy(regions[at])
            tmpl['id'] = src
        else:
            tmpl = copy.deepcopy(regions[at])
        lv = tmpl['levels'].rsplit('/', 1)[1]
        new = []
        for dst, d in spec['dst'].items():
            e = copy.deepcopy(tmpl)
            e['id'] = dst
            e['pack'] = f'content/{dst}/pack.json'
            e['manifest'] = f'models/{dst}/manifest.json'
            e['levels'] = f'models/{dst}/{lv}'
            if 'motions' in e: e['motions'] = f'content/{dst}/motions.json'
            e['layer_of'] = d['layer_of']
            if 'bones_with' in d: e['bones_with'] = d['bones_with']  # (the bones its muscles move or move on, outside its own region)
            if 'bones_mirror' in d: e['bones_mirror'] = d['bones_mirror']  # (modelled on the right only: its left muscles get their mirror images, js/joined.js)
            if dst != src: e['was'] = sorted(set((e.get('was') or []) + [src]) - {dst})
            else: e.pop('was', None)
            new.append(e)
        regions = [r for r in regions if r['id'] not in spec['dst'] and r['id'] != src]
        regions[at:at] = new
    for r in regions:
        if r['id'] in MOVES: r['layer_of'] = MOVES[r['id']]
    reg['regions'] = regions
    s = s[:m.start(2)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(2):]
    open(p, 'w', encoding='utf-8').write(s)
    for r in regions:
        if r.get('status') == 'member': print(r['id'], r.get('layer_of'), r.get('was', ''))


main()

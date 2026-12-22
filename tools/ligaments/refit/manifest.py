"""The numbers in a ligament layer's manifest.json that depend on the shapes (triangles, bounding boxes, centres, file sizes), taken
from the report of the written models. Names, order and everything else in the file stay as they are.
Run: python3 -I tools/ligaments/refit/manifest.py <region> [<region> ...]      (after_build.sh does it)
In:  models/<region>_ligaments/build_report.json     Out: models/<region>_ligaments/manifest.json"""
import json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
for region in sys.argv[1:]:
    folder = os.path.join(ROOT, 'models', region + '_ligaments')
    report = json.load(open(os.path.join(folder, 'build_report.json'), encoding='utf-8'))
    text = open(os.path.join(folder, 'manifest.json'), encoding='utf-8').read()
    manifest, built = json.loads(text), {p['id']: p for p in report['parts']}
    if set(built) != {p['id'] for p in manifest['parts']}:
        sys.exit(f'{region}: the models and the manifest do not hold the same parts: {sorted(set(built) ^ {p["id"] for p in manifest["parts"]})}')
    for level, values in manifest['levels'].items():
        for key in values:
            values[key] = report['levels'][level][key]
    manifest['bbox'] = report['levels']['full']['bbox']
    for part in manifest['parts']:
        for key in ('triangles', 'bbox', 'center'):
            part[key] = built[part['id']][key]
    new = json.dumps(manifest, ensure_ascii=False, indent=1) + ('\n' if text.endswith('\n') else '')
    if new != text:
        open(os.path.join(folder, 'manifest.json'), 'w', encoding='utf-8').write(new)
    print(f'{region}_ligaments manifest', 'updated' if new != text else 'unchanged')

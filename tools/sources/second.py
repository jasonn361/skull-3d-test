"""Puts the second sources of tools/sources/second/NN.json into content/: "sources" into sources.json, "facts" into every pack's
facts.json that holds the fact, "rows" into the relations that carry their own sources. "hide" (the English page only: langs vi;
"disputed: ..." both pages) goes in with --hide. "differs" is for a reader, nothing is written. No sentence is touched; it can run
any number of times.   python3 tools/sources/second.py [--hide]"""
import glob, json, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')


def save(path, old, data):
    """in the form the file has: one line, or indented"""
    if data == json.loads(old): return
    m = re.match(r'\s*[\[{]\n( +)', old)
    s = json.dumps(data, ensure_ascii=False, indent=len(m.group(1))) if m else json.dumps(data, ensure_ascii=False, separators=(',', ':') if '": ' not in old[:200] else None)
    s += '\n' if old.endswith('\n') else ''
    open(path, 'w', encoding='utf-8').write(s)


def main():
    parts = [json.load(open(f)) for f in sorted(glob.glob(os.path.join(ROOT, 'tools/sources/second/*.json')))]
    src, add, rows, hide = {}, {}, {}, {}
    for p in parts:
        for s in p.get('sources', []): src[s['id']] = s
        for into, key in ((add, 'facts'), (rows, 'rows')):
            for k, v in p.get(key, {}).items(): into.setdefault(k, []).extend(v)
        hide.update(p.get('hide', {}))
    f = os.path.join(ROOT, 'content/sources.json'); old = open(f, encoding='utf-8').read(); d = json.loads(old)
    have = {s['id'] for s in d['sources']}
    d['sources'] += [s for i, s in src.items() if i not in have]; save(f, old, d); have |= set(src)
    missing = {r['ref'] for v in [*add.values(), *rows.values()] for r in v} - have
    if missing: sys.exit(f'no such source: {sorted(missing)}')
    done = 0
    for name, table, key in (('facts.json', add, 'facts'), ('relations.json', rows, 'relations')):
        for f in glob.glob(os.path.join(ROOT, 'content/*', name)) + ([os.path.join(ROOT, 'content/relations_across.json')] if key == 'relations' else []):
            old = open(f, encoding='utf-8').read(); d = json.loads(old)
            for x in d[key]:
                refs = {s['ref'] for s in x.get('sources', [])}
                for r in table.get(x['id'], []):
                    if r['ref'] not in refs: x.setdefault('sources', []).append(r); refs.add(r['ref']); done += 1
                if key == 'facts' and '--hide' in sys.argv and x['id'] in hide:
                    if hide[x['id']].startswith('disputed'): x['status'] = 'disputed'
                    else: x['langs'] = ['vi']
            save(f, old, d)
    print(f'{done} sources added, {len(hide)} facts to hide' + ('' if '--hide' in sys.argv else ' (not written: --hide)'))


main()

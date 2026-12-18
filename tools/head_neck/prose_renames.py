"""Skull/spine prose that names a head or neck muscle uses its VTT name (cơ nhị thân, cơ cằm lưỡi, cơ cằm móng,
cơ mút, cơ thẳng đầu bên). Names of bone landmarks (hố cơ hai bụng) and the suprahyoid mnemonic (H – Hôi) keep
the old word. Idempotent.   python3 tools/head_neck/prose_renames.py"""
import os, re
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
R = [(r'(?<!hố )cơ hai bụng', 'cơ nhị thân'), (r'cơ cằm – lưỡi', 'cơ cằm lưỡi'), (r'cơ cằm – móng', 'cơ cằm móng'),
     (r'(?<!vi_alt":\[")cơ thổi kèn', 'cơ mút'), (r'cơ thẳng đầu ngoài', 'cơ thẳng đầu bên')]
for f in ['content/skull/cards.json', 'content/skull/facts.json', 'content/skull/relations.json', 'content/skull/questions.json', 'content/vertebral_column/facts.json']:
    p = os.path.join(ROOT, f); s = open(p, encoding='utf-8').read(); o = s
    for a, b in R:
        s = re.sub(a, b, s)
    if s != o:
        open(p, 'w', encoding='utf-8').write(s); print('renamed in', f)

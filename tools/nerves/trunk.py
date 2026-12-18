"""Trunk nerves (thorax and abdominal wall): the 11 intercostal nerves and the subcostal nerve, both sides
(tools/nerves/trunk_build.py)."""
PARTS = [(f'nerve.intercostal_{n}_{s}', [f'built:intercostal_{n}_{s}']) for s in ('r', 'l') for n in range(1, 12)] + \
        [(f'nerve.subcostal_{s}', [f'built:subcostal_{s}']) for s in ('r', 'l')]

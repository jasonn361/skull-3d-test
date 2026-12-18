"""Head and neck nerves: the 12 cranial nerves (the trigeminal as its root + three divisions), both sides real.
Pieces after the first are named branches (landmarks); "built:" pieces come from tools/nerves/head_build.py."""
_P = [
    ('olfactory', ['built:olfactory_bulb_{s}', 'built:olfactory_filaments_{s}']),
    ('optic', ['Optic nerve (II).{s}']),
    ('oculomotor', ['Oculomotor nerve (III).{s}']),
    ('trochlear', ['Trochlear nerve (IV).{s}']),
    ('trigeminal', ['built:trigeminal_root_{s}']),
    ('ophthalmic', ['Ophthalmic nerve.{s}']),
    ('maxillary', ['Maxillary nerve.{s}']),
    ('mandibular', ['built:mandibular_trunk_{s}', 'Anterior division of mandibular nerve.{s}', 'Posterior division of mandibular nerve.{s}',
                    'Buccal nerve.{s}', 'Lingual nerve.{s}', 'Inferior alveolar nerve.{s}', 'Nerve to mylohyoid muscle.{s}', 'Mental nerve.{s}']),
    ('abducens', ['Abducens nerve (VI).{s}']),
    ('facial', ['built:facial_trunk_{s}', 'Chorda tympani.{s}', 'built:facial_temporal_{s}', 'built:facial_zygomatic_{s}',
                'built:facial_buccal_{s}', 'built:facial_marginal_mandibular_{s}', 'built:facial_cervical_{s}']),
    ('vestibulocochlear', ['Vestibulocochlear nerve (VIII).{s}', 'Vestibular nerve.{s}']),
    ('glossopharyngeal', ['Glossopharyngeal nerve (IX).{s}']),
    ('vagus', ['built:vagus_{s}']),
    ('accessory', ['Accessory nerve (XI).{s}']),
    ('hypoglossal', ['Hypoglossal nerve (XII).{s}']),
]
PARTS = [(f'nerve.{n}_{s}', [p.format(s=s) for p in pieces]) for s in ('r', 'l') for n, pieces in _P]

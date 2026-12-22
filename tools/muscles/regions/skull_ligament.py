"""Head ligaments (thread "Add ligaments to the whole body", 2026-12-18): the temporomandibular joint and the
ligaments of the skull base, both sides real. Part id <- Z-Anatomy object name(s) (collection '3: Joints')."""
_P = [
    ('tmj_capsule', ['Articular capsule of temporomandibular joint']),
    ('tmj_disc', ['Articular disc of temporomandibular joint']),
    ('lateral_temporomandibular', ['Lateral temporomandibular ligament']),
    ('sphenomandibular', ['Sphenomandibular ligament']),
    ('stylomandibular', ['Stylomandibular ligament']),
    ('stylohyoid', ['Stylohyoid ligament']),
    ('pterygospinous', ['Pterygospinous ligament']),
]
SWAPPED = {'lateral_temporomandibular'}      # Z-Anatomy's object ".r" of this one lies on the left joint, ".l" on the right
PARTS = [(f'lig.{n}_{s}', [f"{o}.{s if n not in SWAPPED else 'rl'[s == 'r']}" for o in objs]) for s in ('r', 'l') for n, objs in _P]
BONES = ['models/skull_{level}.glb']
BUDGET = {'full': 16000, 'medium': 8000, 'low': 3200}
MIN = {'full': 160, 'medium': 100, 'low': 60}

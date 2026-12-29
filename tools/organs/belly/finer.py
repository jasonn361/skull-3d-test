"""More points beside the painted borders of the belly's organs, on the detailed level: the step of the chest's organs (tools/organs/finer.py)
with the belly's own rules (landmarks.py here). The belly has no rings of cartilage to mark.

Run: /tmp/bvenv/bin/python tools/organs/belly/finer.py abdomen|pelvis [WORK]     after tools/muscles/run_all.sh; default WORK: /tmp/<place>_organs_build"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
_spec = importlib.util.spec_from_file_location('belly_landmarks', os.path.join(HERE, 'landmarks.py'))
_spec.loader.exec_module(importlib.util.module_from_spec(_spec))                 # (puts the belly's rows and rules into the engine)
import finer as F  # noqa: E402  (tools/organs/finer.py)

F.RINGED = ()
WIDE = ('parietal_peritoneum', 'greater_omentum', 'mesentery', 'liver')          # (as wide as the belly)
SMALL = ('_duct', 'gallbladder', 'appendix', 'anal_canal')                       # (narrow, looked at from close by)
F.aims = lambda pid: F.WIDE if any(w in pid for w in WIDE) and 'ligament' not in pid else F.SMALL if any(w in pid for w in SMALL) else F.OTHERS

if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('abdomen', 'pelvis'):
        raise SystemExit(__doc__)
    F.main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else f'/tmp/{sys.argv[1]}_organs_build')

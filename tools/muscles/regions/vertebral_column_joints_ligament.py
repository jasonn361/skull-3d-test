"""The joint-surface (articular) cartilage of the vertebral column: member region vertebral_column_joint_cartilages, parts of the ligament
layer (the person's choice of 2026-12-21: joint cartilage shows with the ligaments, beside menisci and discs).

Its shapes are not Z-Anatomy objects: tools/cartilage/articular.py raises them on the app's own bones, on the faces
Z-Anatomy marks as joint surfaces, and writes geom_{level}.npz itself. Only the later steps of tools/muscles run:

    /tmp/bvenv/bin/python -I tools/cartilage/articular.py vertebral_column
    REGION=vertebral_column_joints LAYER=ligament /tmp/bvenv/bin/python -I tools/muscles/bake.py
    REGION=vertebral_column_joints LAYER=ligament node tools/muscles/write_glb.mjs
    REGION=vertebral_column_joints LAYER=ligament /tmp/bvenv/bin/python -I tools/muscles/check.py

(tools/cartilage/README.md has the whole order.)"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'cartilage'))
import joints_vertebral_column as _d  # noqa: E402

PARTS = [(p['id'], sorted({s['bone'] for s in p['pieces']})) for p in _d.PARTS]     # (the bones each part lies on)
BONES = [b if isinstance(b, str) else b[0] for b in _d.BONES]                       # (a model of another region, read for one bone, hides as a whole)
DIR, STEM = _d.MEMBER, 'cartilages'
SOURCE = _d.SOURCE

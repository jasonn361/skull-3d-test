"""Ligaments of the thorax (costovertebral joints, intercostal membranes), both sides real. Z-Anatomy's left
intra-articular ligament of the head of rib has no '.l'. Shared part lists: trunk_ligament_lists.py."""
import importlib.util, os
_s = importlib.util.spec_from_file_location("_tll", os.path.join(os.path.dirname(os.path.abspath(__file__)), "trunk_ligament_lists.py"))
_m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
PARTS = _m.THORAX
BONES = ['models/thorax/thorax_{level}.glb', 'models/vertebral_column/vertebral_column_{level}.glb']
BUDGET = {"full": 40000, "medium": 20000, "low": 8000}   # (2026-12-19: +11 built parts)
MIN = {"full": 160, "medium": 100, "low": 60}
SHEETS = ('lig.external_intercostal_membrane', 'lig.internal_intercostal_membrane')

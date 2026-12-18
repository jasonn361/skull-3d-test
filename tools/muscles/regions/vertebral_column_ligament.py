"""Ligaments of the vertebral column (thread "Add ligaments to the whole body", 2026-12-18): intervertebral discs
(anulus + nucleus pulposus joined), longitudinal ligaments, ligamenta flava, interspinous, supraspinous, nuchal,
intertransverse. Part id <- Z-Anatomy object name(s) (collection '3: Joints'). Shared part lists: trunk_ligament_lists.py."""
import importlib.util, os
_s = importlib.util.spec_from_file_location("_tll", os.path.join(os.path.dirname(os.path.abspath(__file__)), "trunk_ligament_lists.py"))
_m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
PARTS = _m.SPINE
BONES = ['models/vertebral_column/vertebral_column_{level}.glb', 'models/skull_{level}.glb', 'models/pelvis/pelvis_{level}.glb']
BUDGET = {"full": 30000, "medium": 15000, "low": 6000}
MIN = {"full": 160, "medium": 100, "low": 60}

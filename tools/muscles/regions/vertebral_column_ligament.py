"""Ligaments of the vertebral column (thread "Add ligaments to the whole body", 2026-12-18): intervertebral discs
(anulus + nucleus pulposus joined), longitudinal ligaments, ligamenta flava, interspinous, supraspinous, nuchal,
intertransverse; craniovertebral ligaments built from sources (tools/ligaments/craniovertebral.py). Part id <- Z-Anatomy object name(s) (collection '3: Joints'). Shared part lists: trunk_ligament_lists.py."""
import importlib.util, os
_s = importlib.util.spec_from_file_location("_tll", os.path.join(os.path.dirname(os.path.abspath(__file__)), "trunk_ligament_lists.py"))
_m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)
# craniovertebral ligaments Z-Anatomy lacks: built by tools/ligaments/craniovertebral.py into /tmp/za/lig_plus.blend
CV = [('lig.transverse_atlas', ['Transverse ligament of atlas (built)']), ('lig.alar_r', ['Alar ligament (built).r']),
      ('lig.alar_l', ['Alar ligament (built).l']), ('lig.apical_dens', ['Apical ligament of dens (built)']),
      ('lig.tectorial', ['Tectorial membrane (built)']), ('lig.anterior_atlanto_occipital', ['Anterior atlanto-occipital membrane (built)']),
      ('lig.posterior_atlanto_occipital', ['Posterior atlanto-occipital membrane (built)'])]
PARTS = _m.SPINE + CV
BONES = ['models/vertebral_column/vertebral_column_{level}.glb', 'models/skull_{level}.glb', 'models/pelvis/pelvis_{level}.glb']
BUDGET = {"full": 33000, "medium": 16500, "low": 6600}
MIN = {"full": 160, "medium": 100, "low": 60}

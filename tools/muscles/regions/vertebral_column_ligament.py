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
# larynx (tools/ligaments/larynx.py builds the ones Z-Anatomy lacks into the same blend). Two Z-Anatomy objects are
# misnamed: its "Quadrangular membrane" lies between the thyroid cartilage and the hyoid (= thyrohyoid membrane) and
# its "Cricopharyngeal ligament" runs from the cricoid arch to the vocal process and thyroid angle (= conus elasticus).
LX = [('lig.thyrohyoid_membrane', ['Quadrangular membrane.r', 'Quadrangular membrane.l']),
      ('lig.median_thyrohyoid', ['Median thyrohyoid ligament']),
      ('lig.lateral_thyrohyoid_r', ['Lateral thyrohyoid ligament.r']), ('lig.lateral_thyrohyoid_l', ['Lateral thyrohyoid ligament.l']),
      ('lig.conus_elasticus', ['Cricopharyngeal ligament.r', 'Cricopharyngeal ligament.l']),
      ('lig.median_cricothyroid', ['Median cricothyroid ligament']),
      ('lig.thyroepiglottic', ['Thyro-epiglottic ligament (built)']), ('lig.hyoepiglottic', ['Hyo-epiglottic ligament (built)']),
      ('lig.cricotracheal', ['Cricotracheal ligament (built)'])]
for _k, _n in [('quadrangular_membrane', 'Quadrangular membrane (built)'), ('vestibular', 'Vestibular ligament (built)'),
               ('vocal', 'Vocal ligament (built)'), ('posterior_cricoarytenoid', 'Posterior crico-arytenoid ligament (built)'),
               ('cricothyroid_capsule', 'Cricothyroid joint capsule (built)'), ('cricoarytenoid_capsule', 'Crico-arytenoid joint capsule (built)')]:
    LX += [(f'lig.{_k}_r', [_n + '.r']), (f'lig.{_k}_l', [_n + '.l'])]
PARTS = _m.SPINE + CV + LX
BONES = ['models/vertebral_column/vertebral_column_{level}.glb', 'models/skull_{level}.glb', 'models/pelvis/pelvis_{level}.glb']
BUDGET = {"full": 40000, "medium": 20000, "low": 8000}
MIN = {"full": 160, "medium": 100, "low": 60}

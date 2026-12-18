"""The laryngeal cartilages (thyroid, cricoid, both arytenoids, epiglottis): member region larynx_cartilages, layer
"cartilage", layer_of the vertebral column. Own model (2026-12-18), so they show with the bones whether or not the
neck muscles are on, and the larynx ligaments have them to hang on. Part ids unchanged from when they sat in the neck
muscle model. Build: REGION=larynx LAYER=cartilage NO_PREVIEW=1 sh tools/muscles/run_all.sh"""
import os as _os, sys as _sys
_sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', '..', 'head_neck'))
from data import CARTILAGES as _CART

PARTS = [(pid, objs) for pid, objs, *_ in _CART]
BONES = ['models/skull_{level}.glb', 'models/vertebral_column/vertebral_column_{level}.glb']
BUDGET = {'full': 8000, 'medium': 4000, 'low': 1600}
MIN = {'full': 500, 'medium': 260, 'low': 120}
SOURCE = 'Z-Anatomy Startup.blend, laryngeal cartilages (CC BY-SA 4.0)'

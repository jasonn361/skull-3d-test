"""The part list of the layer and region being built (LAYER=, REGION=: see config.py). Every step imports PARTS from here.
The order is the node order in every GLB and in manifest.json."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import PARTS  # noqa: E402,F401

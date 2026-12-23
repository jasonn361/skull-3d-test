"""lv.py JOINT LEVEL : one detail level (full, medium, low) of a fitted joint; TARGETS of fit_<joint>.py holds the triangles each part may have"""

import sys
import pickle
from paths import WORK
from world import *
import importlib

n, lv = sys.argv[1:3]
M = importlib.import_module("fit_" + n)
W = load_world(f"{WORK}/{n}.world")
L = W.level(lv, M.TARGETS[lv])
W.dump(f"{WORK}/{n}_{lv}.pkl", lv)
pickle.dump(L, open(f"{WORK}/{n}_{lv}_rec.pkl", "wb"))

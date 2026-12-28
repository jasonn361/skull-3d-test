"""lv.py JOINT LEVEL : one detail level (full, medium, low) of a fitted joint; TARGETS of fit_<joint>.py holds the triangles each part may have"""

import sys
import pickle
from paths import WORK
from world import *
import importlib

n, lv = sys.argv[1:3]
M = importlib.import_module("fit_" + n)
W = load_world(f"{WORK}/{n}.world")
given = None
if getattr(M, "BASE", None):  # a joint laid into the finished world of another one (fit_neck.py): that one's parts are there for these to lie on
    rec = pickle.load(open(f"{WORK}/{M.BASE}_{lv}_rec.pkl", "rb"))
    given = {k: M.given(k, r) for k, r in rec.items() if k not in M.NEW}
    given.update({k: M.given(k, rec[a]) for k, a in getattr(M, "SPLIT", {}).items()})  # (a piece of a finished part that is a part of its own now)
L = W.level(lv, M.TARGETS[lv], given)
W.dump(f"{WORK}/{n}_{lv}.pkl", lv, only=getattr(M, "OUT", None), join=getattr(M, "JOIN", {}))
pickle.dump(L, open(f"{WORK}/{n}_{lv}_rec.pkl", "wb"))

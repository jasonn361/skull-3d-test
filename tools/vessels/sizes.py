"""Vessel thickness that does not come from Z-Anatomy (tools/vessels/build_paths.py).

SIZES: Z-Anatomy object -> [(height y in metres on this model, lumen diameter in mm or None = Z-Anatomy's own), ...],
       top to bottom or bottom to top; only where two independent measurement studies agree (sources beside each).
CAP:   Z-Anatomy object -> the widest the vessel is drawn (mm). Z-Anatomy flares the start of a side branch out to
       the width of its parent; a small branch is held to its own size instead."""

SIZES = {}

CAP = {}

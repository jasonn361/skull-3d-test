"""The folders the fit tools read and write; set the variables to change them (see ../README.md).
REFIT_WORK     working folder: the prepared sources and the results of every step (<joint>.world, <joint>_<level>.pkl ...)
REFIT_SOURCE   a checkout of a release from before the refit (9.27.0 to 9.29.0): its bones, and its ligaments = the source
REFIT_MUSCLES  a checkout whose muscles the ligaments give way under (tuck.py)
REFIT_ROOM     <limb>_cartilage_wanted_<level>.glb: the joint cartilage that needs room under the capsules (may be missing)
REFIT_CARTILAGES a checkout with the joint cartilage layers, which the ligaments keep clear of in the movements (may be missing)
REFIT_BUILD    the folder with the ligament builds (tools/muscles/run_all.sh, LAYER=ligament): <region>_ligaments_build/raw.npz
REFIT_BLEND    leg.blend (tools/ligaments/knee.py)"""

import os

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", ".."))
WORK = os.environ.get("REFIT_WORK", "/tmp/eng")
SOURCE = os.environ.get("REFIT_SOURCE", "/tmp/live_wt")
MUSCLES = os.environ.get("REFIT_MUSCLES", REPO)
CARTILAGES = os.environ.get("REFIT_CARTILAGES", REPO)
ROOM = os.environ.get("REFIT_ROOM", "/tmp/room")
BUILD = os.environ.get("REFIT_BUILD", "/tmp")
BLEND = os.environ.get("REFIT_BLEND", "/tmp/za/leg.blend")

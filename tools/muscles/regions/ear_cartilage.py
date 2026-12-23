"""The cartilage of the auricle, right and left (thread "Add the missing cartilage", 2026-12-22): member region
ear_cartilages, layer "cartilage", layer_of the skull (js/mix.js HARD: it comes with the skull's bones and has no switch
of its own, like the larynx and nose cartilages; the person's choice of 2026-12-21).

No free model has this cartilage: tools/cartilage/ear.py builds it from the source's skin of the auricle and writes the
raw.npz that tools/muscles/extract.py writes for other regions. After that the steps are the shared ones:

    /tmp/bvenv/bin/python -I tools/cartilage/ear.py --extract /tmp/za/Z-Anatomy/Startup.blend /tmp/cartilage_build/ear.npz
    /tmp/bvenv/bin/python -I tools/cartilage/ear.py /tmp/cartilage_build/ear.npz /tmp/ear_cartilages_build
    REGION=ear LAYER=cartilage NO_PREVIEW=1 sh tools/muscles/run_all.sh
then python3 tools/cartilage/build_content.py ear   (tools/cartilage/README.md has the whole order)"""
PARTS = [
    ('ear.auricular_cartilage_r', ['Auricular cartilage.r']),
    ('ear.auricular_cartilage_l', ['Auricular cartilage.l']),
]
BONES = ['models/skull_{level}.glb']
BUDGET = {'full': 10400, 'medium': 4800, 'low': 1600}
MIN = {'full': 420, 'medium': 260, 'low': 150}
SOURCE = 'built from the auricle\'s skin of Z-Anatomy Startup.blend, regions of the human body (CC BY-SA 4.0), by tools/cartilage/ear.py'

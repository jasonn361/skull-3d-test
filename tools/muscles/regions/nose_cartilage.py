"""The cartilages of the external nose (thread "Add the missing cartilage", 2026-12-21): member region
nose_cartilages, layer "cartilage", layer_of the skull (js/mix.js HARD: they come with the skull's bones and have no
switch of their own, like the larynx cartilages; the person's choice of 2026-12-21).

Z-Anatomy has five: the septal cartilage, its two lateral processes (the lateral nasal cartilages; TA98 A06.1.01.014
"processus lateralis") and the two major alar cartilages. It has no minor alar, accessory or vomeronasal cartilages,
and BodyParts3D has only one fused "set of nasal cartilages", so those small ones are left out (the group card in
tools/cartilage/data_nose.py says so).

Build: REGION=nose LAYER=cartilage NO_PREVIEW=1 sh tools/muscles/run_all.sh
then   python3 tools/cartilage/build_content.py nose   (tools/cartilage/README.md has the whole order)"""
PARTS = [
    ('nose.septal_cartilage', ['Nasal septal cartilage']),
    ('nose.lateral_cartilage_r', ['Lateral process of nasal septal cartilage.r']),
    ('nose.lateral_cartilage_l', ['Lateral process of nasal septal cartilage.l']),
    ('nose.major_alar_cartilage_r', ['Major alar cartilage.r']),
    ('nose.major_alar_cartilage_l', ['Major alar cartilage.l']),
]
BONES = ['models/skull_{level}.glb']
# small, thin plates: every source triangle is kept on the detailed models (the source has 1,742 in all)
BUDGET = {'full': 4000, 'medium': 2400, 'low': 1200}
MIN = {'full': 340, 'medium': 220, 'low': 120}
SOURCE = 'Z-Anatomy Startup.blend, nasal cartilages (CC BY-SA 4.0)'

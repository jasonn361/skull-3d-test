"""Part list for the right lower limb's ligaments and joint capsules (phase H step 1, 2026-12-18):
part id <- Z-Anatomy object name(s) (collection '3: Joints'). Built with the muscle steps: LAYER=ligament
(tools/muscles/run_all.sh). The order here is the node order in every GLB and in manifest.json.
Left out on purpose: the patellar ligament (in Z-Anatomy it is the end of the rectus femoris mesh, already shown
with the muscles), the ankle joint capsule and the anterior tibiotalar part of the deltoid ligament (Z-Anatomy
has no model of them), the plantar calcaneonavicular and calcaneocuboid ligaments (no Vietnamese name
found in any source yet), the long plantar ligament (Z-Anatomy's model reaches the first metatarsal
and medial cuneiform, which textbooks don't describe), and the small between the tarsal, metatarsal and toe bones (a later step)."""
PARTS = [
    # hip joint
    ('lig.hip_capsule_r', ['Articular capsule of hip joint.r', 'Frenula capsulae.r']),
    ('lig.iliofemoral_r', ['Descending part of iliofemoral ligament.r', 'Transverse part of iliofemoral ligament.r']),
    ('lig.pubofemoral_r', ['Pubofemoral ligament.r']),
    ('lig.ischiofemoral_r', ['Ischiofemoral ligament.r']),
    ('lig.zona_orbicularis_r', ['Zona orbicularis.r']),
    ('lig.acetabular_labrum_r', ['Acetabular labrum.r']),
    ('lig.transverse_acetabular_r', ['Transverse acetabular ligament.r']),
    ('lig.head_of_femur_r', ['Ligament of head of femur.r']),
    # knee joint
    ('lig.knee_capsule_r', ['Articular capsule of knee joint.r']),
    ('lig.tibial_collateral_r', ['Superficial part of tibial collateral ligament.r', 'Deep part of tibial collateral ligament.r']),
    ('lig.fibular_collateral_r', ['Fibular collateral ligament.r']),
    ('lig.anterior_cruciate_r', ['Anterior cruciate ligament.r']),
    ('lig.posterior_cruciate_r', ['Posterior cruciate ligament.r']),
    ('lig.medial_meniscus_r', ['Medial meniscus.r']),
    ('lig.lateral_meniscus_r', ['Lateral meniscus.r']),
    ('lig.transverse_knee_r', ['Transverse ligament of knee.r']),
    ('lig.oblique_popliteal_r', ['Oblique popliteal ligament.r']),
    ('lig.arcuate_popliteal_r', ['Arcuate popliteal ligament.r']),
    # tibiofibular joints
    ('lig.superior_tibiofibular_capsule_r', ['Articular capsule of superior tibiofibular joint.r']),
    ('lig.anterior_fibular_head_r', ['Anterior ligament of fibular head.r']),
    ('lig.posterior_fibular_head_r', ['Posterior ligament of fibular head.r']),
    ('lig.interosseous_membrane_leg_r', ['Interosseous membrane of leg.r']),
    ('lig.anterior_tibiofibular_r', ['Anterior tibiofibular ligament.r']),
    ('lig.posterior_tibiofibular_r', ['Posterior tibiofibular ligament.r', 'Transverse tibiofibular ligament.r']),
    # ankle joint
    ('lig.deltoid_r', ['Tibionavicular ligament.r', 'Tibiocalcaneal ligament.r', 'Posterior tibiotalar ligament.r']),
    ('lig.anterior_talofibular_r', ['Anterior talofibular ligament.r']),
    ('lig.calcaneofibular_r', ['Calcaneofibular ligament.r']),
    ('lig.posterior_talofibular_r', ['Posterior talofibular ligament.r']),
    # foot (the main ones)
    ('lig.interosseous_talocalcaneal_r', ['Talocalcaneal interosseous ligament.r']),
]

"""Part list for the right lower limb's ligaments and joint capsules (phase H step 1, 2026-12-18):
part id <- Z-Anatomy object name(s) (collection '3: Joints'). Built with the muscle steps: LAYER=ligament
(tools/muscles/run_all.sh). The order here is the node order in every GLB and in manifest.json.
Left out on purpose: the ankle joint capsule and the anterior tibiotalar part of the deltoid ligament (Z-Anatomy
has no model of them). (2026-12-19: the foot's ligaments were added, the long plantar one trimmed by tools/ligaments/foot.py; the
meniscofemoral ligaments, patellar retinacula and patellar ligament (cut from the rectus femoris mesh, where
Z-Anatomy draws it) built by tools/ligaments/knee.py)."""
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
    # (2026-12-19) meniscofemoral ligaments built by tools/ligaments/knee.py and the patellar retinacula (sheets; Z-Anatomy's straps stop short of the tibia)
    ('lig.patellar_r', ['Patellar ligament (built).r']),
    ('lig.anterior_meniscofemoral_r', ['Anterior meniscofemoral ligament (built).r']),
    ('lig.posterior_meniscofemoral_r', ['Posterior meniscofemoral ligament (built).r']),
    ('lig.medial_patellar_retinaculum_r', ['Medial patellar retinaculum (built).r']),
    ('lig.lateral_patellar_retinaculum_r', ['Lateral patellar retinaculum (built).r']),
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
    # foot (2026-12-19: every foot ligament Terminologia Anatomica names that Z-Anatomy models; build from the blend
    # tools/ligaments/foot.py writes, which holds the trimmed long plantar ligament)
    # subtalar joint
    ('lig.interosseous_talocalcaneal_r', ['Talocalcaneal interosseous ligament.r']),
    ('lig.lateral_talocalcaneal_r', ['Lateral talocalcaneal ligament.r']),
    ('lig.medial_talocalcaneal_r', ['Medial talocalcaneal ligament.r']),
    ('lig.posterior_talocalcaneal_r', ['Posterior talocalcaneal ligament.r']),
    # talocalcaneonavicular joint
    ('lig.talonavicular_r', ['Talonavicular ligament.r']),
    ('lig.plantar_calcaneonavicular_r', ['Plantar calcaneonavicular ligament.r']),
    ('lig.bifurcate_r', ['Calcaneonavicular ligament.r', 'Calcaneocuboid ligament.r']),
    # calcaneocuboid joint
    ('lig.dorsal_calcaneocuboid_r', ['Dorsal calcaneocuboid ligament.r']),
    ('lig.plantar_calcaneocuboid_r', ['Plantar calcaneocuboid ligament.r']),
    ('lig.long_plantar_r', ['Long plantar ligament (built).r']),
    # cuboideonavicular, cuneonavicular, intercuneiform and cuneocuboid joints
    ('lig.dorsal_cuboideonavicular_r', ['Dorsal cuboideonavicular ligament.r']),
    ('lig.plantar_cuboideonavicular_r', ['Plantar cuboideonavicular ligament.r']),
    ('lig.dorsal_cuneonavicular_r', ['Dorsal cuneonavicular ligaments.r']),
    ('lig.plantar_cuneonavicular_r', ['Plantar cuneonavicular ligaments.r']),
    ('lig.dorsal_intercuneiform_r', ['Dorsal intercuneiform ligaments.r']),
    ('lig.plantar_intercuneiform_r', ['Plantar intercuneiform ligaments.r']),
    ('lig.interosseous_intercuneiform_r', ['Intercuneiform interosseous ligaments.r']),
    ('lig.dorsal_cuneocuboid_r', ['Dorsal cuneocuboid ligament.r']),
    ('lig.plantar_cuneocuboid_r', ['Plantar cuneocuboid ligament.r']),
    ('lig.interosseous_cuneocuboid_r', ['Cuneocuboid interosseous ligament.r']),
    # tarsometatarsal joints
    ('lig.dorsal_tarsometatarsal_r', ['Dorsal tarsometatarsal ligaments.r']),
    ('lig.plantar_tarsometatarsal_r', ['Plantar tarsometatarsal ligaments.r']),
    ('lig.interosseous_cuneometatarsal_r', ['Cuneometatarsal interosseous ligaments.r']),
    # intermetatarsal joints
    ('lig.dorsal_metatarsal_r', ['Dorsal metatarsal ligaments.r']),
    ('lig.plantar_metatarsal_r', ['Plantar metatarsal ligaments.r']),
    ('lig.interosseous_metatarsal_r', ['Metatarsal interosseous ligaments.r']),
    # metatarsophalangeal joints
    ('lig.mtp_capsules_r', ['Articular capsules of metatarsophalangeal joints.r']),
    ('lig.mtp_collateral_r', ['Collateral metatarsophalangeal ligaments.r']),
    ('lig.mtp_plantar_r', ['Plantar metatarsophalangeal ligaments.r']),
    ('lig.deep_transverse_metatarsal_r', ['Deep transverse metatarsal ligament.r']),
    # interphalangeal joints of the foot
    ('lig.ip_capsules_foot_r', ['Articular capsules of proximal interphalangeal joints of foot.r',
                                'Articular capsules of distal interphalangeal joints of foot.r',
                                'Articular capsule of interphalangeal joint of great toe.r']),
    ('lig.ip_collateral_foot_r', ['Collateral interphalangeal ligaments of foot.r']),
    ('lig.ip_plantar_foot_r', ['Plantar interphalangeal ligaments.r']),
]

# (2026-12-19: 63 parts with the foot: a larger budget than the other ligament layers)
BUDGET, MIN = {'full': 45000, 'medium': 22000, 'low': 9000}, {'full': 120, 'medium': 80, 'low': 48}

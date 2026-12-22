"""Leg nerves (lumbar + sacral plexus), right side; the left is the mirrored ghost like the leg muscles.
PARTS: part id -> source pieces. The first piece is the nerve itself; the others are its named branches, kept in the
same part and shown as its landmarks ("nhánh ..."), the way a muscle's heads are. "built:<id>" = drawn here from
sources because Z-Anatomy has no such curve (tools/nerves/build_paths.py BUILT)."""

PARTS = [
    ('nerve.iliohypogastric_r', ['Iliohypogastric nerve.r']),
    ('nerve.ilioinguinal_r', ['Ilio-inguinal nerve.r']),
    ('nerve.genitofemoral_r', ['Genitofemoral nerve.r', 'Femoral branch of genitofemoral nerve.r', 'Genital branch of genitofemoral nerve.r']),
    ('nerve.lateral_femoral_cutaneous_r', ['Lateral femoral cutaneous nerve.r']),
    ('nerve.femoral_r', ['Femoral nerve.r', 'Anterior cutaneous branches of femoral nerve.r+Medial crural cutaneous branches of saphenous nerve.r']),
    ('nerve.saphenous_r', ['Saphenous nerve.r#0,1', 'Infrapatellar branch of saphenous nerve.r', 'Saphenous nerve.r#2,3']),
    ('nerve.obturator_r', ['Obturator nerve.r', 'Anterior branch of obturator nerve.r', 'Posterior branch of obturator nerve.r']),
    ('nerve.superior_gluteal_r', ['Superior gluteal nerve.r']),
    ('nerve.inferior_gluteal_r', ['built:inferior_gluteal']),
    ('nerve.to_piriformis_r', ['Nerve to piriformis muscle.r']),
    ('nerve.to_obturator_internus_r', ['built:to_obturator_internus', 'built:to_superior_gemellus']),
    ('nerve.to_quadratus_femoris_r', ['Nerve to quadratus femoris muscle.r']),
    ('nerve.posterior_femoral_cutaneous_r', ['Posterior femoral cutaneous nerve.r#0', 'Anterior root of posterior femoral cutaneous nerve.r#1,2',
                                             'Posterior root of posterior femoral cutaneous nerve.r#0,1']),
    ('nerve.pudendal_r', ['Pudendal nerve.r']),
    ('nerve.sciatic_r', ['Sciatic nerve.r']),
    ('nerve.tibial_r', ['Tibial nerve.r']),
    ('nerve.medial_plantar_r', ['Medial plantar nerve.r', 'Common plantar digital branches of medial plantar nerve',
                                'Proper plantar digital branches of medial plantar nerve.r']),
    ('nerve.lateral_plantar_r', ['Lateral plantar nerve.r', 'Common plantar digital branches of lateral plantar nerve.r',
                                 'Proper plantar digital branches of lateral plantar nerve.r']),
    ('nerve.medial_sural_cutaneous_r', ['Medial sural cutaneous nerve.r']),
    ('nerve.sural_r', ['Sural nerve.r']),
    ('nerve.common_fibular_r', ['Common fibular nerve.r', 'Sural communicating branch of common fibular nerve.r']),
    ('nerve.lateral_sural_cutaneous_r', ['built:lateral_sural_cutaneous']),
    ('nerve.superficial_fibular_r', ['Superficial fibular nerve.r', 'Medial dorsal cutaneous nerve of foot.r',
                                     'Intermediate dorsal cutaneous nerve of foot.r', 'Dorsal digital branches of superficial fibular nerve.r']),
    ('nerve.deep_fibular_r', ['Deep fibular nerve.r', 'Muscular branches of deep fibular nerve.r', 'Dorsal digital branches of deep fibular nerve.r']),
]

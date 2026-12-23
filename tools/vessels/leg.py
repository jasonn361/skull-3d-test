"""Leg vessels (arteries and veins of the lower limb), right side; the left is the mirrored ghost like the leg muscles
and nerves.

The list follows the VTT lecture (7.2.4 Mạch máu chi dưới, book pages 173 to 176: động mạch đùi, khoeo, chày trước,
mu chân, chày sau, gan chân trong, gan chân ngoài; tĩnh mạch chi dưới), and the Y Hà Nội chapter "Mạch máu chi trên
và mạch máu chi dưới" where VTT is silent (động mạch mông trên, mông dưới, bịt; the smaller branches; các tĩnh mạch
nông). Groups, names and facts: data_leg.py.

PARTS: part id -> source pieces. The first piece is the vessel itself; the others are its named branches ("nhánh ..."),
kept in the same part and shown as its landmarks, the way a nerve's branches are. A named artery or vein ("động mạch
...", "tĩnh mạch ...") is a part of its own.
A piece is a Z-Anatomy object, all of its lines or some: "Object#0,1" = its lines 0 and 1; "Object#0<Other" = line 0
from its start to where object Other meets it; "Object#0>Other" = from there to its end ("Other#1^" = where Other's
line 1 starts, "Other#1$" = where it ends); "a+b" = stretches joined end to end as one tube. "built:<id>" = drawn here
from the textbook course because Z-Anatomy has no such curve, or has it wrong (tools/vessels/built.py)."""

ARTERIES = [
    # động mạch đùi
    ('artery.femoral_r', ['Femoral artery.r']),
    ('artery.superficial_epigastric_r', ['Superficial epigastric artery.r']),
    ('artery.superficial_circumflex_iliac_r', ['built:superficial_circumflex_iliac_artery']),
    ('artery.superficial_external_pudendal_r', ['Superficial external pudendal artery.r']),
    ('artery.deep_external_pudendal_r', ['Deep external pudendal artery.r']),
    ('artery.deep_femoral_r', ['Deep femoral artery.r']),
    ('artery.lateral_circumflex_femoral_r', ['Lateral circumflex femoral artery.r', 'Descending branch of lateral circumflex femoral artery']),
    ('artery.medial_circumflex_femoral_r', ['Medial circumflex femoral artery.r']),
    # (Z-Anatomy runs its four across the front of the femur; the textbook's pass backward round it: built.py)
    ('artery.perforating_r', ['built:perforating_arteries']),
    # (Z-Anatomy keeps it inside its "Superior medial genicular artery": the two lines from the femoral artery at the
    #  adductor hiatus, down through vastus medialis to the medial side of the knee)
    ('artery.descending_genicular_r', ['Superior medial genicular artery.r#0,1']),
    # động mạch khoeo
    # (the popliteal artery ends at the lower border of popliteus, where the anterior tibial artery leaves it; Z-Anatomy's
    #  line runs 13 mm further, to where the fibular artery leaves: that stretch is the start of the posterior tibial
    #  artery, as the textbook has the fibular artery arise from the posterior tibial artery below popliteus)
    ('artery.popliteal_r', ['Popliteal artery.r#0<Anterior tibial artery.r']),
    # (Z-Anatomy calls this object "Middle genicular artery", but it is two large branches that leave the popliteal
    #  artery behind the knee and run to the medial head of gastrocnemius and to plantaris and the lateral head: the
    #  textbook's sural arteries. No line of it pierces the capsule to the cruciate ligaments, so the middle genicular
    #  artery is one the source lacks: built.py)
    ('artery.sural_r', ['Middle genicular artery.r']),
    ('artery.middle_genicular_r', ['built:middle_genicular_artery']),
    ('artery.superior_medial_genicular_r', ['Superior medial genicular artery.r#2']),
    ('artery.superior_lateral_genicular_r', ['Superior lateral genicular artery.r']),
    ('artery.inferior_medial_genicular_r', ['Inferior medial genicular artery.r']),
    ('artery.inferior_lateral_genicular_r', ['Inferior lateral genicular artery.r']),
    # (Z-Anatomy's "Patellar anastomosis" line 0 runs on from the network, down through tibialis anterior, to the
    #  anterior tibial artery where that artery has just come through the gap above the interosseous membrane: that
    #  last stretch, from where line 1 leaves it, is the anterior tibial recurrent artery)
    ('artery.genicular_anastomosis_r', ['Patellar anastomosis.r#0<Patellar anastomosis.r#1^', 'Patellar anastomosis.r#1,2,3,4']),
    # động mạch chày trước, động mạch mu chân
    ('artery.anterior_tibial_r', ['Anterior tibial artery.r']),
    ('artery.anterior_tibial_recurrent_r', ['Patellar anastomosis.r#0>Patellar anastomosis.r#1^']),
    ('artery.posterior_tibial_recurrent_r', ['built:posterior_tibial_recurrent_artery']),
    ('artery.anterior_lateral_malleolar_r', ['built:anterior_lateral_malleolar_artery']),
    ('artery.anterior_medial_malleolar_r', ['built:anterior_medial_malleolar_artery']),
    ('artery.dorsalis_pedis_r', ['Dorsalis pedis artery.r']),
    ('artery.lateral_tarsal_r', ['Lateral tarsal artery.r']),
    ('artery.medial_tarsal_r', ['built:medial_tarsal_arteries']),
    ('artery.arcuate_r', ['Arcuate artery.r']),
    ('artery.dorsal_metatarsal_r', ['Dorsal metatarsal arteries.r']),
    ('artery.dorsal_digital_foot_r', ['Dorsal digital arteries of foot.r']),
    ('artery.deep_plantar_r', ['Deep plantar artery.r']),
    # động mạch chày sau
    ('artery.posterior_tibial_r', ['Popliteal artery.r#0>Anterior tibial artery.r+Posterior tibial artery.r',
                                   'built:circumflex_fibular_branch', 'Calcaneal branches of posterior tibial artery.r']),
    ('artery.fibular_r', ['Fibular artery.r#0,2,3,4', 'Fibular artery.r#1', 'Calcaneal branches of fibular artery.r']),
    # động mạch gan chân trong, động mạch gan chân ngoài
    ('artery.medial_plantar_r', ['Medial plantar artery.r', 'Superficial branch of medial plantar artery.r']),
    ('artery.lateral_plantar_r', ['Lateral plantar artery.r']),
    ('artery.deep_plantar_arch_r', ['Plantar arch.r']),
    ('artery.plantar_metatarsal_r', ['Plantar metatarsal arteries.r', 'Perforating branches of plantar metatarsal arteries.r']),
    ('artery.common_plantar_digital_r', ['Common plantar digital arteries.r']),
    ('artery.proper_plantar_digital_r', ['Proper plantar digital arteries.r']),
    # Y Hà Nội 2.1.7 to 2.1.9: the branches of the internal iliac artery to the lower limb
    ('artery.superior_gluteal_r', ['Superior gluteal artery.r']),
    ('artery.inferior_gluteal_r', ['Inferior gluteal artery.r']),
    ('artery.obturator_r', ['Obturator artery.r']),
]

VEINS = [
    # các tĩnh mạch sâu (they run with the arteries and carry their names)
    ('vein.femoral_r', ['Femoral vein.r']),
    ('vein.deep_femoral_r', ['Deep femoral vein.r']),
    ('vein.lateral_circumflex_femoral_r', ['Lateral circumflex femoral veins.r']),
    ('vein.medial_circumflex_femoral_r', ['Medial circumflex femoral veins.r']),
    ('vein.perforating_r', ['built:perforating_veins']),
    # (the popliteal vein begins where the anterior and posterior tibial veins unite, at the lower border of popliteus;
    #  Z-Anatomy's "Anterior tibial veins" line runs on 37 mm above that union before its "Popliteal vein" starts)
    ('vein.popliteal_r', ['Anterior tibial veins.r#0>Posterior tibial veins.r+Popliteal vein.r']),
    ('vein.genicular_r', ['Genicular veins.r']),
    ('vein.anterior_tibial_r', ['Anterior tibial veins.r#0<Posterior tibial veins.r']),
    ('vein.posterior_tibial_r', ['Posterior tibial veins.r']),
    ('vein.fibular_r', ['Fibular veins.r']),
    ('vein.medial_plantar_r', ['Medial plantar veins.r']),
    ('vein.lateral_plantar_r', ['Lateral plantar veins.r']),
    ('vein.plantar_venous_arch_r', ['Plantar venous arch.r']),
    ('vein.plantar_metatarsal_r', ['Plantar metatarsal veins.r']),
    ('vein.plantar_digital_r', ['Plantar digital veins.r']),
    ('vein.superior_gluteal_r', ['Superior gluteal veins.r#0,1,2,3,4,5,6']),      # (line 7 lies in line 0: a second trunk over its last 15 mm)
    ('vein.inferior_gluteal_r', ['Inferior gluteal veins.r']),
    # các tĩnh mạch nông
    ('vein.dorsal_venous_arch_foot_r', ['Dorsal venous arch of foot.r']),
    ('vein.dorsal_metatarsal_r', ['Dorsal metatarsal veins.r']),
    ('vein.dorsal_digital_foot_r', ['Dorsal digital veins of foot.r']),
    ('vein.intercapitular_foot_r', ['Intercapitular veins of foot.r']),
    ('vein.great_saphenous_r', ['Great saphenous vein.r']),
    ('vein.superficial_circumflex_iliac_r', ['built:superficial_circumflex_iliac_vein']),
    ('vein.external_pudendal_r', ['External pudendal veins.r']),
    ('vein.superficial_epigastric_r', ['Superficial epigastric vein.r']),
    ('vein.small_saphenous_r', ['Small saphenous vein.r']),
]

PARTS = ARTERIES + VEINS

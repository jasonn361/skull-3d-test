"""Vessel thickness that does not come from Z-Anatomy (tools/vessels/build_paths.py), for the arm.

Keys are the pieces of arm.py, or a source object whose lines several parts share. SIZES (by height), CAP and REACH as in
sizes_leg.py; ALONG: piece -> [(share of the line's length, diameter in mm or None = Z-Anatomy's own), ...] for a vessel that
does not simply run up or down.

A value is used where two independent measurement studies agree; it is about the mean of the two. Each study below was read
on the page named, not quoted from another paper. Where only one study could be read, the entry says so. A vessel that is not
listed keeps Z-Anatomy's own width: its width lies within what the studies give, or no study was found (listed at the end).

Arteries (in-vivo studies measure the inside of the vessel, dissections the outside):
  A1   axillary artery on CT angiography, 96 people (pmc.ncbi.nlm.nih.gov/articles/PMC4826704)
  A2   axillary artery on CT angiography, 208 people, least width (pubmed.ncbi.nlm.nih.gov/29130612)
  A3   its third part, ultrasound, 31 athletes (salford-repository.worktribe.com/OutputFile/1501977)
  S1   subscapular vessels, 42 shoulders, dissection (brieflands.com/articles/jai-119322)
  S2   subscapular system, 200 CT angiographies (pmc.ncbi.nlm.nih.gov/articles/PMC8926423)
  C1   circumflex humeral arteries, 140 shoulders (dergipark.org.tr/en/download/article-file/1396226)
  C2   posterior circumflex humeral and deep brachial artery, 280 people, ultrasound
       (link.springer.com/article/10.1007/s00330-016-4401-8)
  C3   posterior circumflex humeral artery, 33 people (core.ac.uk/download/191357996.pdf)
  D1   deep brachial artery, 18 arms, dissection (ncbi.nlm.nih.gov/pmc/articles/PMC10300909)
  R1   radial collateral artery, 12 arms (pmc.ncbi.nlm.nih.gov/articles/PMC5811295)
  R2   the same, range in a flap guide (microsurgeon.org/lateralarm)
  M1   middle collateral artery, 13 arms (scielo.br/j/aob/a/ZY6DMSMdvGmGC7LyGRZrSYJ)
  T1   thoraco-acromial artery and its branches, 20 sides (pmc.ncbi.nlm.nih.gov/articles/PMC3792775)
  T2   its trunk, 24 sides (dergipark.org.tr/en/download/article-file/3668634)
  I1   posterior interosseous artery, 16 forearms (pmc.ncbi.nlm.nih.gov/articles/PMC4977122)
  I2   recurrent interosseous artery, 34 arms (thieme-connect.de, s-2004-861523)
  H1   arteries of the palm, 30 hands (pmc.ncbi.nlm.nih.gov/articles/PMC8808664)
  H2   arteries of the forearm and palm, 12 limbs (dergipark.org.tr/en/download/article-file/3181356)
  H3   first dorsal metacarpal artery, 58 hands (chjcana.com/EN/Y2012/V30/I3/264)
  H4   the same, range in a flap guide (musculoskeletalkey.com, first dorsal metacarpal artery flap)
  H5   arteries of the palm and fingers, ranges (jrheum.org/content/35/8/1591)
Veins (ultrasound):
  V1   axillary vein, 150 people (link.springer.com/content/pdf/10.1007/s12630-017-1032-8.pdf)
  V2   axillary vein, 105 people (pmc.ncbi.nlm.nih.gov/articles/PMC9844010)
  V3   basilic and cephalic vein at four levels, 12 healthy people, from the areas given
       (atlantis-press.com/journals/artres/125927327)
  V4   basilic vein in the upper arm, 28 healthy people (journals.sagepub.com/doi/10.1177/11297298221124405)
  V5   cephalic vein, 41 and 93 people (pmc.ncbi.nlm.nih.gov/articles/PMC6607816 and PMC6296713)
  V6   cephalic vein at the wrist (journals.viamedica.pl, article 70962)"""

SIZES = {
    # first part 6.4 to 6.5 (A1) ~ 6.0 (A2) -> 6.2; third part 4.2 (A3), at its end it meets the brachial artery's 4.5
    'Axillary artery.r+Brachial artery.r#0<@-.1556,1.309,-.0187': [(1.409, 6.2), (1.375, 6.0), (1.309, 4.5)],
    # 2.7 at its origin, 1.9 further on (D1) ~ 2.3 (C2) -> 2.5 thinning to 1.9
    'Deep brachial artery.r': [(1.285, 2.5), (1.222, 1.9)],
    # wrist 2.9, forearm 3.7, elbow 4.4 (V3); upper arm 5.0 (V3) ~ 4.4 (V4) -> 4.7
    'Basilic vein.r': [(0.843, 2.9), (0.950, 3.7), (1.090, 4.4), (1.200, 4.7), (1.275, 4.7), (1.300, 5.2)],
    # wrist 3.6 (V3) and 1.8 (V6) -> 2.8; forearm 2.9 (V3) ~ 2.8 (V5) -> 2.9; at the elbow 4.75 (V3), Z-Anatomy's 4 mm stay;
    # upper arm 3.1 (V3) ~ 3.7 to 3.8 (V5) -> 3.4
    'Cephalic vein.r': [(0.829, 2.8), (0.930, 2.9), (1.020, 2.9), (1.095, None), (1.170, 3.4), (1.395, 3.4)],
}

ALONG = {
    # 2.85 (S1) ~ 3.3 (S2) -> 3.1
    'Subscapular artery.r': [(0, 3.1), (1, 2.8)],
    # 2.5 (S1) ~ 2.0, in men 2.2 (S2) -> 2.2 at its start, Z-Anatomy's 1.2 at its end
    'Circumflex scapular artery.r': [(0, 2.2), (0.4, 2.0), (1, None)],
    # 4.0 (C1) ~ 3.8 in men (C2) ~ 3.7 (C3) -> 3.8 at its start, Z-Anatomy's 1.2 at its end
    'Posterior circumflex humeral artery.r': [(0, 3.8), (0.3, 3.2), (1, None)],
    # it starts where the radial collateral artery (1.7) ends and leaves the radial artery as wide as Z-Anatomy has it
    'Radial collateral artery.r#0>@-.2440,1.1080,-.0245': [(0, 1.7), (1, None)],
    # the ulnar artery's deep branch 1.9 (H1); the arch itself 1.3 to 1.0 (H2) against Z-Anatomy's 2.0 -> 1.6; then the end of the
    # radial artery, in the first space between the metacarpals
    'Deep palmar arch.r': [(0, 1.9), (0.28, 1.6), (0.76, 1.6), (0.86, 2.0), (1, None)],
    # 12 right, 11 left (V1) ~ 10.7 (V2) -> 11. Not drawn that wide: between artery, nerves and chest wall this model leaves it
    # 8 to 9 mm in the armpit and 6 mm between the clavicle and the first rib. It starts as wide as the basilic vein it continues
    'Axillary vein.r': [(0, 5.2), (0.04, 6.4), (0.12, 8.4), (0.80, 8.4), (0.90, 7.6), (0.95, 6.2), (1, 5.8)],
    # 2.9 and 3.2 (S1), one study
    'Subscapular vein.r#0': [(0, 2.9), (1, 3.1)],
    'Circumflex scapular vein.r': [(0, None), (1, 2.9)],
}

CAP = {
    # trunk 2.5 (T1) ~ 2.0 (T2) -> 2.3; its pectoral branch 1.7 (T1), one study
    'Thoraco-acromial artery.r': 2.3,
    'Pectoral branches of thoraco-acromial artery.r': 1.7,
    # 1.7 (R1) ~ 1.0 to 2.0 (R2)
    'Radial collateral artery.r#0<@-.2440,1.1080,-.0245': 1.7,
    # 1.3 (M1), one study; Z-Anatomy's 2.5 to 3 mm would make it wider than the deep brachial artery it comes from
    'Middle collateral artery.r': 1.3,
    # 1.1 (I2), one study
    'Recurrent interosseous artery.r': 1.2,
    # 0.3 to 0.6 (H2), 1.1 to 1.2 (H1): the two do not agree -> between them
    'Palmar metacarpal arteries.r#0,1,2': 0.9,
    # 0.8 (H3), 1.2 to 1.5 (H4) -> 1.1; the other ones are thinner
    'Dorsal metacarpal arteries.r#4': 1.1,
    'Dorsal metacarpal arteries.r#0,2,3': 1.0,
    'Dorsal metacarpal arteries.r#1': 1.0,
    'Dorsal digital arteries of hand.r': 0.9,
    # 0.9 to 1.5 (H5): without the flare to 1.8 mm at their start
    'Proper palmar digital arteries.r': 1.4,
    # no study; without the flare to the axillary vein's width at its end: a little wider than its artery
    'Anterior circumflex humeral vein.r': 2.4,
    # no study of its own; the space beside the artery in the armpit holds 4.6
    'Brachial veins.r': 4.6,
}

REACH = {}

# The drawn vessels have their thickness in routes_arm.py: clavicular branch 1.1, deltoid branch 1.8 (T1, one study); posterior
# interosseous artery 1.5 at its start and 1.0 at the wrist (I1, one study).
# Checked and left as Z-Anatomy has them:
#   brachial artery, 4.5 falling to 4.0: 4.35 and 4.50 (the two studies under V5)
#   thoracodorsal artery, 1.8: 2.3 (S1) and 1.5 in men (S2)
#   anterior circumflex humeral artery, 2.0: 2.15 (C1), one study
#   radial artery 2.7 and ulnar artery 2.5 at the wrist: 2.0 to 3.3 and 1.9 to 2.9 in six studies, H2 and V5 among them
#   superficial palmar arch 2.0, common palmar digital arteries 1.4 to 1.8: 1.5 to 2 (H5)
#   all others: no study read

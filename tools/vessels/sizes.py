"""Vessel thickness that does not come from Z-Anatomy (tools/vessels/build_paths.py).

Keys are the pieces of leg.py, spelled as there.
SIZES: piece -> [(height y in metres on this model, diameter in mm or None = Z-Anatomy's own), ...], top to bottom or
       bottom to top, for the piece's main line; the tube gets that diameter, interpolated along the height.
CAP:   piece -> the widest the vessel is drawn (mm). Z-Anatomy flares the start of a side branch out to the width of
       its parent and thins it from there to a twig; a branch is held to its own measured size instead.
REACH: piece -> the Z-Anatomy object it leaves. Its start lay on the surface of the wider parent in Z-Anatomy; it is
       carried on to the parent's centre line, so the thinner, measured parent still holds it.

A value is used where two independent measurement studies agree; it is the mean of the two (as tools/nerves does for
the nerve trunks). Each study below was read on the page named, not quoted from another paper. Where only one study
could be read, the entry says so. A vessel that is not listed keeps Z-Anatomy's own width: either no two studies were
found for it, or its width already lies within what the studies give (listed at the end).

Arteries (in-vivo studies measure the inside of the vessel; cadaver studies the outside of the filled vessel):
  LOR  Lorbeer et al. 2018, PLoS One 13(6):e0197559: 636 men, contrast MR angiography, inner diameter, median
       (epub.ub.uni-muenchen.de/65416/1/journal.pone.0197559.pdf)
  HHB  Hodgkiss-Harlow & Bandyk, Semin Vasc Surg 26 (2014) 95-104, table 2: duplex, healthy subjects, mean
       (copy at slideshare.net/slideshow/arterial-duplex-images-and-interp/49559780)
  CAN  Candir et al. 2023, J Ist Faculty Med 86(4):360-367: 30 cadaver legs, silicone-filled, caliper
       (dergipark.org.tr/en/download/article-file/3018171)
  SZP  Szpinda 2006, Folia Morphol 65(2):126-131: arteriograms, 76 patients
       (journals.viamedica.pl/folia_morphologica/article/download/16098/12736)
  CT20 Popliteal artery branching variations: a study on multidetector CT angiography, Sci Rep 2020;10:8147:
       340 legs (pmc.ncbi.nlm.nih.gov/articles/PMC7235002)
  SIL  Silva et al. 2018, Acta Ortop Bras 26(3):179-182: 30 knees, dissection (pmc.ncbi.nlm.nih.gov/articles/PMC6053957)
  KOH  Kohlhauser et al. 2025, Bone Joint Res 14(9):795-804: 35 legs, dissection
       (pmc.ncbi.nlm.nih.gov/articles/PMC12445940)
  SHA  Shahid et al. 2015, J Knee Surg 28(5):417-424: 20 knees, dissection (abstract, ovid.com/journals/joks)
  PAR  Parvizi et al. 2016, Plast Reconstr Surg 137(6):1024e-1032e: 28 thighs, dissection
       (abstract, researchexperts.utmb.edu/en/publications/anatomy-of-the-vascularized-lateral-femoral-condyle-flap)
  MOR  Morsy, Sur, Saint-Cyr & Moran 2015, ASPS meeting abstract 28030: 12 legs
       (asps.confex.com/asps/2015am/webprogram/Paper28030.html)
  FAT  Fathi et al. 2008, Acta Cir Bras 23(5): 40 dissections (scielo.br/j/acb/a/mMcrwhqMrNrLDzWScmgmYDM)
  KIM  Kim et al. 2014, Arch Plast Surg 41(6):702-708: 64 sides, at operation (pmc.ncbi.nlm.nih.gov/articles/PMC4228213)
Veins (ultrasound, lying down):
  AJR  Sonographic assessment of lower limb vein diameters, AJR 1997;168(5):1253-7: 975 legs
       (abstract, pubmed.ncbi.nlm.nih.gov/9129422)
  YIL  Yildiz & Gunduz 2021, Arch Curr Med Res 2(2):107-114: 298 healthy adults, median
       (dergipark.org.tr/en/download/article-file/1983167)"""

SIZES = {
    # common femoral (down to where the deep femoral artery leaves): 8.1 (LOR) ~ 8.0 (HHB) -> 8.1;
    # femoral below that: 6.0 (HHB, "superficial femoral") ~ 5.9 (LOR, distal femoral) -> 6.0 from 20 mm below the
    # deep femoral artery to mid thigh; at the adductor hiatus it meets the popliteal artery
    'Femoral artery.r': [(0.895, 8.1), (0.848, 8.1), (0.828, 6.0), (0.700, 5.9), (0.563, 5.3)],
    # popliteal: 5.2 (LOR) ~ 5.0 (HHB) -> 5.1 at its lower end; CAN has 5.8 on the outside there
    'Popliteal artery.r#0<Anterior tibial artery.r': [(0.563, 5.3), (0.386, 5.1)],
    # the trunk between the origins of the anterior tibial and fibular arteries: 4.6 (CT20) ~ 4.8 (CAN) -> 4.7;
    # posterior tibial below it: 3.1 (LOR) ~ 3.5 (CAN) -> 3.3, down to where Z-Anatomy's own line is that thin
    'Popliteal artery.r#0>Anterior tibial artery.r+Posterior tibial artery.r':
        [(0.386, 4.7), (0.374, 4.7), (0.366, 3.3), (0.111, 3.3), (0.040, None)],
    # anterior tibial at its start: 3.5 (LOR) ~ 3.5 men, 3.4 women (SZP) -> 3.5; Z-Anatomy's 3 mm at the ankle
    'Anterior tibial artery.r': [(0.387, 3.5), (0.085, None)],
    # femoral vein: at the groin Z-Anatomy's 10 mm stands (10.5 AJR ~ 9 to 10 YIL); mid thigh 7.5 to 8 (YIL) ~ 6.4 to
    # 6.8 (AJR, below the groin) -> 7.2; lower thigh 5.6 to 6 (YIL) ~ 6.4 to 6.8 (AJR) -> 6.2
    'Femoral vein.r': [(0.883, None), (0.842, None), (0.720, 7.2), (0.568, 6.2)],
    # popliteal vein: Z-Anatomy's own 5 to 6 mm, without the flare to 10 mm that met its wide femoral vein
    'Anterior tibial veins.r#0>Posterior tibial veins.r+Popliteal vein.r': [(0.374, None), (0.480, 6.0), (0.568, 6.2)],
}

CAP = {
    # fibular: 3.0 (LOR) ~ 3.7 (CAN) -> 3.3
    'Fibular artery.r#0,2,3,4': 3.3,
    # descending genicular at its origin: 1.9 (SIL) ~ 1.9 (KOH) -> 2.0 with the pooled 2.07 of a 2026 review
    # (pmc.ncbi.nlm.nih.gov/articles/PMC13761717)
    'Superior medial genicular artery.r#0,1': 2.0,
    # superior medial genicular: 1.7 (SIL) ~ 1.6 (SHA) -> 1.7
    'Superior medial genicular artery.r#2': 1.7,
    # superior lateral genicular at its origin: 2.0 (PAR) ~ 1.73 (MOR) -> 1.9
    'Superior lateral genicular artery.r': 1.9,
    # inferior medial 1.5 and inferior lateral 1.4 (SHA): ONE study; no second could be read. Used all the same,
    # because Z-Anatomy's 4 mm at their start is twice what any study gives any genicular artery
    'Inferior medial genicular artery.r': 1.5,
    'Inferior lateral genicular artery.r': 1.5,
    # superficial epigastric: 1.45 at its origin (FAT) ~ 1.2 at the groin crease (KIM) -> 1.5
    'Superficial epigastric artery.r': 1.5,
}

REACH = {
    'Superior medial genicular artery.r#2': 'Popliteal artery.r',
}

# Checked and left as Z-Anatomy has them:
#   great saphenous vein, 5 mm at the top to 2 mm at the ankle: 4.5 to 5.1 falling to 2.2 to 2.8 (YIL, five levels) ~
#     4.2 at the upper thigh, 3.4 mid thigh, 2.5 in the leg (Engelhorn et al. 2017, J Vasc Bras 16(2), 204 legs,
#     scielo.br/j/jvb/a/TZZ4GCpQnr6C3pnVNyGZzQH); the VTT book gives 4 to 5 mm
#   small saphenous vein, 3.6 mm mid calf to 2.2 mm at the ankle: 2.8 to 3.0 and 2.1 to 2.3 (YIL); only YIL was read
#   dorsalis pedis artery, 2.4 to 3 mm: 2.8 (CAN); only CAN was read
#   sural arteries, 4 mm at their start: 3 mm, range 1.9 to 4.1 (Altaf 2011, West Indian Med J 60(6):622); one study
#   deep femoral artery, both circumflex femoral arteries, the perforating, gluteal, tarsal and plantar vessels and
#     the veins that run with the arteries of the leg: no two studies read

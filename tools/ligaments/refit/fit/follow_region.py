"""follow_region.py <region> <level> <group> [redo=ligament,ligament] : the shares of one group of joints on one level > REFIT_WORK/fw_<region>_<group>_<level>.pkl
redo: only these (names without "lig.") and what lies on them, the others as in the file that is there (redo=glued: those that are part of the wall they lie on); joints=<file>: other movements than content/joints.json; tag=<text>: into another file, fw_<region>_<group><text>_<level>.pkl; how=<level>: each ligament only the way (slide, on) that served best on that level; jobs=<n>: n ligaments side by side, each as soon as what it lies on is finished (the same shares, sooner)
"""

import sys, json, os, glob, pickle, time
from paths import WORK, REPO, CARTILAGES
import numpy as np, geo, follow as F

ROOT = REPO
CART = CARTILAGES
T = lambda n, *ts: [(n, t) for t in ts]
AB = "mtp_1_{}+mtp_2_abduction_{}+mtp_3_{}+mtp_4_{}+mtp_5_{}"
HB = "mcp_2_{}+mcp_3_abduction_{}+mcp_4_{}+mcp_5_{}"
SP = (
    T("spine_flexion", 0.5, 1.0)
    + T("spine_extension", 1.0)
    + T("spine_lateral_flexion_right", 1.0)
    + T("spine_lateral_flexion_left", 1.0)
    + T("spine_rotation_right", 0.5, 1.0)
    + T("spine_rotation_left", 0.5, 1.0)
)
GROUPS = {
    "lower_limb": {
        "hip": (
            ["hip"],
            T("hip_flexion", 0.35, 0.7, 1.0)
            + [x for m in ("extension", "abduction", "lateral_rotation", "medial_rotation") for x in T("hip_" + m, 0.5, 1.0)]
            + T("hip_adduction", 1.0),
        ),
        "knee": (
            ["knee"],
            T("knee_flexion", 0.15, 0.3, 0.45, 0.65, 0.85, 1.0) + T("knee_lateral_rotation", 1.0) + T("knee_medial_rotation", 1.0),
        ),
        "foot": (
            ["ankle", "foot", "toes"],
            T("ankle_plantarflexion", 0.5, 1.0)
            + T("ankle_dorsiflexion", 1.0)
            + T("subtalar_inversion", 1.0)
            + T("subtalar_eversion", 1.0)
            + T("toes_flexion+hallux_flexion", 0.5, 1.0)
            + T("toes_extension+hallux_extension", 0.5, 1.0)
            + T("ip_1_flexion", 1.0)
            + T(AB.format("abduction", "lateral", *["abduction"] * 3), 1.0)
            + T(AB.format("adduction", "medial", *["adduction"] * 3), 1.0)
            + T("toes_flexion", 1.0)
            + T("hallux_flexion", 1.0)
            + T("toes_extension", 1.0)
            + T("hallux_extension", 0.5, 1.0)
            + [x for m in ("flexion", "extension") for q in ((2, 4), (3, 5)) for x in T("+".join(f"mtp_{k}_{m}" for k in q), 1.0)],
        ),
    },
    "upper_limb": {
        "shoulder": (
            ["shoulder", "sc"],
            T("sternoclavicular_elevation", 0.0, 0.5, 1.0)
            + [x for m in ("depression", "protraction", "retraction") for x in T("sternoclavicular_" + m, 0.0, 1.0)]  # (each starts from the end of the opposite one)
            + T("sternoclavicular_posterior_rotation", 1.0)
            + T("acromioclavicular_upward_rotation", 1.0)
            + T("acromioclavicular_downward_rotation", 1.0)
            + T("glenohumeral_flexion", 0.35, 0.7, 1.0)
            + T("glenohumeral_abduction", 0.35, 0.7, 1.0)
            + T("glenohumeral_abducted", 1.0)
            + T("glenohumeral_extension", 1.0)
            + T("glenohumeral_adduction", 1.0)
            + T("glenohumeral_lateral_rotation", 0.5, 1.0)
            + T("glenohumeral_medial_rotation", 0.5, 1.0)
            + T("glenohumeral_horizontal_adduction", 0.5, 1.0)
            + T("glenohumeral_horizontal_abduction", 1.0),
        ),
        "elbow": (
            ["elbow"],
            T("elbow_flexion", 0.2, 0.4, 0.6, 0.8, 1.0)
            + T("radioulnar_pronation", 0.25, 0.5, 0.75, 1.0)
            + T("elbow_flexion+radioulnar_pronation", 0.7),
        ),
        "wrist": (
            ["wrist", "hand"],
            T("radioulnar_pronation", 0.5, 1.0)
            + [x for m in ("flexion", "extension") for x in T("radiocarpal_" + m, 0.5, 1.0)]
            + T("radiocarpal_abduction", 1.0)
            + T("radiocarpal_adduction", 1.0)
            + T("thumb_opposition", 1.0)
            + T("cmc_1_extension", 1.0)
            + T("little_finger_opposition", 1.0),
        ),
        "thumb": (  # the saddle joint of the thumb: its ligaments are named in HOME
            [],
            T("thumb_opposition", 0.5, 1.0)
            + T("cmc_1_extension", 0.5, 1.0)
            + [x for m in ("flexion", "abduction", "medial_rotation") for x in T("cmc_1_" + m, 1.0)]
            + T("cmc_1_abduction+cmc_1_extension", 1.0)
            + [x for m in ("flexion", "extension") for x in T("radiocarpal_" + m, 1.0)],
        ),
        "fingers": (
            ["fingers", "plates"],
            T("fingers_flexion+thumb_flexion", 0.35, 0.7, 1.0)
            + T("fingers_extension", 1.0)
            + T("thumb_opposition", 1.0)
            + T("little_finger_opposition", 1.0)
            + T(HB.format("abduction", "ulnar", "abduction", "abduction"), 1.0)
            + T(HB.format("adduction", "radial", "adduction", "adduction"), 1.0)
            + T("fingers_flexion", 1.0)
            + T("thumb_flexion", 1.0)
            + T("thumb_extension", 1.0)
            + [
                x
                for q in ((2, 4), (3, 5))
                for n in (("mcp_{}_flexion",), ("mcp_{}_flexion", "pip_hand_{}_flexion", "dip_hand_{}_flexion"))
                for x in T("+".join(j.format(k) for k in q for j in n), 1.0)
            ],
        ),
    },
    "vertebral_column": {"spine": (["spine"], SP)},
    "larynx": {
        "larynx": (
            ["larynx", "larynx_joints"],
            T("cricothyroid_tilt", 0.5, 1.0)
            + T("larynx_elevation", 1.0)
            + T("larynx_depression", 1.0)
            + [x for m in ("elevation", "depression", "protraction", "retraction") for x in T("hyoid_" + m, 1.0)],
        )
    },
    "thorax": {
        "ribs": (["ribs"], T("ribs_elevation", 1.0) + T("ribs_depression", 1.0) + SP),
        "sternum": (["sternum", "second_rib"], T("ribs_elevation", 1.0) + T("ribs_depression", 1.0)),
    },
    "pelvis": {
        "pelvis": (
            ["pelvis", "symphysis"],
            T("sacrococcygeal_flexion", 1.0)
            + T("sacrococcygeal_extension", 1.0)
            + T("lumbar_spine_flexion", 1.0)
            + T("lumbar_spine_extension", 1.0)
            + T("lumbar_spine_lateral_flexion_right", 1.0)
            + T("lumbar_spine_lateral_flexion_left", 1.0),
        )
    },
    "skull": {
        "jaw": (
            ["jaw"],
            T("temporomandibular_depression", 0.25, 0.5, 0.75, 1.0)
            + T("temporomandibular_protrusion", 1.0)
            + T("temporomandibular_lateral_right", 1.0)
            + T("temporomandibular_lateral_left", 1.0)
            + [x for m in ("elevation", "depression", "protraction", "retraction") for x in T("hyoid_" + m, 1.0)],
        )
    },
}
HOME = {
    "lig.interosseous_membrane_forearm": "elbow",
    "lig.oblique_cord": "elbow",
    **{f"lig.{k}": "thumb" for k in ("thumb_carpometacarpal_capsule", "anterior_oblique_thumb", "posterior_oblique_thumb", "dorsoradial_thumb", "first_intermetacarpal")},
}  # worked out with the movements that bend it, whatever joint's fit it is in; a ligament that is in no joint's fit goes with the region's first group

EVEN = (1, 6.0, 16, 0)  # held at its ends alone and even in between; only then single points give way where something still comes through
OWN = {("upper_limb", "wrist"): {"lig.dorsal_radioulnar_r": EVEN, "lig.palmar_radiocarpal_r": (1, 6.0)}}
# part of a wall, but it goes by its own ends (slide, on[, rounds, tries]: see solve in follow.py). The dorsal radioulnar ligament twisted into points when the forearm turned: the head of the ulna took
# the middle of its end on the radius along. The capsule's sharp fold tore the palmar radiocarpal one when the hand was bent to the palm.


def home(region, k, known={}):
    """the group of joints a ligament goes with. known: ligament > group, by the fits of the joints"""
    return HOME.get(F.cid(k)) or known.get(k) or next(iter(GROUPS[region]))


def bones(level, root=ROOT):
    """every bone (and laryngeal or costal cartilage) of the app, mm, and the coming joint cartilage on each"""
    B = {}
    for r in ("lower_limb", "pelvis", "upper_limb", "thorax", "vertebral_column", "larynx_cartilages", "skull"):
        for k, x in geo.region(r, level, root).items():
            B.setdefault(k, x)
    C = {}
    for p in glob.glob(CART + "/models/*_joint_cartilages/manifest.json"):
        M = geo.glb(p.replace("manifest.json", f"cartilages_{level}.glb"))
        for q in json.load(open(p))["parts"]:
            v, f = M[q["id"]]
            on = q["on"]
            o = 0
            for b, n in ([[on, len(v)]] if isinstance(on, str) else on[level]):
                t = ((f >= o) & (f < o + n)).all(1)
                C.setdefault(b, []).append((v[o : o + n], f[t] - o))
                o += n
    return B, C


def table():
    E = json.load(open(ROOT + "/tools/soft_landmarks/attach_extra.json"))
    return {k: v["attachments"] for k, v in E.items() if k.startswith("lig.") and "attachments" in v}


def models(region, level, root=ROOT):
    return geo.region(region + "_ligaments", level, root)


if __name__ == "__main__":
    region, level, group = sys.argv[1:4]
    opt = dict(a.split("=") for a in sys.argv[4:])
    t0 = time.time()
    js, poses = GROUPS[region][group]
    L = models(region, level)
    known = {x: g for g in GROUPS[region] for j in GROUPS[region][g][0] for x in pickle.load(open(f"{WORK}/{j}_{level}.pkl", "rb"))}
    lig = {k: L[k] for k in L if home(region, k, known) == group}
    B, C = bones(level)
    lo, hi = np.min([v.min(0) for v, _ in lig.values()], 0) - 12, np.max([v.max(0) for v, _ in lig.values()], 0) + 12
    near = {k: x for k, x in B.items() if (x[0].min(0) < hi).all() and (x[0].max(0) > lo).all() and not k.startswith(("tooth", "teeth"))}
    mv = F.Moves(opt.pop("joints", ROOT + "/content/joints.json"))
    redo = opt.pop("redo", "")
    tag_ = opt.pop("tag", "")
    out = f"{WORK}/fw_{region}_{group}{tag_}_{level}.pkl"
    how = opt.pop("how", "")
    opt_way = opt.pop("way", "")
    jobs = int(opt.pop("jobs", "1"))
    fl = F.Follow(
        lig,
        near,
        table(),
        mv,
        poses,
        extra=C,
        say=int(opt.pop("say", "2")),
        **{k: (int(v) if k in ("first", "rounds") else float(v)) for k, v in opt.items()},
    )
    if redo:
        d = pickle.load(open(out, "rb"))
        assert d["poses"] == fl.poses

        def cols(X):
            Y = np.zeros((len(X), len(fl.bones)))
            at = [(i, fl.bones.index(b)) for i, b in enumerate(d["bones"]) if b in fl.bones]
            Y[:, [j for _, j in at]] = X[:, [i for i, _ in at]]
            return Y

        fl.how.update(d.get("how", {}))
        fl.reglue = redo == "glued"
        fl.redo = set() if fl.reglue else {"lig." + x for x in redo.split(",")}
        fl.old = (
            {
                k: cols(x[1])
                for k, x in d["parts"].items()
                if k in fl.L and len(x[0]) == len(fl.L[k][0]) and np.abs(x[0] - fl.L[k][0]).max() < 0.01
            },
            d["rep"],
        )
    if how:  # how=<level>: each ligament the way that served best on that level (its log names it), so only that one is worked out
        import re

        res = f"{WORK}/fw_{region}_{group}{tag_}_{how}.pkl"  # (its result file names the way of each ligament; while it is still running, its log does)
        if os.path.exists(res):
            fl.way.update(pickle.load(open(res, "rb")).get("how") or {})
        for log in (
            f"{WORK}/fw_{region}_{group}{tag_}_{how}.log",
            f"{WORK}/fr_{region}_{group}{tag_}_{how}.log",
        ):  # (the whole run, then what was worked out again after it)
            for l in open(log) if os.path.exists(log) else ():
                m = re.match(r"(\S+)\s+n\s+\d+ .* slide,on \((\d), ([\d.]+)\) of", l)
                if m:
                    fl.way["lig." + m.group(1)] = (int(m.group(2)), float(m.group(3)))
    for x in [x for x in opt_way.split(",") if x]:
        n_, a_, b_ = x.split(":")
        fl.way["lig." + n_] = (int(a_), float(b_))  # way=<ligament>:<slide>:<on>,...: these the given way
        fl.own.add("lig." + n_)
    for k, x in OWN.get((region, group), {}).items():
        fl.way[k] = x
        fl.own.add(k)
    fl.run(jobs)
    pickle.dump(
        dict(bones=fl.bones, parts={k: (fl.L[k][0], fl.X[k]) for k in fl.L}, rep=fl.rep, seq=fl.seq, poses=fl.poses, how=fl.how),
        open(out, "wb"),
    )
    print(
        region,
        group,
        level,
        "ligaments",
        len(lig),
        "bones",
        len(near),
        "mm3",
        round(sum(r[0] for r in fl.rep.values()), 1),
        "time",
        round(time.time() - t0),
    )

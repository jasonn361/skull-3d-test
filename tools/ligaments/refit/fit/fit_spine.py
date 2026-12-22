"""The spine: the long ligaments on the vertebral bodies, the yellow ligaments between the laminae, the ligaments between and behind the spinous processes, the cords between the transverse processes."""

import sys
from world import *
import flava
from midline import *
from cords import *

V_ = (
    ["atlas", "axis"]
    + [f"vertebra_c{k}" for k in range(3, 8)]
    + [f"vertebra_t{k}" for k in range(1, 13)]
    + [f"vertebra_l{k}" for k in range(1, 6)]
    + ["sacrum"]
)


def low_edge(v, f, at=0.75, slope=0.35):
    """upper limit of a sheet's height: its outline lies on the bone, its middle may span hollows"""
    r, g = refine(*weld(v, f), 1.0)
    t = cKDTree(r[np.unique(border(r, g))])
    return lambda p: at + slope * t.query(p)[0]


def on_disc(S, v, f, at=0.8, slope=0.35):
    """upper limit over the discs: a long ligament is grown to the ring of each disc, so straight behind (in front of) one it lies on it; the limit rises towards the middle of the vertebral bodies"""
    n = fnormals(v, f)
    N = np.zeros_like(v)
    np.add.at(N, f.ravel(), np.repeat(n[0] * n[1][:, None], 3, 0))
    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
    t = cKDTree(v)

    def hi(p):
        d = S.near(p)[2] - p
        q = N[t.query(p)[1]]
        o = np.linalg.norm(d - (d * q).sum(1)[:, None] * q, axis=1)
        return np.where(o < 6, np.hypot(o, at + slope * o), 1e3)

    return hi


def apart(v):
    """right and left keep to their own side of the midline"""
    sg = np.sign(np.median(v[:, 0]))
    v = v.copy()
    v[:, 0] = sg * np.maximum(sg * v[:, 0], 0.3)
    return v


def fit(W, only=None):
    D = [k for k in W.mesh_ids("vertebral_column_ligaments") if "disc" in k]
    B = "bone:" + "+".join(V_ + D + ["occipital_bone"])
    W.B = B
    W.solid(B)
    DB = "bone:" + "+".join(D)
    W.say("bones and discs ready", len(D))
    go = lambda k: only is None or k in only
    if go("all"):
        a = W.outer("anterior_longitudinal", B)
        W.band(
            "anterior_longitudinal",
            B,
            on=[(B, 0.45, low_edge(*a)), (DB, 0.45, on_disc(W.solid(DB), *a, 0.9))],
            src=a,
            faces=lambda v, f: [(v, f)],
            m=0.45,
            thick=0.9,
            L=1.5,
            rho=3.0,
            lay=2.0,
            soft=1.0,
            relax=8,
            n=60,
        )
    if go("pll"):
        a = W.outer("posterior_longitudinal", B)
        W.band(
            "posterior_longitudinal",
            B,
            on=[(B, 0.45, low_edge(*a, 0.7, 0.3)), (DB, 0.45, on_disc(W.solid(DB), *a))],
            src=a,
            faces=lambda v, f: [(v, f)],
            m=0.45,
            thick=0.8,
            L=1.2,
            rho=2.4,
            lay=2.0,
            soft=0.8,
            relax=8,
            n=60,
        )
    for k in ("anterior_longitudinal", "posterior_longitudinal"):
        for q in (W.parts[k]["skins"] if k in W.parts else ()):
            q["con"] = q["con"][
                :2
            ]  # (the limit over the discs is for the accurate face alone: large triangles cannot follow a hollow disc)
    if go("flava"):
        F = flava.sheets(W, V_, log=True)
        E = cKDTree(np.vstack([x[2] for x in F]))
        F = [x[:2] for x in F]
        j = (np.vstack([v for v, f in F]), np.vstack([f + sum(len(x[0]) for x in F[:i]) for i, (v, f) in enumerate(F)]))
        W.band(
            "ligamenta_flava",
            B,
            src=j,
            faces=lambda v, f: F,
            m=0.45,
            thick=0.9,
            L=1.0,
            rho=2.0,
            lay=3.0,
            soft=1.0,
            selforder=False,
            n=50,
            sink=lambda p: E.query(p)[0] < 0.45,
            fix=apart,
        )
    if go("mid"):
        q = strip(W, ["vertebra_l4", "vertebra_l5", "sacrum"], 940.0)
        W.band("supraspinous", B, src=q, faces=lambda v, f: [q], m=0.45, thick=0.9, L=1.2, rho=2.4, lay=3.0, short=0, soft=0.0, n=50)
        M = Mid(W, V_)
        W.shape("interspinous", *M.between())
        W.say("interspinous plates", M.areas)
        W.shape("nuchal", *M.neck())
        W.say("nuchal", M.areas)
    if go("cords"):
        N = [f"lig.{a}_{s}" for a in ("superior_costotransverse", "lateral_costotransverse", "lumbocostal") for s in "rl"] + [
            f"rib_{k}_{s}" for s in "rl" for k in range(1, 13)
        ]
        near = "bone:" + "+".join(N)
        NS = Solid([W.mesh(k) for k in N])
        for s in "rl":
            C = [tube(q, 1.05) for q in between_processes(W, V_, s, NS)]
            W.shape(
                "intertransverse_" + s,
                np.vstack([v for v, f in C]),
                np.vstack([f + sum(len(x[0]) for x in C[:i]) for i, (v, f) in enumerate(C)]),
            )
            W.say("cords", s, len(C))
    if go("skull"):
        xs = np.linspace(-8, 8, 17)
        S = sections(*W.src("transverse_atlas"), xs)
        S = ndi.gaussian_filter1d(S, 1.0, axis=0, mode="nearest")
        X = np.r_[-11.5, -10.0, -9.0, xs, 9.0, 10.0, 11.5]
        e = lambda c: np.r_[
            [S[0, c] + (S[0, c] - S[3, c]) / 3 * k for k in (3.0, 2.0, 1.0)],
            S[:, c],
            [S[-1, c] + (S[-1, c] - S[-4, c]) / 3 * k for k in (1.0, 2.0, 3.0)],
        ]
        T = np.stack(
            [
                e(0),
                e(1),
                np.r_[[S[0, 2]] * 3, S[:, 2], [S[-1, 2]] * 3],
                np.r_[[S[0, 3]] * 3, S[:, 3], [S[-1, 3]] * 3],
                np.r_[[S[0, 4]] * 3, S[:, 4], [S[-1, 4]] * 3],
                np.r_[[S[0, 5]] * 3, S[:, 5], [S[-1, 5]] * 3],
            ],
            1,
        )
        W.shape("transverse_atlas", *sweep(X, T))
        W.say("transverse", S[8].round(2), S[0].round(2))
        for s, sg in (("r", -1), ("l", 1)):
            xs = np.linspace(4.2, 10.2, 9)
            S = sections(*W.src("alar_" + s), sg * xs)
            S = ndi.gaussian_filter1d(S, 1.0, axis=0, mode="nearest")
            d0, d1 = (S[0] - S[2]) / (xs[0] - xs[2]), (S[-1] - S[-3]) / (xs[-1] - xs[-3])
            X = np.r_[2.2, 3.2, xs, 11.5, 12.8, 14.0]
            T = np.vstack(
                [S[0] + d0 * np.r_[1, 1, 0, 0, 0, 0] * (q - xs[0]) for q in (2.2, 3.2)]
                + [S]
                + [S[-1] + d1 * np.r_[1, 1, 0, 0, 0, 0] * (q - xs[-1]) for q in (11.5, 12.8, 14.0)]
            )
            W.shape("alar_" + s, *sweep(sg * X, T))
            W.say("alar", s, S[0].round(2), S[-1].round(2))
        W.shape("apical_dens", *tube(np.linspace((0, 1549.6, -9.6), (0, 1562.6, -7.6), 12), np.linspace(1.3, 1.15, 12), 12))
        BB = "bone:atlas+axis+occipital_bone+vertebra_c3+lig.intervertebral_disc_c2_c3"
        deep = [("part:" + k, 0.35) for k in ("transverse_atlas", "alar_r", "alar_l", "apical_dens")]
        a = W.outer("tectorial", BB)
        W.band(
            "tectorial",
            BB,
            on=deep,
            under=["posterior_longitudinal"],
            src=a,
            faces=lambda v, f: [a],
            m=0.45,
            thick=0.8,
            L=1.0,
            rho=2.2,
            lay=2.5,
            short=0,
            soft=0.8,
            relax=14,
            n=60,
        )
        for k, sg in (("anterior_atlanto_occipital", 1), ("posterior_atlanto_occipital", -1)):
            S = W.solid(BB)
            a = outer_face(*W.src(k), S, (0, 0.3, sg))[0]
            a = longer(*a, 1.1)
            W.band(
                k,
                BB,
                src=a,
                faces=lambda v, f: [a],
                m=0.4,
                thick=0.8,
                L=0.9,
                rho=2.4,
                lay=9.0,
                short=0,
                soft=0.6,
                sink=lambda p: S.sd(p)[0] < -0.2,
                n=50,
                relax=20,
            )


n = lambda **k: k


def T_(k, *names):
    return {q: k for q in names}


C_ = ("intertransverse_r", "intertransverse_l")
M_ = ("anterior_atlanto_occipital", "posterior_atlanto_occipital")
TARGETS = {
    "full": n(
        anterior_longitudinal=4600,
        posterior_longitudinal=3050,
        ligamenta_flava=4300,
        interspinous=1500,
        supraspinous=900,
        nuchal=700,
        tectorial=620,
        transverse_atlas=300,
        apical_dens=120,
        alar_r=200,
        alar_l=200,
    )
    | T_(1000, *C_)
    | n(anterior_atlanto_occipital=300, posterior_atlanto_occipital=520),
    "medium": n(
        anterior_longitudinal=2150,
        posterior_longitudinal=1430,
        ligamenta_flava=2600,
        interspinous=900,
        supraspinous=560,
        nuchal=420,
        tectorial=340,
        transverse_atlas=150,
        apical_dens=70,
        alar_r=110,
        alar_l=110,
    )
    | T_(560, *C_)
    | n(anterior_atlanto_occipital=170, posterior_atlanto_occipital=290),
    "low": n(
        anterior_longitudinal=1150,
        posterior_longitudinal=780,
        ligamenta_flava=1300,
        interspinous=500,
        supraspinous=240,
        nuchal=160,
        tectorial=150,
        transverse_atlas=70,
        apical_dens=30,
        alar_r=56,
        alar_l=56,
    )
    | T_(276, *C_)
    | n(anterior_atlanto_occipital=80, posterior_atlanto_occipital=120),
}
if __name__ == "__main__":
    W = World("vertebral_column", members=["vertebral_column", "skull", "vertebral_column_ligaments", "thorax", "thorax_ligaments"])
    fit(W, sys.argv[1].split(",") if len(sys.argv) > 1 else None)
    W.save(f"{WORK}/spine.world")
    W.dump(f"{WORK}/spine_fit.pkl")

"""Toe joints: capsules on bone and cartilage, collateral and plantar ligaments on the capsules, the transverse ligament between the balls of the toes."""

from world import *

P1 = [f"proximal_phalanx_{i}_r" for i in range(1, 6)]
P2 = [f"middle_phalanx_{i}_r" for i in range(2, 6)]
P3 = [f"distal_phalanx_{i}_r" for i in range(1, 6)]
MT = [f"metatarsal_{i}_r" for i in range(1, 6)]
SE = ["sesamoids_foot_r"]
B = "bone:" + "+".join(MT + P1 + P2 + P3 + SE)
R = "room:" + "+".join(MT + P1 + P2 + P3 + SE) + "|cart.metatarsophalangeal_r+cart.interphalangeal_foot_r"
CAPS = ["mtp_capsules_r", "ip_capsules_foot_r"]


def fit(W):
    # the two sesamoid bones under the big toe's joint sit in the capsule's floor and in the plantar ligament: both open round them
    S = W.solid("bone:sesamoids_foot_r")
    out = lambda v: S.sd(v)[0]

    def round_(i, v, f):
        d = out(v)
        if d.min() > 0.2:
            return v, f
        v, f = refine(v, f, 0.45)
        v, f = isocut(v, f, heat(v, f, np.clip(out(v), -0.6, 0.8), 0.35) + 0.15)
        lb = eng.bodies(len(v), f)[f[:, 0]]
        return compact(v, f[lb == np.bincount(lb, fnormals(v, f)[1]).argmax()])

    for k in CAPS:
        W.skin(
            k,
            B,
            on=[(R, 0.4)],
            src=W.outer(k, B),
            L=1.1,
            m=0.35,
            n=70,
            relax=34,
            rl=0.6,
            fill=8,
            opening=(lambda v: np.clip(out(v), -2.0, 3.0) + 0.4) if k[0] == "m" else None,
        )
    g = lambda k, un, **kw: W.band(k, B, on=[(R, 0.45)], under=un, m=0.45, **{"fill": 6, **kw})
    g("mtp_collateral_r", CAPS[:1])
    g("ip_collateral_foot_r", CAPS[1:])
    g(
        "mtp_plantar_r",
        CAPS[:1] + ["mtp_collateral_r"],
        faces=lambda v, f: [round_(i, *outer_face(*q, W.solid(B))[0]) for i, q in enumerate(bodies_of(v, f))],
    )
    g("ip_plantar_foot_r", CAPS[1:] + ["ip_collateral_foot_r"])
    g("deep_transverse_metatarsal_r", CAPS[:1] + ["mtp_collateral_r", "mtp_plantar_r"])


TARGETS = {
    "full": dict(
        mtp_capsules_r=1500,
        ip_capsules_foot_r=1500,
        mtp_collateral_r=760,
        ip_collateral_foot_r=1100,
        mtp_plantar_r=420,
        ip_plantar_foot_r=640,
        deep_transverse_metatarsal_r=130,
    )
}
TARGETS["medium"] = {k: int(0.6 * n) for k, n in TARGETS["full"].items()}
TARGETS["low"] = {k: int(0.31 * n) for k, n in TARGETS["full"].items()}
if __name__ == "__main__":
    W = World("lower_limb", room=["lower_limb"])
    fit(W)
    W.save(f"{WORK}/toes.world")
    W.dump(f"{WORK}/toes_fit.pkl")

"""Finger joints: capsules on bone and cartilage, collateral and palmar ligaments on the capsules, the transverse ligament between the knuckles."""

from world import *

P1 = [f"proximal_phalanx_hand_{i}_r" for i in range(1, 6)]
P2 = [f"middle_phalanx_hand_{i}_r" for i in range(2, 6)]
P3 = [f"distal_phalanx_hand_{i}_r" for i in range(1, 6)]
MC = [f"metacarpal_{i}_r" for i in range(1, 6)]
B = "bone:" + "+".join(MC + P1 + P2 + P3)
R = "room:" + "+".join(MC + P1 + P2 + P3) + "|cart.metacarpophalangeal_r+cart.interphalangeal_hand_r"
CAPS = ["metacarpophalangeal_capsules_r", "proximal_interphalangeal_capsules_r", "distal_interphalangeal_capsules_r"]


def fit(W):
    for k in CAPS:
        W.skin(k, B, on=[(R, 0.4)], src=W.outer(k, B), L=1.1, m=0.35, n=70, relax=34, rl=0.6)
    g = lambda k, un, **kw: W.band(k, B, on=[(R, 0.45)], under=un, m=0.45, **kw)
    g("collateral_metacarpophalangeal_r", CAPS[:1])
    g("collateral_interphalangeal_hand_r", CAPS[1:])
    g("palmar_interphalangeal_r", CAPS[1:] + ["collateral_interphalangeal_hand_r"])
    g("deep_transverse_metacarpal_r", CAPS[:1] + ["collateral_metacarpophalangeal_r"])


TARGETS = {
    "full": dict(
        metacarpophalangeal_capsules_r=1500,
        proximal_interphalangeal_capsules_r=1000,
        distal_interphalangeal_capsules_r=1100,
        collateral_metacarpophalangeal_r=900,
        collateral_interphalangeal_hand_r=1300,
        palmar_interphalangeal_r=700,
        deep_transverse_metacarpal_r=110,
    ),
    "medium": dict(
        metacarpophalangeal_capsules_r=900,
        proximal_interphalangeal_capsules_r=600,
        distal_interphalangeal_capsules_r=640,
        collateral_metacarpophalangeal_r=560,
        collateral_interphalangeal_hand_r=800,
        palmar_interphalangeal_r=430,
        deep_transverse_metacarpal_r=72,
    ),
    "low": dict(
        metacarpophalangeal_capsules_r=420,
        proximal_interphalangeal_capsules_r=300,
        distal_interphalangeal_capsules_r=330,
        collateral_metacarpophalangeal_r=280,
        collateral_interphalangeal_hand_r=420,
        palmar_interphalangeal_r=230,
        deep_transverse_metacarpal_r=48,
    ),
}
if __name__ == "__main__":
    W = World("upper_limb", room=["upper_limb"])
    fit(W)
    W.save(f"{WORK}/fingers.world")
    W.dump(f"{WORK}/fingers_fit.pkl")

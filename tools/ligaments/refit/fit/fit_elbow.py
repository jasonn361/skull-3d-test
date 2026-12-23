"""Elbow: the capsule lies on bone and cartilage, the ring of the radius on the capsule's lower edge, the collateral ligaments on both."""

from world import *

B = "bone:humerus_r+ulna_r+radius_r"
R = "room:humerus_r+ulna_r+radius_r|cart.distal_humerus_r+cart.proximal_ulna_r+cart.head_of_radius_r"
CAP = "elbow_capsule_r"


def fit(W):
    g = raw("upper_limb")
    o, _ = outer_face(*g(CAP), W.solid(B))
    W.say("capsule outer face", len(o[1]), "of", len(g(CAP)[1]))
    v, f = o
    v = v.copy()
    b = np.unique(border(v, f))
    d = Solid([g("annular_radius_r")]).near(v[b])[0]
    q = b[d < 2.5]
    v[q, 1] -= 2.6 * ss((2.5 - d[d < 2.5]) / 1.2)  # its lower edge ends under the ring of the radius, not just above it
    W.skin(CAP, B, on=[(R, 0.45)], src=(v, f), L=1.6, m=0.4, n=50)
    W.band("annular_radius_r", B, on=[(R, 0.5)], under=[CAP], fill=16, n=50)
    # its front corner ran on past the ulna and across the ring of the radius in a spike: it ends on the coronoid process
    W.band("ulnar_collateral_elbow_r", B, on=[(R, 0.5)], under=[CAP], edit=lambda i, v, f: cut(v, f, (-221.5, 0, 0), (1, 0, 0)))
    W.band("radial_collateral_elbow_r", B, on=[(R, 0.5)], under=[CAP, "annular_radius_r"], lay=1.4)
    W.band("quadrate_r", B, on=[(R, 0.5)])


TARGETS = {
    "full": dict(elbow_capsule_r=1700, annular_radius_r=380, ulnar_collateral_elbow_r=420, radial_collateral_elbow_r=240, quadrate_r=60),
    "medium": dict(elbow_capsule_r=1000, annular_radius_r=230, ulnar_collateral_elbow_r=260, radial_collateral_elbow_r=150, quadrate_r=40),
    "low": dict(elbow_capsule_r=420, annular_radius_r=120, ulnar_collateral_elbow_r=130, radial_collateral_elbow_r=76, quadrate_r=20),
}
if __name__ == "__main__":
    W = World("upper_limb", room=["upper_limb"])
    fit(W)
    W.save(f"{WORK}/elbow.world")
    W.dump(f"{WORK}/elbow_fit.pkl")

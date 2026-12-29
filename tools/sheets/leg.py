"""The retinacula and aponeuroses of the leg and foot, laid over the app's own bones, tendons, ligaments, nerves and vessels (right side).
The sources of every course are in sheet_parts.py (`lines`).

mạc giữ gân duỗi trên / superior extensor retinaculum (VTT p. 124, 132)
    from the front border of the fibula to the front border of the tibia, over tibialis anterior, extensor hallucis longus,
    extensor digitorum longus, fibularis tertius, the anterior tibial vessels and the deep fibular nerve. Thick from about
    3 cm above the tip of the lateral malleolus, thickest at 5 cm, gone at 9 cm (Abu-Hijleh and Harris).
mạc giữ gân duỗi dưới / inferior extensor retinaculum (VTT p. 132-133)
    a Y: the stem from the upper surface of the calcaneus over extensor digitorum longus and fibularis tertius, the upper
    limb to the medial malleolus, the lower limb round the inner border of the foot towards the plantar aponeurosis.
mạc giữ các cơ mác trên / superior fibular retinaculum (VTT p. 126)
    from the ridge behind the lateral malleolus down and back to the outer wall of the calcaneus, over both fibular tendons.
mạc giữ các cơ mác dưới / inferior fibular retinaculum (VTT p. 126)
    in front one with the root of the inferior extensor retinaculum, over both fibular tendons, behind on the outer wall of
    the calcaneus. The fibres that part the two tendons at the fibular trochlea are told on the card and not drawn.
mạc giữ gân gấp / flexor retinaculum of the foot (VTT p. 128-129)
    from the medial malleolus down and back to the inner side of the calcaneus: the roof of the tarsal tunnel over tibialis
    posterior, flexor digitorum longus, the posterior tibial vessels, the tibial nerve and flexor hallucis longus.
cân gan chân / plantar aponeurosis (VTT p. 129)
    from the medial process of the calcaneal tuberosity forward under flexor digitorum brevis; from the middle of the
    metatarsals on five bands, one to each toe, forked round its flexor tendons.
"""
import numpy as np
import quadriceps
import trimesh
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter
from wrap import MM, Under, above, branch, ends, grid_normals, laid, lift, line, mesh, onto, ramp, ribbon, section, strap, unit

m = lambda *names: ['muscle.%s_r' % n for n in names]   # noqa: E731
far = lambda g, d: g[np.argmax(g @ np.asarray(d, float))]   # noqa: E731    the point of a cut that lies farthest in a direction


def there(P, *names):
    """the vessels among these that the model has"""
    return [n + '_r' for n in names if n + '_r' in P]


def ankle_front(P):
    under = ['tibia_r', 'fibula_r', 'lig.anterior_tibiofibular_r'] + m('tibialis_anterior', 'extensor_hallucis_longus', 'extensor_digitorum_longus', 'fibularis_tertius') + ['nerve.deep_fibular_r'] + there(P, 'artery.anterior_tibial', 'vein.anterior_tibial', 'artery.anterior_medial_malleolar', 'artery.anterior_lateral_malleolar')
    U = Under(P, under, (-.115, .09, -.05), (-.055, .135, .0)); rows, cols = 52, 90; y = np.linspace(.1265, .0980, 8)
    A = onto(P, ['fibula_r'], np.c_[np.full(len(y), -.13), y, np.interp(y, [.098, .104, .1265], [-.0434, -.0420, -.0426])], [1, 0, 0])      # behind the anterior tibiofibular ligament
    xb = np.interp(y, [.098, .105, .118, .1265], [-.0655, -.0672, -.0700, -.0712]); B = onto(P, ['tibia_r'], np.c_[xb, y, np.full(len(y), .03)], [0, 0, -1])
    A, B = line(A, rows, 6), line(B, rows, 6); c0 = np.array([-.080, .105, -.045])
    S, _ = strap(U, A, B, [-.25, 0, 1], .4 * MM, cols, (['fibula_r'], ['tibia_r']), floor=(-3 * MM, -.5 * MM), reach=1 * MM)
    free, e = ends(S, over=4 * MM); S, _ = lift(S, c0, U, .3 * MM, free=free)
    return [dict(S=S, T=.8 * MM * ramp(rows, .3, .3)[:, None] * np.interp(e, [0, 2.5 * MM], [.45, 1]), c0=c0, under=under, size=dict(full=(38, 44), medium=(13, 22), low=(6, 12)), seed=11, over=4 * MM)]


# the Y of the inferior extensor retinaculum, a line across each place: where its stem starts, where the limbs part, where each limb ends
STEM, PARTING, UPPER, LOWER = ([-.13, .0484, -.0380], [-.13, .0440, -.0285]), ([-.0885, .0905, -.0080], [-.0870, .0815, .0025]), ([-.0545, .0930, .02], [-.0525, .0825, .02]), ([-.02, .0560, -.0020], [-.02, .0465, .0080])


def ankle_front_low(P):
    """a Y lying on its side: stem and upper limb are one sheet, stem and lower limb the other"""
    tendons = m('tibialis_anterior', 'extensor_hallucis_longus', 'extensor_digitorum_longus', 'fibularis_tertius'); vessels = there(P, 'artery.dorsalis_pedis', 'artery.anterior_tibial', 'vein.anterior_tibial', 'artery.lateral_tarsal', 'artery.medial_tarsal', 'artery.anterior_medial_malleolar')
    on = ['tibia_r', 'talus_r', 'navicular_r', 'medial_cuneiform_r', 'lig.deltoid_r', 'lig.talonavicular_r', 'nerve.deep_fibular_r'] + tendons + m('tibialis_posterior', 'extensor_digitorum_brevis', 'extensor_hallucis_brevis') + vessels      # what the strings pass over: the stem also covers where the short extensors arise
    under = on + ['calcaneus_r', 'cuboid_r', 'lig.dorsal_cuneonavicular_r', 'lig.bifurcate_r']
    lo, hi = (-.115, .035, -.045), (-.045, .11, .03); U, V = Under(P, under, lo, hi), Under(P, on, lo, hi); rows, cols = 40, 110; w = np.linspace(0, 1, 6)[:, None]; c0 = np.array([-.078, .055, -.030]); mix = lambda p, q: np.asarray(p) * (1 - w) + np.asarray(q) * w   # noqa: E731
    A = onto(P, ['calcaneus_r'], mix(*STEM), [1, 0, 0]); n = unit([-.1, .72, .69])
    M = above(Under(P, tendons, (-.105, .07, -.03), (-.07, .11, .02)), mix(*PARTING), n) + n * .4 * MM
    B1 = onto(P, ['tibia_r'], mix(*UPPER), [0, 0, -1]); B2 = onto(P, ['navicular_r', 'medial_cuneiform_r'], mix(*LOWER), [-1, 0, 0]); A, M, B1, B2 = (line(x, rows, 5) for x in (A, M, B1, B2))
    limb = lambda B, o, bone: strap(V, A, B, [unit([-1, .1, .25]), unit(o)], .4 * MM, cols, (U.normal(A, ['calcaneus_r'])[0], bone), via=[M], floor=(-3 * MM, -3 * MM), reach=1 * MM, along=2.5)[0]   # noqa: E731
    size = dict(full=(24, 56), medium=(9, 28), low=(5, 15)); S = limb(B1, [.15, .45, .88], ['tibia_r']); free, e = ends(S, over=4 * MM); S, _ = lift(S, c0, U, .3 * MM, free=free)
    upper = dict(S=S, T=.8 * MM * ramp(rows, .3, .3)[:, None] * np.interp(e, [0, 2.5 * MM], [.45, 1]), c0=c0, under=under, size=size, seed=12, over=4 * MM)
    S = limb(B2, [.55, .55, .6], ['navicular_r', 'medial_cuneiform_r']); free, e = ends(S, over=4 * MM); S, _ = lift(S, c0, U, .3 * MM, free=free); S, t = branch(S, M, grid_normals(S, c0)); free, e = ends(S, over=4 * MM); free[:, :cols // 2] = t[None, :cols // 2]
    lower = dict(S=S, T=.8 * MM * ramp(rows, .3, .3)[:, None] * np.interp(e, [0, 2.5 * MM], [.45, 1]) * (.45 + .55 * t)[None], c0=c0, under=under, size=dict(full=(24, 42), medium=(9, 20), low=(5, 11)), seed=13, free=free)
    return [upper, lower]


def outer_high(P):
    """from the ridge behind the lateral malleolus down and back to the outer wall of the calcaneus, over both fibular tendons"""
    fib = m('fibularis_longus', 'fibularis_brevis'); under = ['fibula_r', 'calcaneus_r', 'lig.calcaneofibular_r', 'lig.posterior_talofibular_r', 'lig.lateral_talocalcaneal_r'] + fib + there(P, 'artery.fibular', 'vein.fibular')
    U = Under(P, under, (-.115, .035, -.08), (-.08, .085, -.045)); rows, cols = 44, 70; c0 = np.array([-.075, .060, -.045]); w = np.linspace(0, 1, 6)[:, None]; mix = lambda p, q: np.asarray(p) * (1 - w) + np.asarray(q) * w   # noqa: E731
    A = onto(P, ['fibula_r'], mix([-.13, .0775, -.0565], [-.13, .0600, -.0560]), [1, 0, 0]); B = onto(P, ['calcaneus_r'], mix([-.13, .0485, -.0770], [-.13, .0375, -.0710]), [1, 0, 0]); A, B = line(A, rows, 5), line(B, rows, 5)
    S, _ = strap(U, A, B, [-1, 0, -.6], .4 * MM, cols, (['fibula_r'], ['calcaneus_r']), floor=(-3 * MM, -3 * MM), reach=1 * MM)
    free, e = ends(S, over=4 * MM); S, _ = lift(S, c0, U, .3 * MM, soft=(8, 8), free=free)      # (over the edge of the posterior talofibular ligament without a dent)
    return [dict(S=S, T=.7 * MM * ramp(rows, .3, .3)[:, None] * np.interp(e, [0, 2.5 * MM], [.45, 1]), c0=c0, under=under, size=dict(full=(26, 28), medium=(10, 14), low=(5, 8)), seed=14, over=4 * MM)]


def outer_low(P):
    """from the root of the lower strap of the ankle's front down and back over both tendons to the outer wall of the calcaneus"""
    fib = m('fibularis_longus', 'fibularis_brevis'); under = ['calcaneus_r'] + fib; U = Under(P, under, (-.115, .02, -.065), (-.085, .06, -.02)); rows, cols = 36, 60; c0 = np.array([-.075, .040, -.040]); w = np.linspace(0, 1, 6)[:, None]; mix = lambda p, q: np.asarray(p) * (1 - w) + np.asarray(q) * w   # noqa: E731
    A = onto(P, ['calcaneus_r'], mix(*STEM), [1, 0, 0]); B = onto(P, ['calcaneus_r'], mix([-.13, .0345, -.0530], [-.13, .0290, -.0405]), [1, 0, 0]); A, B = line(A, rows, 5), line(B, rows, 5)
    S, _ = strap(U, A, B, [-1, 0, 0], .4 * MM, cols, (['calcaneus_r'], ['calcaneus_r']), floor=(-3 * MM, -3 * MM), reach=1 * MM)
    free, e = ends(S, over=4 * MM); S, _ = lift(S, c0, U, .3 * MM, free=free)
    return [dict(S=S, T=.6 * MM * ramp(rows, .3, .3)[:, None] * np.interp(e, [0, 2.5 * MM], [.45, 1]), c0=c0, under=under, size=dict(full=(22, 26), medium=(9, 13), low=(5, 8)), seed=15, over=4 * MM)]


def inner(P):
    """from the back border and tip of the medial malleolus down and back to the inner side of the calcaneal tuberosity, over tibialis posterior, flexor digitorum longus, vessels, tibial nerve and flexor hallucis longus"""
    under = ['tibia_r', 'calcaneus_r', 'talus_r', 'lig.deltoid_r', 'lig.medial_talocalcaneal_r'] + m('tibialis_posterior', 'flexor_digitorum_longus', 'flexor_hallucis_longus') + [n for n in ('nerve.tibial_r', 'nerve.medial_plantar_r', 'nerve.lateral_plantar_r') if n in P] + there(P, 'artery.posterior_tibial', 'vein.posterior_tibial', 'artery.medial_plantar', 'artery.lateral_plantar')
    U = Under(P, under, (-.08, .02, -.09), (-.04, .105, -.025)); rows, cols = 56, 90; c0 = np.array([-.080, .060, -.050]); w = np.linspace(0, 1, 6)[:, None]; mix = lambda p, q: np.asarray(p) * (1 - w) + np.asarray(q) * w   # noqa: E731
    A = onto(P, ['tibia_r'], mix([-.02, .0960, -.0482], [-.02, .0770, -.0318]), [-1, 0, 0]); B = onto(P, ['calcaneus_r'], mix([-.02, .0385, -.0790], [-.02, .0205, -.0635]), [-1, 0, 0]); A, B = line(A, rows, 6), line(B, rows, 6)
    S, _ = strap(U, A, B, [1, 0, -.15], .4 * MM, cols, (['tibia_r'], ['calcaneus_r']), floor=(-3 * MM, -3 * MM), reach=1 * MM)
    free, e = ends(S, over=4 * MM); S, _ = lift(S, c0, U, .3 * MM, free=free)
    return [dict(S=S, T=.55 * MM * ramp(rows, .3, .35)[:, None] * np.interp(e, [0, 2.5 * MM], [.5, 1]), c0=c0, under=under, size=dict(full=(36, 40), medium=(13, 20), low=(6, 11)), seed=16, over=4 * MM)]


# the five bands of the sole, big toe first: their middles (x) at these stations (z), and half their width once they have parted
Z = np.array([-.0690, -.0400, .0, .0200, .0320, .0450, .0600])
MIDDLE = np.array([[-.0684, -.0735, -.0804, -.0820, -.0808, -.0770, -.0727], [-.0719, -.0777, -.0862, -.0884, -.0884, -.0886, -.0899], [-.0754, -.0819, -.0918, -.0942, -.0949, -.0977, -.1021],
                   [-.0789, -.0861, -.0974, -.1000, -.1014, -.1074, -.1146], [-.0824, -.0903, -.1032, -.1064, -.1094, -.1182, -.1295]])
HALF = np.array([3.5, 3.3, 3.1, 2.7, 2.6]) * MM
PART = .0300            # where the bands part


def ray(P, k):
    """the band to toe k + 1: its middle (x at a height z), the place where it forks round the flexor tendons, its end"""
    tendon = m('flexor_hallucis_longus') if k == 0 else m('flexor_digitorum_brevis', 'flexor_digitorum_longus'); foot = P['proximal_phalanx_%d_r' % (k + 1)][0]; head = P['metatarsal_%d_r' % (k + 1)][0]; end = foot[:, 2].min() + 7 * MM; fork = head[:, 2].max() - 9 * MM

    def middle(z):                                          # of the flexor tendons under the head and at the base of the toe
        g = np.concatenate([trimesh.intersections.mesh_plane(mesh(P[n]), [0, 0, 1], [0, 0, z]).reshape(-1, 3) for n in tendon]); w = (foot[foot[:, 2] < foot[:, 2].min() + 9 * MM][:, 0]); g = g[(g[:, 0] > w.min() - 1 * MM) & (g[:, 0] < w.max() + 1 * MM)]; return (g[:, 0].min() + g[:, 0].max()) / 2
    z0 = [z for z in Z if z < fork - 5 * MM]; return PchipInterpolator(np.r_[z0, fork, end], np.r_[MIDDLE[k][:len(z0)], middle(fork), middle(end)]), fork, end


def sole(P):
    """from the medial process of the calcaneal tuberosity forward under flexor digitorum brevis; from the middle of the
    metatarsals on five bands, each forked round the flexor tendons at the base of its toe"""
    under = m('flexor_digitorum_brevis', 'flexor_digitorum_longus', 'flexor_hallucis_longus', 'flexor_hallucis_brevis', 'lumbricals', 'adductor_hallucis', 'flexor_digiti_minimi_brevis', 'abductor_digiti_minimi', 'abductor_hallucis')
    under += ['calcaneus_r'] + ['metatarsal_%d_r' % i for i in range(1, 6)] + ['proximal_phalanx_%d_r' % i for i in range(1, 6)] + ['lig.mtp_plantar_r', 'lig.deep_transverse_metatarsal_r', 'nerve.medial_plantar_r', 'nerve.lateral_plantar_r'] + there(P, 'vein.plantar_metatarsal', 'vein.plantar_venous_arch', 'artery.plantar_metatarsal', 'artery.medial_plantar', 'artery.lateral_plantar')
    U = Under(P, under, (-.145, .0, -.08), (-.055, .035, .1)); per, cols = 8, 120; down = np.array([0, -1., 0]); c0 = np.array([-.095, .10, .01]); S, T, F = [], [], []
    for k in range(5):
        x, fork, end = ray(P, k); step = PchipInterpolator(Z, np.abs(np.gradient(MIDDLE, axis=0)[k]))
        both = int(cols * .62); start = Z[0] - 2.5 * MM * (1 - ((k - 2) / 2.6) ** 2); z = np.r_[np.linspace(start, PART, both), np.linspace(PART, end, cols - both + 1)[1:]]      # the same heights for all bands as long as they are one sheet
        h = np.clip((z - PART) / (13 * MM), 0, 1); h = h * h * (3 - 2 * h); half = step(np.clip(z, Z[0], Z[-1])) / 2 * (1 - h) + HALF[k] * h; t = np.clip((z - fork) / (end - fork), 0, 1); t = t * t * (3 - 2 * t)
        u = 1 - (np.arange(per) + .5) / per * 2; G = np.zeros((per, cols, 3))
        for j in range(per):                                # the slips part round the tendon
            o = u[j] * half; o = o + np.sign(u[j]) * t * 2.1 * MM; G[j] = np.stack([x(z) + o, np.zeros(cols), z], 1)
        S.append(G); F.append(t); T.append(np.interp(z, [-.069, -.050, .0, .040, .075], [2.0 * MM, 2.0 * MM, 1.25 * MM, .85 * MM, .6 * MM])[None] * ramp(per, .3, .75)[:, None] * (1 - .35 * t)[None] * np.interp(z, [start, start + 7 * MM, end - 5 * MM, end], [.3, 1, 1, .5])[None])
    S = np.concatenate(S); T = np.concatenate(T); z = S[..., 2]; r = np.interp(z, [-.06, .02, .045, .06], [5 * MM, 5 * MM, 3 * MM, 1.8 * MM]); S = laid(U, S, down, .35 * MM, r, 0)
    for k in range(5):                                      # smooth along the fibres, and across them within a band
        q = slice(k * per, (k + 1) * per); S[q, :, 1] = gaussian_filter(S[q, :, 1], (1.5, 3.5), mode='nearest')
    body = gaussian_filter(S[..., 1], (4, 3), mode='nearest'); w = np.clip((z - .015) / .02, 0, 1); S[..., 1] = body * (1 - w) + S[..., 1] * w
    S[:, 0] = onto(P, ['calcaneus_r'], np.c_[S[:, 0, 0], np.full(len(S), -.02), S[:, 0, 2]], [0, 1, 0]) + [0, .5 * MM, 0]; free = np.clip((z - z[:, :1] - 1.2 * MM) / (5 * MM), 0, 1)
    col = lambda z, x: float((z > x).argmax() / (cols - 1)); slits = [col(S[k * per, :, 2], PART + 1.5 * MM + d) for k, d in enumerate((0, 2 * MM, 1 * MM, 0))]; fork = [(f > .22).argmax() / (cols - 1) for f in F]      # noqa: E731
    way = [(lambda i: S[k * per + per // 2, i] + down * .1 * MM)(np.abs(S[k * per, :, 2] - z).argmin()) for k, z in enumerate((.0560, .0590, .0570, .0515, .0445))]; way = [way[0] + [1.5 * MM, .5 * MM, -.3 * MM]] + way + [way[-1] + [-1.2 * MM, .5 * MM, -.8 * MM]]      # its ends lie behind the outer bands
    return [dict(S=S, T=T, c0=c0, under=under, bands=5, slits=slits, forks=fork, size=dict(full=(6, 58), medium=(4, 30), low=(2, 16)), seed=31, relief=.22, pitch=2.4 * MM, free=free),
            dict(ribbon(way, 5.5 * MM, .4 * MM, down), c0=c0, under=under, size=dict(full=(8, 36), medium=(4, 18), low=(3, 11)), seed=32)]      # the transverse bundles that join the bands


SHAPES = {quadriceps.TENDON: quadriceps.layers, 'muscle.plantar_aponeurosis_r': sole, 'muscle.flexor_retinaculum_foot_r': inner, 'muscle.superior_fibular_retinaculum_r': outer_high, 'muscle.inferior_fibular_retinaculum_r': outer_low, 'muscle.inferior_extensor_retinaculum_r': ankle_front_low, 'muscle.superior_extensor_retinaculum_r': ankle_front}

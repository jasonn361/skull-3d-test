"""The retinacula and aponeuroses of the arm, laid over the app's own bones, tendons and ligaments (right side).

mạc giữ gân các cơ duỗi / extensor retinaculum of the wrist (VTT p. 95)
    from the front edge of the radius obliquely over the back of the wrist, over the tendons of all extensors, round the
    ulnar side to the triquetrum and pisiform, not to the ulna (Elsevier Complete Anatomy, Wikipedia, Radiopaedia).
    Width: radial side from 23.9 mm above to 5.8 mm below the tip of the radial styloid, ulnar side from 2.4 mm above to
    17.9 mm below the tip of the ulnar styloid (measured, PubMed 35643478).
mạc giữ gân gấp / flexor retinaculum of the wrist (VTT p. 92-93)
    roof of the carpal tunnel: medially pisiform and hook of the hamate, laterally tubercles of scaphoid and trapezium;
    it splits round the tendon of the flexor carpi radialis (TeachMeAnatomy "The Carpal Tunnel", Wikipedia "Flexor
    retinaculum of the hand"). The ulnar nerve runs in front of it. The BodyParts3D model FMA40120 (same body) shows the
    split and how far it bows out to the muscles of the thumb; its inner end lay in front of the nerve, so the strap is
    built here on the bones.
trẽ cân của cơ nhị đầu cánh tay / bicipital aponeurosis (VTT p. 86: goes down and inwards and joins the fascia of the forearm)
    from the inner side of the biceps tendon (mostly from the short head) over the brachial artery, its veins, the median nerve and the muscles that come
    from the medial epicondyle; 45 to 62 mm long, 5 to 25 mm wide, usually rectangular (dissections, PMC5771790).
cân gan tay / palmar aponeurosis (VTT p. 92: the sheet of the palmaris longus crosses in front of the flexor retinaculum and
    parts into four bands to the bases of the four fingers; near the heads of the metacarpals transverse bundles join
    them, near the webs lie separate transverse bands, the superficial transverse metacarpal ligament)
    the model has the sheet as the lower end of its palmaris longus: it is cut off there as a part of its own; the ends
    of the four bands, the transverse bundles and the ligament at the webs are added.

COURSE: abductor pollicis longus and extensor pollicis brevis cross the two radial extensors of the wrist about 4 cm above
the dorsal tubercle of the radius (Radiopaedia "Proximal intersection syndrome"; StatPearls NBK430899: 4 to 6 cm) and then run
side by side on the outer side of the styloid process, in the first compartment of the extensor retinaculum. The source
model has them cross at the tubercle, under the strap; their tendons are moved to that place before the strap is laid.
"""
import numpy as np
import trimesh
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates, minimum_filter
from wrap import MM, Under, above, cast, ends, grid_normals, lift, line, mesh, onto, ramp, resample, ribbon, round_end, section, smooth_rows, strap, tight, unit

m = lambda *names: ['muscle.%s_r' % n for n in names]   # noqa: E731
CARPALS = ['scaphoid_r', 'lunate_r', 'triquetrum_r', 'pisiform_r', 'capitate_r', 'hamate_r', 'trapezium_r', 'trapezoid_r']


def vessels(P, *names):
    """those of these vessels that the model has"""
    return [n + '_r' for n in names if n + '_r' in P]


# where the middle of each tendon runs (height: x, z), and the heights where the move starts and ends
COURSE = {
    'muscle.extensor_pollicis_brevis_r': (.924, {.910: (-.2593, -.0077), .900: (-.2663, -.0079), .890: (-.2751, -.0055), .885: (-.2800, -.0023), .880: (-.2839, .0018),
                                                 .875: (-.2868, .0052), .870: (-.2878, .0080), .863: (-.2880, .0092)}, .857),
    'muscle.abductor_pollicis_longus_r': (.924, {.910: (-.2717, -.0099), .900: (-.2776, -.0070), .890: (-.2836, .0006), .885: (-.2855, .0040), .880: (-.2877, .0074),
                                                 .875: (-.2897, .0103), .870: (-.2906, .0127), .863: (-.2908, .0146)}, .857),
}


def course(P, name):
    """how far each point of a tendon moves, by its height: nothing once it runs where COURSE says"""
    top, way, low = COURSE[name]; y = sorted(way); d = np.array([way[h] - section(P, [name], h).mean(0)[[0, 2]] for h in y])
    if np.abs(d).max() < .01 * MM:
        return None
    f = PchipInterpolator([low, *y, top], np.concatenate([[[0, 0]], d, [[0, 0]]])); return lambda v: (lambda s: np.stack([s[:, 0], np.zeros(len(v)), s[:, 1]], 1))(f(np.clip(v[:, 1], low, top)))


def radius_edge(P):
    """the front edge of the radius down to its styloid process, where the radial collateral ligament of the wrist begins"""
    return np.array([(lambda s: s[np.argmax(s @ [-.6, 0, .8])])(section(P, ['radius_r'], y)) for y in np.linspace(.8815, .8620, 7)])


def wrist_back(P):
    under = ['radius_r', 'ulna_r'] + CARPALS + m('abductor_pollicis_longus', 'extensor_pollicis_brevis', 'extensor_carpi_radialis_longus', 'extensor_carpi_radialis_brevis', 'extensor_pollicis_longus', 'extensor_digitorum', 'extensor_indicis', 'extensor_digiti_minimi', 'extensor_carpi_ulnaris', 'brachioradialis')
    under += [k for k in P if k.startswith('lig.') and any(q in k for q in ('wrist_capsule', 'dorsal_radiocarpal', 'dorsal_intercarpal', 'collateral_wrist', 'dorsal_radioulnar', 'dorsal_carpometacarpal'))]
    U = Under(P, under, (-.306, .828, -.02), (-.232, .89, .05)); rows, cols = 56, 110
    A = radius_edge(P)
    yz = np.array([[.8542, .0225], [.8526, .0240], [.8507, .0252], [.8486, .0256], [.8465, .0254], [.8445, .0248]])             # beside the tendon of the flexor carpi ulnaris and the abductor of the little finger
    B = onto(P, ['triquetrum_r', 'pisiform_r', 'lig.ulnar_collateral_wrist_r'], np.c_[np.full(len(yz), -.225), yz], [-1, 0, 0])
    n = unit([1, 0, -.6]); V = above(U, np.c_[np.full(rows, -.2425), np.linspace(.8545, .8412, rows), np.linspace(.0085, .0190, rows)], n, 2 * MM); V = line(V, rows, 6)      # round the tendon of the extensor carpi ulnaris, and from there back to the bones
    A, B = line(A, rows, 6), line(B, rows, 6); c0 = np.array([-.266, .86, .013])
    S, _ = strap(U, A, B, [np.array([0, 0, -1.]), np.array([1, 0, -.3])], .5 * MM, cols, (['radius_r'], ['triquetrum_r', 'pisiform_r', 'lig.ulnar_collateral_wrist_r']), via=[V], floor=[(-4 * MM, -.3 * MM), (-3 * MM, -3 * MM)], reach=[30 * MM, 1 * MM])
    free, e = ends(S, over=4 * MM); S, _ = lift(S, c0, U, .3 * MM, soft=(6, 2.5), free=free)          # an even band: a tendon's edge lifts it broadly
    return [dict(S=S, T=.95 * MM * ramp(rows, .2, .35)[:, None] * np.interp(e, [0, 2.5 * MM], [.4, 1]), c0=c0, under=under, size=dict(full=(42, 52), medium=(14, 26), low=(6, 15)), seed=1, over=4 * MM, lone=False)]        # (where the two heads of the extensor carpi ulnaris join, their tendon has a fold of 1 mm that looks inwards: it made a bump)


PISOHAMATE = [[-.2573, .8470, .0325], [-.2565, .8440, .0330]]      # where the flexor retinaculum ends between the pisiform and the hook of the hamate


def wrist_front(P):
    deep = m('flexor_digitorum_superficialis', 'flexor_digitorum_profundus', 'flexor_pollicis_longus', 'flexor_carpi_radialis'); under = deep + ['hamate_r', 'trapezium_r', 'scaphoid_r', 'capitate_r', 'lig.wrist_capsule_r', 'lig.pisohamate_r']
    lo, hi = (-.291, .828, .018), (-.245, .864, .048); U = Under(P, under, lo, hi); rows, cols = 48, 80; c0 = np.array([-.267, .845, .003])
    # the tubercle of the scaphoid, the tubercle and ridge of the trapezium; the pisiform (behind the ulnar nerve), the ligament between them, the hook of the hamate
    A = [(lambda s: s[np.argmax(s @ [.5, 0, 1])])(section(P, [b], y)) for b, y in (('scaphoid_r', .8592), ('scaphoid_r', .8570), ('scaphoid_r', .8550), ('trapezium_r', .8510), ('trapezium_r', .8489), ('trapezium_r', .8469), ('trapezium_r', .8449), ('trapezium_r', .8422))]
    B = np.concatenate([onto(P, ['pisiform_r'], [[-.2640, .8541, .0324], [-.2640, .8519, .0308], [-.2640, .8498, .0303]], [1, 0, 0]), PISOHAMATE, [(lambda s: s[np.argmax(s @ [-.2, 0, 1])])(section(P, ['hamate_r'], y)) for y in (.8409, .8394, .8379, .8364)]])
    A, B = line(A, rows, 2.5), line(B, rows, 2.5); S, _ = strap(U, A, B, [0, 0, 1], .4 * MM, cols, (['scaphoid_r', 'trapezium_r'], ['pisiform_r', 'hamate_r', 'lig.pisohamate_r']), floor=(-.3 * MM, -.3 * MM), reach=.2 * MM, end=.45 * MM)
    free, e = ends(S); S, _ = lift(S, c0, U, .25 * MM, free=free); T = 1.25 * MM * ramp(rows, .14, .35)[:, None] * np.interp(e, [0, 4 * MM], [.45, 1]); N = grid_normals(S, c0)
    # bowed towards the palm as far as the muscles that arise from it and the palmar aponeurosis leave room
    c = cast(P, m('abductor_pollicis_brevis', 'flexor_pollicis_brevis', 'palmaris_longus'), (S + N * T[..., None]).reshape(-1, 3), N.reshape(-1, 3)).reshape(rows, cols); ok = c < 4.5 * MM; soft = lambda x: gaussian_filter(x, (5, 5), mode='nearest')   # noqa: E731
    b = soft(np.where(ok, np.minimum(c, 3 * MM), 0)) / np.maximum(soft(ok.astype(float)), 1e-6); t = np.clip((e - 1.5 * MM) / (7 * MM), 0, 1); S = smooth_rows(S + N * (np.maximum(b - .1 * MM, 0) * t * t * (3 - 2 * t))[..., None], 1.5, 1.5); N = grid_normals(S, c0)
    main = dict(S=S, T=T, c0=c0, under=under, size=dict(full=(34, 40), medium=(12, 20), low=(6, 11)), seed=3, over=3 * MM)
    # the deep layer: behind the tendon of the flexor carpi radialis to the scaphoid's tubercle and the inner lip of the trapezium's groove
    r2, c2 = 24, 34; ya = np.linspace(.8588, .8454, r2); groove = onto(P, ['trapezium_r', 'scaphoid_r'], np.stack([np.full(r2, -.2743), ya, np.linspace(.0315, .0331, r2)], 1), [-1, 0, 0]); high = ya > .8515
    A2 = groove.copy(); A2[high] = onto(P, ['scaphoid_r'], np.stack([np.full(high.sum(), -.2768), ya[high], np.full(high.sum(), .04)], 1), [0, 0, -1]); A2 = line(A2, r2, 2)
    i = np.array([np.argmin(np.abs(S[:, cols // 2, 1] - y)) for y in np.linspace(.8565, .8449, r2)]); j = np.array([np.argmin(np.abs(S[k, :, 0] + .2693)) for k in i]); B2 = S[i, j] + N[i, j] * (T[i, j] * .5)[:, None]
    fcr = Under(P, m('flexor_carpi_radialis'), lo, hi); D = np.stack([resample(np.concatenate([[a + [-.5 * MM, 0, 0]], tight(fcr, a, b_, [0, 0, -1], .15 * MM, reach=.2 * MM, floor=(-.3 * MM, -.3 * MM))[0], [b_]]), c2) for a, b_ in zip(A2, B2)]); D = smooth_rows(D, 3, 1.5)
    # and in front of the tendon of the flexor pollicis longus, in the tunnel
    fpl = Under(P, m('flexor_pollicis_longus'), lo, hi); hold = np.interp(np.arange(c2), [0, 3, c2 - 7, c2 - 1], [0, 1, 1, 0])[None, :] * np.ones((r2, 1))
    for _ in range(4):
        D, _ = lift(D, np.array([-.273, .851, .003]), fpl, .6 * MM, free=hold); D, _ = lift(D, np.array([-.273, .851, .063]), fcr, .12 * MM, free=hold)
    # its thickness goes to the far side of the tendon: the grid is its front, turned round so that S is the face away from c0's side
    behind = np.array([-.273, .851, .063]); deep_sheet = dict(S=D, T=.42 * MM * ramp(r2, .15, .5)[:, None] * np.ones((1, c2)), c0=behind, under=m('flexor_carpi_radialis'), size=dict(full=(14, 14), medium=(7, 8), low=(4, 5)), seed=0, over=2 * MM, top=False)
    return [main, deep_sheet]


def elbow(P):
    muscles = m('biceps_brachii', 'brachialis', 'pronator_teres', 'flexor_carpi_radialis', 'palmaris_longus', 'flexor_digitorum_superficialis', 'flexor_carpi_ulnaris'); under = muscles + ['humerus_r', 'ulna_r', 'nerve.median_r'] + vessels(P, 'artery.brachial', 'vein.brachial'); U = Under(P, under, (-.225, 1.04, -.05), (-.175, 1.15, .01)); rows, cols = 40, 70
    bi = m('biceps_brachii'); A = np.array([(lambda s: s[np.argmax(s @ [.55, 0, 1])])(section(P, bi, y)) for y in (1.1410, 1.1335, 1.1260, 1.1190, 1.1130)])                # the inner side of the tendon, in front of the vessels beside it
    axis = np.array([[-.2010, 1.0855, -.0200], [-.2045, 1.0815, -.0180], [-.2080, 1.0775, -.0160], [-.2110, 1.0740, -.0140], [-.2140, 1.0705, -.0120]]); d = unit(np.array([[1, 0, .6], [1, 0, .9], [1, 0, 1.3], [1, 0, 2.0], [1, 0, 3.0]]))
    B = axis + d * .06; B = onto(P, muscles[2:], B, -d); A, B = line(A, rows, 4), line(B, rows, 4); c0 = np.array([-.215, 1.09, -.05])
    S, _ = strap(U, A, B, unit(np.array([.55, 0, 1.])), .4 * MM, cols, (bi, muscles[2:]), sink=(.6 * MM, -.3 * MM), floor=(-1 * MM, -1 * MM), reach=.5 * MM, across=3, along=1.5)
    S = round_end(S, .16); free, e = ends(S, over=5 * MM); free[:, cols // 2:] = 1; S, _ = lift(S, c0, U, .3 * MM, free=free)
    return [dict(S=S, T=.75 * MM * ramp(rows, .22, .3)[:, None] * np.interp(e, [0, 7 * MM], [.25, 1]), c0=c0, under=under, size=dict(full=(36, 34), medium=(12, 16), low=(5, 9)), seed=5, relief=.42, pitch=3.4 * MM, over=5 * MM, loose=True)]


PALM_CUT = .8394        # the lower border of the flexor retinaculum: above it the tendon, below it the sheet
PIECE = 'lower piece of the palmaris longus'        # once it is cut off, build.py hands it on under this name
# the four bands: both edges where the band leaves the sheet, its height there, the height of its end, half its width there
BANDS = {2: (-.3015, -.2891, .7949, .7674, 4.4), 3: (-.2846, -.2721, .7929, .7684, 4.4), 4: (-.2689, -.2561, .7909, .7719, 4.3), 5: (-.2537, -.2431, .7889, .7741, 4.0)}


def cut_palm(P, below=True):
    """the lower (or upper) piece of the palmaris longus, closed"""
    if below and PIECE in P:
        return P[PIECE]
    v, f = P['muscle.palmaris_longus_r'][:2]; c = mesh((v, f)).slice_plane([0, PALM_CUT, 0], [0, -1 if below else 1, 0], cap=True); c.merge_vertices(); return np.asarray(c.vertices, float), np.asarray(c.faces, np.int64)


def finger(P, n):
    """the middle of the flexor tendon where the band to finger n ends (x)"""
    x0, x1, _, y1, _ = BANDS[n]; t = section(P, m('flexor_digitorum_superficialis'), y1); t = t[np.abs(t[:, 0] - (x0 + x1) / 2) < 9 * MM]; return (t[:, 0].min() + t[:, 0].max()) / 2


def palm(P):
    under = m('flexor_digitorum_superficialis', 'flexor_digitorum_profundus', 'lumbricals_hand', 'palmar_interossei', 'adductor_pollicis') + ['nerve.median_r', 'nerve.ulnar_r'] + ['metacarpal_%d_r' % i for i in range(2, 6)] + ['proximal_phalanx_hand_%d_r' % i for i in range(2, 6)] + ['lig.metacarpophalangeal_capsules_r', 'lig.deep_transverse_metacarpal_r']
    under += vessels(P, 'artery.superficial_palmar_arch', 'artery.common_palmar_digital', 'artery.proper_palmar_digital', 'artery.radialis_indicis', 'vein.superficial_palmar_arch', 'vein.palmar_digital')
    U = Under(P, under, (-.3153, .7384, .0231), (-.2303, .7984, .0731)); fan = mesh(cut_palm(P)); out, c0 = [dict(solid=cut_palm)], np.array([-.2673, .7784, -.0969]); front = np.array([0, 0, 1.])
    def on_fan(x, y, up=.15 * MM):
        """just in front of the sheet's back at x, y (nearest place where there is any)"""
        g = trimesh.intersections.mesh_plane(fan, [0, 1, 0], [0, y, 0]).reshape(-1, 3); k = np.argsort(np.abs(g[:, 0] - x))[:10]; return np.array([x, y, g[k][:, 2].min() + up])
    h = .4 * MM; gx, gy = np.arange(-.3113, -.2333, h), np.arange(.7664, .8004, h); o = np.stack([*np.meshgrid(gx, gy), np.zeros((len(gy), len(gx)))], -1)
    z = minimum_filter(cast({'fan': cut_palm(P)}, ['fan'], o.reshape(-1, 3), front).reshape(o.shape[:2]), 7, mode='nearest'); there = np.isfinite(z)      # the sheet's back: the deepest place within 1.2 mm
    rows = np.where(there.any(1))[0]; z = np.stack([np.interp(gx, gx[there[r]], z[r][there[r]]) for r in rows])[np.clip(np.arange(len(gy)) - rows[0], 0, len(rows) - 1)]      # level across the gaps between its bands
    at = lambda Z, S, order=1: map_coordinates(Z, [(S[..., 1] - gy[0]) / h, (S[..., 0] - gx[0]) / h], order=order, mode='nearest')      # noqa: E731
    def behind(S, T):
        """S, let down where it (T thick) would come through the sheet"""
        d = np.where(at(there.astype(float), S, 0) > 0, np.minimum(at(gaussian_filter(z, 1, mode='nearest'), S) - T - .05 * MM - S[..., 2], 0), 0); S[..., 2] += gaussian_filter(minimum_filter(d, (3, 3), mode='nearest'), 1, mode='nearest'); return S
    for n, (x0, x1, y0, y1, half) in BANDS.items():         # a band's end: out of the sheet, over the flexor tendons to the base of the finger, forked there
        rows, cols = 22, 30; w = np.linspace(-1, 1, rows); tx = finger(P, n)
        A = np.array([on_fan(x, y0, 0) for x in np.linspace(x0, x1, rows)]); A[:, 2] = gaussian_filter(A[:, 2], 2, mode='nearest'); B = np.stack([tx + half * MM * w, np.full(rows, y1), np.full(rows, .1)], 1); B = onto(P, under, B, -front) + front * .3 * MM
        S, _ = strap(U, A, B, front, .35 * MM, cols, (under, under), sink=0, floor=(-2 * MM, -2 * MM), reach=.3 * MM, across=1.2, along=1.2, end=None); q = 1 - .34 * (1 - np.abs(w)) ** 1.1 - .10 * np.abs(w) ** 6
        S = np.stack([np.stack([np.interp(np.linspace(0, q[i], cols), np.linspace(0, 1, cols), S[i, :, k]) for k in range(3)], 1) for i in range(rows)]); free = np.interp(np.arange(cols), [0, 6], [0, 1])[None, :] * np.ones((rows, 1))
        T = .7 * MM * ramp(rows, .25, .45)[:, None] * np.interp(np.arange(cols), [0, 8, cols - 1], [.3, 1, .45])[None, :]
        out.append(dict(S=behind(S, 1.4 * T), T=T, c0=c0, under=under, size=dict(full=(23, 16), medium=(8, 6), low=(4, 4)), seed=20 + n, relief=.6, pitch=2.2 * MM, free=free))
    bundles = ribbon([on_fan(x, y) for x, y in zip(np.linspace(-.2988, -.2438, 9), np.linspace(.7919, .7884, 9))], 6.5 * MM, .45 * MM, front); bundles['S'][..., 2] = at(gaussian_filter(z, 2, mode='nearest'), bundles['S']) - .3 * MM
    out.append(dict(bundles, c0=c0, under=under, size=dict(full=(9, 34), medium=(4, 16), low=(3, 9)), seed=7))      # the transverse bundles: behind the long ones, seen between them
    fl = m('flexor_digitorum_superficialis', 'flexor_digitorum_profundus'); near = lambda g, x: g[np.abs(g[:, 0] - x) < 7 * MM]   # noqa: E731
    tip = [(lambda g: g[np.argmax(g[:, 2])])(near(section(P, fl + ['proximal_phalanx_hand_%d_r' % n], y), x)) + [0, 0, .6 * MM] for n, x, y in ((2, -.3043, .7564), (3, -.2823, .7589), (4, -.2613, .7619), (5, -.2403, .7669))]
    side = lambda n, y, s: (lambda g: np.array([g[:, 0].min() if s < 0 else g[:, 0].max(), y, g[:, 2].max() - 3.5 * MM]) + [s * .9 * MM, 0, 0])(section(P, ['proximal_phalanx_hand_%d_r' % n], y))   # noqa: E731
    way = [side(2, .7554, -1), tip[0]]
    for p, q in zip(tip, tip[1:]):                          # from tendon to tendon, a little deeper at the web between two fingers
        way += [(p + q) / 2 - [0, 0, 1.6 * MM], q]
    out.append(dict(ribbon(way + [side(5, .7674, 1)], 4.6 * MM, .5 * MM, front), c0=c0, under=under, size=dict(full=(8, 48), medium=(4, 22), low=(3, 13)), seed=9))      # the superficial transverse metacarpal ligament
    return out


SHAPES = {'muscle.palmar_aponeurosis_r': palm, 'muscle.bicipital_aponeurosis_r': elbow, 'muscle.extensor_retinaculum_hand_r': wrist_back, 'muscle.flexor_retinaculum_hand_r': wrist_front}

"""Textbook audit, skull part (2026-12-17): the skull items that OpenStax A&P 2e names at Core level and the app
did not show, and the skull names that cards mention but the model did not show. Drawn on the skull's own meshes
with the helpers of tools/skull_extras. Idempotent: removes and re-adds only its own items.

    python3 tools/audit_gaps/skull.py && python3 tools/skull_questions/build.py

Vietnamese names: the Võ Trường Toản lecture (VTT) first (vòm sọ, nền sọ, thóp, xoang bướm, xoang sàng, vách mũi,
rãnh xoang tĩnh mạch sigma, xoang ngang, rãnh động mạch màng não giữa); else the app's own live wording (mặt dốc,
khớp dính cằm) or the plain description (bờ trên phần đá).
The sinus and the ethmoidal cells are hollow in a real skull; the model's bone is solid there, so the area painted
is the bone that holds them."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
SX = os.path.join(HERE, '..', 'skull_extras')
sys.path.insert(0, SX)
from sk import ROOT, LEVELS, load, marks, entries, unit, r5, region_from_field, region_area_mm2, dist_to_polyline, smooth  # noqa: E402
from geom import field_of_mark  # noqa: E402
import build as SXB  # noqa: E402

LABEL = 'made by tools/audit_gaps/skull.py'
mm = 0.001
COLOURS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 11]
OUT = 0.004

SOURCES = [
    {"id": "openstax-ap2e-skull", "title": "Anatomy and Physiology 2e, 7.2 The skull (OpenStax)", "publisher": "openstax",
     "url": "https://openstax.org/books/anatomy-and-physiology-2e/pages/7-2-the-skull", "licence": "CC BY 4.0", "use": "cite", "lang": "en",
     "checked": "the calvaria (skullcap); the floor of the brain case is the base of the skull, inside divided into anterior, middle and posterior cranial fossae; venous grooves end at each jugular foramen; meningeal grooves traced back to the foramen spinosum; petrous ridge; nasal septum = perpendicular plate + vomer; ethmoid air cells"},
    {"id": "wp-transverse-sinuses", "title": "Transverse sinuses (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Transverse_sinuses", "licence": "CC BY-SA 4.0", "use": "cite", "lang": "en",
     "checked": "They run laterally in a groove along the interior surface of the occipital bone; the portion in the groove on the mastoid part of the temporal is termed the sigmoid sinus"},
    {"id": "wp-petrous-part", "title": "Petrous part of the temporal bone (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Petrous_part_of_the_temporal_bone", "licence": "CC BY-SA 4.0", "use": "cite", "lang": "en",
     "checked": "superior angle grooved for the superior petrosal sinus; anterior surface forms the posterior part of the middle cranial fossa, posterior surface the anterior part of the posterior cranial fossa"},
    {"id": "wp-clivus", "title": "Clivus (anatomy) (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Clivus_(anatomy)", "licence": "CC BY-SA 4.0", "use": "cite", "lang": "en",
     "checked": "part of the occipital bone at the base of the skull extending anteriorly from the foramen magnum; formed by the basiocciput and the basisphenoid"},
]

N, F_ = 'neurocranium', 'facial_skeleton'
SAME = 'same'   # a fact copied from a live cross-checked fact (its text and sources)


def nm(vi, en, vi_alt=(), en_alt=()):
    return {'vi': vi, 'vi_alt': list(vi_alt), 'en': en, 'en_alt': list(en_alt), 'vi_draft': False}


# cid: (card part, region, names, facts [(kind, vi, en, refs) | (kind, SAME, fact id)])
CONTENT = {
    'calvaria': ('frontal_bone', N, nm('vòm sọ', 'calvaria', en_alt=['skullcap']), [
        ('identity', 'Vòm sọ là phần trên tròn của hộp sọ, do phần trên của xương trán, hai xương đỉnh và xương chẩm tạo nên.',
         'The calvaria (skullcap) is the rounded roof of the skull, formed by the upper parts of the frontal, parietal and occipital bones.',
         ['bt-w-calvaria', 'kh-calvaria', 'openstax-ap2e-skull'])]),
    'cranial_base': ('sphenoid_bone', N, nm('nền sọ', 'cranial base', en_alt=['base of the skull']), [
        ('identity', 'Nền sọ là sàn của hộp sọ não; mặt trong chia thành ba hố sọ: hố sọ trước, hố sọ giữa và hố sọ sau.',
         'The cranial base is the floor of the neurocranium; its internal surface is divided into the anterior, middle and posterior cranial fossae.',
         ['openstax-ap2e-skull', 'kh-skull-base-superior'])]),
    'occipital_bone.groove_transverse_sinus': ('occipital_bone', N, nm('rãnh xoang ngang', 'groove for transverse sinus'), [
        ('identity', 'Xoang ngang chạy sang hai bên trong một rãnh ở mặt trong xương chẩm.',
         'The transverse sinus runs laterally in a groove on the internal surface of the occipital bone.',
         ['wp-transverse-sinuses', 'openstax-ap2e-skull'])]),
    'temporal_bone.groove_sigmoid_sinus': ('temporal_bone', N, nm('rãnh xoang tĩnh mạch sigma', 'groove for sigmoid sinus', vi_alt=['rãnh xoang sigma', 'rãnh xoang xích ma']), [
        ('identity', 'Xoang tĩnh mạch sigma để lại một rãnh cong ở thành trong hố sọ sau, đi xuống tận hết ở lỗ tĩnh mạch cảnh.',
         'The sigmoid sinus leaves a curved groove on the internal surface of the posterior cranial fossa, which descends to the jugular foramen.',
         ['openstax-ap2e-skull', 'kh-skull-base-superior', 'wp-transverse-sinuses'])]),
    'grooves_middle_meningeal_artery': ('temporal_bone', N, nm('rãnh động mạch màng não giữa', 'grooves for middle meningeal artery'), [
        ('identity', 'Động mạch màng não giữa vào hộp sọ qua lỗ gai; các nhánh của động mạch này để lại những rãnh ở mặt trong hộp sọ.',
         'The middle meningeal artery enters the skull through the foramen spinosum; its branches leave grooves on the internal surface of the skull.',
         ['openstax-ap2e-skull', 'wp-middle-meningeal-artery'])]),
    'temporal_bone.petrous_ridge': ('temporal_bone', N, nm('bờ trên phần đá', 'petrous ridge', en_alt=['superior border of petrous part']), [
        ('identity', 'Bờ trên phần đá chạy chéo trên sàn hộp sọ, giữa hố sọ giữa ở trước và hố sọ sau ở sau.',
         'The petrous ridge is the superior border of the petrous part: it runs obliquely across the floor of the cranial cavity, between the middle cranial fossa in front and the posterior cranial fossa behind.',
         ['openstax-ap2e-skull', 'wp-petrous-part'])]),
    'clivus': ('occipital_bone', N, nm('mặt dốc', 'clivus'), [
        ('identity', 'Mặt dốc là mặt nghiêng đi từ lưng yên xương bướm xuống bờ trước lỗ lớn xương chẩm, do thân xương bướm và phần nền xương chẩm tạo nên.',
         'The clivus is the sloping surface from the dorsum sellae of the sphenoid down to the anterior margin of the foramen magnum, formed by the body of the sphenoid and the basilar part of the occipital bone.',
         ['wp-clivus', 'kh-skull-base-superior'])]),
    'bony_nasal_septum': ('vomer', F_, nm('vách mũi', 'bony nasal septum', en_alt=['nasal septum']), [
        ('bones', SAME, 'f.joint.vomer_ethmoid.septum')]),
    'ethmoid_bone.ethmoidal_cells': ('ethmoid_bone', N, nm('xoang sàng', 'ethmoidal cells', vi_alt=['tế bào khí sàng'], en_alt=['ethmoid air cells', 'ethmoidal sinus']), [
        ('identity', 'Xoang sàng là những khoang khí nhỏ nằm trong mê đạo sàng, phần hai bên của xương sàng.',
         'The ethmoidal cells are small air spaces within the ethmoidal labyrinths, the lateral parts of the ethmoid bone.',
         ['openstax-ap2e-skull', 'wp-ethmoid-bone'])]),
    'sphenoid_bone.sphenoidal_sinus': ('sphenoid_bone', N, nm('xoang bướm', 'sphenoidal sinus'), [
        ('identity', SAME, 'f.sphenoid_bone.sphenoidal_sinus_aperture.lm_identity')]),
    'anterior_fontanelle': ('frontal_bone', N, nm('thóp trước', 'anterior fontanelle'), [
        ('identity', 'Ở trẻ nhỏ, thóp trước là một chỗ mềm hình thoi nơi đường khớp vành gặp đường khớp dọc (tại điểm bregma); thóp này thường đóng trong khoảng 1 đến 2 tuổi.',
         'In an infant the anterior fontanelle is a diamond-shaped soft spot where the coronal and sagittal sutures meet (at bregma); it usually closes between about 1 and 2 years of age.',
         ['wp-fontanelle', 'lt-fontanelles', 'kh-cranial-sutures'])]),
    'posterior_fontanelle': ('occipital_bone', N, nm('thóp sau', 'posterior fontanelle'), [
        ('identity', 'Ở trẻ nhỏ, thóp sau nằm nơi đường khớp dọc gặp đường khớp lambda (tại điểm lambda); thóp này thường đóng sau sinh 2 đến 3 tháng.',
         'In an infant the posterior fontanelle lies where the sagittal suture meets the lambdoid suture (at lambda); it usually closes 2 to 3 months after birth.',
         ['wp-fontanelle', 'lt-fontanelles', 'kh-cranial-sutures'])]),
    'mastoid_fontanelle': ('occipital_bone', N, nm('thóp chũm', 'mastoid fontanelle', en_alt=['posterolateral fontanelle']), [
        ('identity', 'Ở trẻ nhỏ, thóp chũm nằm tại điểm asterion, giữa xương đỉnh, xương chẩm và xương thái dương; thóp này đóng trong khoảng 6 đến 18 tháng.',
         'In an infant the mastoid fontanelle lies at asterion, between the parietal, occipital and temporal bones; it closes between 6 and 18 months.',
         ['wp-fontanelle', 's2-pearson-omy-of-the-newborn-skull-fontanelles-and'])]),
    'mandible.symphysis': ('mandible', F_, nm('khớp dính cằm', 'mandibular symphysis'), [
        ('fusion', SAME, 'f.point.pogonion.symphysis')]),
}


# ---- shapes: each piece is (part, field function of a level's mesh dict, anchor (p, n), view) ----
def outer(m, c, thr=0.25):
    return np.einsum('ij,ij->i', unit(m['n']), unit(m['v'] - np.asarray(c))) > thr


def inner(m, c, thr=0.25):
    return np.einsum('ij,ij->i', unit(m['n']), unit(np.asarray(c) - m['v'])) > thr


def first_hit(M, parts, o, d, lv='full'):
    """the nearest surface hit along a ray over several parts: (part, point, normal) or None"""
    best = None
    for part in parts:
        mesh = M[lv][part]['mesh']
        locs, _, tri = mesh.ray.intersects_location([o], [d])
        if not len(locs):
            continue
        t = (locs - o) @ d
        k = np.argmin(np.where(t > 0, t, np.inf))
        if t[k] > 0 and (best is None or t[k] < best[0]):
            best = (t[k], part, locs[k], unit(mesh.face_normals[tri[k]]))
    return None if best is None else best[1:]


def ray_path(M, parts, o, dirs):
    pts = []
    for d in dirs:
        h = first_hit(M, parts, np.asarray(o, float), unit(d))
        if h:
            pts.append(h)
    return pts


def azel(s, az, el):
    az, el = np.radians(az), np.radians(el)
    return np.array([s * np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)])


def lerp_angles(way, n=14):
    out = []
    for (a0, e0), (a1, e1) in zip(way[:-1], way[1:]):
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append((a0 + (a1 - a0) * t, e0 + (e1 - e0) * t))
    out.append(way[-1])
    return out


def band_pieces(paths, half, centre, parts, view=None):
    """a band along each path (a list of hits) on the inner surface, cut into one piece per part it crosses"""
    polys = [smooth(np.array([p for _, p, _ in path]), 3) for path in paths if len(path) > 1]
    hits = [h for path in paths for h in path]
    out = []
    for part in parts:
        own = [(p, n) for q, p, n in hits if q == part]
        if len(own) < 2:
            continue

        def fld(m, polys=polys):
            f = np.min([dist_to_polyline(m['v'], poly) for poly in polys], axis=0) - half
            f[~inner(m, centre, 0.1)] = OUT
            return f
        if region_from_field(load()['full'][part], fld(load()['full'][part])) is None:
            continue
        p, n = own[len(own) // 2]
        out.append({'part': part, 'f': fld, 'anchor': (p, -unit(p - np.asarray(centre))), 'view': view if view is not None else unit(np.asarray(centre) - p)})
    return out


def copy_piece(part, ids, anchor_id=None, view=None):
    def fld(m, lv=None):
        raise RuntimeError
    E = entries()
    a = E[anchor_id or ids[0]]
    return {'part': part, 'copy': ids, 'anchor': (np.array(a['p']), np.array(a['n'])), 'view': view}


def visible_from(m, d, cand, reach=0.04, tol=0.0008):
    """which candidate vertices are the first surface met looking along -d (seen from direction d)"""
    mesh = m['mesh']
    ok = np.zeros(len(m['v']), bool)
    idx = np.nonzero(cand)[0]
    if not len(idx):
        return ok
    o = m['v'][idx] + unit(d) * reach
    locs, ray, _ = mesh.ray.intersects_location(o, np.repeat(-unit(d)[None], len(idx), 0), multiple_hits=False)
    hit = np.full(len(idx), np.inf)
    hit[ray] = np.linalg.norm(locs - m['v'][idx][ray], axis=1)
    ok[idx[hit < tol]] = True
    return ok


def shapes():
    M = load()
    E = entries()
    S = {}

    # calvaria: the outer surface of the vault above the line from the brow ridges to the external occipital protuberance
    C0 = np.array([0, 1.625, -0.005])

    def ycut(z):
        return 1.5868 + (z + 0.0956) * (1.634 - 1.5868) / (0.087 + 0.0956)

    def calv(m):
        f = ycut(m['v'][:, 2]) - m['v'][:, 1]
        f[~outer(m, C0, 0.3)] = OUT
        return f
    pcs = []
    for part, at in [('frontal_bone', (0, 1.69, 0.05)), ('parietal_bone_r', (-0.05, 1.68, -0.03)), ('parietal_bone_l', (0.05, 1.68, -0.03)), ('occipital_bone', (0, 1.63, -0.09))]:
        h = first_hit(M, [part], np.array(at) * 2 - C0, unit(C0 - np.array(at)))
        pcs.append({'part': part, 'f': calv, 'anchor': (h[1], unit(h[1] - C0)), 'view': unit(h[1] - C0)})
    S['calvaria'] = {'kind': 'area', 'k': 0, 'pieces': pcs}

    # cranial base: the inner floor (the three cranial fossae) on each bone of it
    R = marks('full')
    pcs = []
    for part in ['frontal_bone', 'ethmoid_bone', 'sphenoid_bone', 'temporal_bone_r', 'temporal_bone_l', 'occipital_bone']:
        ids = [f'space.{w}_cranial_fossa@{part}' for w in ('anterior', 'middle', 'posterior') if f'space.{w}_cranial_fossa@{part}' in R]
        pcs.append(copy_piece(part, ids, view=unit([0, 1, -0.25])))
    S['cranial_base'] = {'kind': 'area', 'k': 0, 'pieces': pcs}

    # venous grooves: transverse (round the inner occipital squama at the level of the internal occipital
    # protuberance, to the asterion) and sigmoid (from there down the inner mastoid wall to the jugular foramen)
    CT = np.array([0, 1.616, -0.035])
    vault = ['occipital_bone', 'parietal_bone_r', 'parietal_bone_l', 'temporal_bone_r', 'temporal_bone_l']
    tr, sg = [], []
    for s, side in [(-1, 'r'), (1, 'l')]:
        ast = np.array(E[f'point.asterion@temporal_bone_{side}']['p'])
        jf = np.array(E[f'jugular_foramen@temporal_bone_{side}']['p'])
        a_az = np.degrees(np.arctan2(abs(ast[0]), ast[2] - CT[2]))
        t_dirs = [azel(s, 180 - a, -2 - 4 * (a / (180 - a_az))) for a in np.linspace(4, 180 - a_az + 6, 26)]
        tpath = ray_path(M, vault, CT, t_dirs)
        tr.append(tpath)
        # sigmoid: from the end of the transverse groove, down and forward to the jugular foramen, on the inner wall
        start = tpath[-1][1]
        CS = np.array([s * 0.012, 1.585, -0.02])
        pts = [start + (jf - start) * t for t in np.linspace(0.0, 1.0, 16)]
        sdirs = []
        for k, p in enumerate(pts):
            bulge = np.array([s * 0.008, 0, -0.012]) * np.sin(np.pi * k / 15)   # the S bends back and out
            sdirs.append(unit(p + bulge - CS))
        sg.append(ray_path(M, ['temporal_bone_' + side, 'occipital_bone', 'parietal_bone_' + side], CS, sdirs))
    S['occipital_bone.groove_transverse_sinus'] = {'kind': 'line', 'k': 1,
        'pieces': band_pieces(tr, 0.005, CT, ['occipital_bone', 'parietal_bone_r', 'parietal_bone_l', 'temporal_bone_r', 'temporal_bone_l'], view=None)}
    S['temporal_bone.groove_sigmoid_sinus'] = {'kind': 'line', 'k': 1,
        'pieces': band_pieces(sg, 0.0045, np.array([0, 1.59, -0.02]), ['temporal_bone_r', 'temporal_bone_l', 'occipital_bone', 'parietal_bone_r', 'parietal_bone_l'])}

    # middle meningeal grooves: from the foramen spinosum out over the floor of the middle fossa, then a frontal
    # branch up behind the pterion and a parietal branch back over the squama (their exact course varies)
    CM = np.array([0, 1.600, 0.0])
    walls = ['sphenoid_bone', 'temporal_bone_r', 'temporal_bone_l', 'parietal_bone_r', 'parietal_bone_l', 'frontal_bone']
    mg = []
    for s in (-1, 1):
        mg.append(ray_path(M, walls, CM, [azel(s, a, e) for a, e in lerp_angles([(78, -36), (82, -22), (78, -8), (70, 8), (66, 25), (68, 45), (72, 60)])]))
        mg.append(ray_path(M, walls, CM, [azel(s, a, e) for a, e in lerp_angles([(82, -18), (96, -8), (112, 4), (128, 16), (140, 30)])]))
    S['grooves_middle_meningeal_artery'] = {'kind': 'line', 'k': 1, 'pieces': band_pieces(mg, 0.0022, CM, walls)}

    # petrous ridge: the top of the petrous part, bin by bin along its long axis
    pcs = []
    for side, s in (('r', -1), ('l', 1)):
        part = f'temporal_bone_{side}'
        m = M['full'][part]
        tri = SXB_decode(R[f'temporal_bone.petrous_part@{part}']['full']['t'])
        vid = np.unique(m['f'][tri].ravel())
        v = m['v'][vid]
        a0, a1 = np.array([s * 0.016, 0, 0.006]), np.array([s * 0.048, 0, -0.026])
        ax = unit(a1 - a0)
        t = (v - a0) @ ax
        ridge = []
        for q in np.arange(0.002, np.linalg.norm(a1 - a0), 0.0015):
            sel = v[(t >= q) & (t < q + 0.0015)]
            if len(sel):
                ridge.append(sel[np.argmax(sel[:, 1])])
        ridge = smooth(np.array(ridge), 3)

        def fld(m, ridge=ridge):
            f = dist_to_polyline(m['v'], ridge) - 0.0018
            f[unit(m['n'])[:, 1] < -0.2] = OUT
            return f
        mid = ridge[len(ridge) // 2]
        pcs.append({'part': part, 'f': fld, 'anchor': (mid, np.array([0, 1.0, 0])), 'view': unit([s * 0.2, 1, -0.5])})
    S['temporal_bone.petrous_ridge'] = {'kind': 'line', 'k': 1, 'pieces': pcs}

    # clivus: seen from above and behind, the midline slope from the dorsum sellae to the foramen magnum
    D = unit([0, 1, -0.55])

    def cliv(m, zr):
        v = m['v']
        cand = (np.abs(v[:, 0]) < 0.011) & (v[:, 2] > zr[0]) & (v[:, 2] < zr[1]) & (v[:, 1] < 1.600) & (unit(m['n']) @ D > 0.35)
        f = np.where(cand, -0.002, OUT)
        f[cand & ~visible_from(m, D, cand)] = OUT
        return f
    ds = np.array(E['sphenoid_bone.dorsum_sellae']['p'])
    bp = np.array(E['occipital_bone.basilar_part']['p'])
    S['clivus'] = {'kind': 'area', 'k': 1, 'pieces': [
        {'part': 'sphenoid_bone', 'f': lambda m: cliv(m, (-0.01, 0.0075)), 'anchor': (ds + np.array([0, -0.006, -0.002]), D), 'view': D},
        {'part': 'occipital_bone', 'f': lambda m: cliv(m, (-0.026, 0.012)), 'anchor': (bp, D), 'view': D}]}

    # bony nasal septum: the perpendicular plate of the ethmoid and the whole vomer
    S['bony_nasal_septum'] = {'kind': 'area', 'k': 1, 'pieces': [
        copy_piece('ethmoid_bone', ['ethmoid_bone.perpendicular_plate'], view=unit([-1, 0, 0.2])),
        {'part': 'vomer', 'f': lambda m: np.full(len(m['v']), -0.002), 'anchor': (np.array(E['vomer.ala']['p']) * 0 + np.array([0, 1.568, 0.05]), np.array([-1.0, 0, 0])), 'view': unit([-1, 0, 0.2])}]}
    S['bony_nasal_septum']['pieces'][1]['anchor'] = first_hit(M, ['vomer'], np.array([-0.03, 1.568, 0.05]), np.array([1.0, 0, 0]))[1:]

    # ethmoidal cells: inside the labyrinths (the model's labyrinths are solid: their surface is painted)
    S['ethmoid_bone.ethmoidal_cells'] = {'kind': 'area', 'k': 1, 'pieces': [copy_piece('ethmoid_bone', ['ethmoid_bone.labyrinth'], view=unit([-0.5, 0.1, 1]))]}

    # sphenoidal sinus: in the body of the sphenoid (solid in the model): the front and underside of the body
    BC = np.array([0, 1.588, 0.022])

    def sinus(m):
        v, n = m['v'], unit(m['n'])
        cand = (np.abs(v[:, 0]) < 0.014) & (v[:, 1] > 1.572) & (v[:, 1] < 1.601) & (v[:, 2] > 0.016) & (n[:, 1] < 0.45) & outer(m, BC, 0.2)
        return np.where(cand, -0.002, OUT)
    S['sphenoid_bone.sphenoidal_sinus'] = {'kind': 'area', 'k': 1, 'pieces': [
        {'part': 'sphenoid_bone', 'f': sinus, 'anchor': (np.array(E['sphenoid_bone.sphenoidal_sinus_aperture']['p']), np.array([0, 0, 1.0])), 'view': unit([-0.3, -0.2, 1])}]}

    # fontanelles: where they lie in a baby (closed on this adult skull)
    def disc(c, a, b, along):
        c = np.asarray(c)

        def fld(m):
            d = m['v'] - c
            nn = unit(c - np.array([0, 1.62, -0.01]))
            al = unit(np.asarray(along) - np.dot(along, nn) * nn)
            ac = unit(np.cross(nn, al))
            f = (np.sqrt(((d @ al) / a) ** 2 + ((d @ ac) / b) ** 2) - 1) * min(a, b)
            f[~outer(m, np.array([0, 1.62, -0.01]), 0.2) | (np.abs(d @ nn) > 0.008)] = OUT
            return f
        return fld
    br = np.mean([E[f'point.bregma@{p}']['p'] for p in ['frontal_bone', 'parietal_bone_r', 'parietal_bone_l']], axis=0)
    la = np.mean([E[f'point.lambda@{p}']['p'] for p in ['occipital_bone', 'parietal_bone_r', 'parietal_bone_l']], axis=0)
    fa = disc(br, 0.016, 0.011, [0, 0, 1])
    fp = disc(la, 0.007, 0.007, [0, 1, 0])
    S['anterior_fontanelle'] = {'kind': 'area', 'k': 1, 'pieces': [
        {'part': p, 'f': fa, 'anchor': (np.array(E[f'point.bregma@{p}']['p']), np.array([0, 1.0, 0])), 'view': unit([0, 1, 0.3])} for p in ['frontal_bone', 'parietal_bone_r', 'parietal_bone_l']]}
    S['posterior_fontanelle'] = {'kind': 'area', 'k': 1, 'pieces': [
        {'part': p, 'f': fp, 'anchor': (np.array(E[f'point.lambda@{p}']['p']), unit([0, 0.4, -1])), 'view': unit([0, 0.4, -1])} for p in ['occipital_bone', 'parietal_bone_r', 'parietal_bone_l']]}
    ar = np.mean([E[f'point.asterion@{p}']['p'] for p in ['occipital_bone', 'parietal_bone_r', 'temporal_bone_r']], axis=0)
    al = ar * np.array([-1, 1, 1])
    fr, fl = disc(ar, 0.006, 0.006, [0, 1, 0]), disc(al, 0.006, 0.006, [0, 1, 0])

    def both(m):
        return np.minimum(fr(m), fl(m))
    pcs = [{'part': 'occipital_bone', 'f': both, 'anchor': (np.array(E['point.asterion@occipital_bone']['p']), unit([-1, 0, -0.6])), 'view': unit([-1, 0.1, -0.6])}]
    for p in ['parietal_bone_r', 'temporal_bone_r', 'parietal_bone_l', 'temporal_bone_l']:
        s = -1 if p.endswith('_r') else 1
        pcs.append({'part': p, 'f': fr if s == -1 else fl, 'anchor': (np.array(E[f'point.asterion@{p}']['p']), unit([s, 0, -0.6])), 'view': unit([s, 0.1, -0.6])})
    S['mastoid_fontanelle'] = {'kind': 'area', 'k': 1, 'pieces': pcs}

    # mandibular symphysis: the midline of the chin, outside and inside
    def sym(m):
        v = m['v']
        f = np.abs(v[:, 0]) - 0.0022
        f[v[:, 2] < 0.058] = OUT
        return f
    S['mandible.symphysis'] = {'kind': 'line', 'k': 1, 'pieces': [
        {'part': 'mandible', 'f': sym, 'anchor': (np.array(E['mandible.mental_protuberance']['p']) + np.array([0, 0.012, 0]), np.array([0, 0, 1.0])), 'view': unit([-0.3, 0, 1])}]}
    return S


def SXB_decode(t):
    from geom import decode_runs
    return decode_runs(t)


def level_field(piece, lv, M):
    """the piece's field on a level: copied marks are each level's own regions; drawn fields are geometric and are
    worked out on each level's own vertices"""
    m = M[lv][piece['part']]
    if 'copy' in piece:
        R = marks(lv)
        f = np.full(len(m['v']), OUT)
        for i in piece['copy']:
            f = np.minimum(f, field_of_mark(m, R[i][lv]))
        return f
    return piece['f'](m)


def main():
    M = load()
    S = shapes()
    assert set(S) == set(CONTENT), set(S) ^ set(CONTENT)
    rm = set(S)
    L = SXB.read('models/skull/landmarks.json')
    R = {lv: SXB.read(f'models/skull/landmark_regions_{lv}.json') for lv in LEVELS}
    old = [l for l in L['landmarks'] if l['card'] not in rm]
    for lv in LEVELS:
        for k in list(R[lv]['marks']):
            if k.split('@')[0] in rm:
                del R[lv]['marks'][k]
    new, report = [], []
    for i, (cid, spec) in enumerate(sorted(S.items())):
        z = {'area': -0.6, 'line': -0.04}[spec['kind']] + 0.001 * i
        if spec['k'] == 0:
            z = -0.95 + 0.001 * i   # a wash under the others, as the cranial fossae
        pcs = spec['pieces']
        for piece in pcs:
            part = piece['part']
            eid = cid if len(pcs) == 1 else f'{cid}@{part}'
            p, n = piece['anchor']
            ff = level_field(piece, 'full', M)
            mm2 = int(round(region_area_mm2(M['full'][part], ff)))
            assert mm2 > 0, (eid, 'empty')
            mark = {'z': round(z, 4), 'k': spec['k'], 'a': [[*r5(p), *[round(float(x), 3) for x in unit(n)]]], 'c': COLOURS[i % len(COLOURS)], 'mm2': mm2}
            for lv in LEVELS:
                f = level_field(piece, lv, M)
                for grow in np.arange(0, 0.0035, 0.0005):
                    g = np.where(f < 0.0039, f - grow, f)
                    reg = region_from_field(M[lv][part], g, soft_mm=3.0 if spec['k'] else 1.2)
                    if reg and region_area_mm2(M[lv][part], g) >= 0.6 * mm2:
                        break
                assert reg, (eid, lv)
                R[lv]['marks'][eid] = {**mark, lv: reg}
            view = piece.get('view')
            nn = view if view is not None else n
            new.append({'id': eid, 'card': cid, 'part': part, 'kind': spec['kind'], 'pos': 'G', 'source_label': LABEL,
                        'p': r5(p), 'n': [round(float(x), 3) for x in unit(nn)], 'raw_gap_mm': 0.0, 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            report.append(f'{eid} {mm2}')
    cut = next(i for i, l in enumerate(old) if l['part'].startswith('tooth_'))
    L['landmarks'] = old[:cut] + new + old[cut:]
    SXB.write_landmarks(L, 'models/skull/landmarks.json')
    for lv in LEVELS:
        SXB.write(R[lv], f'models/skull/landmark_regions_{lv}.json')

    src = SXB.read('content/sources.json')
    have = {s['id'] for s in src['sources']}
    src['sources'] += [s for s in SOURCES if s['id'] not in have]
    SXB.write(src, 'content/sources.json', spaced=True)
    known = {s['id']: s for s in src['sources']}
    F = SXB.read('content/skull/facts.json')
    C = SXB.read('content/skull/cards.json')
    E = SXB.read('content/skull/entities.json')
    I = SXB.read('content/index.json')
    A = SXB.read('content/alt_names.json')
    live = {f['id']: f for f in F['facts']}
    F['facts'] = [f for f in F['facts'] if not f['id'].startswith('f.a.')]
    C['cards'] = [c for c in C['cards'] if c['id'] not in rm]
    E['entities'] = [e for e in E['entities'] if e['id'] not in rm]
    for cid, (part, region, names, facts) in CONTENT.items():
        fids = []
        for kind, a, b, *rest in [(*x, None)[:4] if len(x) == 3 else x for x in facts]:
            fid = f'f.a.{cid}.{kind}'
            if a == SAME:
                src_f = live[b]
                assert src_f['status'] == 'cross_checked'
                vi, en, refs = src_f['text']['vi'], src_f['text']['en'], [s['ref'] for s in src_f['sources']]
            else:
                vi, en, refs = a, b, rest[0]
            assert len({known[r]['publisher'] for r in refs}) >= 2, (cid, kind)
            fids.append((fid, vi, en))
            F['facts'].append({'id': fid, 'about': cid, 'kind': kind, 'text': {'vi': vi, 'en': en}, 'depth': 'core',
                               'status': 'cross_checked', 'sources': [{'ref': r} for r in refs], 'neighbours': []})
        C['cards'].append({'id': cid, 'type': 'landmark', 'part': part, 'kind': S[cid]['kind'], 'depth': 'core', 'regions': [region],
                           'names': {k: v for k, v in names.items() if k != 'en_alt'},
                           'text': {'core': [{'vi': vi, 'en': en, 'facts_in_text': [fid]} for fid, vi, en in fids], 'extra': []},
                           'facts': [f[0] for f in fids], 'contains': []})
        E['entities'].append({'id': cid, 'layer': 'bone', 'part': part, 'names': {'vi': names['vi'], 'vi_alt': names['vi_alt'], 'en': names['en']}, 'vi_status': 'checked'})
        I['entities'][cid] = {'pack': 'skull', 'layer': 'bone', 'vi': names['vi'], 'en': names['en'], 'in3d': True, 'part': part, 'region': True}
        A['names'].pop(cid, None)
        alt = {}
        if names['vi_alt']:
            alt['vi'] = list(names['vi_alt'])
        if names['en_alt']:
            alt['en'] = list(names['en_alt'])
        if alt:
            A['names'][cid] = alt
    SXB.write(F, 'content/skull/facts.json')
    SXB.write(C, 'content/skull/cards.json')
    SXB.write(E, 'content/skull/entities.json')
    SXB.write(I, 'content/index.json', spaced=True)
    SXB.write(A, 'content/alt_names.json', spaced=True)
    print('audit skull:', len(new), 'pieces;', ', '.join(report))


if __name__ == '__main__':
    main()

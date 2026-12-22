"""A closed piece without the leftovers of its source: loose strands thinner than 2 x THIN, pits narrower than
2 x PIT, and pinholes in a wall thinner than LEAST (build_raw.py, the heart's chambers: where Z-Anatomy's open patches
meet, at the root of the aorta and along the valve rings, scraps of one patch stay hanging on the wall; each atrium's
half of the oval fossa is less than half a millimetre thick, so its two sides broke through each other).

First a wall thinner than LEAST grows by up to GROW on both sides (where it is that thin, fading out over about a
millimetre). Then the strands and the pits:

What an opening takes away (the piece shrunk by THIN and grown back) is thin: strands, but also real thin walls, like
each atrium's half of the septum between them. The two are told apart by how much of a sheet lies round a point
(within BALL): a full disc of it in a wall, only a strip in a strand. A wall stays, with everything within RIM of it;
the rest goes. The pits are what a closing fills (the piece grown by PIT and shrunk back). Only what lies further
than EVEN from the opened or closed shape changes, so the surface everywhere else stays exactly the source's."""
import os, sys
import numpy as np
from scipy import ndimage, signal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sdf  # noqa: E402

THIN, PIT, EVEN, H = 0.0008, 0.0012, 0.0003, 0.0003
LEAST, GROW = 0.0010, 0.0003
BALL, SHARE, RIM = 0.0020, 0.65, 0.0016      # a wall fills at least SHARE of the disc of radius BALL round its points
EDGE = 0.0006


def grown(field, grid, level, sign):
    """distance (metres, positive outside) from the set sign * field < level, near the surface of `field`"""
    v, f = sdf.mesh(sign * field, grid, level)
    near = np.abs(field) < max(THIN, PIT) + EVEN + grid.h
    d = grid.eval(sdf.distance(v, f), where=near, fill=0.0)
    return np.where(sign * field < level, -d, d), near


def stiffened(field, h):
    """the field with every wall thinner than LEAST grown by up to GROW on both sides"""
    inside = field < 0
    thick = 2 * ndimage.maximum_filter(np.where(inside, -field, 0), size=2 * int(round(0.0010 / h)) + 1)
    slim = inside & (thick < LEAST)
    weight = ndimage.gaussian_filter(ndimage.binary_dilation(slim, iterations=int(round(0.0015 / h))).astype(np.float32), 0.0006 / h)
    return field - np.float32(GROW) * np.minimum(weight, 1)


def strands(field, core, thin, even, h):
    """the grid points of the loose strands: thin, and no wall within RIM"""
    slim = (field < 0) & (core > thin + even)
    if not slim.any():
        return slim
    n = int(np.ceil(BALL / h)); x = np.arange(-n, n + 1) * h
    ball = (x[:, None, None] ** 2 + x[None, :, None] ** 2 + x[None, None, :] ** 2 <= BALL ** 2).astype(np.float32)
    amount = signal.fftconvolve((field < 0).astype(np.float32), ball, mode='same') * h ** 3       # (a thin spot in a thick wall is a wall too)
    thick = 2 * ndimage.maximum_filter(np.where(slim, -field, 0), size=2 * int(round(0.0008 / h)) + 1)
    wall = slim & (amount > SHARE * np.pi * BALL ** 2 * np.maximum(thick, 0.0004))
    return slim & (ndimage.distance_transform_edt(~wall, sampling=h) > RIM) if wall.any() else slim


def tidy(v, f, thin=THIN, pit=PIT, even=EVEN, h=H, groove=None, share=None):
    """-> (vertices, faces, {'taken_off_mm3', 'filled_mm3'}). share: (grid, field) -> the field with the wall between the heart's
    two outlets shared anew (outlets.py). groove: points -> how far inside a groove they lie that is cut into the
    piece (heart_vessels.py, Room.groove), its rims rounded over EDGE"""
    r = int(np.ceil(max(thin, pit) / h)) + 2
    grid = sdf.Grid(v.min(0), v.max(0), h, pad=(r + 3) * h)
    field, _ = sdf.solid_field(grid, v, f, r=r)
    if share is not None:
        field = share(grid, field)
    if groove is not None:                                                       # (cut first, so what is left of a wall beside it is tidied too)
        b = grid.eval(groove, where=field < 0.0010, fill=-1.0); field = np.maximum(field, b)
    field = stiffened(field, h)
    core, near = grown(field, grid, -thin, 1)                                    # the shrunk piece
    loose = strands(field, core, thin, even, h)
    loose = ndimage.binary_dilation(loose, ndimage.generate_binary_structure(3, 3), iterations=2)
    out = np.where(near & loose, np.maximum(field, core - thin - even), field).astype(np.float32)
    off = ((field < 0) & (out > 0)).sum()
    air, near = grown(out, grid, -pit, -1)                                       # the air further than PIT from it
    new = np.where(near, np.minimum(out, pit + even - air), out).astype(np.float32)
    filled = ((out > 0) & (new < 0)).sum()
    if groove is not None:
        new = np.maximum(new, b) + np.float32(0.25 * EDGE) * np.clip(1 - np.abs(new - b) / EDGE, 0, None) ** 2
    w, g = sdf.mesh(new.astype(np.float32), grid)
    w, g, _ = sdf.keep_big(w, g, min_share=0.002)
    return w, g, {'taken_off_mm3': round(float(off) * h ** 3 * 1e9, 1), 'filled_mm3': round(float(filled) * h ** 3 * 1e9, 1)}


if __name__ == '__main__':                                                       # tidy.py IN.npz PIECE OUT.npz: one piece, to look at
    d = np.load(sys.argv[1]); k = sys.argv[2]
    v, f, info = tidy(d[k + '__v'].astype(np.float64), d[k + '__f'].astype(np.int64))
    print(k, len(d[k + '__f']), '->', len(f), 'triangles', info)
    np.savez(sys.argv[3], **{k + '__v': v, k + '__f': f.astype(np.int32)})

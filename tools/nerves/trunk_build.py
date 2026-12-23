"""Trunk nerves: the intercostal nerves 1-11 and the subcostal nerve, both sides (the thorax shows both sides).

The right ones are drawn in their textbook layer by routes_trunk.py and brought clear of the bones by
tools/vessels/planes.py; the left ones are their mirror image, as the ribs and the muscles are."""


def built(za, H):
    out = {}
    for name, d in za.items():
        if name.startswith('built:') and name.endswith('_r'):
            out[name[6:-2] + '_l'] = [[[-x, y, z, r] for x, y, z, r in line] for line in d['lines']]
    return out

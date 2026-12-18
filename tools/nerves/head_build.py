"""Head and neck nerves (the 12 cranial nerves), both sides: lines Z-Anatomy draws that need cutting or naming.

- trigeminal: Z-Anatomy's "Trigeminal nerve (V)" holds two lines: the root (pons to the trigeminal ganglion) and the
  mandibular nerve's trunk (ganglion through the foramen ovale to where it divides); the trunk goes to the mandibular
  nerve's part.
- facial: its lines are named by where they end (Y Hà Nội "12 dây thần kinh sọ" + Kenhub: temporal, zygomatic, buccal,
  marginal mandibular and cervical branches leave inside the parotid gland): temporal = ends above the zygomatic arch,
  zygomatic = ends in front at eye level, buccal = ends in front at mouth level, cervical = goes down behind the jaw,
  marginal mandibular = the main line past the last branch (along the jaw). The rest (the stem from the brainstem
  through the temporal bone) stays the trunk.
- vagus: kept down to the root of the neck (y 1.42 m, the level of the first rib); its course in the thorax and abdomen
  comes with the organs.
- olfactory: bulb and tract (the thick lines) + the olfactory filaments.
"""
import numpy as np

VAGUS_LOW = 1.42


def built(za, H):
    out = {}
    for s in ('r', 'l'):
        L = lambda name: [np.array(l, float) for l in za[f'{name}.{s}']['lines'] if len(l) > 1]
        # trigeminal
        tl = L('Trigeminal nerve (V)')
        root = min(tl, key=lambda a: abs(a[0, 0]))
        trunk = [a for a in tl if a is not root][0]
        out[f'trigeminal_root_{s}'] = [root]
        out[f'mandibular_trunk_{s}'] = [trunk]
        # vagus
        keep = []
        for a in L('Vagus nerve (X)'):
            if a[:, 1].max() < VAGUS_LOW + 0.03:
                continue
            low = np.nonzero(a[:, 1] < VAGUS_LOW)[0]
            keep.append(a[:low[0]] if len(low) else a)
        out[f'vagus_{s}'] = [a for a in keep if len(a) > 1]
        # olfactory
        ol = L('Olfactory nerve (I)')
        out[f'olfactory_bulb_{s}'] = [a for a in ol if a[:, 3].max() > 0.001]
        out[f'olfactory_filaments_{s}'] = [a for a in ol if a[:, 3].max() <= 0.001]
        # facial
        fl = L('Facial nerve (VII)')
        main = max(fl, key=lambda a: np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1).sum())
        groups = {k: [] for k in ('temporal', 'zygomatic', 'buccal', 'marginal_mandibular', 'cervical', 'trunk')}
        cut = 0
        for a in fl:
            if a is main:
                continue
            y, z = a[-1, 1], a[-1, 2]
            if y > 1.595 and z > 0.03:
                k = 'temporal'
            elif z > 0.07 and y >= 1.56:
                k = 'zygomatic'
            elif z > 0.06 and 1.525 <= y < 1.56:
                k = 'buccal'
            elif y < 1.515 and z < 0.03:
                k = 'cervical'
            elif y < 1.525 and z > 0.04:
                k = 'marginal_mandibular'
            else:
                k = 'trunk'
            groups[k].append(a)
            if k in ('temporal', 'zygomatic', 'buccal', 'cervical'):
                d = np.linalg.norm(main[:, :3] - a[0, :3], axis=1)
                if d.min() < 0.004:
                    cut = max(cut, int(np.argmin(d)))
        groups['trunk'].insert(0, main[:cut + 1])
        groups['marginal_mandibular'].insert(0, main[cut:])
        for k, v in groups.items():
            out[f'facial_{k}_{s}'] = v
    return out

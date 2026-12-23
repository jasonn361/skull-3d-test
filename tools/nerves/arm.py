"""Arm nerves (brachial plexus), right side; the left is the mirrored ghost like the arm muscles.
PARTS: part id -> source pieces (as tools/nerves/leg.py). Where the lines run, and what "built:<id>" draws that Z-Anatomy
lacks (the lateral and the medial cord, the median nerve's two roots): routes_arm.py."""

R = lambda n: n + '.r'
PARTS = [
    # the plexus itself: roots, trunks (with their anterior and posterior divisions), cords
    ('nerve.brachial_plexus_roots_r', ['Roots of brachial plexus.r']),
    ('nerve.superior_trunk_r', [R('Superior trunk of brachial plexus'), R('Anterior division of superior trunk of brachial plexus'),
                                R('Posterior division of superior trunk of brachial plexus')]),
    ('nerve.middle_trunk_r', [R('Middle trunk of brachial plexus'), R('Anterior division of middle trunk of brachial plexus'),
                              R('Posterior division of middle trunk of brachial plexus')]),
    ('nerve.inferior_trunk_r', [R('Inferior trunk of brachial plexus'), R('Anterior division of inferior trunk of brachial plexus'),
                                R('Posterior division of inferior trunk of brachial plexus')]),
    ('nerve.lateral_cord_r', ['built:lateral_cord']),
    ('nerve.medial_cord_r', ['built:medial_cord']),
    ('nerve.posterior_cord_r', [R('Posterior cord of brachial plexus')]),
    # supraclavicular branches
    ('nerve.dorsal_scapular_r', [R('Dorsal scapular nerve')]),
    ('nerve.long_thoracic_r', [R('Long thoracic nerve')]),
    ('nerve.subclavian_r', [R('Subclavian nerve')]),
    ('nerve.suprascapular_r', [R('Suprascapular nerve')]),
    # infraclavicular collateral branches
    ('nerve.lateral_pectoral_r', [R('Lateral pectoral nerve')]),
    ('nerve.medial_pectoral_r', [R('Medial pectoral nerve')]),
    ('nerve.upper_subscapular_r', [R('Superior subscapular nerve')]),
    ('nerve.lower_subscapular_r', [R('Inferior subscapular nerve')]),
    ('nerve.thoracodorsal_r', [R('Thoracodorsal nerve')]),
    # terminal branches
    ('nerve.musculocutaneous_r', [R('Musculocutaneous nerve'), R('Lateral antebrachial cutaneous nerve')]),
    ('nerve.median_r', [R('Median nerve'), 'built:median_lateral_root', 'built:median_medial_root', R('Muscular branches of median nerve'),
                        R('Anterior interosseous nerve of forearm'), R('(Communicating branch of median nerve with ulnar nerve)'),
                        R('Palmar branch of median nerve'), R('Common palmar digital branches of median nerve'),
                        R('Proper palmar digital branches of median nerve')]),
    ('nerve.ulnar_r', [R('Ulnar nerve'), R('Muscular branches of ulnar nerve'), R('Palmar branch of ulnar nerve'), R('Dorsal branch of ulnar nerve'),
                       R('Dorsal digital branches of ulnar nerve'), R('Superficial branch of ulnar nerve'), R('Deep branch of ulnar nerve'),
                       R('Common palmar digital branches of ulnar nerve') + '#0,1',    # (its line 2 is line 1 once more)
                       R('Proper palmar digital branches of ulnar nerve')]),
    ('nerve.radial_r', [R('Radial nerve'), R('Muscular branches of radial nerve'), R('Inferior lateral brachial cutaneous nerve'),
                        R('Posterior antebrachial cutaneous nerve'), R('Superficial branch of radial nerve'), R('Dorsal digital branches of radial nerve'),
                        R('Deep branch of radial nerve'), R('Posterior interosseous nerve of forearm')]),
    ('nerve.axillary_r', [R('Axillary nerve'), R('Muscular branches of axillary nerve'), R('Superior lateral brachial cutaneous nerve')]),
    ('nerve.medial_cutaneous_arm_r', [R('Medial brachial cutaneous nerve')]),
    ('nerve.medial_cutaneous_forearm_r', [R('Medial antebrachial cutaneous nerve'), R('Anterior branch of medial antebrachial cutaneous nerve'),
                                          R('Posterior branch of medial antebrachial cutaneous nerve')]),
]

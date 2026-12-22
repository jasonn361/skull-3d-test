"""The heart's own vessels (coronary arteries, cardiac veins), a layer of the thorax region. The meshes are made by
tools/organs/heart_vessels.py into WORK/raw.npz (one part per vessel, its branches in it), which run_all.sh then reuses
(no Blender extract). They lie on the heart, so its chambers take the bones' place in the shading and in the checks."""
PARTS = [     # Z-Anatomy objects; FMA... = BodyParts3D; "built": drawn there, because no source has it
    ('artery.right_coronary', ['Right coronary artery', 'Right inferolateral branch of right coronary artery', 'FMA3840', 'FMA71669', 'built: sinuatrial nodal branch']),
    ('artery.left_coronary', ['Left coronary artery', 'Anterior interventricular artery', 'Circumflex artery of heart', 'Septal branches of anterior interventricular artery', 'FMA3862']),
    ('vein.great_cardiac', ['Great cardiac vein', 'Coronary sinus', 'Inferior vein of left ventricle']),
    ('vein.coronary_sinus', ['Coronary sinus']),
    ('vein.anterior_cardiac', ['????????']),       # (Z-Anatomy leaves this object without a name: the small cardiac vein and the anterior ones)
    ('vein.middle_cardiac', ['Middle cardiac vein']),
    ('vein.small_cardiac', ['????????']),
    ('vein.posterior_of_left_ventricle', ["Inferior vein of left ventricle (//Posterior '')"]),
    ('vein.oblique_of_left_atrium', ['built: oblique vein of left atrium']),
]
BONES = [('models/thorax_organs/organs_{level}.glb', ['organ.right_atrium', 'organ.left_atrium', 'organ.right_ventricle', 'organ.left_ventricle'])]
BUDGET = {'full': 60000, 'medium': 16000, 'low': 6500}      # (full: more than the tubes have, so nothing is thinned out)
MIN = {'full': 200, 'medium': 120, 'low': 60}
SOURCE = ('Z-Anatomy Startup.blend, collection "5: Cardiovascular system" (CC BY-SA 4.0): vessel centre lines and thickness; smaller branches '
          'from BodyParts3D, (c) The Database Center for Life Science (CC BY-SA 2.1 Japan), the same body; tubes rebuilt and laid on the heart '
          '(tools/organs/heart_vessels.py)')

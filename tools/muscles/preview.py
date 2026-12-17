"""Step 5 (optional): preview pictures of the written GLBs on the leg bones (Cycles, orthographic, 1200 px tall).
Run: /tmp/bvenv/bin/python -I tools/muscles/preview.py [OUTDIR] [REPO_ROOT]
Writes OUTDIR/muscles_full_{front,back,medial,lateral}.png and muscles_low_front_back.png"""
import sys, os, math
import bpy
from mathutils import Vector

args = [a for a in sys.argv[1:] if not a.startswith('-')]
OUT = args[0] if len(args) > 0 else '/mnt/project-files/muscles/previews/'
ROOT = args[1] if len(args) > 1 else os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
os.makedirs(OUT, exist_ok=True)


def material(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = 0.6
    return m


def load(path, mat):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    obs = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
    for o in obs:
        o.data.materials.clear(); o.data.materials.append(mat)
        for a in list(o.data.color_attributes): o.data.color_attributes.remove(a)
    return obs


def setup(level):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.cycles.device = 'CPU'
    sc.render.film_transparent = False; sc.view_settings.view_transform = 'Standard'
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.55
    load(os.path.join(ROOT, 'models/lower_limb/lower_limb_full.glb'), material('bone', (0.78, 0.78, 0.76)))
    load(os.path.join(ROOT, f'models/lower_limb_muscles/muscles_{level}.glb'), material('muscle', (0.75, 0.12, 0.10)))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.data.clip_end = 10
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 2.0; sun.data.angle = 0.3
    return sc, cam, sun


# glTF import turns app (x, y, z) into Blender (x, -z, y): anterior = -Y, up = +Z, right leg medial side = +X
VIEWS = {'front': Vector((0, -1, 0)), 'back': Vector((0, 1, 0)), 'medial': Vector((1, 0, 0)), 'lateral': Vector((-1, 0, 0))}
CENTER = Vector((-0.08, 0.0, 0.58)); HEIGHT = 1.22


def shoot(sc, cam, sun, view, path, width):
    d = VIEWS[view]
    cam.location = CENTER + d * 3; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    ld = (d + Vector((0, 0, 0.5)) + d.cross(Vector((0, 0, 1))) * 0.5).normalized()
    sun.rotation_euler = (-ld).to_track_quat('-Z', 'Y').to_euler()
    sc.render.resolution_x = width; sc.render.resolution_y = 1200; sc.render.resolution_percentage = 100
    cam.data.ortho_scale = HEIGHT
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)


sc, cam, sun = setup('full')
for view in VIEWS:
    shoot(sc, cam, sun, view, os.path.join(OUT, f'muscles_full_{view}.png'), 500)
sc, cam, sun = setup('low')
tmp = []
for view in ('front', 'back'):
    p = os.path.join('/tmp', f'_muscles_low_{view}.png'); shoot(sc, cam, sun, view, p, 500); tmp.append(p)
a, b = (bpy.data.images.load(p) for p in tmp)
import numpy as np
pa = np.array(a.pixels[:]).reshape(1200, 500, 4); pb = np.array(b.pixels[:]).reshape(1200, 500, 4)
img = bpy.data.images.new('low', 1000, 1200); img.pixels = np.concatenate([pa, pb], axis=1).ravel().tolist()
img.filepath_raw = os.path.join(OUT, 'muscles_low_front_back.png'); img.file_format = 'PNG'; img.save()
print('done', sorted(os.listdir(OUT)))

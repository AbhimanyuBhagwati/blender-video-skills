"""Product stills and a turntable: one prop on a transparent background, the same camera for every picture,
turned a little each frame, ready for a website, a store page or a 3D spinner.

    blender -b --factory-startup -P turntable.py -- PROP OUT [FRAMES] [QUALITY] [SIZE]
    blender -b --factory-startup -P turntable.py -- laptop turntable 180 still 1200

FRAMES pictures, 360/FRAMES degrees apart (180 → 2 degrees), as OUT/0001.png …, RGBA with soft shadows kept.
PROP is a function of props.py; the screen shows build/screens/desk-laptop (or the phone's) if it exists.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props import *  # noqa: E402,F403
import props  # noqa: E402

a = argv()
name, out = a[0], os.path.abspath(a[1])
count = int(a[2]) if len(a) > 2 else 180
quality = a[3] if len(a) > 3 else 'still'
size = int(a[4]) if len(a) > 4 else 1200

scene = begin(film.SHOTS[0][0])
world('ffffff', .35)                                     # soft light from everywhere, so no side goes black
screen_of = {'laptop': 'desk-laptop', 'phone': 'phone-phone'}.get(name)
folder = os.path.join(BUILD, 'screens', screen_of) if screen_of else None
picture = None
if folder and os.path.isdir(folder):
    files = sorted(os.listdir(folder))
    picture = os.path.join(folder, files[-1]) if files else None
thing = getattr(props, name)(picture=picture) if picture else getattr(props, name)()
spin = empty('turntable')
thing.root.parent = spin

# a shadow catcher: an invisible floor that only keeps the shadows
bpy.ops.mesh.primitive_plane_add(size=4)
catcher = bpy.context.object
catcher.is_shadow_catcher = True

light('key', (-.9, -.9, 1.1), (0, 0, .05), 60., 5600, 1.4)
light('rim', (.7, .9, .8), (0, 0, .05), 40., 7000, .8)
light('fill', (1., -.6, .3), (0, 0, .05), 12., 5200, 1.)

# one camera for all: orthographic, so the product doesn't change size as it turns
low, high = [Vector((1e9,) * 3), Vector((-1e9,) * 3)]
bpy.context.view_layer.update()
for o in scene.objects:
    if o.type == 'MESH' and o is not catcher:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            low, high = Vector(map(min, low, w)), Vector(map(max, high, w))
middle, reach = (low + high) / 2, max((high - low).length / 2, .05)
cam_data = bpy.data.cameras.new('turntable')
cam_data.type, cam_data.ortho_scale = 'ORTHO', reach * 2.3
cam = bpy.data.objects.new('turntable', cam_data)
scene.collection.objects.link(cam)
cam.location = middle + Vector((0, -3, 1.4))
aim(cam, middle)
scene.camera = cam

scene.frame_start, scene.frame_end = 1, count
keys(spin, 'rotation_euler', [(0, (0, 0, 0)), ((count) / film.FPS, (0, 0, 2 * math.pi))], ease='linear')
settings(scene, quality)
scene.render.resolution_x = scene.render.resolution_y = size
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.color_mode = 'RGBA'
scene.render.use_motion_blur = False
scene.render.filepath = out + os.sep + '####'
scene.render.use_overwrite = False
bpy.ops.render.render(animation=True)
print('%s: %d pictures in %s' % (name, count, out))

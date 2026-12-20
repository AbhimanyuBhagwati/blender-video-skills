"""Turns the built scene into pictures. make.py starts Blender with one of these:

    still 2.0,6.5 DIR [PERCENT]                pictures at these seconds
    render FIRST LAST STEP DIR [PERCENT]       frames; those that exist are skipped, so a stopped render goes on
    flights                                    finds the stretches where the camera flies
    ranges LIST.json PART PARTS DIR            renders those stretches again, with motion blur
    save FILE.blend                            the scene, to open in Blender
"""
import sys
import time

from bpy_extras.object_utils import world_to_camera_view as see
from mathutils import Vector

from parts import *


def run(end, name='Tour'):
    """The last line of every tour: end is the film's length in seconds."""
    scene.frame_start, scene.frame_end = 1, frame_no(end)
    finish(name)
    for a, b in zip(sorted(CAPS), sorted(CAPS)[1:]):
        if b[0] < a[1] - .01:
            print('  two captions at once: "%s" and "%s" at %.1f s' % (a[2], b[2], b[0]))
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    if not args or args[0] in ('still', 'list'):
        json.dump({'end': end, 'name': name, 'events': sorted(EVENTS), 'captions': sorted(CAPS), 'said': sorted(SAID)},
                  open(HERE + '/events.json', 'w'), indent=0)
        print('length %.1f s, %d captions, %d sounds' % (end, len(CAPS), len(EVENTS)))
    r = scene.render
    if args[:1] == ['still']:
        r.resolution_percentage = int(args[3]) if len(args) > 3 else 50
        for x in args[1].split(','):
            t = min(float(x), end)
            scene.frame_set(frame_no(t))
            r.filepath = '%s/t%06.2f.png' % (args[2], t)
            began = time.time()
            bpy.ops.render.render(write_still=True)
            print('picture at %.2f s took %.2f s' % (t, time.time() - began))
    elif args[:1] == ['render']:
        scene.frame_start, scene.frame_end, scene.frame_step = int(args[1]), min(int(args[2]), frame_no(end)), int(args[3])
        r.use_overwrite = False
        r.filepath = args[4] + '/f#####'
        r.resolution_percentage = int(args[5]) if len(args) > 5 else 100
        if scene.frame_start <= scene.frame_end:
            bpy.ops.render.render(animation=True)
    elif args[:1] == ['flights']:
        flights(frame_no(end))
    elif args[:1] == ['ranges']:
        r.use_overwrite = False
        r.filepath = args[4] + '/f#####'
        for a, b, _ in json.load(open(args[1])):
            if b - a >= int(args[2]):
                scene.frame_start, scene.frame_end, scene.frame_step = a + int(args[2]), b, int(args[3])
                bpy.ops.render.render(animation=True)
    elif args[:1] == ['save']:
        bpy.ops.wm.save_as_mainfile(filepath=args[1], compress=True)


def flights(last):
    """Writes flights.json: [first frame, last frame, fastest pixels per frame]. Motion blur costs time and only
    shows where the camera moves, so only these frames are rendered with it."""
    for lc in bpy.context.view_layer.layer_collection.children:
        lc.exclude = not lc.name.startswith('Camera')      # only the camera matters here, so this is quick
    pts, speed, out = None, {}, []
    for f in range(1, last + 1):
        scene.frame_set(f)
        if pts:
            speed[f - 1] = max(math.hypot((see(scene, cam_o, p).x - x) * 1920, (see(scene, cam_o, p).y - y) * 1080) for p, x, y in pts)
        c, half = rig.o.matrix_world.translation, cam_o.location.z * .3
        corners = [c + Vector((i * half, j * half * .5625, 0)) for i in (-1, 1) for j in (-1, 1)]
        pts = [(p, see(scene, cam_o, p).x, see(scene, cam_o, p).y) for p in corners]
    for f, v in sorted(speed.items()):
        if v > 1.5:
            if out and f - out[-1][1] <= 6:
                out[-1][1:] = [f + 1, max(out[-1][2], v)]
            else:
                out.append([f, f + 1, v])
    json.dump(out, open(HERE + '/flights.json', 'w'))
    print('camera flights: %d, frames in them: %d' % (len(out), sum(b - a + 1 for a, b, _ in out)))

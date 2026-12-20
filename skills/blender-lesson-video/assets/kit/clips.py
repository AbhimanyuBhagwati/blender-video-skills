"""3D clips for lessons, rendered once by Blender and played by the lesson as pictures; and the robot teacher.

    blender -b --factory-startup -P clips.py -- NAME                    every picture of a clip (those made are kept)
    blender -b --factory-startup -P clips.py -- NAME still 0,120 OUT%.png   single pictures, to check while building

python3 make.py clips runs these for you. A clip is a function that builds its scene once and returns f(t), which
moves everything to picture t (0, 1, 2, …): nothing is keyframed, so a clip is easy to reason about. Points you
store in A (A['ball'] = a position) are written for every picture to build/clips/NAME.labels.json, as fractions
of the picture, so the lesson can put words exactly next to them. Light, flat colours, soft shadows: a clean
look that stays readable under labels. Rendered with EEVEE at 1920 x 1080.
"""
import json
import math
import pathlib
import random
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = pathlib.Path(__file__).resolve().parent
OUT = HERE / 'build' / 'clips'
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['robot']
NAME = ARGS[0]

BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = '#257de0 #f47230 #00b894 #f2a600 #ee7fac #0a8f1e #6a4ce2 #dc3c3d'.split()
INK, GREY, PALE, WHITE, MUTED = '#16181d', '#a9b1bc', '#dfe3e9', '#ffffff', '#5b616b'


def lin(h):
    return tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1.,)


# Times in clips are pictures (30 a second), not seconds.
def ease(x):
    x = min(1, max(0, x))
    return x * x * (3 - 2 * x)


def ramp(t, a, d=20):
    """0 before picture a, then up to 1 over d pictures."""
    return ease((t - a) / d)


def pop(t, a, d=14):
    """Grows from nothing at picture a with a small overshoot: for vis()."""
    x = min(1, max(0, (t - a) / d))
    return 0 if x <= 0 else 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


def mix(a, b, k):
    return tuple(x + (y - x) * k for x, y in zip(a, b)) if isinstance(a, (tuple, list)) else a + (b - a) * k


# ── the scene ────────────────────────────────────────────────────────────────
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
S.render.engine = 'BLENDER_EEVEE'
S.render.resolution_x, S.render.resolution_y, S.render.resolution_percentage = 1920, 1080, 100
S.eevee.taa_render_samples = 24
S.view_settings.view_transform = 'Standard'
S.render.use_persistent_data = True

world = bpy.data.worlds.new('world')
S.world = world
nt = world.node_tree
light_bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
light_bg.inputs[0].default_value, light_bg.inputs[1].default_value = lin('#eef1f5'), .66
sky = nt.nodes.new('ShaderNodeBackground')                      # what the camera sees behind everything
sky.inputs[0].default_value = lin('#f7f9fc')
ray, both = nt.nodes.new('ShaderNodeLightPath'), nt.nodes.new('ShaderNodeMixShader')
nt.links.new(ray.outputs['Is Camera Ray'], both.inputs[0])
nt.links.new(light_bg.outputs[0], both.inputs[1])
nt.links.new(sky.outputs[0], both.inputs[2])
nt.links.new(both.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_WORLD').inputs[0])


def material(name, rough, emit=0.):
    """Takes its colour from the object (o.color), so one material serves every colour."""
    m = bpy.data.materials.new(name)
    t = m.node_tree
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED')
    info = t.nodes.new('ShaderNodeObjectInfo')
    t.links.new(info.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if emit:
        t.links.new(info.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit
        b.inputs['Base Color'].default_value = (0, 0, 0, 1)
    return m


MATTE, INKM, GLOW = material('matte', .55), material('ink', .9), material('glow', .5, .9)


def sun(rot, power, size, shadow=True):
    s = bpy.data.lights.new('sun', 'SUN')
    s.energy, s.angle, s.use_shadow = power, size, shadow
    o = bpy.data.objects.new('sun', s)
    o.rotation_euler = rot
    S.collection.objects.link(o)


sun((math.radians(48), math.radians(14), math.radians(28)), 2.3, .25)
sun((math.radians(62), 0, math.radians(-50)), .5, .5, False)
cam = bpy.data.objects.new('camera', bpy.data.cameras.new('camera'))
S.collection.objects.link(cam)
S.camera = cam
cam.data.clip_end = 400
FONT = bpy.data.fonts.load(str(pathlib.Path(bpy.utils.system_resource('DATAFILES', path='fonts')) / 'Inter.woff2'))
A = {}                    # named points, for labels
CLIP = {}
_mesh = {}


def clip(name, pictures):
    """Registers a clip: @clip('valley', 240)."""
    def take(f):
        CLIP[name] = (f, pictures)
        return f
    return take


# ── things ───────────────────────────────────────────────────────────────────
def add(o, loc, color, mat=MATTE, parent=None):
    S.collection.objects.link(o)
    o.location, o.color, o.parent = loc, lin(color), parent
    if o.data is not None and hasattr(o.data, 'materials') and not len(o.data.materials):
        o.data.materials.append(mat)
    return o


def mesh(key, make):
    """One mesh for all objects of the same shape and size: building many things stays fast."""
    if key not in _mesh:
        make()
        o = bpy.context.object
        _mesh[key] = o.data
        bpy.data.objects.remove(o)
    return _mesh[key]


def box(size, loc, color, parent=None, r=.08, mat=MATTE):
    """A box with rounded edges (r), standing around loc."""
    def make():
        bpy.ops.mesh.primitive_cube_add(size=1)
        o = bpy.context.object
        o.scale = size
        bpy.ops.object.transform_apply(scale=True)
        if r:
            bpy.ops.object.shade_smooth()
            m = o.modifiers.new('round', 'BEVEL')
            m.width, m.segments, m.harden_normals = min(r, min(size) * .48), 5, True
            bpy.ops.object.modifier_apply(modifier='round')
    return add(bpy.data.objects.new('box', mesh(('box', tuple(size), r), make)), loc, color, mat, parent)


def ball(rad, loc, color, parent=None, mat=MATTE, seg=28):
    def make():
        bpy.ops.mesh.primitive_uv_sphere_add(radius=rad, segments=seg, ring_count=seg // 2)
        bpy.ops.object.shade_smooth()
    return add(bpy.data.objects.new('ball', mesh(('ball', rad, seg), make)), loc, color, mat, parent)


def disc(rad, h, loc, color, parent=None):
    def make():
        bpy.ops.mesh.primitive_cylinder_add(radius=rad, depth=h, vertices=96)
        o = bpy.context.object
        bpy.ops.object.shade_smooth()
        m = o.modifiers.new('round', 'BEVEL')
        m.width, m.segments, m.limit_method, m.harden_normals = min(.12, h * .4), 4, 'ANGLE', True
        bpy.ops.object.modifier_apply(modifier='round')
    return add(bpy.data.objects.new('disc', mesh(('disc', rad, h), make)), loc, color, MATTE, parent)


def text(body, loc, size=.6, color=INK, align='CENTER', parent=None, depth=.02):
    """Letters standing up, facing the camera's side (-y)."""
    d = bpy.data.curves.new('text', 'FONT')
    d.body, d.font, d.size, d.align_x, d.align_y, d.extrude = body, FONT, size, align, 'CENTER', depth
    o = bpy.data.objects.new('text', d)
    o.rotation_euler = (math.pi / 2, 0, 0)
    return add(o, loc, color, INKM, parent)


def empty(loc, parent=None):
    o = bpy.data.objects.new('empty', None)
    S.collection.objects.link(o)
    o.location, o.parent = loc, parent
    return o


def span(o, a, b, r, k=1.):
    """Stretches a rod (made 1 long) from a towards b, k of the way."""
    a, b = Vector(a), Vector(b)
    b = a + (b - a) * k
    d = b - a
    o.location = (a + b) / 2
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = d.to_track_quat('Z', 'Y')
    o.scale = (max(r, 1e-4), max(r, 1e-4), max(d.length, 1e-4))


def rod(a, b, r, color, mat=MATTE):
    def make():
        bpy.ops.mesh.primitive_cylinder_add(radius=1, depth=1, vertices=14)
        bpy.ops.object.shade_smooth()
    o = add(bpy.data.objects.new('rod', mesh(('rod',), make)), (0, 0, 0), color, mat)
    span(o, a, b, r)
    return o


def arrow(a, b, r, color):
    return rod(a, b, r, color), ball(r * 2.6, b, color)


def set_arrow(p, a, b, r, k=1.):
    e = Vector(a) + (Vector(b) - Vector(a)) * k
    span(p[0], a, e, r if k > .01 else 0)
    p[1].location = e
    p[1].scale = (1 if k > .01 else 1e-4,) * 3


def vis(o, k):
    """Shows an object at this size (0: gone). With pop() things appear with a small bounce."""
    o.scale = (max(k, 1e-4),) * 3


def tint(o, c):
    o.color = lin(c) if isinstance(c, str) else c


def floor(color='#dfe8f5', rad=11, loc=(0, 0, -.2)):
    """A pale ground and a round, coloured stage on it."""
    box((600, 300, .2), (0, 60, -.5), '#f1f4f8', None, 0)
    disc(rad, .4, loc, color)


def look(loc, at, lens=42):
    cam.location = loc
    cam.rotation_euler = (Vector(at) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens


# ── the teacher ──────────────────────────────────────────────────────────────
class Robot:
    """A friendly robot: a head with a screen for a face, a body and two arms."""

    def __init__(s, loc, color=BLUE):
        s.root = empty(loc)
        s.body = box((1.5, 1.1, 1.5), (0, 0, 1.25), WHITE, s.root, .42)
        box((.62, .06, .3), (0, -.56, 1.35), color, s.root, .1)
        s.head = empty((0, 0, 2.35), s.root)
        box((2.1, 1.5, 1.5), (0, 0, .55), WHITE, s.head, .5)
        box((1.66, .16, 1.04), (0, -.72, .55), INK, s.head, .22)
        s.eye = [ball(.17, (x, -.82, .68), '#8fe3ff', s.head, GLOW) for x in (-.38, .38)]
        s.mouth = box((.5, .05, .1), (0, -.83, .28), '#8fe3ff', s.head, .04, GLOW)
        box((.07, .07, .4), (0, 0, 1.45), GREY, s.head, .02)
        ball(.14, (0, 0, 1.7), color, s.head)
        s.arm = [empty((x, -.05, 1.65), s.root) for x in (-.9, .9)]
        for a in s.arm:
            box((.3, .3, .95), (0, 0, -.42), PALE, a, .14)
            ball(.2, (0, 0, -.95), color, a)


POSES = ['rest', 'wave1', 'wave2', 'point', 'think']


@clip('robot', len(POSES) * 2 * 5)
def robot():
    """50 transparent pictures: 5 poses x eyes open or shut x 5 mouth openings. The lesson picks one per moment."""
    S.render.film_transparent = True
    S.render.resolution_x = S.render.resolution_y = 640
    r = Robot((0, 0, 0))

    def f(t):
        p, shut, mouth = POSES[t // 10], t // 5 % 2, (t % 5) / 4
        r.head.rotation_euler = (0, .1 if p == 'think' else 0, .3 if p == 'point' else -.25 if p == 'think' else 0)
        for e in r.eye:
            e.scale = (1, .35, .12 if shut else 1)
        r.mouth.scale = (1 - .25 * mouth, 1, .6 + 2.1 * mouth)
        r.arm[0].rotation_euler = (0, .3, 0)
        r.arm[1].rotation_euler = ((0, -2.4 + (.3 if p == 'wave2' else -.1), 0) if p.startswith('wave') else
                                   (-1.1, -1.1, 0) if p == 'point' else (-1.9, .35, 0) if p == 'think' else (0, -.3, 0))
        look((0, -12, 2.4), (0, 0, 2.1), 62)
    return f


# ── the demo's clip: a ball walking downhill on an error landscape ───────────
@clip('valley', 240)
def valley():
    height = lambda x, y: .16 * x * x + .34 * y * y + .55 * math.sin(1.25 * x + .4) * math.cos(.9 * y) + .9
    n, size = 60, 5.2
    V = [((i / n * 2 - 1) * size, (j / n * 2 - 1) * size * .7) for j in range(n + 1) for i in range(n + 1)]
    V = [(x, y, height(x, y) * .42) for x, y in V]
    m = bpy.data.meshes.new('valley')
    m.from_pydata(V, [], [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)])
    for p in m.polygons:
        p.use_smooth = True
    box((600, 300, .2), (0, 60, -.6), '#f1f4f8', None, 0)
    add(bpy.data.objects.new('valley', m), (0, 0, 0), '#9db9f0')
    Z = lambda x, y: height(x, y) * .42 + .006
    for j in range(0, n + 1, 5):                       # a grid on the surface, so its shape reads
        for i in range(n):
            rod(V[j * (n + 1) + i], V[j * (n + 1) + i + 1], .009, '#6f92d8')
    for i in range(0, n + 1, 5):
        for j in range(n):
            rod(V[j * (n + 1) + i], V[(j + 1) * (n + 1) + i], .009, '#6f92d8')
    path = [(4.3, 2.9)]                                 # gradient descent: each step goes against the slope
    for _ in range(11):
        x, y = path[-1]
        e = 1e-3
        gx, gy = (height(x + e, y) - height(x - e, y)) / 2 / e, (height(x, y + e) - height(x, y - e)) / 2 / e
        path.append((x - .42 * gx, y - .42 * gy))
    P = [Vector((x, y, Z(x, y) + .2)) for x, y in path]
    b = ball(.2, P[0], ORANGE)
    trail = [ball(.085, p, ORANGE) for p in P]
    arrows = [arrow(a, a + (q - a) * .9, .035, RED) for a, q in zip(P, P[1:])]

    def f(t):
        u = max(0, min(len(P) - 1.001, (t - 50) / 14))
        i = int(u)
        b.location = P[i].lerp(P[i + 1], ease(u - i))
        vis(b, pop(t, 5))
        for j, d in enumerate(trail):
            vis(d, 1 if u > j + .3 else 0)
        for j, q in enumerate(arrows):
            set_arrow(q, P[j], P[j] + (P[j + 1] - P[j]) * .95, .035, (ramp(t, 24, 18) if j == 0 else 0) * (1 - ramp(t, 64, 8)))
        A.update(ball=b.location + Vector((0, 0, .45)), start=P[0] + Vector((0, 0, .5)), end=P[-1] + Vector((0, 0, .6)))
        g = math.radians(24 - t * .05)
        look((15 * math.sin(g), -15 * math.cos(g), 12.5), (0, 0, 1.2), 44)
    return f


# ── rendering ────────────────────────────────────────────────────────────────
def anchors():
    bpy.context.view_layer.update()
    out = {}
    for k, v in A.items():
        p = world_to_camera_view(S, cam, Vector(v))
        out[k] = [round(p.x, 4), round(1 - p.y, 4)]
    return out


if NAME not in CLIP:
    sys.exit('no clip called %s; there are: %s' % (NAME, ', '.join(CLIP)))
f = CLIP[NAME][0]()
count = CLIP[NAME][1]
folder = OUT / NAME
folder.mkdir(parents=True, exist_ok=True)
png = NAME == 'robot'
S.render.image_settings.media_type = 'IMAGE'
S.render.image_settings.file_format = 'PNG' if png else 'JPEG'
S.render.image_settings.color_mode = 'RGBA' if png else 'RGB'
if not png:
    S.render.image_settings.quality = 93
if len(ARGS) > 1 and ARGS[1] == 'still':
    for t in ARGS[2].split(','):
        f(int(t))
        S.render.filepath = ARGS[3].replace('%', t)
        bpy.ops.render.render(write_still=True)
else:
    marks = {}
    for t in range(count):                             # the labels' places, for every picture: cheap
        f(t)
        marks[t] = anchors()
    (OUT / ('%s.labels.json' % NAME)).write_text(json.dumps(marks))
    for t in range(count):
        p = folder / ('%04d.%s' % (t, 'png' if png else 'jpg'))
        if not p.exists():
            f(t)
            S.render.filepath = str(p)
            bpy.ops.render.render(write_still=True)
    print('%s: %d pictures' % (NAME, count))

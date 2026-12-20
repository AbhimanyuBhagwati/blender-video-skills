"""Blender helpers for a product film: materials, rounded shapes, lights, a camera that glides, keys in
seconds, and the render settings. Shot scripts start with  from studio import *  and call begin(name) first.

Units are metres and real sizes, so light, depth of field and motion behave like a real camera's.
Times are seconds from the shot's first beat (film.py); a shot already shows during its dissolve (t < 0).
"""
import json
import math
import os
import sys
import zlib

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402

BUILD = os.path.join(HERE, 'build')
r = math.radians
SHOT = {'name': None}
CUES = []


def argv():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


# ── the shot ─────────────────────────────────────────────────────────────────
def begin(name):
    """An empty scene for this shot, with its frame range. Returns the scene."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = name
    SHOT['name'] = name
    del CUES[:]
    scene.render.fps = film.FPS
    scene.frame_start, scene.frame_end = 1, film.frames(name)
    scene.unit_settings.system = 'METRIC'
    return scene


def f(t):
    """The shot's picture number for t seconds after its first beat."""
    return film.local(SHOT['name'], t)


def end_time():
    """The last moment of this shot, in seconds after its first beat."""
    return (film.frames(SHOT['name']) - 1) / film.FPS - film.lead(SHOT['name']) / film.FPS


def cue(t, sound, side=0., loud=1.):
    """A sound at this moment: sound.py knows sweep, open, close, wake, chime, glint, whoosh, swish, click, tick, key, type, pop, ding, good, boom, rise."""
    CUES.append((round(film.seconds(SHOT['name'], t), 3), sound, side, loud))


def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def empty(name, at=(0, 0, 0), turn=0., parent=None):
    o = link(bpy.data.objects.new(name, None), parent)
    o.location, o.rotation_euler.z = at, r(turn)
    o.empty_display_size = .05
    return o


# ── colours and materials ────────────────────────────────────────────────────
def lin(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def colour(c):
    """'ff8800' or (r, g, b) in 0…1 display values → the linear colour Blender wants."""
    if isinstance(c, str):
        c = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(lin(v) for v in c[:3])


def kelvin(t):
    """The colour of light of this temperature: 2700 a warm bulb, 4000 the moon, 5600 daylight, 7500 shade."""
    t /= 100
    red = 1. if t <= 66 else min(1, max(0, 329.7 * (t - 60) ** -.1332 / 255))
    green = min(1, max(0, (99.47 * math.log(t) - 161.12) / 255)) if t <= 66 else min(1, max(0, 288.12 * (t - 60) ** -.0755 / 255))
    blue = 1. if t >= 66 else 0. if t <= 19 else min(1, max(0, (138.52 * math.log(t - 10) - 305.04) / 255))
    return tuple(lin(c) for c in (red, green, blue))


class Shader:
    """Terse node building. Values are sockets (linked) or plain numbers and tuples (set)."""

    def __init__(self, m):
        self.tree = m.node_tree if hasattr(m, 'node_tree') else m

    def set(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        elif value is not None:
            if isinstance(value, tuple) and len(value) == 3 and hasattr(socket.default_value, '__len__') and len(socket.default_value) == 4:
                value = (*value, 1)
            socket.default_value = value

    def node(self, kind, inputs=None, **props):
        n = self.tree.nodes.new(kind)
        for k, v in props.items():
            setattr(n, k, v)
        for k, v in (inputs or {}).items():
            self.set(n.inputs[k], v)
        return n

    def math(self, op, a, b=0., clamp=False):
        n = self.node('ShaderNodeMath', operation=op, use_clamp=clamp)
        self.set(n.inputs[0], a)
        self.set(n.inputs[1], b)
        return n.outputs[0]

    def add(self, a, b):
        return self.math('ADD', a, b)

    def mul(self, a, b):
        return self.math('MULTIPLY', a, b)

    def sub(self, a, b):
        return self.math('SUBTRACT', a, b)

    def xyz(self, v):
        n = self.node('ShaderNodeSeparateXYZ', {'Vector': v})
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def vec(self, op, a, b=None, scale=None):
        n = self.node('ShaderNodeVectorMath', operation=op)
        self.set(n.inputs[0], a)
        if b is not None:
            self.set(n.inputs[1], b)
        if scale is not None:
            self.set(n.inputs['Scale'], scale)
        return n.outputs['Value' if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE') else 'Vector']

    def mix(self, k, a, b, blend='MIX'):
        n = self.node('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        for s, v in (('Factor', k), ('A', a), ('B', b)):
            self.set(n.inputs[s], v)
        return n.outputs['Result']

    def remap(self, v, a, b, c=0., d=1., smooth=False):
        n = self.node('ShaderNodeMapRange', {'Value': v, 'From Min': a, 'From Max': b, 'To Min': c, 'To Max': d},
                      clamp=True, interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR')
        return n.outputs['Result']

    def noise(self, v, scale, detail=4., rough=.5):
        return self.node('ShaderNodeTexNoise', {'Vector': v, 'Scale': scale, 'Detail': detail, 'Roughness': rough}).outputs['Fac']

    def coords(self, kind='Object'):
        return self.node('ShaderNodeTexCoord').outputs[kind]

    def bsdf(self, m):
        return m.node_tree.nodes['Principled BSDF']

    def output(self, shader, volume=None):
        out = self.tree.nodes.get('Material Output') or self.tree.nodes.new('ShaderNodeOutputMaterial')
        if shader is not None:
            self.tree.links.new(shader, out.inputs['Surface'])
        if volume is not None:
            self.tree.links.new(volume, out.inputs['Volume'])


_mats = {}


def material(name, col='cccccc', rough=.5, metal=0., **inputs):
    """A Principled material. Other inputs by name with _ for spaces: Coat_Weight=.5, Sheen_Weight=.3, …"""
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*colour(col), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in inputs.items():
        socket = b.inputs[k.replace('_', ' ')]
        socket.default_value = (*colour(v), 1) if isinstance(v, str) else v
    return m


def shared(name, make):
    """One material for every object that asks for it by this name."""
    if name not in _mats:
        _mats[name] = make()
    return _mats[name]


def bump(m, scale=600., strength=.05, distance=.0005, coords='Object'):
    """A fine surface texture (sand blasted metal, matte plastic, plaster): noise into the normal."""
    sh = Shader(m)
    b = sh.bsdf(m)
    n = sh.noise(sh.coords(coords), scale, 6., .6)
    sh.set(b.inputs['Normal'], sh.node('ShaderNodeBump', {'Height': n, 'Strength': strength, 'Distance': distance}).outputs[0])
    return m


def aluminium(col='c9ccd2', rough=.3):
    """Bead-blasted aluminium, as laptops are made of."""
    return bump(material('aluminium ' + col, col, rough, 1., Anisotropic=.0), 2400., .04, .0002)


def anodised(col='2b2c30', rough=.38):
    return bump(material('anodised ' + col, col, rough, .9), 2400., .03, .0002)


def glass(col='050506', rough=.02):
    """The black glass in front of a screen."""
    return material('glass ' + col, col, rough, 0., IOR=1.52, Coat_Weight=.3, Coat_Roughness=.02)


def plastic(col='1a1b1e', rough=.45):
    return bump(material('plastic ' + col, col, rough), 900., .05, .0003)


def ceramic(col='e8e2d6'):
    return material('ceramic ' + col, col, .18, Coat_Weight=.6, Coat_Roughness=.05, Subsurface_Weight=.05)


def paper(col='efe9dc'):
    return bump(material('paper ' + col, col, .8, Sheen_Weight=.2), 900., .03, .0003)


def fabric(col='6b4d3a'):
    return bump(material('fabric ' + col, col, .9, Sheen_Weight=.6, Sheen_Roughness=.4), 1200., .15, .0006)


def plaster(col='b7aea2'):
    return bump(material('plaster ' + col, col, .92), 45., .25, .003)


def wood(light='7a5236', dark='4a2f1d', scale=1.):
    """Oiled wood with its grain along x, from noise: no image needed."""
    m = material('wood ' + light, light, .45, Coat_Weight=.2, Coat_Roughness=.3)
    sh = Shader(m)
    b = sh.bsdf(m)
    p = sh.vec('MULTIPLY', sh.coords('Object'), (.6 / scale, 9. / scale, 9. / scale))
    warp = sh.node('ShaderNodeTexNoise', {'Vector': p, 'Scale': 1.6, 'Detail': 4., 'Roughness': .55}).outputs['Color']
    grain = sh.node('ShaderNodeTexWave', {'Vector': sh.vec('ADD', p, sh.vec('SCALE', warp, scale=1.4)), 'Scale': 1.3, 'Distortion': 6.,
                                          'Detail': 6., 'Detail Roughness': .7}, wave_type='BANDS', bands_direction='Y').outputs['Fac']
    fine = sh.noise(sh.vec('MULTIPLY', sh.coords('Object'), (4. / scale, 260. / scale, 260. / scale)), 1., 3.)
    patches = sh.noise(sh.vec('MULTIPLY', sh.coords('Object'), (2. / scale, 3. / scale, 3. / scale)), 1., 2.)
    k = sh.add(sh.add(sh.mul(grain, .45), sh.mul(fine, .3)), sh.mul(patches, .25))
    sh.set(b.inputs['Base Color'], sh.mix(sh.remap(k, .25, .85), (*colour(dark), 1), (*colour(light), 1)))
    sh.set(b.inputs['Roughness'], sh.remap(k, 0., 1., .5, .36))
    sh.set(b.inputs['Normal'], sh.node('ShaderNodeBump', {'Height': fine, 'Strength': .05, 'Distance': .0004}).outputs[0])
    return m


def holes(base, scale=900., size=.32):
    """A speaker grille: tiny dark holes punched into a material."""
    sh = Shader(base)
    b = sh.bsdf(base)
    d = sh.node('ShaderNodeTexVoronoi', {'Vector': sh.coords('Object'), 'Scale': scale, 'Randomness': 0.}).outputs['Distance']
    k = sh.remap(d, size * .8, size)
    sh.set(b.inputs['Base Color'], sh.mix(k, (.003, .003, .003, 1), b.inputs['Base Color'].default_value[:]))
    return base


def glow(col='ffffff', strength=4.):
    """Light only: an LED, a bulb, the city outside."""
    m = bpy.data.materials.new('glow ' + str(col))
    sh = Shader(m)
    m.node_tree.nodes.remove(sh.bsdf(m))
    sh.output(sh.node('ShaderNodeEmission', {'Color': (*(kelvin(col) if isinstance(col, (int, float)) else colour(col)), 1),
                                             'Strength': strength}).outputs[0])
    return m


def screen(picture=None, level=1., name='screen'):
    """A display: black glass that shows a picture (a PNG, or a folder of numbered PNGs that plays with the shot).
    Its brightness follows on(m) (0 off … 1 on): keys(on(m), 'default_value', [(t, 0), (t + .4, 1)])."""
    m = material(name, '010101', .06, Coat_Weight=.4, Coat_Roughness=.02, Specular_IOR_Level=.5)
    sh = Shader(m)
    b = sh.bsdf(m)
    on = sh.node('ShaderNodeValue', name='on', label='on')
    on.outputs[0].default_value = 1.
    picture = picture or os.path.join(BUILD, 'screens', 'none.png')
    tex = sh.node('ShaderNodeTexImage', interpolation='Cubic', extension='EXTEND')
    if os.path.isdir(picture):
        files = sorted(p for p in os.listdir(picture) if p.endswith('.png'))
        img = bpy.data.images.load(os.path.join(picture, files[0]))
        img.source = 'SEQUENCE'
        tex.image = img
        u = tex.image_user
        u.frame_duration, u.frame_start, u.frame_offset = len(files), 1, int(files[0][:-4]) - 1
        u.use_auto_refresh, u.use_cyclic = True, False
    elif os.path.exists(picture):
        tex.image = bpy.data.images.load(picture)
    else:
        tex = None
    sh.set(b.inputs['Emission Color'], tex.outputs['Color'] if tex else (.02, .02, .03, 1))
    sh.set(b.inputs['Emission Strength'], sh.mul(on.outputs[0], level * 3.))
    return m


def on(m):
    """The brightness of a screen or a glow, 0 to 1, to key: keys(on(m), 'default_value', [(0, 0), (.5, 1)])."""
    return m.node_tree.nodes['on'].outputs[0]


# ── shapes ───────────────────────────────────────────────────────────────────
def rounded(w, d, rad, seg=8):
    """The corners of a w × d rectangle with round corners, around its middle, anticlockwise."""
    rad = min(rad, w / 2 - 1e-5, d / 2 - 1e-5)
    pts = []
    for cx, cy, a0 in ((w / 2 - rad, -d / 2 + rad, -90), (w / 2 - rad, d / 2 - rad, 0), (-w / 2 + rad, d / 2 - rad, 90), (-w / 2 + rad, -d / 2 + rad, 180)):
        for i in range(seg + 1):
            a = r(a0 + 90 * i / seg)
            pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    return pts


def mesh_object(name, bm, mat, parent, at, smooth=True):
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if smooth:
        mesh.shade_smooth()
    if mat is not None:
        mesh.materials.append(mat)
    o = link(bpy.data.objects.new(name, mesh), parent)
    o.location = at
    return o


def slab(name, w, d, h, rad=0., mat=None, at=(0, 0, 0), parent=None, bevel=.001, segments=3, seg=8):
    """A rounded box standing on z = 0: a phone, a laptop's body, a key. bevel rounds its top and bottom edges."""
    bm = bmesh.new()
    face = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in rounded(w, d, rad, seg)])
    up = bmesh.ops.extrude_face_region(bm, geom=[face])
    bmesh.ops.translate(bm, vec=(0, 0, h), verts=[v for v in up['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_object(name, bm, mat, parent, at)
    if bevel > 0:
        b = o.modifiers.new('round edges', 'BEVEL')
        b.width, b.segments, b.limit_method, b.angle_limit = min(bevel, h / 2.05), segments, 'ANGLE', r(35)
    o.modifiers.new('normals', 'WEIGHTED_NORMAL').keep_sharp = True
    return o


def plate(name, w, d, rad=0., mat=None, at=(0, 0, 0), parent=None, down=False, seg=8, top=1.):
    """A flat rounded rectangle facing up (down=True: facing down), with its picture mapped across it.
    top=-1 turns the picture upside down (for a laptop's lid, whose top is at -y while it is closed)."""
    bm = bmesh.new()
    pts = rounded(w, d, rad, seg)
    face = bm.faces.new([bm.verts.new((x, y, 0)) for x, y in (pts[::-1] if down else pts)])
    uv = bm.loops.layers.uv.new('UVMap')
    for loop in face.loops:
        x, y, _ = loop.vert.co
        loop[uv].uv = (x / w + .5, top * y / d + .5)
    return mesh_object(name, bm, mat, parent, at, smooth=False)


def lathe(name, profile, mat=None, at=(0, 0, 0), parent=None, seg=64):
    """Turned like a vase: profile is [(radius, height), …] from the bottom up."""
    bm = bmesh.new()
    rings = [[bm.verts.new((rad * math.cos(2 * math.pi * i / seg), rad * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)]
             for rad, z in profile]
    for a, b in zip(rings, rings[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(rings[0][::-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh_object(name, bm, mat, parent, at)
    o.modifiers.new('normals', 'WEIGHTED_NORMAL').keep_sharp = True
    return o


def cylinder(name, rad, h, mat=None, at=(0, 0, 0), parent=None, axis='Z', seg=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=rad, depth=h, location=(0, 0, 0))
    o = bpy.context.object
    o.name = name
    o.data.transform(Matrix.Rotation(r(90), 4, 'Y' if axis == 'X' else 'X') if axis != 'Z' else Matrix.Identity(4))
    o.data.shade_smooth()
    o.data.set_sharp_from_angle(angle=r(40))
    if mat is not None:
        o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
    o.location = at
    return o


def sphere(name, rad, mat=None, at=(0, 0, 0), parent=None, seg=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=rad, location=(0, 0, 0))
    o = bpy.context.object
    o.name = name
    o.data.shade_smooth()
    if mat is not None:
        o.data.materials.append(mat)
    if parent is not None:
        o.parent = parent
    o.location = at
    return o


def words(name, body, size, mat, at=(0, 0, 0), parent=None, align='CENTER', mono=False, spacing=1.):
    """Letters lying flat, facing up, read along x (key labels, a printed name)."""
    c = bpy.data.curves.new(name, 'FONT')
    c.body, c.size, c.align_x, c.align_y, c.space_character = body, size, align, 'CENTER', spacing
    font = os.path.join(bpy.utils.system_resource('DATAFILES', path='fonts'), 'DejaVuSansMono.woff2' if mono else 'Inter.woff2')
    if os.path.exists(font):
        c.font = bpy.data.fonts.load(font, check_existing=True)
    c.materials.append(mat)
    o = link(bpy.data.objects.new(name, c), parent)
    o.location = at
    return o


def camera_only(o):
    """Seen by the camera, but casts no light or shadow and is not reflected."""
    for k in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'):
        setattr(o, k, False)
    return o


# ── light ────────────────────────────────────────────────────────────────────
def aim(o, target):
    o.rotation_euler = (Vector(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    return o


def light(name, at, target=(0, 0, 0), power=50., col=5600, size=.5, size_y=None, kind='AREA', spread=180., cone=60.,
          shape='RECTANGLE', seen=False, parent=None):
    """A light pointing at target. col: a colour temperature in kelvin, or a hex colour. power: watts.
    Area lights make the soft reflections that show the shape of a product."""
    d = bpy.data.lights.new(name, kind)
    d.energy = power
    d.color = kelvin(col) if isinstance(col, (int, float)) else colour(col)
    if kind == 'AREA':
        d.shape, d.size, d.size_y, d.spread = shape, size, size if size_y is None else size_y, r(spread)
    elif kind == 'SPOT':
        d.spot_size, d.spot_blend, d.shadow_soft_size = r(cone), .5, size
    elif kind == 'POINT':
        d.shadow_soft_size = size
    o = link(bpy.data.objects.new(name, d), parent)
    o.location = at
    o.visible_camera = seen
    return aim(o, target)


def world(col='000000', strength=1.):
    w = bpy.data.worlds.new('world')
    bpy.context.scene.world = w
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*colour(col), 1)
    bg.inputs['Strength'].default_value = strength
    return w


# ── keys ─────────────────────────────────────────────────────────────────────
def _curves(owner):
    ad = owner.id_data.animation_data
    return ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves if ad and ad.action else []


def keys(owner, path, pairs, index=-1, ease='smooth'):
    """Keys owner.path at these (seconds, value) pairs. ease: smooth, linear, or hold (jumps)."""
    for t, v in pairs:
        if index >= 0:
            getattr(owner, path)[index] = v
        else:
            setattr(owner, path, v)
        owner.keyframe_insert(path, index=index, frame=f(t))
    full = owner.path_from_id(path) if owner != owner.id_data else path
    for fc in _curves(owner):
        if fc.data_path == full and (index < 0 or fc.array_index == index):
            for k in fc.keyframe_points:
                k.interpolation = {'smooth': 'BEZIER', 'linear': 'LINEAR', 'hold': 'CONSTANT'}[ease]
                if ease == 'smooth':
                    k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.update()


def every_frame(owner, path, values):
    """Keys owner.path on every picture of the shot from a list (values[0] is picture 1)."""
    for i, v in enumerate(values):
        setattr(owner, path, v)
        owner.keyframe_insert(path, frame=i + 1)
    full = owner.path_from_id(path) if owner != owner.id_data else path
    for fc in _curves(owner):
        if fc.data_path == full:
            for k in fc.keyframe_points:
                k.interpolation = 'LINEAR'


def times():
    """The time of every picture of this shot, in seconds after its first beat."""
    return [(i - film.lead(SHOT['name'])) / film.FPS for i in range(film.frames(SHOT['name']))]


def ease(t, a, b, amount=1.):
    """0 before a, 1 after b, smooth in between (amount 0: constant speed)."""
    u = min(max((t - a) / (b - a), 0.), 1.)
    return (1 - amount) * u + amount * u * u * (3 - 2 * u)


def wobble(owner, path, index, strength, period, seed=0.):
    """A slow random drift of owner.path[index] around its value (a hand-held camera, a flame)."""
    owner.keyframe_insert(path, index=index, frame=1)
    full = owner.path_from_id(path) if owner != owner.id_data else path
    fc = next(c for c in _curves(owner) if c.data_path == full and c.array_index == index)
    m = fc.modifiers.new('NOISE')
    m.blend_type, m.strength, m.scale, m.phase, m.depth = 'REPLACE', strength, period * film.FPS, seed + (zlib.crc32(owner.name.encode()) % 1000) / 10, 1
    return m


# ── camera ───────────────────────────────────────────────────────────────────
def _catmull(points, t):
    """A smooth line through the points (centripetal Catmull-Rom), at t from 0 to 1."""
    p = [Vector(q) for q in points]
    if len(p) == 1:
        return p[0].copy()
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    n = len(p) - 3
    x = min(max(t, 0.), 1.) * n
    i = min(int(x), n - 1)
    u = x - i
    p0, p1, p2, p3 = p[i:i + 4]

    def knot(a, b, k):
        return k + max((b - a).length, 1e-5) ** .5

    t0 = 0.
    t1 = knot(p0, p1, t0)
    t2 = knot(p1, p2, t1)
    t3 = knot(p2, p3, t2)
    tt = t1 + (t2 - t1) * u
    a1 = (t1 - tt) / (t1 - t0) * p0 + (tt - t0) / (t1 - t0) * p1
    a2 = (t2 - tt) / (t2 - t1) * p1 + (tt - t1) / (t2 - t1) * p2
    a3 = (t3 - tt) / (t3 - t2) * p2 + (tt - t2) / (t3 - t2) * p3
    b1 = (t2 - tt) / (t2 - t0) * a1 + (tt - t0) / (t2 - t0) * a2
    b2 = (t3 - tt) / (t3 - t1) * a2 + (tt - t1) / (t3 - t1) * a3
    return (t2 - tt) / (t2 - t1) * b1 + (tt - t1) / (t2 - t1) * b2


def camera(path, look, lens=35., fstop=None, focus=None, t0=None, t1=None, amount=.6, roll=0., drift=0.):
    """A camera gliding through the points of path while looking at look (one point, or one per stretch), level.
    lens in mm (or a list to zoom through). fstop: depth of field (2.8 shallow … 11 deep), focused on focus
    (default: what it looks at). It moves from t0 to t1 (default: the whole shot), easing in and out by amount.
    drift adds a slight hand-held sway (0.3 is gentle)."""
    scene = bpy.context.scene
    d = bpy.data.cameras.new('camera')
    d.sensor_fit, d.sensor_width, d.clip_start, d.clip_end = 'HORIZONTAL', 36., .005, 500.
    cam = link(bpy.data.objects.new('camera', d))
    scene.camera = cam
    looks = look if isinstance(look[0], (tuple, list, Vector)) else [look]
    lenses = lens if isinstance(lens, (list, tuple)) else [lens]
    focuses = looks if focus is None else focus if isinstance(focus[0], (tuple, list, Vector)) else [focus]
    ts = times()
    t0 = ts[0] if t0 is None else t0
    t1 = ts[-1] if t1 is None else t1
    spots, turns, zooms, dists = [], [], [], []
    for t in ts:
        u = ease(t, t0, t1, amount)
        p, q = _catmull(path, u), _catmull(looks, u)
        v = q - p
        spots.append(p)
        turns.append((math.pi / 2 + math.atan2(v.z, math.hypot(v.x, v.y)), r(roll), math.atan2(-v.x, v.y)))
        zooms.append(_catmull([(x, 0, 0) for x in lenses], u).x)
        dists.append((_catmull(focuses, u) - p).length)
    every_frame(cam, 'location', spots)
    every_frame(cam, 'rotation_euler', turns)
    every_frame(d, 'lens', zooms)
    if fstop:
        d.dof.use_dof, d.dof.aperture_fstop, d.dof.aperture_blades, d.dof.aperture_rotation = True, fstop, 7, r(10)
        every_frame(d.dof, 'focus_distance', dists)
    if drift:
        for i, s in ((0, .0035), (1, .0025), (2, .0018)):
            wobble(cam, 'rotation_euler', i, s * drift, 2.6 + i * .7, i * 17.)
    return cam


# ── pictures ─────────────────────────────────────────────────────────────────
QUALITY = {   # percent of the full size, samples, noise threshold, motion blur
    'draft': dict(size=50, samples=16, least=4, threshold=.05, blur=False),
    'still': dict(size=50, samples=96, least=16, threshold=.02, blur=False),
    'full': dict(size=100, samples=512, least=64, threshold=.006, blur=True),
}


def gpu(scene):
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('METAL', 'OPTIX', 'CUDA', 'HIP', 'ONEAPI'):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                break
        except TypeError:
            continue
    else:
        prefs.compute_device_type = 'NONE'
    for d in prefs.devices:
        d.use = True
    scene.cycles.device = 'GPU' if prefs.compute_device_type != 'NONE' else 'CPU'


def settings(scene, quality='draft', exposure=0., look='AgX - Medium High Contrast'):
    """Cycles, path traced, at the frame size in film.py."""
    q = QUALITY[quality]
    gpu(scene)
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    c.samples, c.adaptive_min_samples, c.adaptive_threshold = q['samples'], q['least'], q['threshold']
    c.use_adaptive_sampling = True
    c.use_denoising, c.denoiser = True, 'OPENIMAGEDENOISE'
    c.denoising_input_passes, c.denoising_prefilter = 'RGB_ALBEDO_NORMAL', 'ACCURATE'
    c.denoising_quality = 'HIGH' if quality == 'full' else 'BALANCED'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces, c.transparent_max_bounces = 12, 6, 6, 8, 16
    c.caustics_reflective = c.caustics_refractive = False
    c.blur_glossy = .5
    c.use_animated_seed = True          # fresh noise every frame: the denoiser's leftovers don't stick to the picture
    rd = scene.render
    rd.resolution_x, rd.resolution_y = film.SIZE
    rd.resolution_percentage = q['size']
    rd.fps = film.FPS
    rd.use_persistent_data = True
    rd.use_motion_blur = q['blur']
    rd.motion_blur_shutter = .5
    rd.film_transparent = False
    v = scene.view_settings
    v.view_transform = 'AgX'
    try:
        v.look = look
    except TypeError:
        v.look = 'None'
    v.exposure = exposure
    rd.dither_intensity = 1.
    rd.image_settings.media_type = 'IMAGE'
    rd.image_settings.file_format = 'PNG'
    rd.image_settings.color_mode = 'RGB'
    rd.image_settings.color_depth = '16'
    rd.image_settings.compression = 15


# ── the making-of passes ─────────────────────────────────────────────────────
def making_pass(scene, kind, albedo_folder=None):
    """The same shot as it was built: wire (its triangles), clay (its shapes in its light), lit (finished; it also
    writes the albedo pass, the surfaces' own colours, into albedo_folder)."""
    if kind == 'clay':
        scene.view_layers[0].material_override = material('clay', 'b5b0a8', .6)
        for o in scene.objects:
            if o.type == 'MESH' and o.active_material and o.active_material.name.startswith(('glow', 'screen')):
                o.hide_render = True
    elif kind == 'wire':
        m = bpy.data.materials.new('wire')
        sh = Shader(m)
        m.node_tree.nodes.remove(sh.bsdf(m))
        edge = sh.node('ShaderNodeWireframe', {'Size': 1.1}, use_pixel_size=True).outputs[0]
        sh.output(sh.node('ShaderNodeEmission', {'Color': sh.mix(edge, (.006, .008, .014, 1), (.5, .68, 1., 1)), 'Strength': 1.}).outputs[0])
        scene.view_layers[0].material_override = m
        for o in scene.objects:
            if o.type == 'LIGHT':
                o.hide_render = True
        world('000000')
    elif kind == 'lit' and albedo_folder:
        os.makedirs(albedo_folder, exist_ok=True)
        scene.view_layers[0].cycles.denoising_store_passes = True
        tree = bpy.data.node_groups.new('Compositing', 'CompositorNodeTree')
        scene.compositing_node_group = tree
        layers = tree.nodes.new('CompositorNodeRLayers')
        out = tree.nodes.new('NodeGroupOutput')
        tree.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
        tree.links.new(layers.outputs['Image'], out.inputs[0])
        node = tree.nodes.new('CompositorNodeOutputFile')
        node.directory = albedo_folder + os.sep
        node.file_name = ''
        node.format.media_type = 'IMAGE'
        node.format.file_format = 'PNG'
        node.format.color_mode = 'RGB'
        node.format.color_depth = '16'
        node.save_as_render = False
        if not node.file_output_items:
            node.file_output_items.new('RGBA', '')
        tree.links.new(layers.outputs['Denoising Albedo'], node.inputs[0])


# ── running a shot ───────────────────────────────────────────────────────────
def run(builders):
    """The end of shots.py. make.py starts Blender with:
        SHOT list                                  builds it, and writes its sounds to build/cues/SHOT.json
        SHOT still 1.5,3 DIR QUALITY               pictures at these seconds
        SHOT render FIRST LAST QUALITY [PASS]      pictures FIRST…LAST into build/QUALITY/SHOT; those made are kept
        SHOT save FILE.blend                       the scene, to open in Blender
    """
    a = argv()
    name, mode = a[0], a[1] if len(a) > 1 else 'list'
    scene = begin(name)
    kind = a[5] if mode == 'render' and len(a) > 5 else 'lit'
    exposure = builders[name](scene, kind) or 0.
    os.makedirs(os.path.join(BUILD, 'cues'), exist_ok=True)
    json.dump(CUES, open(os.path.join(BUILD, 'cues', name + '.json'), 'w'))
    if mode == 'list':
        print('%s: %d objects, %d lights, %d sounds' % (name, len(scene.objects), sum(o.type == 'LIGHT' for o in scene.objects), len(CUES)))
        return
    if mode == 'save':
        bpy.ops.wm.save_as_mainfile(filepath=a[2], compress=True)
        return
    quality = a[4] if len(a) > 4 else 'draft'
    settings(scene, quality, exposure)
    if mode == 'still':
        import time
        os.makedirs(a[3], exist_ok=True)
        for t in a[2].split(','):
            scene.frame_set(int(round(f(float(t)))))
            scene.render.filepath = os.path.join(a[3], '%s-%05.2f.png' % (name, float(t)))
            began = time.time()
            bpy.ops.render.render(write_still=True)
            print('picture %s at %s s took %.1f s' % (name, t, time.time() - began), flush=True)
    elif mode == 'render':
        if kind in ('wire', 'clay', 'lit') and name == 'making':
            making_pass(scene, kind, os.path.join(BUILD, quality, 'making-albedo') if kind == 'lit' else None)
            if kind == 'wire':
                scene.cycles.samples, scene.cycles.use_denoising = 8, False
                scene.view_settings.view_transform, scene.view_settings.look = 'Standard', 'None'
        scene.frame_start, scene.frame_end = int(a[2]), int(a[3])
        scene.render.use_overwrite = False
        scene.render.filepath = os.path.join(BUILD, quality, name + ('-' + kind if name == 'making' else ''), '####')
        bpy.ops.render.render(animation=True)

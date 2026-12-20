"""Things to film, at their real sizes in metres. None of them copies a real brand: no logos, no notch.

    lap = laptop(at=(0, 0, 0), turn=0, angle=110, picture='build/screens/desk-laptop')
    keys(lap.hinge, 'rotation_euler', [(0, (0, 0, 0)), (1.2, (-r(110), 0, 0))], index=-1)   # it opens
    keys(lap.on, 'default_value', [(1, 0), (1.6, 1)])                                     # and wakes up

Every function returns a Thing: .root (move and turn this), .parts by name, .screen (the display's material)
and .on (its brightness, 0…1, to key).
"""
from studio import *

ALU = 'c9ccd2'          # silver; try 'd7c5b0' (gold), '4b4e55' (space grey), '2a2c31' (black)


class Thing:
    def __init__(self, name, at, turn):
        self.root = empty(name, at, turn)
        self.parts = {}

    def add(self, o):
        self.parts[o.name] = o
        if o.parent is None:
            o.parent = self.root
        return o


# ── computers and phones ─────────────────────────────────────────────────────
KEY_ROWS = [  # key widths, from the back row to the front one
    [1.45] + [1] * 12 + [1],
    [1] * 13 + [1.45],
    [1.45] + [1] * 13,
    [1.75] + [1] * 11 + [1.7],
    [2.25] + [1] * 10 + [2.2],
    [1, 1, 1, 1.2, 5., 1.2, 1, 1, 1, 1],
]
KEY_LABELS = {1: (0, '1234567890'), 2: (1, 'QWERTYUIOP'), 3: (1, 'ASDFGHJKL'), 4: (1, 'ZXCVBNM')}


def laptop(at=(0, 0, 0), turn=0., angle=110., picture=None, level=1., body=ALU, name='laptop'):
    """A 14-inch laptop. .hinge turns the lid (rotation_euler.x = -angle), .backlight lights its keys (0…1)."""
    T = Thing(name, at, turn)
    W, D, H, LID, R = .3126, .2212, .0105, .0045, .0105
    alu = shared('alu ' + body, lambda: aluminium(body))
    dark = shared('keys', lambda: plastic('0c0c0e', .5))
    T.add(slab(name + ' body', W, D, H, R, alu, bevel=.0018, segments=4))
    T.add(slab(name + ' keyboard', .2775, .1135, .0002, .004, shared('well', lambda: anodised('161618', .55)), at=(0, .0285, H - .00005), bevel=0))
    pitch, gap, y = .0190, .0029, .0285 + .1135 / 2 - .0058
    bm = bmesh.new()
    for row, widths in enumerate(KEY_ROWS):
        depth = .0086 if row == 0 else .0160
        x = -sum(widths) * pitch / 2
        y -= (depth / 2 + .0004) if row == 0 else 0
        centres = []
        for k in widths:
            w = k * pitch - gap
            face = bm.faces.new([bm.verts.new((x + k * pitch / 2 + px, y + py, 0)) for px, py in rounded(w, depth, .0022, 4)])
            up = bmesh.ops.extrude_face_region(bm, geom=[face])
            bmesh.ops.translate(bm, vec=(0, 0, .0007), verts=[v for v in up['geom'] if isinstance(v, bmesh.types.BMVert)])
            centres.append(x + k * pitch / 2)
            x += k * pitch
        if row in KEY_LABELS:
            skip, labels = KEY_LABELS[row]
            mid = (centres[skip] + centres[skip + len(labels) - 1]) / 2
            T.add(words(name + ' letters %d' % row, labels, .0046, shared('key letters', key_light), (mid, y, H + .0008), mono=True,
                        spacing=pitch / (.602 * .0046)))
        y -= (depth / 2 + .0004 + .0094) if row == 0 else pitch
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    keys_ = T.add(mesh_object(name + ' keys', bm, dark, None, (0, 0, H)))
    b = keys_.modifiers.new('round edges', 'BEVEL')
    b.width, b.segments, b.limit_method, b.angle_limit = .0003, 2, 'ANGLE', r(35)
    T.add(slab(name + ' trackpad', .1350, .0830, .0001, .007, shared('trackpad ' + body, lambda: aluminium(body, .22)), at=(0, -.0632, H - .00005), bevel=0))
    for side in (-1, 1):
        T.add(plate(name + ' speaker', .0120, .1135, .002, holes(aluminium(body)), at=(side * .1462, .0285, H + .00002)))
    T.add(cylinder(name + ' hinge', .0048, .2500, shared('hinge', lambda: anodised('1d1e21', .45)), at=(0, D / 2 - .0040, H - .0012), axis='X'))
    for x, y in ((W / 2 - .02, D / 2 - .02), (-W / 2 + .02, D / 2 - .02), (W / 2 - .02, -D / 2 + .02), (-W / 2 + .02, -D / 2 + .02)):
        T.add(cylinder(name + ' foot', .0055, .0008, dark, at=(x, y, -.0003)))
    # The lid: built closed, face down over the keys, turning about the hinge at the back.
    T.hinge = T.add(empty(name + ' hinge axis', (0, D / 2, H + .0012)))
    T.hinge.rotation_euler.x = -r(angle)
    lid = slab(name + ' lid', W, D, LID, R, alu, at=(0, -D / 2, 0), parent=T.hinge, bevel=.0016, segments=4)
    T.add(lid)
    T.add(plate(name + ' bezel', W - .0045, D - .0045, R - .002, shared('glass', glass), at=(0, -D / 2, -.00004), parent=T.hinge, down=True))
    T.screen = screen(picture, level, name + ' screen')
    T.add(plate(name + ' display', .2990, .1868, .0060, T.screen, at=(0, -D / 2 - .0040, -.00008), parent=T.hinge, down=True, top=-1))
    T.add(cylinder(name + ' camera', .0012, .0001, shared('lens', lambda: glass('020203', .05)), at=(0, -D + .0058, -.00009), parent=T.hinge))
    T.on = on(T.screen)
    T.backlight = on(bpy.data.materials['key letters'])
    return T


def key_light():
    """Key letters: light grey ink that can glow from behind."""
    m = material('key letters', 'b8b8bc', .5)
    sh = Shader(m)
    b = sh.bsdf(m)
    lit = sh.node('ShaderNodeValue', name='on', label='on')
    lit.outputs[0].default_value = 0.
    sh.set(b.inputs['Emission Color'], (1., .97, .92, 1))
    sh.set(b.inputs['Emission Strength'], sh.mul(lit.outputs[0], 1.6))
    return m


def phone(at=(0, 0, 0), turn=0., picture=None, level=1., body='9ea3ab', name='phone', size=(.0716, .1476, .0080), corner=.0125):
    """A phone standing upright in the x-z plane, its screen facing -y. Lay it down with .root.rotation_euler."""
    T = Thing(name, at, turn)
    W, Hh, D = size
    up = T.add(empty(name + ' body axis'))
    up.rotation_euler.x = r(90)
    frame = shared('frame ' + body, lambda: aluminium(body, .26))
    T.add(slab(name + ' body', W, Hh, D, corner, frame, at=(0, 0, -D / 2), parent=up, bevel=.0019, segments=5))
    T.add(slab(name + ' glass', W - .0011, Hh - .0011, .0002, corner - .0006, shared('glass', glass), at=(0, 0, D / 2 - .00005), parent=up, bevel=0))
    T.screen = screen(picture, level, name + ' screen')
    inset = .0024 if W < .1 else .0085
    T.add(plate(name + ' display', W - 2 * inset, Hh - 2 * inset, corner - inset * .8, T.screen, at=(0, 0, D / 2 + .00016), parent=up))
    if W < .1:
        T.add(cylinder(name + ' front camera', .0017, .00002, shared('black', lambda: material('black', '000000', .3)), at=(0, Hh / 2 - .0088, D / 2 + .0002), parent=up))
        bumpy = T.add(slab(name + ' camera bump', .0300, .0300, .0013, .0070, shared('glass', glass), at=(-W / 2 + .0195, Hh / 2 - .0195, -D / 2 - .0012), parent=up, bevel=.0006))
        for dx, dy in ((-.0064, .0064), (.0064, -.0064)):
            T.add(cylinder(name + ' lens ring', .0058, .0012, frame, at=(-W / 2 + .0195 + dx, Hh / 2 - .0195 + dy, -D / 2 - .0018), parent=up))
            T.add(cylinder(name + ' lens', .0046, .0003, shared('lens', lambda: glass('020203', .05)), at=(-W / 2 + .0195 + dx, Hh / 2 - .0195 + dy, -D / 2 - .0025), parent=up))
        T.add(cylinder(name + ' flash', .0016, .0002, shared('flash', lambda: material('flash', 'f3e9c8', .3)), at=(-W / 2 + .0195 + .0064, Hh / 2 - .0195 + .0064, -D / 2 - .0026), parent=up))
        for y, h in ((.028, .012), (.008, .018)):
            T.add(slab(name + ' button', .0010, h, .0024, .0005, frame, at=(W / 2 + .0002, y, -.0012), parent=up, bevel=.0003))
    T.on = on(T.screen)
    return T


def tablet(at=(0, 0, 0), turn=0., picture=None, level=1., body='9ea3ab', name='tablet'):
    return phone(at, turn, picture, level, body, name, (.1785, .2475, .0061), .0180)


def monitor(at=(0, 0, 0), turn=0., picture=None, level=1., body=ALU, name='monitor'):
    """A 27-inch display on a stand, its screen facing -y."""
    T = Thing(name, at, turn)
    alu = shared('alu ' + body, lambda: aluminium(body))
    T.add(slab(name + ' foot', .24, .17, .008, .02, alu, bevel=.002))
    neck = T.add(slab(name + ' neck', .055, .018, .33, .006, alu, at=(0, .035, .005), bevel=.002))
    neck.rotation_euler.x = r(-8)
    face = T.add(empty(name + ' panel axis', (0, 0, .40)))
    face.rotation_euler.x = r(90)
    T.add(slab(name + ' panel', .6138, .3555, .012, .012, alu, at=(0, 0, -.006), parent=face, bevel=.002))
    T.add(plate(name + ' bezel', .6080, .3497, .010, shared('glass', glass), at=(0, 0, .00605), parent=face))
    T.screen = screen(picture, level, name + ' screen')
    T.add(plate(name + ' display', .5960, .3353, .004, T.screen, at=(0, .006, .0061), parent=face))
    T.on = on(T.screen)
    return T


def panel(at=(0, 0, 0), turn=0., w=.6, h=.375, picture=None, level=1., name='panel', tilt=0.):
    """A screen floating in the air, facing -y (for software that has no device of its own)."""
    T = Thing(name, at, turn)
    face = T.add(empty(name + ' axis'))
    face.rotation_euler.x = r(90 + tilt)
    T.screen = screen(picture, level, name + ' screen')
    T.add(slab(name + ' back', w + .006, h + .006, .004, .014, shared('glass', glass), at=(0, 0, -.004), parent=face, bevel=.0015))
    T.add(plate(name + ' display', w, h, .012, T.screen, at=(0, 0, .0002), parent=face))
    T.on = on(T.screen)
    return T


# ── things on a desk ─────────────────────────────────────────────────────────
def mug(at=(0, 0, 0), turn=0., col='e8e2d6', name='mug', coffee=True):
    T = Thing(name, at, turn)
    c = shared('ceramic ' + col, lambda: ceramic(col))
    R, H = .041, .095
    T.add(lathe(name, [(0, 0), (R - .006, 0), (R - .002, .002), (R, .008), (R, H - .002), (R - .0015, H), (R - .0045, H), (R - .0045, .012), (0, .010)], c))
    bpy.ops.mesh.primitive_torus_add(major_radius=.024, minor_radius=.0058, major_segments=48, minor_segments=16, location=(0, 0, 0))
    handle = bpy.context.object
    handle.name = name + ' handle'
    handle.data.transform(Matrix.Rotation(r(90), 4, 'X'))
    bm = bmesh.new()
    bm.from_mesh(handle.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.x < -.016], context='VERTS')
    bm.to_mesh(handle.data)
    bm.free()
    handle.data.shade_smooth()
    handle.data.materials.append(c)
    handle.parent, handle.location, handle.scale = T.root, (R + .009, 0, .050), (1., 1., 1.25)
    if coffee:
        T.add(cylinder(name + ' coffee', R - .0046, .001, shared('coffee', lambda: material('coffee', '1f0f07', .08, Coat_Weight=1.)), at=(0, 0, H - .016)))
    return T


def book(at=(0, 0, 0), turn=0., size=(.16, .235, .028), cover='2f4b6e', name='book'):
    T = Thing(name, at, turn)
    w, d, h = size
    T.add(slab(name + ' cover', w, d, h, .002, shared('cover ' + cover, lambda: fabric(cover)), bevel=.0015))
    T.add(slab(name + ' pages', w - .006, d - .004, h - .004, .0005, shared('pages', lambda: paper('efe6d3')), at=(.004, 0, .002), bevel=.0003))
    return T


def notebook(at=(0, 0, 0), turn=0., name='notebook'):
    T = Thing(name, at, turn)
    T.add(slab(name, .148, .210, .009, .004, shared('notebook', lambda: fabric('1e2a24')), bevel=.001))
    T.add(slab(name + ' band', .006, .212, .0094, .001, shared('band', lambda: fabric('a3402e')), at=(.050, 0, 0), bevel=.0005))
    pencil = T.add(cylinder(name + ' pencil', .0036, .17, shared('pencil', lambda: material('pencil', 'e0a526', .35)), at=(.095, .01, .0036), axis='Y', seg=6))
    pencil.rotation_euler.z = r(8)
    return T


def lamp(at=(0, 0, 0), turn=0., warm=2700, power=14., name='lamp'):
    """A small table lamp with a glowing shade: light, and a warm shape in the back of the picture."""
    T = Thing(name, at, turn)
    T.add(lathe(name + ' base', [(0, 0), (.06, 0), (.062, .006), (.012, .012), (.008, .30), (0, .30)], shared('brass', lambda: material('brass', 'b08d57', .3, 1.))))
    shade = T.add(lathe(name + ' shade', [(.10, .26), (.065, .40), (.0649, .40), (.0999, .26)], shared('shade', lambda: material('shade', 'f2e6cf', .9, Subsurface_Weight=.0, Transmission_Weight=.35))))
    shade.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (*kelvin(warm), 1)
    shade.data.materials[0].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = .9
    T.add(light(name + ' bulb', (0, 0, .33), (0, 0, 0), power, warm, .03, kind='POINT', parent=T.root))
    return T


# ── places ───────────────────────────────────────────────────────────────────
def floor(col='0b0b0c', rough=.32, size=30., name='floor'):
    """A wide floor that reflects a little: what a product stands on in the dark."""
    return plate(name, size, size, 0., material(name, col, rough, Specular_IOR_Level=.6), at=(0, 0, 0))


def sweep(col='2a2238', size=(8., 6., 4.), bend=1.2, name='backdrop'):
    """A photo studio's paper backdrop: the floor curves up into the wall, so there is no horizon line."""
    w, d, h = size
    bm = bmesh.new()
    prof = [(-d / 2, 0)] + [(d / 2 - bend + bend * math.sin(r(90 * i / 12)), bend - bend * math.cos(r(90 * i / 12))) for i in range(13)] + [(d / 2, h)]
    rows = [[bm.verts.new((x, y, z)) for y, z in prof] for x in (-w / 2, w / 2)]
    for i in range(len(prof) - 1):
        bm.faces.new((rows[0][i], rows[1][i], rows[1][i + 1], rows[0][i + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh_object(name, bm, material(name, col, .85), None, (0, 0, 0))


def desk(at=(0, 0, 0), size=(1.6, .8, .035), name='desk'):
    """A wooden desk top; things stand on z = at.z + its thickness (returned)."""
    T = Thing(name, at, 0)
    T.add(slab(name, *size, .004, shared('desk wood', lambda: wood()), at=(0, 0, -size[2]), bevel=.003))
    return T


def room(wall='b9b0a4', window=True, night=True, name='room'):
    """A wall behind the desk with a window; at night the city outside shows as soft lights (keep it out of focus)."""
    m = plaster(wall)
    for x0, x1 in ((-3., -.55), (.55, 3.)) if window else ((-3., 3.),):
        p = plate(name + ' wall', x1 - x0, 3., 0., m, at=((x0 + x1) / 2, .55, 1.2))
        p.rotation_euler.x = r(90)
    if window:
        for z0, z1 in ((-.3, .15), (1.25, 2.7)):
            p = plate(name + ' wall', 1.1, z1 - z0, 0., m, at=(0, .55, (z0 + z1) / 2))
            p.rotation_euler.x = r(90)
        frame = shared('window frame', lambda: material('window frame', '2b2a28', .5))
        for x in (-.55, 0, .55):
            slab(name + ' mullion', .03, .06, 1.1, 0., frame, at=(x, .58, .15), bevel=.002)
        for z in (.15, .7, 1.25):
            slab(name + ' bar', 1.13, .06, .03, 0., frame, at=(0, .58, z - .015), bevel=.002)
        sky = plate(name + ' sky', 40., 18., 0., glow('1a2c4a' if night else 'cfe3ff', .25 if night else 3.), at=(0, 25., 2.))
        sky.rotation_euler.x = r(90)
        if night:
            import random
            rnd = random.Random(4)
            warm = [glow(c, rnd.uniform(2.5, 7.)) for c in ('ffd9a0', 'ffc27a', 'fff1d6', 'cfe4ff', 'ffb08a')]
            for i in range(70):
                x, y, z = rnd.uniform(-8, 8), rnd.uniform(9, 26), rnd.uniform(-.8, 2.2)
                sphere(name + ' city light', rnd.uniform(.02, .045), warm[i % len(warm)], at=(x, y, z), seg=12)

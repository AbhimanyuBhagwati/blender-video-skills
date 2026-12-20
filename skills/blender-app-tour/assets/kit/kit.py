"""Toolkit for building and animating a user interface in Blender.

Everything is placed in pixels from the top-left corner of its group (100 px = 1 Blender unit), and animated
with plain keyframes, so the saved .blend stays editable. parts.py builds windows, buttons and menus from this.
"""
import bpy
import glob
import math
import os
import re

FPS = 60

# ── fonts ────────────────────────────────────────────────────────────────────
# The first file that exists is used; the last one of each row comes with Blender, so a film always has letters.
_PLACES = [os.path.expanduser('~/Library/Fonts/'), '/Library/Fonts/', '/System/Library/Fonts/', '/System/Library/Fonts/Supplemental/',
           'C:/Windows/Fonts/', bpy.utils.system_resource('DATAFILES', path='fonts') + '/']
FONTS = {'mono': ('JetBrainsMonoNerdFont-Regular.ttf', 'JetBrainsMono-Regular.ttf', 'Menlo.ttc', 'DejaVuSansMono.woff2'),
         'monob': ('JetBrainsMonoNerdFont-Bold.ttf', 'JetBrainsMono-Bold.ttf', 'Menlo.ttc', 'DejaVuSansMono.woff2'),
         'head': ('Avenir Next.ttc', 'segoeuib.ttf', 'Inter.woff2'), 'body': ('Avenir.ttc', 'segoeui.ttf', 'Inter.woff2'),
         'ui': ('SFNS.ttf', 'segoeui.ttf', 'Inter.woff2')}
CAPITAL = .71        # height of a capital letter as a share of the font size


def font_file(name):
    for f in FONTS[name]:
        for place in ('',) if os.path.isabs(f) else _PLACES:
            if os.path.exists(place + f):
                return place + f
    raise FileNotFoundError('none of these fonts: %s' % (FONTS[name],))


# Letters for colours inside a text: '[g]done[/]'. theme() in parts.py changes w, d and a.
COL = dict(w='f4f4f8', d='8f8fa6', a='7c6cff', g='3ddc84', r='ff5c5c', o='ffb020', y='f1fa8c', c='7fdcff', b='6fa8ff', p='c39bff', k='ff79c6')

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
_measure = bpy.data.scenes.new('measure')


def lin(c):
    return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4


def rgb(h):
    return tuple(lin(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4))


# ── collections ──────────────────────────────────────────────────────────────
_coll = [scene.collection]


def collection(name):
    """What is made from now on goes into this collection (only matters for people who open the .blend)."""
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        scene.collection.children.link(c)
    _coll[0] = c


# ── materials ────────────────────────────────────────────────────────────────
_mats = {}


def mat(hexc=None, blend=False, soft=False, image=None):
    """Flat glowing colour. hexc=None takes the colour from the object, so it can be animated. Alpha always does."""
    k = (hexc, blend, soft, image)
    if k in _mats:
        return _mats[k]
    m = bpy.data.materials.new(os.path.basename(image) if image else
                               ('#' + hexc if hexc else 'object colour') + (' soft' if soft else '') + (' see-through' if blend else ''))
    nt = m.node_tree
    nt.nodes.clear()
    new, link = nt.nodes.new, nt.links.new
    out, em, info = new('ShaderNodeOutputMaterial'), new('ShaderNodeEmission'), new('ShaderNodeObjectInfo')
    tr, mix = new('ShaderNodeBsdfTransparent'), new('ShaderNodeMixShader')
    alpha = info.outputs['Alpha']
    if image:
        tex, mul = new('ShaderNodeTexImage'), new('ShaderNodeMath')
        tex.image, tex.extension, mul.operation = bpy.data.images.load(image), 'EXTEND', 'MULTIPLY'
        link(tex.outputs['Color'], em.inputs['Color'])
        link(tex.outputs['Alpha'], mul.inputs[0])
        link(alpha, mul.inputs[1])
        alpha = mul.outputs[0]
    elif hexc:
        em.inputs['Color'].default_value = (*rgb(hexc), 1)
    else:
        link(info.outputs['Color'], em.inputs['Color'])
    if soft:  # fades out towards the edge of the shape
        co, grad, ramp, mul = new('ShaderNodeTexCoord'), new('ShaderNodeTexGradient'), new('ShaderNodeMapRange'), new('ShaderNodeMath')
        grad.gradient_type = 'SPHERICAL'
        ramp.interpolation_type = 'SMOOTHERSTEP'
        mul.operation = 'MULTIPLY'
        link(co.outputs['Object'], grad.inputs['Vector'])
        link(grad.outputs['Fac'], ramp.inputs['Value'])
        link(ramp.outputs['Result'], mul.inputs[0])
        link(alpha, mul.inputs[1])
        alpha = mul.outputs[0]
    link(alpha, mix.inputs[0])
    link(tr.outputs[0], mix.inputs[1])
    link(em.outputs[0], mix.inputs[2])
    link(mix.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'BLENDED' if blend or soft else 'DITHERED'
    _mats[k] = m
    return m


def metal(name, hexc, rough=.35, metallic=.6):
    """A material that reacts to the coloured lights; for the edges of windows."""
    m = bpy.data.materials.new(name)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb(hexc), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    return m


# ── groups and objects ───────────────────────────────────────────────────────
class N:
    """A group. Children are placed in pixels from its top-left corner; it scales and turns around its middle."""

    def __init__(self, name, parent=None, x=0, y=0, w=0, h=0, z=0):
        self.p, self.w, self.h, self.kids, self.leaf, self.name = parent, w, h, [], [], name
        self.o = bpy.data.objects.new(name, None)
        self.o.empty_display_size = .1
        _coll[0].objects.link(self.o)
        if parent:
            parent.kids.append(self)
            self.o.parent = parent.o
            self.o.location = parent.at(x + w / 2, y + h / 2, z)
        else:
            self.o.location = (x / 100, -y / 100, z)

    def at(self, x, y, z=0.):
        return (x - self.w / 2) / 100, (self.h / 2 - y) / 100, z

    def leaves(self):
        yield from self.leaf
        for k in self.kids:
            yield from k.leaves()


alpha0 = {}


def leaf(p, data, name, x, y, z, alpha=1., color=None):
    o = bpy.data.objects.new(name, data)
    _coll[0].objects.link(o)
    o.parent = p.o
    o.location = p.at(x, y, z)
    o.color = (*(rgb(color) if color else (1, 1, 1)), alpha)
    o.visible_shadow = False
    alpha0[o.name] = alpha
    p.leaf.append(o)
    return o


def _mesh(name, verts, faces, m):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.materials.append(m)
    return me


def _round(w, h, r, seg):
    w, h, r = w / 200, h / 200, min(r, w / 2, h / 2) / 100
    if r <= 0:
        return [(-w, -h), (w, -h), (w, h), (-w, h)]
    pts = []
    for cx, cy, a0 in ((w - r, r - h, -90), (w - r, h - r, 0), (r - w, h - r, 90), (r - w, r - h, 180)):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def plate(p, x, y, w, h, col='ffffff', r=0, z=0., alpha=1., thick=0., dyn=False, blend=False, name='plate', material=None, seg=7):
    """Rounded rectangle. thick (in units) gives it sides. dyn lets its colour be animated."""
    pts = _round(w, h, r, seg)
    n = len(pts)
    v = [(a, b, 0) for a, b in pts]
    f = [tuple(range(n))]
    if thick:
        v += [(a, b, -thick) for a, b in pts]
        f += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)] + [tuple(range(2 * n - 1, n - 1, -1))]
    me = _mesh(name, v, f, material or mat(None if dyn else col, blend))
    return leaf(p, me, name, x + w / 2, y + h / 2, z, alpha, col)


def picture(p, path, x, y, w, h, r=0, z=0., alpha=1., name=None):
    """An image file (a logo, a photo, a screenshot the person gave you) as a rounded rectangle, cut to fill it."""
    path = os.path.abspath(os.path.expanduser(path))
    pts = _round(w, h, r, 9)
    m = mat(image=path)
    me = _mesh(name or os.path.basename(path), [(a, b, 0) for a, b in pts], [tuple(range(len(pts)))], m)
    iw, ih = next(n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE').size
    k = min(iw / w, ih / h)
    uv = me.uv_layers.new(name='UVMap').data
    for i, (a, b) in enumerate(pts):
        uv[i].uv = (.5 + a * 100 * k / iw, .5 + b * 100 * k / ih)
    return leaf(p, me, name or os.path.basename(path), x + w / 2, y + h / 2, z, alpha)


def frame(p, x, y, w, h, r, t, col, z=0., alpha=1., name='outline', dyn=False, seg=7):
    """Outline of a rounded rectangle, t pixels wide, drawn inside the given size."""
    a, b = _round(w, h, r, seg), _round(w - 2 * t, h - 2 * t, max(r - t, 0.01), seg)
    n = len(a)
    f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return leaf(p, _mesh(name, [(q[0], q[1], 0) for q in a + b], f, mat(None if dyn else col)), name, x + w / 2, y + h / 2, z, alpha, col)


_disc = {}


def disc(p, cx, cy, r, col, z=0., alpha=1., name='dot', soft=False):
    """Circle; its colour can be animated. soft makes it a glow."""
    k = 'soft' if soft else 'hard'
    if k not in _disc:
        n = 48
        _disc[k] = _mesh('circle ' + k, [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n), 0) for i in range(n)],
                         [tuple(range(n))], mat(None, soft=soft))
    o = leaf(p, _disc[k], name, cx, cy, z, alpha, col)
    o.scale = (r / 100, r / 100, 1)
    return o


_rings = {}


def ring(p, cx, cy, r, col, z=0., width=.16, alpha=1., name='ring'):
    if width not in _rings:
        n = 48
        c = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        _rings[width] = _mesh('ring', [(a, b, 0) for a, b in c] + [(a * (1 - width), b * (1 - width), 0) for a, b in c],
                              [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)], mat(None))
    o = leaf(p, _rings[width], name, cx, cy, z, alpha, col)
    o.scale = (r / 100, r / 100, 1)
    return o


def shape(p, pts, x, y, col, z=0., alpha=1., name='shape', thick=0.):
    """Free polygon; pts are pixels relative to (x, y), y down."""
    v = [(a / 100, -b / 100, 0) for a, b in pts]
    n = len(v)
    f = [tuple(range(n))]
    if thick:
        v += [(a, b, -thick) for a, b, _ in v]
        f += [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    return leaf(p, _mesh(name, v, f, mat(None)), name, x, y, z, alpha, col)


# ── text ─────────────────────────────────────────────────────────────────────
_fonts, _size, _step = {}, {}, {}


def _dims(s, font, size):
    c = bpy.data.curves.new('measure', 'FONT')
    c.font, c.size, c.body = _fonts[font], size, s
    o = bpy.data.objects.new('measure', c)
    _measure.collection.objects.link(o)
    vl = _measure.view_layers[0]
    vl.update()
    d = tuple(o.evaluated_get(vl.depsgraph).dimensions)
    bpy.data.objects.remove(o)
    bpy.data.curves.remove(c)
    return d


def _font(name):
    if name not in _fonts:
        _fonts[name] = bpy.data.fonts.load(font_file(name))
        _size[name] = CAPITAL * .01 / _dims('H', name, 1.)[1]
    return _fonts[name]


def width(s, font, F):
    """Width of a piece of text in pixels."""
    _font(font)
    if font.startswith('mono'):
        if font not in _step:
            _step[font] = (_dims('|' * 11, font, _size[font])[0] - _dims('|', font, _size[font])[0]) * 10
        return len(s) * _step[font] * F
    return (_dims('|' + s + '|', font, _size[font] * F)[0] - _dims('||', font, _size[font] * F)[0]) * 100


_tag = re.compile(r'\[([a-z])\](.*?)\[/\]', re.S)


def plain(s):
    """The text without its colour tags."""
    return _tag.sub(lambda m: m[2], s)


def text(p, s, x, y, F=24, col='w', font='mono', z=0., align='LEFT', line=None, alpha=1., name=None):
    """Text whose baseline starts at (x, y). [g]green[/] colours a part of it. line: distance between lines in pixels."""
    f = _font(font)
    base = COL.get(col, col)
    words, runs, pos = '', [], 0
    for m in _tag.finditer(s):
        words += s[pos:m.start()]
        runs.append((len(words), len(words) + len(m[2]), COL[m[1]]))
        words += m[2]
        pos = m.end()
    words += s[pos:]
    c = bpy.data.curves.new(name or words[:24] or 'text', 'FONT')
    c.font, c.size, c.body, c.align_x = f, _size[font] * F, words, align
    c.resolution_u = 5
    if line:
        c.space_line = line * .01 / c.size
    c.materials.append(mat(base))
    slots = {base: 0}
    for a, b, h in runs:
        if h not in slots:
            slots[h] = len(slots)
            c.materials.append(mat(h))
        for i in range(a, b):
            c.body_format[i].material_index = slots[h]
    return leaf(p, c, name or words[:24] or 'text', x, y, z, alpha)


# ── animation ────────────────────────────────────────────────────────────────
EASE = {'hold': ('CONSTANT', 'AUTO'), 'lin': ('LINEAR', 'AUTO'), 'io': ('CUBIC', 'EASE_IN_OUT'), 'out': ('CUBIC', 'EASE_OUT'),
        'in': ('CUBIC', 'EASE_IN'), 'back': ('BACK', 'EASE_OUT'), 'soft': ('SINE', 'EASE_IN_OUT'), 'quint': ('QUINT', 'EASE_IN_OUT')}
_keys, _now, _vis = {}, {}, {}


def obj(n):
    return n.o if isinstance(n, N) else n


def now(n, path, i):
    """The value a part has after everything that has been animated so far."""
    o = obj(n)
    return _now.get((o.name, path, i), getattr(o, path)[i])


def preset(n, path, i, v):
    """The next movement starts from this value instead of the present one."""
    _now[(obj(n).name, path, i)] = v


def key(n, path, i, t0, t1, v, ease='io'):
    """Moves one value from wherever it is at t0 to v at t1 (seconds)."""
    o = obj(n)
    k = (o.name, path, i)
    if k not in _now:
        _now[k] = getattr(o, path)[i]
    d = _keys.setdefault(k, {})
    d[round(t0, 4)] = (_now[k], ease)
    d[round(t1, 4)] = (v, 'hold')
    _now[k] = v


def move(n, t0, t1, x=None, y=None, z=None, ease='io', parent=None):
    """Slides a group (or a leaf, with parent=) to a new place. For a group x, y is its top-left corner."""
    p = parent or n.p
    w, h = (n.w, n.h) if isinstance(n, N) else (0, 0)
    if x is not None:
        key(n, 'location', 0, t0, t1, (x + w / 2 - p.w / 2) / 100, ease)
    if y is not None:
        key(n, 'location', 1, t0, t1, (p.h / 2 - y - h / 2) / 100, ease)
    if z is not None:
        key(n, 'location', 2, t0, t1, z, ease)


def scale(n, t0, t1, s, ease='io'):
    for i, v in enumerate(s if isinstance(s, (tuple, list)) else (s, s, s)):
        if v is not None:
            key(n, 'scale', i, t0, t1, v, ease)


def turn(n, t0, t1, rx=None, ry=None, rz=None, ease='io'):
    for i, v in enumerate((rx, ry, rz)):
        if v is not None:
            key(n, 'rotation_euler', i, t0, t1, math.radians(v), ease)


def fade(n, t0, t1, a, ease='lin'):
    for o in (n.leaves() if isinstance(n, N) else (n,)):
        key(o, 'color', 3, t0, t1, a * alpha0[o.name], ease)


def fade_in(n, t0, t1, a=1.):
    """From invisible to a (1: as it was made). It stays invisible before t0."""
    for o in (n.leaves() if isinstance(n, N) else (n,)):
        preset(o, 'color', 3, 0.)
    fade(n, t0, t1, a)


def tint(o, t0, t1, hexc, ease='io'):
    for i, v in enumerate(rgb(COL.get(hexc, hexc))):
        key(o, 'color', i, t0, t1, v, ease)


def rect(o, p, t0, t1, x, y, w, h, ease='io'):
    """For a plate made 100 x 100: stretches and moves it to the given rectangle."""
    key(o, 'location', 0, t0, t1, (x + w / 2 - p.w / 2) / 100, ease)
    key(o, 'location', 1, t0, t1, (p.h / 2 - y - h / 2) / 100, ease)
    key(o, 'scale', 0, t0, t1, max(w, .01) / 100, ease)
    key(o, 'scale', 1, t0, t1, max(h, .01) / 100, ease)


def show(n, t0, t1=1e9):
    """Visible only from t0 to t1. Call again for more stretches."""
    _vis.setdefault(id(n), (n, []))[1].append((t0, t1))


def show_from(n, t):
    show(n, t)


def hide_at(n, t):
    """Ends the stretch that is open at t."""
    spans = _vis.setdefault(id(n), (n, [(-1, 1e9)]))[1]
    spans[-1] = (spans[-1][0], t)


def pop(n, t, d=.35, s0=.86, ease='back'):
    """Appears at t with a small bounce."""
    show_from(n, t)
    s = now(n, 'scale', 0)
    for i in range(3):
        preset(n, 'scale', i, s * s0)
    scale(n, t, t + d, s, ease)
    for o in n.leaves():
        full = now(o, 'color', 3)
        preset(o, 'color', 3, 0.)
        key(o, 'color', 3, t, t + d * .6, full, 'lin')


def unpop(n, t, d=.22):
    """Goes away at t."""
    fade(n, t, t + d, 0.)
    scale(n, t, t + d, .94, 'in')
    hide_at(n, t + d)


def frame_no(t):
    return int(round(t * FPS)) + 1


def _curves(o):
    ad = o.animation_data_create()
    act = bpy.data.actions.new(o.name)
    slot = act.slots.new(id_type='OBJECT', name=o.name)
    strip = act.layers.new('Layer').strips.new(type='KEYFRAME')
    ad.action, ad.action_slot = act, slot
    return strip.channelbag(slot, ensure=True)


def flush(roots):
    """Writes all collected keyframes and works out when each object is visible."""
    bags = {}

    def bag(o):
        if o.name not in bags:
            bags[o.name] = _curves(o)
        return bags[o.name]

    for (name, path, i), d in _keys.items():
        pts = sorted(d.items())
        fc = bag(bpy.data.objects[name]).fcurves.new(path, index=i)
        fc.keyframe_points.add(len(pts))
        for kp, (t, (v, e)) in zip(fc.keyframe_points, pts):
            kp.co = (frame_no(t) if (path, i) == ('color', 3) else t * FPS + 1, v)
            kp.interpolation, kp.easing = EASE[e]
            kp.back = 1.3
        fc.update()

    def walk(n, chain):
        own = _vis.get(id(n))
        chain = chain + [own[1]] if own else chain
        for o in n.leaf:
            lo = _vis.get(id(o))
            c = chain + [lo[1]] if lo else chain
            if not c:
                continue
            times = sorted({frame_no(max(t, -1)) if t < 1e8 else 10 ** 7 for spans in c for s in spans for t in s})
            pts, last = [], None
            for f in [0] + times:
                on = all(any(frame_no(max(a, -1)) <= f < (frame_no(b) if b < 1e8 else 10 ** 7) for a, b in spans) for spans in c)
                if on != last and f < 10 ** 7:
                    pts.append((f, 0. if on else 1.))
                last = on
            for path in ('hide_render', 'hide_viewport'):
                fc = bag(o).fcurves.new(path)
                fc.keyframe_points.add(len(pts))
                for kp, (f, v) in zip(fc.keyframe_points, pts):
                    kp.co = (f, v)
                    kp.interpolation = 'CONSTANT'
                fc.update()
        for k in n.kids:
            walk(k, chain)

    for r in roots:
        walk(r, [])
    print('objects', len(bpy.data.objects), 'animated', len(bags), 'curves', len(_keys))

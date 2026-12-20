"""The words on screen, from film.CARDS: transparent pictures for each cut, which edit.py fades in and out.

    blender -b --factory-startup -P cards.py        → build/cards/wide/00.png, build/cards/feed/00.png, …

Set in Inter, the typeface that comes with Blender (SIL Open Font License), drawn flat so the edges are clean,
with a soft shadow so they stay readable over bright pictures. Titles sit in the upper third, where the pictures
leave room for them; the 4:5 cut gets bigger letters, because it is watched on a phone.
"""
import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402

FONT = os.path.join(bpy.utils.system_resource('DATAFILES', path='fonts'), 'Inter.woff2')
WHITE, DIM, GOLD = (1., .965, .92), (.86, .84, .8), (.98, .78, .5)


def lin(c):
    return tuple(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c)


def text(body, x, y, size, col=WHITE, align='CENTER', tracking=0., caps=False, weight=0.):
    """body with its middle line at pixel (x, y) from the top left. weight thickens the letters (.01: a little bolder)."""
    c = bpy.data.curves.new(body, 'FONT')
    c.body = body.upper() if caps else body
    c.font = bpy.data.fonts.load(FONT, check_existing=True)
    c.size, c.space_character, c.align_x, c.align_y = size, 1 + tracking, align, 'CENTER'
    c.offset = weight * size
    m = bpy.data.materials.new(body)
    m.diffuse_color = (*lin(col), 1)
    c.materials.append(m)
    o = bpy.data.objects.new(body, c)
    o.location = (x, -y, 0)
    bpy.context.scene.collection.objects.link(o)
    return o


def rule(x, y, length, col=DIM, thick=1.5):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(x + length / 2, -y, 0))
    o = bpy.context.object
    o.scale = (abs(length), thick, 1)
    m = bpy.data.materials.new('rule')
    m.diffuse_color = (*lin(col), 1)
    o.data.materials.append(m)


def split(line, most=24):
    """One line, or two of about equal length for a narrow picture."""
    if len(line) <= most or ' ' not in line:
        return [line]
    mid = len(line) // 2
    cut = min((i for i, ch in enumerate(line) if ch == ' '), key=lambda i: abs(i - mid))
    return [line[:cut], line[cut + 1:]]


def title(cut, w, h, words, where=''):
    y = 230 if cut == 'wide' else 300
    text(words[0], w / 2, y, 104 if cut == 'wide' else 96, WHITE, tracking=.28, caps=True, weight=.012)
    for k, line in enumerate(split(words[1], 99 if cut == 'wide' else 30)):
        text(line, w / 2, y + 96 + k * 60, 46 if cut == 'wide' else 50, DIM, tracking=.02)


def feature(cut, w, h, words, where=''):
    """The shot's subject, small and gold, over one line saying what it does."""
    kicker, line = words
    if cut == 'wide':
        y = h - 230 if where == 'low' else 104
        text(kicker, 96, y, 30, GOLD, 'LEFT', .32, caps=True, weight=.01)
        text(line, 96, y + 58, 56, WHITE, 'LEFT', weight=.006)
    else:
        parts = split(line)
        y = h - 170 - 66 * len(parts) if where == 'low' else 112
        text(kicker, w / 2, y, 34, GOLD, tracking=.32, caps=True, weight=.01)
        for k, part in enumerate(parts):
            text(part, w / 2, y + 70 + k * 66, 56, WHITE, weight=.006)


def label(cut, w, h, words, where=''):
    if cut == 'wide':
        rule(96, h - 104, 48)
        text(words[0], 164, h - 104, 36, WHITE, 'LEFT', .3, caps=True)
    else:
        text(words[0], w / 2, h - 130, 44, WHITE, tracking=.3, caps=True)


def subtitle(cut, w, h, words, where=''):
    for k, line in enumerate([' '.join(words)] if cut == 'wide' else words):
        text(line, w / 2, h - (96 if cut == 'wide' else 210 - k * 62), 42 if cut == 'wide' else 48, WHITE, tracking=.01)


def end(cut, w, h, words, where=''):
    """[name, line, [(big, small), …], link]"""
    name, line, facts, link = words
    wide = cut == 'wide'
    text(name, w / 2, 200, 88 if wide else 80, WHITE, tracking=.28, caps=True, weight=.012)
    text(line, w / 2, 282, 40 if wide else 44, DIM, tracking=.02)
    for k, (big, small) in enumerate(facts):
        x, y = (w / 2 + (k - (len(facts) - 1) / 2) * 520, 480) if wide else (w / 2, 450 + k * 170)
        text(big, x, y, 84 if wide else 80, GOLD, weight=.008)
        text(small, x, y + (72 if wide else 68), 38 if wide else 42, DIM, tracking=.02)
    y = 700 if wide else 990
    rule(w / 2 - 44, y, 88)
    text(link, w / 2, y + 90, 44 if wide else 46, WHITE, tracking=.02)


def draw(cut, i, kind, words, where):
    w, h = film.CUTS[cut]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    globals()[kind](cut, w, h, words, where.get(cut, ''))
    d = bpy.data.cameras.new('cards')
    d.type, d.ortho_scale = 'ORTHO', max(w, h)
    cam = bpy.data.objects.new('cards', d)
    cam.location = (w / 2, -h / 2, 10)
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.engine = 'BLENDER_WORKBENCH'
    s = scene.display.shading
    s.light, s.color_type, s.show_object_outline, s.show_cavity, s.show_shadows = 'FLAT', 'MATERIAL', False, False, False
    scene.display.render_aa = '32'
    scene.view_settings.view_transform = 'Standard'
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.film_transparent = True
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = 'PNG', 'RGBA', '16'
    path = os.path.join(HERE, 'build', 'cards', cut, '%02d.png' % i)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    r.filepath = path
    bpy.ops.render.render(write_still=True)
    shade(path)


def shade(path, radius=14, strength=.55):
    """A soft dark shadow under the words."""
    import OpenImageIO as oiio
    A = oiio.ImageBufAlgo
    card = oiio.ImageBuf(path)
    w, h = card.spec().width, card.spec().height
    small = oiio.ImageBuf(oiio.ImageSpec(w // 4, h // 4, 1, oiio.FLOAT))
    A.resize(small, A.channels(card, (3,)))
    soft = oiio.ImageBuf(oiio.ImageSpec(w, h, 1, oiio.FLOAT))
    A.resize(soft, A.convolve(small, A.make_kernel('gaussian', radius, radius)))
    soft = A.clamp(A.mul(soft, strength * 2.), 0., strength)
    zero = A.zero(oiio.ROI(0, w, 0, h, 0, 1, 0, 3))
    shadow = A.channels(A.channel_append(zero, soft), (0, 1, 2, 3), newchannelnames=('R', 'G', 'B', 'A'))
    out = A.over(card, shadow)
    out.set_write_format(oiio.UINT16)
    out.write(path)


for cut in film.CUTS:
    for i, card in enumerate(film.CARDS):
        draw(cut, i, card[0], card[4], card[5] if len(card) > 5 else {})
print('cards: %d for each of %d cuts' % (len(film.CARDS), len(film.CUTS)))

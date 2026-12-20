"""The pieces a tour is made of: camera, captions, cursor, spoken lines, and the parts any app has.

Times are seconds, places are pixels. The stage is 1600 x 940, the size of a large window. The picture is
1920 x 1080 and shows W stage pixels from left to right, see cam().
"""
import json

from kit import *

HERE = os.path.dirname(os.path.abspath(__file__))
EVENTS = []   # (seconds, sound) for the soundtrack
CAPS = []     # (from, to, title, sub) for chapters, subtitles and the reading-speed check
SAID = []     # (seconds, words) for the voice


def sound(t, kind):
    """click, key, type, whoosh, pop, tick, ding (somebody needs you) or good (it worked)"""
    EVENTS.append((round(t, 3), kind))


# ── colours ──────────────────────────────────────────────────────────────────
UI = dict(back='17171f', bar='22222d', side='1c1c26', line='353546', field='292936', text='f4f4f8', dim='9494aa',
          accent='7c6cff', good='3ddc84', warn='ffb020', bad='ff5c5c', edge='4a4a63')
LIGHT = dict(back='ffffff', bar='f0f0f5', side='f6f6fa', line='dadae5', field='f0f0f6', text='1a1a24', dim='74748a',
             accent='5b4bff', good='17a85b', warn='d98a00', bad='e03e3e', edge='b9b9c9')


def theme(light=False, **colours):
    """The app's own colours; call it before anything is drawn. theme(light=True, accent='e8590c')"""
    UI.update(LIGHT if light else {}, **colours)
    COL.update(w=UI['text'], d=UI['dim'], a=UI['accent'], g=UI['good'], o=UI['warn'], r=UI['bad'])
    if light:
        COL.update(y='a06a00', c='0077b8', b='1f5fe0', p='7a3ff2', k='d0307a')


theme()


def mixed(a, b, k):
    """Colour a moved by k (0 to 1) towards b."""
    return ''.join('%02x' % round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k) for i in (0, 2, 4))


def ink(back):
    """Black or white, whichever can be read on this colour."""
    r, g, b = rgb(back)
    return '12131a' if .2126 * r + .7152 * g + .0722 * b > .4 else 'ffffff'


# ── camera ───────────────────────────────────────────────────────────────────
collection('Camera and captions')
world = N('world', None, 0, 0, 1600, 940)
rig = N('camera target', world, 800, 565)
_cd = bpy.data.cameras.new('camera')
_cd.lens, _cd.sensor_width, _cd.clip_start, _cd.clip_end = 60, 36, 1., 400.
cam_o = bpy.data.objects.new('camera', _cd)
scene.collection.objects.link(cam_o)
sway = N('camera sway', rig)
cam_o.parent = sway.o
cam_o.location = (0, 0, 2200 * .01 / .6)
scene.camera = cam_o
hud = N('captions', None, 0, 0, 1920, 1080)      # fixed to the picture: 1920 x 1080 pixels, whatever the camera does
hud.o.parent = cam_o
hud.o.location = (0, 0, -4)
hud.o.scale = (.125,) * 3
CAM = {'W': 2200, 'x': 800, 'y': 565}


def cam(t0, t1, cx, cy, W, rx=0., ry=0., rz=0., ease='io'):
    """Looks at (cx, cy) so that W stage pixels fit across the picture. rx, ry, rz tilt the view, in degrees."""
    move(rig, t0, t1, cx, cy, ease=ease)
    key(cam_o, 'location', 2, t0, t1, W * .01 / .6, ease)
    turn(rig, t0, t1, rx, ry, rz, ease)
    CAM.update(W=W, x=cx, y=cy)


def where(n, dx=0., dy=0.):
    """(x, y, depth) of a part's middle on the stage after everything that was animated so far."""
    o = obj(n)
    x, y, z = now(o, 'location', 0) + dx / 100, now(o, 'location', 1) - dy / 100, now(o, 'location', 2)
    o = o.parent
    while o is not None and o != world.o:
        x, y = x * now(o, 'scale', 0) + now(o, 'location', 0), y * now(o, 'scale', 1) + now(o, 'location', 1)
        z, o = z + now(o, 'location', 2), o.parent
    return 800 + x * 100, 470 - y * 100, z


def look(t0, t1, n, fill=.55, dx=0., dy=0., rx=0., ry=0., ease='io', least=760):
    """Flies to a part so that it fills that share of the picture, a little above the middle: the caption is below.
    look(t, t + 1.2, window, .77) shows a whole window."""
    x, y, _ = where(n)
    W = max(n.w / fill, n.h / (fill * 1.04) * 16 / 9, least)
    cam(t0, t1, x + dx, y + dy + W * .046, W, rx, ry, ease=ease)


# ── spoken lines (optional) ──────────────────────────────────────────────────
try:
    _voice = json.load(open(HERE + '/voice/lines.json'))
except FileNotFoundError:
    _voice = {}


def say(t, words):
    """A spoken line starts at t. Returns when it ends: measured once the voice exists (make.py voice), estimated before.
    Build the scene on the returned time and the pictures follow the voice."""
    SAID.append((round(t, 3), words))
    return t + (_voice[words]['seconds'] if words in _voice else len(words) / 15.5 + .3)


# ── captions ─────────────────────────────────────────────────────────────────
def keycap(p, x, y, label, h=64, z=.2):
    """A keyboard key. Returns its group."""
    F = h * (.5 if len(label) < 3 else .40)
    w = max(h, width(label, 'ui', F) + h * .62)
    n = N('key ' + label, p, x, y, w, h, z)
    plate(n, 0, 5, w, h, '6d7089', r=13, z=-.02)
    plate(n, 0, 0, w, h, 'f4f4fa', r=13)
    text(n, label, w / 2, h / 2 + F * .355, F, '1a1a24', 'ui', .03, 'CENTER')
    return n


def press_key(k, t):
    key(k, 'location', 1, t, t + .07, k.o.location[1] - .05, 'out')
    key(k, 'location', 1, t + .12, t + .25, k.o.location[1], 'out')
    sound(t + .04, 'key')


def caption(t0, t1, title, sub='', keys=()):
    """Title and one line of explanation at the bottom. keys: (time, label) shown as keyboard keys beside it.
    Says so when there is too little time to read it."""
    FT, FS = 46, 33
    w = max(width(title, 'head', FT), width(sub, 'body', FS) if sub else 0) + 96
    h = 138 if sub else 96
    y = 1080 - 34 - h
    n = N('caption: ' + title, hud, 960 - w / 2, y, w, h, 0)
    plate(n, 0, 0, w, h, '14121f', r=30, z=-.12, name='caption back')
    frame(n, 0, 0, w, h, 30, 1.6, '3d3a55', z=-.1, name='caption edge')
    text(n, title, w / 2, 58 if sub else 64, FT, 'ffffff', 'head', 0, 'CENTER')
    if sub:
        text(n, sub, w / 2, 107, FS, 'c9cbe2', 'body', 0, 'CENTER')
    show(n, t0, t1)
    preset(n, 'location', 1, (540 - (y + 26) - h / 2) / 100)
    move(n, t0, t0 + .35, y=y, ease='out')
    fade_in(n, t0, t0 + .22)
    fade(n, t1 - .18, t1, 0.)
    x = 960 + w / 2 + 26
    for t, label in keys:
        k = keycap(hud, x, y + (h - 76) / 2, label, 76)
        pop(k, t, .28, .6)
        press_key(k, t + .30)
        unpop(k, min(t + 1.5, t1), .15)
        x += k.w + 14
    CAPS.append((t0, t1, title, sub))
    speed = (len(title) + len(sub)) / (t1 - t0)
    if speed > 16.5:
        print('  fast caption (%.1f letters a second, 16 is comfortable): %s' % (speed, title))


# ── cursor ───────────────────────────────────────────────────────────────────
def _grow(pts, d):
    out, n = [], len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n))
    sgn = 1 if area > 0 else -1
    for i in range(n):
        (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[(i + 1) % n]
        l1, l2 = math.hypot(bx - ax, by - ay), math.hypot(cx - bx, cy - by)
        n1, n2 = ((by - ay) / l1 * sgn, (ax - bx) / l1 * sgn), ((cy - by) / l2 * sgn, (bx - cx) / l2 * sgn)
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        q = min(2.2, 2 / max(mx * mx + my * my, .2))
        out.append((bx + mx * d * q, by + my * d * q))
    return out


collection('Cursor')


class Cursor:
    SHAPE = [(0, 0), (0, 35), (8.2, 27.3), (14, 40.5), (20, 38), (14.3, 25), (25, 25)]

    def __init__(s):
        s.n = N('cursor', world, 1000, 1900, z=.7)
        shape(s.n, _grow([(x + 2.5, y + 5) for x, y in s.SHAPE], 4), 0, 0, '000000', -.05, .35, 'cursor shadow')
        shape(s.n, _grow(s.SHAPE, 2.6), 0, 0, 'ffffff', 0, name='cursor edge')
        shape(s.n, s.SHAPE, 0, 0, '0b0b10', .01, name='cursor')
        s.x, s.y, s.z = 1000, 1900, .7

    def size(s):
        return CAM['W'] / 1750

    def to(s, t0, t1, x, y=None, z=None):
        """Moves to a part, or to a place (x, y). A part's depth is used, so the cursor stays in front of it."""
        if y is None:
            x, y, depth = where(x)
            z = depth + .35 if z is None else z
        z = s.z if z is None else z
        key(s.n, 'location', 0, t0, t1, (x - 800) / 100, 'io')       # two different curves make the path bend a little,
        key(s.n, 'location', 1, t0, t1, (470 - y) / 100, 'soft')     # as a hand does
        key(s.n, 'location', 2, t0, t1, z, 'out')
        scale(s.n, t0, t1, s.size())
        s.x, s.y, s.z = x, y, z

    def down(s, t):
        scale(s.n, t - .07, t, s.size() * .8, 'out')

    def up(s, t):
        scale(s.n, t, t + .16, s.size(), 'out')

    def click(s, t, quiet=False, col='ffffff'):
        s.down(t)
        s.up(t + .06)
        k = s.size()
        r = N('click', world, s.x, s.y, z=s.z - .04)
        ring(r, 0, 0, 34 * k, col, width=.11)
        show(r, t, t + .5)
        preset(r, 'scale', 0, .25)
        preset(r, 'scale', 1, .25)
        scale(r, t, t + .48, (1.25, 1.25, None), 'out')
        fade(r, t + .08, t + .48, 0., 'lin')
        if not quiet:
            sound(t, 'click')

    def click_on(s, t, n, lead=.85, dx=0., dy=0.):
        """Moves to a part, rests a moment, clicks at t, and lets the part react."""
        x, y, z = where(n, dx, dy)
        s.to(t - lead - .22, t - .22, x, y, z + .35)
        s.click(t)
        if hasattr(n, 'press'):
            n.press(t)

    def drag(s, t0, t1, n, x=None, y=None, ease='io'):
        """Takes a part by its middle and moves its top-left corner to (x, y) in the part's own group."""
        s.down(t0)
        bx, by, z = where(n)
        move(n, t0, t1, x, y, ease=ease)
        ex, ey, _ = where(n)
        key(s.n, 'location', 0, t0, t1, (s.x + ex - bx - 800) / 100, ease)
        key(s.n, 'location', 1, t0, t1, (470 - s.y - ey + by) / 100, ease)
        s.x, s.y = s.x + ex - bx, s.y + ey - by
        s.up(t1 + .05)


cursor = Cursor()

# ── background ───────────────────────────────────────────────────────────────
_back = []


def backdrop(col='0c0a16', glows=('5b2fb0', '0f6f8f', '8a2c6b'), strength=.5):
    """One dark colour with slow coloured glows behind the windows; they also colour the windows' edges."""
    collection('Background')
    n = N('background', world, 0, 0, 1600, 940, -22)
    _back.append(n)
    for i in range(7):
        disc(n, -900 + 2350 * i, (-300, 1300, -500, 900)[i % 4], 2400, glows[i % len(glows)], 0, strength * (1.1, .9, .75)[i % 3], 'glow', soft=True)
    w = bpy.data.worlds.new('world')
    scene.world = w
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (*rgb(col), 1)
    for (x, y, z, e, size), c in zip(((-14, 9, 6, 1500, 7), (15, 6, 5, 1200, 7), (0, -13, 8, 500, 9)), glows * 3):
        ld = bpy.data.lights.new('light', 'AREA')
        ld.energy, ld.size, ld.color, ld.use_shadow = e, size, rgb(mixed(c, 'ffffff', .45)), False
        lo = bpy.data.objects.new('light', ld)
        scene.collection.objects.link(lo)
        lo.location = (x, y, z)
        lo.rotation_euler = (-lo.location).to_track_quat('-Z', 'Y').to_euler()
        lo.parent = rig.o


def dim(t0, t1, a=.8):
    """Darkens the app, so that something on hud (the part fixed to the picture) stands out."""
    d = plate(hud, -60, -60, 2040, 1200, '07060d', z=-1.2, blend=True, name='dim')
    show(d, t0, t1)
    fade_in(d, t0, t0 + .35, a)
    fade(d, t1 - .35, t1, 0.)


# ── windows ──────────────────────────────────────────────────────────────────
_metal = {}


def edge_metal():
    if UI['edge'] not in _metal:
        _metal[UI['edge']] = metal('window edge', UI['edge'])
    return _metal[UI['edge']]


def shadow(n, dark=.75, z=-.9):
    disc(n, n.w / 2, n.h / 2 + 60, 100, '000000', z, dark, 'shadow', soft=True).scale = (n.w / 100 * .78, n.h / 100 * .95, 1)


class Window(N):
    """kind: 'mac', 'browser', 'phone' or 'plain' (no bar). Put things into .body, which begins below the bar."""
    BAR = dict(mac=52, browser=66, phone=64, plain=0)

    def __init__(s, name='window', x=0, y=0, w=1600, h=940, kind='mac', title='', url='', z=0., parent=None, thick=.32):
        super().__init__(name, parent or world, x, y, w, h, z)
        r, e, top = (64, 11, s.BAR[kind]) if kind == 'phone' else (24, 2.5, s.BAR[kind])
        shadow(s)
        plate(s, 0, 0, w, h, r=r, thick=thick, material=edge_metal(), name='window body', seg=12)
        plate(s, e, e, w - 2 * e, h - 2 * e, UI['back'], r=r - e, z=.012, name='window front', seg=12)
        if kind in ('mac', 'browser'):
            plate(s, e, e, w - 2 * e, top - e, UI['bar'], r=r - e, z=.014, name='bar', seg=12)
            plate(s, e, top - 26, w - 2 * e, 26, UI['bar'], z=.016, name='bar')
            plate(s, e, top, w - 2 * e, 1.5, UI['line'], z=.018, name='line')
            for i, c in enumerate(('ff5f57', 'febc2e', '28c840')):
                disc(s, 30 + i * 25, top / 2, 8, c, .03)
        if kind == 'browser':
            plate(s, 180, 12, w - 360, top - 24, UI['field'], r=12, z=.02, name='address')
            text(s, url, w / 2, top / 2 + 7.5, 21, 'd', 'ui', .03, 'CENTER')
        elif kind == 'phone':
            plate(s, w / 2 - 54, 24, 108, 30, '000000', r=15, z=.03, name='camera')
            text(s, '9:41', 62, 47, 21, 'w', 'ui', .03, 'CENTER')
        if title and kind != 'phone':
            text(s, title, w / 2, top / 2 + 7.5, 21, 'd', 'ui', .03, 'CENTER')
        s.body = N('inside ' + name, s, 0, top, w, h - top, .02)


class Dialog(N):
    """A smaller window in front of the others. .open(t), .close(t), or .fly(t, part) to shrink it into that part."""

    def __init__(s, x, y, w, h, title='', z=1.1, parent=None):
        super().__init__('dialog ' + title, parent or world, x, y, w, h, z)
        shadow(s, .85, -.5)
        plate(s, 0, 0, w, h, r=26, thick=.22, material=edge_metal(), name='dialog body', seg=10)
        plate(s, 2, 2, w - 4, h - 4, UI['bar'], r=24, z=.01, seg=10)
        if title:
            text(s, title, 36, 56, 30, 'w', 'head', .03)
        never(s)

    def open(s, t):
        pop(s, t, .4, .7)
        sound(t, 'pop')

    def close(s, t):
        unpop(s, t)

    def fly(s, t, n, d=.5):
        (ax, ay, _), (bx, by, bz) = where(s), where(n)
        key(s, 'location', 0, t, t + d, now(s, 'location', 0) + (bx - ax) / 100, 'in')
        key(s, 'location', 1, t, t + d, now(s, 'location', 1) - (by - ay) / 100, 'in')
        key(s, 'location', 2, t, t + d, bz + .3, 'in')
        scale(s, t, t + d, .05, 'in')
        fade(s, t + d * .6, t + d, 0.)
        hide_at(s, t + d)
        sound(t + .1, 'whoosh')


def never(n):
    """Hidden until show(), show_from() or pop()."""
    from kit import _vis
    _vis[id(n)] = (n, [])


# ── small parts ──────────────────────────────────────────────────────────────
_ICON = {'plus': [(10.2, 4), (13.8, 4), (13.8, 10.2), (20, 10.2), (20, 13.8), (13.8, 13.8), (13.8, 20), (10.2, 20), (10.2, 13.8), (4, 13.8), (4, 10.2), (10.2, 10.2)],
         'check': [(3.6, 12.6), (6.1, 10.1), (10, 14), (18, 6), (20.5, 8.5), (10, 19)],
         'play': [(7, 4.5), (19.5, 12), (7, 19.5)], 'down': [(4.6, 9.4), (6.8, 7.2), (12, 12.4), (17.2, 7.2), (19.4, 9.4), (12, 16.8)],
         'right': [(4, 10.4), (13.8, 10.4), (9.8, 6.4), (12.2, 4), (20.2, 12), (12.2, 20), (9.8, 17.6), (13.8, 13.6), (4, 13.6)],
         'folder': [(2.5, 5.5), (9.5, 5.5), (11.8, 8), (21.5, 8), (21.5, 19), (2.5, 19)], 'page': [(5, 2.5), (14, 2.5), (19, 7.5), (19, 21.5), (5, 21.5)],
         'home': [(12, 3), (21.5, 11.5), (18.8, 11.5), (18.8, 20.5), (5.2, 20.5), (5.2, 11.5), (2.5, 11.5)],
         'mail': [(2.5, 6), (12, 14), (21.5, 6), (21.5, 19), (2.5, 19)], 'bolt': [(13.5, 2), (5, 13.5), (11, 13.5), (10, 22), (19, 9.5), (13, 9.5)],
         'star': [(12 + (9.6 if i % 2 == 0 else 4.1) * math.sin(math.pi * i / 5), 12.4 - (9.6 if i % 2 == 0 else 4.1) * math.cos(math.pi * i / 5)) for i in range(10)],
         'heart': [(12 + .56 * 16 * math.sin(a) ** 3, 11.2 - .56 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)))
                   for a in (2 * math.pi * i / 40 for i in range(40))]}


def icon(p, kind, cx, cy, size=26, col='w', z=.02):
    """plus, x, check, play, down, right, folder, page, home, mail, bolt, star, heart, gear, search, dot, ring, person, menu"""
    col, k = COL.get(col, col), size / 24
    n = N('icon ' + kind, p, cx - size / 2, cy - size / 2, size, size, z)
    if kind == 'x':
        c = math.sqrt(.5) * 1.1
        shape(n, [(((a - 12) - (b - 12)) * c * k, ((a - 12) + (b - 12)) * c * k) for a, b in _ICON['plus']], size / 2, size / 2, col)
    elif kind == 'search':
        ring(n, 10.5 * k, 10.5 * k, 7.6 * k, col, width=.28)
        shape(n, [((a - 12) * k, (b - 12) * k) for a, b in ((14.6, 16.6), (16.6, 14.6), (21.6, 19.6), (19.6, 21.6))], size / 2, size / 2, col)
    elif kind == 'gear':
        ring(n, 12 * k, 12 * k, 7.6 * k, col, width=.46)
        for i in range(8):
            c, q = math.cos(math.pi * i / 4) * k, math.sin(math.pi * i / 4) * k
            shape(n, [(a * c - b * q, a * q + b * c) for a, b in ((-2.1, -6.5), (-1.6, -10.4), (1.6, -10.4), (2.1, -6.5))], size / 2, size / 2, col)
    elif kind == 'person':
        disc(n, 12 * k, 7.5 * k, 4.6 * k, col)
        shape(n, [(8.6 * k * math.cos(a), -7.4 * k * math.sin(a)) for a in (math.pi * i / 16 for i in range(17))], 12 * k, 21 * k, col)
    elif kind == 'menu':
        for i in range(3):
            plate(n, 3.5 * k, (5.6 + 5.4 * i) * k, 17 * k, 2.4 * k, col, r=k)
    elif kind in ('dot', 'ring'):
        (disc if kind == 'dot' else ring)(n, 12 * k, 12 * k, 8 * k, col)
    else:
        shape(n, [((a - 12) * k, (b - 12) * k) for a, b in _ICON[kind]], size / 2, size / 2, col)
    return n


class Swap:
    """A piece of text that is replaced by another one at given moments."""

    def __init__(s, p, x, y, **kw):
        s.p, s.x, s.y, s.kw, s.cur = p, x, y, kw, None

    def set(s, t, words, **kw):
        if s.cur is not None:
            hide_at(s.cur, t)
        s.cur = text(s.p, words, s.x, s.y, **{**s.kw, **kw})
        show_from(s.cur, t)
        return s.cur


class Button(N):
    """kind: 'fill' (coloured), 'soft' (quiet) or 'text' (only words until the cursor is on it)."""

    def __init__(s, p, x, y, label='', w=None, h=50, kind='fill', col=None, F=23, icon_=None, z=.02):
        col = COL.get(col, col) or (UI['accent'] if kind == 'fill' else UI['text'])
        left = h * .42 + (F * 1.15 + (12 if label else 0) if icon_ else 0)
        w = w or (left + width(label, 'ui', F) + h * .42 if label else h)
        super().__init__('button ' + (label or str(icon_)), p, x, y, w, h, z)
        s.col = col if kind == 'fill' else UI['field']
        s.kind, fg = kind, ink(col) if kind == 'fill' else col
        s.back = plate(s, 0, 0, w, h, s.col, r=h * .27, dyn=True, alpha=0. if kind == 'text' else 1., name='button back')
        free = (w - (left + (width(label, 'ui', F) if label else 0) + h * .42)) / 2 if label else 0
        if icon_:
            icon(s, icon_, free + h * .42 + F * .57 if label else w / 2, h / 2, F * 1.15, fg, .012)
        if label:
            text(s, label, free + left, h / 2 + F * .355, F, fg, 'ui', .012)

    def hover(s, t0, t1):
        if s.kind == 'text':
            key(s.back, 'color', 3, t0, t0 + .12, .9, 'lin')
            key(s.back, 'color', 3, t1, t1 + .2, 0., 'lin')

    def press(s, t):
        s.hover(t - .2, t + .3)
        scale(s, t - .02, t + .06, .93, 'out')
        scale(s, t + .09, t + .25, 1., 'out')
        tint(s.back, t - .02, t + .05, mixed(s.col, 'ffffff' if ink(s.col) == 'ffffff' else '000000', .28))
        tint(s.back, t + .1, t + .35, s.col)


def typed(p, s, x, y, t, dt=.075, F=24, col='w', font='mono', z=0., quiet=False):
    """Letters that appear one by one. Returns (objects, time when done, x after the last letter)."""
    out = []
    for i, ch in enumerate(s):
        if ch != ' ':
            o = text(p, ch, x + (width(s[:i], font, F) if i else 0), y, F, col, font, z)
            show_from(o, t + i * dt)
            out.append(o)
        if not quiet:
            sound(t + i * dt, 'type')
    return out, t + len(s) * dt, x + width(s, font, F)


def lines(p, x, y, items, t=0., dt=.16, F=22, LH=33, font='mono', z=.01, col='w'):
    """Lines of text that appear one after another. Returns the text objects."""
    out = []
    for i, s in enumerate(items):
        if s:
            o = text(p, s, x, y + i * LH, F, col, font, z)
            show_from(o, t + i * dt)
            out.append(o)
    return out


class Field(N):
    """A box to type into. .press(t) puts the text cursor in; .type(t, words) returns when the last letter is there."""

    def __init__(s, p, x, y, w, label='', hint='', h=60, F=25, z=.02):
        super().__init__('field ' + (label or hint), p, x, y, w, h, z)
        s.F, s.base, s.said = F, h / 2 + F * .355, []
        if label:
            text(s, label, 2, -14, F * .82, 'd', 'ui', .01)
        s.edge = plate(s, 0, 0, w, h, UI['line'], r=14, dyn=True, name='field edge')
        plate(s, 2, 2, w - 4, h - 4, UI['field'], r=12, z=.006, name='field')
        s.hint = text(s, hint, 20, s.base, F, 'd', 'ui', .012) if hint else None
        s.caret = plate(s, 20, h / 2 - F * .55, 2.6, F * 1.1, UI['accent'], z=.014, name='text cursor')
        never(s.caret)

    def press(s, t):
        tint(s.edge, t, t + .12, UI['accent'])
        show_from(s.caret, t)

    def type(s, t, words, dt=.07, quiet=False):
        if s.hint:
            hide_at(s.hint, t)
        s.said, end, _ = typed(s, words, 20, s.base, t, dt, s.F, 'w', 'ui', .012, quiet)
        for i in range(len(words)):
            x = 22 + width(words[:i + 1], 'ui', s.F)
            key(s.caret, 'location', 0, t + i * dt, t + i * dt, (x + 1.3 - s.w / 2) / 100, 'hold')
        return end

    def leave(s, t):
        tint(s.edge, t, t + .15, UI['line'])
        hide_at(s.caret, t)


class Toggle(N):
    """A switch. .press(t) flips it."""

    def __init__(s, p, x, y, on=False, h=40, z=.02):
        super().__init__('switch', p, x, y, h * 1.7, h, z)
        s.on = on
        s.back = plate(s, 0, 0, s.w, h, UI['accent'] if on else UI['line'], r=h / 2, dyn=True, seg=12)
        s.knob = N('knob', s, s.w - h + 4 if on else 4, 4, h - 8, h - 8, .01)
        disc(s.knob, h / 2 - 4, h / 2 - 4, h / 2 - 4, 'ffffff')

    def press(s, t):
        s.on = not s.on
        move(s.knob, t, t + .22, s.w - s.h + 4 if s.on else 4, ease='out')
        tint(s.back, t, t + .2, UI['accent'] if s.on else UI['line'])


class Check(N):
    """A box to tick, with its words. .press(t) ticks it or takes the tick away."""

    def __init__(s, p, x, y, label='', on=False, size=30, F=23, z=.02):
        super().__init__('tick box ' + label, p, x, y, size, size, z)
        s.on = on
        s.box = plate(s, 0, 0, size, size, UI['accent'] if on else UI['line'], r=size * .25, dyn=True)
        s.tick = icon(s, 'check', size / 2, size / 2, size * .78, ink(UI['accent']), .01)
        if not on:
            never(s.tick)
        if label:
            text(s, label, size + 14, size / 2 + F * .355, F, 'w', 'ui', .01)

    def press(s, t):
        s.on = not s.on
        tint(s.box, t, t + .1, UI['accent'] if s.on else UI['line'])
        if s.on:
            pop(s.tick, t + .02, .22, .4)
        else:
            hide_at(s.tick, t)


class _Item(N):
    def press(s, t):
        s.p.point(t - .25, s.i)
        s.p.close(t + .12)


class Menu(N):
    """A list that opens on a click: m.open(t), then cursor.click_on(t2, m.rows[1]) picks the second and closes it."""

    def __init__(s, p, x, y, items, w=None, F=23, H=50, z=.5):
        w = w or max(width(plain(i), 'ui', F) for i in items) + 60
        super().__init__('menu', p, x, y, w, H * len(items) + 16, z)
        shadow(s, .5, -.2)
        plate(s, 0, 0, w, s.h, mixed(UI['bar'], 'ffffff', .06), r=16, thick=.05)
        frame(s, 0, 0, w, s.h, 16, 1.5, UI['line'], z=.004)
        s.mark = plate(s, 8, 8, w - 16, H, UI['accent'], r=10, z=.006, name='picked')
        never(s.mark)
        s.rows, s.seen = [], False
        for i, words in enumerate(items):
            r = _Item('item ' + plain(words), s, 8, 8 + i * H, w - 16, H, .012)
            r.i = i
            text(r, words, 20, H / 2 + F * .355, F, 'w', 'ui')
            s.rows.append(r)
        never(s)

    def open(s, t):
        pop(s, t, .2, .92, 'out')

    def point(s, t, i):
        if s.seen:
            move(s.mark, t, t + .1, y=s.rows[i].h * (i + .5) + 8, parent=s, ease='out')
        else:
            move(s.mark, t, t, y=s.rows[i].h * (i + .5) + 8, parent=s)
            show_from(s.mark, t)
            s.seen = True

    def close(s, t):
        unpop(s, t, .12)


class Row(N):
    """One line of a list. .press(t) selects it, .tick(t) marks it as done."""

    def __init__(s, p, x, y, w, h, title, sub='', ticks=False, icon_=None, F=25, back=True):
        super().__init__('row ' + plain(title), p, x, y, w, h, .02)
        s.ticks, left = ticks, 24
        s.back = plate(s, 0, 0, w, h, UI['field'], r=14, dyn=True, alpha=1. if back else 0., name='row back')
        if ticks:
            ring(s, 38, h / 2, 15, UI['dim'], .01, .15)
            s.full = N('done', s, 23, h / 2 - 15, 30, 30, .012)
            disc(s.full, 15, 15, 15, UI['good'])
            icon(s.full, 'check', 15, 15.5, 21, ink(UI['good']), .004)
            never(s.full)
            left = 72
        elif icon_:
            icon(s, icon_, 36, h / 2, F * 1.1, 'd', .012)
            left = 68
        s.left, s.base = left, h / 2 + F * .355
        s.title, s.tw = text(s, title, left, s.base, F, 'w', 'ui', .012), width(plain(title), 'ui', F)
        s.sub = text(s, sub, w - 24, s.base, F * .84, 'd', 'ui', .012, 'RIGHT') if sub else None

    def press(s, t):
        key(s.back, 'color', 3, t, t + .1, 1., 'lin')
        tint(s.back, t, t + .12, mixed(UI['field'], UI['accent'], .45))

    def calm(s, t):
        tint(s.back, t, t + .2, UI['field'])
        key(s.back, 'color', 3, t, t + .2, alpha0[s.back.name], 'lin')

    def tick(s, t, strike=True):
        pop(s.full, t, .3, .3)
        sound(t + .05, 'good')
        if strike:
            o = plate(s, 0, 0, 100, 100, UI['dim'], dyn=True, z=.02, name='crossed out')
            show_from(o, t + .1)
            rect(o, s, t, t, s.left - 4, s.h / 2 - 1, 0, 2.6)
            rect(o, s, t + .1, t + .4, s.left - 4, s.h / 2 - 1, s.tw + 8, 2.6, 'out')
            fade(s.title, t + .1, t + .4, .5)


class Rows(N):
    """A list whose rows can come, go and move. items: titles or (title, sub)."""

    def __init__(s, p, x, y, w, items=(), H=70, gap=12, ticks=False, icons=None, F=25, back=True):
        super().__init__('list', p, x, y, w, H, .01)
        s.H, s.gap, s.kw, s.rows = H, gap, dict(ticks=ticks, F=F, back=back), []
        for i, it in enumerate(items):
            s.rows.append(s._row(i, it, icons[i] if icons else None))

    def _row(s, i, it, icon_=None):
        title, sub = it if isinstance(it, tuple) else (it, '')
        return Row(s, 0, i * (s.H + s.gap), s.w, s.H, title, sub, icon_=icon_, **s.kw)

    def add(s, t, title, sub='', i=0, icon_=None):
        """A new row at place i; the ones below make room. Returns it."""
        r = s._row(i, (title, sub), icon_)
        for k, old in enumerate(s.rows[i:], i + 1):
            move(old, t, t + .35, y=k * (s.H + s.gap), ease='out')
        s.rows.insert(i, r)
        pop(r, t + .08, .35, .9)
        return r

    def remove(s, t, r):
        i = s.rows.index(r)
        unpop(r, t, .2)
        s.rows.pop(i)
        for k, old in enumerate(s.rows[i:], i):
            move(old, t + .12, t + .45, y=k * (s.H + s.gap), ease='out')


class Sidebar(N):
    """The column on the left of a window. items: words or (icon, words). .press on a row selects it."""

    def __init__(s, win, items, w=300, title='', picked=0):
        super().__init__('sidebar', win.body, 2.5, 1.5, w, win.body.h - 4, .004)
        plate(s, 0, 0, w, s.h, UI['side'], r=0, name='sidebar back')
        plate(s, 0, s.h - 24, 24, 24, UI['side'])
        plate(s, w, 0, 1.5, s.h, UI['line'], z=.002)
        y = 24
        if title:
            text(s, title, 28, 62, 32, 'w', 'head', .01)
            y = 100
        s.mark = plate(s, 14, y + picked * 58, w - 28, 50, mixed(UI['side'], UI['accent'], .3), r=12, z=.004, name='picked')
        s.rows, s.y = [], y
        for i, it in enumerate(items):
            ic, words = it if isinstance(it, tuple) else (None, it)
            r = _Place('sidebar: ' + words, s, 14, y + i * 58, w - 28, 50, .01)
            r.i = i
            if ic:
                icon(r, ic, 30, 25, 25, 'a')
            text(r, words, 58 if ic else 20, 25 + 8.5, 24, 'w', 'ui')
            s.rows.append(r)

    def pick(s, t, i):
        move(s.mark, t, t + .22, y=s.y + i * 58 + 25, parent=s, ease='out')


class _Place(N):
    def press(s, t):
        s.p.pick(t, s.i)


class Terminal(N):
    """A terminal. .run(t, 'npm test', ['[g]all 12 passed[/]']) types, answers, and returns when it is done."""

    def __init__(s, p, x, y, w, h, title='', prompt='[a]~/project[/] [d]$[/] ', F=25, LH=40, z=.02):
        super().__init__('terminal ' + title, p, x, y, w, h, z)
        s.F, s.LH, s.prompt, s.y, s.old = F, LH, prompt, 30 if not title else 78, []
        frame(s, 0, 0, w, h, 14, 1.8, UI['line'], z=.004)
        plate(s, 0, 0, w, h, '0b0b10', r=14)
        if title:
            text(s, title, w / 2, 38, 20, 'd', 'ui', .01, 'CENTER')
        s.caret = plate(s, 0, 0, F * .56, F * 1.15, UI['dim'], z=.01, name='text cursor')
        s._ask(0)

    def _put(s, t, words):
        s.y += s.LH
        if s.y > s.h - 14:
            print('  the terminal is full: ' + plain(words)[:40])
        o = text(s, words, 28, s.y, s.F, 'f4f4f8', 'mono', .012)
        show_from(o, t)
        s.old.append(o)

    def _at(s, t, x):
        key(s.caret, 'location', 0, t, t, (x + s.F * .3 - s.w / 2) / 100, 'hold')
        key(s.caret, 'location', 1, t, t, (s.h / 2 - s.y + s.F * .33) / 100, 'hold')

    def _ask(s, t):
        s._put(t, s.prompt)
        s.x = 28 + width(plain(s.prompt), 'mono', s.F)
        s._at(t, s.x)

    def run(s, t, command, out=(), dt=.055, gap=.14, wait=.4):
        got, end, x = typed(s, command, s.x, s.y, t, dt, s.F, 'f4f4f8', 'mono', .012)
        s.old += got
        for i in range(len(command)):
            s._at(t + i * dt, s.x + width(command[:i + 1], 'mono', s.F))
        end += .2
        sound(end, 'key')
        for i, ln in enumerate(out):
            if ln:
                s._put(end + wait + i * gap, ln)
            else:
                s.y += s.LH
        end += wait + len(out) * gap
        s._ask(end)
        return end

    def clear(s, t):
        for o in s.old:
            hide_at(o, t)
        s.old, s.y = [], 78 if s.y >= 78 and s.kids else 30
        s._ask(t)


class Progress(N):
    """A bar that fills: p.to(t0, t1, .6)"""

    def __init__(s, p, x, y, w, h=16, col='a', z=.02):
        super().__init__('progress', p, x, y, w, h, z)
        col = COL.get(col, col)
        plate(s, 0, 0, w, h, UI['line'], r=h / 2)
        disc(s, h / 2, h / 2, h / 2, col, .006)
        s.fill = plate(s, 0, 0, 100, 100, col, z=.006)
        s.end = disc(s, h / 2, h / 2, h / 2, col, .006)
        rect(s.fill, s, 0, 0, h / 2, 0, 0, h)

    def to(s, t0, t1, share, ease='soft'):
        w = (s.w - s.h) * share
        rect(s.fill, s, t0, t1, s.h / 2, 0, w, s.h, ease)
        move(s.end, t0, t1, s.h / 2 + w, parent=s, ease=ease)


def bars(p, x, y, w, h, values, t, col='a', labels=None, dt=.06, z=.02):
    """Columns that grow one after another. values: 0 to 1. Returns the group."""
    n = N('chart', p, x, y, w, h, z)
    step = w / len(values)
    plate(n, 0, h, w, 2, UI['line'])
    for i, v in enumerate(values):
        o = plate(n, 0, 0, 100, 100, COL.get(col, col), z=.004, name='column')
        rect(o, n, 0, 0, i * step + step * .18, h, step * .64, 0)
        rect(o, n, t + i * dt, t + i * dt + .5, i * step + step * .18, h - v * h, step * .64, v * h, 'out')
        if labels:
            text(n, labels[i], i * step + step / 2, h + 34, 20, 'd', 'ui', .004, 'CENTER')
    return n


def mark(t0, t1, n, pad=10, col='a', r=18, t=4):
    """Draws the eye to a part with a coloured outline."""
    o = frame(n, -pad, -pad, n.w + 2 * pad, n.h + 2 * pad, r, t, COL.get(col, col), z=.25, name='marked')
    show(o, t0, t1)
    fade_in(o, t0, t0 + .15)
    for i in (0, 1):
        preset(o, 'scale', i, 1.12)
        key(o, 'scale', i, t0, t0 + .35, 1., 'out')
    fade(o, t1 - .25, t1, 0.)


def toast(t0, t1, title, sub='', icon_='check', col='g', F=27):
    """A notification in the upper right corner of the picture."""
    w, h = max(width(title, 'ui', F), width(sub, 'ui', F * .82) if sub else 0) + 138, 104 if sub else 84
    n = N('notification ' + title, hud, 1920 - 44 - w, 40, w, h, .1)
    plate(n, 0, 0, w, h, '1b1a28', r=24, z=-.02)
    frame(n, 0, 0, w, h, 24, 1.6, '403d58', z=-.01)
    c = COL.get(col, col)
    disc(n, 52, h / 2, 26, c, 0)
    icon(n, icon_, 52, h / 2, 34, ink(c), .01)
    text(n, title, 96, 46 if sub else h / 2 + F * .355, F, 'ffffff', 'ui')
    if sub:
        text(n, sub, 96, 80, F * .82, 'b9bbd0', 'ui')
    show(n, t0, t1)
    preset(n, 'location', 0, n.o.location[0] + .9)
    move(n, t0, t0 + .4, 1920 - 44 - w, ease='out')
    fade_in(n, t0, t0 + .2)
    fade(n, t1 - .25, t1, 0.)
    sound(t0, 'ding')


# ── first and last seconds ───────────────────────────────────────────────────
def opening(t1, words, sub='', size=104, x=110, y=300):
    """Big words beside the app, which stands at an angle. Fly to the first scene from t1 on, with cam() or look()."""
    collection('Camera and captions')
    key(rig, 'rotation_euler', 0, 0, 0, math.radians(13))
    key(rig, 'rotation_euler', 1, 0, 0, math.radians(24))
    key(rig, 'location', 0, 0, 0, (215 - 800) / 100)
    key(rig, 'location', 1, 0, 0, 0.)
    key(cam_o, 'location', 2, 0, 0, 3000 * .01 / .6)
    n = N('title', hud, x, y, 900, 420)
    words = words.split('\n')
    for i, w in enumerate(words):
        text(n, w, 0, 110 + i * 114, size, 'ffffff', 'head')
    if sub:
        text(n, sub, 4, 110 + len(words) * 114 - 34, 41, 'c9cbe2', 'body')
    fade(n, t1 - .1, t1 + .3, 0.)
    hide_at(n, t1 + .3)
    turn(rig, 0, t1, 10, 17, 0, 'soft')


def ending(t, words, sub='', hold=3.6, size=92):
    """The app steps back into the dark and the last words stay. Returns the film's end."""
    end = t + hold
    dim(t, end + 1.5, .9)
    n = N('last words', hud, 0, 390, 1920, 260, .1)
    text(n, words, 960, 130, size, 'ffffff', 'head', 0, 'CENTER')
    if sub:
        text(n, sub, 960, 214, 40, 'c9cbe2', 'body', 0, 'CENTER')
    pop(n, t + .25, .5, .94, 'out')
    sound(t + .3, 'good')
    o = plate(hud, -80, -80, 2080, 1240, '05040a', z=1.2, blend=True, name='fade to dark')
    show_from(o, end - 1.)
    fade_in(o, end - .9, end - .05)
    return end


def finish(name='Tour'):
    """Writes the animation and the picture settings. run() in output.py calls it."""
    if not _back:
        backdrop()
    for i in range(2):
        key(sway, 'rotation_euler', i, 0, .01, 0.)
    flush([world, hud])
    for fc in sway.o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:    # the camera is never quite still
        m = fc.modifiers.new('NOISE')
        m.scale, m.strength, m.phase = 5 * FPS, math.radians(1.5), 10 + fc.array_index * 50
    r = scene.render
    r.engine = 'BLENDER_EEVEE'
    r.resolution_x, r.resolution_y, r.fps = 1920, 1080, FPS
    r.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    e = scene.eevee
    e.taa_render_samples = int(os.environ.get('SAMPLES', 24))
    e.use_raytracing = False
    e.use_fast_gi = False
    e.use_shadows = False
    blur = int(os.environ.get('BLUR', 0))
    r.use_motion_blur = blur > 0
    r.motion_blur_shutter = .5 * FPS / 60
    e.motion_blur_steps = max(blur, 1)
    e.motion_blur_max = 256
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 12
    r.use_persistent_data = True
    bpy.data.scenes.remove(bpy.data.scenes['measure'])
    scene.name = name

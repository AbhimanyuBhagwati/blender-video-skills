"""A small engine for teaching films. A lesson is a list of scenes; a scene is a few spoken lines plus a function
that draws one picture at time t. The voice comes first: every line is spoken, measured, and the drawing is
told when each line starts (its beats), so the pictures always move with the words.

    L = Lesson('L01', 'Walking downhill', BLUE, number=1, part='How machines learn')

    @L.scene("A model makes a guess.", "Then we measure how wrong it was.")
    def guess(g, t, b):                      # g: the pen, t: seconds into the scene, b: when each line starts
        g.title('The error', 'How wrong a guess is', ramp(t, 0))
        g.card(140, 400, 500, 200, 'Guess', '3.2 kg', ramp(t, b[0]))
        g.card(800, 400, 500, 200, 'Truth', '4.0 kg', ramp(t, b[1]))

    films = [L]                              # make.py looks for this

Drawing is done with skia (pip install skia-python) at 1920 x 1080, 30 pictures a second. Nothing here needs
Blender: 3D clips are rendered once by clips.py and played as pictures, with labels placed by this engine.
"""
import functools
import hashlib
import json
import math
import os
import pathlib
import re
import subprocess
import sys

import numpy as np
import skia

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
W, H, FPS = 1920, 1080, 30
CLIPS = HERE / 'build' / 'clips'
VOICE = HERE / 'voice'

# ── colours ──────────────────────────────────────────────────────────────────
BG, INK, MUTED, FAINT, PALE, WHITE = '#f6f7f9', '#16181d', '#5b616b', '#d5d9df', '#e9ecf0', '#ffffff'
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREEN, VIOLET, RED = '#257de0 #f47230 #00b894 #f2a600 #ee7fac #008a17 #6a4ce2 #ec4647'.split()
GOOD, BAD, GREY = '#0a8f1e', '#dc3c3d', '#a9b1bc'


def ease(x):
    x = min(1., max(0., x))
    return 1 - (1 - x) ** 3


def ramp(t, a, d=.6):
    """0 before a, then up to 1 over d seconds: the usual way to fade something in at a moment."""
    return ease((t - a) / d) if d else float(t >= a)


def mix(a, b, k):
    return a + (b - a) * k


def col(h, a=1.):
    h = h.lstrip('#')
    return skia.Color(int(h[:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(255 * min(1, max(0, a))))


def blend(a, b, k):
    f = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join('%02x' % round(mix(x, y, k)) for x, y in zip(f(a), f(b)))


# ── letters ──────────────────────────────────────────────────────────────────
_fonts = skia.FontMgr.RefDefault()


def family(*names):
    return next((n for n in names if _fonts.matchFamily(n).count()), names[-1])


SANS = family('Avenir Next', 'Helvetica Neue', 'Segoe UI', 'Inter', 'Noto Sans', 'DejaVu Sans', 'Arial')
MONO = family('Menlo', 'SF Mono', 'JetBrains Mono', 'Consolas', 'DejaVu Sans Mono', 'Courier New')
WEIGHT = dict(regular=400, medium=500, demi=600, bold=700)


@functools.lru_cache(None)
def font(size, w='regular', fam=None):
    f = skia.Font(skia.Typeface(fam or SANS, skia.FontStyle(WEIGHT[w], 5, skia.FontStyle.kUpright_Slant)), size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


@functools.lru_cache(None)
def has(ch, fam):
    return font(30, 'regular', fam).unicharToGlyph(ord(ch)) != 0


def runs(t, fam):
    """Splits text where the font has no letter for a sign (arrows, maths), so another font draws those."""
    out = []
    for ch in t:
        f = fam if ch.isascii() or has(ch, fam) else next(
            (x for x in ('Helvetica Neue', 'STIX Two Math', 'Arial Unicode MS', 'Apple Symbols', 'Noto Sans Symbols', 'DejaVu Sans') if has(ch, x)), fam)
        if out and out[-1][0] == f:
            out[-1][1] += ch
        else:
            out.append([f, ch])
    return out


# ── code, maths, pictures ────────────────────────────────────────────────────
KEYWORDS = set('def import from lambda and or not None True False class with return if else elif for in while break continue '
               'try except raise yield async await pass fn let mut pub impl struct enum match use const static self Self '
               'function var new this public private void int float bool string'.split())
TOKEN = re.compile(r'(//.*|#(?!\[).*)|("[^"]*"|\'[^\']*\')|(\b\d[\d_.]*\b)|([A-Za-z_][A-Za-z0-9_]*!?)|(\s+)|(.)')
CODE = dict(c='#7d8897', s='#9fe0b4', n='#ffc078', k='#8fb8ff', t='#d7b3ff', x='#e8ecf2')
SMOOTH = skia.SamplingOptions(skia.CubicResampler.Mitchell())


@functools.lru_cache(400)
def image(path):
    return skia.Image.open(str(path))


@functools.lru_cache(16)
def labels(name):
    return json.loads((CLIPS / ('%s.labels.json' % name)).read_text())


def tex(formula, dpi=420):
    """A formula typeset by LaTeX, as a transparent picture (needs pdflatex and pdftocairo)."""
    out = HERE / 'build' / 'eq' / (hashlib.sha1(formula.encode()).hexdigest()[:16] + '.png')
    if out.exists():
        return out
    latex = next((str(p) for p in [*pathlib.Path.home().glob('Library/TinyTeX/bin/*/pdflatex'), *pathlib.Path.home().glob('.TinyTeX/bin/*/pdflatex')]),
                 'pdflatex')
    work = out.parent / ('tmp%d' % os.getpid())
    work.mkdir(parents=True, exist_ok=True)
    (work / 'e.tex').write_text(r'\documentclass{article}\usepackage{amsmath,amssymb}\begin{document}\setbox0\hbox{$\displaystyle '
                                + formula + r'$}\pdfpagewidth=\dimexpr\wd0+4pt\relax\pdfpageheight=\dimexpr\ht0+\dp0+4pt\relax'
                                r'\pdfhorigin=2pt\pdfvorigin=2pt\shipout\vbox{\box0}\end{document}')
    try:
        r = subprocess.run([latex, '-interaction=nonstopmode', '-halt-on-error', 'e.tex'], cwd=work, capture_output=True, text=True)
        subprocess.run(['pdftocairo', '-png', '-transp', '-r', str(dpi), '-singlefile', 'e.pdf', 'e'], cwd=work, check=True, capture_output=True)
    except (FileNotFoundError, subprocess.CalledProcessError) as e:
        raise SystemExit('formulas need LaTeX (pdflatex) and poppler (pdftocairo); see references/engine.md (%s)' % e)
    if r.returncode:
        raise SystemExit('LaTeX could not set %s:\n%s' % (formula, r.stdout[-600:]))
    (work / 'e.png').rename(out)
    for f in work.iterdir():
        f.unlink()
    work.rmdir()
    return out


# ── the pen ──────────────────────────────────────────────────────────────────
class Pen:
    """Draws one picture. Every call takes a, an opacity, so anything can fade in: a=ramp(t, b[1])."""

    def __init__(s, canvas):
        s.c = canvas

    def at(s, film, i, plan, t):
        s.film, s.i, s.P, s.t, s.b, s.T = film, i, plan, t, plan[i]['beats'], plan[i]['start'] + t

    def on(s, i, d=.5, pre=.1):
        """Fades in as spoken line i starts (0 if the scene has no line i)."""
        return ramp(s.t, s.b[i] - pre, d) if i < len(s.b) else 0.

    def step(s, *marks):
        """Index of the last of these moments that has passed, or -1."""
        return max([i for i, m in enumerate(marks) if s.t >= m] + [-1])

    def spread(s, i, n, pre=.3, post=.6):
        """n moments spread evenly over spoken line i: for things that appear one by one while it is said."""
        a = s.b[i] + pre
        z = (s.b[i + 1] if i + 1 < len(s.b) else s.P[s.i]['dur'] - 1) - post
        return [a + (z - a) * k / max(n, 1) for k in range(n)]

    # basic marks
    def paint(s, color, a=1., stroke=0):
        p = skia.Paint(AntiAlias=True, Color=col(color, a))
        if stroke:
            p.setStyle(skia.Paint.kStroke_Style)
            p.setStrokeWidth(stroke)
            p.setStrokeCap(skia.Paint.kRound_Cap)
            p.setStrokeJoin(skia.Paint.kRound_Join)
        return p

    def width(s, t, size, w='regular', fam=None):
        fam = fam or SANS
        return font(size, w, fam).measureText(t) if t.isascii() else sum(font(size, w, f).measureText(x) for f, x in runs(t, fam))

    def text(s, x, y, t, size=34, w='regular', color=INK, a=1., al='l', fam=None):
        """Text whose baseline starts at (x, y); al: l, c or r."""
        if a <= 0 or not t:
            return
        fam = fam or SANS
        x -= {'l': 0, 'c': .5, 'r': 1}[al] * s.width(t, size, w, fam)
        for f, z in ([[fam, t]] if t.isascii() else runs(t, fam)):
            f = font(size, w, f)
            s.c.drawString(z, x, y, f, s.paint(color, a))
            x += f.measureText(z)

    def wrap(s, x, y, t, size=34, width=800, lead=1.35, w='regular', color=INK, a=1., al='l', fam=None):
        """Text broken into lines of at most width pixels. Returns the y below it."""
        out, cur = [], ''
        for z in t.split():
            if cur and s.width(cur + ' ' + z, size, w, fam) > width:
                out.append(cur)
                cur = z
            else:
                cur = (cur + ' ' + z).strip()
        for i, ln in enumerate(out + [cur]):
            s.text(x, y + i * size * lead, ln, size, w, color, a, al, fam)
        return y + (len(out) + 1) * size * lead

    def box(s, x, y, w, h, color=WHITE, a=1., r=14, stroke=None, sw=2.5, shadow=False):
        if a <= 0 or w <= 0 or h <= 0:
            return
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r)
        if shadow:
            p = s.paint('#1b2430', a * .13)
            p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14))
            s.c.drawRRect(rr.makeOffset(0, 6), p)
        if color:
            s.c.drawRRect(rr, s.paint(color, a))
        if stroke:
            s.c.drawRRect(rr, s.paint(stroke, a, sw))

    def line(s, x1, y1, x2, y2, color=INK, sw=4, a=1., k=1.):
        """A line drawn k of the way (0 to 1), so it can grow."""
        if a > 0 and k > 0:
            s.c.drawLine(x1, y1, mix(x1, x2, k), mix(y1, y2, k), s.paint(color, a, sw))

    def arrow(s, x1, y1, x2, y2, color=MUTED, sw=4, a=1., k=1., head=16):
        if a <= 0 or k <= 0:
            return
        x, y = mix(x1, x2, k), mix(y1, y2, k)
        t = math.atan2(y2 - y1, x2 - x1)
        s.line(x1, y1, x - math.cos(t) * head * .7, y - math.sin(t) * head * .7, color, sw, a)
        p = skia.Path()
        p.moveTo(x, y)
        for d in (.5, -.5):
            p.lineTo(x - head * math.cos(t + d), y - head * math.sin(t + d))
        p.close()
        s.c.drawPath(p, s.paint(color, a))

    def dot(s, x, y, r, color=INK, a=1., stroke=0, ring=None):
        if a <= 0:
            return
        if ring:
            s.c.drawCircle(x, y, r + 3, s.paint(ring, a))
        s.c.drawCircle(x, y, r, s.paint(color, a, stroke))

    def poly(s, pts, color=INK, sw=5, a=1., k=1.):
        """A line through points, drawn k of the way."""
        if a <= 0 or len(pts) < 2:
            return
        n = (len(pts) - 1) * k
        p = skia.Path()
        p.moveTo(*pts[0])
        for q in pts[1:int(n) + 1]:
            p.lineTo(*q)
        if int(n) + 1 < len(pts):
            f, u, v = n - int(n), pts[int(n)], pts[int(n) + 1]
            p.lineTo(mix(u[0], v[0], f), mix(u[1], v[1], f))
        s.c.drawPath(p, s.paint(color, a, sw))

    def mark(s, x, y, ok, r=24, a=1.):
        """A round tick (ok) or cross."""
        s.dot(x, y, r, GOOD if ok else BAD, a)
        p, pth = s.paint(WHITE, a, r * .2), skia.Path()
        if ok:
            pth.moveTo(x - r * .42, y + r * .02)
            pth.lineTo(x - r * .1, y + r * .34)
            pth.lineTo(x + r * .44, y - r * .32)
        else:
            pth.moveTo(x - r * .34, y - r * .34)
            pth.lineTo(x + r * .34, y + r * .34)
            pth.moveTo(x + r * .34, y - r * .34)
            pth.lineTo(x - r * .34, y + r * .34)
        s.c.drawPath(pth, p)

    # things made of marks
    def person(s, x, y, size=60, color=BLUE, a=1.):
        if a <= 0:
            return
        s.dot(x, y - size * .42, size * .27, color, a)
        s.c.save()
        s.c.clipRect(skia.Rect.MakeXYWH(x - size, y - size * .08, size * 2, size * .56))
        s.c.drawOval(skia.Rect.MakeXYWH(x - size * .5, y - size * .08, size, size * 1.15), s.paint(color, a))
        s.c.restore()

    def page(s, x, y, w, h, a=1., lines=6, color=WHITE, head=True, stroke=None):
        """A document: a card with grey lines of 'text'."""
        s.box(x, y, w, h, color, a, 10, stroke, 4, True)
        p = w * .12
        g = (h - p * 2) / lines
        for i in range(lines):
            s.box(x + p, y + p + i * g, (w - 2 * p) * (.55 if i == 0 and head else [1, .92, .97, .7][i % 4]), g * .34,
                  MUTED if i == 0 and head else FAINT, a, 4)

    def card(s, x, y, w, h, title, sub='', a=1., color=None, size=34):
        """A white (or coloured) card with a title and a smaller line under it."""
        s.box(x, y, w, h, color or WHITE, a, 16, None, 0, True)
        ink, small = (WHITE, WHITE) if color else (INK, MUTED)
        s.text(x + w / 2, y + h / 2 + size * .35 - (size * .55 if sub else 0), title, size, 'demi', ink, a, 'c')
        if sub:
            s.text(x + w / 2, y + h / 2 + size * .95, sub, size * .68, 'medium', small, a, 'c')

    def chip(s, x, y, t, color=BLUE, a=1., size=26, fill=True, al='l'):
        """A small rounded tag. Returns its width."""
        w = s.width(t, size, 'demi') + size * 1.3
        x -= {'l': 0, 'c': .5, 'r': 1}[al] * w
        s.box(x, y, w, size * 1.75, color if fill else WHITE, a, size * .4, None if fill else color)
        s.text(x + size * .65, y + size * 1.22, t, size, 'demi', WHITE if fill else INK, a)
        return w

    def title(s, t, sub='', a=1.):
        s.text(140, 150, t, 58, 'bold', INK, a)
        s.text(140, 205, sub, 32, 'medium', MUTED, a)

    def label(s, x, y, t, color=INK, a=1., size=28, al='c'):
        """A word on a white tag: for pointing at things in 3D clips."""
        if a <= 0:
            return
        w = s.width(t, size, 'demi') + 28
        x0 = x - {'l': 0, 'c': .5, 'r': 1}[al] * w
        s.box(x0, y - size * .95, w, size * 1.5, WHITE, a * .92, 9, None, 0, True)
        s.text(x0 + 14, y + size * .16, t, size, 'demi', color, a)

    def bullets(s, x, y, items, first=0, width=1500, size=34, gap=26, color=None, a=1., dot=True):
        """Points that appear one per spoken line, from line `first` (None: all at once)."""
        for i, t in enumerate(items):
            k = s.on(first + i) * a if first is not None else a
            if dot:
                s.dot(x + 8, y - size * .34, 7, color or s.film.accent, k)
            y = s.wrap(x + (34 if dot else 0), y, t, size, width, 1.34, 'medium', INK, k) + gap
        return y

    def flow(s, y, boxes, starts, x=140, w=1640, h=130, gap=56, size=30, colors=None):
        """Boxes in a row with arrows between them; boxes: (title, sub), each appearing at its start."""
        n = len(boxes)
        bw = (w - gap * (n - 1)) / n
        for i, (t, sub) in enumerate(boxes):
            k = ramp(s.t, starts[i])
            X = x + i * (bw + gap)
            c = (colors or {}).get(i)
            s.box(X, y, bw, h, c or WHITE, k, 14, None, 0, True)
            s.text(X + bw / 2, y + (h * .47 if sub else h * .58), t, size, 'demi', WHITE if c else INK, k, 'c')
            s.text(X + bw / 2, y + h * .77, sub, size * .74, 'medium', WHITE if c else MUTED, k, 'c')
            if i:
                s.arrow(X - gap + 8, y + h / 2, X - 8, y + h / 2, MUTED, 4, k)

    def bars(s, x, y, w, rows, starts, hi=None, gap=92, fmt='{:.0f}%', label=430, h=40, size=32):
        """Horizontal bars that grow, one per start time. rows: (name, value, colour)."""
        hi = hi or max(r[1] for r in rows)
        for i, (n, v, c) in enumerate(rows):
            k, a, yy = ramp(s.t, starts[i], .9), ramp(s.t, starts[i], .3), y + i * gap
            s.text(x + label - 24, yy + h * .74, n, size, 'medium', INK, a, 'r')
            bw = (w - label) * v / hi * k
            s.box(x + label, yy, max(bw, 3 if a else 0), h, c, a, 5)
            s.text(x + label + bw + 18, yy + h * .78, fmt.format(v * k), size + 2, 'demi', INK, a)

    def axes(s, x, y, w, h, xt, yt, fx, fy, xl='', yl='', a=1.):
        """A chart's frame. xt, yt: [(value, 'label')]; fx, fy map values to 0..1 (lin(), log()).
        Returns a function from (x value, y value) to pixels."""
        P = lambda u, v: (x + fx(u) * w, y + h - fy(v) * h)
        for v, ln in yt:
            yy = P(xt[0][0], v)[1]
            s.line(x, yy, x + w, yy, '#dfe3e8', 2, a)
            s.text(x - 18, yy + 10, ln, 27, 'medium', MUTED, a, 'r')
        for u, ln in xt:
            s.text(P(u, yt[0][0])[0], y + h + 44, ln, 27, 'medium', MUTED, a, 'c')
        s.text(x + w / 2, y + h + 92, xl, 29, 'medium', MUTED, a, 'c')
        s.text(x, y - 30, yl, 29, 'medium', MUTED, a)
        return P

    def table(s, x, y, head, rows, widths, size=28, a=1., rh=None, hl=None, first=None, mono=False):
        """rows of words; first: the spoken line at which row 0 appears, one row per line; hl: rows to highlight."""
        rh = rh or size * 2.
        X = [x + sum(widths[:i]) for i in range(len(widths))]
        tw = sum(widths)
        for j, h in enumerate(head):
            s.text(X[j] + 16, y + rh * .66, h, size * .86, 'demi', MUTED, a)
        s.line(x, y + rh, x + tw, y + rh, FAINT, 2.5, a)
        for i, r in enumerate(rows):
            k, yy = a * (1 if first is None else s.on(first + i)), y + rh * (i + 1)
            if hl is not None and i in (hl if isinstance(hl, (list, set, tuple)) else [hl]):
                s.box(x, yy + 3, tw, rh - 5, blend(WHITE, s.film.accent, .16), k, 8)
            for j, v in enumerate(r):
                s.text(X[j] + 16, yy + rh * .66, v, size, 'demi' if j == 0 else 'medium', INK, k, fam=MONO if mono and j else None)
        return y + rh * (len(rows) + 1)

    def state(s, x, y, w, rows, title='state', size=26, a=1., rh=None):
        """A debugger's panel. rows: (name, value, changed); changed values light up."""
        if a <= 0:
            return y
        rh = rh or size * 1.9
        h = 62 + rh * len(rows) + 14
        s.box(x, y, w, h, WHITE, a, 16, None, 0, True)
        s.text(x + 26, y + 42, title, 23, 'demi', MUTED, a)
        nw = max([s.width(str(r[0]), size, 'regular', MONO) for r in rows] + [10]) + 30
        for i, r in enumerate(rows):
            yy, changed = y + 62 + i * rh, len(r) > 2 and r[2]
            if changed:
                s.box(x + 12, yy + 2, w - 24, rh - 4, blend(WHITE, s.film.accent, .18), a, 8)
            s.text(x + 26, yy + rh * .68, r[0], size, 'regular', MUTED, a, fam=MONO)
            v = str(r[1])
            z = min(size, size * (w - 60 - nw) / max(1, s.width(v, size, 'regular', MONO)))
            s.text(x + 26 + nw, yy + rh * .68, v, z, 'regular', s.film.accent if changed else INK, a, fam=MONO)
        return y + h

    def code(s, x, y, w, text, a=1., hl=None, size=None, name='', maxsize=25, lead=1.5, cut=None):
        """A dark code panel with coloured words. hl: line numbers to keep bright; the rest dims. Returns its height."""
        if a <= 0:
            return 0
        L = [ln if not cut or len(ln) <= cut else ln[:cut - 2] + ' …' for ln in text.split('\n')]
        n = max(len(ln) for ln in L)
        size = size or min(maxsize, (w - 60) / n / .602, (936 - y - (64 if name else 40)) / len(L) / lead)
        lh, top = size * lead, 50 if name else 26
        h = top + lh * len(L) + 14
        s.box(x, y, w, h, '#171b23', a, 16, None, 0, True)
        if name:
            s.text(x + 28, y + 36, name, 20, 'medium', '#8b95a5', a, fam=MONO)
        for i, ln in enumerate(L):
            on = hl is None or i in hl
            X, Y, u = x + 30, y + top + lh * (i + .72), a * (1 if on else .34)
            if hl is not None and on:
                s.box(x + 10, Y - size * 1.05, w - 20, lh, '#2b3445', a, 6)
            for c, q, d, t, sp, o in TOKEN.findall(ln):
                z = c or q or d or t or sp or o
                k = 'c' if c else 's' if q else 'n' if d else ('k' if t in KEYWORDS else 't' if t[:1].isupper() else 'x') if t else 'x'
                if not sp:
                    s.text(X, Y, z, size, 'regular', CODE[k], u, fam=MONO)
                X += size * .602 * len(z)
        return h

    def eq(s, x, y, formula, a=1., color=INK, al='l', size=1.):
        """A formula, centred on y; size 1 is as large as 34 px text. Needs LaTeX (see tex())."""
        if a <= 0:
            return 0
        m = image(tex(formula))
        k = size * 34 / 10 * 72.27 / 420 * 1.28
        w, h = m.width() * k, m.height() * k
        x -= {'l': 0, 'c': .5, 'r': 1}[al] * w
        p = skia.Paint(AntiAlias=True, Alphaf=min(1, a))
        p.setColorFilter(skia.ColorFilters.Blend(col(color), skia.BlendMode.kSrcIn))
        s.c.drawImageRect(m, skia.Rect.MakeXYWH(x, y - h / 2, w, h), SMOOTH, p)
        return w

    def clip(s, name, f, a=1., zoom=1., cx=.5, cy=.5):
        """Picture f of a 3D clip, full screen (zoom > 1 enlarges it around cx, cy).
        Returns where(label) → (x, y) pixels of a point the clip marked, on this picture."""
        L = labels(name)
        f = int(min(len(L) - 1, max(0, f)))
        m = image(CLIPS / name / ('%04d.jpg' % f))
        w, h = W * zoom, H * zoom
        ox, oy = (W - w) * cx, (H - h) * cy
        s.c.drawImageRect(m, skia.Rect.MakeXYWH(ox, oy, w, h), SMOOTH, skia.Paint(AntiAlias=True, Alphaf=a))
        q = L[str(f)]
        return lambda k: (ox + q[k][0] * w, oy + q[k][1] * h)

    def play(s, *keys):
        """Which picture of a clip to show now: play((t0, f0), (t1, f1), …) moves through the clip between those times."""
        for (t0, f0), (t1, f1) in reversed(list(zip(keys, keys[1:]))):
            if s.t >= t0:
                return mix(f0, f1, min(1, max(0, (s.t - t0) / max(t1 - t0, 1e-3))))
        return keys[0][1]

    def robot(s, x, y, size=420, pose='rest', a=1.):
        """The teacher. (x, y) is the middle of its feet; its mouth follows the voice. pose: rest, wave, point, think."""
        if a <= 0:
            return
        env = s.film.env
        loud = env[min(len(env) - 1, int(s.T * 12))] if env else 0
        p = dict(rest=0, wave=1 + int(s.T * 3) % 2, point=3, think=4)[pose]
        n = p * 10 + (5 if s.T % 4.1 < .14 else 0) + min(4, int(loud * 4.99))
        m = image(CLIPS / 'robot' / ('%04d.png' % n))
        dy = 6 * math.sin(s.T * 1.9)
        s.c.drawImageRect(m, skia.Rect.MakeXYWH(x - size / 2, y - size * .86 + dy, size, size), SMOOTH, skia.Paint(AntiAlias=True, Alphaf=min(1, a)))


def source(path, start, n=None, end=None, skip=0):
    """Lines of a real file for code(): from the first line that contains `start` (or the skip-th such line),
    n lines long or up to the line that contains `end`."""
    import textwrap
    L = pathlib.Path(path).expanduser().read_text().split('\n')
    i = [k for k, ln in enumerate(L) if start in ln][skip]
    j = i + n if n else next(k for k in range(i, len(L)) if end in L[k]) + 1
    return textwrap.dedent('\n'.join(L[i:j])).replace('\t', '    ')


def lin(lo, hi):
    return lambda v: (v - lo) / (hi - lo)


def log(lo, hi):
    return lambda v: (math.log(max(v, 1e-12)) - math.log(lo)) / (math.log(hi) - math.log(lo))


# ── speech ───────────────────────────────────────────────────────────────────
SAY = re.compile(r'\{([^|}]*)\|([^}]*)\}')        # {shown|spoken}


def shown(line):
    return SAY.sub(r'\1', line)


def chunks(line, n=74):
    """A line cut into captions of at most n letters, preferably after a comma or a full stop."""
    out, cur = [], ''
    for w in line.split():
        if cur and (len(cur) + len(w) + 1 > n or (len(cur) > 34 and cur[-1] in ',.;:?')):
            out.append(cur)
            cur = w
        else:
            cur = (cur + ' ' + w).strip()
    if out and len(cur) < 14 and len(out[-1]) + len(cur) < n + 12:
        out[-1] += ' ' + cur
        return out
    return out + [cur]


# ── the lesson ───────────────────────────────────────────────────────────────
class Lesson:
    def __init__(s, name, title, accent=BLUE, number=1, part='', voice='af_heart', speed=1.):
        s.name, s.title, s.accent, s.number, s.part, s.voice, s.speed = name, title, accent, number, part, voice, speed
        s.scenes, s.env, s.says = [], [], []

    # writing
    def say_as(s, written, spoken):
        """Every time `written` appears in a line, the voice says `spoken` (a regular expression is fine)."""
        s.says.append((written, spoken))

    def line(s, ln):
        """The line as the voice gets it: with {shown|spoken} added for every say_as() rule."""
        for a, b in s.says:
            ln = re.sub(r'(?<![{|\w])(%s)(?![\w}|])' % a, lambda m: '{%s|%s}' % (m.group(1), b), ln)
        return ln

    def scene(s, *lines, lead=.5, gap=.38, tail=.9, dark=False):
        """Decorates a drawing function. lines: what is said (a number is a silent pause of that many seconds)."""
        def take(f):
            s.scenes.append(dict(lines=lines, f=f, lead=lead, gap=gap, tail=tail, dark=dark, name=f.__name__))
            return f
        return take

    def lines(s):
        return [s.line(ln) for k in s.scenes for ln in k['lines'] if isinstance(ln, str)]

    # timing
    def plan(s):
        """When every scene starts and how long it is, when each of its lines starts, and its captions.
        Uses the spoken lines' real lengths (voice/lines.json); estimates the ones not spoken yet."""
        book = json.loads((VOICE / 'lines.json').read_text()) if (VOICE / 'lines.json').exists() else {}
        start, out, s.missing = 0., [], []
        for k in s.scenes:
            t, beats, caps, wavs = k['lead'], [], [], []
            for ln in k['lines']:
                if isinstance(ln, (int, float)):
                    t += ln
                    continue
                said = book.get(s.line(ln))
                if said:
                    d = said['seconds']
                    wavs.append((str(VOICE / said['file']), start + t))
                else:
                    d = len(SAY.sub(r'\2', s.line(ln))) / 15. + .3
                    s.missing.append(ln)
                beats.append(t)
                parts = chunks(shown(ln))
                n, u = sum(map(len, parts)), t
                for c in parts:
                    e = u + d * len(c) / n
                    caps.append((u, e, c))
                    u = e
                t += d + k['gap']
            dur = round((t - k['gap'] + k['tail']) * FPS) / FPS
            out.append(dict(start=start, dur=dur, beats=beats, caps=caps, wavs=wavs, name=k['name']))
            start += dur
        s.env = s.mouth(out, start)
        return out, start

    def mouth(s, plan, length):
        """How loud the voice is, 12 times a second, 0 to 1: the robot's mouth."""
        env = np.zeros(int(length * 12) + 4)
        for p in plan:
            for path, at in p['wavs']:
                x = read_wav(path)
                n = 4000
                v = np.array([np.sqrt((x[i:i + n] ** 2).mean()) for i in range(0, len(x), n)])
                o = int(at * 12)
                env[o:o + len(v)] = np.minimum(1, v / max(v.max(), 1e-6) * 1.15)[:max(0, len(env) - o)]
        return env.tolist()

    # drawing
    def frame(s, c, i, plan, f):
        k, p, t = s.scenes[i], plan[i], f / FPS
        c.clear(col(s.accent if k['dark'] else BG))
        g = Pen(c)
        g.at(s, i, plan, t)
        k['f'](g, t, p['beats'])
        for a, e, words in p['caps']:
            if a - .05 <= t < e + (.3 if e == p['caps'][-1][1] else 0):
                w = g.width(words, 33, 'medium')
                g.box(W / 2 - w / 2 - 26, 968, w + 52, 62, '#16181d', .86, 12)
                g.text(W / 2, 1010, words, 33, 'medium', WHITE, 1, 'c')
                break
        q = min(ramp(t, 0, .3), ramp(p['dur'] - t, 0, .3))
        if q < 1:
            c.drawRect(skia.Rect.MakeWH(W, H), g.paint(BG, 1 - q))

    def picture(s, plan, i, t):
        surface = skia.Surface(W, H)
        with surface as c:
            s.frame(c, i, plan, int(t * FPS) if t >= 0 else int((plan[i]['dur'] + t) * FPS))
        return surface.makeImageSnapshot()

    # ready-made scenes
    def open(s, title, *lines, learn=()):
        """The first scene, in the accent colour: the lesson's number, its title, what you will learn, the robot waving."""
        n = len(lines)

        @s.scene(*lines, lead=.6)
        def opening(g, t, b):
            g.box(0, 0, W, H, s.accent, 1, 0)
            g.text(140, 250, 'Lesson %s%s' % (s.number, '  ·  ' + s.part if s.part else ''), 34, 'demi', WHITE, .85 * ramp(t, .1))
            y = g.wrap(140, 350 + 24 * (1 - ramp(t, .2, .8)), s.title if title is None else title, 84, 1080, 1.14, 'bold', WHITE, ramp(t, .2, .8))
            first = b[1] if n > 1 else 1.5
            last = b[2] if n > 2 else first + 3
            for j, item in enumerate(learn):
                k = ramp(t, first + j * max(.4, (last - first) / max(len(learn), 1)) if n > 2 else first + j * .7)
                g.dot(152, y + 22 + j * 58, 8, WHITE, k * .9)
                g.text(184, y + 34 + j * 58, item, 34, 'medium', WHITE, k)
            g.robot(1560, 900, 760, 'wave' if t < 3.2 else 'rest', ramp(t, .2))

    def ask(s, question, points, answers, spoken_question=None, pause=3.5):
        """Check yourself: the robot asks, a ring counts down while you think, then each point appears with its answer."""
        assert len(points) == len(answers), question

        @s.scene(spoken_question or 'Check yourself. ' + question, pause, *answers)
        def check(g, t, b):
            g.chip(140, 92, 'Check yourself', s.accent, 1, 24)
            y = g.wrap(140, 230, question, 48, 1180, 1.25, 'bold', INK, ramp(t, .2))
            waiting = b[1] - pause if len(b) > 1 else 1e9
            u = (t - waiting) / pause
            if 0 < u < 1:
                cx, cy = 190, y + 70
                g.dot(cx, cy, 42, FAINT, 1, 9)
                p = skia.Path()
                p.addArc(skia.Rect.MakeLTRB(cx - 42, cy - 42, cx + 42, cy + 42), -90, 360 * u)
                g.c.drawPath(p, g.paint(s.accent, 1, 9))
                g.text(262, cy + 12, 'Try it before I answer', 34, 'demi', MUTED)
            y += 46
            for j, q in enumerate(points):
                k = g.on(1 + j)
                g.dot(152, y - 12, 8, s.accent, k)
                y = g.wrap(184, y, q, 33, 1130, 1.32, 'medium', INK, k) + 22
            g.robot(1600, 900, 560, 'think' if 0 < u < 1 else 'point' if t < waiting else 'rest')

    def decide(s, title, rows, lines, why=None, cols=('Option', 'Good', 'Bad'), widths=(420, 600, 620), size=29):
        """A decision table: one spoken line per row, then the choice (why = (row, reason)) lights up."""
        n = len(rows)

        @s.scene(*lines)
        def decision(g, t, b):
            g.chip(140, 92, 'Decision', s.accent, 1, 24)
            g.text(140, 214, title, 52, 'bold', INK)
            pick = g.on(n) if len(b) > n else 0
            y, rh = 262, min(112, (560 if why else 640) / (n + .7))
            X = [140, 140 + widths[0], 140 + widths[0] + widths[1]]
            for j, h in enumerate(cols):
                g.text(X[j] + 18, y + 34, h, 25, 'demi', MUTED)
            g.line(140, y + 52, 140 + sum(widths), y + 52, FAINT, 2.5)
            for i, r in enumerate(rows):
                k, yy = g.on(i), y + 58 + i * rh
                if why and i == why[0]:
                    g.box(140, yy + 2, sum(widths), rh - 6, blend(WHITE, s.accent, .2), pick, 10)
                for j, v in enumerate(r):
                    z = size if g.width(v, size, 'medium') <= widths[j] - 30 or j == 0 else size * .92
                    two = g.width(v, z, 'demi' if j == 0 else 'medium') > widths[j] - 30
                    g.wrap(X[j] + 18, yy + rh / 2 + (z * .36 if not two else -z * .3), v, z, widths[j] - 30, 1.25, 'demi' if j == 0 else 'medium', INK, k)
            if why:
                g.wrap(140, min(880, y + 58 + n * rh + 64), why[1], 33, 1640, 1.3, 'demi', INK, pick)

    def close(s, big, *lines, sub=''):
        """The last scene, in the accent colour: the one thing to remember; the robot waves goodbye."""
        @s.scene(*lines, tail=1.4)
        def remember(g, t, b):
            g.box(0, 0, W, H, s.accent, 1, 0)
            g.text(140, 270, 'Remember', 34, 'demi', WHITE, .85)
            y = g.wrap(140, 370, big, 66, 1120, 1.2, 'bold', WHITE, ramp(t, .2, .8))
            g.wrap(140, y + 16, sub, 32, 1100, 1.4, 'medium', WHITE, .9 * ramp(t, 1))
            g.robot(1560, 900, 760, 'wave' if t > g.P[g.i]['dur'] - 3 else 'rest')


def read_wav(path):
    import wave
    with wave.open(str(path)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), '<i2').astype(np.float32) / 32768
        return x.reshape(-1, w.getnchannels()).mean(axis=1)


def load(path):
    """The films a lesson file defines (its `films` list)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location('lesson_' + pathlib.Path(path).stem, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.films

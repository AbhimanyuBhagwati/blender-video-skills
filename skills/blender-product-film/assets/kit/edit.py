"""Cuts the film: the shots' pictures, dissolves, the grade, the framing of each cut and the words on screen, into
pieces of H.264 that make.py joins with the sound. Runs in Blender only for its numpy and OpenImageIO.

    blender -b --factory-startup -P edit.py -- CUT QUALITY PART PARTS OUT.mp4

Every shot is rendered at film.SIZE; the wide cut shows the middle 1920 x 1080 of it and the feed cut the middle
1080 x 1350, moved by film.FRAMING. Shots cross-dissolve over film.FADE frames; the making-of passes wipe from
left to right. The grade lifts the dark parts and adds a little colour (film.GRADE): free, and it makes the
biggest difference between a dull render and a film.
"""
import os
import subprocess
import sys

import numpy as np
import OpenImageIO as oiio

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402
import filmtools as ft  # noqa: E402

CARD_FADE = 14


def read(path, channels=3):
    buf = oiio.ImageBuf(path)
    if buf.has_error:
        raise SystemExit('%s: %s' % (path, buf.geterror()))
    return buf.get_pixels(oiio.FLOAT)[:, :, :channels]


def curve(points):
    """A smooth curve through (x, y) points from 0 to 1, as a table of 4096 values (monotone cubic)."""
    x, y = np.array([p[0] for p in points]), np.array([p[1] for p in points])
    d = np.diff(y) / np.diff(x)
    m = np.concatenate([[d[0]], (d[:-1] + d[1:]) / 2, [d[-1]]])
    for i in range(len(d)):
        if d[i] == 0:
            m[i] = m[i + 1] = 0
        else:
            a, b = m[i] / d[i], m[i + 1] / d[i]
            s = a * a + b * b
            if s > 9:
                m[i], m[i + 1] = 3 * a / s ** .5 * d[i], 3 * b / s ** .5 * d[i]
    u = np.linspace(0, 1, 4096)
    k = np.clip(np.searchsorted(x, u) - 1, 0, len(d) - 1)
    h, t = x[k + 1] - x[k], (u - x[k]) / (x[k + 1] - x[k])
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * y[k] + (t ** 3 - 2 * t ** 2 + t) * h * m[k] + (-2 * t ** 3 + 3 * t ** 2) * y[k + 1]
            + (t ** 3 - t ** 2) * h * m[k + 1]).astype(np.float32)


_luts = {}


def grade(img, amount):
    """Opens the shadows and the middle a little and adds colour; amount 0 leaves the picture alone."""
    if amount <= 0:
        return img
    if amount not in _luts:
        _luts[amount] = curve([(0, 0)] + [(x, x + lift * amount) for x, lift in ((.06, .03), (.25, .11), (.5, .12), (.8, .08))] + [(1, 1)])
    out = _luts[amount][np.clip((img * 4095).astype(np.int32), 0, 4095)]
    luma = (out * np.array([.2126, .7152, .0722], np.float32)).sum(axis=2, keepdims=True)
    return np.clip(luma + (out - luma) * (1 + .18 * amount), 0, 1)


def size(cut, scale):
    """The cut's picture size at this scale, in even numbers (H.264 needs them)."""
    return tuple(int(v * scale) // 2 * 2 for v in film.CUTS[cut])


def window(img, cut, shot, t, scale):
    """The part of the frame this cut shows."""
    H, W = img.shape[:2]
    w, h = size(cut, scale)
    move = film.FRAMING.get(cut, {}).get(shot, (0, 0))
    if isinstance(move, list):
        ts, xs = zip(*move)
        move = (float(np.interp(t, ts, xs)), 0)
    x0 = int(round((W - w) / 2 + move[0] * scale))
    y0 = int(round((H - h) / 2 - move[1] * scale))
    x0, y0 = min(max(x0, 0), W - w), min(max(y0, 0), H - h)
    return img[y0:y0 + h, x0:x0 + w]


def picture(quality, shot, n):
    """Picture n of a shot (the making-of shot: its passes, wiping into each other)."""
    if shot != 'making':
        return read(os.path.join(HERE, 'build', quality, shot, '%04d.png' % n))
    t = (n - 1 - film.lead(shot)) / film.FPS
    starts = [(kind, film.local(shot, s)) for kind, s in film.PASSES]
    k = max(i for i, (_, s) in enumerate(starts) if n >= round(s) or i == 0)
    img = read(os.path.join(HERE, 'build', quality, 'making-' + starts[k][0], '%04d.png' % n))
    if k > 0 and n < round(starts[k][1]) + film.WIPE:          # still wiping in over the pass before
        under = read(os.path.join(HERE, 'build', quality, 'making-' + starts[k - 1][0], '%04d.png' % n))
        u = (n - round(starts[k][1])) / film.WIPE
        x = np.linspace(0, 1, img.shape[1], dtype=np.float32)
        edge = np.clip((u * 1.12 - x) / .06 + .5, 0, 1)[None, :, None]
        img = under * (1 - edge) + img * edge
    return img


def cards(cut, scale):
    out = []
    for i, (kind, shot, a, b) in enumerate(card[:4] for card in film.CARDS):
        buf = oiio.ImageBuf(os.path.join(HERE, 'build', 'cards', cut, '%02d.png' % i))
        if scale != 1:
            w, h = size(cut, scale)
            small = oiio.ImageBuf(oiio.ImageSpec(w, h, 4, oiio.FLOAT))
            oiio.ImageBufAlgo.resize(small, buf)
            buf = small
        first = film.beat(shot) + a * film.FPS
        last = film.total() if kind == 'end' else film.beat(shot) + b * film.FPS
        fade = 24 if kind == 'end' else CARD_FADE
        out.append((first, last, fade, buf.get_pixels(oiio.FLOAT)))
    return out


def main():
    a = sys.argv[sys.argv.index('--') + 1:]
    cut, quality, part, parts, out = a[0], a[1], int(a[2]), int(a[3]), a[4]
    scale = .5 if quality == 'draft' else 1.          # the draft's pictures are half size
    w, h = size(cut, scale)
    total = film.total()
    first, last = 1 + total * part // parts, total * (part + 1) // parts
    words = cards(cut, scale)
    rng = np.random.default_rng(part)
    enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % (w, h), '-r', str(film.FPS),
                            '-i', '-', '-vf', ft.COLOUR % '', '-c:v', 'libx264', '-preset', 'veryfast' if quality == 'draft' else 'slow',
                            '-crf', '20' if quality == 'draft' else '14', '-x264-params', 'aq-mode=3', '-g', str(film.FPS * 2), *ft.TAGS, out],
                           stdin=subprocess.PIPE)
    for g in range(first, last + 1):
        frame = None
        for name in film.names():
            n = g - film.first(name) + 1
            if 1 <= n <= film.frames(name):
                t = (n - 1 - film.lead(name)) / film.FPS
                img = grade(window(picture(quality, name, n), cut, name, t, scale), film.GRADE.get(name, 0.))
                if frame is None:
                    frame = img
                else:                                          # the next shot dissolves in
                    k = min(1., n / film.FADE)
                    frame = frame * (1 - k) + img * k
        for a0, b0, fade, c in words:
            if a0 <= g <= b0:
                k = min(1., (g - a0) / fade, (b0 - g) / fade + (1 if b0 == total else 0))
                frame = c[:, :, :3] * k + frame * (1 - c[:, :, 3:] * k)
        k = min(1., (total - g) / 18 + .0001)                  # the film ends by fading to black
        frame = frame * k
        frame = np.floor(np.clip(frame, 0, 1) * 255 + rng.random(frame.shape, np.float32)).clip(0, 255).astype(np.uint8)
        enc.stdin.write(frame.tobytes())
    enc.stdin.close()
    if enc.wait():
        raise SystemExit('ffmpeg could not write ' + out)
    print('edit %s %d/%d: frames %d-%d' % (cut, part + 1, parts, first, last))


main()

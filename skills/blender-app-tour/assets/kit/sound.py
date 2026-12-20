"""The tour's soundtrack, calculated from events.json: quiet music, a sound for every click, key and notification,
and the voice if there is one.

    Blender -b -P sound.py -- OUT.wav [music|effects]      (make.py does this)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from synth import *

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(HERE + '/events.json'))
END = D['end']

# ── what you may want to change ──────────────────────────────────────────────
PACE = 2.82          # seconds in a bar: 2.4 is lively, 3.2 is calm
DRUMS = 1.           # 0 for none
MOVE = 0             # the music's key, in half tones
MUSIC = None         # a file of your own instead of the calculated music
LEVEL = -20.         # loudness of the music on its own; the film ends up at -14
# ─────────────────────────────────────────────────────────────────────────────
BARS = max(4, round(END / PACE))
BAR = END / BARS
BEAT = BAR / 4
D9, BM, G9, A13, FM, EM = ((50, 57, 61, 64, 66), (47, 57, 62, 64, 66), (43, 59, 62, 66, 69), (45, 55, 59, 62, 66),
                           (42, 57, 61, 64, 69), (40, 55, 59, 62, 66))
VERSE, OTHER = (D9, BM, G9, A13), (G9, FM, EM, A13)


def chord(b):
    if b >= BARS - 2:
        return (A13, D9)[b - (BARS - 2)]
    return (OTHER if BARS >= 24 and .64 <= b / BARS < .77 else VERSE)[b % 4]


def at(b):
    """How strong the keys, the bass and the drums are in bar b: it starts with little, grows, rests once, and leaves."""
    if b == 0 or b == BARS - 1:
        return 0, 0, 0
    if b == 1:
        return .7, 0, 0
    if b >= BARS - 2:
        return .7, .5, 0
    u = b / BARS
    if BARS < 14:
        return .9, .8, .7
    for upto, what in ((.11, (.8, .5, 0)), (.27, (1, 1, .7)), (.44, (1, 1, 1)), (.52, (.7, .4, 0)), (.65, (1, 1, .8)), (.77, (.85, 1, 1)), (1, (1, 1, 1))):
        if u < upto:
            return what


def music():
    pads, tune, low, beat = (silence(END + .4) for _ in range(4))
    for b in range(BARS):
        notes, t0, (kk, bb, dd) = [n + MOVE for n in chord(b)], b * BAR, at(b)
        d = BAR + 1.3 if b < BARS - 1 else BAR + .3                      # each chord overlaps the next one
        env = np.minimum(1, T(d) / 1.1) ** 1.4 * np.clip((d - T(d)) / 1.3, 0, 1) ** 1.2
        for n, g in zip(notes, (.55, .8, .75, .7, .6)):
            add(pads, t0, np.stack([warm_pad(n, d, 0), warm_pad(n, d, 1)]) * env * g)
        if kk:                                                           # chord notes an octave up, a new figure every other bar
            for slot, n in ((((0, 1), (3, 3), (4, 4), (6, 2)), ((0, 4), (2, 2), (5, 3), (7, 1)), ((0, 2), (3, 4), (6, 3)),
                             ((1, 3), (3, 2), (4, 4), (6, 4), (7, 3)))[(b * 3 + b // 4) % 4]):
                if rng.random() > .12:
                    add(tune, t0 + slot * BEAT / 2 + (.035 if slot % 2 else 0) + rng.uniform(-.006, .009),
                        keys(notes[n] + 12, kk * rng.uniform(.55, .9)), 1, rng.uniform(-.45, .45))
        if bb:
            root = notes[0] - 12 if notes[0] >= 45 else notes[0]
            add(low, t0, bass(root, 1.7 * BEAT), bb)
            add(low, t0 + 2.5 * BEAT, bass(root, 1.2 * BEAT), .75 * bb)
        if dd * DRUMS:
            for s, v in ((0, 1.), (2.5, .7)) if b % 2 else ((0, 1.), (1.75, .35), (2.5, .75)):
                add(beat, t0 + s * BEAT, kick(), .95 * v * dd * DRUMS)
            for s in (1, 3):
                add(beat, t0 + s * BEAT + .006, snap(), .2 * dd * DRUMS, .12)
            for s in range(8):
                add(beat, t0 + s * BEAT / 2 + (.035 if s % 2 else 0), shaker(), (.085 if s % 2 else .05) * dd * DRUMS, -.25)
    pads, tune = band(pads, 110, 1900), band(tune, 150, 5200)
    tune = tune + echo(tune, BEAT * .75)
    t = np.arange(pads.shape[1]) / SR
    x = pads * .024 + tune * .20 + space(pads * .05 + tune * .30) * .105 + band(low, 38, 900) * .125 + beat * .36
    return x * np.minimum(1, t / 1.2) * np.clip((END + .2 - t) / 1.6, 0, 1) ** 1.3


SCALE = [74, 76, 78, 81, 83, 86, 88, 90]     # five notes of the music's key, so notes and music never clash


def effects():
    dry, wet = silence(END + .4), silence(END + .4)
    last, step = -9, 0
    for t, kind in D['events']:
        if kind == 'click':
            add(dry, t, click(), .34, .05)
        elif kind == 'key':
            add(dry, t, key_press(), .42)
        elif kind == 'type':
            add(dry, t, letter(), rng.uniform(.13, .2), rng.uniform(-.2, .2))
        elif kind == 'whoosh':
            w = whoosh()
            add(dry, t - .12, w, .42)
            add(wet, t - .12, w, .10)
        elif kind == 'pop':
            add(dry, t, pop(), .16)
            add(wet, t, pop(), .06)
        elif kind == 'tick':                  # one note higher each time, until there is a pause
            step, last = 0 if t - last > 3.6 else step + 1, t
            x = bell(SCALE[step % 8] + MOVE, .5) * np.exp(-T(.5) * 9)
            add(dry, t, x, .075, -.3)
            add(wet, t, x, .10, -.3)
        elif kind in ('ding', 'good'):
            for i, m in enumerate((81, 86) if kind == 'ding' else (74, 78, 81, 86)):
                at_, v = t + i * (.13 if kind == 'ding' else .085), .108 if kind == 'ding' else .078
                add(dry, at_, bell(m + MOVE), v, .1 * (i - 1))
                add(wet, at_, bell(m + MOVE), v * .85, .1 * (i - 1))
        else:
            print('  no such sound: %s' % kind)
    return dry + space(wet, 1.5, 250, 6000, 5) * .8


def steps_back():
    """The music lets the important sounds through."""
    g = np.ones(int(round((END + .4) * SR)))
    t = np.arange(g.size) / SR
    for a, kind in D['events']:
        if kind in ('ding', 'good'):
            i, j = int(max(0, a - .1) * SR), min(g.size, int((a + 1.6) * SR))
            u = t[i:j] - a
            g[i:j] = np.minimum(g[i:j], 1 - .38 * np.clip((u + .1) / .1, 0, 1) * np.clip((1.6 - u) / 1.1, 0, 1))
    return g


if __name__ == '__main__':
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    only = (args[1:] or [''])[0]
    x = silence(END + .4)
    if only != 'effects':
        m = load(MUSIC, END + .4) if MUSIC else music()
        x += to_loudness(m, LEVEL) * steps_back()
    if only != 'music':
        x += effects() * 1.3
    if D['said']:
        spoken, voice = json.load(open(HERE + '/voice/lines.json')), silence(END + .4)
        for t, words in D['said']:
            add(voice, t, load(HERE + '/voice/' + spoken[words]['file']))
        voice = to_loudness(speech(voice), -16)
        x = x * under(voice) + voice
    save(args[0], master(x))

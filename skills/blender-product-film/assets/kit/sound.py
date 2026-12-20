"""The film's sound, made here: music written in code to the film's bars, effects at the cues the shots marked,
the spoken lines, all mixed and mastered. Runs in Blender's Python (it has numpy); make.py starts it.

    blender -b --factory-startup -P sound.py -- OUT.wav

The music follows film.SHOTS: each shot's number (0 quiet … 3 full, or 'end') decides what plays in its bars.
Change the chords, the key or the tempo (film.BPM) here and in film.py; nothing is sampled, so there is
nothing to license. Voice at -16 LUFS, music under it at -17 and 9 dB lower while someone speaks, effects at
-24, the whole at -14 LUFS with peaks under -1 dB: what LinkedIn, YouTube and Instagram play at.
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402
import synth as S  # noqa: E402

# ── the music ────────────────────────────────────────────────────────────────
CHORDS = ['D', 'Bm7', 'Gmaj7', 'A']               # one a bar, round and round
END_CHORDS = ['Dmaj9', 'G/D', 'Dmaj9']            # under the end card
BEAT = 60 / film.BPM
BAR = 4 * BEAT
NOTES = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9,
         'A#': 10, 'Bb': 10, 'B': 11}
SHAPES = {'': (0, 4, 7), 'm': (0, 3, 7), '7': (0, 4, 7, 10), 'maj7': (0, 4, 7, 11), 'm7': (0, 3, 7, 10), 'sus4': (0, 5, 7),
          'sus2': (0, 2, 7), 'maj9': (0, 4, 7, 11, 14), 'add9': (0, 4, 7, 14), '6': (0, 4, 7, 9)}


def chord(name):
    """'Gmaj7' → (bass note, notes to play) as MIDI numbers, voiced around middle C."""
    name, _, over = name.partition('/')
    root = name[:2] if name[1:2] in ('#', 'b') else name[:1]
    k = NOTES[root]
    notes = sorted(55 + (k + i - 55) % 12 + (12 if i >= 12 else 0) for i in SHAPES[name[len(root):]])
    return 36 + (NOTES[over] if over else k) - (12 if (NOTES[over] if over else k) > 7 else 0), notes


def sections():
    """For every bar: (chord, level)."""
    out = []
    for name, bars, level, _ in film.SHOTS:
        for b in range(bars):
            out.append((END_CHORDS[min(b, len(END_CHORDS) - 1)] if level == 'end' else CHORDS[len(out) % len(CHORDS)], level))
    return out


def music(length):
    x = S.silence(length)
    bars = sections()
    melody = [0, 2, 4, 2, 1, 2, 4, 5]
    for i, (name, level) in enumerate(bars):
        t0 = i * BAR
        bass, notes = chord(name)
        end = level == 'end'
        n = 0 if end else level
        loud = .55 + .12 * n
        for k, note in enumerate(notes):                                    # the pad, always
            S.add(x, t0 - .05, S.soft_ends(S.strings(note, BAR + .6, 2000 + 700 * n), .3, .5), .045 * loud)
        if n == 0 or end:                                                    # a few piano notes
            for k, beat in enumerate((0, 2.5) if not end else (0, 1, 2)):
                S.add(x, t0 + beat * BEAT, S.piano(notes[(i + k * 2) % len(notes)] + 12, .5, 4.), .22, (-.2, .2)[k % 2])
        if n >= 1:                                                           # plucked eighths, a bass, a soft kick
            for step in range(8):
                note = notes[[0, 2, 1, 3, 2, 1, 3, 2][step] % len(notes)] + (12 if n >= 3 and step % 4 == 3 else 0)
                S.add(x, t0 + step * BEAT / 2, S.plucked(note, 1.2, .4 + .12 * n), .11 * (1. if step in (0, 3, 6) else .7), (-.35, .35)[step % 2])
            for beat in ((0,) if n == 1 else (0, 1.5, 2, 3.5)):
                S.add(x, t0 + beat * BEAT, S.bass(bass, BEAT * (2 if n == 1 else 1.2)), .22)
            for beat in ((0, 2) if n < 3 else (0, 1, 2, 3)):
                S.add(x, t0 + beat * BEAT, S.kick(.8), .35)
        if n >= 2:                                                           # shaker and snaps
            for s in range(16):
                S.add(x, t0 + s * BEAT / 4, S.shaker((1., .45, .7, .45)[s % 4]), .07, .4)
            for beat in (1, 3):
                S.add(x, t0 + beat * BEAT, S.snap(), .16, .1)
        if n >= 3:                                                           # a bell melody on top
            for k in range(4):
                S.add(x, t0 + k * BEAT, S.bell(notes[melody[(i * 4 + k) % len(melody)] % len(notes)] + 24, 1.6, .6), .05, (-.3, .3)[k % 2])
        if i + 1 < len(bars) and bars[i + 1][1] != level and bars[i + 1][1] != 'end' and (end or bars[i + 1][1] > n):
            S.add(x, t0 + BAR - 2.4, S.riser(2.4, 300, 5000), .05)          # into a bigger section
        if i and end and bars[i - 1][1] != 'end':
            S.add(x, t0, S.boom(), .5)
    wet = S.space(x, 2.6)
    return x + .3 * wet


# ── the effects ──────────────────────────────────────────────────────────────
def effect(kind):
    """A sound for each kind of cue (stereo, or mono to be panned)."""
    if kind == 'sweep':
        return S.whoosh(2.2) * .7
    if kind == 'open':
        return S.band(S.whoosh(1.3), 120, 1500) * .9 + np.pad(S.click(), (int(1.2 * S.SR), 0))[:int(1.3 * S.SR)] * .4
    if kind == 'close':
        return S.band(S.whoosh(.9), 100, 1200) * .7 + np.pad(S.click(), (int(.8 * S.SR), 0))[:int(.9 * S.SR)] * .6
    if kind in ('wake', 'chime'):
        return sum(S.bell(n, 2.2, .5) * g for n, g in (('D6', 1.), ('A6', .5), ('F#6', .35)))
    if kind == 'glint':
        return S.bell('E7', 1.6, .4)
    if kind in ('whoosh', 'swish'):
        return S.whoosh(.75 if kind == 'whoosh' else .5)
    if kind in ('tick', 'click'):
        return S.click()
    if kind == 'key':
        return S.key_press()
    if kind == 'type':
        return S.letter()
    if kind == 'pop':
        return S.pop()
    if kind in ('ding', 'good'):
        a, b = S.bell('A5', 1.4, .6), S.bell('E6', 1.2, .5)
        out = np.zeros(a.size + b.size)
        out[:a.size] += a
        if kind == 'good':
            i = int(.09 * S.SR)
            out[i:i + b.size] += b
        return out
    if kind == 'boom':
        return S.boom(.8)
    if kind == 'rise':
        return S.riser(2.4)
    return None


def effects(length):
    x = S.silence(length)
    for path in sorted(glob.glob(os.path.join(HERE, 'build', 'cues', '*.json'))):
        for t, kind, side, loud in json.load(open(path)):
            s = effect(kind)
            if s is None:
                print('  no sound for the cue "%s"' % kind)
                continue
            S.add(x, t, s, .5 * loud, side)
    return x + .2 * S.space(x, 1.4)


# ── the voice ────────────────────────────────────────────────────────────────
def voice(length):
    x = S.silence(length)
    try:
        book = json.load(open(os.path.join(HERE, 'voice', 'lines.json')))
    except FileNotFoundError:
        return x, []
    placed = []
    for shot, t, words in film.VOICE:
        if words not in book:
            print('  not spoken yet: "%s" (python3 make.py voice)' % words)
            continue
        at = film.seconds(shot, t)
        line = S.load(os.path.join(HERE, 'voice', book[words]['file']))
        S.add(x, at, line, 1.)
        placed.append((at, at + line.shape[1] / S.SR, words))
    for (a, b, w), (c, _, v) in zip(placed, placed[1:]):
        if b > c - .15:
            print('  "%s" runs into "%s": move one of them in film.VOICE' % (w[:30], v[:30]))
    return x, placed


def main():
    out = sys.argv[sys.argv.index('--') + 1]
    length = film.total() / film.FPS
    v, placed = voice(length)
    m, e = music(length), effects(length)
    if v.any():
        v = S.to_loudness(S.speech(v), -16.)
        quiet = S.under(v, 9.)
        m, e = S.to_loudness(m, -17.) * quiet, S.to_loudness(e, -24.) * S.under(v, 4.)
    else:
        m, e = S.to_loudness(m, -17.), S.to_loudness(e, -24.)
    stems = os.path.join(os.path.dirname(out), 'stems')
    os.makedirs(stems, exist_ok=True)
    for name, part in (('voice', v), ('music', m), ('effects', e)):
        S.save(os.path.join(stems, name + '.wav'), part)
    mix = S.master(v + m + e)
    fade = int(.75 * S.SR)
    mix[:, -fade:] *= np.linspace(1, 0, fade)
    S.save(out, mix)
    json.dump(placed, open(os.path.join(os.path.dirname(out), 'said.json'), 'w'))


main()

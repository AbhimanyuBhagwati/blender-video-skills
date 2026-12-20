"""The film on one page: its shots, the words on screen, the spoken lines, the music's tempo and the framing.

Time is counted in bars of the music. At 24 pictures a second and 96 beats a minute a bar is exactly 60 frames
(2.5 s), so every cut, title and sound can land on a beat. A time inside a shot is in seconds from the shot's
first beat; a shot already shows during the FADE frames before it (t < 0), while it dissolves in.

No Blender here: every other script reads this file.
"""
NAME = 'Tidy'                        # the films are called Tidy-16x9.mp4 and Tidy-4x5.mp4
FPS = 24
BPM = 96
BAR = round(4 * 60 / BPM * FPS)      # 60 frames
FADE = 12                            # frames of cross-dissolve between two shots
SIZE = (1920, 1350)                  # every shot is rendered at this size; each cut shows the middle of it:
CUTS = {'wide': (1920, 1080),        # 16:9 for YouTube, websites and presentations
        'feed': (1080, 1350)}        # 4:5 for LinkedIn, Instagram and X on a phone

# name, bars, music (0 quiet … 3 full, or 'end'), what happens
SHOTS = [
    ('reveal', 3, 0, 'a closed laptop in the dark; light runs along its edge; it opens and wakes up'),
    ('desk', 2, 1, 'the laptop at work on a desk in the evening; a task is typed and finds its day'),
    ('phone', 2, 2, 'the phone turns in the light, showing the same list'),
    ('making', 2, 3, 'how the film was made: wireframe, clay, colours, light'),
    ('end', 2, 'end', 'both devices; the name, three facts, where to get it'),
]

# Words on screen: (kind, shot, from, to, words[, where]). cards.py draws each kind for both cuts; where moves a
# card of one cut out of the product's way: {'feed': 'low'} puts it in the lower third of the 4:5 cut.
CARDS = [
    ('title', 'reveal', 4.6, 7.4, ['Tidy', 'A to-do list that listens']),
    ('feature', 'desk', .25, 4.75, ['Write', 'Say it in your own words']),
    ('feature', 'phone', .25, 4.75, ['Everywhere', 'Already on your phone']),
    ('label', 'making', .05, 1.15, ['Wireframe']),
    ('label', 'making', 1.3, 2.4, ['Clay']),
    ('label', 'making', 2.55, 3.65, ['Colours']),
    ('label', 'making', 3.8, 4.95, ['Light']),
    ('end', 'end', .3, 5.0, ['Tidy', 'Less to remember.', [('2 s', 'to add a task'), ('0', 'accounts'), ('Free', 'and open source')],
                             'example.com/tidy']),
]

# Spoken lines: (shot, from, words). Write {shown|spoken} where a word is said differently from how it is written.
VOICE = [
    ('reveal', 1.0, 'I kept forgetting the small things.'),
    ('reveal', 4.5, 'So I made Tidy.'),
    ('desk', .35, "Write it the way you'd say it, and it finds the day."),
    ('phone', .35, 'And it is already on your phone.'),
    ('making', .3, 'I made this film in Blender, from a script.'),
    ('end', .5, 'Tidy. Less to remember.'),
]

# Which part of the frame a cut shows, when not the middle: a shift in pixels (+x right, +y up), or a pan
# [(t, dx), …] through the shot.
FRAMING = {'wide': {}, 'feed': {'phone': (0, 0), 'desk': [(-.5, 120), (4.9, 40)]}}

# The grade, per shot: how much the picture is lifted and enriched in the edit (0: as rendered).
GRADE = {'reveal': .7, 'desk': .8, 'phone': .5, 'making': .5, 'end': .4}

# The making-of shot is one camera move rendered four ways; each pass wipes in over the one before it at
# these seconds, over WIPE frames.
PASSES = [('wire', -.5), ('clay', 1.25), ('albedo', 2.5), ('lit', 3.75)]
WIPE = 16


# ── time ─────────────────────────────────────────────────────────────────────
def names():
    return [s[0] for s in SHOTS]


def bars(name):
    return next(s[1] for s in SHOTS if s[0] == name)


def lead(name):
    """Frames a shot shows before its first beat (its dissolve)."""
    return 0 if name == SHOTS[0][0] else FADE


def beat(name):
    """The film's frame (from 1) on which a shot's first beat falls."""
    frame = 1
    for s in SHOTS:
        if s[0] == name:
            return frame
        frame += s[1] * BAR
    raise KeyError(name)


def frames(name):
    """How many frames of this shot are rendered."""
    return lead(name) + bars(name) * BAR


def first(name):
    """The film's frame that shows the shot's first rendered picture."""
    return beat(name) - lead(name)


def local(name, t):
    """The shot's own picture number (from 1) at t seconds after its first beat."""
    return lead(name) + 1 + t * FPS


def seconds(name, t):
    """Seconds into the film."""
    return (beat(name) - 1) / FPS + t


def total():
    last = SHOTS[-1]
    return beat(last[0]) + last[1] * BAR - 1


def pass_frames(kind):
    """(first, last) of the making-of shot's pictures that show this pass, wipes included."""
    k = [p for p, _ in PASSES].index(kind)
    a = max(1, round(local('making', PASSES[k][1])))
    b = round(local('making', PASSES[k + 1][1])) + WIPE if k + 1 < len(PASSES) else frames('making')
    return a, min(b, frames('making'))


if __name__ == '__main__':
    for s in SHOTS:
        print('%-8s %5.1f s  frames %4d-%4d  %s' % (s[0], seconds(s[0], 0), first(s[0]), first(s[0]) + frames(s[0]) - 1, s[3]))
    print('%d frames, %.1f s' % (total(), total() / FPS))

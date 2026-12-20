"""The demo film's shots. Each function builds one shot: the set, the things in it, the light, the camera, and
what moves when (in seconds from the shot's first beat, see film.py). cue() marks the sounds that go with it.

    python3 make.py still reveal 1,3.5,6       pictures of a shot while building it
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from props import *  # noqa: E402,F403
from props import desk as props_desk, phone as props_phone, sweep as sweep_  # noqa: E402  (the shots use these names)


def screens(name):
    return os.path.join(BUILD, 'screens', name)


def last(name):
    """The last picture of a screen's folder, as a still."""
    folder = screens(name)
    files = sorted(os.listdir(folder)) if os.path.isdir(folder) else []
    return os.path.join(folder, files[-1]) if files else None


def reveal(scene, kind):
    """In the dark, a line of light runs along the closed laptop; it opens and wakes up."""
    world('000000')
    floor('0a0a0b', .3)
    lap = laptop(picture=screens('reveal-laptop'), level=1.1)
    keys(lap.hinge, 'rotation_euler', [(2.2, 0.), (3.7, -r(108))], index=0)
    keys(lap.on, 'default_value', [(3.2, 0.), (3.8, 1.)])
    keys(lap.backlight, 'default_value', [(3.3, 0.), (4.1, 1.)])
    cue(2.2, 'open', 0., 1.)
    cue(3.2, 'wake', 0., 1.)
    sweep = light('sweep', (-.7, -.40, .16), (0, -.11, .008), 0., 6500, .6, .01)
    keys(sweep.data, 'energy', [(.2, 0.), (.7, 7.), (2.0, 7.), (2.6, 1.5)])
    keys(sweep, 'location', [(.2, (-.6, -.40, .16)), (2.6, (.6, -.40, .16))], ease='linear')
    sweep.data.spread = r(40)
    cue(.3, 'sweep', -.6, .8)
    rim = light('rim', (0, .65, .5), (0, 0, .05), 0., 7000, 1.2, .25)
    keys(rim.data, 'energy', [(0., 3.), (2.4, 8.), (4.0, 16.)])
    top = light('top', (-.85, -.2, .75), (0, 0, .05), 0., 5200, .5)
    keys(top.data, 'energy', [(3.0, 0.), (5.0, 14.)])
    camera([(-.36, -.40, .045), (-.22, -.55, .10), (-.06, -.66, .17)], [(0, 0, .02), (0, .02, .08), (0, .03, .158)],
           lens=[55., 46., 40.], fstop=2.8, amount=.8, drift=.3)          # ends low in the picture: room for the title
    cue(4.6, 'glint', 0., .8)
    return .3


def desk_set(picture=None):
    """An evening desk by a window: the laptop, a mug, a notebook, books, a lamp, the city outside."""
    world('05070c', 1.)
    props_desk()
    room()
    lap = laptop(at=(.04, -.02, 0), turn=6, angle=112, picture=picture, level=1.)
    lap.backlight.default_value = .8
    mug(at=(-.31, .06, 0), turn=30)
    notebook(at=(-.36, -.19, 0), turn=14)
    book(at=(.40, .14, 0), turn=-8)
    book(at=(.41, .15, .028), turn=-3, size=(.15, .22, .022), cover='7a2e2a')
    lamp(at=(.62, .30, 0))
    ph = props_phone(at=(.27, -.17, .004), turn=-24, picture=last('phone-phone'), level=.9)
    ph.root.rotation_euler.x = r(-90)
    light('window', (0, 1.4, .9), (0, 0, .1), 90., 8000, 1.2, .9)
    light('key', (-1.1, -.5, .8), (0, 0, .1), 30., 4300, 1.2)
    light('rim', (.8, .5, .6), (0, 0, .1), 25., 4200, .5)
    return lap


def desk(scene, kind):
    """The laptop at work: a task is typed in, the way you would say it, and finds its day."""
    desk_set(screens('desk-laptop'))
    camera([(-.62, -.48, .30), (-.40, -.60, .26), (-.18, -.66, .23)], [(-.30, .06, .07), (-.08, .03, .12), (.03, .05, .135)],
           lens=[40., 44., 48.], fstop=2.2, focus=[(-.30, .06, .08), (.0, .0, .12), (.04, .04, .135)], amount=.5, drift=.35)
    cue(-.4, 'whoosh', -.3, .6)
    return .1


def phone(scene, kind):
    """The phone turns in coloured light, with the same list on it."""
    world('000000')
    sweep_(col='1a1524')
    ph = props_phone(at=(0, 0, .16), turn=-32, picture=screens('phone-phone'), level=1.)
    keys(ph.root, 'rotation_euler', [(-.5, (r(4), 0, r(-34))), (4.96, (r(-2), 0, r(14)))], ease='linear')
    keys(ph.root, 'location', [(-.5, (0, 0, .150)), (4.96, (0, 0, .168))])
    light('key', (-.55, -.32, .45), (0, 0, .16), 18., 5600, .5)
    light('strip left', (-.32, .05, .18), (0, 0, .16), 60., 'b28cff', .04, .6, seen=False)
    light('strip right', (.34, .08, .2), (0, 0, .16), 60., '6fe3ff', .04, .6, seen=False)
    light('wash left', (-1.4, 1.2, .9), (-.6, 2.4, .6), 260., 'b048f0', 1.5)
    light('wash right', (1.4, 1.2, .9), (.6, 2.4, .6), 160., '18c2a4', 1.5)
    camera([(0, -.56, .182), (0, -.48, .18)], (0, 0, .176), lens=60., fstop=4., amount=.3, drift=.25)   # room above it for the words
    cue(-.4, 'whoosh', .3, .6)
    return .3


def making(scene, kind):
    """The desk again, seen from above while the camera turns: the passes wipe from wire to light."""
    desk_set(last('desk-laptop'))
    camera([(-.95, -.85, .95), (-.55, -1.05, .82), (-.15, -1.12, .72)], (.02, .03, .05), lens=35., fstop=8., amount=.2)
    for name, t in film.PASSES[1:]:
        cue(t - .1, 'swish', 0., .8)
    return .4


def end(scene, kind):
    """Both devices, quiet and dim, under the end card."""
    world('000000')
    sweep_(col='120f19')
    lap = laptop(at=(-.03, .05, 0), turn=-10, picture=last('desk-laptop'), level=.8)
    lap.backlight.default_value = .6
    ph = props_phone(at=(.24, -.08, .074), turn=-28, picture=last('phone-phone'), level=.8)
    ph.root.rotation_euler.x = r(-12)
    light('key', (-.5, -.6, .7), (0, 0, .08), 12., 5000, 1.)
    light('rim', (.4, .6, .4), (0, 0, .08), 18., 7000, .8)
    light('wash', (0, 1.6, 1.), (0, 2.4, .5), 120., '4b2fb0', 2.)
    camera([(.05, -.95, .34), (-.02, -.88, .31)], (.03, 0, .09), lens=50., fstop=1.8, focus=(0, -.4, .1), amount=.3, drift=.2)
    cue(.3, 'boom', 0., 1.)
    return .1


if __name__ == '__main__':
    run({'reveal': reveal, 'desk': desk, 'phone': phone, 'making': making, 'end': end})

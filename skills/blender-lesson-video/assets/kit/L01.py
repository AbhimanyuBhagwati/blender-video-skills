"""Lesson 1, the demo: how a machine learns by walking downhill (gradient descent), in about a minute.
It shows the parts a lesson is made of: the opening, a diagram drawn in time with the voice, a 3D clip with
labels, a question to check yourself, and the one thing to remember.

    python3 make.py clips; python3 make.py voice L01.py; python3 make.py sheet L01.py; python3 make.py film L01.py
"""
from lesson import *  # noqa: F401,F403

L = Lesson('L01', 'Walking downhill', BLUE, number=1, part='How machines learn')

L.open(None,
       "Hi! I'm your teacher for today.",
       "We'll see how a computer gets better at a task, on its own.",
       "And it does it with a very simple idea: walking downhill.",
       learn=['What an error is', 'What a slope tells you', 'Why the steps stay small'])


def curve(x):
    """The error for each value of one setting: a valley with its lowest point at 0.62."""
    return .18 + 2.6 * (x - .62) ** 2


@L.scene("A model makes a guess, and we measure how wrong it was.",
         "That number is called the error. Lower is better.",
         "Change one setting, and the error changes with it.")
def error(g, t, b):
    g.title('The error', 'How wrong a guess is', ramp(t, 0))
    g.card(140, 330, 420, 170, 'Guess', '3.2 kg', ramp(t, b[0]))
    g.card(140, 540, 420, 170, 'Truth', '4.0 kg', ramp(t, b[0] + 1.2))
    g.card(140, 750, 420, 150, 'Error  0.8', '', ramp(t, b[1]), color=ORANGE)
    P = g.axes(760, 300, 980, 520, [(0, '0'), (.5, '0.5'), (1, '1')], [(0, '0'), (.5, '0.5'), (1, '1')], lin(0, 1), lin(0, 1.3),
               'the setting', 'error', ramp(t, b[2] - .3))
    xs = [k / 60 for k in range(61)]
    g.poly([P(x, curve(x)) for x in xs], BLUE, 6, ramp(t, b[2], .2), ramp(t, b[2], 2.2))
    g.dot(*P(.12, curve(.12)), 13, ORANGE, ramp(t, b[2] + 1.6), ring=WHITE)


@L.scene("At any point, the slope tells you which way is downhill.",
         "So we take a small step that way, and measure again.",
         "Step after step, the error gets smaller.")
def slope(g, t, b):
    g.title('The slope', 'Which way is down', 1)
    P = g.axes(240, 300, 1440, 520, [(0, '0'), (.5, '0.5'), (1, '1')], [(0, '0'), (.5, '0.5'), (1, '1')], lin(0, 1), lin(0, 1.3),
               'the setting', 'error')
    g.poly([P(k / 60, curve(k / 60)) for k in range(61)], BLUE, 6)
    steps = [.12]
    for _ in range(7):
        x = steps[-1]
        steps.append(x - .16 * 5.2 * (x - .62))                   # a step against the slope: x - rate * slope
    n = 0 if t < b[1] + .6 else 1 if t < b[2] else min(len(steps) - 1, 1 + int((t - b[2]) / .55))
    x = steps[n]
    if n == 0 and t >= b[1]:
        x = mix(steps[0], steps[1], ramp(t, b[1] + .1, .5))
    for k in range(n):
        g.dot(*P(steps[k], curve(steps[k])), 8, ORANGE, .45)
    slope_here = 5.2 * (x - .62)
    a = ramp(t, b[0] + .3)
    x0, x1 = x - .12, x + .12
    g.line(*P(x0, curve(x) + slope_here * (x0 - x)), *P(x1, curve(x) + slope_here * (x1 - x)), INK, 4, a)
    if t < b[2]:
        down = 1 if slope_here < 0 else -1
        g.arrow(*P(x, curve(x) + .12), *P(x + .09 * down, curve(x) + .12), ORANGE, 5, ramp(t, b[0] + 1.2))
    g.dot(*P(x, curve(x)), 14, ORANGE, 1, ring=WHITE)
    g.box(1380, 120, 400, 120, WHITE, 1, 16, shadow=True)
    g.text(1410, 172, 'error', 26, 'medium', MUTED)
    g.text(1410, 220, '%.2f' % curve(x), 46, 'bold', ORANGE)


@L.scene("With two settings, the error becomes a landscape.",
         "The same rule still works: always step downhill.",
         "Until there is no downhill left. That is the lowest error.")
def valley(g, t, b):
    where = g.clip('valley', g.play((0, 0), (b[1] + .2, 50), (b[2] + 3, 239)))
    g.label(*where('start'), 'start', a=ramp(t, b[0] + .8) * (1 - ramp(t, b[2])))
    g.label(*where('ball'), 'one step at a time', ORANGE, ramp(t, b[1] + .6) * (1 - ramp(t, b[2] - .3)))
    g.label(*where('end'), 'lowest error', GOOD, ramp(t, b[2] + 1.8))


L.ask('What goes wrong if the steps are too big?',
      ['It can jump right over the bottom.', 'The error can even grow, step after step.'],
      ['It can jump right over the bottom of the valley.', 'And the error can even grow, step after step.'])

L.close('Follow the slope down, in small steps.', "Follow the slope down, in small steps. That's how most models learn.",
        sub='Next: how the slope is found when there are millions of settings.')

films = [L]

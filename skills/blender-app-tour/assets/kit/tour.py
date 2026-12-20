"""A short tour of an invented to-do app. Replace everything between the lines with your own app.

    python3 make.py still 1,4,7     look at single moments while you build
    python3 make.py draft           the whole film, quickly
    python3 make.py film            the whole film, in full quality
"""
import sys
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from parts import *
from output import run

# ═════════════════════════════════════════════════════════════════════════════
theme(accent='7c6cff')                      # the app's own colour
backdrop('0c0a16', ('5b2fb0', '0f6f8f', '8a2c6b'))

# ── the app ──────────────────────────────────────────────────────────────────
collection('App')
win = Window('Tidy', title='Tidy')
side = Sidebar(win, [('home', 'Today'), ('star', 'Soon'), ('folder', 'Garden'), ('folder', 'Lisbon')], title='Tidy')
text(side, 'This week', 28, 760, 21, 'd', 'ui', .01)
week = Progress(side, 28, 784, 244)
week.to(0, 0, .5)
text(win.body, 'Today', 352, 78, 46, 'w', 'head')
new = Button(win.body, 1396, 32, 'New', icon_='plus', h=56, F=25)
todo = Rows(win.body, 352, 122, 1196, [('Water the tomatoes', 'Garden'), ('Call the bike shop', ''), ('Book the train', 'Lisbon'),
                                       ('Read two chapters', ''), ('Write to Maya', ''), ('Find the passport', 'Lisbon')], ticks=True)
text(win.body, 'Hide what is done', 1462, 836, 23, 'd', 'ui', .01, 'RIGHT')
quiet = Toggle(win.body, 1480, 808)

# ── 1. hello ─────────────────────────────────────────────────────────────────
opening(2.6, 'Meet\nTidy', 'A to-do list in twenty seconds')

# ── 2. a new task ────────────────────────────────────────────────────────────
s = 2.6
look(s, s + 1.4, new, dx=-520, dy=240, least=1500)
cursor.click_on(s + 2.0, new)
caption(s + 1.0, s + 5.1, 'New', 'Say it in your own words.')

box = Dialog(560, 250, 660, 320, 'New task')
words = Field(box, 36, 94, 588, hint='What needs doing?')
save = Button(box, 494, 232, 'Add', w=130, h=56)
box.open(s + 2.1)
look(s + 2.2, s + 3.2, box, .5, least=1150)
words.press(s + 2.6)
t = words.type(s + 2.8, 'Pack for Lisbon on Friday')

s = max(t, s + 5.1)
caption(s + .1, s + 3.9, 'Press Return', 'It finds the right day by itself.', keys=[(s + .4, '⏎')])
save.press(s + .8)
box.fly(s + .95, todo.rows[0])
look(s + .9, s + 1.9, win, .77)
cursor.to(s + .9, s + 1.8, 1180, 700)
first = todo.add(s + 1.4, 'Pack for Lisbon', 'Friday')
mark(s + 1.9, s + 3.2, first)

# ── 3. done ──────────────────────────────────────────────────────────────────
s += 4.0
look(s, s + 1.1, todo.rows[1], .84, dx=-60, dy=140)
caption(s + .2, s + 3.4, 'Tick it off', 'Click the circle.')
cursor.click_on(s + 1.5, todo.rows[1], dx=-560)
todo.rows[1].calm(s + 1.6)
todo.rows[1].tick(s + 1.55)
week.to(s + 1.8, s + 2.6, .625)

s += 3.5
look(s, s + 1.1, quiet, dx=-430, dy=-215, least=1400)
caption(s + .2, s + 4.2, 'Hide what is done', 'One switch makes it short again.')
cursor.click_on(s + 1.6, quiet)
todo.remove(s + 1.8, todo.rows[1])
toast(s + 2.2, s + 4.3, 'Nice work', '5 of 8 this week', 'star', 'o')

# ── 4. goodbye ───────────────────────────────────────────────────────────────
s += 4.3
look(s, s + 1.6, win, .6, rx=7, ry=-14)
end = ending(s + .5, 'Tidy', 'Less to remember.')
# ═════════════════════════════════════════════════════════════════════════════
run(end, 'Tidy')

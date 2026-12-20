"""What the product's screens show: a folder of numbered pictures per screen and shot, which that screen plays.
They are drawn with the same parts as an app tour (parts.py: windows, rows, buttons, fields, toggles …).

    blender -b --factory-startup -P screens.py -- NAME [SAMPLES]      → build/screens/NAME/0001.png …

NAME is shot-device, like desk-laptop; each one is a function below, drawing in seconds of its shot (T(0) is the
shot's first beat) on a picture the shape of the device's display. A real app looks best as itself: make.py
screen RECORDING.mov NAME turns a screen recording into such a folder instead.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402
import kit  # noqa: E402

kit.FPS = film.FPS
from parts import *  # noqa: E402,F403

LAPTOP = (1920, 1200)     # 16:10, the laptop's display
PHONE = (900, 1924)       # the phone's display
NAME = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else 'desk-laptop'
SHOT = NAME.split('-')[0]


def T(t):
    """Seconds of the shot (0 on its first beat) → the seconds these parts count in (0 on its first picture)."""
    return t + film.lead(SHOT) / film.FPS


TASKS = [('Water the tomatoes', 'Garden'), ('Call the bike shop', ''), ('Book the train', 'Lisbon'),
         ('Read two chapters', ''), ('Write to Maya', ''), ('Find the passport', 'Lisbon')]


def desktop(w, h):
    """A plain desktop: wallpaper (the backdrop's glows) and a menu bar."""
    backdrop('100e18', ('3d2a78', '173f5c', '4a2246'), .3)
    plate(world, 0, 0, w, 34, '1b1a24', z=2, name='menu bar')
    text(world, 'Tidy', 54, 24, 19, 'w', 'ui', 2.01)
    for i, word in enumerate(('File', 'Edit', 'View', 'Window')):
        text(world, word, 130 + i * 72, 24, 19, 'd', 'ui', 2.01)
    text(world, 'Fri 9:41', w - 40, 24, 19, 'w', 'ui', 2.01, 'RIGHT')


def tidy(x, y, w, h, items=TASKS):
    win = Window('Tidy', x, y, w, h, 'mac', title='Tidy')
    Sidebar(win, [('home', 'Today'), ('star', 'Soon'), ('folder', 'Garden'), ('folder', 'Lisbon')], title='Tidy')
    text(win.body, 'Today', 352, 78, 46, 'w', 'head')
    rows = Rows(win.body, 352, 214, w - 420, items, ticks=True)
    return win, rows


def reveal_laptop():
    desktop(*LAPTOP)
    win, rows = tidy(70, 62, 1780, 1100)
    Field(win.body, 352, 112, 1260, hint='Add a task, in your own words')
    for i, row in enumerate(rows.rows):
        show_from(row, T(2.55 + .12 * i))
        pop(row, T(2.55 + .12 * i))


def desk_laptop():
    desktop(*LAPTOP)
    win, rows = tidy(70, 62, 1780, 1100)
    field = Field(win.body, 352, 112, 1260, hint='Add a task, in your own words')
    field.press(T(-.2))
    end = field.type(T(.35), 'Pack for Lisbon on Friday', dt=.068, quiet=True)
    field.leave(end + .45)
    new = rows.add(end + .55, 'Pack for Lisbon', 'Friday')
    mark(end + .9, end + 2.4, new)


def phone_phone():
    w, h = PHONE
    backdrop('15121f')
    win = Window('Tidy', 0, 0, w, h, 'plain')
    text(win.body, '9:41', 92, 70, 34, 'w', 'ui', .03, 'CENTER')
    plate(win.body, w - 120, 50, 54, 26, 'f4f4f8', r=7, z=.03, name='battery')
    text(win.body, 'Today', 60, 330, 84, 'w', 'head')
    text(win.body, 'Friday 12 June', 62, 392, 34, 'd', 'ui')
    rows = Rows(win.body, 40, 450, w - 80, TASKS, H=118, gap=18, ticks=True, F=40)
    text(win.body, 'This week', 62, 1452, 32, 'd', 'ui')
    week = Progress(win.body, 60, 1484, w - 120, h=18)
    week.to(0, .01, .45)
    week.to(T(3.2), T(3.9), .55)
    Button(win.body, 60, 1700, 'New task', w=w - 120, h=110, F=40, icon_='plus')
    banner = N('banner', win.body, 40, 112, w - 80, 128, .6)
    plate(banner, 0, 0, w - 80, 128, '2c2a44', r=36, name='banner back')
    icon(banner, 'check', 66, 64, 46, 'g', .02)
    text(banner, 'Added on your laptop', 120, 54, 33, 'w', 'ui', .02)
    text(banner, 'Pack for Lisbon, Friday', 120, 98, 29, 'd', 'ui', .02)
    show(banner, T(.55), T(2.7))
    pop(banner, T(.55))
    unpop(banner, T(2.45))
    sound(T(.55), 'pop')
    rows.add(T(1.0), 'Pack for Lisbon', 'Friday')
    rows.rows[2].tick(T(3.1))


def frame_it(w, h):
    """The picture shows exactly the w × h pixels from the top-left corner, without perspective."""
    cam(0, .01, w / 2, h / 2, w)
    cam_o.data.type = 'ORTHO'
    cam_o.data.ortho_scale = w / 100
    cam_o.data.sensor_fit = 'HORIZONTAL'


def main():
    size = PHONE if NAME.endswith('phone') else LAPTOP
    globals()[NAME.replace('-', '_')]()
    frame_it(*size)
    finish(NAME)
    for c in sway.o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
        for m in c.modifiers:
            m.strength = 0.              # a screen does not sway
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage, r.fps = *size, 100, film.FPS
    scene.eevee.taa_render_samples = int(sys.argv[sys.argv.index('--') + 2]) if len(sys.argv) > sys.argv.index('--') + 2 else 16
    scene.frame_start, scene.frame_end = 1, film.frames(SHOT)
    out = os.path.join(HERE, 'build', 'screens', NAME)
    os.makedirs(out, exist_ok=True)
    r.filepath = out + '/####'
    r.use_overwrite = True
    lead = film.lead(SHOT) / film.FPS
    os.makedirs(os.path.join(HERE, 'build', 'cues'), exist_ok=True)
    json.dump([(round(film.seconds(SHOT, t - lead), 3), kind, .25 if NAME.endswith('phone') else 0., .7) for t, kind in EVENTS],
              open(os.path.join(HERE, 'build', 'cues', 'screen-%s.json' % NAME), 'w'))
    bpy.ops.render.render(animation=True)


main()

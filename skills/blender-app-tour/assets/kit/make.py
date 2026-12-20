#!/usr/bin/env python3
"""Makes the tour. Run it with any Python 3.9 or newer, in the film's folder.

    python3 make.py still 2,6.5,11     pictures at these seconds → stills/ and stills.png (all in one)
    python3 make.py sheet [20]         20 pictures spread over the whole film → sheet.png
    python3 make.py draft              the whole film at half size, with sound → draft.mp4 (a few minutes)
    python3 make.py film [NAME.mp4]    the whole film, 1080p60 with motion blur. Stopped? Run it again, it goes on.
    python3 make.py sound              only the soundtrack → build/sound.wav
    python3 make.py voice              speaks the lines from say() (see voice.py); then build the film again
    python3 make.py save               the scene as tour.blend, to open in Blender
"""
import glob
import hashlib
import json
import os
import pathlib
import shutil
import subprocess as sp
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
os.chdir(HERE)
import filmtools as ft

SIDE_BY_SIDE = int(os.environ.get('SIDE_BY_SIDE', 3))      # how many Blenders work at once
BUILD = pathlib.Path('build')


def words(log, *starts):
    """The lines of a log that matter."""
    for ln in open(log, errors='replace'):
        if ln.startswith(starts):
            print(ln.rstrip())


def build():
    """Runs tour.py once without rendering: writes events.json and prints what it noticed."""
    log = ft.farm('tour.py', [['list']], BUILD / 'log')[0]
    words(log, 'length', '  ')
    return json.load(open('events.json'))


def stills(times, percent=50, folder='stills'):
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    parts = [times[i::SIDE_BY_SIDE] for i in range(SIDE_BY_SIDE)] if len(times) > 5 else [times]
    logs = ft.farm('tour.py', [['still', ','.join('%.3f' % t for t in p), folder, percent] for p in parts if p], BUILD / 'log')
    words(logs[0], 'length', '  ')
    out = folder + '.png'
    ft.sheet(out, sorted(glob.glob(folder + '/*.png')), width=640 if len(times) < 10 else 480)
    print(HERE / out)


def sound():
    d = json.load(open('events.json'))
    if d['said'] and not os.path.exists('voice/lines.json'):
        sys.exit('The tour has spoken lines: run  python3 make.py voice  first')
    print('sound')
    words(ft.farm('sound.py', [[HERE / BUILD / 'sound.wav']], BUILD / 'log')[0], '  ')
    return BUILD / 'sound.wav'


def stamp():
    """Changes when a script that draws changes. Frames from older scripts can't be mixed with new ones."""
    h = hashlib.sha1()
    for p in ('kit.py', 'output.py', 'parts.py', 'tour.py', 'voice/lines.json'):
        if os.path.exists(p):
            h.update(open(p, 'rb').read())
    return h.hexdigest()


def in_a_row(files, folder):
    """The same pictures under numbers without gaps, as ffmpeg wants them. Takes no extra space."""
    shutil.rmtree(folder, ignore_errors=True)
    os.makedirs(folder)
    for i, f in enumerate(files, 1):
        try:
            os.link(f, '%s/f%05d.png' % (folder, i))
        except OSError:
            shutil.copy(f, '%s/f%05d.png' % (folder, i))


def film(out, final):
    began = time.time()
    ft.awake()
    end = build()['end']
    last = round(end * 60) + 1
    base = BUILD / ('film' if final else 'draft')
    now = stamp()
    if base.exists() and (not (base / 'made-from').exists() or (base / 'made-from').read_text() != now):
        print('the scripts have changed, so the frames start anew')
        shutil.rmtree(base)
    for d in ('frames', 'blur'):
        os.makedirs(base / d, exist_ok=True)
    (base / 'made-from').write_text(now)
    step = 1 if final else 2                # the draft has 30 pictures a second, at half size
    todo = ft.missing(base / 'frames', range(1, last + 1, step))
    print('%d of %d frames to make' % (len(todo), len(range(1, last + 1, step))), flush=True)
    if todo:
        ft.farm('tour.py', [['render', 1 + i * step, last, SIDE_BY_SIDE * step, base / 'frames', 100 if final else 50] for i in range(SIDE_BY_SIDE)],
                BUILD / 'log', {'SAMPLES': '24' if final else '8'})
    left = ft.missing(base / 'frames', range(1, last + 1, step))
    if left:
        sys.exit('%d frames are missing, the first is %d. Run it again; build/log says more.' % (len(left), left[0]))
    files = {ft.number(p): p for p in (base / 'frames').glob('*.png')}
    if final:
        print('camera flights again, with motion blur', flush=True)
        words(ft.farm('tour.py', [['flights']], BUILD / 'log')[0], 'camera')
        ft.farm('tour.py', [['ranges', 'flights.json', i, SIDE_BY_SIDE, base / 'blur'] for i in range(SIDE_BY_SIDE)], BUILD / 'log', {'SAMPLES': '32', 'BLUR': '4'})
        files.update({ft.number(p): p for p in (base / 'blur').glob('*.png') if ft.whole(p)})
    in_a_row([files[n] for n in sorted(files)], base / 'row')
    sp.run([sys.executable, 'chapters.py', BUILD / 'chapters.txt', pathlib.Path(out).with_suffix('.srt')], check=True)
    ft.join(base / 'row/f%05d.png', 60 if final else 30, sound(), out, chapters=BUILD / 'chapters.txt', crf=16 if final else 21)
    print('%s, made in %s' % (HERE / out, ft.clock(time.time() - began)))
    ft.check(out)


def main():
    a = sys.argv[1:] or ['help']
    if a[0] == 'still' and len(a) > 1:
        stills([float(x) for x in a[1].split(',')], int(a[2]) if len(a) > 2 else 50)
    elif a[0] == 'sheet':
        n, end = int(a[1]) if len(a) > 1 else 20, build()['end']
        stills([end * (i + .5) / n for i in range(n)], 34, 'sheet')
    elif a[0] == 'draft':
        film('draft.mp4', False)
    elif a[0] == 'film':
        film(a[1] if len(a) > 1 else json.load(open('events.json'))['name'] + '.mp4' if os.path.exists('events.json') else 'film.mp4', True)
    elif a[0] == 'sound':
        build()
        print(HERE / sound())
    elif a[0] == 'voice':
        said = [w for _, w in build()['said']]
        if not said:
            sys.exit('There are no spoken lines: tour.py never calls say().')
        json.dump(said, open(BUILD / 'lines.json', 'w'))
        sp.run([sys.executable, 'voice.py', 'say', BUILD / 'lines.json', 'voice', *a[1:]], check=True)
        build()
    elif a[0] == 'save':
        ft.farm('tour.py', [['save', HERE / 'tour.blend']], BUILD / 'log')
        print(HERE / 'tour.blend')
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()

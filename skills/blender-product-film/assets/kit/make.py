#!/usr/bin/env python3
"""Makes the product film. Run it with any Python 3.9 or newer, in the film's folder.

    python3 make.py screens                    the screens' moving pictures (screens.py), all of them
    python3 make.py screen REC.mov NAME [S]    a screen recording (from S seconds) → build/screens/NAME, to play on a screen
    python3 make.py still SHOT 1,2.5 [Q]       pictures of one shot → stills/ and stills.png   (Q: draft, still or full)
    python3 make.py sheet [Q]                  three pictures of every shot → sheet.png
    python3 make.py voice [--voice am_michael] speaks film.VOICE (voice.py); then make the sound or the film again
    python3 make.py sound                      music, effects and voice → build/sound.wav
    python3 make.py draft                      the whole film, quickly, both cuts (half size, 16 samples a pixel)
    python3 make.py film [--detach]            the whole film in full quality, both cuts. It takes hours: --detach
                                               lets it go on after this terminal or session closes. Stopped? Run it again.
    python3 make.py progress                   how far the full-quality frames are
    python3 make.py save SHOT                  the shot as SHOT.blend, to open in Blender
"""
import ast
import glob
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess as sp
import sys
import time

HERE = pathlib.Path(__file__).resolve().parent
os.chdir(HERE)
import filmtools as ft  # noqa: E402
import film  # noqa: E402

SIDE_BY_SIDE = int(os.environ.get('SIDE_BY_SIDE', 2))     # Blenders rendering at once (they share the GPU)
BUILD = pathlib.Path('build')
SIZES = {'laptop': (1920, 1200), 'phone': (900, 1924), 'tablet': (1528, 2152), 'monitor': (1920, 1080), 'panel': (1920, 1200)}


def lines(log, *starts):
    for ln in open(log, errors='replace'):
        if ln.startswith(starts):
            print(ln.rstrip())


def screen_names():
    return [m.replace('_', '-', 1) for m in re.findall(r'^def (\w+_(?:laptop|phone|tablet|monitor|panel))\(', open('screens.py').read(), re.M)]


def screens(force=False):
    todo = [n for n in screen_names() if force or not (BUILD / 'screens' / n).is_dir()]
    if todo:
        print('screens: %s' % ', '.join(todo), flush=True)
        for i in range(0, len(todo), 3):
            ft.farm('screens.py', [[n] for n in todo[i:i + 3]], BUILD / 'log')


def recording(path, name, start=0.):
    shot, device = name.split('-', 1)
    w, h = SIZES[device]
    out = BUILD / 'screens' / name
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    ft.ffmpeg('-ss', start, '-i', path, '-vf', 'fps=%d,scale=%d:%d:force_original_aspect_ratio=increase,crop=%d:%d' % (film.FPS, w, h, w, h),
              '-frames:v', film.frames(shot), out / '%04d.png')
    print('%s: %d pictures' % (out, len(list(out.glob('*.png')))))


def jobs():
    """(shot, pass, first, last) for every stretch of pictures the film needs."""
    out = []
    for name in film.names():
        if name == 'making':
            for kind in ('wire', 'clay', 'lit'):
                a, b = film.pass_frames(kind) if kind != 'lit' else (film.pass_frames('albedo')[0], film.pass_frames('lit')[1])
                out.append((name, kind, a, b))
        else:
            out.append((name, '', 1, film.frames(name)))
    return out


def folder(quality, shot, kind):
    return BUILD / quality / (shot + ('-' + kind if kind else ''))


def stamp(shot):
    """Changes when anything this shot draws changes: its function in shots.py and the ones it calls, studio.py,
    props.py, its place in film.py and the screens it shows. Only the shots that changed are made again."""
    text = open('shots.py').read()
    defs = {n.name: ast.get_source_segment(text, n) for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)}
    seen, todo = set(), [shot]
    while todo:
        name = todo.pop()
        if name in defs and name not in seen:
            seen.add(name)
            todo += re.findall(r'\b(\w+)\(', defs[name])
    h = hashlib.sha1()
    for p in ('studio.py', 'props.py'):
        h.update(open(p, 'rb').read())
    h.update(''.join(defs[n] for n in sorted(seen)).encode())
    h.update(repr([s for s in film.SHOTS if s[0] == shot] + [film.SIZE, film.FPS, film.FADE, film.lead(shot)]
                  + ([film.PASSES, film.WIPE] if shot == 'making' else [])).encode())
    for name in sorted(set(re.findall(r"(?:screens|last)\('([\w-]+)'\)", ''.join(defs[n] for n in seen)))):
        for p in sorted(glob.glob('build/screens/%s/*.png' % name))[::10]:
            h.update(('%s %d' % (p, os.path.getsize(p))).encode())
    return h.hexdigest()


def render(quality, keep=False):
    base = BUILD / quality
    base.mkdir(parents=True, exist_ok=True)
    stamps = {shot: stamp(shot) for shot in film.names()}
    for f in base.iterdir():
        shot, made = f.name.split('-')[0], f / 'made-from'
        if f.is_dir() and shot in stamps and any(f.glob('*.png')) and not keep and (not made.exists() or made.read_text() != stamps[shot]):
            print('%s changed since these pictures were made: %s is made again' % (shot, f.name))
            shutil.rmtree(f)
    for shot, kind, a, b in jobs() + ([('making', 'albedo', 0, 0)] if 'making' in stamps else []):
        folder(quality, shot, kind).mkdir(parents=True, exist_ok=True)
        (folder(quality, shot, kind) / 'made-from').write_text(stamps[shot])
    todo = []
    for shot, kind, a, b in jobs():
        miss = ft.missing(folder(quality, shot, kind), range(a, b + 1))
        if miss:
            todo.append((shot, kind, miss[0], b, len(miss)))
    print('%d of %d pictures to make' % (sum(t[4] for t in todo), sum(b - a + 1 for _, _, a, b in jobs())), flush=True)
    for i in range(0, len(todo), SIDE_BY_SIDE):
        group = todo[i:i + SIDE_BY_SIDE]
        print('  ' + ', '.join('%s%s %d-%d' % (s, ' ' + k if k else '', a, b) for s, k, a, b, _ in group), flush=True)
        ft.farm('shots.py', [[s, 'render', a, b, quality, k or 'lit'] for s, k, a, b, _ in group], BUILD / 'log')
    left = [(s, k) for s, k, a, b in jobs() if ft.missing(folder(quality, s, k), range(a, b + 1))]
    if left:
        sys.exit('pictures are missing in %s; run it again (build/log says more)' % ', '.join(s + k for s, k in left))


def sound():
    print('sound', flush=True)
    for name in film.names():
        if not (BUILD / 'cues' / (name + '.json')).exists():
            ft.farm('shots.py', [[name, 'list']], BUILD / 'log')
    lines(ft.farm('sound.py', [[HERE / BUILD / 'sound.wav']], BUILD / 'log')[0], '  ')
    return BUILD / 'sound.wav'


def subtitles(path):
    """The spoken lines as subtitles: at most two lines of 42 letters on screen at once."""
    cues = []
    for a, b, words in json.load(open(BUILD / 'said.json')):
        words = re.sub(r'\{([^|{}]*)\|[^{}]*\}', r'\1', words)
        rows, row = [], ''
        for w in words.split():
            if len(row) + len(w) + 1 > 42 and row:
                rows.append(row)
                row = w
            else:
                row = (row + ' ' + w).strip()
        rows.append(row)
        for k in range(0, len(rows), 2):
            share = (b - a) / ((len(rows) + 1) // 2)
            cues.append((a + share * k / 2, a + share * (k / 2 + 1), '\n'.join(rows[k:k + 2])))
    ft.srt(cues, path)


def edit(quality, wav):
    outs = []
    pieces = BUILD / 'pieces'
    pieces.mkdir(exist_ok=True)
    parts = 4
    for cut in film.CUTS:
        name = '%s-%s%s.mp4' % (film.NAME, '16x9' if cut == 'wide' else '4x5', '-draft' if quality == 'draft' else '')
        files = [HERE / pieces / ('%s-%d.mp4' % (cut, i)) for i in range(parts)]
        ft.farm('edit.py', [[cut, quality, i, parts, f] for i, f in enumerate(files)], BUILD / 'log')
        listing = pieces / ('%s.txt' % cut)
        listing.write_text(''.join("file '%s'\n" % f for f in files))
        ft.ffmpeg('-f', 'concat', '-safe', 0, '-i', listing, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-c:a', 'aac',
                  '-b:a', '256k', '-shortest', '-movflags', '+faststart', name)
        if (BUILD / 'said.json').exists() and json.load(open(BUILD / 'said.json')):
            subtitles(name[:-4] + '.srt')
        outs.append(name)
    return outs


def make(quality, keep=False):
    began = time.time()
    ft.awake()
    screens()
    print('cards', flush=True)
    ft.farm('cards.py', [[]], BUILD / 'log')
    render(quality, keep)
    wav = sound()
    for out in edit(quality, wav):
        print('%s, made in %s' % (HERE / out, ft.clock(time.time() - began)))
        ft.check(out)


def stills(shot, times, quality='still'):
    shutil.rmtree('stills', ignore_errors=True)
    screens()
    lines(ft.farm('shots.py', [[shot, 'still', times, HERE / 'stills', quality]], BUILD / 'log')[0], 'picture')
    ft.sheet('stills.png', sorted(glob.glob('stills/*.png')), width=640)
    print(HERE / 'stills.png')


def sheet(quality='draft'):
    shutil.rmtree('stills', ignore_errors=True)
    screens()
    group = []
    for name in film.names():
        end = film.bars(name) * film.BAR / film.FPS
        group.append([name, 'still', '%.2f,%.2f,%.2f' % (end * .1, end * .5, end * .9), HERE / 'stills', quality])
    for i in range(0, len(group), SIDE_BY_SIDE):
        ft.farm('shots.py', group[i:i + SIDE_BY_SIDE], BUILD / 'log')
    files = [f for name in film.names() for f in sorted(glob.glob('stills/%s-*.png' % name), key=lambda p: float(p.rsplit('-', 1)[1][:-4]))]
    ft.sheet('sheet.png', files, cols=3, width=480)
    print(HERE / 'sheet.png')


def progress():
    total = sum(b - a + 1 for _, _, a, b in jobs())
    done, pace, left = ft.progress(BUILD / 'full', total)
    print('%d of %d pictures, %.0f s each lately, about %s left' % (min(done, total), total, pace, ft.clock(left)))


def main():
    a = sys.argv[1:] or ['help']
    if a[0] == 'screens':
        screens(force=True)
    elif a[0] == 'screen' and len(a) > 2:
        recording(a[1], a[2], float(a[3]) if len(a) > 3 else 0.)
    elif a[0] == 'still' and len(a) > 2:
        stills(a[1], a[2], a[3] if len(a) > 3 else 'still')
    elif a[0] == 'sheet':
        sheet(a[1] if len(a) > 1 else 'draft')
    elif a[0] == 'voice':
        json.dump([w for _, _, w in film.VOICE], open(BUILD / 'lines.json', 'w'))
        sp.run([sys.executable, 'voice.py', 'say', BUILD / 'lines.json', 'voice', *a[1:]], check=True)
    elif a[0] == 'sound':
        print(HERE / sound())
    elif a[0] == 'draft':
        make('draft', '--keep' in a)
    elif a[0] == 'film':
        if '--detach' in a:
            ft.detach(str(HERE / 'film.log'), [sys.executable, str(HERE / 'make.py'), 'film'] + (['--keep'] if '--keep' in a else []))
        else:
            make('full', '--keep' in a)
    elif a[0] == 'progress':
        progress()
    elif a[0] == 'save' and len(a) > 1:
        ft.farm('shots.py', [[a[1], 'save', HERE / (a[1] + '.blend')]], BUILD / 'log')
        print(HERE / (a[1] + '.blend'))
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    BUILD.mkdir(exist_ok=True)
    main()

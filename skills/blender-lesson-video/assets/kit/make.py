#!/usr/bin/env python3
"""Makes the lessons. Run it with any Python 3.9 or newer, in the lessons' folder; the drawing needs skia-python,
so it moves itself into the Python that has it (settings: lesson_python, else kokoro_python).

    python3 make.py clips [NAME …]          the 3D clips and the robot (Blender); those made are kept
    python3 make.py voice [L01.py …]        speaks every line and checks it by listening (voice.py)
    python3 make.py still L01.py SCENE T    one picture: scene number or name, T seconds in (negative: from its end)
    python3 make.py sheet [L01.py]          a picture at the end of every spoken line → sheet.png
    python3 make.py film [L01.py …]         the films (every L*.py when none is named) → out/NAME.mp4 and .srt
    python3 make.py index                   out/index.html: every lesson with a picture, its length and its film

Order: clips, voice, sheet (look at it), film, index. A lesson file defines `films = [Lesson(…), …]`.
"""
import functools
import json
import os
import pathlib
import re
import subprocess as sp
import sys
from concurrent.futures import ProcessPoolExecutor

HERE = pathlib.Path(__file__).resolve().parent
os.chdir(HERE)
sys.path.insert(0, str(HERE))
import filmtools as ft  # noqa: E402

OUT, BUILD = HERE / 'out', HERE / 'build'
PIECE = 150                     # pictures per piece; pieces are drawn side by side


def into_skia():
    """Goes on in the Python that has skia-python, numpy and soundfile."""
    try:
        import skia  # noqa: F401
        import numpy  # noqa: F401
        return
    except ImportError:
        pass
    s = ft.settings()
    py = s.get('lesson_python') or s.get('kokoro_python') or str(pathlib.Path.home() / '.local/share/blender-video/kokoro/bin/python')
    py = os.path.expanduser(py)
    if not os.path.exists(py) or os.path.realpath(py) == os.path.realpath(sys.executable):
        sys.exit('The lessons are drawn with skia-python. Make a Python for them (see references/engine.md), then put its\n'
                 'path into ~/.config/blender-video/settings.json as "lesson_python".')
    os.execv(py, [py, __file__] + sys.argv[1:])


def lessons(names):
    return [HERE / n for n in names] if names else sorted(HERE.glob('L[0-9]*.py'))


# ── drawing, in pieces side by side ──────────────────────────────────────────
@functools.lru_cache(4)
def planned(path, j):
    import lesson
    F = lesson.load(path)[j]
    plan, length = F.plan()
    return F, plan, length


def piece(job):
    path, j, i, a, b, out = job
    import skia
    import lesson
    F, plan, _ = planned(path, j)
    surface = skia.Surface(lesson.W, lesson.H)
    enc = sp.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '%dx%d' % (lesson.W, lesson.H), '-r', str(lesson.FPS),
                    '-i', '-', '-vf', ft.COLOUR % '', '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-threads', '1', *ft.TAGS, out],
                   stdin=sp.PIPE)
    for f in range(a, b):
        with surface as c:
            F.frame(c, i, plan, f)
        enc.stdin.write(surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
    enc.stdin.close()
    if enc.wait():
        raise SystemExit('ffmpeg could not write ' + out)
    return out


def film(path, j=0):
    import numpy as np
    import synth
    F, plan, length = planned(str(path), j)
    if F.missing:
        sys.exit('%s: %d lines are not spoken yet; first: python3 make.py voice %s' % (F.name, len(F.missing), path.name))
    work = BUILD / F.name
    work.mkdir(parents=True, exist_ok=True)
    for old in work.glob('*.mp4'):
        old.unlink()
    jobs = []
    for i, p in enumerate(plan):
        n = round(p['dur'] * 30)
        for a in range(0, n, PIECE):
            jobs.append((str(path), j, i, a, min(n, a + PIECE), str(work / ('%02d_%05d.mp4' % (i, a)))))
    print('%s: %d scenes, %s, %d pieces' % (F.name, len(plan), ft.clock(length), len(jobs)), flush=True)
    with ProcessPoolExecutor(os.cpu_count()) as pool:
        files = list(pool.map(piece, jobs))
    (work / 'list.txt').write_text(''.join("file '%s'\n" % f for f in files))
    voice = synth.silence(length + .5)
    for p in plan:
        for wav, at in p['wavs']:
            synth.add(voice, at, synth.load(wav))
    voice = synth.master(voice, -16., -1.5)              # speech alone: -16 LUFS
    synth.save(work / 'voice.wav', voice)
    OUT.mkdir(exist_ok=True)
    out = OUT / (F.name + '.mp4')
    ft.ffmpeg('-f', 'concat', '-safe', 0, '-i', work / 'list.txt', '-i', work / 'voice.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
              '-c:a', 'aac', '-b:a', '192k', '-shortest', '-metadata', 'title=' + F.title, '-movflags', '+faststart', out)
    caps = [(p['start'] + a, p['start'] + e, c) for p in plan for a, e, c in p['caps']]
    ft.srt(caps, OUT / (F.name + '.srt'))
    (OUT / (F.name + '.json')).write_text(json.dumps(dict(name=F.name, title=F.title, number=F.number, part=F.part, seconds=round(length, 1),
                                                          accent=F.accent, scenes=[p['name'] for p in plan], source=path.name, film=j)))
    print(out)
    ft.check(out)


def still(path, scene, t):
    F, plan, _ = planned(str(path), 0)
    i = int(scene) if scene.isdigit() else next(k for k, p in enumerate(plan) if p['name'] == scene)
    F.picture(plan, i, float(t)).save(str(HERE / 'still.png'))
    print(HERE / 'still.png')


def sheet(path):
    import skia
    F, plan, length = planned(str(path), 0)
    shots = []
    for i, p in enumerate(plan):
        for q in [p['beats'][k + 1] - .1 for k in range(len(p['beats']) - 1)] + [p['dur'] - .4]:
            shots.append(F.picture(plan, i, q))
    cols, w, h = 3, 640, 360
    surface = skia.Surface(cols * w, -(-len(shots) // cols) * h)
    with surface as c:
        c.clear(skia.ColorWHITE)
        for n, m in enumerate(shots):
            c.drawImageRect(m, skia.Rect.MakeXYWH(n % cols * w, n // cols * h, w - 4, h - 4), skia.SamplingOptions(skia.CubicResampler.Mitchell()))
    surface.makeImageSnapshot().save(str(HERE / 'sheet.png'))
    print('%s: %s, %d pictures in %s%s' % (F.name, ft.clock(length), len(shots), HERE / 'sheet.png',
                                          '' if not F.missing else '  (%d lines not spoken yet: their lengths are guessed)' % len(F.missing)))


def voice(paths):
    import lesson
    groups = {}
    for path in paths:
        for F in lesson.load(str(path)):
            groups.setdefault((F.voice, F.speed), []).extend(F.lines())
    for (who, speed), lines in groups.items():
        BUILD.mkdir(exist_ok=True)
        (BUILD / 'lines.json').write_text(json.dumps(lines))
        sp.run([sys.executable, str(HERE / 'voice.py'), 'say', str(BUILD / 'lines.json'), str(HERE / 'voice'), '--voice', who, '--speed', str(speed)],
               check=True)


def clips(names):
    found = re.findall(r"^@clip\('(\w+)'", (HERE / 'clips.py').read_text(), re.M)
    names = names or found
    for n in names:
        if n not in found:
            sys.exit('clips.py has no clip called %s (there are %s)' % (n, ', '.join(found)))
    print('clips: ' + ', '.join(names), flush=True)
    for i in range(0, len(names), 2):
        ft.farm('clips.py', [[n] for n in names[i:i + 2]], BUILD / 'log')


def index():
    """A page with every lesson made so far: a picture, the number, title, length, and the film with captions."""
    import html
    import lesson
    items = []
    for meta in sorted(OUT.glob('*.json'), key=lambda p: json.loads(p.read_text())['number']):
        m = json.loads(meta.read_text())
        srt = OUT / (m['name'] + '.srt')
        if srt.exists():
            vtt = 'WEBVTT\n\n' + re.sub(r'(\d\d:\d\d:\d\d),(\d\d\d)', r'\1.\2', srt.read_text())
            (OUT / (m['name'] + '.vtt')).write_text(vtt)
        poster = OUT / (m['name'] + '.jpg')
        source = HERE / m.get('source', m['name'] + '.py')
        F, plan, _ = planned(str(source), m.get('film', 0)) if source.exists() else (None, None, None)
        if F:
            k = 1 if len(plan) > 1 else 0
            F.picture(plan, k, plan[k]['dur'] * .6).save(str(poster), lesson.skia.kJPEG, 88)
        items.append('''  <article>
    <video controls preload="none" poster="%(n)s.jpg"><source src="%(n)s.mp4" type="video/mp4"><track kind="captions" src="%(n)s.vtt" srclang="en" label="English" default></video>
    <p class="num" style="color:%(c)s">Lesson %(num)s%(part)s</p>
    <h2>%(t)s</h2>
    <p class="len">%(len)s</p>
  </article>''' % dict(n=html.escape(m['name']), c=m['accent'], num=m['number'], part=html.escape(' · ' + m['part'] if m['part'] else ''),
                       t=html.escape(m['title']), len=ft.clock(m['seconds'])))
    page = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lessons</title>
<style>
  body { margin: 0; background: #f6f7f9; color: #16181d; font: 17px/1.5 -apple-system, "Segoe UI", Avenir, Helvetica, Arial, sans-serif; }
  main { max-width: 1180px; margin: 0 auto; padding: 56px 24px; }
  h1 { font-size: 40px; margin: 0 0 6px; }
  .intro { color: #5b616b; margin: 0 0 36px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 28px; }
  article { background: #fff; border-radius: 16px; overflow: hidden; box-shadow: 0 6px 24px rgba(27, 36, 48, .08); }
  video { width: 100%%; display: block; aspect-ratio: 16 / 9; background: #16181d; }
  .num { margin: 16px 20px 0; font-weight: 600; font-size: 14px; letter-spacing: .02em; }
  h2 { margin: 4px 20px 0; font-size: 22px; }
  .len { margin: 2px 20px 18px; color: #5b616b; font-size: 15px; }
</style>
</head>
<body>
<main>
  <h1>Lessons</h1>
  <p class="intro">%d films. Each has captions; the button at the bottom right of a film turns them on or off.</p>
  <div class="grid">
%s
  </div>
</main>
</body>
</html>
''' % (len(items), '\n'.join(items))
    (OUT / 'index.html').write_text(page)
    print(OUT / 'index.html')


def main():
    a = sys.argv[1:] or ['help']
    if a[0] == 'clips':
        clips(a[1:])
    elif a[0] in ('voice', 'still', 'sheet', 'film', 'index'):
        into_skia()
        if a[0] == 'voice':
            voice(lessons(a[1:]))
        elif a[0] == 'still' and len(a) > 3:
            still(HERE / a[1], a[2], a[3])
        elif a[0] == 'sheet':
            sheet(lessons(a[1:2])[0])
        elif a[0] == 'film':
            import lesson
            ft.awake()
            for path in lessons(a[1:]):
                for j in range(len(lesson.load(str(path)))):
                    film(path, j)
        elif a[0] == 'index':
            index()
        else:
            sys.exit(__doc__)
    else:
        sys.exit(__doc__)


if __name__ == '__main__':
    main()

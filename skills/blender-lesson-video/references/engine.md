# The engine

## Contents

1. Setting up the Python
2. A lesson, its scenes and their timing
3. The pen: every drawing call
4. Ready-made scenes
5. Captions, fonts, formulas
6. Making the films and the index

## 1. Setting up the Python

The drawing uses skia-python. One Python environment can hold everything the lessons need, including the voice:

```sh
uv venv --python 3.12 ~/.local/share/blender-video/kokoro
uv pip install --python ~/.local/share/blender-video/kokoro/bin/python skia-python numpy kokoro-onnx soundfile faster-whisper
```

(`python3 -m venv` and `pip` work too.) Then download the Kokoro model as `references/voice.md` says. `make.py`
finds this Python by itself; one made elsewhere goes into `~/.config/blender-video/settings.json` as
`"lesson_python"` (and `"kokoro_python"` for the voice). Ask before installing anything.

## 2. A lesson, its scenes and their timing

`Lesson(name, title, accent, number, part, voice='af_heart', speed=1.0)`. The name is the file name of the film
(`out/L01.mp4`). A lesson file may define several lessons in `films = [...]`.

`@L.scene(*lines, lead=.5, gap=.38, tail=.9, dark=False)` decorates `def name(g, t, b)`:

- `g` is the pen for this picture;
- `t` is seconds since the scene began;
- `b` is a list of the moments (in seconds) when each spoken line starts.

Before the voice exists, line lengths are estimated (15 letters a second), so sheets and stills work at once; after
`make.py voice`, the real lengths are used. Write drawings against `b`, never against fixed seconds, and they
stay in time when a line changes.

Animation helpers: `ramp(t, a, d=.6)` (0 before a, rising to 1 over d seconds, eased), `ease(x)`,
`mix(a, b, k)`, `blend(colour_a, colour_b, k)`; on the pen `g.on(i)` (fades in as line i starts),
`g.step(*moments)` (how many have passed), `g.spread(i, n)` (n moments spread over line i).

Colours: `BLUE ORANGE AQUA YELLOW MAGENTA GREEN VIOLET RED`, `INK MUTED FAINT PALE WHITE BG`, `GOOD BAD GREY`.
The picture is 1920 x 1080; keep content inside x 140 to 1780 and y 90 to 940 (the caption sits below).

## 3. The pen: every drawing call

Every call takes `a`, an opacity from 0 to 1, so anything can fade in.

| call | draws |
|---|---|
| `text(x, y, t, size, w, color, a, al, fam)` | text on a baseline; w: regular, medium, demi, bold; al: l, c, r |
| `wrap(x, y, t, size, width, lead, …)` | wrapped text; returns the y below it |
| `width(t, size, w)` | text width in pixels |
| `box(x, y, w, h, color, a, r, stroke, sw, shadow)` | rounded rectangle |
| `line(x1, y1, x2, y2, color, sw, a, k)` | a line drawn k of the way (grows) |
| `arrow(x1, y1, x2, y2, color, sw, a, k, head)` | an arrow that grows |
| `dot(x, y, r, color, a, stroke, ring)` | a circle (ring: an outline colour) |
| `poly(points, color, sw, a, k)` | a line through points, drawn k of the way (charts that draw themselves) |
| `mark(x, y, ok, r, a)` | a round tick or cross |
| `person(x, y, size, color)`, `page(x, y, w, h)` | a person; a document |
| `card(x, y, w, h, title, sub, a, color, size)` | a white or coloured card |
| `chip(x, y, t, color, a, size, fill, al)` | a small tag |
| `title(t, sub, a)` | the scene's heading at the top left |
| `label(x, y, t, color, a, size, al)` | a word on a white tag, for pointing into clips |
| `bullets(x, y, items, first, width, size)` | points appearing one per spoken line from line `first` |
| `flow(y, boxes, starts, …)` | boxes in a row with arrows: a pipeline |
| `bars(x, y, w, rows, starts, hi, fmt, …)` | horizontal bars that grow; rows: (name, value, colour) |
| `axes(x, y, w, h, xt, yt, fx, fy, xl, yl)` | a chart frame; returns P(x, y) → pixels. `lin(lo, hi)`, `log(lo, hi)` scale |
| `table(x, y, head, rows, widths, size, hl, first, mono)` | a table whose rows can appear one per line |
| `state(x, y, w, rows, title)` | a debugger panel; rows (name, value, changed) |
| `code(x, y, w, text, hl, size, name, cut)` | a dark code panel with coloured words; hl: bright lines |
| `source(path, start, n, end)` | (not on the pen) lines of a real file, to give to `code()` |
| `eq(x, y, formula, a, color, al, size)` | a LaTeX formula (needs pdflatex and pdftocairo) |
| `clip(name, picture, a, zoom, cx, cy)` | a 3D clip's picture, full screen; returns where(label) → (x, y) |
| `play((t0, f0), (t1, f1), …)` | which clip picture to show now, moving between those times |
| `robot(x, y, size, pose, a)` | the teacher: rest, wave, point, think; mouth follows the voice |

`g.c` is the skia canvas itself, for anything else (paths, gradients, images).

## 4. Ready-made scenes

- `L.open(title, *lines, learn=[...])`: accent background, "Lesson n · part", the title, what you will learn
  (appearing during lines 2 and 3), the robot waving. `title=None` uses the lesson's title.
- `L.ask(question, points, answers, spoken_question=None, pause=3.5)`: the robot asks; a ring counts the
  thinking pause; each point appears with its spoken answer.
- `L.decide(title, rows, lines, why=(row, reason), cols, widths)`: a decision table, one line per option, then
  the choice lights up with its reason.
- `L.close(big, *lines, sub='')`: accent background, "Remember", the one sentence, what comes next, the robot
  waving goodbye.

## 5. Captions, fonts, formulas

- Captions are burned in at the bottom (dark rounded box, white text) and written to `out/NAME.srt`; the index
  page uses `.vtt` copies. Each spoken line is cut into captions of at most 74 letters, timed by their share of the
  line's letters.
- `{shown|spoken}`: the caption shows the first part, the voice says the second.
- Fonts are found by name: Avenir Next, Helvetica Neue, Segoe UI, Inter, Noto Sans, DejaVu Sans (the first one
  installed); Menlo, SF Mono, JetBrains Mono, Consolas, DejaVu Sans Mono for code. Signs a font lacks (arrows, maths)
  come from a font that has them.
- Formulas: `g.eq(x, y, r'\frac{\partial E}{\partial w}')` sets LaTeX once and caches the picture
  (`build/eq`). It needs `pdflatex` (TinyTeX is small: https://yihui.org/tinytex/) and `pdftocairo` (poppler).

## 6. Making the films and the index

- `python3 make.py film` draws every lesson's pictures in pieces of 150, as many side by side as the computer has
  cores, joins them, lays the voice under them at -16 LUFS (speech alone), and writes the subtitles. A minute of
  lesson takes about 15 seconds on an M3 Max.
- `out/NAME.json` describes each film (title, number, part, length, scenes); `python3 make.py index` turns them
  into `out/index.html` with a picture of each lesson, its length and the film with captions. Copy the whole
  `out` folder to share it, or publish it as a static site.

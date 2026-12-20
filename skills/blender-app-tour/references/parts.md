# Parts and helpers

Everything `tour.py` can use. Positions are pixels on a stage, y going down, from the top left of the group a
part is in; times are seconds. Colours are hex strings (`'e8590c'`) or one of these letters, which `theme()`
sets from the app's colours: `w` text, `d` dim text, `a` accent, `g` good, `o` warning, `r` bad, and `y`
yellow, `c` cyan, `b` blue, `p` purple, `k` pink.

## Contents

1. Interface parts (`parts.py`)
2. Camera, cursor, captions
3. Drawing underneath (`kit.py`)
4. Animation (`kit.py`)
5. Output (`output.py`) and sound events

## 1. Interface parts

| part | what it is |
|---|---|
| `theme(light=False, **colours)` | the app's colours; call before drawing. `theme(light=True, accent='e8590c')` |
| `backdrop(col, glows, strength)` | dark stage with slow coloured glows that also tint the windows' edges |
| `Window(name, x, y, w, h, kind, title, url)` | kind `mac`, `browser`, `phone` or `plain`; draw into `.body`, which starts below the bar |
| `Dialog(x, y, w, h, title)` | a smaller window in front: `.open(t)`, `.close(t)`, `.fly(t, part)` shrinks it into a part |
| `Sidebar(win, items, w, title, picked)` | the column on a window's left; items are words or (icon, words); `.pick(t, i)` |
| `Rows(p, x, y, w, items, H, gap, ticks, icons)` | a list whose rows come, go and move: `.add(t, title, sub, i)`, `.remove(t, row)` |
| `Row(p, x, y, w, h, title, sub, ticks)` | one line: `.press(t)` selects, `.tick(t)` marks done, `.calm(t)` unselects |
| `Button(p, x, y, label, w, h, kind, col, icon_)` | kind `fill`, `soft` or `text`; `.hover(t0, t1)`, `.press(t)` |
| `Field(p, x, y, w, label, hint)` | a box to type into: `.press(t)`, `.type(t, words)` returns when done, `.leave(t)` |
| `Toggle(p, x, y, on)` | a switch: `.press(t)` |
| `Check(p, x, y, label, on)` | a tick box with words: `.press(t)` |
| `Menu(p, x, y, items)` | opens on a click: `.open(t)`, then `cursor.click_on(t2, menu.rows[1])` picks and closes |
| `Terminal(p, x, y, w, h, title, prompt)` | `.run(t, 'npm test', ['[g]all 12 passed[/]'])` types, answers and returns when done; `.clear(t)` |
| `Progress(p, x, y, w, h, col)` | `.to(t0, t1, share)` fills to that share |
| `bars(p, x, y, w, h, values, t, col, labels)` | columns that grow one after another (values 0 to 1) |
| `Swap(p, x, y, **text)` | text replaced at given moments: `.set(t, words)` |
| `typed(p, s, x, y, t, dt)` | letters appearing one by one; returns (objects, end time, x after the last letter) |
| `lines(p, x, y, items, t, dt)` | lines appearing one after another |
| `icon(p, kind, cx, cy, size, col)` | plus, x, check, play, down, right, folder, page, home, mail, bolt, star, heart, gear, search, dot, ring, person, menu |
| `keycap(p, x, y, label)` and `press_key(k, t)` | a keyboard key, pressed at t |
| `mark(t0, t1, part)` | a coloured outline that draws the eye to a part |
| `toast(t0, t1, title, sub, icon_, col)` | a notification at the upper right of the picture |
| `dim(t0, t1, a)` | darkens the app so something on the picture itself stands out |
| `opening(t1, words, sub)` | big words beside the app at an angle; fly to the first scene from t1 |
| `ending(t, words, sub, hold)` | the app steps back into the dark and the last words stay; returns the film's end |
| `never(part)` | hidden until `show()`, `show_from()` or `pop()` |
| `where(part, dx, dy)` | (x, y, depth) of a part's middle on the stage, after all movement so far |
| `mixed(a, b, k)`, `ink(back)` | a colour moved towards another; black or white, whichever reads on `back` |

Text takes colour tags: `'[g]passed[/] in 2 s'`. Fonts: `ui` (the interface), `head` and `body` (captions),
`mono` and `monob` (code). Each takes the first that exists of a list in `kit.FONTS`: system fonts on a Mac or
Windows, Blender's own Inter and DejaVu Sans Mono everywhere else, so a film always has letters.

## 2. Camera, cursor, captions

- `look(t0, t1, part, fill=.55, dx, dy, rx, ry, least=760)`: fly so the part fills that share of the
  picture, a little above the middle (the caption sits below). `fill=.77` on a window shows all of it.
- `cam(t0, t1, cx, cy, W, rx, ry, rz)`: look at stage point (cx, cy) with W pixels across the picture.
- `cursor = Cursor()`, then `cursor.to(t0, t1, part or x, y)`, `cursor.click(t)`,
  `cursor.click_on(t, part, lead=.85)` (moves, rests, clicks at t, the part reacts),
  `cursor.drag(t0, t1, part, x, y)`, `cursor.down(t)`, `cursor.up(t)`.
- `caption(t0, t1, title, sub, keys=((t, 'Cmd K'),))`: title and one line at the bottom; keys shown beside it.
- `say(t, words)`: a spoken line starting at t; returns when it ends (estimated until the voice exists,
  then measured). `{shown|spoken}` sets a different pronunciation.

## 3. Drawing underneath (kit.py)

| function | draws |
|---|---|
| `N(name, parent, x, y, w, h, z)` | a group: children are placed from its top-left corner; it scales and turns around its middle |
| `plate(p, x, y, w, h, col, r, z, alpha, thick, dyn)` | rounded rectangle; `thick` gives it sides, `dyn` lets its colour change |
| `frame(p, x, y, w, h, r, t, col)` | outline of a rounded rectangle, t pixels wide |
| `disc(p, cx, cy, r, col, soft)` | circle; `soft` makes it a glow |
| `ring(p, cx, cy, r, col, width)` | a ring |
| `shape(p, pts, x, y, col)` | free polygon from pixel points |
| `text(p, s, x, y, F, col, font, align, line)` | text whose baseline starts at (x, y) |
| `picture(p, path, x, y, w, h, r)` | an image file (logo, photo, screenshot) cut to fill a rounded rectangle |
| `mat(hexc, blend, soft, image)`, `metal(name, hexc)` | materials; flat glowing colour, or metal that catches the coloured light |
| `width(s, font, F)`, `plain(s)` | text width in pixels; text without colour tags |
| `collection(name)` | puts what follows into a named collection (tidy .blend files) |

## 4. Animation (kit.py)

Every function works in seconds and moves from wherever the part is at t0, so steps chain naturally.

| function | does |
|---|---|
| `move(n, t0, t1, x, y, z, ease)` | slides a group to a new top-left corner |
| `scale(n, t0, t1, s)`, `turn(n, t0, t1, rx, ry, rz)` | grows, turns (degrees) |
| `fade(n, t0, t1, a)`, `fade_in(n, t0, t1, a=1)` | changes opacity; `fade_in` stays invisible before t0 |
| `tint(o, t0, t1, hexc)` | changes a `dyn` plate's colour |
| `rect(o, p, t0, t1, x, y, w, h)` | stretches a 100 x 100 plate into a rectangle |
| `pop(n, t, d, s0)`, `unpop(n, t, d)` | appears with a small bounce; goes away |
| `show(n, t0, t1)`, `show_from(n, t)`, `hide_at(n, t)` | visible only in stretches |
| `key(n, path, i, t0, t1, v, ease)` | any single value |
| `now(n, path, i)`, `preset(n, path, i, v)` | the value so far; where the next movement starts |
| `flush(roots)` | writes all keys (`finish()` calls it) |

Easings: `io` (in and out), `out`, `in`, `lin`, `soft`, `back` (a small overshoot).

## 5. Output and sound events

`run(end, name)` is the last line of `tour.py`; `make.py` drives it. `output.py` renders stills, frame ranges
and the motion-blur pass for camera flights (`flights.json` lists the frames where the camera moves fast), and
saves the .blend.

`sound(t, kind)` records an interface sound: `click`, `key`, `type`, `whoosh`, `pop`, `tick`, `ding`
(something needs the viewer) or `good` (it worked). The parts call it themselves; call it directly for
moments you build by hand. `sound.py` turns the list into the effects track.

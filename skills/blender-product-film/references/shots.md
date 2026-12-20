# Shots

## Contents

1. How a shot is made
2. The demo's five shots
3. Props
4. Studio helpers
5. A new shot, step by step
6. Rendering, passes and resuming

## 1. How a shot is made

Each shot is one function in `shots.py`, named like the shot in `film.SHOTS`. It gets an empty scene (made by
`begin()`, with the right frame range) and builds everything: world, floor or room, props, lights, camera, and
what moves when. Times are seconds from the shot's first beat; the shot already shows during its dissolve, so
it starts at `t = -FADE / FPS` (-0.5 s), and it ends at `bars x 2.5 s`. `f(t)` turns seconds into the shot's
picture number. The function returns an exposure correction (0 for none), used by the render settings.

`cue(t, kind, side, loud)` marks a sound: `side` -1 left to 1 right, `loud` 0 to 1. `sound.py` knows sweep,
open, close, wake, chime, glint, whoosh, swish, click, tick, key, type, pop, ding, good, boom and rise.

Screens: `laptop(picture=screens('desk-laptop'))` plays the folder `build/screens/desk-laptop` with the shot;
`last('desk-laptop')` shows its last picture as a still. The screen's brightness is `lap.on` (0 to 1).

## 2. The demo's five shots

| shot | set | moves | light |
|---|---|---|---|
| reveal (3 bars) | black world, dark reflective floor, a closed laptop | a thin light sweeps along the front edge, the lid opens (2.2 to 3.7 s), the screen and key backlight wake, the camera rises from floor level | moving sweep light, rim from behind growing, a top light that comes up after it opens |
| desk (2 bars) | wooden desk, wall with a window and the city at night, mug, notebook, books, lamp, phone | the camera slides in while focus moves from the mug to the screen; a task is typed on the screen | cool window light from behind, warm key from the left, lamp |
| phone (2 bars) | a photo backdrop (sweep) | the phone turns slowly from -34 to 14 degrees | neutral key, purple and teal strips for the edges, coloured washes on the backdrop |
| making (2 bars) | the desk again from above | the camera turns; wire, clay, colours and light passes wipe into each other | as the desk |
| end (2 bars) | backdrop, laptop and phone | almost still, out of focus behind the end card | low key, rim, a purple wash |

## 3. Props (`props.py`)

All are real size, in metres, standing on z = 0 unless `at` says otherwise; `turn` is degrees around the vertical.
Each returns a `Thing` with `.root` (move, turn or key it) and named parts.

| prop | notes |
|---|---|
| `laptop(at, turn, angle, picture, level, body)` | 14-inch: keys with letters, trackpad, speaker grilles, hinge, feet. `.hinge` (key `rotation_euler.x` to `-angle`), `.on` (screen), `.backlight` (keys) |
| `phone(at, turn, picture, level, body, size, corner)` | upright, screen facing -y; lay it down with `ph.root.rotation_euler.x = r(-90)` |
| `tablet(…)`, `monitor(…)` | 11-inch tablet; 27-inch display on a stand |
| `panel(at, turn, w, h, picture, tilt)` | a screen floating in the air, for software without a device of its own |
| `mug`, `book`, `notebook`, `lamp` | desk things; `lamp` is also a warm light |
| `desk(at, size)` | wooden top; returns its height so things stand on it |
| `room(wall, window, night)` | a wall with a window; at night, soft city lights outside for bokeh |
| `floor(col, rough)` | a wide dark floor that reflects a little |
| `sweep(col, size, bend)` | a paper backdrop curving from floor to wall: no horizon line |

## 4. Studio helpers (`studio.py`)

- Materials: `material(name, col, rough, metal, **inputs)` (any Principled input, `Coat_Weight=.5`),
  `aluminium`, `anodised`, `glass`, `plastic`, `ceramic`, `paper`, `fabric`, `plaster`, `wood`, `holes`,
  `glow(col, strength)`, `screen(picture, level)`, `bump(m)`, `shared(name, make)`; `on(m)` is the
  brightness handle of a screen or glow. `Shader(m)` builds node trees in a few lines.
- Shapes: `slab` (rounded box), `plate` (flat rounded rectangle with its picture), `lathe` (turned from a
  profile, like a vase), `cylinder`, `sphere`, `words` (letters lying flat), `rounded`, `mesh_object`.
- Light: `light(name, at, target, power, col, size, size_y, kind, spread, cone, shape, seen)`, `world(col)`,
  `kelvin(t)`, `camera_only(o)` (seen but neither lit nor reflected).
- Movement: `keys(owner, path, [(t, value), …], index, ease)` with ease `smooth`, `linear` or `hold`;
  `every_frame(owner, path, values)`; `wobble(owner, path, index, strength, period)` for a slow random drift;
  `ease(t, a, b)`; `times()`.
- Camera: `camera(path, look, lens, fstop, focus, t0, t1, amount, roll, drift)`. `path` is a list of points the
  camera glides through on a smooth curve (Catmull-Rom) from `t0` to `t1` (the whole shot by default); `look`,
  `lens` and `focus` can be one value or one per point; `amount` is how much it eases in and out (0 constant
  speed); `drift` a slow hand-held wander.

## 5. A new shot, step by step

1. Add it to `film.SHOTS` (name, bars, music level 0 to 3 or 'end', a sentence of what happens).
2. Write the function in `shots.py` and add it to the `run({...})` at the end.
3. If a screen shows something new, add `shotname_device()` to `screens.py` and run `python3 make.py screens`.
4. `python3 make.py still NAME -0.4,1,2.5,4.9` until the light and framing are right; check the middle
   1080 x 1080, where both cuts overlap.
5. Add its words to `film.CARDS` and its line to `film.VOICE`, and give it a grade in `film.GRADE`.
6. `python3 make.py draft`.

## 6. Rendering, passes and resuming

`make.py` renders every shot into `build/QUALITY/SHOT/0001.png …` with two Blenders side by side (set
`SIDE_BY_SIDE=1` on a small GPU). Pictures that exist are kept, so a stopped render continues where it was; if
the shot scripts change, a stamp notices and the frames of that quality are made again.

The making-of shot renders three times: `wire` (Workbench-like lines from an emission wireframe), `clay` (one grey
material in the shot's own light) and `lit`, which also saves the denoising albedo, the surfaces' own colours,
as the `albedo` pass. `edit.py` wipes from one pass to the next at the times in `film.PASSES`.

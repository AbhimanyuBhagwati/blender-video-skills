# 3D clips and the robot

## How a clip works

A clip in `clips.py` is a function decorated with `@clip(name, pictures)`. It builds its scene once and returns
`f(t)`, which puts everything where it belongs at picture t (0 to pictures - 1, 30 a second). Nothing is
keyframed: positions, sizes and colours are computed from t, which keeps clips easy to read and change.

```python
@clip('sorting', 180)
def sorting():
    floor('#dbe9fb', 9)
    blocks = [box((.8, .8, h), (i - 3, 0, h / 2), BLUE) for i, h in enumerate([.6, 1.8, 1.1, 2.4, .9, 1.5, .4])]

    def f(t):
        for i, o in enumerate(blocks):
            vis(o, pop(t, 5 + i * 4))                  # each block pops up in turn
        A['tallest'] = (0, 0, 2.8)                      # a named point: the lesson can label it
        look((0, -14, 7), (0, 0, 1), 40)
    return f
```

Then `python3 make.py clips sorting` renders `build/clips/sorting/0000.jpg …` and `sorting.labels.json`. In the
lesson: `where = g.clip('sorting', g.play((b[0], 0), (b[2], 179)))` and `g.label(*where('tallest'), 'tallest')`.

## Helpers

- Things: `box(size, loc, color, parent, r)` (rounded box), `ball(rad, loc, color)`, `disc(rad, h, loc, color)`,
  `rod(a, b, r, color)`, `arrow(a, b, r, color)` with `set_arrow(p, a, b, r, k)`, `text(body, loc, size, color)`,
  `empty(loc)`, `floor(color, rad)`.
- Changing them: `vis(o, k)` (size; 0 hides), `tint(o, colour)`, `span(rod, a, b, r, k)`, `look(camera_at, target, lens)`.
- Time in pictures: `ramp(t, a, d=20)`, `pop(t, a, d=14)` (grows with a small overshoot), `ease`, `mix`.
- Materials take their colour from the object, so any number of colours costs nothing: `MATTE`, `INKM`
  (letters), `GLOW` (lights up).
- Same-shaped things share one mesh, so a clip with thousands of objects still builds in seconds.
- The look: pale ground, a coloured round stage, two soft suns, EEVEE at 24 samples, 'Standard' colour (so the
  colours are exactly the hex values). A picture takes about half a second.

## Labelled points

Everything stored in `A` inside `f(t)` is projected into the picture for every frame and written to
`NAME.labels.json` as fractions of the picture. Labels then follow moving things exactly, and the words are drawn by
the lesson, sharp, in the lesson's font, and can be changed without rendering the clip again.

## The robot

The `robot` clip renders 50 transparent pictures: 5 poses (rest, two waving pictures, point, think) times eyes open
or shut times 5 mouth openings. The lesson chooses one per moment: the pose you ask for, a blink every 4 seconds, and
the mouth from the voice's loudness. To change its look (colours, shape), edit `Robot` in `clips.py` and render
`python3 make.py clips robot` again.

## Without 3D

Not every lesson needs Blender: diagrams with `poly`, `flow`, `axes` and `table` carry most ideas. A middle way
for objects that should look solid: render each once as a transparent picture (about 450 pixels, like the
robot) and move, scale and fade those pictures in 2D with `g.c.drawImageRect`. It looks almost as good at small
sizes and renders in seconds.

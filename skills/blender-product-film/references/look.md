# Look: light, materials, camera, grade, titles

## Light

A product shot has few lights, each with one job. Start with these and only add when something is missing.

| light | where | job |
|---|---|---|
| key | large and soft (1 to 2 m), to one side and above, 30 to 60 degrees off the camera | shape and readable surfaces |
| rim | behind the product, above, narrower | a bright edge that separates it from the dark |
| fill | none, or very weak on the other side | only if the shadow side goes to pure black |
| practical | in the picture: a lamp, a screen, the city through a window | warmth, depth, a reason for the light |
| accent | a moving light (a sweep along an edge) | a moment, on a beat |

`light(name, at, target, power, col, size)` makes an area light aimed at a point; `col` is a colour
temperature (2700 warm bulb, 4000 moonlight, 5600 daylight, 7000 shade) or a hex colour. `keys(l.data,
'energy', [(t, watts), …])` animates it.

**Screens.** A screen is black glass: it reflects everything bright in front of it. A light in the screen's
reflection washes out the picture on it. Before rendering, imagine the screen as a mirror and check what it
sees from the camera: move lights behind or beside the product, make them smaller, or turn their reflection off
(`l.visible_glossy = False`). The demo's first versions had both of these problems.

**Dark floors** reflect a little (roughness about 0.3); the product's reflection grounds it. Too shiny and
the floor becomes a mirror; too bright a key and it turns grey.

**Coloured washes** on a backdrop (purple left, teal right) give a phone or tablet shot energy; keep the
product itself lit by a neutral key so its colours stay true.

## Materials

`studio.py` has the usual ones, all procedural (no image files, nothing to license): `aluminium` (bead-
blasted), `anodised`, `glass` (the front of a screen), `plastic`, `ceramic`, `paper`, `fabric`, `plaster`,
`wood` (grain from noise), `holes` (speaker grilles), `glow` (LEDs, bulbs, city lights) and `screen` (black
glass showing a picture or a sequence).

- Every edge in the real world is rounded; `slab(…, bevel=.001)` catches a thin highlight on edges.
- Fine surface texture (`bump`) stops large surfaces looking like plastic toys.
- Keep it subtle: real materials are less saturated and less shiny than one expects.

## Camera

- Real sizes, lenses of 24 to 50 mm. Wide (24 mm) close to the product makes it heroic; long (50 mm and
  more) from further away flattens it into a catalogue picture.
- `camera(path, look, lens, fstop, focus)` glides through the points of `path` on a smooth curve while it
  looks at `look`; `drift` adds a slow hand-held wander. An f-stop of 2.8 to 5.6 with focus on the product's
  front edge gives depth without losing the product.
- Move slowly and constantly: a push in, a slide, a rise. One move per shot. Big moves only on a beat.
- A focus pull (from the foreground to the product) is a cheap, very cinematic move.

## Render

- Cycles, path traced. Draft: half size, 16 samples. Stills: 96. Film: 512 samples, adaptive threshold
  0.006, at least 64, OpenImageDenoise with albedo and normal, an animated seed (so leftover noise doesn't
  stand still), motion blur.
- AgX 'Medium High Contrast' as the view: bright lights roll off smoothly instead of clipping, colours stay rich.
- 1920 x 1350 for every shot: the 16:9 cut shows its middle 1920 x 1080, the 4:5 cut its middle 1080 x 1350.
  Frame the important thing in the middle 1080 x 1080 and both cuts work. `film.FRAMING` shifts or pans a cut
  when a shot needs it.

## Grade

The edit lifts the dark and middle tones a little (a curve through 0.06, 0.25, 0.5 and 0.8, raised by 0.03,
0.11, 0.12 and 0.08) and adds 18% saturation, scaled by `film.GRADE` per shot. It is what turns a correct
render into a warm, rich picture. Dark, moody shots take 0.4 to 0.7; bright daytime shots 0.3 or less.

## Titles

- Inter (it comes with Blender), white on the picture with a soft dark shadow, gold for small words above.
- Name and title in spaced capitals; sentences in normal case.
- Upper third for titles, lower third for labels; the middle belongs to the product.
- Few words, large; at most two lines.

## Sound

- The music is written in code in `sound.py`: chords per bar, sections that follow the shots' energy
  (0 to 3), a riser into each bigger section, a boom under the end card. Change the chords and tempo there.
- Every visible movement has a sound, placed by `cue()` in the shot or by the interface events of the screens.
- Voice at -16 LUFS; music at -17 and about 9 dB lower under each spoken line; effects at -24; the whole
  at -14 LUFS with peaks under -1 dB, as YouTube, LinkedIn and Instagram play it.

# Product stills and turntables

For a website, a store page or a README, people often want pictures rather than a film: the product alone on a
transparent background, from a few angles, or a full turn for a 3D spinner.

```sh
blender -b --factory-startup -P turntable.py -- laptop turntable 180 still 1200
```

renders the laptop (any function of `props.py`: `laptop`, `phone`, `tablet`, `monitor`, `panel`, `mug` …) as
180 pictures, 2 degrees apart, 1200 x 1200, RGBA, into `turntable/0001.png …`. What it does, and why:

- **One orthographic camera** for every picture, fitted to the product's size: the product never changes
  size or wobbles while it turns, which is what a spinner needs. Pictures from a perspective camera look
  better alone; for a set of single stills, use `make.py still` on a shot instead.
- **A transparent background with the shadows kept** (a shadow-catcher floor), so the pictures sit on any
  page colour.
- **Soft studio light**: a large key, a rim and a weak fill, plus a little light from everywhere, so no side
  goes black as it turns away.
- **The screen** shows the last picture of the product's screen sequence when one exists.
- Pictures that exist are kept, so a stopped render goes on where it was.

For a web spinner, 36 or 72 pictures are enough (10 or 5 degrees apart); make them into WebP or a short video:

```sh
ffmpeg -framerate 30 -i turntable/%04d.png -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 0 -crf 30 spin.webm
```

For a still on a coloured background, render one frame and put the colour under it in the page, not in the
picture, so it can change later.

A quicker, lighter way to show 3D things in a 2D explainer: render each prop once as a transparent picture
(about 450 pixels), then move, scale and fade those pictures in the 2D film. It looks almost as good at small sizes
and renders in seconds.

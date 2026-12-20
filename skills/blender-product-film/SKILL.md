---
name: blender-product-film
description: Makes a cinematic product film in Blender, like a launch video. Real-size 3D devices (laptop, phone, tablet, monitor) are path-traced in Cycles, with the product's own screens playing on them, camera moves on the beat, a making-of sequence, titles, music written in code, sound effects and an optional voice-over. It delivers both a 16:9 and a 4:5 cut with subtitles. Use it whenever someone wants a launch or announcement video, a promo, a teaser, a LinkedIn or social video about something they built, a hero or reveal shot, a slick keynote-style film, or product renders, even if they never mention Blender.
---

# Product film in Blender

A product film tells a short story with light: the thing appears, shows what it does in a real setting, and
leaves the viewer with its name. Here every frame is path-traced (Cycles) from real-size models, so the light,
reflections and depth of field behave like a camera's. The screens play the product itself, drawn with the
app-tour parts or taken from a screen recording.

The kit in `assets/kit` holds everything plus a complete 27-second demo film for an invented to-do app,
"Tidy": a reveal in the dark, an evening desk, a phone in coloured light, a making-of, and an end card.
Copy it, then change the story.

Needs Blender 5 or newer and ffmpeg, and a GPU helps a lot (Apple Silicon, NVIDIA or AMD). A voice is
optional (see `references/voice.md`). `python3 filmtools.py where` shows what was found.

## The rule that matters most: a whole film first

People want to see the film, not pieces of it. The order is always:

1. the plan (story table), agreed;
2. `make.py sheet`: three draft pictures of every shot, to fix light and framing cheaply;
3. `make.py draft`: the complete film, both cuts, with sound and titles, in minutes. Hand this over;
4. after the person's notes, `make.py film --detach`: the full-quality film, which takes hours and goes on
   when the session ends. `make.py progress` says how far it is and how long is left; tell them that number
   rather than guessing.

Never present single shots, a grey animatic or a folder of stills as "the video". Be honest about what was
checked: you can look at stills and contact sheets and measure loudness and timing; you cannot watch the
motion or hear the mix. Ask the person to watch the draft.

## How to make one

1. **Find the story in the facts.** Read the product's README, site or code, and use it if you can. Write
   down what it does, for whom, and two or three facts with a source each (numbers, platforms, price). Only
   these facts may appear in the film. Find the one moment that shows why it matters: the product doing its
   job, live, on its own screen.

2. **Write the plan** as a table: shot, bars, what the viewer sees, what moves, the words on screen and the
   spoken line. Shape: something surprising in the first 2 seconds, the product in use, a second place or
   device, an optional making-of, the name and where to get it. 20 to 40 seconds for social media, up to 90
   for a launch page. `references/story.md` has the patterns that worked and the wording rules (titles say
   what a thing does for the viewer, never only its name).

3. **Start the film's folder**: `python3 <this skill>/scripts/start.py "~/Movies/<Product> film"`. Run
   everything below inside it.

4. **Put the plan into `film.py`**: the shots in bars of music (at 24 fps and 96 bpm a bar is 60 frames, so
   cuts land on the beat), the words on screen, the spoken lines, the framing of each cut and the grade.

5. **Make the screens** in `screens.py`: one function per shot and device, drawn with the app-tour parts
   (windows, rows, fields, buttons, notifications …) so the screen shows the product doing its job in time
   with the shot. Or use a real screen recording: `python3 make.py screen recording.mov desk-laptop 12.5`.
   Real content on the screens makes the biggest difference between a dull render and a film.

6. **Build the shots** in `shots.py` from `props.py` (laptop, phone, tablet, monitor, floating panel, mug,
   books, notebook, lamp, desk, room with a window at night, photo backdrop, dark floor) and `studio.py`
   (materials, lights, camera paths, keys in seconds). `references/shots.md` explains the five demo shots
   and how to light a product so its screen stays readable.

7. **Look while you build**: `python3 make.py still desk 0.5,2.5,4.5` renders those moments of one shot in
   seconds (`stills.png`); `python3 make.py sheet` gives three of every shot (`sheet.png`). Fix light and
   framing here; it is a hundred times cheaper than in the film.

8. **The voice** (if wanted): `python3 make.py voice` speaks `film.VOICE` and checks every line by
   listening; the film's sound places them. When it is shared, say plainly that the voice is made by a
   computer.

9. **The draft**: `python3 make.py draft`. It makes `<Name>-16x9-draft.mp4` and `<Name>-4x5-draft.mp4`
   (half size, a few minutes on an M-series Mac) with the music, effects, voice and titles, plus subtitles,
   and checks both files. Look at a contact sheet of each
   (`python3 filmtools.py sheet sheet.png <Name>-4x5-draft.mp4 12`), then hand them over.

10. **The film**: `python3 make.py film --detach`, then `python3 make.py progress` now and then. Full quality is
   512 samples a pixel with motion blur; on an M3 Max the demo takes roughly two to four hours. It continues
   where it stopped if it is stopped. When it is done, check both files again and hand over the films and their `.srt`.

## What makes it look expensive

Read `references/look.md` before lighting. In short:

- Real sizes (a laptop is 31 cm wide) and lenses between 24 and 50 mm, aperture f/2.8 to f/5.6: depth of
  field then looks right by itself.
- Few lights, each with a job: a large soft key from the side, a rim from behind for the edges, a practical
  in the picture (a lamp, a screen) for warmth. Keep every bright light out of the screen's reflection,
  or the screen washes out (move it, or `seen=False` / `visible_glossy`).
- Something always moves, slowly: the camera glides on a smooth path, and focus or light changes during
  the shot. Nothing moves fast except on purpose, on a beat.
- The grade in the edit (lifted shadows, a little more colour) and AgX in the render make the colours rich
  without clipping.
- Titles in the upper third, short, in one typeface, with a soft shadow; captions say what a thing does.
- The sound is half the film: music in sections that rise with the shots, an effect for every visible
  movement, the voice clear above both. Mastered to -14 LUFS.

## Files in the kit

| file | what it is |
|---|---|
| `film.py` | the film on one page: shots in bars, words on screen, spoken lines, framing, grade |
| `shots.py` | the shots; one function each, building the scene and its camera |
| `props.py` | the things: devices, desk things, rooms, floors, backdrops |
| `studio.py` | materials, shapes, lights, camera paths, keys in seconds, render settings |
| `screens.py` | what the screens show, drawn with `parts.py` and `kit.py` (the app-tour toolkit) |
| `cards.py` | the words on screen, as transparent pictures for each cut |
| `edit.py` | cuts the film: dissolves, wipes, grade, framing of each cut, cards, fade out |
| `sound.py` | the score (chords, tempo, sections), effects from the shots' cues, voice, mix |
| `make.py` | every command above |
| `filmtools.py`, `synth.py`, `voice.py` | finding Blender, rendering side by side, checking; sound from numbers; the voice |

`python3 make.py save desk` writes `desk.blend`: the person can open the shot in Blender, look around and
change it by hand.

## References

- `references/story.md`: story shapes, wording, facts and the post that goes with the film.
- `references/look.md`: light, materials, camera, grade and titles.
- `references/shots.md`: the demo's five shots, the props and studio helpers, and how to make a new shot.
- `references/blender-notes.md`: Blender 5 behaviour that cost time before.
- `references/voice.md`: the voices, how to set them up and how lines are checked.
- `references/stills.md`: product stills and turntables (transparent PNGs for a site or a store).

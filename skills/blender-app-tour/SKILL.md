---
name: blender-app-tour
description: Makes a polished tour video of an app, website or terminal tool in Blender. Its windows are rebuilt as a 2.5D stage, with a camera that flies to each feature, a cursor that clicks and types, captions, music written in code, interface sounds and an optional voice-over. Output is a 1080p60 MP4 with chapters and subtitles. Use it whenever someone wants a feature walkthrough, product demo, tutorial, how-to-use video, onboarding clip, launch video or animated UI for software, or asks to show what they built in a video, even if they never mention Blender.
---

# App tour in Blender

A tour shows software doing its job: the app's windows rebuilt from rounded plates and text in a 3D scene,
filmed by a camera that glides from one feature to the next while a cursor clicks, types and drags. It looks
like a careful screen recording, but sharper, calmer and fully controlled, and it is made from a script, so
every change is cheap.

The kit in `assets/kit` holds everything, plus a working 20-second demo of an invented to-do app. That demo is
the template: copy it, then replace the app.

Needs Blender 5 or newer and ffmpeg. A voice is optional (see `references/voice.md`). Check what is installed
with `python3 filmtools.py where` in the film's folder.

## The rule that matters most: a whole film first

People want to see the video, not pieces of it. Show the first complete draft early (`make.py draft` takes a
few minutes), and make the slow full-quality film only after that. Never hand over single shots, a grey
animatic or a list of stills as "the video". When a render is running, say how far it is (`make.py progress`
in the product kit, or the frame count in the log) instead of guessing.

Say honestly what was checked. You can look at stills and contact sheets, and measure length, loudness and
timing; you cannot watch motion or hear the sound. Ask the person to watch the draft and tell you what feels off.

## How to make one

1. **Learn the app for real.** Run it, read its README and code, and list the features with their real names,
   labels and colours. A tour that shows a button the app doesn't have is worse than no tour. Screenshots
   help you rebuild the look; private ones (mail, documents, chats, other people's names) never go into a film.

2. **Plan it like a person would.** Write a short shot list before any code: for each moment, what the
   viewer sees, what happens, and the caption (a title of one to three words, and one line saying what it does
   for the viewer, not what it is called). Order: hello (3 s), the main job done once from start to end, then
   the details that make it nice, then goodbye. Two to three minutes is plenty for a whole app; 20 to 40 s
   for a social clip. Show the plan to the person when the app isn't yours to judge.

3. **Start the film's folder:**
   `python3 <this skill>/scripts/start.py "~/Movies/<App> tour"`
   copies the kit with the demo. Run every command below inside that folder.

4. **Rebuild the interface** in `tour.py` from the parts in `parts.py` (windows, sidebars, rows, buttons,
   fields, toggles, menus, terminals, charts, notifications). `theme()` takes the app's own colours. Build only
   what the tour shows. `references/parts.md` lists every part and helper.

5. **Write the tour** in `tour.py`: `look()` flies the camera to a part, `cursor.click_on()` moves the cursor
   there and clicks, `field.type()` types, `caption()` explains, `say()` adds a spoken line. Times are
   seconds; most functions return when they finish, so the next step starts from there.

6. **Look at single moments** while you build: `python3 make.py still 1,4.5,9` renders those seconds in a few
   seconds and puts them side by side in `stills.png`. Read the build's warnings: it prints overlapping
   captions and captions too fast to read. Fix the timing until it prints none.

7. **Make the whole draft**: `python3 make.py draft` (half size, a few minutes) gives `draft.mp4` with
   music and sound. Check it with `python3 filmtools.py check draft.mp4` and
   `python3 filmtools.py sheet sheet.png draft.mp4 12`, look at the sheet, then hand the draft over.

8. **Voice, if wanted**: write the lines with `say()`, then `python3 make.py voice` speaks them and checks every
   line with speech recognition; the timing in `tour.py` follows the real lengths. Say plainly that the voice
   is made by a computer when the film is shared.

9. **The film**: `python3 make.py film` renders 1080p60 with motion blur on camera flights, three Blenders
   side by side, and writes `<Name>.mp4` with chapters plus `<Name>.srt`. It goes on where it stopped if
   it is stopped. For long tours, start it so that it survives the session:
   `python3 filmtools.py detach film.log python3 make.py film`.

## What makes a tour good

Read `references/craft.md` before writing the timing; it has the numbers that made the original tours feel
calm. The short version:

- One thing at a time. The camera goes to it, the cursor does it, the result shows at once, the caption says
  what the viewer gets. Then a breath.
- Camera flights take 1.0 to 1.7 s; the cursor moves in 0.7 to 1.5 s and rests 0.2 to 0.3 s before it clicks;
  typing is 0.07 to 0.085 s a letter.
- A caption stays 3.7 to 5.9 s and never asks for more than about 16 letters a second. Never two at once.
- Close views show 1000 to 1350 stage pixels across; `look(t0, t1, window, .77)` shows a whole window. Too
  close cuts words in half.
- Things that appear for a moment (notifications, dialogs) leave before the next scene starts.
- The sound is part of the picture: every click, letter and swoosh is placed by the events the tour records;
  the music fits its sections to the film's length. The mix lands at -14 LUFS, as video sites play.

## Files in the kit

| file | what it does |
|---|---|
| `tour.py` | the tour: the app's interface and everything that happens. Replace the demo. |
| `parts.py` | windows, buttons, rows, fields, cursor, camera, captions, opening and ending |
| `kit.py` | the drawing and animation underneath: plates, text, discs, keys in seconds |
| `output.py` | stills, frames, motion-blur pass, saving a .blend |
| `sound.py` | music, interface sounds and voice, mixed and mastered (settings at its top) |
| `chapters.py` | chapter marks and subtitles from the captions or spoken lines |
| `make.py` | the commands above |
| `filmtools.py`, `synth.py`, `voice.py` | finding Blender, rendering side by side, joining, checking; sound from numbers; the voice |

`python3 make.py save` writes `tour.blend`, so the person can open the scene in Blender and change it by hand.

## References

- `references/parts.md`: every part and helper, with its arguments.
- `references/craft.md`: planning, rhythm, captions, camera, sound, and the checks before delivering.
- `references/blender-notes.md`: Blender 5 behaviour that cost time before (read it when something renders
  black, keys don't move, or the sequencer crashes).
- `references/voice.md`: the three ways to get a voice, how to set each up, and how lines are checked.

# Craft: what makes a tour feel calm and clear

These numbers come from tours that worked. They are starting points, not laws; when a moment needs longer,
give it longer.

## The plan

Write it as a table before any code. One row per moment:

| s | the viewer sees | what happens | caption (title / one line) |
|---|---|---|---|
| 0 | the app at an angle beside its name | opening | Meet Tidy / A to-do list in twenty seconds |
| 3 | the New button, close | click; a dialog opens; a task is typed | New / Say it in your own words |
| … | | | |

- Show the main job once, start to finish, before any detail. People remember one story, not a feature list.
- The caption's title is the thing (one to three words, the app's real label where there is one); its line says
  what it does for the viewer, in their words. "Hide what is done / One switch makes it short again", not
  "Toggle: hideCompleted".
- Facts only from the app itself: its labels, its README, its real behaviour. Every number in a caption needs a
  source.
- Two to three minutes for a whole app; 20 to 40 s for a clip on social media. If a section needs a minute of
  explanation, it is its own tour.

## Rhythm

| what | how long |
|---|---|
| opening (name and app at an angle) | about 3 s |
| a camera flight to the next part | 1.0 to 1.7 s |
| the cursor moving to something | 0.7 to 1.5 s |
| resting on it before the click | 0.2 to 0.3 s |
| the result of a click | visible at once (within 0.1 s) |
| typing | 0.07 to 0.085 s a letter |
| a caption on screen | 3.7 to 5.9 s, at most about 16 letters a second |
| between two captions | at least 0.1 s, never overlapping |
| a notification or dialog | gone before the next scene starts |
| ending (the app steps back, last words) | 3 to 4 s |

The build prints a warning for overlapping captions and captions too fast to read; fix them until it prints
none.

## Camera

- `look(t0, t1, window, .77)` shows a whole window; close views show 1000 to 1350 stage pixels across
  (`least=` sets the smallest width). Closer than about 900 cuts words in half and looks like a mistake.
- Fly while nothing else happens, then let the cursor act while the camera rests. Both moving at once is hard
  to follow.
- A slight tilt (`rx`, `ry` of a few degrees) at the opening and ending gives depth; during the work, look
  straight on, so text stays sharp and readable.
- The camera drifts very slightly all the time (built in), so even rests feel alive.

## The interface

- Rebuild only what the tour shows. A few real labels and the right colours read as "that app" more than
  pixel-perfect copies do.
- Use the app's real colours (`theme(accent=…)`, light or dark). Fonts are taken from the system when
  present; Blender's own Inter is the fallback, so a film always has letters.
- Never put private data on screen: invent tasks, names and numbers that look real (Maya, Lisbon, the bike
  shop), and never show the person's real mail, files or chats.
- No third-party logos. Draw the app's own logo from shapes, or use `picture()` with a file the person gives.

## Sound

- Every click, key and letter is placed by the events that `cursor`, `Field`, `Button` and the others record,
  so it lands on the frame where it is seen.
- The music in `sound.py` is calculated: its sections stretch to fit the film's length, with a soft opening,
  the main part, and an ending chord. Tempo, instruments and level are settings at the top of the file.
- With a voice, the music steps down about 9 dB under every line and comes back in the gaps.
- Mastered to -14 LUFS with peaks under -1 dB. `filmtools.py check` measures both, and finds black, frozen and
  silent stretches.

## Before handing it over

1. `python3 make.py still …` at every caption change: no cut-off words, nothing covering the caption.
2. `python3 make.py draft`, then `python3 filmtools.py check draft.mp4` and a contact sheet of it
   (`python3 filmtools.py sheet sheet.png draft.mp4 12`); look at the sheet.
3. Give the person the draft's path and ask them to watch it: you saw stills and numbers, not motion.
4. After their notes, `python3 make.py film`, check it again, and hand over the film and its `.srt`.

## When the person asks for a post to go with it

Keep it short and in their voice: what the app is, one line on how the video was made (Blender and Claude Code
from a script), and say openly if the voice is computer-made. On X stay under 280 characters.

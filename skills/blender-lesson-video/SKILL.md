---
name: blender-lesson-video
description: Makes teaching videos, from one explainer to a whole course. The narration comes first, then clean 2D diagrams, code panels, charts and tables move in time with each spoken line. There are labelled 3D clips rendered in Blender, a friendly robot teacher whose mouth follows the voice, burned-in captions plus .srt files, a pronunciation check by listening, and an index page for the series. Use it whenever someone wants a lesson, tutorial, course, explainer, "teach me X" video, lecture or educational series, or wants a codebase, paper, algorithm or concept explained as a video, even if they never mention Blender.
---

# Lesson videos

A lesson film is a teacher talking you through pictures. It is built the way a good teacher prepares:
first the words, then pictures that appear exactly when the words need them.

- Every scene is a few spoken lines and a drawing function that knows when each line starts.
- The voice is made first and measured, so the timing is always right.
- Diagrams are drawn with skia, crisp and fast, at 1920 x 1080 and 30 pictures a second.
- 3D clips are rendered once in Blender, and the lesson places labels on points the clip marked.
- A small robot is the teacher. It waves, points and thinks, and its mouth moves with the voice.

The kit in `assets/kit` holds the engine and a one-minute demo, "Walking downhill" (how a machine learns by
gradient descent). It has an opening, a diagram drawn with the voice, a labelled 3D clip, a question to check
yourself, and the one thing to remember. Copy it, then write your own lessons beside it.

Needs Blender 5 (for clips and the robot), ffmpeg, and a Python with skia-python, numpy and a voice. Setting
these up is described in `references/engine.md` and `references/voice.md`. `python3 filmtools.py where`
shows what was found.

## Teach, don't present

When the person asks to be taught, become the teacher they asked for:

- Assume nothing. Define every word the first time it appears, with a picture. Go from what they know to
  what they don't, one step at a time.
- One idea per scene, three or four short spoken lines each. A minute of film carries about two ideas.
- Show the real thing. Use real code from their project, the real numbers from their results, the real
  shape of their data. When they ask for depth ("really detailed technical things"), go there, but build it up from
  the ground.
- Every number on screen comes from a file you can name: a results file, a log, the code. Keep them in
  `facts.json` (see `references/teaching.md`) and read them from there, so a number is never typed by hand.
- Check understanding: a question, a pause to think, then the answer (`L.ask`).
- End each lesson with the one thing to remember, and say what comes next.

## How to make one

1. **Learn the subject properly.** Read the code, paper or notes. Run things if you can. Write down the
   facts with their sources.
2. **Plan the series.** List the lessons, each one idea, in an order where each builds on the last. Five to
   twelve minutes of film per lesson at most; any number of lessons. Show the list to the person.
3. **Start the folder**: `python3 <this skill>/scripts/start.py "~/Lessons/<subject>"`. Run everything
   below inside it.
4. **Write the narration** of one lesson in its file (`L02.py`, copying `L01.py`): the scenes, their spoken
   lines, and what each scene draws. Say things as a person would; write `{shown|spoken}` or
   `L.say_as('GPU', 'G P U')` where a word is said differently from how it is written.
5. **Make the 3D clips** the lessons need in `clips.py`, then `python3 make.py clips`. The robot is one of the clips.
6. **Speak it**: `python3 make.py voice L02.py`. Every line is spoken and then checked by speech recognition.
   Fix the lines it flags (a misheard word is usually a pronunciation to set), and speak again.
7. **Look**: `python3 make.py sheet L02.py` draws the moment before each new line in `sheet.png`. Look at it
   and fix the layouts. `python3 make.py still L02.py SCENE 3.5` draws one moment.
8. **The film**: `python3 make.py film L02.py` gives `out/L02.mp4` and `out/L02.srt`. A one-minute lesson takes
   about 15 seconds on an M-series Mac. `python3 make.py film` makes every lesson.
9. **The index**: `python3 make.py index` writes `out/index.html`, a page with every lesson, its picture,
   its length and the film with captions.

Hand over the first finished lesson before making the rest, so the person can say what to change. Be honest
about what was checked: you can see the sheets and frames and measure the sound and timing; you can't watch
the motion or hear the voice. The listening check is the only ear, so mention the lines it flagged.

If the series lives in a repository, give each project its own README that lists the lessons with their
lengths and links (the index's data is in `out/*.json`).

## The engine in one screen

```python
from lesson import *

L = Lesson('L02', 'Finding things fast', GREEN, number=2, part='Search')
L.say_as('HNSW', 'H N S W')

L.open(None, "Today: how a search finds one page among millions.", "Without reading them all.",
       learn=['What an index is', 'Why it is fast'])

@L.scene("A book has an index at the back.", "It says where each word is.")
def index(g, t, b):                       # g: the pen; t: seconds into the scene; b: when each line starts
    g.title('An index', 'Where each word is')
    g.page(160, 300, 360, 480, ramp(t, b[0]))
    g.table(700, 320, ['word', 'pages'], [['apple', '4, 19'], ['bread', '7']], [300, 300], first=1)

L.ask('Why is an index fast?', ['You jump to the word.'], ['Because you jump straight to the word.'])
L.close('Look it up instead of reading everything.', "Look it up, instead of reading everything.")
films = [L]
```

`references/engine.md` lists every drawing call (text, wrap, box, arrow, poly, card, chip, label,
bullets, flow, bars, axes, table, state, code, eq, clip, play, robot) and the ready-made scenes.

## References

- `references/teaching.md`: planning a course, writing narration, pacing, pictures that teach, facts, and checking.
- `references/engine.md`: the drawing calls, timing, captions, fonts, formulas, and the Python setup.
- `references/clips.md`: making 3D clips, labelled points, the robot, and quick 2D-only alternatives.
- `references/voice.md`: the voices, how to set them up and how lines are checked.
- `references/blender-notes.md`: Blender 5 behaviour that cost time before.

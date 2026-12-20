# Teaching

## Contents

1. Planning a course
2. Writing the narration
3. Pacing
4. Pictures that teach
5. Facts
6. Checking before handing over

## 1. Planning a course

- Start from the learner. Ask (or infer from the request) what they already know and what they want to be
  able to do afterwards. "Do not assume that I know anything" means: define every term, every symbol.
- One idea per lesson, one step of that idea per scene. A lesson of 5 to 12 minutes carries 4 to 10 ideas.
- Order the lessons so that each one uses only what came before. A first lesson that maps the whole subject
  (the parts, and which lesson explains each) helps learners keep their bearings.
- Real material beats invented examples: the person's own code, data, results. For a codebase, follow one
  real request or one real piece of data through it, lesson by lesson.
- Write the list (number, title, the one idea, what it builds on) and show it before making films.

## 2. Writing the narration

- Talk like a teacher at a whiteboard: "Here is a list of numbers. Watch what happens when…". Short sentences;
  one thought each; no more than about 20 words.
- Introduce a word, then use it the same way every time. Never two names for one thing.
- Say why before how: what problem this solves, then how it works.
- Concrete first, general after: one worked example, then the rule.
- Numbers: say them simply ("about three times faster"), and show the exact figure on screen.
- Write it so it sounds right: `{p99|P ninety-nine}`, or `L.say_as('p99', 'P ninety-nine')` once for the whole
  lesson. Acronyms that are spelled out need spaces (`G P U`); acronyms that are words don't (`NASA`).
- Each lesson ends with what to remember (`L.close`) and, in a series, what comes next.

## 3. Pacing

| what | how long |
|---|---|
| a spoken line | 2 to 5 seconds (about 15 letters a second) |
| a scene | 3 or 4 lines, 10 to 20 seconds |
| pause between lines | 0.38 s (the default `gap`) |
| before the first line of a scene | 0.5 s (`lead`), so the picture arrives first |
| after the last line | 0.9 s (`tail`), so the eye can catch up |
| think-before-the-answer pause | 3.5 s (in `L.ask`) |
| a caption | at most 74 letters, cut at commas and full stops |

A number in a scene's lines is a silent pause in seconds: `@L.scene("Look at this.", 1.5, "See it?")`.

## 4. Pictures that teach

- Every line changes something on screen: something appears, moves, lights up or is crossed out, exactly
  when the line starts (`g.on(i)`, `ramp(t, b[i])`). A still picture while the voice goes on loses people.
- Build up, don't swap: keep what was shown and add to it, so the learner sees how the parts connect.
- Point at what is being talked about: highlight a row (`hl=`), a line of code (`code(hl=[3])`), a label on a
  3D clip.
- Use colour for meaning and keep it: the same thing has the same colour in every lesson.
- Diagrams in 2D for structure and steps; 3D clips where space matters (a landscape, a neural network's
  layers, data moving between machines). A 3D clip without labels teaches little.
- Code: show only the lines that matter, cut from the real file with `source(path, start, n)`, large enough to
  read (the panel picks the size), with the current line bright.
- The robot is a guide, not decoration: it waves hello, points while explaining, thinks during questions,
  waves goodbye. Keep it out of the way of the content.

## 5. Facts

Every figure must be traceable. Put measured numbers in `facts.json` with where they came from, and read them in
the lesson instead of typing them:

```json
{"speedup": {"value": 3.2, "from": "results/bench.csv, median of 5 runs"}}
```

```python
import json
FACT = {k: v['value'] for k, v in json.load(open('facts.json')).items()}
g.text(140, 400, '%.1fx faster' % FACT['speedup'], 60, 'bold')
```

When the numbers come from a program, write a small script that computes them into `facts.json`, so they can be
made again after the results change. If a number has no source, leave it out.

## 6. Checking before handing over

1. `python3 make.py voice …` reports every line the listener heard differently; fix pronunciations, speak
   again, and tell the person which lines remain uncertain.
2. `python3 make.py sheet …` and look at every picture: nothing cut off, nothing covering the captions (the
   bottom 120 pixels), labels next to what they name.
3. `python3 make.py film …` prints its checks. Silences and still pictures are normal where they are pauses
   (the thinking pause in a question), and a mistake anywhere else.
4. Hand over the first lesson and ask the person to watch it; you can't watch motion or hear the voice.

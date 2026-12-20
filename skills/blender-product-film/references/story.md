# Story

## Contents

1. Shapes that work
2. The plan table
3. Words on screen
4. The spoken lines
5. Facts
6. The post that goes with it

## 1. Shapes that work

A product film is short, so it has one idea. Pick the shape that fits the product:

| shape | beats | good for |
|---|---|---|
| **Reveal** | dark, a hint of the shape, light finds it, it opens or turns on, the name | hardware, a launch, a new version |
| **A day with it** | the problem in a real place, the product solving it, a second place, the name | apps people use daily |
| **I made this** | the maker's reason (first person), the product working, how it was made, where to get it | personal projects, open source, a LinkedIn post |
| **One feature** | before, the feature in one move, after, the name | a release note, a teaser |

The demo film combines reveal and "I made this": dark reveal, the product at work on a desk, the same thing on
the phone, the making-of, the end card. That shape suits a personal launch post: it is a story with a
beginning (why it exists), a middle (it works, everywhere) and an end (how it was made, the name).

Keep the first two seconds strong: something moves or lights up at once. Many people watch without sound, so the
story must also work with the words on screen alone.

## 2. The plan table

Agree on it before building anything:

| shot | bars | the viewer sees | what moves | on screen | spoken |
|---|---|---|---|---|---|
| reveal | 3 | a closed laptop in the dark | light runs along it; it opens; the screen wakes | TIDY / A to-do list that listens | I kept forgetting the small things. So I made Tidy. |
| desk | 2 | the laptop on an evening desk | a task is typed; it finds its day | WRITE / Say it in your own words | Write it the way you'd say it, and it finds the day. |
| … | | | | | |

A bar is 2.5 s at 96 bpm; most shots are 2 bars, the first and last can be 3. Six shots of 2 bars are 30 s.

## 3. Words on screen

- **Title** (`title`): the name in capitals, spaced, and one line of what it is. Upper third of the picture.
- **Feature** (`feature`): a short gold word for the subject and one line that says what it does for the
  viewer. "Write / Say it in your own words", not "Natural language input".
- **Label** (`label`): one or two words that name what is seen (the passes of the making-of).
- **End** (`end`): the name, a line, up to three facts as big numbers with a small explanation, and where to
  get it (a short web address).
- On screen for 2.5 to 4.5 s, at most about 15 letters a second; never two at once. They fade in over 14
  frames and out again; the end card stays to the last frame.
- The 4:5 cut shows the middle of the picture, so its titles are larger and wrap into two lines.

## 4. The spoken lines

- First person when the maker speaks ("I kept forgetting…"); short sentences, as people talk.
- One line per shot at most, starting a moment after the shot (0.3 to 0.5 s), ending before the next.
  `make.py sound` warns when a line runs into the next one.
- The voice and the words on screen say related things, not the same thing twice.
- Write `{shown|spoken}` where a word is said differently from how it is written.
- When the film is shared, say that the voice is made by a computer.

## 5. Facts

Every fact in the film (on screen or spoken) needs a source the person can point to: the README, the
documentation, a measurement. Keep a short list in the film's folder (`facts.md`: fact, source file or link).
If a number can't be traced, leave it out. Don't invent customers, quotes, ratings or awards, and don't use
other companies' logos or products.

## 6. The post that goes with it

When asked for one, keep it short, in the person's voice:

- LinkedIn: two to four short lines: what it is and why it exists, one line on how the film was made
  ("rendered in Blender from a Python script, with Claude Code"), that the voice is AI-made, the link.
- X: under 280 characters, the same in one breath.
- No hashtag walls, no emoji lists, no claims the film doesn't support.

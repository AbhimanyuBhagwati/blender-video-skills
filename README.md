# Blender video skills for Claude Code

Three [Claude Code](https://claude.com/claude-code) skills for making real videos in Blender from Python scripts.
Claude learns the subject, writes the story, builds the scene, renders, writes the music, mixes the sound and checks
the result. You watch a complete draft within minutes, then get the full-quality film.

| | skill | makes | ask for it like this |
|---|---|---|---|
| ![app tour](docs/app-tour.gif) | **blender-app-tour** | A walkthrough of an app, website or terminal tool. Its interface is rebuilt in 3D, a camera flies to each feature and a cursor clicks and types, with captions, sound and chapters, in 1080p60. | *"Make a 30-second video showing how to use my app"* |
| ![product film](docs/product-film.gif) | **blender-product-film** | A launch film. Path-traced devices play the product's own screens, the camera moves on the beat, with a making-of, titles, music, effects and a voice. You get a 16:9 and a 4:5 cut, with subtitles. | *"Make a LinkedIn launch video for this project, like a product launch"* |
| ![lesson](docs/lesson.gif) | **blender-lesson-video** | Teaching films, from one explainer to a whole course. The narration comes first, then diagrams and code that move with every line, labelled 3D clips, a robot teacher, captions and an index page. | *"Teach me how this codebase works, as a video course"* |

The animations above are small previews of each skill's built-in demo. Every skill ships a demo that works out
of the box: an invented to-do app called "Tidy", and a lesson on how machines learn by walking downhill.

## Install

You need:

- Blender 5 or newer
- ffmpeg
- Python 3.9 or newer
- Claude Code

A GPU helps the product films (Apple Silicon, NVIDIA or AMD).

```sh
git clone https://github.com/AbhimanyuBhagwati/blender-video-skills.git
cd blender-video-skills
./install.sh            # links the skills into ~/.claude/skills
```

Start a new Claude Code session and ask for a video. Claude picks the right skill by itself; `/skills` lists them.

Optional extras, each set up only when you want it (the skills explain how and ask first):

- **A voice.** Kokoro (about 350 MB, Apache 2.0) speaks the lines on your computer. A voice you describe in words
  needs Qwen3-TTS (about 8.5 GB, Apache 2.0, Apple Silicon). Or record your own lines. Every line is checked by
  speech recognition (Whisper, MIT). Nothing is uploaded.
- **The lessons' drawing**: skia-python and numpy in a Python environment (`references/engine.md`).
- **Formulas** in lessons: LaTeX (TinyTeX) and poppler.

## How the skills work

Each skill holds instructions for Claude (`SKILL.md`), reference pages it reads when needed, and a **kit**: tested
scripts plus a demo film. A new video starts as a copy of the kit. Claude replaces the demo with your story and
uses the same commands in every kit:

```sh
python3 make.py still …     # single pictures, rendered in seconds, to get things right
python3 make.py sheet       # a contact sheet of the whole film
python3 make.py draft       # the complete film, quickly, with sound
python3 make.py film        # full quality; it goes on where it stopped, and can run detached for hours
```

The skills follow a few rules:

- **A whole film first.** A complete draft comes before any long render. You never get a pile of shots
  called a video.
- **Facts only from sources.** Every number on screen comes from your README, code or results.
- **Honest checks.** Each film is measured: length, loudness (-14 LUFS, or -16 for speech alone), black,
  frozen and silent stretches. Claude also looks at contact sheets. It can't watch motion or hear sound, so
  it says so and asks you to watch.
- **Everything is made in code.** The interfaces are self-drawn, the materials procedural and the music
  computed, so there are no stock assets to license. The code is MIT; Blender's own Inter font is used at run time.
- **Open about AI voices.** When a film uses a computer voice, the skills suggest saying so when it is shared.

## Layout

```
skills/blender-app-tour/       SKILL.md, references/, scripts/start.py, assets/kit/ (tour.py, parts.py, kit.py, …)
skills/blender-product-film/   SKILL.md, references/, scripts/start.py, assets/kit/ (film.py, shots.py, props.py, studio.py, …)
skills/blender-lesson-video/   SKILL.md, references/, scripts/start.py, assets/kit/ (lesson.py, clips.py, L01.py, …)
common/                        files every kit shares: filmtools.py, synth.py, voice.py, and two reference pages
tools/sync                     copies the shared files into each skill, so each works when installed alone
tools/test                     starts each kit like a user would and makes its demo (--full for whole drafts)
```

Edit shared files in `common/` (and the drawing kit in `skills/blender-app-tour/assets/kit/`), then run
`tools/sync` and `tools/test`.

## Licence

MIT, see [LICENSE](LICENSE). Made with Claude Code.

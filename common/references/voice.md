# The voice

Three ways to give a film a voice, all on this computer: nothing is uploaded, no account is needed.

| way | sounds like | needs | speed on an M-series Mac |
|---|---|---|---|
| Kokoro (default) | clear, friendly narrators; 54 voices in 9 languages | about 350 MB | faster than real time |
| a designed voice (Qwen3-TTS) | a voice described in words ("a calm woman in her forties, light Irish accent"), then kept the same for every line | about 8.5 GB, Apple Silicon (MLX) | a line takes some seconds |
| the person's own recordings | themselves | a microphone | — |

All three end in the same place: one WAV file per line in the film's `voice/` folder and `voice/lines.json`,
which records for each line its file, its length in seconds, and what a listener (Whisper speech recognition)
understood. The film's scripts read the lengths from there, so the timing follows the real voice.

## Ask before downloading

The models are large. Before installing or downloading anything, tell the person what (name, size, licence)
and get a yes. Kokoro and Qwen3-TTS are Apache 2.0, Whisper is MIT; all can be used in commercial films.
`voice.py` refuses to download unless it is given `--download`.

## Setting up Kokoro

```sh
uv venv --python 3.12 ~/.local/share/blender-video/kokoro          # or python3 -m venv
uv pip install --python ~/.local/share/blender-video/kokoro/bin/python kokoro-onnx soundfile faster-whisper
mkdir -p ~/.local/share/blender-video/kokoro-model && cd ~/.local/share/blender-video/kokoro-model
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
```

`voice.py` finds these places by itself. Environments made elsewhere go into
`~/.config/blender-video/settings.json`:

```json
{"kokoro_python": "~/envs/tts/bin/python", "kokoro_dir": "~/models/kokoro", "qwen_python": "~/envs/audio/bin/python"}
```

`python3 filmtools.py where` shows what was found.

## Setting up a designed voice (Apple Silicon)

```sh
uv venv --python 3.12 ~/.local/share/blender-video/qwen
uv pip install --python ~/.local/share/blender-video/qwen/bin/python mlx-audio soundfile transformers
python3 voice.py design "A warm, friendly man in his thirties. He speaks calmly, like he is telling a friend." voices --download
```

`design` writes four takes (`voices/voice1.wav` …) of the same sentence; listen to them, or let the person
choose. The chosen file then speaks every line: `python3 voice.py say lines.json voice --voice voices/voice2.wav`.
Each line is spoken three times and the take with the fewest misheard words is kept, so one odd take doesn't
spoil the film.

## The person's own voice

Record each line as its own file, named in their order (`01.m4a`, `02.m4a`, …), with the phone or QuickTime in a
quiet room, then `python3 voice.py own lines.json voice recordings/`. Silence before and after is cut, and the
level is evened out by the mix.

## Lines that are said differently from how they are written

Write `{S3|S three}`, `{Qdrant|quadrant}`, `{v2.1|version two point one}`: the captions show the first part,
the voice says the second. A number at the start of a line (`2 Then…`) is not needed; leave pauses to the
punctuation.

## Checking

`python3 voice.py hear voice` lists every line where the listener understood other words than the script, like
`"quadrant" → "quad rant"`. A word that is misheard in several lines is a pronunciation to fix with `{…|…}`.
Digits and spelled-out numbers count as the same. Listening yourself is not possible, so this check is
the only one; tell the person which lines it flagged.

## The mix

Voice at -16 LUFS, music under it (about 9 dB lower while someone speaks, coming back up in the gaps), effects a
little lower again, the whole at -14 LUFS with peaks under -1 dB. That is what YouTube, LinkedIn and Instagram
play at, so the film is neither quieter nor louder than the ones around it.

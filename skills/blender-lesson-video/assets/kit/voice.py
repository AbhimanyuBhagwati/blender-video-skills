#!/usr/bin/env python3
"""The voice of a film, made on this computer: no account, and nothing is sent anywhere.

    python3 voice.py say LINES.json FOLDER [--voice af_heart] [--speed 1.0]     every line, with Kokoro
    python3 voice.py say LINES.json FOLDER --voice voices/voice2.wav            every line, with a designed voice
    python3 voice.py design "A warm, friendly woman in her thirties …" voices [--text "Hello, …"] [--takes 4]
    python3 voice.py own LINES.json FOLDER RECORDINGS                           your own recordings: 01.m4a, 02.m4a, …
    python3 voice.py hear FOLDER                                                where a listener understood something else
    python3 voice.py voices                                                     Kokoro's voices

LINES.json is a list of lines. "{S3|S three} is cheap" is written "S3 is cheap" and spoken "S three is cheap".
FOLDER/lines.json then holds for every line: its file, its seconds, and what a listener (Whisper) understood.
Lines that were spoken before are kept. references/voice.md says how to set the voices up and how to choose one.
"""
import argparse
import contextlib
import difflib
import hashlib
import json
import os
import pathlib
import re
import subprocess as sp
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import filmtools as ft

HOME = pathlib.Path.home() / '.local/share/blender-video'
DESIGN = 'mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16'
CLONE = 'mlx-community/Qwen3-TTS-12Hz-1.7B-Base-bf16'
LISTEN = 'mlx-community/whisper-large-v3-turbo'
LANGUAGE = dict(a='en-us', b='en-gb', e='es', f='fr-fr', h='hi', i='it', p='pt-br')       # first letter of a Kokoro voice
HELLO = "Hey, good to have you here. I want to show you something I've been working on. It started small, and then it got interesting."


def shown(line):
    return re.sub(r'\{([^|{}]*)\|[^{}]*\}', r'\1', line)


def spoken(line):
    return re.sub(r'\{[^|{}]*\|([^{}]*)\}', r'\1', line)


def switch(kind, download=False):
    """Goes on in the Python that has the voice software, and forbids it to download gigabytes unasked."""
    if not download:
        os.environ['HF_HUB_OFFLINE'] = '1'
    if os.environ.get('VOICE_KIND') == kind:
        return
    python = ft.settings().get(kind + '_python') or str(HOME / kind / 'bin/python')
    if not os.path.exists(python):
        sys.exit('The %s voice is not set up on this computer. references/voice.md has the commands.' % kind)
    os.environ.update(VOICE_KIND=kind, CT2_VERBOSE='-1')
    os.execv(python, [python, *sys.argv])


def calmly(load, *args):
    """Loads a model without its chatter."""
    with open(os.devnull, 'w') as nothing, contextlib.redirect_stdout(nothing), contextlib.redirect_stderr(nothing):
        return load(*args)


# ── sound ────────────────────────────────────────────────────────────────────
def tidy(x, rate, floor=-45., air=.06):
    """Cuts the silence before and after the words."""
    import numpy as np
    x, hop = np.asarray(x, dtype='float32').reshape(-1), int(rate * .01)
    level = np.sqrt((x[:len(x) // hop * hop].reshape(-1, hop) ** 2).mean(axis=1) + 1e-12)
    loud = np.where(20 * np.log10(level / level.max()) > floor)[0]
    a, b = max(0, loud[0] * hop - int(air * rate)), min(len(x), (loud[-1] + 1) * hop + int(air * rate))
    x, n = x[a:b].copy(), int(.01 * rate)
    x[:n] *= np.linspace(0, 1, n)
    x[-n:] *= np.linspace(1, 0, n)
    return x


def write(path, x, rate):
    """48 kHz, 16 bit, mono. Returns the seconds."""
    import numpy as np
    peak = float(np.abs(x).max())
    sp.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(rate), '-ac', '1', '-i', '-', '-ar', '48000', '-c:a', 'pcm_s16le', str(path)],
           input=(x / max(peak / .9, 1)).astype('<f4').tobytes(), check=True)
    return round(len(x) / rate, 3)


def samples(path, rate=16000):
    import numpy as np
    return np.frombuffer(sp.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'f32le', '-ac', '1', '-ar', str(rate), '-'],
                                capture_output=True, check=True).stdout, '<f4')


class Ear:
    """Whisper, to write down what a take really says. Without it the lines are made, but not checked."""

    def __init__(self):
        self.hear = None
        try:
            from mlx_audio.stt.utils import load_model
            model = calmly(load_model, LISTEN)
            if getattr(model, '_processor', None) is None:              # the converted model comes without its word list
                from transformers import WhisperProcessor
                model._processor = WhisperProcessor.from_pretrained('openai/whisper-large-v3-turbo')
            self.hear = lambda p: model.generate(str(p), language='en').text.strip()
            return
        except Exception:
            pass
        try:
            from faster_whisper import WhisperModel
            for name in ('large-v3-turbo', 'medium', 'small.en', 'small', 'base.en', 'base'):
                try:
                    model = WhisperModel(name, device='cpu', compute_type='int8', local_files_only=bool(os.environ.get('HF_HUB_OFFLINE')))
                except Exception:
                    continue
                self.hear = lambda p: ' '.join(s.text.strip() for s in model.transcribe(samples(p), beam_size=3)[0])
                return
        except ImportError:
            pass
        print('  no listener (Whisper) on this computer: the lines are not checked')

    def __call__(self, path, line):
        """(what was understood, share of wrong words)"""
        if not self.hear:
            return None, None
        heard = self.hear(path)
        return heard, round(wrong(heard, spoken(line)), 3)


NUMBERS = {w: str(n) for n, w in enumerate('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
                                            'seventeen eighteen nineteen'.split())}
NUMBERS.update({w: str(n * 10) for n, w in enumerate('twenty thirty forty fifty sixty seventy eighty ninety'.split(), 2)})


def words(text):
    """The words to compare; "S three" and "S3" are the same, and so are "forty two" and "42"."""
    t = ' '.join(NUMBERS.get(w, w) for w in re.findall(r"[a-z0-9']+", re.sub(r'(?<=\d),(?=\d{3})', '', text.lower()).replace('-', ' ')))
    t = re.sub(r'\b([2-9])0 ([1-9])\b', r'\1\2', t)
    return re.sub(r'\b([a-z]) (\d)', r'\1\2', t).split()


def wrong(heard, meant):
    """Word error rate: how many words would have to be changed."""
    a, b = words(heard), words(meant)
    d = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        last, d[0] = d[0], i
        for j in range(1, len(b) + 1):
            last, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, last + (a[i - 1] != b[j - 1]))
    return d[-1] / max(1, len(b))


# ── commands ─────────────────────────────────────────────────────────────────
def load(folder):
    try:
        return json.loads((pathlib.Path(folder) / 'lines.json').read_text())
    except FileNotFoundError:
        return {}


def keep(folder, book):
    (pathlib.Path(folder) / 'lines.json').write_text(json.dumps(book, indent=1, ensure_ascii=False))


def kokoro():
    from kokoro_onnx import Kokoro
    d = pathlib.Path(ft.settings().get('kokoro_dir') or HOME / 'kokoro-model')
    if not (d / 'kokoro-v1.0.onnx').exists():
        sys.exit('The Kokoro model is not in %s. references/voice.md says where to get it.' % d)
    return Kokoro(str(d / 'kokoro-v1.0.onnx'), str(d / 'voices-v1.0.bin'))


def one(model, results):
    import numpy as np
    parts = list(results)
    return np.concatenate([np.array(r.audio, dtype='float32').reshape(-1) for r in parts]), parts[0].sample_rate


def say(a):
    designed = a.voice.endswith('.wav')
    switch('qwen' if designed else 'kokoro', a.download)
    folder = pathlib.Path(a.folder)
    folder.mkdir(parents=True, exist_ok=True)
    lines, book = json.load(open(a.lines)), load(folder)
    mark = lambda ln: hashlib.sha1(('%s|%s|%s' % (os.path.abspath(a.voice) if designed else a.voice, a.speed, spoken(ln))).encode()).hexdigest()[:14] + '.wav'
    todo = [ln for ln in dict.fromkeys(lines) if not (folder / mark(ln)).exists() or book.get(ln, {}).get('file') != mark(ln)]
    print('%d of %d lines to speak' % (len(todo), len(set(lines))), flush=True)
    if todo:
        ear = Ear()
        if designed:
            import mlx.core as mx
            from mlx_audio.tts.utils import load_model
            model, sample = calmly(load_model, CLONE), pathlib.Path(a.voice).with_suffix('.txt').read_text()
        else:
            model = kokoro()
        for k, ln in enumerate(todo, 1):
            best = None
            for take in range(a.takes if designed else 1):
                if designed:
                    mx.random.seed(100 * k + take)
                    x, rate = one(model, model.generate(text=spoken(ln), ref_audio=a.voice, ref_text=sample, lang_code='english'))
                else:
                    x, rate = model.create(spoken(ln), voice=a.voice, speed=a.speed, lang=LANGUAGE.get(a.voice[0], 'en-us'))
                part = folder / 'take.wav'
                seconds = write(part, tidy(x, rate), rate)
                heard, bad = ear(part, ln)
                if best is None or (bad or 0) < (best['errors'] or 0):
                    os.replace(part, folder / mark(ln))
                    best = dict(file=mark(ln), seconds=seconds, heard=heard, errors=bad)
                if not bad:
                    break
            (folder / 'take.wav').unlink(missing_ok=True)
            book[ln] = best
            keep(folder, book)
            print('  %5.2f s  %s' % (best['seconds'], shown(ln)[:90]), flush=True)
    hear(folder, lines)
    print('%.1f seconds of speech in %s' % (sum(book[ln]['seconds'] for ln in lines), folder))


def design(a):
    switch('qwen', a.download)
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model
    folder = pathlib.Path(a.folder)
    folder.mkdir(parents=True, exist_ok=True)
    model, ear = calmly(load_model, DESIGN), Ear()
    for take in range(1, a.takes + 1):
        mx.random.seed(take)
        x, rate = one(model, model.generate_voice_design(text=a.text, instruct=a.voice, language='english'))
        path = folder / ('voice%d.wav' % take)
        seconds = write(path, tidy(x, rate), rate)
        path.with_suffix('.txt').write_text(a.text)
        print('%s  %.1f s  heard: %s' % (path, seconds, ear(path, a.text)[0]), flush=True)


def own(a):
    switch('kokoro', a.download)
    import numpy as np
    folder, lines, book = pathlib.Path(a.folder), json.load(open(a.lines)), {}
    folder.mkdir(parents=True, exist_ok=True)
    takes = sorted(p for p in pathlib.Path(a.recordings).iterdir() if p.suffix.lower() in ('.wav', '.m4a', '.mp3', '.aiff', '.flac', '.caf'))
    if len(takes) != len(lines):
        sys.exit('%d recordings for %d lines. One file for each line, named in their order: 01.m4a, 02.m4a, …' % (len(takes), len(lines)))
    ear = Ear()
    for ln, p in zip(lines, takes):
        x = samples(p, 48000)
        out = folder / (p.stem + '.wav')
        seconds = write(out, tidy(x / max(np.abs(x).max(), 1e-6) * .9, 48000), 48000)
        heard, bad = ear(out, ln)
        book[ln] = dict(file=out.name, seconds=seconds, heard=heard, errors=bad)
    keep(folder, book)
    hear(folder, lines)


def hear(folder, lines=None):
    """Lists what was understood differently. Numbers written as digits are no mistake; a wrong word is."""
    book, odd = load(folder), 0
    for ln in lines or book:
        got = book[ln]
        if got['heard'] is not None and wrong(got['heard'], spoken(ln)) > 0:
            a, b = words(spoken(ln)), words(got['heard'])
            diff = ['"%s" → "%s"' % (' '.join(a[i:j]), ' '.join(b[k:m])) for op, i, j, k, m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if op != 'equal']
            odd += 1
            print('  listen: %s\n          in: %s' % (', '.join(diff), shown(ln)[:100]))
    print('  %d of %d lines were understood word for word' % (len(lines or book) - odd, len(lines or book)))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    c = p.add_subparsers(dest='do', required=True)
    for name, args in (('say', ('lines', 'folder')), ('design', ('voice', 'folder')), ('own', ('lines', 'folder', 'recordings')), ('hear', ('folder',)), ('voices', ())):
        q = c.add_parser(name)
        for x in args:
            q.add_argument(x)
        q.add_argument('--download', action='store_true', help='allow it to fetch missing models (up to 4 GB each)')
        if name == 'say':
            q.add_argument('--voice', default='af_heart')
            q.add_argument('--speed', type=float, default=1.)
        if name in ('say', 'design'):
            q.add_argument('--takes', type=int, default=3 if name == 'say' else 4)
        if name == 'design':
            q.add_argument('--text', default=HELLO)
    a = p.parse_args()
    if a.do == 'hear':
        hear(a.folder)
    elif a.do == 'voices':
        switch('kokoro')
        print(' '.join(kokoro().get_voices()))
    else:
        {'say': say, 'design': design, 'own': own}[a.do](a)

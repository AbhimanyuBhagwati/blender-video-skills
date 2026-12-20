#!/usr/bin/env python3
"""The work around Blender that every film needs: finding the programs, rendering side by side and resuming,
joining picture and sound, contact sheets, and checking the finished file.

Standard library only (Python 3.9 or newer), plus ffmpeg.

    python3 filmtools.py where                        what is installed, and where it was found
    python3 filmtools.py sheet OUT.png FILM.mp4 [N]   N pictures spread over a film, as one picture
    python3 filmtools.py sheet OUT.png A.png B.png …  the same for single pictures
    python3 filmtools.py check FILM.mp4               size, length, loudness; black, frozen and silent stretches
    python3 filmtools.py progress FOLDER TOTAL        frames done, speed, time left
    python3 filmtools.py detach LOG COMMAND …         a long job that goes on after this session ends

Paths that can't be guessed go into ~/.config/blender-video/settings.json, for example
    {"blender": "/path/to/Blender", "kokoro_python": "…/bin/python", "kokoro_dir": "…", "qwen_python": "…/bin/python"}
"""
import glob
import json
import math
import os
import pathlib
import re
import shutil
import signal
import subprocess as sp
import sys
import tempfile
import time

SETTINGS = pathlib.Path.home() / '.config/blender-video/settings.json'


def settings():
    try:
        return {k: os.path.expanduser(v) for k, v in json.loads(SETTINGS.read_text()).items()}
    except FileNotFoundError:
        return {}


# ── Blender ──────────────────────────────────────────────────────────────────
def version(path):
    """(5, 3, 1) for a Blender program, (0,) if it doesn't start."""
    try:
        out = sp.run([path, '--version'], capture_output=True, text=True, timeout=60).stdout
        return tuple(int(n) for n in re.search(r'Blender (\d+)\.(\d+)\.?(\d*)', out).groups('0') if n)
    except (OSError, AttributeError, sp.TimeoutExpired):
        return (0,)


def blenders():
    """Every Blender on this computer, newest first: [(version, path)]."""
    home = os.path.expanduser('~')
    found = []
    for place in ('/Applications', home + '/Applications'):
        found += glob.glob(place + '/Blender*.app/Contents/MacOS/Blender')
    found += glob.glob('/opt/blender*/blender') + glob.glob(home + '/blender*/blender')
    found += glob.glob('C:/Program Files/Blender Foundation/Blender */blender.exe')
    found = found or [shutil.which('blender')]
    return sorted(((version(p), p) for p in {os.path.realpath(p) for p in found if p}), reverse=True)


_blender = []


def blender():
    """The Blender to use: $BLENDER, the settings file, or the newest one installed."""
    if not _blender:
        fixed = os.environ.get('BLENDER') or settings().get('blender')
        best = (version(fixed), fixed) if fixed else (blenders() or [((0,), None)])[0]
        if best[0] < (5, 0):
            sys.exit('These films need Blender 5 or newer (found: %s). It is free: blender.org, or  brew install --cask blender'
                     % (best[1] or 'none'))
        _blender.append(best[1])
    return _blender[0]


def command(script, args=()):
    """The command that runs a script in Blender without a window and with a clean setup."""
    return [blender(), '-b', '--factory-startup', '--python-exit-code', '1', '-P', str(script), '--', *map(str, args)]


def farm(script, jobs, logs, env=None):
    """Runs one Blender per job (a list of arguments) side by side and waits for all of them. Stops them when this
    program is stopped, and shows the end of the log when one of them fails."""
    os.makedirs(logs, exist_ok=True)
    stem, running = pathlib.Path(script).stem, []
    signal.signal(signal.SIGTERM, lambda *_: sys.exit('stopped'))
    try:
        for i, job in enumerate(jobs):
            log = '%s/%s-%d.txt' % (logs, '-'.join([stem] + [re.sub(r'\W+', '', str(a))[:14] for a in job[:1]]), i)
            with open(log, 'w') as f:
                running.append((sp.Popen(command(script, job), stdin=sp.DEVNULL, stdout=f, stderr=sp.STDOUT,
                                         env={**os.environ, **(env or {})}), log))
        failed = [log for p, log in running if p.wait()]
    finally:
        for p, _ in running:
            if p.poll() is None:
                p.terminate()
    if failed:
        text = open(failed[0], errors='replace').read().splitlines()
        sys.exit('\n'.join(text[-25:]) + '\n\nBlender stopped with an error. Whole log: ' + failed[0])
    return [log for _, log in running]


def awake():
    """Keeps a Mac from falling asleep until this program ends."""
    if shutil.which('caffeinate'):
        sp.Popen(['caffeinate', '-i', '-w', str(os.getpid())], stdout=sp.DEVNULL, stderr=sp.DEVNULL)


# ── frames ───────────────────────────────────────────────────────────────────
def whole(path):
    """Is this PNG complete? A render that was stopped can leave half a picture behind."""
    try:
        with open(path, 'rb') as f:
            f.seek(-12, 2)
            return f.read()[4:8] == b'IEND'
    except OSError:
        return False


def number(path):
    n = re.search(r'(\d+)\.png$', str(path))
    return int(n[1]) if n else None


def missing(folder, wanted):
    """The frame numbers in `wanted` that aren't there yet. Broken ones are removed, so Blender makes them again."""
    have = set()
    for p in pathlib.Path(folder).glob('*.png'):
        if whole(p):
            have.add(number(p))
        else:
            p.unlink()
    return [n for n in wanted if n not in have]


def progress(folder, total):
    """(frames done, seconds per frame lately, seconds left) from the frames' own times."""
    times = sorted(p.stat().st_mtime for p in pathlib.Path(folder).glob('**/*.png'))
    lately = times[-40:]
    pace = (lately[-1] - lately[0]) / (len(lately) - 1) if len(lately) > 1 else 0
    return len(times), pace, max(0, int(total) - len(times)) * pace


def clock(seconds):
    s = int(round(seconds))
    return '%d h %02d min' % (s // 3600, s // 60 % 60) if s >= 3600 else '%d min %02d s' % (s // 60, s % 60)


# ── ffmpeg ───────────────────────────────────────────────────────────────────
def ffmpeg(*args, quiet=True):
    if not shutil.which('ffmpeg'):
        sys.exit('ffmpeg is needed to join the film:  brew install ffmpeg')
    r = sp.run(['ffmpeg', '-hide_banner', '-nostdin', '-y', *(['-v', 'error'] if quiet else []), *map(str, args)],
               stderr=sp.PIPE, text=True, errors='replace')
    if r.returncode:
        sys.exit('ffmpeg stopped:\n' + r.stderr[-1500:])
    return r.stderr


def probe(path):
    """The streams and the length of a film or sound file."""
    r = sp.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(path)], capture_output=True, text=True)
    if r.returncode:
        sys.exit('%s can\'t be read: %s' % (path, r.stderr.strip()))
    d = json.loads(r.stdout)
    d['seconds'] = float(d['format']['duration'])
    return d


# sRGB pictures → the colours a video player expects. Without this, films come out slightly washed out or too dark.
COLOUR = 'scale=%sout_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int,format=yuv420p'
TAGS = ('-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-colorspace', 'bt709', '-color_range', 'tv')


def join(pattern, fps, sound, out, start=1, chapters=None, crf=16, preset='slow', size=None):
    """Frames (like frames/f%05d.png) and a sound file → an H.264 film that plays everywhere."""
    part = str(out)[:-4] + '.part.mp4'
    extra = ['-i', chapters, '-map_metadata', '2' if sound else '1', '-map_chapters', '2' if sound else '1'] if chapters else []
    ffmpeg('-framerate', fps, '-start_number', start, '-i', pattern, *(['-i', sound] if sound else []), *extra[:2],
           '-map', '0:v', *(['-map', '1:a', '-c:a', 'aac', '-b:a', '192k', '-shortest'] if sound else []), *extra[2:],
           '-vf', COLOUR % ('%d:%d:' % size if size else ''), '-c:v', 'libx264', '-preset', preset, '-crf', crf,
           '-x264-params', 'aq-mode=3:deblock=-1,-1', '-profile:v', 'high', *TAGS, '-movflags', '+faststart', part)
    os.replace(part, out)
    return out


def loudness(path):
    """(LUFS over the whole file, highest true peak in dB)."""
    log = ffmpeg('-i', path, '-map', '0:a:0', '-af', 'ebur128=peak=true', '-f', 'null', '-', quiet=False)
    end = log[log.rfind('Summary:'):]
    return tuple(float(re.search(p, end)[1].replace('inf', '99')) for p in (r'I:\s+(-?[\d.]+|-inf)', r'Peak:\s+(-?[\d.]+|-inf)'))


def sheet(out, files, count=20, cols=None, width=480):
    """One picture of many, to look over a film at a glance. Prints which time or file is where."""
    files = [str(f) for f in files]
    with tempfile.TemporaryDirectory() as tmp:
        if len(files) == 1 and not files[0].endswith('.png'):
            film, length = files[0], probe(files[0])['seconds']
            times = [length * (i + .5) / count for i in range(count)]
            files = []
            for i, t in enumerate(times):
                files.append('%s/%04d.png' % (tmp, i))
                ffmpeg('-ss', '%.3f' % t, '-i', film, '-frames:v', 1, files[-1])
            names = ['%.1f s' % t for t in times]
        else:
            names = [pathlib.Path(f).stem for f in files]
        cols = cols or min(len(files), 4 if len(files) < 17 else 5)
        rows = math.ceil(len(files) / cols)
        listing = pathlib.Path(tmp) / 'list.txt'
        listing.write_text(''.join("file '%s'\n" % os.path.abspath(f).replace("'", "'\\''") for f in files))
        ffmpeg('-f', 'concat', '-safe', 0, '-i', listing, '-vf',
               'scale=%d:-2,tile=%dx%d:padding=6:color=0x202020' % (width, cols, rows), '-frames:v', 1, '-update', 1, out)
    for r in range(rows):
        print('  row %d:  %s' % (r + 1, '   '.join(names[r * cols:(r + 1) * cols])))
    return out


def check(film):
    """Everything about a film that can be measured. Returns the things that look wrong."""
    d = probe(film)
    v = next(s for s in d['streams'] if s['codec_type'] == 'video')
    a = next((s for s in d['streams'] if s['codec_type'] == 'audio'), None)
    num, den = map(int, v['avg_frame_rate'].split('/'))
    print('%s\n  %dx%d, %.4g fps, %s, %s %s, %.1f MB' % (film, v['width'], v['height'], num / den, clock(d['seconds']), v['codec_name'],
                                                         v['pix_fmt'], os.path.getsize(film) / 1e6))
    wrong = []
    if v['pix_fmt'] != 'yuv420p':
        wrong.append('pixel format %s: many players and websites only accept yuv420p' % v['pix_fmt'])
    if v.get('color_space') != 'bt709':
        wrong.append('no bt709 colour tags: colours can shift in some players')
    sound = ['-map', '0:a:0', '-af', 'ebur128=peak=true,silencedetect=n=-50dB:d=1.5'] if a else []
    log = ffmpeg('-i', film, '-map', '0:v:0', '-vf', 'blackdetect=d=0.3:pix_th=0.06,freezedetect=n=-62dB:d=2', *sound,
                 '-f', 'null', '-', quiet=False)
    if a:
        end = log[log.rfind('Summary:'):]
        lufs, peak = (float(re.search(p, end)[1].replace('inf', '99')) for p in (r'I:\s+(-?[\d.]+|-inf)', r'Peak:\s+(-?[\d.]+|-inf)'))
        print('  sound: %s %s Hz, %.1f LUFS, highest peak %.1f dB' % (a['codec_name'], a['sample_rate'], lufs, peak))
        if not -19 <= lufs <= -12:
            wrong.append('loudness %.1f LUFS: online players aim for about -14 (speech alone: -16)' % lufs)
        if peak > -.5:
            wrong.append('peaks at %.1f dB can crackle after upload; keep them under -1' % peak)
        if abs(float(a.get('duration', d['seconds'])) - float(v.get('duration', d['seconds']))) > .5:
            wrong.append('picture and sound have different lengths: %s s and %s s' % (v.get('duration'), a.get('duration')))
        for s, e in re.findall(r'silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+)', log):
            wrong.append('silent from %.1f to %.1f s' % (float(s), float(e)))
    else:
        wrong.append('no sound')
    for s, e in re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', log):
        if float(e) - float(s) < 1.2 and (float(s) < .1 or float(e) > d['seconds'] - .1):
            continue                                            # a short fade at the very beginning or end
        wrong.append('black from %.1f to %.1f s' % (float(s), float(e)))
    for s, e in re.findall(r'freeze_start: ([\d.]+)[\s\S]*?freeze_end: ([\d.]+)', log):
        wrong.append('picture stands still from %.1f to %.1f s' % (float(s), float(e)))
    print('\n'.join('  look at: ' + w for w in wrong) if wrong else '  nothing unusual')
    return wrong


# ── captions ─────────────────────────────────────────────────────────────────
def srt(cues, path):
    """Subtitles from [(from, to, words)]."""
    def stamp(t):
        ms = int(round(t * 1000))
        return '%02d:%02d:%02d,%03d' % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
    pathlib.Path(path).write_text(''.join('%d\n%s --> %s\n%s\n\n' % (i, stamp(a), stamp(b), w) for i, (a, b, w) in enumerate(cues, 1)))


# ── long jobs ────────────────────────────────────────────────────────────────
def detach(log, args):
    """Starts a command that keeps running when the terminal or the Claude session that started it closes."""
    with open(log, 'a') as f:
        p = sp.Popen(args, stdin=sp.DEVNULL, stdout=f, stderr=sp.STDOUT, start_new_session=True)
    print('started, process %d\n  how far:  tail -3 "%s"\n  to stop:  kill %d' % (p.pid, log, p.pid))
    return p.pid


def where():
    s = settings()
    for v, p in blenders():
        print('Blender %-8s %s%s' % ('.'.join(map(str, v)), p, '   <- used' if p == os.path.realpath(blender()) else ''))
    if not blenders():
        print('Blender          not found (brew install --cask blender)')
    for prog in ('ffmpeg', 'ffprobe'):
        print('%-16s %s' % (prog, shutil.which(prog) or 'not found (brew install ffmpeg)'))
    home = pathlib.Path.home() / '.local/share/blender-video'          # where the references suggest installing them
    for key, what, usual in (('kokoro_python', 'Kokoro voice', home / 'kokoro/bin/python'), ('kokoro_dir', 'Kokoro model', home / 'kokoro-model'),
                             ('qwen_python', 'designed voice', home / 'qwen/bin/python'),
                             ('lesson_python', 'lesson drawing', s.get('kokoro_python') or home / 'kokoro/bin/python')):
        path = s.get(key) or str(usual)
        print('%-16s %s' % (what, path if os.path.exists(path) else 'not set up (see references/%s)' % ('engine.md' if key == 'lesson_python' else 'voice.md')))


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[:1] == ['where']:
        where()
    elif a[:1] == ['sheet'] and len(a) > 2:
        n = int(a.pop()) if a[-1].isdigit() else 20
        print(sheet(a[1], a[2:], n))
    elif a[:1] == ['check'] and len(a) == 2:
        sys.exit(1 if check(a[1]) else 0)
    elif a[:1] == ['progress'] and len(a) == 3:
        done, pace, left = progress(a[1], a[2])
        print('%d of %s frames, %.1f s a frame lately, about %s left' % (done, a[2], pace, clock(left)))
    elif a[:1] == ['detach'] and len(a) > 2:
        detach(a[1], a[2:])
    else:
        sys.exit(__doc__)

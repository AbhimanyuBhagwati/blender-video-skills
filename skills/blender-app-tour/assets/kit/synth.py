"""Sound made from numbers: instruments, interface sounds, reverb, mixing and loudness.

Only numpy is needed, and Blender's own Python has it. Nothing is sampled, so there are no licences to think of.
A mono sound is an array of samples, a stereo sound has the shape (2, samples); 48000 samples are one second.
"""
import subprocess
import wave

import numpy as np

SR = 48000
rng = np.random.default_rng(7)


def hz(note):
    """60 or 'C4' → 261.6"""
    if isinstance(note, str):
        k = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}[note[0]] + note.count('#') - note[1:].count('b')
        note = k + 12 * (int(note.lstrip('ABCDEFG#b')) + 1)
    return 440. * 2 ** ((note - 69) / 12)


def T(seconds):
    return np.arange(int(round(seconds * SR))) / SR


def noise(seconds):
    return rng.standard_normal(int(round(seconds * SR)))


# ── shaping ──────────────────────────────────────────────────────────────────
def _filtered(x, response):
    n = x.shape[-1]
    m = 1 << int(np.ceil(np.log2(n * 1.25 + 512)))
    return np.fft.irfft(np.fft.rfft(x, m) * response(np.fft.rfftfreq(m, 1 / SR)), m)[..., :n]


def band(x, lo=None, hi=None, order=2):
    """Keeps what is between lo and hi Hz, with gentle slopes."""
    def response(f):
        r = np.ones_like(f)
        if hi:
            r /= np.sqrt(1 + (f / hi) ** (2 * order))
        if lo:
            r /= np.sqrt(1 + (lo / np.maximum(f, 1e-6)) ** (2 * order))
        return r
    return _filtered(x, response)


def bell_curve(x, centre, db, width=1.):
    """Raises or lowers the part of the sound around one frequency. width in octaves."""
    return _filtered(x, lambda f: 10 ** (db / 20 * np.exp(-(np.log2(np.maximum(f, 1) / centre) / width) ** 2)))


def shelf(x, above, db):
    """Raises or lowers everything above a frequency."""
    return _filtered(x, lambda f: 10 ** (db / 20 / (1 + (above / np.maximum(f, 1)) ** 2)))


def soft_ends(x, a=.002, b=.01):
    n, m = max(1, int(a * SR)), max(1, int(b * SR))
    x = x.copy()
    x[..., :n] *= np.linspace(0, 1, n)
    x[..., -m:] *= np.linspace(1, 0, m)
    return x


def pan(x, side):
    """Mono → stereo. side: -1 left, 1 right."""
    a = (side + 1) * np.pi / 4
    return np.stack([x * np.cos(a), x * np.sin(a)]) * 1.414


def silence(seconds):
    return np.zeros((2, int(round(seconds * SR))))


def add(bus, t, x, gain=1., side=0.):
    """Puts a mono or stereo sound on a stereo track at t seconds."""
    i = int(round(t * SR))
    if x.ndim == 1:
        x = pan(x, side)
    if i < 0:
        x, i = x[:, -i:], 0
    n = min(x.shape[1], bus.shape[1] - i)
    if n > 0:
        bus[:, i:i + n] += x[:, :n] * gain


def space(x, seconds=2.6, lo=180, hi=4200, seed=3, before=.012):
    """Reverb alone (mix it under the dry sound): a decaying cloud of noise, different left and right."""
    r, t = np.random.default_rng(seed), T(seconds)
    ir = band(r.standard_normal((2, t.size)) * np.exp(-t * 6.9 / seconds) * np.minimum(1, t / before), lo, hi)
    ir /= np.sqrt((ir ** 2).sum(axis=1, keepdims=True))
    m = 1 << int(np.ceil(np.log2(x.shape[1] + t.size)))
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:, :x.shape[1]]


def echo(x, delay, times=((1, .3), (2, .16), (3, .08)), lo=250, hi=3000):
    """Repeats that go from side to side."""
    n, out = int(delay * SR), np.zeros_like(x)
    for k, g in times:
        src = x[::-1] if k % 2 else x
        out[:, k * n:] += src[:, :-k * n] * g
    return band(out, lo, hi)


# ── instruments ──────────────────────────────────────────────────────────────
def warm_pad(note, seconds, channel=0, partials=9):
    """One channel of a soft, slowly moving chord note."""
    t, x = T(seconds), 0.
    for det, ph in ((-.07, .3), (.06, 1.7), (.0, 4.1)):
        f = hz(note if isinstance(note, str) else note + det * (1 if channel else -1)) * (2 ** (det * (1 if channel else -1) / 12) if isinstance(note, str) else 1)
        for k in range(1, partials):
            if f * k < 5000:
                x = x + np.sin(2 * np.pi * f * k * t + ph * k + channel) / k ** 1.75 * (1 + .12 * np.sin(2 * np.pi * (.11 + .03 * k) * t + k + 2 * channel))
    return x


def strings(note, seconds, bright=2600., voices=3, spread=.7):
    """A wide pad of detuned saws, stereo. bright: where its overtones fade, in Hz."""
    t, f0, out = T(seconds), hz(note), np.zeros((2, int(round(seconds * SR))))
    for v in range(voices):
        place = (v - (voices - 1) / 2) / max(1, (voices - 1) / 2)
        f = f0 * 2 ** (7 * place / 1200)
        phase = 2 * np.pi * f * np.cumsum(1 + .0008 * np.sin(2 * np.pi * (.13 + .05 * v) * t + v)) / SR
        mono = np.zeros(t.size)
        for n in range(1, int(9000 / f) + 1):
            amp = np.exp(-n * f / bright) / n
            if amp < 1e-4:
                break
            mono += amp * np.sin(n * phase + rng.uniform(0, 6.28))
        out += pan(mono, spread * place) / 1.414
    return out / voices


def keys(note, loud=.8, seconds=1.9):
    """A soft electric piano: a sine whose brightness fades faster than its loudness."""
    t, f = T(seconds), hz(note)
    x = np.sin(2 * np.pi * f * t + np.exp(-t * 9) * (.9 + .6 * loud) * np.sin(4 * np.pi * f * t)) * np.exp(-t * 2.6)
    x += .16 * np.sin(8 * np.pi * f * t) * np.exp(-t * 14)
    return soft_ends(x * loud, .004, .2)


def piano(note, loud=.8, seconds=4.):
    """A felted piano: slightly stretched partials, the high ones die first, a muted hammer."""
    t, f = T(seconds), hz(note)
    x = np.zeros(t.size)
    for n in range(1, 18):
        fn = f * n * np.sqrt(1 + .00035 * n * n)
        if fn > 12000:
            break
        amp = loud / n ** (1.85 - .65 * loud) * (.6 if n == 2 else 1)
        x += amp * np.exp(-(.9 + .35 * n * (f / 260) ** .5) * t) * np.sin(2 * np.pi * fn * t * (1 + .002 * np.sin(4.4 * t * n)))
    x += .6 * loud * np.exp(-3 * t) * np.sin(2 * np.pi * f * t)
    hammer = band(noise(seconds) * np.exp(-t / .012), None, 900 + 1200 * loud, 1)
    return soft_ends(x * np.minimum(1, t / .004) + .15 * loud * hammer, .001, .08)


def plucked(note, seconds=1.3, bright=.5, damping=.996):
    """A plucked string (nylon guitar, harp), computed one period at a time."""
    period = SR / hz(note)
    p = int(period)
    frac, n = period - p, int(seconds * SR)
    out = np.zeros(n + p + 2)
    out[:p + 2] = band(rng.uniform(-1, 1, p + 2), None, 1500 + 9000 * bright, 1)
    k = p + 2
    while k < out.size:
        m = min(p, out.size - k)
        prev = out[k - p - 1:k - p + m]
        out[k:k + m] = damping * ((1 - frac) * .5 * (prev[1:] + prev[:-1]) + frac * prev[:-1])
        k += m
    return soft_ends(out[p + 2:], .001, .05)


def bass(note, seconds, fall=1.5):
    t, f = T(seconds + .12), hz(note)
    x = np.sin(2 * np.pi * f * t) + .45 * np.sin(4 * np.pi * f * t + .4) + .18 * np.sin(6 * np.pi * f * t)
    return soft_ends(x * np.exp(-t * fall), .012, .1)


def bell(note, seconds=1.5, loud=1.):
    t, f = T(seconds), hz(note)
    return soft_ends(loud * sum(g * np.sin(2 * np.pi * f * k * t + p) * np.exp(-t * q)
                                for k, g, q, p in ((1, 1, 3.6, 0), (2, .34, 5.5, 1), (3, .12, 9, 2), (4.16, .07, 16, 0))), .003, .2)


def kick(loud=1., seconds=.3):
    t = T(seconds)
    return soft_ends(loud * np.sin(2 * np.pi * (46 * t + 2.17 * (1 - np.exp(-t / .035)))) * np.exp(-t * 14), .003, .05)


def snap(loud=1., seconds=.16):
    t = T(seconds)
    return soft_ends(loud * band(noise(seconds), 1300, 3600) * (np.exp(-t * 60) + .5 * np.exp(-np.maximum(t - .011, 0) * 50) * (t > .011)))


def shaker(loud=1., seconds=.07):
    t = T(seconds)
    return soft_ends(loud * band(noise(seconds), 6000, 11000) * np.minimum(1, t / .012) * np.exp(-t * 60))


def boom(loud=1., seconds=3.5):
    """The low bloom under a big moment."""
    t = T(seconds)
    return soft_ends(loud * np.sin(2 * np.pi * (38 * t + 4.5 * (1 - np.exp(-t / .15)))) * np.exp(-t / 1.1), .004, .3)


# ── sounds of things that move ───────────────────────────────────────────────
def riser(seconds=2.4, start=300, end=6000, curve=2.5):
    """Air that rises into the next moment; place it so that it ends there. Stereo."""
    x, n, steps = np.stack([noise(seconds), noise(seconds)]), int(round(seconds * SR)), 40
    out, block = np.zeros_like(x), n // steps + 1
    window = np.hanning(2 * block)
    for k in range(steps):
        a, b = max(0, k * block - block // 2), min(n, k * block - block // 2 + 2 * block)
        if b > a:
            f = start * (end / start) ** (k / (steps - 1))
            out[:, a:b] += band(x[:, a:b], f * .7, f * 1.6) * window[:b - a]
    return soft_ends(out * np.linspace(0, 1, n) ** curve, .01, .02)


def whoosh(seconds=.75):
    """Something passes from left to right. Its middle is at about 0.4 of its length. Stereo."""
    t, x = T(seconds), 0.
    for lo, hi, mid, wide, g in ((160, 420, .30, .13, 1.), (380, 900, .40, .13, .75), (850, 2000, .48, .11, .4), (1900, 4200, .52, .09, .16)):
        x = x + band(noise(seconds), lo, hi) * np.exp(-((t / seconds - mid) / wide) ** 2 / 2) * g
    a = (np.linspace(-.5, .5, t.size) + 1) * np.pi / 4
    return soft_ends(np.stack([x * np.cos(a), x * np.sin(a)]) * 1.414, .01, .05)


def _tap(lo, hi, body, decay, seconds=.07):
    t = T(seconds)
    return soft_ends(band(noise(seconds), lo, hi) * np.exp(-t * decay) + .5 * np.sin(2 * np.pi * body * t) * np.exp(-t * decay * .45), .0006, .02)


def _two(a, b, gap, share):
    x = np.zeros(int(gap * SR) + max(a.size, b.size) + 10)
    x[:a.size] += a
    x[int(gap * SR):int(gap * SR) + b.size] += b * share
    return x


def click():
    """A mouse button, down and up."""
    return _two(_tap(1700, 6500, 210, 420), _tap(2400, 8000, 320, 520), .072, .55)


def key_press():
    return _two(_tap(700 * rng.uniform(.9, 1.1), 3600, 130, 190), _tap(1500, 5000, 240, 330), .095, .35)


def letter():
    """One letter while typing; each one is a little different."""
    return _tap(1000 * rng.uniform(.8, 1.3), 4200 * rng.uniform(.8, 1.2), 170 * rng.uniform(.85, 1.2), 300)


def pop():
    t = T(.16)
    return soft_ends(np.sin(2 * np.pi * np.cumsum(320 + 330 * (1 - np.exp(-t / .03))) / SR) * np.exp(-t * 26), .003, .03)


# ── mixing ───────────────────────────────────────────────────────────────────
def follow(x, up=.01, down=.25):
    """How loud a sound is at each moment: quick to rise, slow to fall."""
    hop = 240
    mono = np.abs(x).max(axis=0) if x.ndim == 2 else np.abs(x)
    n = mono.size
    mono = np.append(mono, np.zeros(-n % hop)).reshape(-1, hop)
    level, out, a, b = 0., [], np.exp(-hop / (up * SR)), np.exp(-hop / (down * SR))
    for v in np.sqrt((mono ** 2).mean(axis=1)):
        level = v + (level - v) * (a if v > level else b)
        out.append(level)
    return np.interp(np.arange(n), np.arange(len(out)) * hop + hop / 2, out)


def under(voice, db=9., ahead=.15):
    """A gain curve that lowers the music while somebody speaks, starting just before each line."""
    k = int(ahead * SR)
    level = follow(np.concatenate([voice[:, k:], np.zeros((2, k))], axis=1), .06, .45)
    return 10 ** (-db * np.clip(20 * np.log10(level + 1e-9) + 50, 0, 12) / 12 / 20)


def squeeze(x, above=-22., ratio=3.):
    """Gentle compression: evens out loud and quiet words."""
    db = 20 * np.log10(follow(x, .005, .12) + 1e-9)
    return x * 10 ** (-np.maximum(0, db - above) * (1 - 1 / ratio) / 20)


def speech(x):
    """A voice made ready for a film: less rumble and box, a little more presence, evened out."""
    return squeeze(shelf(bell_curve(bell_curve(band(x, 80), 320, -2.5, .7), 3500, 2., .8), 9000, 2.))


def _response(b, a, f):
    z = np.exp(-2j * np.pi * f / SR)
    return np.abs((b[0] + b[1] * z + b[2] * z * z) / (1 + a[0] * z + a[1] * z * z))


def loudness(x):
    """LUFS, as streaming services measure it (ITU-R BS.1770)."""
    k = _filtered(x, lambda f: _response((1.53512485958697, -2.69169618940638, 1.19839281085285), (-1.69065929318241, .73248077421585), f)
                  * _response((1., -2., 1.), (-1.99004745483398, .99007225036621), f))
    size, hop = int(.4 * SR), int(.1 * SR)
    total = np.concatenate([[0], np.cumsum((k ** 2).sum(axis=0))])
    starts = np.arange(0, max(1, k.shape[1] - size), hop)
    power = (total[np.minimum(starts + size, k.shape[1])] - total[starts]) / size
    power = power[power > 10 ** (-69.309 / 10)]
    if not power.size:
        return -99.
    power = power[power > power.mean() / 10]
    return -.691 + 10 * np.log10(power.mean())


def peaks(x, hop=48):
    """The highest true peak in every millisecond."""
    n = x.shape[1]
    m = n + (-n % hop)
    f = np.fft.rfft(np.concatenate([x, np.zeros((2, m - n))], axis=1))
    up = np.fft.irfft(np.concatenate([f, np.zeros((2, m * 2 + 1 - f.shape[1]))], axis=1), m * 4) * 4
    return np.abs(up).max(axis=0).reshape(-1, hop * 4).max(axis=1)


def limit(x, ceiling=-1.3):
    """Turns the loudest peaks down just before they come, so nothing crackles."""
    want = np.minimum(1, 10 ** (ceiling / 20) / np.maximum(peaks(x), 1e-9))
    pad = np.pad(want, 5, mode='edge')
    held = np.min([pad[i:i + want.size] for i in range(11)], axis=0)
    gain, g, back = np.empty_like(held), 1., np.exp(-1 / 80)
    for i, h in enumerate(held):
        g = h if h < g else h + (g - h) * back
        gain[i] = g
    return x * np.interp(np.arange(x.shape[1]), np.arange(gain.size) * 48 + 24, gain)


def to_loudness(x, lufs):
    return x * 10 ** ((lufs - loudness(x)) / 20)


def master(x, lufs=-14., ceiling=-1.3):
    """The finished mix at the loudness online players use (-14; speech alone -16), without clipping."""
    x = band(x, 28, 18500, 3)
    for _ in range(3):
        x = limit(to_loudness(x, lufs), ceiling)
    print('  mix: %.1f LUFS, highest peak %.1f dB' % (loudness(x), 20 * np.log10(peaks(x).max() + 1e-9)))
    return x


# ── files ────────────────────────────────────────────────────────────────────
def load(path, seconds=None):
    """Any sound file as stereo, cut or filled up with silence to a length if one is given."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-i', str(path), '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, '<f4').reshape(-1, 2).T.astype(float)
    if seconds:
        n = int(round(seconds * SR))
        x = np.pad(x, ((0, 0), (0, max(0, n - x.shape[1]))))[:, :n]
    return x


def save(path, x):
    x = np.clip(x + (rng.random(x.shape) - rng.random(x.shape)) / 32768, -1, 1)
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((x.T * 32767).astype('<i2').tobytes())

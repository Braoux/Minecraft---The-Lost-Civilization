"""Generate two original non-musical radio contact/squelch cues.

Asset fabrication only: no microphone, speech, network, OS audio, Minecraft,
voice transport, server permissions, event trigger or automatic installation.
The caller selects a fresh local output directory; WAV bytes only.
"""
import argparse
import hashlib
import math
import os
from pathlib import Path
import random
import stat
import struct
import wave

RATE = 32000
SCHEMA = 'tlc-radio-cue-v1'


def filtered_noise(n, seed):
    rng = random.Random(seed)
    previous_input = high = low = 0.0
    dt = 1.0 / RATE
    hp = 1.0 / (1.0 + 2.0 * math.pi * 850.0 * dt)
    lp = (2.0 * math.pi * 4200.0 * dt) / (1.0 + 2.0 * math.pi * 4200.0 * dt)
    out = []
    for _ in range(n):
        x = rng.uniform(-1.0, 1.0)
        high = hp * (high + x - previous_input)
        previous_input = x
        low += lp * (high - low)
        out.append(low)
    return out


def radio_cue(kind):
    if kind == 'open':
        seconds, seed, contacts, hiss_start, hiss_stop = .112, 8317, (.007, .019), .027, .087
    elif kind == 'close':
        seconds, seed, contacts, hiss_start, hiss_stop = .218, 1961, (.161, .177), .004, .149
    else:
        raise ValueError('cue refused')
    n = round(seconds * RATE)
    noise = filtered_noise(n, seed)
    out = []
    for i, sample in enumerate(noise):
        t = i / RATE
        # A soft attack/decay, avoiding digital discontinuities; no sine or
        # recognizable pitched signal. Independent time envelopes give each cue
        # a distinct tactile contact and short band-limited squelch tail.
        click = sum(math.exp(-((t - c) / .0027) ** 2) for c in contacts)
        edge = min(1.0, max(0.0, (t - hiss_start) / .009),
                   max(0.0, (hiss_stop - t) / .021))
        breath = 1.0 if kind == 'open' else max(.15, 1.0 - t / hiss_stop)
        envelope = min(1.0, max(0.0, i / 80), max(0.0, (n - 1 - i) / 160))
        y = sample * (.75 * click + .16 * edge * breath) * envelope
        out.append(max(-1.0, min(1.0, y)))
    # Normalize downward only, to a conservative peak (-12 dBFS).
    peak = max(map(abs, out))
    gain = min(1.0, (10 ** (-12 / 20)) / max(peak, 1e-12))
    return b''.join(struct.pack('<h', int(round(32767 * x * gain))) for x in out)


def make_asset(root, name, data):
    path = root / (name + '.wav')
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_NOFOLLOW', 0), 0o600)
    with os.fdopen(fd, 'wb') as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('output refused')
        with wave.open(stream, 'wb') as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(RATE)
            audio.writeframes(data)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fresh_directory', type=Path)
    target = parser.parse_args().fresh_directory.absolute()
    parent = target.parent
    if parent.resolve(strict=True) != parent or target.exists() or target.is_symlink():
        raise ValueError('output directory refused')
    target.mkdir(mode=0o700)
    try:
        for kind in ('open', 'close'):
            name = 'radio_' + kind
            print(name, make_asset(target, name, radio_cue(kind)))
    except Exception:
        # Never overwrite or remove any output automatically. The proprietor
        # can inspect a partial directory and choose a new one.
        raise


if __name__ == '__main__':
    main()

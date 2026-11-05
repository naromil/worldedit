"""qcaudio.py — the sound of a build short: one soft wooden tok per placed piece, nothing else.

Synthesized here, no samples, so nothing in it can draw a copyright claim (Minecraft's own sounds
are Mojang's). Every tok is the same sound; only its pitch rises a little from one to the next, so
the build climbs gently from the first piece to the last.
"""
from __future__ import annotations

import wave

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

SR = 48000
START, RISE = 60.0, 7.0     # the first tok is middle C; the last a fifth higher (MIDI semitones)
LEVEL = 0.6                 # peak of one tok: the same in every video, however fast it builds


def hz(midi):
    return 440.0 * 2.0 ** ((midi - 69) / 12)


def tok(midi):
    """A marimba-like tok: a damped tone, its bright partial, a soft knock, no hard attack."""
    n = int(0.5 * SR)
    t = np.arange(n) / SR
    f = hz(midi)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 11)
         + 0.2 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 34)
         + 0.3 * np.sin(2 * np.pi * 92 * t) * np.exp(-t * 26))
    x *= np.minimum(1.0, t / 0.003)
    return x / np.abs(x).max()


def pitches(n):
    """MIDI pitch of each of n toks: an even climb of RISE semitones from START."""
    return [START + RISE * i / max(1, n - 1) for i in range(n)]


def reverb(x, seconds=1.2, wet=0.15, seed=7):
    """A small room, so the toks do not sound dry; the same for every video."""
    n = int(seconds * SR)
    ir = sosfilt(butter(2, 4200, "low", fs=SR, output="sos"), np.random.default_rng(seed).normal(size=n))
    ir *= np.exp(-np.arange(n) / SR * 6.9 / seconds)
    ir /= np.sqrt((ir ** 2).sum())
    return x + wet * fftconvolve(x, ir)[:len(x)]


def score(duration, times):
    """-> mono float: a tok at each time (seconds), pitch rising evenly over them."""
    out = np.zeros(int(duration * SR))
    for t, midi in zip(times, pitches(len(times))):
        s = tok(midi) * LEVEL
        i = int(t * SR)
        if i < len(out):
            m = min(len(s), len(out) - i)
            out[i:i + m] += s[:m]
    out = reverb(out)
    out[-int(0.5 * SR):] *= np.linspace(1, 0, int(0.5 * SR))
    peak = np.abs(out).max()
    return out / peak * 0.9 if peak > 0.9 else out    # only a pile-up of toks is turned down


def write_wav(path, audio):
    data = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())

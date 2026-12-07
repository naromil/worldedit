"""qcaudio.py — the sound of a build short: one soft note per placed piece, voiced by what the
piece is made of (qcsfx.py, the library), then a short rising chime when the build is complete.

Synthesized here, no samples, so nothing in it can draw a copyright claim (Minecraft's own sounds
are Mojang's).

Clean (the user, 2026-11-14: "don't mix two sound effect together"): one note at a time. A
note's tail fades out over TAIL_FADE as the next one lands, so two sounds never ring together
(only the room's short reverb carries over). Not dull through tone colour, not pitch (the user,
same day: "I only mean repetitive in terms of the same tone color. the pitch now is varying too
much"): each piece sounds its material (qcsfx.pick), while the pitch only climbs evenly, a fifth
over the whole build. At completion the wooden tok plays a quick C-major arpeggio (C E G C),
resolving the climb; its last note rings. `voices=None` is batches 1-2: the same wooden tok
every time, notes overlapping.

`phrases` (--melody regions, a proposal from the user's journal 2026-12-08: "it can vary in sync
with the regionality, like the initial region dividing and the color variation"): each region of
the build (a puzzle shape, else a building) plays its own short phrase on the C-major pentatonic,
stepping, never leaping, and closing on its home note as the region completes. The homes still
climb the same fifth over the whole build, so the old gentle rise is the large shape of the
melody. Repeated shapes (a tetromino kind, a chessboard colour, equal boxes) share one phrase,
each copy a step higher, so the copies answer each other as they rise; a region of another
texture (--tint) sits a step lower, a shade darker. Still one note at a time, by the same voices.
"""
from __future__ import annotations

import collections
import wave
import zlib

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt

import qcsfx

SR = 48000
START, RISE = 60.0, 7.0     # the first tok is middle C; the last a fifth higher (MIDI semitones)
LEVEL = 0.6                 # peak of one tok: the same in every video, however fast it builds
CHIME = (72, 76, 79, 84)    # the reward at completion: C E G C, resolving the build's C->G climb
CHIME_GAP = 0.09            # seconds between its notes
REWIND_NOTES = 9            # --open rewind: the climb played backwards, one note at a time
REWIND_LEVEL = 0.45         # softer than a placement
DONE_DELAY = 0.8            # seconds from the last piece to the chime: the last note rings out first
TAIL_FADE = 0.06            # seconds a note takes to fade once the next one lands


def hz(midi):
    return 440.0 * 2.0 ** ((midi - 69) / 12)


def tok(midi, ring=1.0):
    """A marimba-like tok: a damped tone, its bright partial, a soft knock, no hard attack.
    ring > 1 lets the tone sustain longer (the chime's last note)."""
    n = int(0.5 * ring * SR)
    t = np.arange(n) / SR
    f = hz(midi)
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t * 11 / ring)
         + 0.2 * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t * 34)
         + 0.3 * np.sin(2 * np.pi * 92 * t) * np.exp(-t * 26))
    x *= np.minimum(1.0, t / 0.003)
    return x / np.abs(x).max()


PENTA = (0, 2, 4, 7, 9)      # C D E G A: any two of them sound well together, nothing to resolve
# a region's phrase, in pentatonic steps from its home: never more than two degrees from it, and
# from one note to the next at most two degrees (a third or so), so the melody walks, never leaps
MOTIFS = ((0, 1, 2, 1), (0, 2, 1, 2, 1), (2, 1, 0, 1), (0, 1, 0, 2, 1), (1, 0, -1, 0, 1))
TURNS = (0, 1, -1, 1)        # how far each new region's home sits from the climb, in degrees
SPAN = (-2, 2)               # homes stay within the climb's span widened by this many degrees
WAVE = (0, 1, 0, -1)         # a long region's motif, each time round: the same, a step up, same, down


def degree_midi(d, base=60):
    """Pentatonic degree d (0 = C of `base`'s octave, 5 = the C above, -1 = the A below) -> MIDI."""
    octave, i = divmod(d, len(PENTA))
    return base + 12 * octave + PENTA[i]


def nearest_degree(midi, base=60):
    return min(range(-10, 16), key=lambda d: (abs(degree_midi(d, base) - midi), d))


def phrases(regions, start=START, rise=RISE):
    """MIDI pitch per note for --melody regions. regions: per note, (region, motif, dark):
    region: any key, the notes of one region form one phrase however they interleave (a swap
    plays its own region's next note); motif: key of the phrase, shared by repeated shapes;
    dark: the region has another texture. A region of None keeps the even climb (pitches).
    A new region's home follows the climb (TURNS), but is moved so that its first note is at
    most two degrees from the note before it; a repeat's step up and a darker region's step down
    are kept, so a phrase starts at most three degrees (a fifth or less) from the note before it."""
    n = len(regions)
    climb = pitches(n)
    count = collections.Counter(r for r, _, _ in regions)
    lo = nearest_degree(start, start) + SPAN[0]
    hi = nearest_degree(start + rise, start) + SPAN[1]
    home, last, copies, seen = {}, {}, collections.Counter(), collections.Counter()
    out, prev = [], None
    for i, (r, m, dark) in enumerate(regions):
        if r is None:
            out.append(climb[i])
            prev = nearest_degree(climb[i], start)
            continue
        motif = MOTIFS[zlib.crc32(repr(m).encode()) % len(MOTIFS)]
        if r not in home:
            if copies[m]:            # a repeat: a step above the copy before it, back down after 4
                h = last[m] + (1 if copies[m] % 4 else -3)
            else:
                h = nearest_degree(climb[i], start) + TURNS[len(last) % len(TURNS)]
                if prev is not None:  # first note within two degrees of the one before
                    gap = h + motif[0] - prev
                    h += max(-2, min(2, gap)) - gap
            h = min(max(h, lo), hi)
            copies[m] += 1
            last[m] = h
            home[r] = h - (1 if dark else 0)
        j = seen[r]
        seen[r] += 1
        if j == count[r] - 1 and j:
            d = 0                    # the region is complete: its phrase closes on home
        else:                        # each time round the motif, a little higher or lower
            d = motif[j % len(motif)] + WAVE[(j // len(motif)) % len(WAVE)]
        prev = home[r] + d
        out.append(float(degree_midi(prev, start)))
    return out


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


def _add(out, s, t):
    i = int(t * SR)
    if i < len(out):
        m = min(len(s), len(out) - i)
        out[i:i + m] += s[:m]


def _until(s, seconds):
    """A note cut clean at `seconds`: a short fade, nothing after."""
    i = int(seconds * SR)
    if i >= len(s):
        return s
    f = int(TAIL_FADE * SR)
    s = s[:i + f].copy()
    s[i:] *= np.linspace(1, 0, len(s) - i)
    return s


def score(duration, times, done=None, voices=None, rewind=None, midis=None):
    """-> mono float: a note at each time (seconds), pitch rising evenly over them; at `done`
    (seconds, optional) the completion chime. voices: per time, one qcsfx voice (name, gain,
    semitones), each note cut as the next lands; None: the wooden tok every time, overlapping
    (batches 1-2). midis: per time, its pitch (phrases); None: the even climb."""
    out = np.zeros(int(duration * SR))
    midis = pitches(len(times)) if midis is None else list(midis)
    if rewind:                       # top of the climb down to its start, each note cut by the next
        down = pitches(len(rewind))[::-1]
        for n, (t, midi) in enumerate(zip(rewind, down)):
            s = tok(midi) * LEVEL * REWIND_LEVEL
            nxt = rewind[n + 1] if n + 1 < len(rewind) else None
            _add(out, s if nxt is None else _until(s, nxt - t), t)
    if voices is None:
        for t, midi in zip(times, midis):
            _add(out, tok(midi) * LEVEL, t)
    else:
        for n, t in enumerate(times):
            name, gain, semis = voices[n]
            nxt = times[n + 1] if n + 1 < len(times) else done
            s = qcsfx.voice(name, midis[n] + semis) * LEVEL * gain
            _add(out, s if nxt is None else _until(s, nxt - t), t)
    if done is not None:
        for k, midi in enumerate(CHIME):
            last = k == len(CHIME) - 1
            _add(out, tok(midi, ring=3.0 if last else 1.0) * LEVEL * (0.8 if last else 0.65), done + k * CHIME_GAP)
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

#!/usr/bin/env python3
"""qcshorts.py — a portrait, YouTube-Shorts cut of a QC build, with its own soundtrack.

    python3 blender/qcshorts.py cape_haven_qc_market_row --title "Market Row" --dry-run
    python3 blender/qcshorts.py cape_haven_qc_market_row --title "Market Row" --preview 12
    python3 blender/qcshorts.py cape_haven_qc_market_row --title "Market Row"
    python3 blender/qcshorts.py ~/lots/my_lot.qcplan.json --title "My Lot"   # a lot from QCCore (#162)

A full turn of the camera over the whole video, light fixed to the camera (a turntable), so the
last frame runs into the first and the short loops. Opens on the finished building, dissolves to
the empty plot, builds one QC unit per step as a puzzle of more than 15 geometric shapes, each raised its
own way, never floating (qcshapes.py, from batch 7; batches 3-6 used qcsemantic.py's builder's
order); bridges go up once both ends stand, each road cell just before the unit it serves.
While it builds, the orbit's centre glides to each placement site and the view holds closer
(`--camera site`), widening only to keep the falling piece in frame; it returns to the whole
build for the finale, so the loop still closes. The title stays 2 s into the build, then
crossfades to the blocks placed, under which a small label names what is going up. Every piece
sounds its material, and a material that is most of a build is divided further, by windows,
building, storey and wing (qcsfx.allocate), so no one sound is most of the video.

Output, in out/shorts/<name>/: <name>.mp4, audio.wav, preview.png, frames/, bundle/, report.json.
Finished frames are reused; change anything that affects them and they go in a new frames folder.
A change to the baked meshes themselves (models, culling, textures) re-renders that folder's frames.
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
from types import SimpleNamespace
import zlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import qcaudio                                                      # noqa: E402
import qcfilm                                                       # noqa: E402
import qcfx                                                         # noqa: E402
import qcmesh                                                       # noqa: E402
import qcpower                                                      # noqa: E402
import qcsemantic                                                   # noqa: E402
import qcshapes                                                     # noqa: E402
import qcsfx                                                        # noqa: E402
import qcsplit                                                      # noqa: E402
import qctint                                                       # noqa: E402
import qcterrain                                                    # noqa: E402
from scipy.ndimage import gaussian_filter1d, maximum_filter1d      # noqa: E402

W, H = 1080, 1920
# round 5 (confirmed 2026-11-18, every batch from 4 on): the town finale and the vote card
DEFAULT_TOWN = os.path.join(HERE, "town.json")
DEFAULT_VOTES = os.path.join(HERE, "votes.json")
ROAD_WEIGHT, MISC_WEIGHT = 0.45, 0.7     # roads and roof pieces go by faster than rooms
BOLD = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
# Shorts covers the bottom with its title and the top with its search bar: keep clear of them
SAFE_BUILD = (0.25, 0.80)               # the building stays in this share of the frame's height
# the whole-build view may run lower: Shorts' caption sits on the bottom 15% or so, over foreground road
SAFE_WIDE = (0.25, 0.84)
# cover stills (cover_frames): no title of ours, so the build may fill more of the frame
SAFE_COVER = (0.13, 0.84)
COVER_CORNERS, COVER_PITCH = ("SE", "SW", "NW", "NE"), 26.0
COVER_VERSION = 1                       # in the stills' file names: bump when the view changes
LABEL_MIN = 0.9                         # seconds a label stays at least; shorter runs join the last
LABEL_FADE = 5                          # frames out, then frames in, when the label changes
EASE_IN, EASE_OUT = 1.2, 1.6            # seconds the camera takes to close in / to pull back out
# --open rewind (SHORTS_IDEAS #1): the finished build takes itself apart, last piece first
REWIND_LIFT = 10.0                      # blocks a piece rises as it leaves
REWIND_PIECE = 0.35                     # seconds each piece takes to lift away (accelerating)
SPREAD_SEEDS = 32                       # orders tried for --shape-order spread before the camera looks
BEATS_MOST = 4.0                        # s: all the beats after finished shapes together
REPEAT_EASE = 1.0                       # s: the crane's rise and fall for --repeat-camera high
EEVEE_VERSION = 2                       # raise when bl_render's EEVEE look changes (new frames folder);
#   1: before 0b7ee50 (ground quad dropped, dark step walls, no lantern glow)

# --town / --vote (#10, #12): after the build, pull back to the town, ask, push back in to loop
PULL, PUSH = 1.4, 1.0                   # seconds out to the town view / back in to the build
TOWN_HOLD, VOTE_LEAD, VOTE = 1.4, 0.6, 2.2   # town alone; town before the card; the card
TOWN_PITCH = 52.0                       # the town view looks down more: lots read as lots
TALL = ("tower", "spire", "mill", "lighthouse", "belfry", "steeple", "minaret", "pagoda", "keep")


def font(size, bold=True):
    path = BOLD if bold else BOLD.replace("-Bold", "")
    if os.path.exists(path):
        return ImageFont.truetype(path, size)
    return qcfilm.font(size)


def step_frames(units, build_frames, least=3):
    """Frames per unit: proportional to its weight, at least `least`, summing to build_frames."""
    weight = {"road": ROAD_WEIGHT, "misc": MISC_WEIGHT}
    w = np.array([weight.get(u.kind, 1.0) for u in units], float)
    if build_frames < least * len(units):
        build_frames = least * len(units)
    spare = build_frames - least * len(units)
    raw = w / w.sum() * spare
    frames = np.floor(raw).astype(int)
    for i in np.argsort(frames - raw)[:spare - int(frames.sum())]:
        frames[i] += 1
    return (frames + least).tolist()


def prelay(split, share, seed):
    """Put a random `share` of the ground-level road cells first in the split and return how many:
    they already lie on the plot when the build starts, so the opening shows the site's plan and
    the build then joins the roads up and raises the buildings along them. Ground level only: a
    road deck higher up would float. The rest keep their place in the order."""
    units = split.units
    if share <= 0 or not units:
        return 0
    j0 = min(u.cell[1] for u in units)
    roads = [n for n, u in enumerate(units) if u.kind == "road" and u.cell[1] == j0]
    k = min(int(round(len(roads) * share)), len(units) - 1)
    if k <= 0:
        return 0
    rng = np.random.default_rng(zlib.crc32(seed.encode()))
    laid = set(rng.choice(roads, k, replace=False).tolist())
    split.units = [units[n] for n in sorted(laid)] + [u for n, u in enumerate(units) if n not in laid]
    for n, u in enumerate(split.units):
        u.index = n
    return k


def orbit_radius(points, target, azimuths, pitch_deg, lens, margin=1.06):
    """The nearest distance at which these points stay in the safe frame at every azimuth."""
    half_w = 18.0 / lens
    half_h = half_w * H / W * (SAFE_BUILD[1] - SAFE_BUILD[0])
    pi_ = math.radians(pitch_deg)
    d = np.asarray(points, float) - target
    radius = 0.0
    for az in azimuths:
        a = math.radians(az)
        back = np.array([math.cos(pi_) * math.cos(a), -math.cos(pi_) * math.sin(a), math.sin(pi_)])
        right = np.cross(-back, (0, 0, 1))
        right /= np.linalg.norm(right)
        up = np.cross(right, -back)
        need = np.maximum(np.abs(d @ right) * margin / half_w, np.abs(d @ up) * margin / half_h)
        radius = max(radius, float((need + d @ back).max()))
    return radius


def frame_fit(points, mid, azimuths, pitch_deg, lens, margin=1.03, safe=None):
    """-> (look point, distance): the nearest whole-build view that keeps these points inside
    SAFE_WIDE (or `safe`) at these azimuths. orbit_radius looks at the build's middle, which sits the build
    low in the safe zone (the near ground corner reaches the bottom long before the roofs reach
    the top) and so stands further back than it needs to; here the look point moves up or down
    until top and bottom bind together, and only the azimuths the wide view is held at count."""
    half_w = 18.0 / lens
    half_h = half_w * H / W
    safe = safe or SAFE_WIDE
    top, bottom = (0.5 - safe[0]) * 2 * half_h, (safe[1] - 0.5) * 2 * half_h
    pts = np.asarray(points, float)
    mid = np.asarray(mid, float)
    reach = float(np.abs(pts - mid).max())
    frames_ = []
    for az in azimuths:
        back = _back(az, pitch_deg)
        right = np.cross(-back, (0, 0, 1))
        right /= np.linalg.norm(right)
        frames_.append((back, right, np.cross(right, -back)))
    best = None
    for dz in np.linspace(-0.6 * reach, 0.6 * reach, 61):
        d = pts - (mid + (0, 0, dz))
        r = 0.0
        for back, right, up in frames_:
            v = d @ up
            need = np.maximum(np.abs(d @ right) / half_w, np.where(v > 0, v / top, -v / bottom)) * margin
            r = max(r, float((need + d @ back).max()))
        if best is None or r < best[1]:
            best = (dz, r)
    return mid + (0, 0, best[0]), best[1]


def _smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _back(az_deg, pitch_deg):
    a, p = math.radians(az_deg), math.radians(pitch_deg)
    return np.array([math.cos(p) * math.cos(a), -math.cos(p) * math.sin(a), math.sin(p)])


def unit_box(u):
    """A unit's blocks as a Blender box (lo, hi)."""
    b = np.asarray([qcfilm.to_blender(p) for p in u.blocks])
    return (b + (0, -1, 0)).min(axis=0), (b + (1, 0, 1)).max(axis=0)


def _corners(lo, hi):
    return np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])


def camera_path(frames, total, args, boxes, mid, radius, hull, drop):
    """-> (azimuths, targets, radii, pitches, wide radius) per rendered frame.

    The whole-build view (hook, finale; all of `--camera orbit`) is `--framing tight`: the
    nearest view that fits the safe zone at the azimuths it is held at (frame_fit); `loose` is
    batches 1-3's, the build's middle at a distance that fits a full turn.

    orbit: the fixed turntable, centred on the build. site: the same turn at the same speed, but
    the centre glides (a Gaussian over the coming and past sites, so it moves early and never
    jerks) to where pieces land, and the distance holds at `--zoom` of the whole-build distance,
    widening only where the falling piece or the camera's clearance needs it. Eases in after the
    empty plot, back out at the finale: the last frame is the first, so the short still loops.
    Closing in, the camera holds the whole-build view's height and tilts down (a crane pushing
    in), up to `--site-pitch`: lower, it would look at the work through the buildings in front."""
    n = len(frames)
    hook = sum(1 for f in frames if f["phase"] == "hook")
    dissolve = n - total
    fps = args.fps
    t_out = np.array([i if i < hook else i - dissolve for i in range(n)])
    az = qcfilm.YAW_AZIMUTH[args.yaw] - args.start_turn + args.turn * t_out / total
    tight = getattr(args, "framing", "loose") == "tight"
    corners = np.concatenate([_corners(lo, hi) for lo, hi in boxes])
    if args.camera == "orbit":
        wide, wide_r = frame_fit(corners, mid, az[::3], args.pitch, args.lens) if tight else (mid, radius)
        return az, np.tile(wide, (n, 1)), np.full(n, wide_r), np.full(n, args.pitch), wide_r
    centres = np.array([(lo + hi) / 2 for lo, hi in boxes])
    # the site over output time: the moving unit, held between steps
    raw = np.zeros((total, 3))
    first_build = min((t_out[i] for i, f in enumerate(frames) if f["phase"] == "build"), default=0)
    finale = min((t_out[i] for i, f in enumerate(frames) if f["phase"] == "finale"), default=total)
    start = next((f["moving"] for f in frames if f["moving"] is not None), 0)
    cur = centres[start]
    for i, f in enumerate(frames):
        if f["moving"] is not None:
            raw[t_out[i]] = cur = centres[f["moving"]]
        elif t_out[i] >= first_build:
            raw[t_out[i]] = cur
        else:
            raw[t_out[i]] = centres[start]
    site = gaussian_filter1d(raw, args.follow * fps, axis=0, mode="nearest")
    w = np.array([_smooth((t - hook) / (EASE_IN * fps)) * (1 - _smooth((t - finale - 0.3 * fps) / (EASE_OUT * fps)))
                  for t in range(total)])
    # the tilt is the confirmed site camera's, whatever the wide view: it holds the loose view's height
    eye_z = mid[2] + radius * math.sin(math.radians(args.pitch))
    lo_s, hi_s = math.sin(math.radians(args.pitch)), math.sin(math.radians(max(args.pitch, args.site_pitch)))
    pitch_t = np.degrees(np.arcsin(np.clip(
        (eye_z - (mid + w[:, None] * (site - mid))[:, 2]) / (radius * (1 + w * (args.zoom - 1))), lo_s, hi_s)))
    high = getattr(args, "repeat_camera", "none") == "high" and getattr(args, "repeat_steps", None)
    if high:
        # batch 8 proposal (#123): while a repeat cut's copies go up, the same crane rises to
        # --repeat-pitch over about a second and holds, so the copies read from above; it comes
        # back down the same way. Target, distance and turn are the site camera's.
        on = np.zeros(total)
        for i, f in enumerate(frames):
            if f["moving"] is not None and f["moving"] in args.repeat_steps:
                on[t_out[i]] = 1.0
        on = maximum_filter1d(on, size=fps + 1, mode="nearest")          # bridge swapped-in units
        rise = np.clip(gaussian_filter1d(on, REPEAT_EASE * fps / 2, mode="nearest") * 1.6 - 0.3, 0, 1)
        rise = np.array([_smooth(r) for r in rise]) * w
        pitch_t = pitch_t + rise * np.maximum(0.0, args.repeat_pitch - pitch_t)
    wide, wide_r = mid, radius
    if tight:                                    # fitted where the camera is (nearly) at the wide view
        held = [az[i] for i in range(n) if w[t_out[i]] < 0.5]
        wide, wide_r = frame_fit(corners, mid, held[::3] + held[-1:], args.pitch, args.lens)
    tgt_t = wide + w[:, None] * (site - wide)
    base_t = wide_r + w * (args.zoom * radius - wide_r)   # at the sites: the same distance as before
    # what each output time must show: the moving unit at rest and where it falls from
    need_t = np.zeros(total)
    for i, f in enumerate(frames):
        t = t_out[i]
        if f["moving"] is None or w[t] <= 0:
            continue
        lo, hi = boxes[f["moving"]]
        pts = np.concatenate([_corners(lo, hi), _corners(lo, hi) + (0, 0, drop * f["drop"])])
        need_t[t] = max(need_t[t], orbit_radius(pts, tgt_t[t], [az[i]], pitch_t[t], args.lens))
    # clearance: the camera never inside the build's box (6 blocks of air around it)
    pad = 6.0
    for t in range(total):
        i = t if t < hook else t + dissolve
        back = _back(az[i], pitch_t[t])
        r = max(base_t[t], need_t[t])
        for _ in range(200):
            eye = tgt_t[t] + r * back
            inside = (hull[0][0] - pad < eye[0] < hull[1][0] + pad and hull[0][1] - pad < eye[1] < hull[1][1] + pad
                      and eye[2] < hull[1][2] + pad)
            if not inside:
                break
            r += 2.0
        need_t[t] = max(need_t[t], r if r > base_t[t] else 0.0)
    r_t = np.maximum(base_t, need_t)
    r_t = gaussian_filter1d(maximum_filter1d(r_t, size=fps + 1, mode="nearest"), 0.4 * fps, mode="nearest")
    r_t = np.maximum(r_t, np.maximum(base_t, need_t))
    targets = np.array([tgt_t[t] for t in t_out])
    radii = np.array([r_t[t] for t in t_out])
    return az, targets, radii, np.array([pitch_t[t] for t in t_out]), wide_r


def around_build(args):
    """Frames of the opening and the ending: (hook, dissolve, empty plot, finale)."""
    fps = args.fps
    if getattr(args, "open", "hero") == "rewind":   # no dissolve: its last frame is the empty plot
        hook, dissolve, empty = round(args.rewind * fps), 0, round(0.15 * fps)
    else:
        hook = round(args.hook * fps)
        dissolve = round(args.dissolve * fps)
        empty = dissolve + round(0.25 * fps)
    return hook, dissolve, empty, round(max(args.finale, finale_need(args)) * fps)


def build_room(args):
    """Frames the build may take under --max-seconds (None: no limit)."""
    if not getattr(args, "max_seconds", 0):
        return None
    hook, dissolve, empty, finale = around_build(args)
    return int(args.max_seconds * args.fps) - (hook - dissolve + empty + finale)


def set_steps(split, args, order, tags, name):
    """What the split's units become on film: prelaid roads, pairs that land together so the
    Short keeps to --max-seconds, the beat after each finished shape, the steps the high repeat
    camera looks down on. Sets args.beats and args.repeat_steps. -> (prelaid units, pairs)."""
    pre = prelay(split, args.prelay, name)
    shape_of = getattr(order, "shape_of", None) or {}
    args.beats, pairs = {}, 0
    beat = round(getattr(args, "beat", 0.0) * args.fps) if shape_of else 0
    ends = len(qcshapes.shape_ends(split.units[pre:], shape_of)) if beat else 0
    if ends:
        beat = max(1, min(beat, round(BEATS_MOST * args.fps) // ends))
    room = build_room(args)
    if room is not None:
        def key(u):
            t = tags.get(u.cell)
            return shape_of.get(u.cell, (u.kind, getattr(t, "group", None)))
        pairs = qcshapes.pair_steps(split, pre, max(1, (room - beat * ends) // 3), key)
    if beat:
        args.beats = {n + pre: beat for n in qcshapes.shape_ends(split.units[pre:], shape_of)}
    args.repeat_steps = repeat_steps(split, order) if hasattr(order, "repeat_cells") else set()
    if getattr(args, "shape_order", "far") == "spread" and args.repeat_steps:
        # the copies are spread over the whole build: up for all of it or not at all, so the
        # camera makes one move and does not bob from shape to shape
        # (streets are not shapes: they do not count)
        body = sum(1 for u in split.units[pre:] if u.cell in shape_of)
        some = len(args.repeat_steps) >= 0.5 * body
        args.repeat_steps = set(range(pre, len(split.units))) if some else set()
    return pre, pairs


def timeline(split, args, pre=0):
    """Every output frame as data: which units show, what falls, how many blocks are counted.
    pre: the first `pre` units (prelay) lie on the plot before the build and are not steps.
    args.beats: {step: extra frames held once it has landed} (set_steps)."""
    fps = args.fps
    settle = getattr(args, "placement", "drop") == "settle"
    rewind = getattr(args, "open", "hero") == "rewind"
    beats = getattr(args, "beats", None) or {}
    hook, dissolve, empty, finale = around_build(args)
    n = len(split.units)
    steps = split.units[pre:]
    build = round((args.build or max(18.0, min(34.0, len(steps) * 1.3))) * fps)
    room, least = build_room(args), 3
    if room is not None:
        room -= sum(beats.values())
        build = min(max(build, least * len(steps)), room)
        least = max(1, min(3, room // max(1, len(steps))))     # past what pairs could save
    per_step = step_frames(steps, build, least)
    per_step = [k + beats.get(s, 0) for s, k in enumerate(per_step, pre)]
    build = sum(per_step)
    total = hook - dissolve + empty + build + finale
    frames = []
    placed = sum(len(u.blocks) for u in split.units[:pre])
    for i in range(hook):
        f = dict(phase="hook", visible=n, moving=None, drop=0.0, placed=None)
        if rewind:
            f["lifts"], f["gone"] = rewind_state(i, hook, n, pre, fps)
        frames.append(f)
    for i in range(empty):
        frames.append(dict(phase="empty", visible=pre, moving=None, drop=0.0, placed=placed))
    start = len(frames) - dissolve            # output index of the first empty frame
    total_blocks = sum(len(u.blocks) for u in split.units)
    landings = []
    for s, (u, count) in enumerate(zip(steps, per_step), pre):
        fall = min(count - beats.get(s, 0), args.fall)
        for f in range(count):
            p = min(1.0, (f + 1) / fall)
            drop = qcfx.settle(p) if settle else (1 - p) ** 3
            frames.append(dict(phase="build", visible=s + 1, moving=s, drop=drop,
                               placed=placed + len(u.blocks) * p, cage=f < fall, landed=f == fall - 1))
        landings.append(dict(step=s, frame=len(frames) - dissolve - count + fall - 1))
        placed += len(u.blocks)
    for i in range(finale):
        frames.append(dict(phase="finale", visible=n, moving=None, drop=0.0, placed=total_blocks))
    # frames holds hook + the rest; the rest overlaps the hook's last `dissolve` frames
    assert total == len(frames) - dissolve
    return frames, hook, dissolve, total, landings, total_blocks


def rewind_state(i, hook, n, pre, fps):
    """Frame i of the rewind open -> ({unit: lift in blocks}, [units gone]). The last piece leaves
    first; each lifts REWIND_PIECE seconds on an accelerating curve and is gone, the starts spread
    so that on the rewind's last frame only the prelaid roads are left: the empty plot the build
    starts from, so no dissolve is needed. Counted from (i + 1): frame 0 already moves."""
    t, total_s = (i + 1) / fps, hook / fps
    life = min(REWIND_PIECE, 0.6 * total_s)
    lifts, gone = {}, []
    k = n - pre
    for u in range(pre, n):
        start = (n - 1 - u) / max(1, k) * (total_s - life)
        x = (t - start) / life
        if x >= 1.0 - 1e-9:
            gone.append(u)
        elif x > 0:
            lifts[u] = round(REWIND_LIFT * x * x, 3)
    return lifts, gone


def votes_for(path, name, shapes=None):
    """-> ([A, B], shapes) for `name` from the latest round of a vote file that has it."""
    import json
    with open(path) as f:
        rounds = json.load(f)["round"]
    for r in sorted(rounds, key=int, reverse=True):
        if name in rounds[r]:
            v = rounds[r][name]
            return [v["A"], v["B"]], shapes or v.get("shapes")
    raise SystemExit(f"{name}: no vote candidates in {path}")


def mesh_key(arrays, table, textures):
    """-> a short hash of what the baker made of the blocks: geometry, materials and the texture
    files. The frames folder is named by block states and options (`look` in main), so a fix to
    the models, culling or textures (ca264a5: bare block ids drew as grey boxes) would otherwise
    reuse frames rendered with the old meshes."""
    h = hashlib.sha1()
    for k in sorted(arrays):
        a = np.ascontiguousarray(arrays[k])
        h.update(f"{k}{a.dtype}{a.shape}".encode())
        h.update(a.tobytes())
    h.update(json.dumps(table, sort_keys=True, default=str).encode())
    for fn in sorted({m.get("file") for m in table if m.get("file")}):
        with open(os.path.join(textures, fn), "rb") as f:
            h.update(fn.encode())
            h.update(f.read())
    return h.hexdigest()[:12]


def stale_frames(frames_dir, key):
    """Keep a frames folder in step with the meshes it was rendered from: `mesh.key` in the folder
    records `mesh_key`. On a mismatch the folder's frames are deleted (frames are deleted, not
    trashed; user, 2026-11-29) so they render again; a folder from before the key gets it written
    and its frames kept. -> the number of frames deleted."""
    os.makedirs(frames_dir, exist_ok=True)
    stamp = os.path.join(frames_dir, "mesh.key")
    old = None
    if os.path.exists(stamp):
        with open(stamp) as f:
            old = f.read().strip()
    gone = 0
    if old is not None and old != key:
        for fn in os.listdir(frames_dir):
            if fn.endswith(".png"):
                os.remove(os.path.join(frames_dir, fn))
                gone += 1
    if old != key:
        with open(stamp, "w") as f:
            f.write(key + "\n")
    return gone


def engine_key(engine):
    """The frames-folder key for the engine: None for Cycles (the batch 1-4 folders stay), else the
    engine and its look version, so frames from an older EEVEE look are not reused."""
    return None if engine == "cycles" else [engine, EEVEE_VERSION]


LABEL_GAP = 170             # px between the A and B letters' centres, at least


def spread_labels(points, gap=LABEL_GAP):
    """The two ghosts can line up one behind the other from the camera, so their letters land on
    each other: push them apart sideways about their middle (keeping which is left), heights kept."""
    if len(points) != 2:
        return points
    (ax, ay), (bx, by) = points
    if abs(ax - bx) >= gap or abs(ay - by) >= gap:
        return points
    mid, side = (ax + bx) / 2, (1 if ax > bx else -1)
    return [(mid + side * gap / 2, ay), (mid - side * gap / 2, by)]


def cover_frames(split, frames, args, frames_dir):
    """-> the cover stills as plan frames: the finished build alone, whole, as large as it fits,
    from its four corners (user, 2026-12-20: "consider preparing the view of the whole building as
    the video cover"). No title, counter, dust or neighbours. qccover.py picks among them."""
    corners = np.concatenate([_corners(*unit_box(u)) for u in split.units])
    mid = (corners.min(axis=0) + corners.max(axis=0)) / 2
    drop = frames[0]["drop"]
    out = []
    for corner in COVER_CORNERS:
        az = qcfilm.YAW_AZIMUTH[corner]
        look, dist = frame_fit(corners, mid, [az], COVER_PITCH, args.lens, safe=SAFE_COVER)
        out.append(dict(path=os.path.join(frames_dir, f"cover{COVER_VERSION}_{corner}.png"),
                        visible=list(range(len(split.units))), moving=None, drop=drop, lifts=[], cage=None,
                        eye=(look + dist * _back(az, COVER_PITCH)).tolist(), look=look.tolist(),
                        samples=args.samples, sun_az=math.radians(az)))
    return out


def finale_need(args):
    """Seconds of finale the town pull-back and the vote need (0 without them)."""
    if not (getattr(args, "town", None) or getattr(args, "vote", None)):
        return 0.0
    middle = VOTE_LEAD + VOTE if args.vote else TOWN_HOLD
    return 0.3 + EASE_OUT + 0.2 + PULL + middle + PUSH


def finale_track(frames, total, args):
    """-> per output frame dict(z, town, vote, hl): z the camera's share of the way out to the town
    view; town / vote the alphas of the town caption and the question card; hl which candidate is
    lit (they take turns). All zero without --town / --vote."""
    fps = args.fps
    hook = sum(1 for f in frames if f["phase"] == "hook")
    dissolve = len(frames) - total
    fin = min((i if i < hook else i - dissolve for i, f in enumerate(frames) if f["phase"] == "finale"),
              default=total)
    out = [dict(z=0.0, town=0.0, vote=0.0, hl=0) for _ in range(total)]
    if not finale_need(args):
        return out
    a = fin + (0.3 + EASE_OUT + 0.2) * fps         # the whole-build view is reached
    b = a + PULL * fps                              # out at the town
    e = total - PUSH * fps                          # pushing back in
    v0 = b + VOTE_LEAD * fps
    for t in range(total):
        z = _smooth((t - a) / (PULL * fps)) if t < e else 1 - _smooth((t - e) / (PUSH * fps))
        town = _smooth((t - a - 0.5 * PULL * fps) / (0.4 * fps)) if args.town else 0.0
        vote = 0.0
        if args.vote:
            vote = _smooth((t - v0) / (0.3 * fps))
            town *= 1 - vote
        fade = 1 - _smooth((t - e) / (0.35 * fps))     # both are gone before the build is back
        out[t] = dict(z=z, town=town * fade, vote=vote * fade, hl=int(max(0, t - v0) / (0.9 * fps)) % 2)
    return out


def town_points(town):
    """Blender corners of the neighbours' lots and the ghost lots (Minecraft boxes in)."""
    pts = []
    for nb in town["neighbours"]:
        b = np.asarray([qcfilm.to_blender(p) for p in nb["blocks"]])
        lo, hi = (b + (0, -1, 0)).min(axis=0), (b + (1, 0, 1)).max(axis=0)
        pts.append(_corners(lo, hi))
    for g in town["ghosts"]:
        lo, hi = mc_box(g["lo"], g["hi"])
        pts.append(_corners(lo, hi))
    return np.concatenate(pts) if pts else np.zeros((0, 3))


def mc_box(lo, hi):
    """A Minecraft box [lo, hi) -> Blender (lo, hi)."""
    return np.array([lo[0], -hi[2], lo[1]], float), np.array([hi[0], -lo[2], hi[1]], float)


def project(eye, look, p, lens):
    """A Blender point -> output pixel (x, y), as the camera sees it (sensor fit horizontal)."""
    fwd = np.asarray(look, float) - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, (0, 0, 1))
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    d = np.asarray(p, float) - eye
    depth = d @ fwd
    half_w = 18.0 / lens
    half_h = half_w * H / W
    return (W / 2 + (d @ right) / depth / half_w * W / 2, H / 2 - (d @ up) / depth / half_h * H / 2)


def write_covers(covers, out):
    """The rendered cover stills at full size: out/cover_candidates/whole_<corner>.png."""
    cdir = os.path.join(out, "cover_candidates")
    os.makedirs(cdir, exist_ok=True)
    for f in covers:
        corner = os.path.splitext(os.path.basename(f["path"]))[0].split("_")[-1]
        with Image.open(f["path"]) as im:
            im.convert("RGB").resize((W, H), Image.LANCZOS).save(os.path.join(cdir, f"whole_{corner}.png"))
    print(f"  covers: {len(covers)} whole-building stills in {cdir} (pick one: qccover.py)")


def output_map(n_rendered, hook, dissolve):
    """Output frame -> (rendered a, rendered b, b's share): only the dissolve blends two."""
    out = []
    for i in range(n_rendered - dissolve):
        if i < hook - dissolve:
            out.append((i, None, 0.0))
        elif i < hook:
            k = i - (hook - dissolve)
            out.append((i, hook + k, (k + 1) / (dissolve + 1)))
        else:
            out.append((i + dissolve, None, 0.0))
    return out


def batch8_flags(args):
    """True when any of batch 8's looks is on (#122-#125): --swaps capped, --cuts other than six,
    --stages real, --tint, --repeat-camera. Without them a build films as in batch 7."""
    return (getattr(args, "swaps", "wide") != "wide" or getattr(args, "cuts", "six") != "six"
            or getattr(args, "stages", "puzzle") != "puzzle" or getattr(args, "tint", "none") != "none"
            or getattr(args, "repeat_camera", "none") != "none")


def tint_keys(order):
    """Shape -> its tint group: a chessboard's colour and a tetromino kind are one group each."""
    out = {}
    for n, (_, cells, m) in enumerate(order.shapes):
        key = ("suite", m["suite"], m["cls"]) if m and m["cut"] in ("chessboard", "tetris") else ("shape", n)
        out.setdefault(key, []).extend(cells)
    return out


def tint_regions(split, order, blocks, name):
    """-> ({pos: tinted state}, chosen) for --tint regions over the order's shapes."""
    import random
    cell_of = {p: u.cell for u in split.units for p in u.blocks}
    units_of = collections.defaultdict(list)
    for u in split.units:
        units_of[u.cell].append(u)
    regions = [(key, [p for c in cells for u in units_of.get(c, ()) for p in u.blocks])
               for key, cells in tint_keys(order).items()]
    keep = lambda p: qcshapes.on_frame(p, cell_of[p], split.lattice)      # noqa: E731
    return qctint.plan(regions, blocks, keep, random.Random(zlib.crc32(f"{name}#tint".encode())))


def qctown_tinted(path):
    import qctown
    return qctown.load(path)["tinted"]


def write_tinted_twin(source, stem, film_blocks, tinted):
    """<stem>_tinted.schem beside the original .schem (the source, or the one the build script
    wrote into the game's schematics folder)."""
    original = source if source.endswith(".schem") and os.path.exists(source) else \
        os.path.join(qcfilm.schem_dir(), stem + ".schem")
    if not os.path.exists(original):
        print(f"  tint: no {original} to write a twin beside: run the build script first (the Short "
              f"still shows the tinted blocks)")
        return None
    path = qctint.write_twin(original, film_blocks, tinted)
    print(f"  tint: twin {path} (the original is untouched)")
    return path


def repeat_steps(split, order):
    """The steps (indices into split.units, after prelay) that build a repeat cut's copies."""
    cells = getattr(order, "repeat_cells", set())
    return {n for n, u in enumerate(split.units) if u.cell in cells}


def rises(pitches, above):
    """How many times the camera goes up past `above` (each a crane up and, later, down)."""
    hi = [p > above for p in pitches]
    return sum(1 for a, b in zip([False] + hi, hi) if b and not a)


def build_plan(split, frames, total, args, frames_dir, scale=1.0, colours=None, town=None):
    """colours: per unit, the dust colour of `--placement settle` (qcfx.dust_colour).
    town: qctown.layout (with --town / --vote): the finale pulls back to it."""
    b = np.asarray([qcfilm.to_blender(p) for u in split.units for p in u.blocks])
    hull = np.concatenate([b + (0, -1, 0), b + (1, 0, 1)])
    mid = (hull.min(axis=0) + hull.max(axis=0)) / 2
    target = np.array([mid[0], mid[1], mid[2]])
    az0 = qcfilm.YAW_AZIMUTH[args.yaw] - args.start_turn
    radius = orbit_radius(hull, target, range(0, 360, 10), args.pitch, args.lens)
    span_z = hull[:, 2].max() - hull[:, 2].min()
    # close in, a tall drop would leave the frame: the site camera drops one cell
    drop = 9.0 if args.camera == "site" else max(9.0, span_z * 0.35)
    settle = getattr(args, "placement", "drop") == "settle"
    if settle:
        drop = qcfx.SETTLE_DROP
        fx = qcfx.effects(frames, qcfilm.unit_boxes(split),
                          colours or [qcfx.CREAM] * len(split.units), [u.kind for u in split.units], args.fps)
    boxes = [unit_box(u) for u in split.units]
    azs, targets, radii, pitches, wide_r = camera_path(frames, total, args, boxes, target, radius,
                                      (hull.min(axis=0), hull.max(axis=0)), drop)
    track = finale_track(frames, total, args)
    hook = sum(1 for f in frames if f["phase"] == "hook")
    dissolve = len(frames) - total
    t_of = [i if i < hook else i - dissolve for i in range(len(frames))]
    nb_rise, ghost_tops = [], []
    if town is not None:
        pts = np.concatenate([hull, town_points(town)])
        held = [azs[i] for i in range(len(frames)) if track[t_of[i]]["z"] > 0.999]
        held = held or [azs[-1]]
        mid_t = (pts.min(axis=0) + pts.max(axis=0)) / 2
        t_look, t_r = frame_fit(pts, mid_t, held[::3] + held[-1:], TOWN_PITCH, args.lens)
        for i in range(len(frames)):
            z = track[t_of[i]]["z"]
            if z <= 0:
                continue
            targets[i] = targets[i] + z * (t_look - targets[i])
            radii[i] = math.exp(math.log(radii[i]) + z * (math.log(t_r) - math.log(radii[i])))
            pitches[i] = pitches[i] + z * (TOWN_PITCH - pitches[i])
        # neighbours rise out of the ground nearest first as the camera pulls out
        c0 = np.array([(hull[:, 0].min() + hull[:, 0].max()) / 2, (hull[:, 1].min() + hull[:, 1].max()) / 2])
        dist = [math.hypot(nb["centre"][0] - c0[0], -nb["centre"][1] - c0[1]) for nb in town["neighbours"]]
        far = max(dist, default=1.0) or 1.0
        nb_rise = [d / far for d in dist]
        ghost_tops = [((g["lo"][0] + g["hi"][0]) / 2, -(g["lo"][2] + g["hi"][2]) / 2, g["hi"][1] + 3)
                      for g in town["ghosts"]]
    n_units = len(split.units)
    plan_frames = []
    for i, f in enumerate(frames):
        a = math.radians(azs[i])
        eye = targets[i] + radii[i] * _back(azs[i], pitches[i])
        m = f["moving"]
        gone = set(f.get("gone", ()))
        visible = [u for u in range(f["visible"]) if u not in gone]
        lifts = [[u, dz] for u, dz in f.get("lifts", {}).items()]
        tr = track[t_of[i]]
        for k, r in enumerate(nb_rise):
            rise = _smooth((tr["z"] - 0.1 - 0.5 * r) / 0.4)
            if rise > 0:
                visible.append(n_units + k)
                if rise < 1:
                    lifts.append([n_units + k, round(-(1 - rise) * (town["neighbours"][k]["height"] + 2), 3)])
        pf = dict(path=os.path.join(frames_dir, f"f{i:05d}.png"),
                  visible=visible, moving=m, drop=drop * f["drop"], lifts=lifts,
                  cage=m if f.get("cage") and not args.no_cage and not settle else None,
                  eye=eye.tolist(), look=targets[i].tolist(), samples=args.samples, sun_az=a)
        if settle:
            pf.update(fx[i])
            if args.no_cage:
                pf["glow"] = []
        if ghost_tops:
            pf["ghost"] = [round(tr["vote"] * (1.0 if g == tr["hl"] else 0.35), 3) for g in range(len(ghost_tops))]
            pf["ghost_tops"] = [[float(v) for v in project(eye, targets[i], p, args.lens)] for p in ghost_tops]
        plan_frames.append(pf)
    return dict(frames=plan_frames, resolution=[round(W * scale), round(H * scale)], noise=args.noise,
                lens=args.lens, transparent_bounces=args.transparent_bounces,
                diffuse_bounces=args.diffuse_bounces,
                time=args.time, lamp=args.lamp, exposure=args.exposure, ground=args.ground,
                look="AgX - Medium High Contrast", camera_radius=radius, wide_radius=wide_r,
                camera_azimuth=math.radians(az0), drop=drop,
                glow_colour=list(qcfx.GLOW), mote_colour=list(qcfx.MOTE),
                ghosts=[[[*map(float, a), *map(float, b)] for a, b in (mc_box(lo, hi) for lo, hi in g["cells"])]
                        for g in town["ghosts"]] if town else [],
                ghost_colour=[0.3, 0.72, 1.0])


def label_track(frames, total, shown, fps):
    """-> per output frame [(text, alpha)]: what is going up, held at least LABEL_MIN seconds,
    the old label fading out before the new one fades in. shown: per step, the qcsemantic Tag
    the audience reads (None: no label)."""
    hook = sum(1 for f in frames if f["phase"] == "hook")
    dissolve = len(frames) - total
    text = [None] * total
    last = None
    for i, f in enumerate(frames):
        t = i if i < hook else i - dissolve
        if f["phase"] == "build":
            tag = shown[f["moving"]] if shown else None
            last = tag.label() if tag else None
            text[t] = last or None
        elif f["phase"] == "finale" and t < total:
            text[t] = None
    runs = []                                   # [start, end, text]
    for t, x in enumerate(text):
        if runs and runs[-1][2] == x:
            runs[-1][1] = t + 1
        else:
            runs.append([t, t + 1, x])
    least = round(LABEL_MIN * fps)
    merged = []
    for r in runs:
        if merged and r[2] is not None and merged[-1][2] is not None and r[1] - r[0] < least:
            merged[-1][1] = r[1]                # too short to read: the last label holds
        elif merged and merged[-1][2] == r[2]:
            merged[-1][1] = r[1]
        else:
            merged.append(list(r))
    out = [[] for _ in range(total)]
    for n, (a, b, x) in enumerate(merged):
        if x is None:
            continue
        fade_in = n > 0 and merged[n - 1][2] is not None
        for t in range(a, b):
            alpha = 1.0
            if fade_in:
                alpha = min(1.0, max(0.0, (t - a - LABEL_FADE + 1) / LABEL_FADE))
            else:
                alpha = min(1.0, (t - a + 1) / LABEL_FADE)
            nxt = merged[n + 1][2] if n + 1 < len(merged) else None
            if nxt is None:                     # the end of the build: fade out
                alpha = min(alpha, (b - t) / LABEL_FADE)
            out[t].append((x, alpha))
        if fade_in:                             # the previous label fades over this one's start
            prev = merged[n - 1][2]
            for t in range(a, min(b, a + LABEL_FADE)):
                out[t].append((prev, 1 - (t - a + 1) / LABEL_FADE))
    return out


class Overlay:
    """Title on the hook; afterwards one big number, its word and a bar. Nothing else."""

    def __init__(self, title, town=None, vote=None):
        """town: (name, number) for the pull-back's caption; vote: (A, B) what the candidates are."""
        self.title = title
        self.town = town
        self.vote = vote
        self.ftown = font(84)
        self.fq = font(66)
        self.fopt = font(42, bold=False)
        self.fcall = font(50)
        self.fletter = font(96)
        self.fnum = font(132)
        self.fword = font(46)
        self.ftitle = font(92)
        self.fsub = font(50)
        self.flabel = font(44, bold=False)

    def _text(self, layer, y, text, fnt, fill=(255, 255, 255, 255)):
        d = ImageDraw.Draw(layer)
        w = d.textlength(text, font=fnt)
        d.text(((W - w) / 2, y), text, font=fnt, fill=fill)

    def _wrap(self, text, fnt, width):
        d = ImageDraw.Draw(Image.new("L", (1, 1)))
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if d.textlength(trial, font=fnt) <= width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        return lines + [line] if line else lines

    def _title(self, im):
        y = 250
        for line in self._wrap(self.title, self.ftitle, W - 160):
            self._text(im, y, line, self.ftitle)
            y += 108
        self._text(im, y + 12, "watch it build", self.fsub)

    def _counter(self, im, placed, total):
        d = ImageDraw.Draw(im)
        self._text(im, 235, f"{int(round(placed)):,}", self.fnum)
        self._text(im, 385, "blocks", self.fword)
        x0, x1, y0 = 240, W - 240, 462
        d.rounded_rectangle((x0, y0, x1, y0 + 12), 6, fill=(255, 255, 255, 70))
        done = x0 + (x1 - x0) * min(1.0, placed / total)
        if done > x0 + 12:
            d.rounded_rectangle((x0, y0, done, y0 + 12), 6, fill=(255, 255, 255, 240))

    def _label(self, im, labels, share):
        for text, alpha in labels:
            a = alpha * share
            if a <= 0.01:
                continue
            layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            self._text(layer, 500, text, self.flabel, fill=(255, 255, 255, 235))
            layer.putalpha(layer.getchannel("A").point(lambda v: int(v * a)))
            im.alpha_composite(layer)

    def _card(self, card):
        """The finale's town caption and question card, over a transparent layer."""
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if self.town and card["town"] > 0.01:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            self._text(lay, 240, self.town[0], self.ftown)
            self._text(lay, 345, f"building {self.town[1]} of the town", self.fsub)
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * card["town"])))
            im.alpha_composite(lay)
        if self.vote and card["vote"] > 0.01:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            self._text(lay, 235, "What goes next door?", self.fq)
            self._text(lay, 330, f"A: {self.vote[0]}     B: {self.vote[1]}", self.fopt)
            self._text(lay, 395, "comment A or B", self.fcall, fill=(255, 226, 140, 255))
            d = ImageDraw.Draw(lay)
            for g, (x, y) in enumerate(spread_labels(card.get("tops") or [])):
                lit = g == card["hl"]
                letter = "AB"[g]
                w = d.textlength(letter, font=self.fletter)
                d.text((x - w / 2, y - 110), letter, font=self.fletter,
                       fill=(255, 255, 255, 255 if lit else 130))
            lay.putalpha(lay.getchannel("A").point(lambda v: int(v * card["vote"])))
            im.alpha_composite(lay)
        return im

    def layer(self, placed, total, alpha=1.0, title=0.0, labels=(), card=None):
        """title: the title's share while it crossfades into the counter (1 = title only).
        labels: [(text, alpha)] under the counter's bar, shown as the counter is.
        card: finale_track's entry (+ tops: the candidates' screen points) for the town and vote."""
        if placed is None:
            title = 1.0
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        if title >= 1.0:
            self._title(im)
        elif title <= 0.0:
            self._counter(im, placed, total)
            self._label(im, labels, 1.0)
        else:
            a, b = Image.new("RGBA", (W, H), (0, 0, 0, 0)), Image.new("RGBA", (W, H), (0, 0, 0, 0))
            self._title(a)
            self._counter(b, placed, total)
            self._label(b, labels, 1.0)
            a.putalpha(a.getchannel("A").point(lambda v: int(v * title)))
            b.putalpha(b.getchannel("A").point(lambda v: int(v * (1 - title))))
            im = Image.alpha_composite(a, b)
        if card and max(card["town"], card["vote"]) > 0.01:
            keep = 1 - max(card["town"], card["vote"])
            im.putalpha(im.getchannel("A").point(lambda v: int(v * keep)))
            im.alpha_composite(self._card(card))
        shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        shadow.putalpha(im.getchannel("A"))
        tight = shadow.filter(ImageFilter.GaussianBlur(3))     # pale sky: a close edge and a soft halo
        soft = shadow.filter(ImageFilter.GaussianBlur(14))
        out = Image.alpha_composite(Image.alpha_composite(soft, tight), im)
        if alpha < 1.0:
            out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
        return out


def title_share(i, hook, hold, fade):
    """Output frame i -> how much of the title shows (the counter shows the rest)."""
    if i < hook:
        return 1.0
    if fade <= 0:
        return 1.0 if i < hook + hold else 0.0
    return min(1.0, max(0.0, (hook + hold + fade - i) / fade))


def assemble_frame(frames, plan, mapping_item, overlay, total_blocks, title=0.0, labels=(), card=None):
    a, b, share = mapping_item
    im = Image.open(plan["frames"][a]["path"]).convert("RGB")
    if b is not None:
        im = Image.blend(im, Image.open(plan["frames"][b]["path"]).convert("RGB"), share)
    if im.size != (W, H):                         # rendered below 1080x1920: overlay stays full size
        im = im.resize((W, H), Image.LANCZOS)
    f = frames[b if b is not None and share > 0.5 else a]
    im = im.convert("RGBA")
    if card is not None:
        card = dict(card, tops=plan["frames"][a].get("ghost_tops"))
    im.alpha_composite(overlay.layer(f["placed"], total_blocks, title=title, labels=labels, card=card))
    return im.convert("RGB")


DONE_DELAY = qcaudio.DONE_DELAY


def rewind_s(args):
    return args.rewind if getattr(args, "open", "hero") == "rewind" else 0.0


def melody_regions(placed, order, tags, dark_keys=()):
    """--melody regions: per placed unit, (region, motif, dark) for qcaudio.phrases. A unit of a
    puzzle shape is that shape's; repeated shapes share a motif (a chessboard colour, a tetromino
    kind, a suite of boxes), as they share a tint group; dark: its tint group got another texture.
    Units outside the shapes (bridges; every unit under --order semantic) are their building's."""
    shapes = getattr(order, "shapes", None) or []
    shape_n = {c: n for n, (_, cells, _) in enumerate(shapes) for c in cells}
    group_of = {c: key for key, cells in (tint_keys(order) if shapes else {}).items() for c in cells}
    out = []
    for u in placed:
        n = shape_n.get(u.cell)
        if n is None:
            g = getattr(tags.get(u.cell), "group", None)
            out.append((None, None, False) if g is None else (("group", g), ("group", g), False))
            continue
        m = shapes[n][2]
        motif = (group_of[u.cell] if m["cut"] in ("chessboard", "tetris") else ("suite", m["suite"])) if m else ("shape", n)
        out.append((("shape", n), motif, group_of.get(u.cell) in dark_keys))
    return out


def region_heights(placed, regions):
    """{region: mean storey (cell y) of its placed units}, for --melody traits' register."""
    ys = collections.defaultdict(list)
    for u, (r, _, _) in zip(placed, regions):
        if r is not None:
            ys[r].append(u.cell[1])
    return {r: sum(v) / len(v) for r, v in ys.items()}


def woven_regions(placed, regions, tags):
    """Regions of streets, canals and yards (no building's): --melody traits gives them no
    register of their own, they follow the shape they are woven in for."""
    flat = collections.defaultdict(lambda: True)
    for u, (r, _, _) in zip(placed, regions):
        if r is not None:
            t = tags.get(u.cell)
            flat[r] = flat[r] and (u.kind == "road" or (t is not None and t.kind != "building"))
    return {r for r, f in flat.items() if f}


def write_sound(landings, total, fps, wav, voices=None, rewind=0.0, midis=None, gains=None):
    """One note as each piece lands, voiced by its material (voices: per landing, one qcsfx
    voice; None = the wooden tok), its pitch rising gently (midis: per landing, its pitch from
    qcaudio.phrases; None = the even climb); a short chime once the build is done.
    rewind: seconds of the rewind open, which plays the climb backwards, quick and soft."""
    times = [land["frame"] / fps for land in landings]
    done = times[-1] + DONE_DELAY if times else None
    back = list(np.linspace(0.04, rewind - 0.08, qcaudio.REWIND_NOTES)) if rewind > 0.2 else None
    qcaudio.write_wav(wav, qcaudio.score(total / fps + 0.05, times, done, voices=voices, rewind=back,
                                                midis=midis, gains=gains))


def view_report(split, plan, frames, args, see_through=()):
    """How well the camera shows each placement, measured on the plan (no render):
    in frame: the unit's box, at rest and while it falls, inside the safe frame;
    visible: the share of its sampled blocks with a clear line to the eye past earlier units
    (except the steps in `see_through`, which do not block: --stages real's frameworks).
    A split with `stage_steps` (--stages real) also gets `hidden_past_frames`: the count with
    the frameworks' thin posts and beams not counted as cover."""
    pf = plan["frames"]
    half_w = 18.0 / args.lens
    half_h = half_w * H / W * (SAFE_BUILD[1] - SAFE_BUILD[0])
    boxes = [unit_box(u) for u in split.units]

    def fits(pts, eye, look):
        fwd = np.asarray(look) - eye
        fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, (0, 0, 1))
        right /= np.linalg.norm(right)
        up = np.cross(right, fwd)
        d = pts - eye
        depth = d @ fwd
        return bool(np.all(depth > 0) and np.all(np.abs(d @ right) / depth <= half_w * 1.001)
                    and np.all(np.abs(d @ up) / depth <= half_h * 1.001))

    in_frame = [True] * len(split.units)
    landing = {}
    for i, f in enumerate(frames):
        m = f["moving"]
        if m is None:
            continue
        eye = np.asarray(pf[i]["eye"])
        lo, hi = boxes[m]
        pts = _corners(lo, hi) + (0, 0, pf[i]["drop"])
        if not fits(pts, eye, pf[i]["look"]):
            in_frame[m] = False
        if f["drop"] == 0.0 and m not in landing:
            landing[m] = i
    # occlusion, in Minecraft coordinates, on an occupancy grid filled unit by unit
    allb = np.asarray([p for u in split.units for p in u.blocks])
    lo = allb.min(axis=0) - 1
    shape = allb.max(axis=0) - lo + 2
    grid = np.zeros(shape, bool)
    rng = np.random.default_rng(3)
    vis = []
    for s, u in enumerate(split.units):
        b = np.asarray(u.blocks)
        i = landing.get(s)
        if i is not None:
            e = np.asarray(pf[i]["eye"])
            eye = np.array([e[0], e[2], -e[1]])                    # Blender -> Minecraft
            pick = b[rng.choice(len(b), min(24, len(b)), replace=False)] + 0.5
            d = eye - pick
            d /= np.linalg.norm(d, axis=1)[:, None]
            steps = np.arange(1.2, float(np.linalg.norm(shape)), 0.35)
            pts = np.floor(pick[:, None, :] + d[:, None, :] * steps[None, :, None]).astype(int) - lo
            ok = np.all((pts >= 0) & (pts < shape), axis=2)
            pts = np.where(ok[..., None], pts, 0)
            hit = grid[pts[..., 0], pts[..., 1], pts[..., 2]] & ok
            vis.append(float((~hit.any(axis=1)).mean()))
        if s not in see_through:
            grid[tuple((b - lo).T)] = True
    vis = np.array(vis)
    if getattr(split, "stage_steps", None) and not see_through:
        a, b, _ = split.stage_steps
        past = view_report(split, plan, frames, args, see_through=set(range(a, a + b)))
        extra = dict(hidden_past_frames=past["hidden_steps"])
    else:
        extra = {}
    return dict(in_frame=sum(in_frame) / len(in_frame), out_of_frame=[s for s, ok in enumerate(in_frame) if not ok],
                visible_mean=float(vis.mean()) if len(vis) else 1.0,
                hidden_steps=int((vis < 0.5).sum()), steps=len(vis), **extra)


def make_terrain(split, plan, frames, args, name, ground_z, town=None):
    """The land around the site (qcterrain.py) and how it sits with the camera plan.
    -> (Terrain, report): the report's `clearance` is the camera's least height over the land,
    `blocked` how many sight lines to the plot's corners, its centre and the falling piece the
    land cuts (it must be 0: the slope cap is there for it)."""
    kind = qcterrain.DEFAULT[args.ground] if args.terrain == "auto" else args.terrain
    b = np.asarray([qcfilm.to_blender(p) for u in split.units for p in u.blocks])
    lo, hi = (b + (0, -1, 0)).min(axis=0), (b + (1, 0, 1)).max(axis=0)
    radius = plan["camera_radius"]            # the land's scale stays the build's: only the flat grows
    if town is not None and (town["neighbours"] or town["ghosts"]):   # the whole town stands on the flat
        pts = np.concatenate([np.stack([lo, hi]), town_points(town)])
        lo, hi = pts.min(axis=0), pts.max(axis=0)
    terrain = qcterrain.Terrain(lo, hi, radius, kind, name, qcterrain.SUN_ELEV[args.time])
    plot = [(x, y, ground_z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])]
    plot.append(((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, ground_z))
    boxes = [unit_box(u) for u in split.units]
    eyes, sites = [], []
    for i in range(0, len(frames), 4):
        m = frames[i]["moving"]
        eyes.append(plan["frames"][i]["eye"])
        sites.append(plot + ([((boxes[m][0] + boxes[m][1]) / 2).tolist()] if m is not None else []))
    rep_ = terrain.report(eyes, sites, ground_z)
    return terrain, dict(rep_, kind=kind)


def swap_sound(mp4, wav):
    """Put a new soundtrack on a finished video; the picture is copied, not re-encoded."""
    tmp = mp4 + ".part.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", mp4, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest",
                    "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, mp4)


NVIDIA_EGL = "/usr/share/glvnd/egl_vendor.d/10_nvidia.json"


def gpu_env(engine):
    """EEVEE draws with OpenGL: headless, it takes the first EGL device, the Intel iGPU here
    (the dGPU is opt-in, see prime-run). Point GLVND at NVIDIA's EGL so it renders on the 2060.
    Cycles finds the card through OptiX/CUDA and needs nothing."""
    env = dict(os.environ)
    if engine == "eevee":
        env.update(__NV_PRIME_RENDER_OFFLOAD="1", __GLX_VENDOR_LIBRARY_NAME="nvidia",
                   VK_LOADER_DRIVERS_SELECT="*nvidia*")
        if os.path.exists(NVIDIA_EGL):
            env["__EGL_VENDOR_LIBRARY_FILENAMES"] = NVIDIA_EGL
    return env


def refuse_on_battery(args, root=qcpower.ROOT):
    """Before a render starts: on battery, stop unless --on-battery (a batch takes hours)."""
    if args.on_battery or not qcpower.on_battery(root):
        return
    sys.exit(f"qcshorts: on battery power ({qcpower.describe(root)}); not starting a render. "
             f"Plug in the charger, or pass --on-battery to render anyway.")


def run_blender(bundle, plan_path, log, engine="cycles", guard=True, power_root=qcpower.ROOT):
    """Render in Blender. With guard, the power is checked about every 30 s (qcpower.Watch): if the
    charger is pulled, Blender stops before its next frame, the frames so far are kept, and this
    exits so that a rerun on AC resumes."""
    blender = shutil.which("blender")
    if not blender:
        sys.exit("qcshorts: blender is not on PATH")
    stop_file = os.path.join(os.path.dirname(plan_path), "STOP_ON_BATTERY")
    env = gpu_env(engine)
    env[qcpower.STOP_ENV] = stop_file
    with open(log, "w") as lf, (qcpower.Watch(stop_file, power_root) if guard else _NoWatch()) as watch:
        proc = subprocess.Popen([blender, "-b", "--factory-startup", "--python-exit-code", "1", "--python",
                                 os.path.join(HERE, "bl_render.py"), "--", bundle, plan_path],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        last = ""
        for line in proc.stdout:
            lf.write(line)
            if line.startswith("[qcfilm]"):
                last = line[9:].rstrip()
                if "frame " not in last or last.split("/")[0].endswith("0"):
                    print(" ", last, flush=True)
        if proc.wait():
            sys.exit(f"qcshorts: blender failed; see {log}")
        if watch.tripped:
            print(" ", last, flush=True)
            sys.exit("qcshorts: the charger was pulled, so the render stopped between frames; the frames "
                     "so far are kept. Rerun the same command on AC to resume (or pass --on-battery).")
    print(" ", last, flush=True)


class _NoWatch:
    tripped = False

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", help="a schematic name, .schem, .nbt, build script .py or .qcplan.json "
                                   "(a plan file, e.g. a lot designed in QCCore: Export plan file)")
    ap.add_argument("--title", required=True, help="what the audience reads, not the file name")
    ap.add_argument("--name")
    ap.add_argument("--lattice")
    ap.add_argument("--func", default="build")
    ap.add_argument("--order", choices=("shapes", "semantic", "weave", "building", "storey"), default="shapes",
                    help="shapes (default from batch 7, user-confirmed 2026-11-28): the build as more than 15 geometric "
                         "shapes each raised its own way, with jitter and swaps, never floating (qcshapes.py); "
                         "semantic: a builder's order, one structure at a time (qcsemantic.py; batches 3-6); "
                         "weave: round 1's; building: every road first (batches 1-2)")
    ap.add_argument("--swaps", choices=sorted(qcshapes.SWAPS), default="wide",
                    help="--order shapes: wide (batch 7: within 5 steps, chance 0.6) or capped (batch 8 "
                         "proposal #122: within 4 steps, chance 0.3, at most 2 between any two shapes)")
    ap.add_argument("--cuts", choices=list(qcshapes.CUTS), default="six",
                    help="--order shapes: six (batch 7's templates) or nine (batch 8 proposal #123: plus tetris, "
                         "chessboard and boxes, cuts into copies of one shape built one after another); "
                         "tetris, chessboard or boxes force that cut wherever it fits (review clips)")
    ap.add_argument("--stages", choices=("puzzle", "real"), default="puzzle",
                    help="--order shapes: puzzle (batch 7) or real (batch 8 proposal #124: the ground storey and "
                         "foundations of every structure, then the frames above, then walls, floors and roofs, "
                         "each stage shape by shape)")
    ap.add_argument("--tint", choices=("none", "regions"), default="none",
                    help="--order shapes: regions (batch 8 proposal #125) gives about a third of the shapes a near "
                         "colour of their main fill blocks (frameworks, glass and trim never), films it, and writes "
                         "<name>_tinted.schem beside the original so the paste matches the video")
    ap.add_argument("--repeat-camera", choices=("none", "high"), default="none",
                    help="camera proposal for --cuts (batch 8, #123; off by default): high raises the site camera "
                         "to --repeat-pitch while a repeat cut's copies go up, so they read from above")
    ap.add_argument("--repeat-pitch", type=float, default=65.0,
                    help="--repeat-camera high: the pitch the crane rises to over the copies")
    ap.add_argument("--shapes-tries", type=int, default=8,
                    help="--order shapes: seeds tried, the one with the fewest hidden placements kept")
    ap.add_argument("--shape-order", choices=("spread", "far"), default="spread",
                    help="spread: each new shape stands clear of what is up and away from the last one, "
                         "so shapes rise as islands and the later ones lock in between (user, 2026-12-21: "
                         "\"the shapes need to be more independent\"); far: the shape farthest from the camera "
                         "next (batches 7-9's first two)")
    ap.add_argument("--beat", type=float, default=0.25,
                    help="seconds the film rests on each finished shape (4 s in all at most; 0: none)")
    ap.add_argument("--max-seconds", type=float, default=59.0,
                    help="the longest the Short may be (user, 2026-12-21: \"should not exceed one minute\"): "
                         "neighbouring units of a shape land together until it fits; 0: no limit")
    ap.add_argument("--camera", choices=("site", "orbit"), default="site",
                    help="site (default): the orbit's centre glides to each placement and holds closer; "
                         "orbit: the fixed turntable of batches 1-2")
    ap.add_argument("--zoom", type=float, default=0.6, help="site camera: distance share of the whole-build view")
    ap.add_argument("--site-pitch", type=float, default=50.0,
                    help="site camera: the steepest it tilts while holding its height")
    ap.add_argument("--follow", type=float, default=0.5,
                    help="site camera: seconds of smoothing on the glide between sites")
    ap.add_argument("--framing", choices=("tight", "loose"), default="tight",
                    help="the whole-build view of the opening and the ending. tight (default): as near as "
                         "the safe zone allows; loose: batches 1-3, fitted for a full turn")
    ap.add_argument("--no-labels", action="store_true", help="no label of what is going up")
    ap.add_argument("--sound", choices=("varied", "materials", "tok"), default="varied",
                    help="varied (default): each piece sounds what it is made of, and a material that is "
                         "most of the build is divided by windows, building, storey and wing "
                         "(qcsfx.allocate); materials: by material alone (batch 3); "
                         "tok: the one wooden tok of batches 1-2")
    ap.add_argument("--melody", choices=("climb", "regions", "traits"), default="traits",
                    help="traits (default from batch 8, #148): see below; climb (batches 1-7): the pitch rises "
                         "evenly, a fifth over the build; regions (proposal, "
                         "journal 2026-12-08): each shape (else building) plays its own short pentatonic phrase, "
                         "closing on its home note as it completes, homes still climbing; repeated shapes share "
                         "a phrase a step higher each copy; a --tint region sits a step lower (qcaudio.phrases); "
                         "traits (T76, confirmed #148): regions with stronger per-shape traits: a register by its height "
                         "on the build (a --tint region lower again), its own contour and loudness, its first note "
                         "accented (qcaudio.trait_phrases)")
    ap.add_argument("--time", choices=("golden", "noon", "dusk"), default="golden")
    ap.add_argument("--ground", choices=("paving", "grass", "sand"), default="paving")
    ap.add_argument("--terrain", choices=("auto", "hills", "dunes", "none"), default="auto",
                    help="the land around the site, which itself stays flat (qcterrain.py). auto (default): "
                         "hills on grass and paving, dunes on sand; none: the endless plain of batches 1-3")
    ap.add_argument("--yaw", choices=sorted(qcfilm.YAW_AZIMUTH), default="SE")
    ap.add_argument("--start-turn", type=float, default=0.0, help="degrees before --yaw to open on")
    ap.add_argument("--turn", type=float, default=360.0, help="degrees of orbit over the video")
    ap.add_argument("--pitch", type=float, default=16.0)
    ap.add_argument("--lens", type=float, default=55.0)
    ap.add_argument("--lamp", type=float)
    ap.add_argument("--exposure", type=float, default=0.0)
    ap.add_argument("--samples", type=int, default=24)   # denoised; 64 looks the same at 1.7x the cost
    ap.add_argument("--noise", type=float, default=0.03)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--hook", type=float, default=1.6, help="seconds on the finished building")
    ap.add_argument("--dissolve", type=float, default=0.4)
    ap.add_argument("--build", type=float, help="seconds of construction (default: from the steps)")
    ap.add_argument("--finale", type=float, default=6.0)
    ap.add_argument("--placement", choices=("settle", "drop"), default="settle",
                    help="settle (default): each unit is lowered 3 blocks and set down softly, with a puff of "
                         "dust in its material's colour, a few rising motes of light and a warm outline that "
                         "fades after the landing (qcfx.py); drop: the 9-block drop in a blue frame of batches 1-3")
    ap.add_argument("--fall", type=int, help="frames a unit takes to land (default 10 settle, 8 drop)")
    ap.add_argument("--no-cage", action="store_true", help="no outline round the cell being placed")
    ap.add_argument("--title-hold", type=float, default=2.0,
                    help="seconds the title stays into the build before crossfading to the counter")
    ap.add_argument("--prelay", type=float, default=0.5,
                    help="share of the ground-level road cells already laid when the build starts, picked "
                         "at random (default 0.5; 0: the empty plot of batches 1-3)")
    ap.add_argument("--open", choices=("hero", "rewind"), default="rewind",
                    help="rewind (default from batch 4, user-confirmed 2026-11-18, round 5): the finished build "
                         "takes itself apart in --rewind seconds, last piece first, and the build starts "
                         "(SHORTS_IDEAS #1); hero: the finished build, a dissolve, the plot (batches 1-3)")
    ap.add_argument("--rewind", type=float, default=1.2, help="seconds of the rewind open")
    ap.add_argument("--town", default=DEFAULT_TOWN,
                    help="a town plan: the finale pulls back to the town, the earlier builds rising round this "
                         "lot, 'building N of the town' (#10; default blender/town.json from batch 4, "
                         "user-confirmed 2026-11-18, round 5; 'none': no town, as batches 1-3)")
    ap.add_argument("--vote", nargs=2, metavar=("A", "B"),
                    help="the last seconds ask what goes next door, A or B, with both as ghosts on the next "
                         "lots (#12), e.g. --vote 'a clock tower' 'a market hall'")
    ap.add_argument("--vote-shapes", nargs=2, metavar=("A", "B"),
                    help="the ghosts' massing in QC cells, x by z by up (default: 5x5x8 for a tower-like "
                         "name, else 10x8x3: about a build's size)")
    ap.add_argument("--votes",
                    help="a vote file: take this build's two candidates and their shapes from its latest round "
                         "(instead of --vote / --vote-shapes). Default blender/votes.json from batch 4 "
                         "(user-confirmed 2026-11-18, round 5), where a build with no candidates simply gets "
                         "no vote; a file named here must have them. 'none': no vote, as batches 1-3")
    ap.add_argument("--clip", help="A:B seconds: render only this part as a low-res review clip")
    ap.add_argument("--scale", type=float,
                    help="render resolution share, upscaled (Lanczos) to 1080x1920 under the full-size overlay "
                         "(default 0.75; clips 0.4; 1: the full-resolution render of batches 1-3)")
    ap.add_argument("--transparent-bounces", type=int, default=12,
                    help="Cycles transparent bounces (default 12; 48: batches 1-3)")
    ap.add_argument("--diffuse-bounces", type=int, default=3,
                    help="Cycles diffuse bounces (default 3; 4: batches 1-3)")
    ap.add_argument("--engine", choices=("cycles", "eevee"), default="eevee",
                    help="eevee (default from batch 5): raster on the GPU, ~1.8x cheaper than Cycles; "
                         "cycles: path traced, the look of batches 1-4")
    ap.add_argument("--preview", type=int, help="render this many evenly spaced frames, make a sheet, stop")
    ap.add_argument("--covers-only", action="store_true",
                    help="render only the four whole-building cover stills, before or without the video")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--on-battery", action="store_true",
                    help="render on battery power anyway: without it a render will not start on battery and "
                         "stops between frames (kept, so a rerun resumes) if the charger is pulled")
    ap.add_argument("--audio-only", action="store_true",
                    help="write only the soundtrack, audio.wav in --out, to listen to; no render, no video")
    ap.add_argument("--sound-only", action="store_true",
                    help="re-make only the soundtrack of the finished video, no render")
    ap.add_argument("--out")
    args = ap.parse_args(argv)
    if args.fall is None:
        args.fall = 10 if args.placement == "settle" else 8

    stem, blocks, stack = qcfilm.load_blocks(args.source, args.func)
    name = args.name or stem
    if args.town == "none":
        args.town = None
    if args.covers_only and args.vote:      # the stills show the build alone; the vote keeps the timeline
        args.town = None
    if args.votes is None and not args.vote and os.path.exists(DEFAULT_VOTES):
        try:                                # the default file: a build it doesn't list gets no vote
            args.vote, args.vote_shapes = votes_for(DEFAULT_VOTES, name, args.vote_shapes)
        except SystemExit:
            print(f"  vote: none ({name} has no candidates in blender/votes.json)")
    elif args.votes not in (None, "none") and not args.vote:    # before the timeline: the vote sets the finale's length
        args.vote, args.vote_shapes = votes_for(args.votes, name, args.vote_shapes)
    out = os.path.abspath(args.out or os.path.join(qcfilm.ROOT, "out", "shorts", name))
    lattice = tuple(int(v) for v in args.lattice.split(",")) if args.lattice else None
    meaning = qcsemantic.plan_owners(args.source, blocks)
    rooms = meaning.get("rooms") if meaning else None      # hollows' floors and ceilings (T61)
    first = qcsplit.split(blocks, lattice=lattice, yaw=args.yaw, rooms=rooms,
                          order="weave" if args.order in ("semantic", "shapes") else args.order)
    tags = qcsemantic.tag_units(first, blocks, meaning)
    if args.order in ("semantic", "shapes"):
        # the order looks from where the camera will be: the same timeline, the same steps
        f0, hook0, dis0, total0, _, _ = timeline(first, args)
        build0 = sum(1 for f in f0 if f["phase"] == "build")
        az0 = qcfilm.YAW_AZIMUTH[args.yaw] - args.start_turn

        def view(progress):
            t = hook0 + round(0.25 * args.fps) + progress * build0    # output time
            return qcsemantic.view_dir(az0 + args.turn * t / total0)
        story = meaning.get("first", ()) if meaning else ()
        if args.order == "shapes":
            # a script's BUILD_ORDER is semantic's story, not the puzzle's. A puzzle can leave a
            # shape to fill in behind finished ones, so a few seeds of the build's name are tried
            # and the one the camera sees best is kept (the build phase's camera: no town needed)
            # batch 8 (T72): with any of its flags, jitter keeps every shape whole; --cuts nine keeps
            # only seeds with a repeat cut (more are tried until one has); --stages real ranks
            # seeds by what stays hidden behind walls, not behind the frameworks' thin beams
            whole = batch8_flags(args)
            need_repeat = args.cuts == "nine"
            tried = []

            def make(k):
                return qcshapes.shapes_order(tags, view, name if k == 0 else f"{name}#{k}",
                                             cuts=args.cuts, stages=args.stages, whole=whole,
                                             spread=args.shape_order == "spread",
                                             **qcshapes.SWAPS[args.swaps])
            seeds = []
            if args.shape_order == "spread":
                # the order alone is cheap, the camera pass is not: the seeds whose shapes stand
                # apart best (more than 15 of them; with --cuts nine, one with a repeat cut) are
                # the only ones the camera looks at
                cells = {k: [u.cell for u in first.units if u.kind == k] for k in ("enclosed", "road", "misc")}
                pool = []
                for k in range(SPREAD_SEEDS):
                    o = make(k)
                    o(cells["enclosed"], cells["road"], cells["misc"], args.yaw)
                    a = o.stats["apart"]
                    pool.append((bool(o.stats["repeats"]) or not need_repeat, o.stats["pieces"] > 15,
                                 qcshapes.apart_score(a), -k, o))
                pool.sort(key=lambda t: t[:4], reverse=True)
                pool = [t for t in pool if t[:2] == pool[0][:2]][:max(1, args.shapes_tries)]
                seeds, seed_no = [t[4] for t in pool], [-t[3] for t in pool]
                need_repeat = need_repeat and pool[0][0]
            k = 0
            while k < (len(seeds) or max(1, args.shapes_tries)) or (not seeds and need_repeat and k < 4 * max(1, args.shapes_tries)
                                                     and not any(t[0] for t in tried)):
                order = seeds[k] if seeds else make(k)
                cand = qcshapes.restage(qcsplit.split(blocks, lattice=lattice, yaw=args.yaw, rooms=rooms,
                                                      order=order), order.stage3, order.shape_of)
                pre_, _ = set_steps(cand, args, order, tags, name)   # reorders the units: steps after it
                fr_, _, _, tot_, _, _ = timeline(cand, args, pre_)
                rep_ = view_report(cand, build_plan(cand, fr_, tot_, args, "/nonexistent"), fr_, args)
                hidden = rep_.get("hidden_past_frames", rep_["hidden_steps"]) if args.stages == "real" \
                    else rep_["hidden_steps"]
                tried.append((bool(order.stats["repeats"]) if need_repeat else True,
                              -hidden, rep_["visible_mean"], -k, order))
                k += 1
            best = max(tried, key=lambda t: t[:4])
            order = best[4]
            if need_repeat and not best[0]:
                print(f"  cuts nine: none of {len(tried)} seeds has a tetris, chessboard or boxes cut "
                      f"(no structure fits one): kept the least hidden")
            split = qcshapes.restage(qcsplit.split(blocks, lattice=lattice, yaw=args.yaw, rooms=rooms,
                                                   order=order), order.stage3, order.shape_of)
            st = order.stats
            if seeds:
                a = st["apart"]
                print(f"  spread: seed {seed_no[-best[3]]} of {SPREAD_SEEDS}, the {len(seeds)} best looked at: "
                      f"{a['clear']:.0%} of the first half of the shapes stand clear of each other, "
                      f"{a['next']:.0%} start against the one just finished, sweep {a['sweep']:.2f} (1 = in one "
                      f"direction across the site)")
            print(f"  shapes: seed {-best[3]} of {len(tried)} (hidden steps"
                  f"{' past the frameworks' if args.stages == 'real' else ''} "
                  f"{', '.join(str(-t[1]) + ('' if t[0] else '*') for t in tried)}"
                  f"{'; * no repeat cut' if need_repeat else ''}): {st['pieces']} pieces "
                  f"(largest {st['largest']:.0%}), {st['jittered']} boundary units moved, "
                  f"{st['swaps']} swaps ({st['cross_swaps']} between shapes, at most {st['pair_swaps']} "
                  f"per pair), {st['held']} held back until they may stand")
            if args.stages == "real":
                a, b, c = split.stage_steps
                print(f"  stages real: {a} steps of ground storeys and roads, {b} framework steps (one per "
                      f"shape), {c} steps of walls, floors and roofs")
            if args.cuts != "six":
                reps = st["repeats"]
                print(f"  cuts {args.cuts}: {', '.join(st['templates']) or 'none'}; repeat cuts "
                      f"{', '.join(f'{c} x{n}' for c, n in reps) or 'none'} "
                      f"({len(order.repeat_cells)} units in copies)")
        else:
            order = qcsemantic.semantic_order(tags, view, story)
            split = qcsplit.split(blocks, lattice=lattice, yaw=args.yaw, rooms=rooms, order=order)
        tags = qcsemantic.tag_units(split, blocks, meaning)
    else:
        split = first
    tinted, chosen = {}, []
    if args.tint != "none":
        if args.order != "shapes":
            sys.exit("qcshorts: --tint regions colours the puzzle's shapes: use it with --order shapes")
        tinted, chosen = tint_regions(split, order, blocks, name)
        film_blocks, blocks = blocks, {**blocks, **tinted}
        print(f"  tint regions: {len(chosen)} of {len(tint_keys(order))} shape groups get a near colour, "
              f"{len(tinted):,} blocks change: "
              + "; ".join(", ".join(f"{a}->{b}" for a, b in m.items()) for _, m in chosen))
    pre, pairs = set_steps(split, args, order if args.order == "shapes" else None, tags, name)
    shown = qcsemantic.serving(split.units, tags)
    whole = qcsfx.mix(blocks.values())
    frames, hook, dissolve, total, landings, total_blocks = timeline(split, args, pre)
    placed = split.units[pre:]                   # one per landing
    if args.sound == "varied":
        voices = qcsfx.allocate([SimpleNamespace(shares=tags[u.cell].shares, kind=u.kind, cell=u.cell,
                                                 group=tags[u.cell].group, role=tags[u.cell].role)
                                 for u in placed], whole)
    elif args.sound == "materials":
        voices = [qcsfx.pick(tags[u.cell].shares, u.kind, whole) for u in placed]
    else:
        voices = None
    midis = gains = None
    if args.melody in ("regions", "traits"):
        regions = melody_regions(placed, order if args.order in ("semantic", "shapes") else None, tags,
                                 {key for key, _ in chosen})
        if args.melody == "traits":
            traits = qcaudio.region_traits(regions, region_heights(placed, regions),
                                           woven_regions(placed, regions, tags))
            midis, gains = qcaudio.trait_phrases(regions, traits)
            own = [t for t in traits.values() if not t.get("follow")]
            bands = collections.Counter(t["band"] for t in own)
            print(f"  melody traits: registers {dict(sorted(bands.items()))} (by height), contours "
                  f"{dict(collections.Counter(t['contour'] for t in own))}, "
                  f"{len(traits) - len(own)} woven regions follow the shape they are laid for")
        else:
            midis = qcaudio.phrases(regions)
        jumps = np.abs(np.diff(midis)) if len(midis) > 1 else np.zeros(1)
        print(f"  melody {args.melody}: {len({r for r, _, _ in regions if r is not None})} phrases "
              f"({len({m for _, m, _ in regions if m is not None})} motifs, "
              f"{len({r for r, _, d in regions if d})} darker), notes {min(midis, default=0):.0f}..{max(midis, default=0):.0f}, "
              f"{np.mean(jumps <= 5):.0%} of steps a fourth or less, widest {jumps.max():.0f} semitones")
    print(f"{name}: {total_blocks:,} blocks, {len(split.units) - pre} steps {split.counts()}, "
          f"{len(frames)} frames to render, {total / args.fps:.1f} s")
    if args.max_seconds:
        print(f"  length: at most {args.max_seconds:g} s; {pairs} pairs of neighbouring units land together, "
              f"{len(args.beats)} beats of {max(args.beats.values(), default=0) / args.fps:.2f} s after finished shapes")
        if total / args.fps > args.max_seconds + 1e-6:
            sys.exit(f"qcshorts: {total / args.fps:.1f} s is over --max-seconds {args.max_seconds:g}: "
                     f"the build has too many steps ({len(placed)}); make it smaller or raise the limit")
    if pre:
        print(f"  prelaid: {pre} of {split.counts().get('road', 0)} road cells on the plot at the start")
    print(f"  meaning: {'plan of ' + os.path.basename(meaning['script']) if meaning else 'geometry only'}; "
          f"structures: {', '.join(dict.fromkeys(t.label().split(' · ')[0] for t in shown if t and t.name))}")
    if voices:
        v = qcsfx.variety(voices)
        print(f"  sound: {v['counts']}; most used {v['top']:.0%} of notes, longest run of one voice "
              f"{v['longest_run']}, {v['changes']:.0%} of notes change voice")
    ground_z = min(p[1] for p in blocks) - 0.02
    colours = [qcfx.dust_colour(tags[u.cell].shares) for u in split.units]
    town = None
    if args.town or args.vote:
        import qctown
        tplan = qctown.load(args.town) if args.town else dict(name=None, gap=16, lots=[])
        shapes = []
        if args.vote:
            shapes = args.vote_shapes or ["5x5x8" if any(w in v.lower() for w in TALL) else "10x8x3"
                                          for v in args.vote]
        twins = []

        def lot_blocks(nm):                       # a lot filmed tinted shows its twin (town.json "tinted")
            src, note = qctown.source(tplan, nm, qcfilm.schem_dir())
            if note:
                print(f"  town: {note}")
            if src != nm:
                twins.append(nm)
            return qcfilm.load_blocks(src, "build")[1]
        town = qctown.layout(tplan, name, blocks, lot_blocks, shapes)
        if twins:
            print(f"  town: {len(twins)} lots shown tinted ({', '.join(twins)})")
        if not args.town:
            town["neighbours"] = []
        print(f"  town: {town['name'] or '(none)'}, lot {town['number']}, "
              f"{len(town['neighbours'])} neighbours, "
              f"{sum(len(nb['blocks']) for nb in town['neighbours']):,} blocks round it"
              + (f"; vote ghosts {shapes}" if shapes else ""))
    if args.dry_run:
        plan = build_plan(split, frames, total, args, "/nonexistent", colours=colours, town=town)
        if args.terrain != "none":
            _, t = make_terrain(split, plan, frames, args, name, ground_z, town)
            print(f"  terrain {t['kind']}: camera at least {t['clearance']:.0f} blocks over the land, "
                  f"{t['blocked']} of {t['lines']} sight lines to the site cut")
        rep_ = view_report(split, plan, frames, args)
        if args.framing == "tight":
            print(f"  framing tight: the build is {plan['camera_radius'] / plan['wide_radius']:.2f}x "
                  f"the size of the loose view in the opening and the ending")
        if args.repeat_camera != "none":
            reps = sorted(getattr(args, "repeat_steps", ()))
            pitches = [math.degrees(math.atan2(f["eye"][2] - f["look"][2],
                                               math.hypot(f["eye"][0] - f["look"][0], f["eye"][1] - f["look"][1])))
                       for f, fr in zip(plan["frames"], frames) if fr["phase"] == "build"]
            print(f"  repeat camera {args.repeat_camera}: {len(reps)} steps in copies; build pitch "
                  f"{min(pitches, default=0):.0f}..{max(pitches, default=0):.0f}, "
                  f"{np.mean(np.array(pitches) > args.site_pitch + 5):.0%} of build frames above "
                  f"{args.site_pitch + 5:.0f}, in {rises(pitches, args.site_pitch + 5)} rise(s)")
        print(f"  camera {args.camera}: {rep_['in_frame']:.0%} of steps in frame throughout"
              f" (out: {rep_['out_of_frame'][:8]}), mean visible {rep_['visible_mean']:.0%}, "
              f"{rep_['hidden_steps']} of {rep_['steps']} steps mostly hidden at landing"
              + (f" ({rep_['hidden_past_frames']} if the frameworks' thin posts and beams do not count as cover)"
                 if "hidden_past_frames" in rep_ else ""))
        return 0
    if args.audio_only:
        os.makedirs(out, exist_ok=True)
        wav = os.path.join(out, "audio.wav")
        write_sound(landings, total, args.fps, wav, voices, rewind_s(args), midis, gains)
        print(f"  audio {wav}")
        return 0
    if args.sound_only:
        mp4 = os.path.join(out, f"{name}.mp4")
        if not os.path.exists(mp4):
            sys.exit(f"qcshorts: no {mp4} to put a soundtrack on")
        wav = os.path.join(out, "audio.wav")
        write_sound(landings, total, args.fps, wav, voices, rewind_s(args), midis, gains)
        swap_sound(mp4, wav)
        print(f"  video {mp4} (new sound)")
        return 0

    if tinted:
        write_tinted_twin(args.source, stem, film_blocks, tinted)
        if args.town and name not in qctown_tinted(args.town):
            print(f"  tint: once this Short is posted, add {name!r} to \"tinted\" in {args.town}, so later "
                  f"Shorts' towns show the twin")
    refuse_on_battery(args)                   # every path below renders
    unit_of = {p: u.index for u in split.units for p in u.blocks}
    baker = qcmesh.Baker(stack)
    n_units = len(split.units)
    bake_blocks = blocks
    if town and town["neighbours"]:
        bake_blocks = dict(blocks)
        for k, nb in enumerate(town["neighbours"]):
            bake_blocks.update(nb["blocks"])
            unit_of.update({p: n_units + k for p in nb["blocks"]})
    arrays, table, standins = qcmesh.bake(bake_blocks, unit_of, baker)
    for block, info in sorted(standins.items()):
        print(f"  stand-in: {block} x{info['count']}: {info['why']}")
    digest = hashlib.sha1(json.dumps(dict(
        blocks=sorted((list(p), s) for p, s in blocks.items()),
        units=[(u.index, u.cell) for u in split.units]), sort_keys=True).encode()).hexdigest()[:10]
    if args.scale is None:
        args.scale = 0.4 if args.clip else 0.75
    extra = {}                      # keys only when not the batch 1-3 look, so earlier renders keep their frames
    if args.scale != 1.0:
        extra.update(scale=args.scale)
    if (args.transparent_bounces, args.diffuse_bounces) != (48, 4):
        extra.update(bounces=[args.transparent_bounces, args.diffuse_bounces])
    if pre:
        extra.update(prelay=args.prelay)
    if args.framing != "loose":
        extra.update(framing=args.framing)
    if args.terrain != "none":
        extra.update(terrain=[args.terrain, qcterrain.VERSION])
    if args.camera != "orbit":
        extra.update(camera=args.camera, zoom=args.zoom, follow=args.follow, site_pitch=args.site_pitch)
    if args.placement != "drop":
        extra.update(placement=[args.placement, qcfx.VERSION])
    if engine_key(args.engine):
        extra.update(engine=engine_key(args.engine))
    if args.open != "hero":
        extra.update(open=[args.open, args.rewind, REWIND_LIFT, REWIND_PIECE])
    if args.beats:
        extra.update(beats=sorted(args.beats.items()))
    if args.repeat_camera != "none":
        extra.update(repeat_camera=[args.repeat_camera, args.repeat_pitch, REPEAT_EASE])
    if town:
        extra.update(town=[town["name"], town["number"], [nb["name"] for nb in town["neighbours"]],
                           [g["cells"] for g in town["ghosts"]], PULL, PUSH, TOWN_PITCH, finale_need(args),
                           bool(args.vote), len(frames)])
    look = hashlib.sha1(json.dumps(dict(
        digest=digest, **{k: getattr(args, k) for k in (
            "time", "ground", "yaw", "start_turn", "turn", "pitch", "lens", "lamp", "exposure", "samples",
            "noise", "fps", "hook", "dissolve", "build", "finale", "fall", "no_cage")}, **extra, version=1),
        sort_keys=True).encode()).hexdigest()[:8]
    frames_dir = os.path.join(out, "frames", look)
    plan = build_plan(split, frames, total, args, frames_dir, scale=args.scale, colours=colours, town=town)
    plan["engine"] = args.engine

    bundle = os.path.join(out, "bundle")
    if os.path.exists(bundle):
        shutil.rmtree(bundle)
    os.makedirs(bundle)
    table = qcmesh.write_textures(baker, table, os.path.join(bundle, "textures"))
    gone = stale_frames(frames_dir, mesh_key(arrays, table, os.path.join(bundle, "textures")))
    if gone:
        print(f"  {gone} frames in {frames_dir} were rendered from older meshes: deleted, rendering again")
    np.savez(os.path.join(bundle, "geometry.npz"), **arrays)
    scene = dict(materials=table, n_units=n_units + (len(town["neighbours"]) if town else 0),
                 unit_boxes=qcfilm.unit_boxes(split),
                 ground_z=ground_z)
    land = None
    if args.terrain != "none":
        terrain, land = make_terrain(split, plan, frames, args, name, ground_z, town)
        verts, side = terrain.quads()
        np.savez(os.path.join(bundle, "terrain.npz"), verts=verts, side=side)
        scene["terrain"] = dict(terrain.info(), surround=qcterrain.SURROUND[args.ground])
        print(f"  terrain {land['kind']}: {len(side):,} quads, camera at least {land['clearance']:.0f} blocks "
              f"over the land, {land['blocked']} of {land['lines']} sight lines to the site cut")
    with open(os.path.join(bundle, "scene.json"), "w") as f:
        json.dump(scene, f)
    with open(os.path.join(out, "report.json"), "w") as f:
        json.dump(dict(name=name, title=args.title, blocks=total_blocks, steps=len(split.units),
                       counts=split.counts(), standins=standins, frames=len(frames),
                       seconds=total / args.fps, frames_dir=frames_dir, order=args.order, prelaid=pre,
                       camera=args.camera, view=view_report(split, plan, frames, args), terrain=land,
                       units=[dict(cell=list(u.cell), kind=u.kind, blocks=len(u.blocks),
                                   group=tags[u.cell].group, role=tags[u.cell].role,
                                   shown=shown[n].label() if shown[n] else "",
                                   voice=voices[n - pre][0] if voices and n >= pre else "wood")
                              for n, u in enumerate(split.units)]), f, indent=1)

    work = dict(plan)
    mapping = output_map(len(frames), hook, dissolve)
    hold, fade = round(args.title_hold * args.fps), round(0.4 * args.fps)
    clip = None
    if args.clip:
        a0, b0 = (float(v) for v in args.clip.split(":"))
        clip = range(max(0, round(a0 * args.fps)), min(len(mapping), round(b0 * args.fps)))
        keep = {m for i in clip for m in mapping[i][:2] if m is not None}
        work["frames"] = [plan["frames"][i] for i in sorted(keep)]
    if args.preview:
        picks = np.linspace(0, len(mapping) - 1, args.preview).round().astype(int)
        keep = set()
        for i in picks:
            keep.add(mapping[i][0])
        work["frames"] = [plan["frames"][i] for i in sorted(keep)]
    covers = [] if args.clip or args.preview else cover_frames(split, plan["frames"], args, frames_dir)
    if args.covers_only:
        work["frames"] = covers
        cover_plan = os.path.join(out, "cover_plan.json")
        with open(cover_plan, "w") as f:
            json.dump(work, f)
        run_blender(bundle, cover_plan, os.path.join(out, "cover_blender.log"), args.engine,
                    guard=not args.on_battery)
        write_covers(covers, out)
        shutil.rmtree(bundle)                  # hundreds of MB, and the video bakes its own
        return 0
    work["frames"] = work["frames"] + covers       # last, in the same Blender session: seconds, not minutes
    plan_path = os.path.join(out, "plan.json")
    with open(plan_path, "w") as f:
        json.dump(work, f)
    run_blender(bundle, plan_path, os.path.join(out, "blender.log"), args.engine, guard=not args.on_battery)
    if covers:
        write_covers(covers, out)
    overlay = Overlay(args.title, town=(town["name"], town["number"]) if town and args.town else None,
                      vote=tuple(args.vote) if args.vote else None)
    labels = [[] for _ in range(total)] if args.no_labels else label_track(frames, total, shown, args.fps)
    cards = finale_track(frames, total, args)

    if args.preview:
        tiles = []
        for i in picks:
            a, _, _ = mapping[i]
            tiles.append(assemble_frame(frames, plan, (a, None, 0.0), overlay, total_blocks,
                                        title=title_share(i, hook, hold, fade), labels=labels[i], card=cards[i]))
        cols = min(6, len(tiles))
        rows = math.ceil(len(tiles) / cols)
        tw, th = 330, 586
        sheet = Image.new("RGB", (cols * tw, rows * th), (18, 20, 24))
        for i, t in enumerate(tiles):
            sheet.paste(t.resize((tw, th), Image.LANCZOS), ((i % cols) * tw, (i // cols) * th))
        sheet.save(os.path.join(out, "preview.png"))
        print(f"  preview {os.path.join(out, 'preview.png')}")
        return 0

    # sound
    fps = args.fps
    wav = os.path.join(out, "audio.wav")
    write_sound(landings, total, fps, wav, voices, rewind_s(args), midis, gains)

    if clip is not None:
        tag = args.clip.replace(":", "-")
        mp4 = os.path.join(out, f"clip_{tag}.mp4")
        cw, ch = round(W * 0.5) // 2 * 2, round(H * 0.5) // 2 * 2
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{cw}x{ch}", "-r", str(fps), "-i", "-",
                               "-ss", f"{clip.start / fps:.3f}", "-t", f"{len(clip) / fps:.3f}", "-i", wav,
                               "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
                               "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", mp4],
                              stdin=subprocess.PIPE)
        for i in clip:
            im = assemble_frame(frames, plan, mapping[i], overlay, total_blocks, title=title_share(i, hook, hold, fade),
                                labels=labels[i], card=cards[i])
            ff.stdin.write(im.resize((cw, ch), Image.LANCZOS).tobytes())
        ff.stdin.close()
        if ff.wait():
            sys.exit("qcshorts: ffmpeg failed")
        print(f"  clip {mp4}")
        return 0

    # picture + sound
    mp4 = os.path.join(out, f"{name}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", wav,
                           "-ar", "48000",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
                           "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4],
                          stdin=subprocess.PIPE)
    for i, item in enumerate(mapping):
        ff.stdin.write(assemble_frame(frames, plan, item, overlay, total_blocks,
                                      title=title_share(i, hook, hold, fade), labels=labels[i],
                                      card=cards[i]).tobytes())
    ff.stdin.close()
    if ff.wait():
        sys.exit("qcshorts: ffmpeg failed")
    print(f"  video {mp4}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

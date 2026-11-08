# Usage notes — difficulties found while rendering a real design

Field report from the first end-to-end pre-flight through this tool: the Othplein interior
fit-out (1,501 blocks in 233 cells across 8 buildings), rendered against the live save
`CABIN- Create Above & Beyond In Newer/saves/Above and Beyond` on 2026-10-17/18.

- tool state: `~/Tools/worldedit` @ `793edaa`
- bridge module: `~/Tools/worldedit/builds/othplein_fitout.py`
- ~20 renders used, 4 wasted (3 black, 1 misread), ~25 min of render wall-clock between them
- every claim below names the command that hit it and the artifact that shows it

Everything here is a **usability** finding, not a correctness bug: the renders themselves
were right whenever the invocation was right. The verdict counts this tool produced
(`collide`, `unsupported`, `unresolved` per cell) found two of the three real defects in
the design under review, so the instrument works — these are the parts that cost time
getting to a correct invocation.

---

## 1. `--eye`/`--look` are world coordinates; `--zoom`/`--only`/`--focus` are design coordinates

Two different coordinate spaces in one command line. The caption states it
(`world = design + (-191, 63, 265)`), but you only read the caption after paying for the
render.

```sh
# design numbers in the eye → three black frames
vision.py build --script builds/othplein_fitout.py \
  --eye 74,17.6,25 --look 91,16.5,27 --fov 70 --out vision/out/oth_state_inside.png
# out/oth_state_inside.png, oth_station_inside.png, oth_army_inside.png: no visible geometry

# corrected: world numbers (+ the design's X0/Y0/Z0)
vision.py build --script builds/othplein_fitout.py \
  --eye=-117,80.6,290 --look=-100,79.5,292 --fov 70 --out vision/out/oth_state_inside2.png
```

Cost: 3 renders. **Fix:** take design coordinates for the eye as well, or print a loud
stdout line when the eye lands outside the design's own box — that catches all three cases
immediately instead of after the render.

**Status:** both done. The outside-the-box warning prints before the render, and
`--eye-space design` takes `--eye`/`--look` in design coordinates, so the whole command
line can stay in one space:

```sh
vision.py build --script builds/othplein_fitout.py --eye-space design \
  --eye 74,17.6,25 --look 91,16.5,27 --fov 70 --out vision/out/oth_state_inside.png
```

## 2. The free camera is close to useless inside a room

The frame is a window out to the scene's silhouette, not a fit, so at a room-sized standoff
everything nearer than that window is clipped to a soft blur. Three interior shots at a 6–7
block standoff came back unreadable:

```sh
vision.py build --script builds/othplein_fitout.py \
  --eye=-117,80.6,294 --look=-117,79.8,288 --fov 75 --zoom 66,14,18,100,24,43 \
  --out vision/out/oth_state_counter.png     # likewise oth_state_west.png, oth_station_counter.png
```

What works: ~12+ blocks of standoff, eye inside a tight `--zoom` around the one room
(`oth_state_room.png`), or a cutaway (`--slice`, `oth_state_slice.png`). The caption does
document the mechanism — *"framed at N px/block and not clipped — cells outside the box still
occlude it"*, and the near-clip is exactly that — but it is only readable after the render.
**Fix:** auto-fit the camera to `--zoom` when one is given, or warn when the eye is *inside*
the clip window.

## 3. `--levels` is unreadable for a design that spans many floors

One tile per level, each framed at the full footprint (103×101 here), produced a 10044×8491
sheet in which a tile's furniture is a few pixels. Verdict: not reviewable for this design.

Workaround, one render per building per level:

```sh
vision.py build --script builds/othplein_fitout.py --only y=16 --ghost existing \
  --yaw SE --zoom 66,14,18,100,24,43 --scale 3 --out vision/out/oth_state_y79.png
```

**Fix:** let `--levels` honour `--zoom`/`--focus`, or add `--tile-span N` so tiles can be
per-building.

## 4. `--only y=N` is design y — and the caption never says so

The module's origin is world y63, so the ground-floor walk level 63 is design `y=0`, and
`--only y=1` renders the layer *above* the furniture. I rendered that, saw crates, and read
it as correct — the crates in view were on the layer above. The caption for such a render
reads, verbatim:

```
single level y=1, level below ghosted
zoom cells 55,0,-1..95,10,15 (41x11x17), framed at N px/block and not clipped …
```

Both numbers are design coordinates, neither says "design", and the parenthetical is the zoom
box, not the level's extent — so `y=1` reads as "the first level" when it is actually the
second.

```sh
--only y=1   → vision/out/oth_tech_y63.png     # one layer above the fit-out
--only y=0   → vision/out/oth_tech_y63b.png    # the actual workshop floor
```

**Fix:** print the world y next to the design y in the caption (and in the JSON) for `--only`
and `--slice`, and label the number as design y.

## 5. Every render re-reads the whole site — no way to freeze it

Each build render reads the region box fresh, 153,799 → 164,376 existing cells, for ~76 s
per invocation regardless of how small the view is. With ~20 renders that dominates the
session. `--site-snapshot FROZEN.json` is accepted as an *input* — `_load_snapshot()`
(`vision.py:171`) documents the shape as `{"origin": [X0,Y0,Z0], "box": [W,H,L], "cells":
{"x,y,z": state}}` in world coordinates — but nothing in the CLI *writes* one, so the world
read cannot be reused without hand-building that JSON.

**Fix:** a `--write-site-snapshot` flag (make it bidirectional). This is the single largest
ergonomic win available in the tool.

---

## Smaller traps

- **The default `--ghost existing` is right for placement, wrong for detail.** Translucent
  world is exactly what you want for "is my furniture in the right place", but interiors go
  mushy; detail work needs a second pass with `--ghost off`, `--slice`, or a per-building
  `--zoom`. Budget two passes for any interior review.
- **There is no "world opaque, design highlighted" mode.** For reviewing a fit-out *inside a
  finished building*, opaque-existing + highlighted-design is the instrument the job wants;
  today it is either/or.
- **Some things can never be confirmed visually.** `minecraft:chest`, both beds and
  `quark:dark_oak_chest` resolve to models with no `elements` (the client draws them from
  block-entity renderers), and `amendments:wall_lantern` / `create:nixie_tube` sit behind
  custom model loaders the resolver does not implement — 111 lights and 55 chests/beds were
  stand-ins or placeholders in every picture. The per-cell *reason* strings are what made
  this workable: lamp placement had to be proven numerically instead, by measuring the world's
  own 1,767 wall lanterns — **all 1,767 have a solid block beside them along the wall**
  (only 511 also have one below), and 86% sit at local y7 (the rest mostly y6, then floor
  level). The design's 105 lamps now satisfy the same neighbour rule, 0 floating. Worth
  knowing up front: *no lamp visible in a render is expected in this pack, not a defect.*
- **A caption describes the run that produced that PNG, so it goes stale with the PNG.** If
  the design has changed since, the counts on the image describe the old one; the
  `--json` sidecar written by the same run is the only place to take a number from, and the
  right habit is to re-render rather than read an old picture. Treat every count on an image
  as a claim about the past.

## What worked well

- **Artifact-derived defaults.** `--script builds/othplein_fitout.py` alone gave the right
  site, origin and footprint — no site flags on any of the 20 renders. The bridge contract
  (`build()`, `X0/Y0/Z0/W/H/L`, `REGION_DIR`, `self_check`) was right first try.
- **`--paint diff --json`.** The per-cell kinds (`missing`, `collide`, `unsupported`,
  `state_mismatch`, `already_in_world`) are what caught two of the three real defects; the
  numbers, not the images, are the tool's sharpest output.
- **Per-cell `unresolved` reasons.** These pointed straight at 466 bare block ids that
  otherwise would have been invisible until paste time.
- **`assets.Stack.resolve()` is importable.** Used in-process as a verifier dozens of times
  instead of re-rendering — the biggest time saver of the whole session.

## Requests, in order of value

1. `--write-site-snapshot` (freeze the world read; reuse across renders).
2. One coordinate space for `--eye`/`--look` — or a stdout warning when the eye is outside
   the design box.
3. Auto-fit the free camera to `--zoom`, or warn when the eye sits inside the clip window.
4. World y printed beside design y for `--only`/`--slice`, in the caption and the JSON.
5. `--levels` honouring `--zoom`/`--focus`, or a `--tile-span N`.
6. A paint mode for "world opaque, design highlighted" (interior review).
7. Caption counts read from the same source as the JSON, so they cannot go stale.

## Reproduce

```sh
cd ~/Tools/worldedit
# the design under review
python3 builds/othplein_design/src/design.py
python3 builds/othplein_design/src/statefix.py --write

# verdict for the whole design (numbers from the JSON, not the caption)
python3 vision/vision.py build --script builds/othplein_fitout.py --paint diff --yaw plan \
  --json vision/out/oth_diff_final.json --out vision/out/oth_diff_final.png

# one storey with the site ghosted behind it
python3 vision/vision.py build --script builds/othplein_fitout.py --only y=16 \
  --ghost existing --yaw SE --zoom 66,14,18,100,24,43 --scale 3 --out vision/out/oth_state_y79_final.png
```

Renders referenced above live in `vision/out/oth_*.png`; the fit-out itself and its own notes
are in `~/Tools/worldedit/builds/othplein_design/` (`PICK_UP_HERE.md`, `FITOUT.md`,
`design.json`).

---

## Implemented 2026-10-25

The ten usability fixes in this series, and where each one now lives:

1. **Freeze the world read** — `--write-site-snapshot FROZEN.json` writes the live site read in the shape `--site-snapshot` loads (origin/box/cells + the design bounds), and `meta.site_snapshot_written` names the file. `build` and `cells` both accept it. The written `box` is now the 6-int inclusive design box `[x0,y0,z0,x1,y1,z1]`, so a design with negative design coordinates round-trips without a false outside warning; the loader still accepts the legacy 3-int `[W,H,L]` upper extent, and a 6-int box with `min > max` is rejected clearly.
2. **Snapshot validation** — `--site-snapshot` input is checked before use: invalid JSON, a missing or ill-typed `origin`, a legacy 3-int `box` with a negative extent, a 6-int `box` whose min exceeds max on any axis, a malformed/integer-less cell key, an empty state and a `version` newer than this loader all raise a `SystemExit` naming the file and the field. A 6-int box may use negative design coordinates (it is inclusive on both ends).
3. **Eye outside the design** — `--eye/--look` are world coordinates; when they land outside the design's world box (expanded by 2 blocks) one stdout warning names the box and the anchor, is stored in `meta.warnings`, and the PNG is still written.
4. **Eye inside the detail frame** — when the free camera stands inside a `--zoom`/`--focus` box, one warning says the foreground is clipped/blurred and points at `--slice`/`--only`; same exit-0, `meta.warnings` rule.
5. **World y beside design y** — `--only`/`--slice` stay design-space cuts, but the caption says `(world y=N)` (or `(world = design)` with no site) and `meta.only`/`meta.slice` are `{"design": N, "world": M|null}`. The cut is applied to every `--compare` panel (and to the shared frame built from the cells it keeps), so the composite cannot record a cut it did not draw.
6. **`--levels` honours `--zoom`/`--focus`** — the contact sheet draws only the design levels inside the box's y range, `meta.levels`/`meta.world_levels` say which, and a box holding no level writes the blank sheet plus a warning.
7. **`--paint review`** — the fit-out view: the world is drawn opaque, dimmed (0.55×) and desaturated (0.5), the design keeps its material textures with a 1-px `REVIEW_HIGHLIGHT = (255, 210, 90)` rim. On a render whose described panel is review, `meta.paint` is `review`, `meta.legend` is exactly world/design, `--ghost off` is overridden with a warning when a site exists, and a no-site run warns that there is no world to review against; `--compare`'s world panel gets the same opaque dim world treatment (not the design's full material/rim), and the rim is forced on even when `--edges off` is given, with a warning that the flag was overridden. A composite containing a diff panel describes and keys as the diff panel (`meta.paint`/`meta.legend` are `diff`), so only a composite whose described panel is review carries the review legend and the no-site warning; in particular a `--compare diff` composite has no review panel at all, so it emits neither the forced-rim override nor the no-site review warning, and its diff panel stays flat, while a mixed `--compare all` keeps review's edges on the world/design panels and leaves the diff panel flat.
8. **Empty-frame guard** — `raster.render` reports `painted_px`/`painted_fraction` measured on the map *before* caption/legend annotation, plus `empty_frame`; `build` warns once when every written frame painted nothing (PNG/JSON still written). `--levels` sums its tiles' counts (empty only if every tile is empty); `--compare` sums its panels, puts each panel's count in `meta.panels`, and warns only when every panel is empty.
9. **Cut validation** — `--only y=N` warns when N is outside the design's level range OR when N is inside the range but has no design cells; the warning names the levels that do exist (design and world y). `--slice y=N` warns below the lowest / at-or-above the highest level. Both warn before rendering (exit 0, in `meta.warnings`). `--levels` with `--only`/`--slice`, and `--only` with `--slice`, exit non-zero before writing any PNG or JSON.
10. **Per-render JSON ledger** — `--yaw all --json` stores `meta.renders` with one `{yaw, out, w, h, map_w, map_h, view_cells, painted_px, empty_frame}` per written image and `meta.outputs` with every path; `--levels` writes one entry with yaw `plan`, `--compare` one with the camera's yaw, and the top-level `meta.yaw` still names the last render for compatibility.

Regression coverage lives in `tests/test_cli_flags.py`; the gates are
`python3 -m unittest tests.test_cli_flags`, `python3 acceptance.py` and
`python3 check_vision.py`.

---

## Added 2026-10-26 — checks beyond placement

Three additions aimed at the question a picture cannot answer: does the build *work*.
Tests: `tests/test_checks.py` (19 tests, ~4 s).

1. **Wall mounts are judged by what they hang from.** Measured first on the live save
   around Othplein: all 2,264 wall-mounted blocks (1,984 `amendments:wall_lantern`, 180
   `wall_torch`, ladders, signs, buttons, levers) have a block on the side *opposite* their
   `facing`. `verdict.attach_side()` encodes that (plus `face=floor|ceiling`), and a mount is
   `unsupported` only when that one cell is empty in the design and the site read. On the
   Othplein fit-out this moved 35 of 94 flagged cells, all wall lanterns: 26 false "no block
   below" flags cleared (lanterns on a wall at head height), 9 new. Of the 77 lanterns now
   flagged, most are `facing=south` with the only wall to their east or west — the design
   wrote the wrong `facing`, which the old neighbour audit ("a solid block beside it") passed.
2. **`--walk`** (`walk.py`) floods the world after the paste with the game's movement limits
   (step 0.6, jump 1.25 with headroom, safe fall 3, ladders/vines/ropes/water climb, stairs
   walk, doors open, fences 1.5 high, Create elevator contacts in one column link their
   floors). It reports `unreachable` covered spots, `trapped` spots (in, but no way out) and
   `dark` covered spots with block light 0 on an opaque floor. Light comes from a vanilla
   table, a `light_level` state property (Amendments lanterns carry one), and a declared
   by-name guess for other modded lights (`walk.assumed_light`).
   ```sh
   python3 vision/vision.py cells --script builds/othplein_fitout.py --walk      # ~5 s
   python3 vision/vision.py build --script builds/X.py --paint walk --yaw plan --slice y=<floor> --grid 5
   ```
   **Read `design_cells`, not the totals.** The whole Othplein site has 6,617 unreachable spots,
   most of them the site's own (one is a sealed 23x23 obsidian vault). Only pockets with
   `design_cells` > 0 are the design's finding, and they are listed first. The default entrance
   is the ground ring around the box; for a fit-out inside an existing building, pass
   `--walk-from` a cell inside the door, or every storey reads unreachable.
3. **`--against`** diffs two revisions block for block, shifting the earlier one onto the
   current anchor when both are scripts with `X0/Y0/Z0`. `git:HEAD:builds/x.py` runs the
   committed script text in place of the working file — the data files it reads are still
   the working tree's. The useful output is `revision.introduced`: findings the edit created.
4. **`--grid N`** writes `x=`/`z=` (and `y=` in iso views) labels around the map, in world
   coordinates when there is a site. Labels sit on the column they name. In plan view,
   `meta.grid.pixel_from_design` inverts exactly — read a pixel, get the block. The free
   camera draws no grid (it warns).

## Close-up seam probes and a mirrored-UV fix (2026-11-08)

- For a qckit plan, `p.probe(n=16)` (quarterchunk `qckit/probe.py`) renders cropped
  perspective close-ups of the joints in-process with `raster.PerspectiveCamera` on a
  `scene.Scene` of the crop (~0.3 s each, no CLI): the crop removes occluders, and a camera
  whose sight line still crosses a cropped block is redrawn. Use it before any whole-district
  render — the district view hides joint defects (a missing span wall, lost hoods).
- `Tex.sample` now honours mirrored face UVs (`[0, 16, 16, 0]`). This pack's spruce
  trapdoor panel uses one; it used to come back empty and draw the red/grey placeholder
  checker, so open spruce shutters rendered as red boxes. A red/grey checker on a block
  with a real model means the sampling failed, not the model.

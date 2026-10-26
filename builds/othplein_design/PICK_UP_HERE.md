# Pick up here — Othplein interior fit-out (designed 2026-10-17, render-reviewed, never pasted)

Reminder written by Hermes so the next Minecraft session does not lose this. Session:
`20261017_110211_82bcd7` ("Design empty Othplein QC interiors").

## What exists

**1,501 blocks across 233 previously-empty cells, in 8 buildings of Othplein** (every block state
completes and resolves through the pack's own blockstate files):

| building | cells fitted | blocks |
| --- | --- | --- |
| State building (stone_crushed) | 30 | 261 |
| Tech building (white concrete) | 17 | 141 |
| Military / army (deepslate) | 45 | 210 |
| Prismarine Station | 47 | 378 |
| Garden block (granite/diorite) | 49 | 304 |
| Warehouse (spruce/deepslate) | 34 | 132 |
| Academy (sandstone) | 6 | 56 |
| Under the academy (walk 103) | 5 | 19 |

Offline pre-flight against the live save (read the numbers from the JSON, not the caption):

| check | value |
| --- | --- |
| design cells | 1501 |
| `missing` (still to place) | 1501 |
| `match` / `differs` / `collide` | 0 / 0 / 0 |
| `unsupported` (floating) | 0 |
| `state_mismatch` | 0 |
| wall lanterns floating | 0 of 105 |

## What to do

1. **Read the design.**
   - `FITOUT.md` — room by room: every cell with its purpose, coordinates and each piece placed.
   - `fitout_y63 … fitout_y119.png` — one preview floor plan per walk level
     (`zoom_state_y79.png`, `zoom_station_y79.png` for single-floor zooms).
   - `OTHPLEIN_DESIGN.md` (two levels up, in `builds/`) — checks, block tally, rooms by function.
   - `design.json` — the 1,501 blocks as x, y, z, block (paste-ready); `plan.json` — cell → purpose.
     `design_prestates.json` is the pre-review copy (bare ids, floating lamps).
   - Renders of the design through the offline renderer: `~/Tools/worldedit/vision/out/oth_*.png`
     (`oth_state_y79_final.png`, cutaways, `oth_gas_design.png`, one eye-level interior
     `oth_state_room.png`), plus `oth_diff_final.json` for the verdict numbers.
2. **Decide the two loose ends.** The 24 **Culture** cells (inside the station/garden boxes) and the
   6 **Airport** cells were left on their positional defaults because nobody said what they are.
   Say what they should be and they get proper schedules.
3. **Paste it.** The handover exists as of 2026-10-20 — see `PASTE_GUIDE.md` in this folder:
   9 files (`othplein_state/_tech/_army/_station/_garden/_store/_academy/_under` plus
   `othplein_fitout` for the lot) in the instance's `config/worldedit/schematics/` (`.schem`) and
   `schematics/` (`.nbt`, for Create's schematicannon / Litematica). Each file is anchored on a
   standable cell, so `//schem load <name>` + `//paste -a` while your feet are on that exact
   coordinate reproduces the design at its designed world position. `-a` is mandatory: without it
   the paste clears the file's whole box, street and sky included. Regenerate with
   `python3 ~/Tools/worldedit/builds/othplein_schematics.py --guide` (it namespaces the 1,048 bare
   ids in `design.json`, then decodes every file back and loads a CLI twin).

## What the render review changed (2026-10-18)

The offline renderer (`~/Tools/worldedit/vision/`, bridge script
`~/Tools/worldedit/builds/othplein_fitout.py`) caught three real defects, all fixed:

- **466 cells carried bare block ids** (`minecraft:smooth_stone_slab` with no properties) — no
  variant key matches those, so 415 cells would not resolve and a paste would carry ambiguous
  palette entries. `src/statefix.py` completes every state from the pack's own blockstate JSON
  (variant key for `variants`, the `when` properties for `multipart`, `facing` aimed into the room
  for anything in the cell's wall plane). It must run *after* `design.py`.
- **71 lamps floated.** Measured the world's own 1767 wall lanterns: every one sits at local y7 and
  has a solid block beside it along the wall (only 511 also have one below). `design.py`'s lamp
  rule now places the lamp at the top of the face, only where such a neighbour exists.
- **The gas station was undesigned (3 blocks).** Its four walk-103 forecourt bays are open cells
  with no wall, so the street/terrace filter dropped them; they are now an explicit exception
  (`OPEN_FLOOR` in `design.py`) and furnished as fuel-bay islands.

Honest limits of the pictures: `minecraft:chest`, both beds and `quark:dark_oak_chest` resolve to
models with **no elements** (the client draws those from block-entity renderers), so they appear as
labelled stand-ins; `amendments:wall_lantern` and `create:nixie_tube` sit behind custom model
loaders the resolver does not implement, so all 111 lights are placeholders. 1327 cells draw real
geometry. The render is a pre-flight — **the in-game paste is the acceptance test.**

## How the design was made (reproducible)

`src/` holds the whole pipeline, including a snapshot of the world region it measured
(`r.-1.0.mca`, x −204..−76, z 244..372, y 62..126). It used to live in the Hermes scratch cache,
which is pruned after 24 h idle, so it was copied here. Keep `src/` in step with the shipped
design: `design.py` and `statefix.py` here are the reviewed versions.

```sh
cd ~/Tools/worldedit/builds/othplein_design/src
python3 design.py                 # rebuild design.json + ../OTHPLEIN_DESIGN.md
python3 design.py STATE --cells   # one building, with the per-cell table
python3 statefix.py --write       # complete every block state (must come after design.py)
python3 verst.py                  # every state resolve through the pack's stack
python3 lampaudit.py              # no lamp left floating
python3 design_report.py          # rebuild ../FITOUT.md
python3 zoom.py <y> <x0> <z0> <x1> <z1> <out.png>   # a single-floor plan

# render + review (from ~/Tools/worldedit)
python3 vision/vision.py build --script builds/othplein_fitout.py --paint diff --yaw plan --json out/d.json
python3 vision/vision.py build --script builds/othplein_fitout.py --only y=16 --ghost existing --yaw SE
```

House idiom it follows, measured out of the finished rooms: 8-wide cell, walls in the local 0 / 7
columns, free interior local 1..6; counter = body at walk level with its top one above; seats one
column out facing the counter; wall lamp in the wall column at local 7, hung off a wall block beside
it; the local-4 centre line of a room stays walkable; nothing blocks a doorway column; furniture is
only ever drawn into air, so no existing build is overwritten.

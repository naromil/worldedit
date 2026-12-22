# quarterchunk — the QC Unit rules, executable

Lives at `~/Tools/worldedit/quarterchunk/`: the Quarterchunk toolchain is part of the worldedit
build tree, because the surveyors import `worldscan` from the parent directory and `qcmodel`'s
output is written by the parent's `schemgen.py`. The parent `README.md` describes that tree.

`qcmodel.py` is an independent Python port of the Quarterchunk (QC) Unit block rules that
`~/Projects/QCSimple` implements in Java. It exists so a QC building can be reasoned about,
measured and generated outside the JavaFX app.

QCSimple's rules are the **legacy** ones (user, 2026-11-17: "qcsimple is outdated QC rules"). New
buildings use `qckit/` (below), whose rules are current; `qcmodel.py` stays for the unit geometry
and for reading or converting old QCSimple layouts.

## Verify it first

```bash
cd ~/Tools/worldedit/quarterchunk && python3 verify_golden.py
# PASS: 7254 / 7254 blocks identical to QCSimple's golden export baseline
```

`verify_golden.py` rebuilds QCSimple's own test fixture and compares every block against
`~/Projects/QCSimple/src/test/resources/golden/unit-export-baseline.txt` — the app's
checked-in golden file. A failure means this port drifted from the Java contract, not that
the baseline is wrong.

Ground truth also cross-checked against the app's recorded smoke test: one isolated unit
exports as a **13x13x13** structure of **750 blocks** in **6 palette entries**.

## Use it

```python
import os, sys; sys.path.insert(0, os.path.expanduser("~/Tools/worldedit/quarterchunk"))
import qcmodel as Q

lay = Q.Layout()
lay.add(0, 1, 0, Q.QCUnit(walls=("east",), gates=("east",)))   # unit at dx 0, layer 1, dz 0
lay.add(1, 1, 0, Q.QCUnit(walls=("west",), gates=("west",)))   # its east neighbour shares a gate

blocks = Q.export(lay)          # {(x, y, z): "minecraft:polished_deepslate", ...}
```

* Layer keys are the **editor layer numbers** (`>= 1`) used by QCCore; the export writes a unit
  at layer `dy` with its origin at `8*dy` on the Y axis. QCSimple's own golden dump uses the same
  convention.
* `Q.QCUnit(walls=("east","south"), gates=("south",))` — flags per horizontal side
  (`north`, `east`, `south`, `west`).
* `Q.export(lay, palette)` overrides roles: `framework`, `row`, `column`, `wall`, `floor`,
  `innerWall`, `gate`, `outerWall`, `innerColumn`. A structure role set to `None` switches that
  component off (`isEmpty()` in the Java); a byte map (`[[[...]]]`, index `[x][y][z]`, `0` = place)
  replaces the built-in default structure.
* The block map is **sparse** — gaps are absent keys, never air — which is what Create's
  schematicannon wants. Rebase it by the minimum corner to get file coordinates.

## Reading existing buildings out of the world

The surveyors are read-only (they only read `.mca` region files) and take the same box plus the
lattice residue `<ax> <ay> <az>` of the complex being read:

```bash
R="…/saves/Above and Beyond/region"
python3 cityscan.py  "$R" -200 -64 248 376 -64 180 --dump /tmp/city.pickle   # coarse per-level census
python3 qcsurvey.py  "$R" -192 -152 280 328 -57 -6 0 0 0                     # palette by position class
python3 qcanalyse.py storeys|layout|edges|lights|windows|skin|roads|slice|section "$R" <x0> <x1> <z0> <z1> <y0> <y1> <ax> <ay> <az>
```

* `storeys` — a cell map per level (`R` room, `#` partial, `.` empty, `_` paved, `o` low).
* `layout` — how many of each cell's four sides are walled, and whether it carries a gate
  (`g`); streets read as runs of `0/1`, buildings as `3/4`.
* `edges` — per shared side: `wall` / `gate` (a floor-level passage; a window does not count) /
  `entry` / `open`, plus the dominant block and the wall's depth.
* `slice` — block-resolution horizontal slices at local y 1 and 4, plus the measured **wall
  depth and free-interior width** over every room cell in the box. This is the mode that settles
  "how thick is a wall / how wide is the free space"; it samples *off* the centre line, because
  doors and windows are centred by convention.
* `section` — one vertical cross-section through the cells (local x -3..11, y -2..10): the facade
  in profile, showing wall thickness, the floor/ceiling slab and the decoration's real depth.
* `lights`, `windows`, `skin`, `roads` — the placement rules, by offset inside the cell.
* `qcsurvey.py` — the full palette of a box split into floor / ceiling / walls / interior /
  skin, which is the fastest way to copy a building's style.

Findings from the user's Othplein world, and the house-style rules they imply, are written up
in the `quarterchunk-buildings` skill under `references/conventions.md`.

## qckit — templates and a layout planner

`qckit/` builds QC districts from a character map: `Plan(...).map(...)`, `road(ch, blocks=...)`,
`building(ch, template, blocks=..., storeys=..., **choices)`, `build().report()`, `save()`.
Templates (geometry + house style): house, shop, hall, office, warehouse, tower, academy,
qc_raw. There are no preset palettes: the blocks for every role are chosen per build (roles in
`qckit/styles.py`). Reference: the quarterchunk-buildings skill, `references/templates.md`.

### QCCore, the in-game editor (#130)

QCCore (`~/Projects/QCCore`) is a Java port of qckit. Three things keep the two together:

* **Plan files.** `save()` also writes `<name>.qcplan.json` next to the `.schem` (`qckit/qcplan.py`,
  `Plan.qcplan()` for the dict): QCCore's own plan format as JSON. Copied into
  `<gameDir>/qccore/templates/`, a build opens in game with its blocks. What a file cannot carry
  (a `finish=` hook, `facade_at`, decor yards/weights, blocks a script changes after `build()`)
  is listed under `"unsupported"`. The other way round, `qcplan.load(path)` gives a Plan back
  (#162): a lot designed in QCCore and saved with *Export plan file* films with
  `python3 blender/qcshorts.py path/to/lot.qcplan.json --title "..."` (qcfilm reads it too).
  What a file carries builds the same blocks as the plan that wrote it (tested on the parity
  samples and on every build without unsupported lines); decor comes back with its blocks and
  density, not its `variety`/yards.
* **Column ends.** `column_base` / `column_cap` (`finish=soften(cap=, base=)` is the same) are
  qckit roles since #161, ported to QCCore, so plan files and presets carry them.
* **Parity check.** `python3 quarterchunk/qcparity.py` builds seven sample plans and writes them, with
  qckit's blocks, into QCCore's test resources; QCCore's `QcParityTest` must match them block for
  block. Re-run it after changing a qckit rule, then port the rule until `./gradlew build` passes.
* **Presets.** `python3 quarterchunk/qcpresets.py` writes every build's styles as QCCore's preset
  list (`common/src/main/resources/qccore/presets.json`). Re-run it after new builds.

## Not implemented yet

* Writing `.schem` / `.nbt`. When that is needed, feed the block map into
  `~/Tools/worldedit/schemgen.py` (`save_structure(..., include_air=False)` for the cannon,
  `save(..., volume=...)` for WorldEdit) — see the `minecraft-schematic-builder` skill.
* Block **states**: the components emit a bare block id (`minecraft:spruce_log`), exactly like
  `NBTGenerator.convertToBlockTag`, so the game's default state applies (`axis=y` for a log is
  the default, so columns look right; stairs would not rotate). States have to be attached
  deliberately at build time.

# AGENTS.md — working in ~/Tools/worldedit

This tree is the Minecraft build toolchain: author a build in Python → write a WorldEdit
`.schem` (and optionally a vanilla `.nbt`) → validate it → render it offline → hand the player
a paste instruction. `README.md` is the map of files; this file is how an agent uses them.

The game is the **Create: Above & Beyond** PrismLauncher instance (MC 1.20.1, DataVersion 3465). Its
`minecraft/` folder is set in `~/.config/worldedit/minecraft` (or `$WORLDEDIT_MINECRAFT`); code reads it
as `schemgen.MINECRAFT_DIR`, never as a literal path. The space and `&` in it break unquoted shell —
always quote it, `xargs -d '\n'` for lists.

## Skills — read the matching one before starting

Detailed, field-tested procedure lives in `.claude/skills/` (ported from Hermes Agent's
`~/.hermes/skills/gaming/`). Claude Code loads them on demand; other agents should `cat` the
`SKILL.md` and follow its `references/` and `scripts/` as needed.

| Task | Skill |
|---|---|
| Building anything / writing, validating, handing over a `.schem` or `.nbt`; paste anchoring; terrain import; world snapshots | `minecraft-schematic-builder` |
| Furnishing an existing building's interior (measure shell → design → prove → handover) | `minecraft-interior-design` |
| Anything Quarterchunk (QC): "N QC spaces", Othplein, roads, QC units, `quarterchunk/` | `quarterchunk-buildings` |
| Rendering a build/world box with `vision/` and reviewing the picture | `minecraft-build-rendering` |
| A render disagrees with the game; changing `vision/` resolver/raster/culling code | `minecraft-render-fidelity` |
| Beauty render or construction film of a QC building in Blender (`blender/qcfilm.py`) | `qc-build-film` |
| Pruning renders, schematics, scratch; "disk is full" | `minecraft-build-workspace-hygiene` |

Tasks often span two (e.g. an interior fit-out = interior-design + schematic-builder +
build-rendering). Read all that apply.

## Hard rules (the ones that cost rebuilds when broken)

- **Run everything with this directory as the CWD**; `vision/` commands from `vision/`.
- **Call the WorldEdit CLI only via `bin/wecli`** — the raw binary litters a 2 MB `worldedit/`
  cache + `logs/` into whatever directory it runs from.
- **Paste rule (WorldEdit 7.2.15, measured):** `world = paste_pos + (design - build_min) + Offset`,
  `Offset = build_min - origin_at`. Anchor `origin_at` on a cell the player can *stand in*. Never
  guess the sign; re-derive with `verify_suite.py` if a paste lands wrong.
- **The CLI only knows ≤1.19 registries (DataVersion 3105).** Validate 1.20.1/modded files through
  a `--swap` twin (`check_build.py`); never "fix" a failure by shipping at 3105.
- **Namespace every id** (`minecraft:chest`, not `chest`) — a bare id pastes as air with
  `Unknown block` in chat.
- **Excavate with `carve()`, never `set(..., "air")`** — the decode diff drops stored air.
- **Read-only over the game tree**, except the two schematic folders:
  `config/worldedit/schematics/` (`.schem`, the live one per `worldedit.properties`) and
  `schematics/` (`.nbt`, Create/Litematica). Never write a world's `region/` files; copy `.mca`
  out before scanning if the game is running.
- **Real ids in the artifact; render stand-ins only behind an env flag** (e.g. `QC_RENDER=1`),
  declared in the handover.
- **Trash, don't `rm`** (`trash-put`). Never `trash-empty` unasked. Exception: rendered frames are
  deleted, not trashed (user, 2026-11-29: "do not trash frames. delete them to save space."; see
  `qc-build-film`).

## The validation ladder

Run what applies before telling the player a file is ready; report which rungs passed.

```sh
python3 builds/<build>.py                  # writes the .schem (and .nbt if the script does)
python3 check_build.py builds/<build>.py [--swap <prefix> ...]   # decode diff + CLI twin load
python3 verify_suite.py                    # toolchain pre-flight: must print ALL CHECKS PASS
python3 schem2nbt.py '<...>/config/worldedit/schematics/<name>.schem'   # optional .nbt, self-verifying
(cd vision && python3 vision.py build --schem '<...>.schem' --paint verdict --json out/<name>.json --out out/<name>.png)
```

Confidence: decode round-trip < CLI `Loaded` < the player's in-game `//schem load` + `//paste`.
Only the last proves it; say so. Then look at the PNG yourself (Read the image) before handing it
over — the `render.json` sidecar is the record, the caption is decoration.

Handover = `/tp @s x y z` (the anchor) + `//schem load <name>` + `//paste` (or `//paste -a` /
the schematicannon when existing blocks must survive), plus the render's declared stand-ins.

## Tool tests

```sh
python3 verify_suite.py                                  # schemgen / verify / CLI / .nbt
(cd vision && python3 check_vision.py)                   # renderer acceptance A1–A6, after touching assets.py/raster.py
(cd vision && python3 -m unittest discover -s tests -v)  # vision CLI flag tests
(cd quarterchunk && python3 verify_golden.py)            # qcmodel vs QCSimple golden: 7254/7254
(cd blender && python3 -m unittest discover -s tests)    # QC splitter, mesh baker, camera
(cd quarterchunk && python3 -m unittest discover -s tests)  # qckit: templates, roofs, rooms, decor, plan files
python3 quarterchunk/qcparity.py && python3 quarterchunk/qcpresets.py  # after a qckit rule change / new builds: QCCore fixtures + presets, then ./gradlew build there
cd cli && gradle installDist                             # rebuild the WorldEdit CLI
```

`vision/PRD.md` is the renderer's spec and `vision/USAGE_NOTES.md` its field notes (coordinate
spaces, render cost, pitfalls) — read USAGE_NOTES before a non-trivial render.

## Repo conventions

- One git repo for the whole tree (`vision/`'s history was folded in under `vision/`).
  Commit messages: conventional, scoped — `fix(paint): ...`, `feat(levels): ...`, `docs(usage): ...`.
- Ignored on purpose: `out/`, `vision/out/`, `builds/**/*.png` (regenerable renders), `run/` and
  `cli/build/` (CLI runtime/output), `*.mca` (world copies), `.supervision/` (round briefs/logs).
- `builds/` holds one script per build plus its design docs — sources, never prune them.
- When you learn something durable about a tool or the game, put it in the matching skill under
  `.claude/skills/` (or `vision/USAGE_NOTES.md` for renderer usage), not in a one-off note.

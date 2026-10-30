---
name: minecraft-schematic-builder
description: "Use when building Minecraft structures as .schem files."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [minecraft, worldedit, schematic, building, nbt]
platforms: [linux]
metadata:
  hermes:
    tags: [minecraft, worldedit, schematic, building, nbt]
    related_skills: [minecraft-modpack-server]
---

# Minecraft building via WorldEdit schematics

## When to Use

- The user asks you to build, design, or place anything in Minecraft (house, farm,
  factory shell, redstone layout, decoration, terraforming).
- A WorldEdit `.schem`/`.litematic`/structure file needs creating, inspecting, or fixing.
- A build must be handed to a player who will paste it in game rather than placed
  block by block.
- The user wants a **picture of an existing part of their world** (a district, a mountain, a
  shoreline) and has no screenshot: snapshot the region into a `.schem` and render it offline
  (see `references/terrain-and-snapshots.md`).

Author a build in Python, write it as a Sponge v2 `.schem` into the WorldEdit
schematics folder, validate it with WorldEdit's own parser, then the player runs
`//schem load <name>` + `//paste`. No manual block placing, no in-game bot.

## Toolchain (already installed)

Everything lives in the single tree `~/Tools/worldedit/` so it survives scratch-cache pruning.

- `~/Tools/worldedit/schemgen.py` — `Build` class (`set/fill/carve/box/hollow/walls/pillar/cylinder/sphere/gable_roof`,
  role palette via `Build(palette={...})`), `save(build, name, mc_version=..., origin_at=...)` for `.schem`,
  `save_structure(...)` / `structure_nbt(...)` for vanilla `.nbt`, `normalize()`, `pasted_world()`.
- `~/Tools/worldedit/verify.py` — independent stdlib NBT reader: `decode()` (Sponge `.schem`),
  `decode_structure()` (vanilla `.nbt`), `summarize()`.
- `~/Tools/worldedit/verify_suite.py` — the full pre-flight (run this before handing a file over).
- `~/Tools/worldedit/schem2nbt.py` — `.schem` → `.nbt` converter for Create / Litematica; self-verifying.
- `~/Tools/worldedit/cli_check.py` — loads schematics with the WorldEdit CLI.
- **Skill-local helpers**, in this skill's own `scripts/`: `resolve_probe.py` — which block
  states the offline renderer can actually draw, run before designing in a palette;
  `contact_sheet.py` — crop, pad and label a set of `vision.py` renders into one review sheet.
- `~/Tools/worldedit/builds/` — one script per build. Run everything with the tree as the CWD.
- `~/Tools/worldedit/bin/wecli` — **the wrapper to call**, around WorldEdit CLI 7.2.15
  (`cli/build/install/wecli/bin/wecli`, a gradle `application` project on
  `com.sk89q.worldedit:worldedit-cli:7.2.15`, repo `https://maven.enginehub.org/repo/`);
  usage `wecli -f <file.schem> [-s script.txt]`. Rebuild with `gradle installDist` in
  `~/Tools/worldedit/cli`. **Never call the binary directly** — the CLI resolves its data dir
  against the CWD and recreates a 2 MB `worldedit/` cache plus `logs/` wherever it is launched
  from (that is what the old `~/worldedit`, `~/Tools/mc-build/worldedit` and `~/logs` were).
  The wrapper pins the CWD to `~/Tools/worldedit/run/`. The scripts here use it too.
- Game folders in the instance: `minecraft/config/worldedit/schematics/` for `.schem` (shared by
  every world, so a file loaded in the test world is also available in survival), and
  `minecraft/schematics/` for `.nbt` — the folder Create's schematicannon reads and Litematica's
  default schematic directory. `schemgen.DEFAULT_STRUCTURE_DIR` is derived from
  `DEFAULT_SCHEMATIC_DIR` so the two cannot drift. **`schematic-save-dir` in
  `config/worldedit/worldedit.properties` decides which folder is live** (it resolves relative to
  `config/worldedit/`, so the nested one); the instance-root `schematics/` is the `.nbt` library,
  not a WorldEdit output dir, and `schematics/uploaded/<user>/` holds byte-identical copies the
  upload plugin makes of the files beside it — md5-verify and keep the parent when deduplicating.
  Pruning/deletion rules for both trees: `minecraft-build-workspace-hygiene`.

## Paste anchoring — measured, not assumed

WorldEdit 7.2.15 paste rule, pinned by two in-game measurements:

```
world = paste_position + (design_point - build_min) + Offset
```

so the block at

```
Offset = build_min - origin_at
```

is the one that lands at the player's feet. `schemgen.save(..., origin_at=...)` does this
for you; `origin_at=(0,0,0)` with a build drawn around the origin (negative coords fine)
means "the pad/floor centre is exactly where I stand".

**Anchor on a cell the player can stand in, not on the box's own corner.** In a room whose
box corner lies on a wall line — which is the normal case for a grid-snapped space, since
the corner is the wall's centre line — that corner is solid stone and no player can ever
stand there, so anchoring to it guarantees the first paste is misaligned. Set `origin_at`
to the design cell of the room's **inner** floor corner at the walking level (design
`(2, 1, 2)` for a three-thick wall) and the handover becomes "stand in the NW inner corner,
paste, done" — `schemgen.pasted_world(build, ORIGIN, ANCHOR_WORLD, (2,1,2))` returns the
anchor cell, which is the assertion worth running before shipping. Keep reporting the
region's own NW corner as well: the `.nbt` has no offset field, so Create's cannon and
Litematica place by that corner and the two anchors legitimately differ.

The sign here is not guessable — the first version wrote `origin_at - build_min` and a 5x5 pad
pasted with its north-west corner at `paste+(2,0,2)` instead of centred on the player. When a
position looks wrong, ask the player for the observed coordinates of two identifiable blocks
and re-derive the rule with `verify_suite.py`'s model checks before editing geometry.

**A design already in absolute world coordinates needs no local frame at all.** Feed the world
coords straight in as the build's design space and set `origin_at` to a standable cell's *world*
coordinate; `Offset = region_min - anchor` then makes `//paste` standing on that cell reproduce every
block on its designed coordinate — one `/tp` + load + paste per building, nothing to nudge. Pick the
anchor as an interior cell centre on the 8-grid (`8i+3`) that is air at feet *and* head and solid
below, in the world scan, and not one of the design's own cells. Report it as a `/tp @s x y z` line;
that is the whole handover. A region box around a building inevitably contains street, sky and the
neighbours, so say `//paste -a` in the same breath — a plain `//paste` clears the box.

## Where the rest of this skill lives

Read the matching file before starting that kind of work:

| Situation | Read |
|---|---|
| Furnishing or extending a room that already exists in the save; `worldscan.py`, walkability, overlays for Create's cannon | `references/existing-rooms.md` |
| Building on real ground (terrain import), or snapshotting a world box to get a picture of it | `references/terrain-and-snapshots.md` |
| Rendering with `vision/`: probing ids, render-only stand-ins, render cost, the free camera, field notes on what the renderer gets wrong | `references/vision-preflight.md` (plus the `minecraft-build-rendering` skill) |
| Changing `schemgen.py` / `verify.py` / `schem2nbt.py`, or a file the game rejects | `references/file-formats.md` |

## Validating a build — `check_build.py <module> [--swap <block-prefix>] ...`

1. decodes the saved file with the independent reader and diffs every block
2. writes a structurally identical twin and requires WorldEdit 7.2.15 to print
   `Loaded` for it with no exception
3. proves the twin differs from the real file only in the swapped block names:
   same dims/Offset, same palette order, identical `BlockData` bytes

`--swap` is needed for anything the CLI's registry lacks: **the WorldEdit CLI ships
block data only up to 1.19 (`data/3105.json`, even in 7.3.0), so a 1.20.1 file is
never loadable directly**. Give each not-in-1.19 variant (e.g. every
`chiseled_bookshelf[...]` state) its own unused 1.19 block as the twin replacement
so the palette size and order are preserved, and save the twin with
`mc_version="1.19"` (`DataVersion 3105`) — otherwise the CLI dies in
`FileRegistries.loadDataFiles` with a NullPointerException. Modded blocks
(`rechiseled:`, `quark:`, `create:`) need swapping too; they are only valid because
they were copied verbatim out of the room.

`preview.py <file.schem> [y] [--plan]` prints levels as ASCII with a category legend
for eyeballing the layout before pasting.

- **A module that returns a plain block dict is not a `Build`.** `schemgen.save` wants
  `.bounds()`, so wrap it (`for (x, y, z), s in blocks.items(): build.set(x, y, z, s)`) and then
  prove the file: `verify.decode(path)` it, drop `minecraft:air`, shift the drawn map by the
  same `min` the writer normalised to, and require the two dicts to be equal. That round-trip is
  the cheapest proof the palette survived, and it is the only check available when the world's
  blocks are 1.20.1-only and the CLI cannot load the file at all.
## Visual pre-flight (summary)

Render the design offline before spending a paste: `cd vision && python3 vision.py build --schem
'<file>.schem' --paint verdict --json out/<name>.json --out out/<name>.png`, then Read the PNG.
`--paint verdict` flags collide / unsupported / unresolved / mirror per cell; `render.json` is the
record, the caption is decoration. Probe every id first with `scripts/resolve_probe.py`, keep real
ids in the artifact and render stand-ins behind an env flag, and price a render before starting it.
Details: `references/vision-preflight.md`.

## Workflow

1. Write the build as a Python script next to `schemgen.py`; use semantic roles
   in `Build(palette={...})` so a build can be re-skinned without touching geometry.
2. `schemgen.save(build, name)` → default directory is the game's
   `config/worldedit/schematics/`. Design **ground at y=0 with (0,0,0) as the point
   that should land at the player's feet**; negative coords are fine — `save()`
   normalises to a non-negative region and stores the Offset that anchors it.
   `save()` prints the size, the offset and the span relative to the paste position.
3. Run `python3 verify_suite.py`: it must print `ALL CHECKS PASS`.
4. Tell the player: `//schem load <name>` then `//paste` (add `//rotate 90`, `//flip`,
   `//move`, or `//paste -a` to keep existing blocks). Cheats must be on: in a
   single-player world either enable them at creation or Esc → Open to LAN →
   Allow Cheats ON (a source-level `level.dat` edit is lost when a running world saves).
5. Expect the player to dry-run it in a test world and `//move` before pasting in a
   survival world — do not assume the first paste is the final placement.
6. **Optional: export `.nbt` for survival (Create / Litematica).** After the `.schem` exists,
   `python3 schem2nbt.py <file.schem> [--air] [--out DIR]` writes a vanilla structure template
   into the instance's `schematics/` — the folder Create's schematicannon reads and Litematica
   loads. Or call `schemgen.save_structure(build, name, origin_at=...)` next to `save()` to emit
   both formats in one go. Nothing needs re-authoring for this step: it is a format change only,
   and   `--air` is the one choice to make (see `references/file-formats.md`).
7. **When the ask is a review pass** ("build ten and I will rate them"), treat it as a design
   catalogue, not ten sizes of one thing: vary one axis per candidate, save each as its own
   `.schem` so the rated winner is directly pasteable, and render each candidate twice —
   `--yaw plan` and `--yaw SE` — into one labelled sheet per view (`scripts/contact_sheet.py`).
   Report the render's declared substitutions next to the sheet, and expect a round of revisions
   from the rating before anything is pasted into a world.
## Pitfalls

- **`wecli` ends at an interactive `>` prompt and waits on stdin.** Run from a background job or any
  non-terminal with stdin left open, it never exits and `check_build.py` dies on its 300 s timeout
  (a grep on the output hides the traceback). Always give it closed stdin (`< /dev/null`,
  `stdin=subprocess.DEVNULL`); `check_build.py` now does.
- **A design list exported by a script can carry BARE ids** (`chest`, `oak_stairs`, `moss_carpet`)
  while the module that drew it added `minecraft:` on the way in: 1,048 of Othplein's 1,501
  `design.json` rows were bare, and written straight into a palette they make WorldEdit print
  `Unknown block chest` and place **air**. Namespace at load time (`if ":" not in head`) and
  assert it on the *decoded* file. A CLI twin that swaps "every state without a namespace" hides
  exactly the entries that were broken — the tell is that the twin wants a spare 1.19 block per
  distinct state (60 here, when the tally said only ~17 ids were modded). Count the states you are
  about to swap and compare that number with the build's own modded-id list.
- The WorldEdit **CLI can only read data versions it ships registries for (≤ 3105)**,
  Validate the encoder with a `mc_version="1.19"` twin of the build and prove the
  1.20.1 file is byte-identical apart from the DataVersion int (that is what
  `verify_suite.py` does). Never "fix" a failure by shipping the file at 3105.
- **Journal every write.** `Build.set` overwrites in silence, so a later element
  can erase an earlier one — a desk's flower pot clobbered by an atrium chain drawn
  afterwards passed a collision check that only ever consulted the *room's* blocks.
  Draw through a wrapper that counts writes per cell and fail the self-check on any
  cell drawn twice.
- `ClipboardFormats.findByFile` returns null for a path that does not exist →
  "Unknown file provided!". Pass the real absolute path.
- Its metadata reader is not the only strictness: `PaletteMax` mismatch and a
  `BlockData` length that is not W*H*L both throw before any blocks load.
- Do not write into a world's region files while the game is running; writing a
  `.schem` into `config/worldedit/schematics/` is safe at any time, but WorldEdit
  caches its schematic list — a newly saved file needs `//schem load` (it re-scans)
  and worlds needing cheats must be reopened via Open to LAN.
- Keep the toolchain and the CLI under `~/Tools/worldedit/` (never in the scratch dir) so cache
  pruning cannot break the validator mid-task. That tree is deliberately self-contained: one
  directory holds the Python toolchain, the gradle CLI project and the CLI's runtime dir.
- Reach the CLI through `~/Tools/worldedit/bin/wecli`, not the binary under `cli/build/install/`:
  the binary recreates a 2 MB data cache and `logs/` in whatever directory it is launched from.
- Editing a `.schem` by hand will not update an already-exported `.nbt` — the two are separate
  files and the export is a one-way conversion. Re-run `schem2nbt.py` after any geometry change.
- **Block-entity blocks (chests, barrels, signs) do not render in a schematic _preview_ at all**, while a paste places them correctly. Create's cannon hologram, Litematica's ghost and WorldEdit's `/preview` all draw them as nothing. When a player says "I didn't see the chests", ask whether they mean the preview or the placed result before touching block ids or states, and hand them one absolute world coordinate to `/tp` to so they can check the real thing. Two round-trips were spent re-authoring a chest bank that was correct from the start.
- A palette entry the pack cannot resolve is replaced with air **and WorldEdit prints `Unknown block <id>` in chat** — so an unresolvable block never fails silently, and that chat line is the cheapest thing to ask for. Modded ids in particular are generated rather than authored: EveryCompat ids read `everycomp:<module>/<wood-mod>/<wood>_<block>` (`q` = Quark, `af` = another_furniture), the module can be switched off in the pack's own `config/everycomp-entries.toml`, and one wrong namespace character is enough to make the block air. Have the player confirm the id in EMI/JEI before it goes in a build.
- Files written to the instance's schematics folder are visible in every world of that
  instance — no need to copy them per world.
- Confidence ladder actually used here: independent decode round-trip < WorldEdit CLI
  "Loaded" < the player's in-game `//schem load` + `//paste`. Only the last one proves
  the game accepts the file; all three passed for this generator on 1.20.1 (DataVersion 3465).

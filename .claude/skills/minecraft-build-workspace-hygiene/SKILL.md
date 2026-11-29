---
name: minecraft-build-workspace-hygiene
description: "Use when pruning or auditing Minecraft build files."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [minecraft, worldedit, housekeeping, schematics, disk]
platforms: [linux]
metadata:
  hermes:
    tags: [minecraft, worldedit, housekeeping, schematics, disk]
    related_skills: [minecraft-schematic-builder, minecraft-build-rendering]
---

# Pruning a Minecraft build workspace

A build workspace accumulates three very different kinds of file — the shipped artifacts, the
evidence for a design review, and the render/byte intermediates that produced them — and they sit
in sibling folders with similar names. This skill is the delete-safely half: which paths are
canonical, how to choose a prune rule that keeps today's work, and how to report the result.
Authoring is `minecraft-schematic-builder`, rendering is `minecraft-build-rendering`.

## When to Use

- "Prune unused and temporary building files", "clean this up", "the disk is full again".
- Before archiving a build or handing an instance over, or when a render tree has grown into
  hundreds of megabytes.

## What is canonical, what is regenerable

| Path | What it is | Delete? |
|---|---|---|
| `<instance>/config/worldedit/schematics/` | the **live** `.schem` library — `schematic-save-dir` in `config/worldedit/worldedit.properties`, resolved relative to `config/worldedit/` | never bulk |
| `<instance>/schematics/` | the `.nbt` library: Create's schematicannon + Litematica's default dir; `archived/` is a deliberate archive, `Buildings/` hand-kept originals | never bulk |
| `<instance>/schematics/uploaded/<user>/` | byte-identical copies the upload plugin makes of the files one level up | md5-verify, then drop the mirror |
| `<instance>/backups/` | world backups (often GBs) | not a build file — leave, mention it |
| `<instance>/hs_err_pid*.log`, `replay_pid*.log` | JVM crash dumps, ReplayMod leftovers | prune |
| `~/Tools/worldedit/vision/out/` | gitignored render scratch: PNGs, `.json` sidecars, throwaway probe scripts | prune by rule |
| `~/Tools/worldedit/builds/` | build sources and design docs — the thing that regenerates everything else | never |
| `~/Tools/worldedit/.supervision/` (gitignored) | round briefs, logs, final reports | keep — they are the record |
| `~/Tools/worldedit/**/__pycache__` | bytecode | always |

Never infer which schematics folder is live from its name: read `schematic-save-dir`. The
instance-root `schematics/` looks more canonical than the nested one and is not where WorldEdit
writes.

## Procedure

1. **Survey before deleting, and size it by date.** `du -sh -- */ .[!.]*/ | sort -h` for the shape,
then inside a scratch dir the only number that matters is which day holds the bulk:
   ```sh
   find out -type f -printf '%TY-%Tm-%Td %s\n' | awk '{b[$1]+=$2;c[$1]++} END{for(d in b) printf "%s %6.1f MB %4d files\n",d,b[d]/1048576,c[d]}' | sort
   ```
2. **Find files by kind, not by name.** `find` for `*.schem`, `*.nbt`, `*.litematic`, and for
   `__pycache__`; read mtimes, because a 700-byte test `.schem` from yesterday and one from a
   `verify_suite.py` run look identical otherwise.
3. **Prove a duplicate before calling it one.** `md5sum` both sides, and keep the copy in the
   folder the game actually reads — dropping the parent because the mirror exists breaks the
   library.
4. **Check what the docs cite.** Grep the reports/briefs/notes for each candidate artifact
   (`grep -rhoE '(vision/)?out/[A-Za-z0-9_./+-]+\.(png|json)' ...`). A render named as *evidence*
   of a defect must stay; a filename printed next to a command line is a reproduction recipe and
   may go — say in the report which of the two you judged it to be.
5. **Prune by rule, never by directory.** Deleting a whole scratch dir throws away the current
   session's renders. The rule that works: *files ≥2 MB older than the current work window,
   excluding the current round's artifact prefix*. Cross-check the exclusion list against the
   newest report — a round's final report owns its own `r4N_*`/`acc_*` evidence.
6. **Write a manifest of absolute paths before touching anything**, print file count and total
   bytes, then act. The manifest is also the restore list.
7. **Trash, don't `rm`** (`trash-put` — standing rule here for small files, and reversibility is
   what makes a 350 MB prune safe). Exception: Shorts render `frames/` dirs are `rm -rf`'d, not
   trashed (user, 2026-11-29: "do not trash frames. delete them to save space."; see
   qc-build-film's archive rule). Pass paths safely:
   ```sh
   xargs -d '\n' -a manifest.abs.txt trash-put
   ```
8. **Verify by reading the manifest back** (`[ -e "$p" ]` per line → `gone: N / N`) and re-check
   the keepers: schematic-library count, today's renders, the round's prefix still present.
9. **Report the space honestly.** Trash sits on `/`, so a prune of `~/Tools` reclaims nothing
   until `trash-empty` — and a blanket empty also deletes unrelated older trash. Give the byte
   split and offer a targeted purge; do not empty the trash unasked.

## Pitfalls

- **`trash-put $(cat manifest)` splits on spaces.** PrismLauncher instance names contain them
  (`CABIN- Create Above & Beyond In Newer`), so the command reports "cannot trash non existent
  Create". Use `xargs -d '\n' -a`.
- **The bulk is a handful of files.** Per-cell verdict JSON for a few-hundred-cell fit-out reaches
  45 MB each and a single full-frame PNG 39 MB; the top five entries can be 90 % of the folder.
  Look at the largest files before inventing a rule.
- **A JSON sidecar belongs to its PNG.** A render writes the image and the `--json` record as a
  pair; delete them together or the survivor cites a picture that is gone.
- **Don't prune a scratch dir mid-render** — compare the newest mtime against the running job
  rather than the directory's own mtime.
- **Regenerable means reproducible-from-source, not "nobody wanted it".** Emitted test schematics
  (`hermes_anchor_test`, `hermes_pipeline_test`, written by `verify_suite.py`) are fair game; a
  demo build's output (`terrain_fit_demo.schem`) is a recent artifact — leave it and mention it,
  don't silently delete someone's last run.
- **World `region/` is not a prune target** and must never be written while PrismLauncher has the
  world open; schematics folders are safe at any time.
- **Report what you kept and why**, not just the command: the canonical paths, the current work you
  spared, and the cited-artifact calls. A prune without that list reads as data loss.

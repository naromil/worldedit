---
name: minecraft-build-rendering
description: "Use when rendering a Minecraft build offline."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [minecraft, rendering, verification, blockstates, voxel]
platforms: [linux]
metadata:
  hermes:
    tags: [minecraft, rendering, verification, blockstates, voxel]
    related_skills: [minecraft-schematic-builder, minecraft-interior-design]
---

# Rendering a Minecraft build offline and reviewing the picture

Anchoring, projecting and drawing a build outside the game so the player can look at it before
spending a paste on it — and so a defect can be *seen* instead of argued about. Authoring the
build and writing the `.schem`/`.nbt` is the other half (`minecraft-schematic-builder`); this skill
is the render-and-review half. The renderer lives in `~/Tools/worldedit/vision/` (`vision.py`,
read-only over the game tree, writes only to `vision/out/`, PRD.md is its spec).

## When to Use

- "What will it look like when pasted?", "is this wall in the right place?", "does the interior
  read?" — any question answered by a picture of the build.
- A render exists and shows something wrong: a face missing, a block flat, a hole in a wall.
- The player is placing a design in the world and you need to know what is still missing, what
  the world already holds, and what the world holds that the design does not.
- Writing or reviewing a block-state renderer yourself.

## Rules

- **Anchor the design or the measurement describes nothing.** A design loaded from a file has no
  site, so every world coordinate — the site offset, an eye position, a look target — points at
  empty space. Load through the build script or pass an explicit site before believing any camera
  or region number. Frame the free camera yourself too: its frame is fixed to the declared volume,
  so it does not auto-zoom, and framing is the eye distance and scale you pass.
- **Read the machine-readable sidecar, not the caption drawn into the image.** Caption digits at
  caption size get misread by an eye and by a vision model alike (`403/58` came back `405/98`).
  Per-cell kind and reason live in the JSON; when you measure the image yourself, crop to the map
  region the JSON reports — the caption panel is ink in the same PNG, and a whole-image metric is
  mostly measuring it.
- **A block is a volume, not a tile.** Under an axonometric camera an axis-aligned box projects to
  a rhombus on top and parallelograms on the sides. Filling each face as the screen-space bounding
  rectangle of its projected corners gives a flat icon per block — the layout still looks 3-D, the
  blocks do not. Judge it by **silhouette shape** (an isometric cube's top row is one corner wide),
  never by face counts, which pass either way.
- **Culling follows the game, not occupancy.** A face is hidden only when the neighbour can occlude
  it *and* its occlusion shape is full at that face. Glass, water, leaves, panes, plants, banners
  and slabs must not cull it; neither must a neighbour the view does not draw — one clipped by the
  view's own cut, or one behind the camera. `references/views-and-culling.md` has the measured
  deltas and the three causes of a missing face.
- **An omitted face must be explained by the blockstate, not by a story about the game.**
  `chiseled_bookshelf`'s base model carries five faces, and the game draws the books and the empty
  slots from `multipart` parts conditioned on `slot_N_occupied` — so the front is missing only in a
  loader that never evaluates those conditions, and "a block entity draws it there" is a wrong
  explanation that survives review because it sounds like the game. Read the blockstate JSON
  before calling an omission faithful. Anything drawn as a stand-in must be named with its own
  reason, and a custom model loader is not a block entity.
- **A blockstate is more than its `variants`.** Parts under `multipart` are conditional geometry:
  `AND`/`OR` lists, a bare property map, `""` for the wildcard, and a JSON `true` meaning the
  property *is* true. Skipping `AND` silently drops the parts behind it and reading `true` as a
  wildcard adds geometry the game never draws — both are the build being blamed for the loader.
  Fences, walls, panes, gates and the chiseled bookshelf are all multipart.
- **A rotation sense is part of the contract, and a sign error is invisible at 0°/180°.** Derive
  `x`/`y` from the blockstate's own values against the base model's geometry (the game's
  `facing=east` stairs put their tall half at `x 8..16`, and `facing=south` asks for `y: 90`, so
  `y: 90` carries east→south), then check an odd quarter turn. The anchors, the derivation and the
  corpus-diff recipe for pricing a whole build are in `references/blockstate-fidelity.md`.
- **Ask the numbers whether the build works, not just whether it looks right.** `--walk` reports
  standing spots the entrance cannot reach, pockets with no way out and covered spots dark enough
  for monsters; only pockets with `design_cells` > 0 are the design's own finding (a whole site
  carries thousands of its own). For a fit-out, pass `--walk-from` a cell inside the door. After
  every edit, `--against git:HEAD:builds/<x>.py` (or the previous `.schem`) lists the findings the
  edit *introduced* — read that list before re-rendering anything.
- **A wall mount hangs from the side opposite its `facing`** — measured on 2,264 mounts in the
  live save, no exceptions. A lantern with a wall beside it but on the wrong side is still a
  floating lantern; the verdict pass now flags it as `unsupported` with "mounted on its <side>".
- **A design generated programmatically must carry complete block states, not bare ids.**
  `minecraft:smooth_stone_slab` with no properties matches no variant key, so the resolver reports
  the cell unresolved and the palette entry the paste carries is one the game may read differently.
  Complete every state from the pack's own blockstate JSON first — the variant key for `variants`,
  the union of the `when` properties for `multipart` — and aim the geometric ones (`facing` into
  the room for anything in the cell's wall plane). 466 of 1466 cells in one fit-out were bare.
- **`--eye`/`--look` are world coordinates; `--zoom`, `--only` and `--focus` are design
  coordinates.** They are different spaces (world = design + the module's `X0/Y0/Z0`), so design
  numbers in the eye render an empty frame. The free camera's frame is the scene's silhouette, not
  a fit, so a camera inside a room needs a tight `--zoom` around that room or ~15 blocks of
  standoff; closer than that the near geometry is clipped to a blur. The `--only y=N` layer is a
  **design** layer — world y minus the module's `Y0` — so a storey whose walk level is world y63 is
  design `y=0`, and picking the layer by its world number renders the one above the furniture, which
  reads as "my furniture is missing".
- **A cell the renderer stands in for cannot be reviewed by eye.** Where a block is drawn as a
  labelled stand-in — a custom model loader, or a model whose file carries no `elements` at all, as
  vanilla chests and beds do because the game draws them from block-entity renderers — the picture
  says nothing about where it sits. One fit-out's whole lighting (111 lamps) was placeholders, so no
  view could show that 71 of a first pass floated; the defect came out of auditing the placed cells
  against the world's own blocks (anything below? anything beside?) — the test a mounted fixture
  must pass. Report the stand-in count separately from the drawn count, and audit those cells
  numerically rather than visually.
- **When the render and the game disagree, the game wins** — and say which one you checked. The
  render is a pre-flight, not the acceptance test; the player's in-game paste is.
- **A door is not a door in this renderer.** Wooden doors (`oak`, `spruce`, `birch`, `dark_oak`),
  iron doors and Create's framed-glass door all resolve as blocks but draw as a red/white
  missing-texture checker — verified with a probe, while trapdoors, stairs, slabs and fences draw
  correctly. A doorway in a design meant to be reviewed visually should therefore be **cut and
  framed** (jambs plus an open hole, the door hung at paste time), or every view reads as though
  the design were broken.
- **A chamfer rule applied to every roof course eats the apex.** Skipping the four corner cells of
  each course is how a hip or pyramid roof reads round, but the final 1x1 course *is* four
  corners, so it vanishes and leaves a one-block hole at the ridge — visible as a dark notch from
  every angle. Skip the chamfer once a course is 2 cells or less across.

- **One yaw shows two faces of four.** The default NE view hides the south and west fronts:
  on 2026-11-22 the watermill's two waterwheels (south face, on the race) were reported
  "missing" from an NE preview. Read the build script's docstring for its features, and render
  `--yaw all` (or the face it names) before calling anything missing.

- **Previewing several buildings: hand over one image** (user, 2026-11-22: "can you put all of
  the previews in one image when previewing multiple buildings?"). Render each build as usual,
  then `python3 sheet.py --out out/<name>_sheet.png "out/a.png=Label A" ...` (from `vision/`)
  tiles them, cropped to each sidecar's map region, one label per tile. Hand over the sheet path;
  the full-size PNGs stay beside it for close looks.

- **`vision/out/` is scratch and it grows into hundreds of MB** — prune it by rule (files ≥2 MB
  older than the current work window, minus the current round's artifact prefix), never by
  deleting the directory, and keep anything a report cites as evidence. `USAGE_NOTES.md` names
  files beside their reproduction command, so those are regenerable, not evidence. The prune
  procedure and the canonical/regenerable map are in `minecraft-build-workspace-hygiene`.

## Review workflow

1. Render the design alone first (what the game will draw), then against the live region (what it
   will do there).
2. Storey by storey: a single storey with the level below ghosted answers "what does this room sit
   on", and `--slice y=N` answers it with the ceiling clipped away. The level contact sheet answers
   "did each floor come out right" in one look only on a small build — one tile framed at a whole
   city's footprint shrinks a room's furniture to a dot, so zoom a building's storey instead.
3. As the world grows, ask the diff view rather than the picture: what still has to be placed,
   what the world already matches, what differs in state, and what the world holds that the design
   does not. That is the question a paste raises.
4. Put design next to world in one composite — same camera, same scale — so a feature can be
   flicked between panels instead of re-found.
5. Interiors: a free camera at roughly eye height above the floor looking down the room, cutting
   the ceiling only when it hides the subject. A camera left at mid-wall height reads as a
   bird's-eye cutaway, not as standing inside.
6. Before handing over: `vision cells --script builds/<x>.py --walk` — is every room the design
   furnishes reachable, and is none of it dark? Add `--grid 5` to any render you will reason about
   cell by cell, so a defect seen in the picture can be named without another render.
7. Finish with the thing the render cannot do: hand the player the in-game check.

## References

- QC (qckit) plans: `p.probe()` renders close-ups of every error-prone joint from random,
  unobstructed angles — run it before the district render (quarterchunk-buildings skill, step 6).
- `~/Tools/worldedit/vision/USAGE_NOTES.md` — field report from the first end-to-end pre-flight
  through this tool: the exact invocations that wasted renders, the workarounds that worked, what
  this pack cannot draw, and a ranked list of what the tool should change.
- `references/views-and-culling.md` — the view/flag table, the review invariants, and the measured
  culling and projection numbers behind "the render looks wrong".
- `references/blockstate-fidelity.md` — the multipart condition grammar, the rotation-sense anchors
  derived from the game's own models, and the corpus-diff recipe for measuring what a resolver
  change moves.

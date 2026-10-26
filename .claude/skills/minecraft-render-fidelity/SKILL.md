---
name: minecraft-render-fidelity
description: "Use when a Minecraft render disagrees with the game."
version: 1.0.0
author: Hermes Agent
license: MIT
tags: [minecraft, rendering, blockstates, models, verification]
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [minecraft, rendering, blockstates, models, verification]
    related_skills: [minecraft-schematic-builder, acceptance-review]
---

# Offline Minecraft rendering that matches the game

For any tool that draws Minecraft blocks without the game — reviewing a build before pasting,
diffing a design against a live world, producing reference images. The failure mode this skill
exists for is a render that is *plausible and wrong*: blocks read as blocks, the palette is
right, and a face, a rotation, or a whole block's geometry is not what the client would draw.

## When to Use

- A player says a rendered build looks wrong: "the bookshelf has no side", "is that normal?",
  "this doesn't match what I see in game".
- Building or reviewing a block-state resolver, a texture/model loader, or a culling rule.
- A render and the game disagree and you must decide which side is broken.

## Rules

**Get geometry from the game's own files, never from a remembered convention.** The client jar
holds the ground truth: `assets/minecraft/blockstates/<block>.json` (which model, which rotation)
and `assets/minecraft/models/block/<model>.json` (the elements). A renderer is trustworthy only
where its resolver provably agrees with those two files, anchor by anchor. Full anchors, tables
and probe recipes: `references/blockstate-model-resolution.md`.

**A missing face is the resolver until proven otherwise.** Before reporting or labelling "the
model draws no face here", read the block state's JSON. A `multipart` block state has no
`variants` key at all — every part whose `when` matches contributes geometry — so a resolver that
evaluates simple property maps but not `AND`/`OR` conditions *silently drops* those parts. That
produces an open face, a missing detail, or a bare box, and it looks exactly like the game model
being incomplete. Anchor: `chiseled_bookshelf`'s front is state-driven
`{"AND": [{"facing": …}, {"slot_N_occupied": …}]}` geometry, not a block-entity renderer.

**Keep block states and block entities apart in every claim you make.** Block states select
geometry and textures; block entities hold data the state does not (a shelf's inventory, a chest's
contents, sign text). A schematic writer that emits no block-entity NBT is why pasted shelves come
back empty — it is not a reason for a face to be missing. Never explain a render defect to the
player by attributing geometry to a block entity unless the model file proves it.

**Rotation senses: `x` first, then `y`, and each is one sign away from mirrored.** `y:90` carries
east→south (clockwise seen from above); `x:90` tips a model's `+y` end toward north. An inverted
sense moves every rotated model in the build — stairs still read as stairs, a rod points
backwards, furniture sits on the wrong side. Anchors are in the reference file.

**Verify state-driven behaviour on the resolved geometry and texture sets, not on pixels.** A
pixel difference is viewpoint-dependent: plates on a block's front differ by 0 px from a camera
that can only see its closed back, which is correct and reads as a bug. Assert cuboid counts,
element positions and texture names from the resolver; use pixels for what is genuinely visual
(legibility, scale, culled area). The same applies to *looking*: pose the QA scene so the face under
test is in view — a shelf placed with its front against a neighbour shows only its carved side
texture, which reads as a rendering defect and is a scene-posing defect. Build the negative twin of
the scene too (same block, the other state) and diff the two renders.

**Every positive assertion needs a negative twin.** "A shelf with slots occupied carries the
occupied texture" also passes for a resolver that applies every branch; pair it with "an all-empty
shelf must NOT carry the occupied texture", which is what distinguishes *evaluating the conditions*
from *ignoring them*.

**Test the odd quarter turns.** A 0°/180° pair (`facing=east` vs `facing=west`) is symmetric under
an inverted rotation sense, so a suite testing only those passes while every 90°/270° block is
mirrored. That is how a rotation sign error survives many rounds of testing.

**Element-level `rotation` and per-face `uv`/`uvlock` are the other family of silently dropped
model data.** `multipart` conditions are one; these are the rest. Vanilla `chain` turns both of its
crossed planes 45° about Y, so the game draws an **X** — a resolver that ignores element `rotation`
draws a **+** in the same cell, and `uv`/`uvlock` decide which way round the texture lands on a
coplanar zero-thickness plane. Both leave the shape recognisable and the look wrong, so no pixel,
silhouette or count check sees them: grep the model JSON for `"rotation"` and `"uv"` before
claiming a block is drawn faithfully. Note the primitive this needs — a rotated element *cannot be
expressed as an axis-aligned box*, so an AABB-only resolver needs a quad path even though a
rasteriser that fills arbitrary projected quads is already able to draw it. Size the gap on screen
before promising the fix. Checklist, sizing recipe and the blast-radius audit:
`references/resolver-change-audit.md`.

## Pitfalls

- Do not label a cell "unrenderable / block entity" as a workaround for geometry you have not
  resolved — the label becomes a false claim about the game, and the player will catch it.
- Citing `unsupported`, `unresolved` or `placeholder` counts as evidence of correctness proves
  nothing: a resolver that drops parts under-reports and one that matches nothing over-reports.
  Read the resolved geometry for the specific state being argued about.
- Modded and resource-pack stacks override vanilla models. Resolve through the instance's real
  stack (jar → mod jars → enabled packs) before concluding the vanilla model is what the game
  draws.
- When the renderer and the game disagree, the game wins — but first check whether the renderer is
  tripping over a *cut or filtered* view (a clipped level, a sliced storey, a free camera behind the
  eye). A culling set built from unfiltered geometry hides exactly the faces the cut exposed.
- **The artifact's declared-limits line is part of its truth claim.** A render that names its
  stand-ins, its missing connected textures and its fixed tint, but silently drops element
  rotations and `uv`, is overstating itself exactly as a wrong face label does. When an audit turns
  up an unapplied model feature, the same change either implements it or adds it to the
  declaration — a gap that is named is an approximation, one that is not is a lie by omission.
- **A count in a machine-readable sidecar must be a measured count under its own name.** A summary
  that prints `counts.get(kind, 0)` reports an *absent* key as a measured zero and cannot be told
  from a real one; a drawing counter that reuses a resolution kind's name for a different set makes
  both unreadable. Store every key the surfaces print, zero included, and reserve kind names for
  kinds.

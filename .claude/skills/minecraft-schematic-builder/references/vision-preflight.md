# Visual pre-flight with `vision/`

Part of the `minecraft-schematic-builder` skill. The procedure for rendering and reviewing lives in
`minecraft-build-rendering`; renderer-correctness rules in `minecraft-render-fidelity`. This file is
the field notes gathered while pre-flighting builds.

## Visual pre-flight — `~/Tools/worldedit/vision/` (offline render)

The class-level rules for a render that has to match the game — multipart conditions, rotation
senses, occlusion, the model data a simple resolver silently drops, and what a render is allowed
to declare as an approximation — live in the `minecraft-render-fidelity` skill. This section is
the tool and the commands.

The paste is the last check, not the first. Before spending one in-game, render the
design offline and look at it — `vision/` resolves every block state through the
instance's real resource stack (vanilla jar → mod jars → the enabled resource packs
in `options.txt` order) and draws an orthographic PNG plus a machine-readable
`render.json` of per-cell verdicts. Read-only over the game tree; writes only to
`vision/out/`.

```sh
cd ~/Tools/worldedit/vision
python3 vision.py build --schem '<game>/config/worldedit/schematics/ab_library_gallery.schem' \
  --paint material --yaw NE --ss 2 --out out/gallery.png          # what the game will draw
python3 vision.py build --schem '<same>' \
  --site '<game>/saves/<world>/region' -119 119 313 \
  --paint verdict --json out/render.json                        # collide/unsupported/mirror
python3 vision.py terrain '<game>/saves/<world>/region' -200 60 240 400   # shaded heightmap
```

- **Use `--paint verdict` (the mode that pays)**: collide = the hall has something in
  that cell (what `self_check()` calls *skipped*, count-equal — disagreements between
  the two are bugs, investigate); unsupported = nothing below and not a hanging id;
  unresolved = a bad id the game would refuse (`Unknown block`), reported with its
  state string, never drawn; mirror = counterpart across a declared axis differs or
  is missing.
- `--arrows` paints a red arrow over every cell whose state carries
  `facing`/`axis`/`hinge`/`rotation` — the cheap way to spot the inverted chair rule
  (a seat's backrest on the `facing` side) that caused the gallery's seating bug.
- `--only y=N` + `--yaw plan` shows one storey with the level below ghosted;
  `--ss 2` supersamples for hairline panes and chains.
- **Probe every id you mean to design in before drawing anything** — `scripts/resolve_probe.py`
  prints `ok` / `NOGEOM` / `UNRESOLVED` with the resolver's own reason for each state. Two
  classes bite, and both render as a labelled stand-in rather than failing the build: (a) an
  **added model loader** — Rechiseled's `*_connecting` paving, which is this pack's dominant
  street paving, is a `fusion:connecting` model and resolves with no geometry at all; (b) a
  **bare id for a multipart block** — `minecraft:stone_brick_wall`,
  `createdeco:andesite_catwalk_railing` and the pack's `amendments:wall_lantern` have no
  geometry until they carry their `up`/`east`/`north`/`south`/`west` props, so give a wall
  those props or use `minecraft:lantern` where a wall lamp is wanted. An id the world really
  contains can still miss offline (`minecraft:pearlescent_froglight` → "no variant matches
  state"): swap in the sibling the same palette uses (`sea_lantern`).
- **Keep the real ids in the artifact; substitute for the render only.** Put the stand-ins in a
  `SUB` dict applied inside `build()` behind an env flag (`QC_RENDER=1`), print them in the
  handover as a declared deviation, and never design in the substitute — the `.schem` is what
  gets pasted, so a palette chosen for the renderer's convenience ships the wrong blocks.
- **Do not dress a flat design in context geometry.** Two building faces either side of a road
  cell (a "street canyon") hid the entire road in the SE isometric, and the walls also read as
  the design in the picture. Render the cell alone, and let the caption say what surrounds it.
- **`--pitch` and `--px-per-block` fight.** The frame is the design's declared volume x
  `--px-per-block`, so raising the pitch widens the projection past the frame and crops the
  design at its edges. Keep the default pitch, or drop `--px-per-block` when you raise it.
- **The caption is half the PNG.** The drawing occupies `meta.map_w` x `meta.map_h` at the
  top-left (or above the caption when the map is portrait); every contact sheet crops to that.
  Compose review sheets with `scripts/contact_sheet.py` — tiles cropped, padded and labelled
  there, because the render's own caption cannot be turned off and mislabels are worse than no
  labels. That helper reads the `.json` sidecar, so pass `--json` on any render destined for a
  sheet; without one, the drawing ends at the first fully-empty pixel column past x≈150 (the
  caption's text fills every column to its right) — crop there and the tile is clean.
- **Price a render before starting it.** One yaw per invocation at `--ss 1` and `--px-per-block
  4..6` is the working setting: cost grows with pixels *and* with distinct states, so `--yaw all`
  (four frames) at `ss 2` on a 61x121x61 / 440-state box overruns a 3-minute call, while one yaw
  of the same box is ~105 s at ss 1 and ppb 4, and a 41x106x41 box ~40 s at ppb 6. Shrink the box
  rather than the quality, and run long renders with a generous timeout instead of retrying smaller.
- The harness `python3 check_vision.py` runs the PRD acceptance tests (render ≡
  ASCII, collide == assertion, facing semantics, cullface, zero unresolved on the
  shipped palettes). Run it after touching assets.py/raster.py.
- Declared limits (they appear in `render.json`, not as lies): block entities draw
  as a placeholder box, no CTM/connected textures, fixed plains tint on
  grass/leaves/water, element-level `rotation` and per-face `uv`/`uvlock` not applied.
  Keep that list complete — an unapplied model feature the render does not name is the
  same defect as a wrong face label. Where the render and the game disagree, the game
  wins.
- **Occlusion is the renderer's most fragile rule — assert it against the game's own
  rule, not against pixel counts.** The game hides a face only when the neighbour can
  occlude *and* its shape is a full face in that direction (`Block.shouldRenderFace`).
  Two bugs of this class passed a suite that counted pixels, silhouettes and cull
  totals, and were found by the player's eye, not the harness: (a) culling against
  cells the view does not draw — `--slice y=N`, `--only y=N` and the free camera's
  behind-the-eye skip filter the *drawing* list while the culling set came from the
  whole scene, so every face a cut exposed got hidden and you saw the background
  through the block (a 2-high column clipped to one block painted 301 px where the same
  column with that block deleted painted 449); (b) culling against any occupied cell
  rather than an occluding one, so glass, potted plants and banners each ate their
  neighbour's face (406/348/440 px against 449 alone). The cheap catch for (b) is a
  **monotonicity test**: adding a see-through or inset block must never *reduce* the
  the painted area. Any check that only counts what was drawn cannot see either bug.
  - **The variant `x`/`y` rotations have a sense, and it is not guessable.** Both matrices in
    this renderer were written with the sign reversed, so every rotated model drew mirrored
    while its faces kept the names the angle asked for — a picture that looks entirely
    plausible. Anchor each on the game's own files instead: `oak_stairs` asks `y: 90` for
    `facing=south` and its base model's tall half sits at `x 8..16`, so `y: 90` must carry
    east→south; a rod's `facing` is the direction it *points*, so `end_rod`'s 4x4x1 mount
    plate (the element carrying `cullface: down`) lands at the far end and `lightning_rod`'s
    4x4x4 tip at the near one; `oak_button[face=wall]`'s body must end against its wall.
    Apply x first, then y. **Test at 90°, never only 0°/180°**: a rotation check built from
    `facing=east`/`west` is mathematically blind to a sign error, which is exactly how one of
    these bugs survived every round of its own harness.
  - **Model data a simple renderer quietly drops, and the symptom**: element-level `rotation`
    (vanilla `chain` rotates both crossed planes 45° about Y — so a chain is an **X**, and
    drawing them axis-aligned gives a **+**) and per-face `uv`/`uvlock` (they decide which way
    round the rod rects come out on coplanar zero-thickness planes). Both leave the *shape*
    right and the look wrong, so no pixel or count check catches them: grep a model's JSON for
    `"rotation"` / `"uv"` before claiming it is drawn faithfully.
  - **Measuring a fix's blast radius**: resolve every *distinct* state in the design **and** in
    a world box around it, once per commit, and diff stable numeric digests, counting in code.
    Three traps produced a wrong report here: reading the frozen room snapshot instead of the
    design module (wrong scope, 23 states instead of 31), a digest formatted with `%.2f` where
    `-0.00` vs `0.00` reads as a change (signed-zero dust makes a fix look like it moves blocks
    it does not), and `diff | grep -c` over those digests as the tally. Always quote the
    denominator with the count.
  - **In a machine-readable sidecar, one word must mean one quantity.** A count printed as
    `counts.get(kind, 0)` cannot be told from a measured zero when the key is simply absent —
    store every key the summary prints, zero included — and a drawing counter reusing a
    resolution kind's name (`meta.faceless` for cells drawn with no geometry beside
    `counts.faceless` for a kind) makes both unreadable. Names that read as kinds are reserved
    for kinds.
- **The review views** (all in `vision.py`): `--paint diff` (match / differs / missing /
  extra against the world), `--compare world|design|diff|all` (side-by-side panels, one
  camera and one scale, rectangles declared in `meta.panels`), and
  `--eye x,y,z --look x,y,z [--fov]` (free perspective camera for looking *inside*, in world
  coordinates by default — add `--eye-space design` to give them in the design's own frame, the
  one `--zoom`/`--only`/`--focus` use, so the whole command line stays in one space; the
  frame is fixed at the design's declared volume x `--px-per-block`, so framing is the
  eye distance's job — stand at player eye height, 1.6 above the floor, or the view
  reads as a flat cutaway — and `--yaw`/`--levels` are refused with a reason). The
  numbers printed inside a PNG are caption-sized and get misread by eye *and* by vision
  models: `render.json` is the record, the caption is decoration.
- **What the interior camera is for, and its four limits.** It is a real perspective camera —
  faces culled against the eye, painter-sorted by eye distance, perspective-correct UVs — and it
  answers what no isometric view can: sightlines down an aisle, whether a room reads as enclosed,
  how furniture sits against a wall. Before trusting an interior frame: the frame is the design's
  silhouette at `--px-per-block` while `--fov` only sets its angular height, so you cannot compose
  the shot and a wide fov lets the near floor eat half the picture; an eye three blocks above the
  floor reads as a doll's-house slice, so compute the height (floor level + 1.6); an eye that lands
  inside a solid cell is detected and *declared in the caption* but the frame is unusable — re-aim
  rather than debug it; and the caption takes a large share of an interior frame (there is no
  caption-off), so take the numbers from `render.json`.
- **Rechiseled blocks render as slivers, not surfaces, and that is not the loader's fault alone.**
  Every variant — the `*_connecting` family *and* the plain ones (`stone_small_bricks`,
  `stone_tiles`, `cobblestone_brick_paving`) — is drawn through the mod's own model layer:
  `*_connecting` reports `no model geometry … custom model loader 'fusion:model'`, and the plain
  ones resolve `ok` but draw as a slab-like bar per block, so at 1:1 a whole floor of them comes
  out as venetian blinds. That is most of Othplein's road surface. Design in the real ids and
  substitute **vanilla** blocks for the picture only (`qcroads.SUB` behind `QC_RENDER=1`: paving →
  `polished_andesite`, kerb → `stone_bricks`, accents → `cobblestone`, glowstone tiles →
  `glowstone`), chosen for *contrast between courses* rather than likeness, since the road's whole
  read is carriageway vs kerb vs pier at three textures. Say in the handover which were stand-ins.
  - The same trap for **Create's track**: `create:track[shape=xo]` resolves `ok` but its model is
    built from element-level rotations the renderer does not apply — two straight rails come out
    as a scatter of ties. Substitute `minecraft:rail[shape=east_west,waterlogged=false]` for the
    picture and keep the real id in the file.
  - Blocks that resolve to no geometry for a **different** reason, all found the same way: a bare
    `minecraft:stone_brick_wall` / `oak_fence` needs its connection properties
    (`[up=true,east=low,north=low,south=low,west=low,waterlogged=false]`);
    `createdeco:andesite_catwalk_railing` needs the east/west pair it spans (all-false = nothing);
    `amendments:wall_lantern` has no model at all offline (use `minecraft:lantern` in a render-only
    frontage); and `minecraft:pearlescent_froglight` comes back **unresolved** — "no variant matches
    state" — even though the world contains it, so draw a kerb light as `sea_lantern`.
  - A **lintel or beam is reported `unsupported`** by the per-column check (12 cells for a 9-wide
    beam carried on three pillars). That is the model's rule, not a mistake: say so instead of
    rebuilding a real lintel into stilts.
- A model that genuinely omits a face must be *named* in `render.json` and the caption,
  never filled with invented geometry — but check `multipart` before blaming a block
  entity. Vanilla `chiseled_bookshelf` looks like a five-face box with an open front and is
  *not* drawn by a block entity: its blockstate is 52 `multipart` parts, one per slot,
  conditioned `{"AND": [{facing}, {slot_N_occupied}]}` and textured
  `chiseled_bookshelf_occupied` / `_empty`. A loader that evaluates plain property maps and
  lists but not the `AND` key resolves the shelf to its base model alone — front missing, an
  occupied shelf pixel-identical to an empty one, and the plausible-sounding excuse ("a
  block entity draws it there") false. What a paste genuinely cannot carry is the shelf's
  *inventory* — the block entity — so `slot_N_occupied` returns false in the world and every
  shelf shows up as a state mismatch in a design-vs-world diff. Same trap for every
  `multipart` blockstate: fences, walls, panes, gates, redstone. And a JSON `true` in a
  `when` map means the property *is* true — only `""` is the wildcard — so treating `true`
  as "any value" applies parts that should not apply (a Quark framed pane with `west=false`
  grew a west arm) and, when it returns early, silently ignores the rest of the condition.

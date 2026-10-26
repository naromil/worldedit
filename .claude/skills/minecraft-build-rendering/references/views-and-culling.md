# Views, invariants and culling

Depth for the parent skill: which view answers which question, what each output field means, and
the culling and projection rules that explain most "the render is wrong" reports. Those rules are
Minecraft's own, so they apply to any renderer you write or review.

## Which view answers which question

| question | invocation |
|---|---|
| what will the game draw? | `--paint material` (default), `--yaw NE`; `--yaw plan` for the footprint |
| did each storey come out right? | `--levels` — one labelled plan tile per design level, same footprint |
| where are the problems? | `--paint verdict` — legend, plus per-cell kind/reason in the JSON |
| what has still to be placed? | `--paint diff` — `match` / `differs` / `missing` / `extra`, drawn opaque |
| design next to world | `--compare world\|design\|diff\|all` — 2-3 panels, one camera and scale, panel rects in `meta.panels` |
| stand inside the room | `--eye x,y,z --look x,y,z [--fov 70]` — real perspective, world coordinates |
| one floor, or a cutaway | `--only y=N` (level below ghosted), `--slice y=N` (clip above) |
| read one object | `--zoom x0,y0,z0,x1,y1,z1`, or `--focus x,y,z --span N` at a higher scale |
| tell same-material blocks apart | `--edges auto` (off in plan view; the resolved state is always in the caption) |

## Reading the output

`--paint diff` counts, worth remembering for one build so a later render stays comparable:
`match` = the world holds that cell identically, `differs` = held with another state, `missing` =
design cells not yet in the world, `extra` = world cells inside the site box the design does not
occupy. `match + differs + missing` equals the design's cell count, and with no world offered the
answer must be `0 / 0 / all / 0`. For the gallery hall that came out `403 / 39 / 58 / 854`.

The caption strip states the resolved state of every view flag (paint, ghost, edges, view, site,
scale, camera) and the approximation line repeats the counts on stderr — a render must never lie
about its own settings. Read the *settings* there, the *numbers* from the JSON.

## Three causes of a missing face

Re-authoring a build because a render shows a gap is usually wrong: a bad cull looks identical to
bad geometry. Check, in this order:

1. **Occupancy culling instead of occlusion.** The game hides a face only when the neighbour
   `canOcclude()` *and* its occlusion shape is full at that face (`Block.shouldRenderFace`).
   Culling on mere occupancy eats the faces beside glass, water, leaves, panes, plants, banners and
   slabs. Diagnose with a one-block delta: a lone stone paints 449 px, and adding glass, a potted
   plant or a banner *reduced* the pair to 406 / 348 / 440 px. Adding geometry can only ever add
   pixels — a smaller number proves a face was culled, and the same delta names which neighbour
   kind is responsible.
2. **Culling against cells the view does not draw.** A cut (`--slice`, `--only`) filters what gets
   drawn; if the culling set is still built from the whole scene, the face the cut just exposed is
   culled against the block that was removed and you see straight through. The free camera skipping
   cells behind the eye is the same class. Measured: a 2-high column clipped to its lower block
   painted **301 px**, where the same column with the top block physically deleted paints **449** —
   148 px of missing top face, visible as a V-notch in the silhouette. The control is to build the
   comparison with that element actually removed and require a match.
3. **The model genuinely omits the face** — see below. Only this cause is the build's or the asset
   stack's business.

## Isometric geometry: bounding-box fills look like 2-D icons

An axis-aligned box's faces project to a rhombus (top) and parallelograms (sides) under an
axonometric camera — never to axis-aligned rectangles. Filling each face as the screen-space
bounding rectangle of its own projected corners draws one flat tile per block: the layout reads
3-D, the blocks do not.

Measure it by shape, not by statistics. A texture's own tones split a single face across several
luminance values, so a histogram over a block's pixels cannot count its faces — a metric of that
kind reported "the top face is a sliver" while the real defect was elsewhere. The discriminating
measurement is the silhouette: an isometric cube's silhouette is a hexagon whose top row is one
corner wide (`top row 2/23 px` when correctly filled, against a full-width top row for a
bounding-box fill).

## Models that omit faces, and blocks that are not geometry

- `minecraft:chiseled_bookshelf`'s base model carries five faces, and the game draws the books and
  the empty slots from `multipart` parts conditioned on `slot_N_occupied` (each is an `AND` of
  `facing` and the slot property). A see-through shelf front therefore means the loader never
  evaluated those conditions — it is a defect, not fidelity, and "a block entity draws it there"
  is a wrong reason that reads as plausible. What a paste genuinely cannot carry is the shelf's
  *inventory* (block-entity data, which some writers omit), so the pasted shelf comes back with
  every slot empty and its `slot_N_occupied` flags read as state mismatches. Draw the parts, or
  label the cell with the true reason. A plain `minecraft:bookshelf` has all six faces.
- Derive the expectation from the blockstate file before accepting either story;
  `references/blockstate-fidelity.md` has the multipart grammar and the anchors.
- A cell whose model resolves to no geometry at all is not a block entity by default: a custom
  model loader, a switched-off compatibility module and a missing asset each yield no cuboids, and
  each needs its own reason in the output. Labelling every modelless cell "block entity" sends the
  player hunting block-entity data that is not involved.
- Blocks whose model resolves through several overlapping variants (plain `stone`) are harmless to
  look at but inflate any per-face count — so never read face counts as a geometry measure.

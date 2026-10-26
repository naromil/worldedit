# Auditing a resolver or renderer change

Depth for the two questions that follow any change to a block-state resolver or rasteriser:
*is this fix complete*, and *what else did it move*.

## What the resolver silently drops — the checklist

Each of these leaves the shape recognisable and the render wrong, so no pixel, silhouette or
count check sees it. Read the block's JSON and grep for the key before claiming fidelity.

| source key | what it means | symptom when dropped |
|---|---|---|
| `multipart[].when` with `AND` / `OR` | which parts contribute geometry | an open face, a missing detail, a bare box |
| `when` map value `true` / `false` | the property *is* that value | `""` is the wildcard; treating `true` as wildcard applies parts that should not apply |
| `elements[].rotation` | the element is turned (a chain's planes are 45° about Y) | crossed planes look axis-aligned: an X drawn as a `+` |
| `faces[].uv`, variant `uvlock` | how the texture rect lands on the face | correct shape, wrong/mirrored texture on coplanar zero-thickness planes |
| variant `x` / `y` | the whole model is rotated | every 90°/270° block mirrored (see SKILL.md) |
| `cullface` | which neighbour may hide the face | faces drawn that the game hides, or hidden that it draws |
| `resolved multipart` count vs the base model | a part applied that should not be | one extra arm on a fence, pane or wall |

The last row is the cheap general smell: resolve the state and compare its element count against
the base model's. Fewer elements than the model file has elements-plus-parts means a part was
dropped; more means one was applied twice.

## Sizing a gap before promising the fix

A dropped feature is not automatically worth a round. Measure the on-screen difference with the
camera's own projection function rather than arguing about it: project the feature's endpoints in
both configurations and divide. A rotated plane is genuinely narrower or wider than its
axis-aligned twin (a 45° diagonal of the same 3D length is ~1.22× the screen width of an axis
edge in an isometric view), so the number tells you whether the user will see it.

Decide the fix's shape from the resolver's *primitive*: an element rotation cannot be expressed as
an axis-aligned box, so an AABB-only cuboid model needs a quad path — but a rasteriser that fills
arbitrary projected quads with an exact UV sample needs no change at all. Say which side of that
line the work is on before estimating it.

## Measuring the blast radius

Resolve every *distinct* state in the corpus under the old and the new code and compare per-state
digests. Four ways the measurement lies:

1. **The corpus is the wrong artifact.** A frozen snapshot that *resembles* the corpus (a saved
   world region) is not the corpus (the design module that generates it) — the two contain
different state sets. Write the corpus definition down (`design module's blocks` plus `world box
   x0..x1, y0..y1, z0..z1`) and quote it with the count.
2. **The digest renders a difference that is not there.** Formatting with `%.2f` prints `-0.00`
   for a signed zero and `+0.00` for an unsigned one, so a rotation-snapping change looks like it
   moved blocks it did not. Normalise signed zero and compare numerically at a fixed precision.
3. **The tally comes from text.** `diff | grep -c` over formatted digests counts dust. Count the
   differing items in code, over sets you built, and report added/removed/moved separately.
4. **The change is attributed to the wrong commit.** Diff *adjacent* commits to attribute each
   move to one fix; diffing across several merges attributes everything to the newest one.

Report it as `N of M distinct states moved, corpus = <definition>`, and name the block types.
`0 of 31` and `14 of 31` are both findings; an unquoted count is not.

## The declared-limits audit

A render that ships a limits line ("stand-ins, no CTM, fixed tint") is making a claim about its
own fidelity. Walk the checklist above and check every entry appears in that line. Finding an
unapplied feature mid-audit is a two-part fix: implement it, or name it — a gap that is declared is
an approximation, and one that is not is an overstatement in the same class as a wrong face label.

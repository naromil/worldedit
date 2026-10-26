# Cape Haven — island town at (700, 4044)

Built for the **Above and Beyond** (Create: Above & Beyond) world, on the small
natural island in open ocean that carries the player's old stone-brick plaza.

| | |
|---|---|
| **Build script** | `/home/naromil/Tools/worldedit/builds/cape_haven.py` |
| **.schem (WorldEdit)** | `…/minecraft/config/worldedit/schematics/cape_haven.schem` |
| **.nbt (Create / Litematica)** | `…/minecraft/schematics/cape_haven.nbt` |
| **Paste anchor** | world **(700, 64, 4044)** |
| **Box** | 173 × 35 × 157 blocks — x 608–780, **y 59–93**, z 3980–4136 |
| **Contents** | 210 400 blocks (78 % air), 73 palette entries, DataVersion 3465 (1.20.1) |

Full instance prefix for both files:
`/ntfs/_naromil/Minecraft/PrismLauncher/instances/CABIN- Create Above & Beyond In Newer/minecraft/`

---

## 1. WorldEdit (.schem)

```
//limit 1000000
//schem load cape_haven
```
Stand at **700, 64, 4044** (that is the plaza's old surface + 1, on the megatorch
column) and:

```
//paste
```

The schematic carries a negative offset (−92, −5, −64), so the paste lands exactly
on x 608…780 / y 59…93 / z 3980…4136 no matter where in the box you stand — but it
is cleanest from the anchor. `//paste` writes the schematic's air too, which is what
clears the old tree canopies out of the footprint; use `//paste -a` if you would
rather leave what is already there alone.

While the game is running, nothing has been written to the world by the build —
the schematic is a file, the region reads came from a copy in
`~/.hermes/cache/scratch/capehaven/region/`.

## 2. Create (Schematicannon) / Litematica (.nbt)

`cape_haven.nbt` already sits in `minecraft/schematics/`, so both mods find it
without moving files:

* **Litematica** — `M` → *Load Schematics* → `cape_haven`. The file has no
  position tag, so set the placement origin to the box's own min corner:
  **x 608, y 59, z 3980**. Enable *Paste* / *Schematic Rebuild* to place it.
* **Create** — Schematicannon + Schematic Table, load `cape_haven`, and anchor it
  at the same corner (608, 59, 3980).

---

## 3. What is there

**Streets and squares**
* A **market square** (45 × 31) of stone brick with a kerbed edge, a fountain (4
  water jets on a lantern-lit plinth) and eight market stalls, sitting exactly
  where the player's plaza was, brought up to the surrounding ground level.
* A road network: north row, mid-island lane, quay lane, harbour lane, west and
  south lanes — coarse-dirt paving with cobble kerbs, lantern posts every 9 blocks
  and cobblestone stair treads wherever the ground steps.

**Buildings** — 42 in total
* **Town hall** (29 × 17) — 2 storeys, clock tower, arcade of pillars, raised
  lantern ridge.
* **The Haven Arms**, a 2-storey inn (19 × 19) with an awning and a sign board; it
  was asked for 3 storeys and clamped to 2 so its roof cap stays clear of the
  viaduct.
* **Warehouse** at the harbour head (23 × 17, 2 storeys) with a gable roof.
* **Chapel** (21 × 13, 2 storeys) with a 7 × 7 bell tower and spire.
* **Windmill** with a turning stage and four wool sails.
* **Lighthouse** on the north cape: banded tower, gallery, lamp room.
* 15 town houses (13 × 11) and 27 cottages (9 × 7), each with a walled garden, a
  door derived from the vanilla village door `facing` rules, a glazed frontage, a
  gable roof in one of four roof styles (red terracotta, brown terracotta, dark oak
  planks, deepslate tiles), and — 70 % of the time — a brick chimney.
  Across the town, most buildings are single-storey; ten are two-storey (the inn,
  warehouse, chapel, town hall and a handful of taller houses and cottages).

**Harbour**
* A cobbled quay wall with stone-brick coping, three **planks piers** (each built
  outward from its own stretch of shoreline), moored rowing boats, a crane, and
  crate/market cargo stacks.

**Grounds**
* 122 trees (oak, spruce, birch, dark oak) and 38 flower clumps.
* 2 fenced wheat plots.
* Benches and lamp posts around the square.

## 4. What was preserved

* The **elevated Create rail complex** crossing the island: every one of its
  1 036 blocks between world y 79 and y 93 is reproduced verbatim inside the
  schematic (all of dy 20–34). Its deck at **y 94–95** lies just *above* the paste
  box, so it is not touched at all — the reproduced pillars (tops at y 93) meet it
  exactly, with no seam.
* The player's **megatorch** was at (700, 64, 4044). Because the square was raised
  to the surrounding ground level, the torch is re-seated on the new square paving
  at **world y 69** rather than left buried at its old height. Delete the one
  `torchmaster:megatorch` block in the schematic if you would rather keep the old
  position.
* The **plaza's location and paving material** are the market square's; the old
  y63 floor itself is inside the paste volume and is replaced.

## 5. Regenerating / re-validating

```
cd /home/naromil/Tools/worldedit
python3 builds/cape_haven.py          # redesign + rewrite both files
python3 check_build.py builds/cape_haven.py    # RESULT: ALL CHECKS PASS
python3 verify_suite.py                        # RESULT: ALL CHECKS PASS
```

`cape_haven.py` prints its own self-check (overlapping claims, clobbered blocks,
anything above the height cap) and exits non-zero if it is unhappy. Preview
images from the last session are in `~/.hermes/cache/scratch/capehaven/`:
`plan.png` (top-down) and `section.png` (two vertical cuts).

## 6. Known limits

* The **sea floor and the island's subsurface** are written as plain stone from
  y 59 upward for every land column, so caves and ore in that volume are replaced.
  Shrink `VOLUME`'s lower bound in the script if you want the natural rock left
  alone.
* Water inside the box is written back as source water (`level=0`).
* Buildings are **1–2 storeys** because the design keeps everything under world
  y 93 (the rail viaduct's own level); only the civic buildings reach that high.

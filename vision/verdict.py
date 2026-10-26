"""verdict.py — the four machine verdicts + mirror-diff highlight + JSON sidecar.

verdicts(design, existing, mirror_axis=None) -> {(x,y,z): (kind, reason)}

  collide      cell in both design and existing (Create resolves it; //paste -a
               keeps the existing block) — count must equal the build's own
               self_check() skipped list (A2).
  unsupported  no block below and not a chain/hanging/lantern-above case.
  unresolved   id or state the stack cannot find — the offline twin of
               WorldEdit's `Unknown block <id>` chat line.
  inferred     state the build script authored from a guess (opt-in; scripts
               mark these — none yet: reserved).
  mirror       cells where the declared axis's mirrored counterpart differs.

Kind precedence: unresolved > collide > unsupported > mirror.
"""
from __future__ import annotations

import json

import assets as assets_mod

HANGING_PREFIXES = ("minecraft:chain", "create:",)   # refined below


def _name(state: str) -> str:
    return state.split("[")[0]


def _props(state: str) -> dict:
    if "[" not in state:
        return {}
    body = state.partition("[")[2].rstrip("]")
    out = {}
    for part in body.split(","):
        if part:
            k, _, v = part.partition("=")
            out[k] = v
    return out


def _hangs(state: str) -> bool:
    n, p = _name(state), _props(state)
    if n.endswith("_chain") or n == "minecraft:chain":
        return True
    if n.endswith("lantern") and p.get("hanging") == "true":
        return True
    if p.get("hanging") == "true":
        return True
    return False


def _needs_support(state: str) -> bool:
    """Blocks the game pops when the block below breaks."""
    n = _name(state)
    tail = n.rsplit(":", 1)[-1]
    if tail.endswith(("_carpet", "_pressure_plate", "_sign", "_banner",
                      "torch", "redstone_wire", "rail", "sugar_cane",
                      "kelp", "seagrass", "flower", "sapling", "_door",
                      "_trapdoor", "lever", "button", "tripwire")):
        return True
    if _hangs(state):
        return False
    return True


# Blocks that hang on a wall by their back. Measured on the live save around the
# Othplein site (2,264 cells: 1,984 amendments:wall_lantern, 180 wall_torch, 59
# ladders, signs, buttons, levers): every one has a block on the side *opposite*
# its `facing`, and the game pops the block when that neighbour goes.
_WALL_MOUNT_TAILS = ("wall_torch", "wall_lantern", "ladder", "wall_sign",
                     "wall_hanging_sign", "wall_banner", "wall_skull", "wall_head",
                     "tripwire_hook", "wall_fan")
_STEP = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0),
         "east": (1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}
_BACK = {"north": "south", "south": "north", "west": "east", "east": "west"}


def attach_side(state: str):
    """-> the side ('north'..'down') a mounted block hangs from, or None.

    `face=floor|ceiling|wall` (buttons, levers, grindstones) names it outright; a
    wall mount without `face` hangs from the side opposite its `facing`.
    """
    p = _props(state)
    face, facing = p.get("face"), p.get("facing")
    if face == "floor":
        return "down"
    if face == "ceiling":
        return "up"
    if face == "wall" and facing in _BACK:
        return _BACK[facing]
    tail = _name(state).rsplit(":", 1)[-1]
    if facing in _BACK and tail.endswith(_WALL_MOUNT_TAILS):
        return _BACK[facing]
    return None


def _prop_diff(design_state: str, world_state: str):
    """-> [(key, design_value, world_value)] for every property that differs."""
    d, w = _props(design_state), _props(world_state)
    return [(k, d.get(k), w.get(k)) for k in sorted(set(d) | set(w))
            if d.get(k) != w.get(k)]


def _mismatch_reason(design_state: str, world_state: str) -> str:
    """Human reason for a cell whose state differs from the world's."""
    if _name(design_state) != _name(world_state):
        return (f"state mismatch: world has {world_state}, "
                f"design wants {design_state}")
    diffs = _prop_diff(design_state, world_state)
    body = ", ".join(f"{k} {a} -> {b}" for k, a, b in diffs) or "properties differ"
    # The `slot_N_occupied` flags ARE block states: a paste carries them. What a
    # paste from this build cannot carry is the shelf's *inventory*, which is
    # block-entity data — our own schemgen writes none (WorldEdit's v2 .schem has a
    # `BlockEntities` list, we leave it empty). Say so only for that case: a plain
    # property diff — a stair's facing — explains itself, and calling a stair a
    # block entity would be false.
    note = (" (the slot flags are block states; what a paste from this build cannot "
            "carry is the shelf's inventory — block-entity data our own schemgen "
            "writes none of, though the v2 .schem format has a BlockEntities list "
            "for it)"
            if diffs and all(k.endswith("_occupied") for k, _a, _b in diffs) else "")
    return (f"state mismatch: {_name(design_state).rsplit(':', 1)[-1]} {body}{note}")


def world_status(design_state: str, world_state: str) -> str:
    """-> 'already_in_world' | 'state_mismatch' for a cell the world holds.

    The one place the design-vs-world comparison is made, so `--paint verdict`
    and `--paint diff` can never classify the same cell differently: the verdict
    paint names these two classes already_in_world / state_mismatch, the diff
    view names the same cells match / differs.
    """
    return "already_in_world" if world_state == design_state else "state_mismatch"


DIFF_KINDS = ("match", "differs", "missing", "extra")


def diff_kinds(design: dict, existing: dict) -> dict:
    """-> {cell: (kind, reason)} for the diff view (A10), one entry per drawn cell.

    match / differs are `world_status`'s two classes and carry the same reasons
    the verdict paint gives them — the same comparison, so the diff view and the
    verdict paint agree cell for cell. `missing` is a design cell the world does
    not hold yet (what a paste would still have to place); `extra` is a world cell
    the design does not occupy (the world's own surplus inside the site box).
    Every design cell lands in exactly one of match / differs / missing, so those
    three always sum to the design's cell count; `extra` cells exist only in the
    world. The shape matches `verdicts`' (kind, reason), so `render(paint="diff")`
    consumes it with the same machinery the verdict paint uses.
    """
    out: dict = {}
    for cell, state in design.items():
        world_state = existing.get(cell)
        if world_state is None:
            out[cell] = ("missing", "in the design, not in the world — a paste "
                                    "would place it here")
        elif world_status(state, world_state) == "already_in_world":
            out[cell] = ("match", f"already in the world: {state}")
        else:
            out[cell] = ("differs", _mismatch_reason(state, world_state))
    for cell, state in existing.items():
        if cell not in design:
            out[cell] = ("extra", f"in the world, not in the design: {state}")
    return out


REVISION_KINDS = ("unchanged", "changed", "added", "removed")
# the kinds whose appearance or disappearance between two revisions is news
FINDING_KINDS = ("unresolved", "collide", "unsupported", "state_mismatch", "mirror")


def revision_kinds(new: dict, old: dict) -> dict:
    """-> {cell: (kind, reason)} for `--against`: one design against an earlier one.

    The same partition as `diff_kinds`, read between two revisions instead of
    design and world: every cell of either revision lands in exactly one of
    unchanged / changed / added / removed, so unchanged + changed + added is the
    new revision's cell count and unchanged + changed + removed the old one's.
    """
    out: dict = {}
    for cell, state in new.items():
        before = old.get(cell)
        if before is None:
            out[cell] = ("added", f"new in this revision: {state}")
        elif before == state:
            out[cell] = ("unchanged", state)
        else:
            out[cell] = ("changed", f"was {before}, now {state}")
    for cell, state in old.items():
        if cell not in new:
            out[cell] = ("removed", f"gone in this revision, was {state}")
    return out


def revision_report(new: dict, old: dict, rev: dict, flagged_new: dict,
                    flagged_old: dict, limit: int = 50) -> dict:
    """-> the sidecar's `revision` section: counts, where the edit landed, and
    which findings the edit introduced or cleared, cell by cell.

    A finding is "introduced" when a cell carries a FINDING_KINDS verdict now that
    it did not carry (with that kind) before, and "cleared" the other way round —
    so an edit that moves an unsupported lamp shows up as one of each.
    """
    counts = {k: 0 for k in REVISION_KINDS}
    for kind, _reason in rev.values():
        counts[kind] += 1
    touched = [c for c, (k, _r) in rev.items() if k != "unchanged"]
    box = None
    if touched:
        box = [min(c[0] for c in touched), min(c[1] for c in touched),
               min(c[2] for c in touched), max(c[0] for c in touched),
               max(c[1] for c in touched), max(c[2] for c in touched)]

    def findings(flagged):
        return {c: kr for c, kr in flagged.items() if kr[0] in FINDING_KINDS}

    now, before = findings(flagged_new), findings(flagged_old)
    introduced = sorted(c for c, kr in now.items()
                        if before.get(c, (None,))[0] != kr[0])
    cleared = sorted(c for c, kr in before.items()
                     if now.get(c, (None,))[0] != kr[0])

    def tally(found):
        out = {k: 0 for k in FINDING_KINDS}
        for kind, _r in found.values():
            out[kind] += 1
        return out

    def rows(cells, source, states):
        return [{"x": c[0], "y": c[1], "z": c[2], "state": states.get(c),
                 "kind": source[c][0], "reason": source[c][1]}
                for c in cells[:limit]]

    return {"counts": counts, "changed_box": box,
            "findings_before": tally(before), "findings_after": tally(now),
            "introduced": rows(introduced, now, new),
            "cleared": rows(cleared, before, old),
            "introduced_total": len(introduced), "cleared_total": len(cleared)}


def verdicts(design: dict, existing: dict, mirror_axis: int | None = None,
             stack=None, base_y: int | None = None,
             exempt_levels: tuple = (), compare: bool = False) -> dict:
    """-> {(x,y,z): (kind, reason)} for every flagged design cell.

    compare: `existing` carries the site's *states*, so a cell that is already
    there is split into `already_in_world` (identical state) and `state_mismatch`
    (same cell, different state — the two classes that only exist against the
    world). Without it, any overlap is `collide`, which is what the build's own
    self_check() reports and what check_vision's A2 pins against.

    base_y: the lowest level expected to sit on the site (the paste target's
    floor). Cells at base_y are supported by the world even when the design
    itself has nothing under them — a sparse design only stores its own blocks.
    Cells NOT at base_y with nothing below are legitimately unsupported.

    exempt_levels: design levels whose support comes from context the sparse
    design cannot see (a slab resting on beams the site has, etc.). Build
    scripts already encode this in their own self_check(); pass the same
    levels here to keep the two tools honest against each other.

    mirror_axis: 0 (x) | 1 (y) | 2 (z) — exact set difference against the
    mirrored design; only drawn after computing it, never guessed.
    """
    out: dict = {}

    for cell, state in design.items():
        if stack is not None:
            res = stack.resolve(state)
            if not hasattr(res, "cuboids"):
                out[cell] = ("unresolved", state)
                continue
        if cell in existing:
            world_state = existing[cell]
            if not compare:
                out[cell] = ("collide", f"world already has {world_state}")
            elif world_status(state, world_state) == "already_in_world":
                out[cell] = ("already_in_world", f"already in the world: {state}")
            else:
                out[cell] = ("state_mismatch", _mismatch_reason(state, world_state))
            continue
        # a mounted block is held by the one side it hangs from — not by what is
        # below it: a wall lantern over a floor still pops when its wall goes,
        # and one on a bare wall at head height is fine
        side = attach_side(state)
        if side is not None:
            d = _STEP[side]
            held_by = (cell[0] + d[0], cell[1] + d[1], cell[2] + d[2])
            if held_by not in design and held_by not in existing:
                out[cell] = ("unsupported",
                             f"mounted on its {side} side, and {held_by} is empty "
                             f"in the design and the site read")
            continue
        # support: solid below, or hanging from above; the base level counts as
        # world-supported (sparse designs assume the paste surface)
        x, y, z = cell
        below = (x, y - 1, z)
        above = (x, y + 1, z)
        supported = (below in design) or (below in existing)
        hangs_from = (above in design) or (above in existing)
        if not supported:
            if _hangs(state):
                if not hangs_from:
                    out[cell] = ("unsupported", "hangs from nothing")
                continue
            if y == base_y or y in exempt_levels:
                continue
            if _needs_support(state):
                out[cell] = ("unsupported", "no block below")

    if mirror_axis is not None:
        dims = [max(c[a] for c in design) if design else 0 for a in range(3)]
        for (x, y, z), state in design.items():
            mcell = list((x, y, z))
            mcell[mirror_axis] = dims[mirror_axis] - (x, y, z)[mirror_axis]
            mcell = tuple(mcell)
            other = design.get(mcell)
            if other == state:
                continue
            kind = out.get((x, y, z), (None, None))[0]
            reason = (f"mirror about axis {mirror_axis}: counterpart is "
                      f"{other!r}" if other else
                      f"mirror about axis {mirror_axis}: counterpart missing")
            if kind == "unresolved":
                continue          # unresolved already paints
            out[(x, y, z)] = (kind or "mirror", reason)
    return out


RESOLUTION_KINDS = ("unresolved", "unrenderable", "faceless", "placeholder")
REPORT_KINDS = RESOLUTION_KINDS + ("state_mismatch",)
# every kind worth a row in the verdict table: not drawn as its real model, or
# in conflict with the site. `ok` and `already_in_world` are the quiet ones.
NOTABLE_KINDS = REPORT_KINDS + ("collide", "unsupported", "mirror")
# The kinds a render's summary speaks about, in print order. One tuple drives all
# three surfaces: the CLI's `approximations:` line, the caption's copy of it, and
# `render_json`, which stores a count for every key here — zero included — so a
# printed zero is always a *stored* zero and never a missing key (A17).
SUMMARY_KINDS = ("placeholder", "unrenderable", "faceless", "unresolved",
                 "state_mismatch", "already_in_world", "collide", "unsupported")


def classify(cell, state, flagged, stack):
    """-> (kind, reason) for one design cell.

    Resolution decides how the cell is *drawn* (unresolved / unrenderable /
    faceless / placeholder) and outranks the verdicts, because a placeholder is
    what the picture actually shows; a `state_mismatch` outranks a placeholder
    so a cell the world already owns keeps its seeing-the-world reason.
    """
    kind, reason = flagged.get(cell, (None, None))
    if stack is not None:
        res = stack.resolve(state)
        if not hasattr(res, "cuboids"):
            return "unresolved", getattr(res, "reason", "unknown")
        if not res.cuboids:
            if res.unsupported and "loader" in res.unsupported:
                # a model we cannot evaluate (custom model loader): say what it
                # is and which loader it came from, and that the stand-in is ours
                return "unrenderable", (f"no model geometry: {res.name} — "
                                        f"{res.unsupported}; drawn as a labelled "
                                        f"placeholder")
            return "faceless", (res.unsupported or f"no drawable geometry ({res.placeholder})")
        if res.unsupported:
            return "unrenderable", f"{res.unsupported} (drawn from the remaining model)"
        if kind == "state_mismatch":
            return kind, reason
        if res.placeholder:
            return "placeholder", f"drawn as a placeholder box: {res.unsupported or res.placeholder}"
    return (kind or "ok"), reason


def drawn_kinds(blocks: dict, flagged: dict, stack) -> dict:
    """-> {cell: (kind, reason)} for every cell of a drawn scene.

    The verdict paint and its colour key use this rather than `flagged`, so a
    site cell with no model of its own is painted — and keyed — as what it is.
    """
    return {cell: classify(cell, state, flagged, stack)
            for cell, state in blocks.items()}


def render_json(design: dict, existing: dict, flagged: dict, meta: dict,
                stack=None, compare: bool = False, existing_drawn: int = 0,
                offered: dict | None = None, diff: dict | None = None) -> dict:
    """The render.json payload: per-cell verdicts + scene stats + every skip.

    counts["cells"]          design cells; ["existing_cells"] site cells compared
    counts["existing_drawn"] site cells drawn as ghosts behind the design
    counts["skipped"]        cells not drawn as their real model (see classify)
    counts[SUMMARY_KINDS]    one key per kind the summary surfaces print, always
                             stored — a printed zero is a measured zero (A17)
    counts[<kind>]           every other kind the listed cells actually carry

    offered: the scene the renderer was handed (design ∪ the site cells drawn
    with it). Every cell there that resolves to no geometry — a custom-loader
    model with no cuboids, an id the stack cannot find — is listed with its kind
    and a reason even when the design does not own it, so a stand-in box is
    never drawn off the books. A site cell that *does* resolve is not listed:
    it is not a finding.

    diff: `diff_kinds`' classification, for `--paint diff`. Every cell that view
    draws then carries its `diff_kind` — including the world-only `extra` cells,
    which are listed here for exactly that reason — and counts gains all four
    diff keys (match + differs + missing == the design's cell count).
    """
    cells = []
    kinds: dict = {}
    holes: dict = {}

    def missing_faces(state: str) -> list:
        """The directions the model for `state` fills but never draws (cached).

        A model may be closed on some sides and open on others — and the side it
        omits may be drawn by *other parts of the same blockstate*, chosen by the
        block's state (the chiseled bookshelf's six slot parts). So a hole here is
        a face no state-driven part supplies, which is exactly what a renderer
        reading block states alone must not paper over. Naming the cell is what
        this tool does instead of inventing a face the model does not have.
        """
        if state not in holes:
            res = stack.resolve(state) if stack is not None else None
            holes[state] = ([] if not hasattr(res, "cuboids")
                            else assets_mod.omitted_faces(res))
        return holes[state]

    for cell in sorted(design):
        state = design[cell]
        kind, reason = classify(cell, state, flagged, stack)
        entry = _cell_entry(cell, state, kind, reason, "design")
        _add_missing_faces(entry, missing_faces(state))
        if diff is not None:
            _add_diff(entry, *diff[cell])
        cells.append(entry)
        kinds[kind] = kinds.get(kind, 0) + 1
    for cell in sorted(offered or ()):
        if cell in design:
            continue                   # the design's own state is what is drawn
        state = offered[cell]
        kind, reason = classify(cell, state, flagged, stack)
        dkind, dreason = (diff or {}).get(cell, (None, None))
        if kind not in RESOLUTION_KINDS and dkind is None:
            continue                   # the site cell drew as itself: not a finding
        entry = _cell_entry(cell, state, kind, reason or dreason, "site")
        _add_missing_faces(entry, missing_faces(state))
        if dkind is not None:
            _add_diff(entry, dkind, dreason)
        cells.append(entry)
        kinds[kind] = kinds.get(kind, 0) + 1
    counts = {"cells": len(design), "existing_cells": len(existing),
              "existing_drawn": existing_drawn,
              "skipped": sum(kinds.get(k, 0) for k in RESOLUTION_KINDS),
              "face_holes": sum(1 for c in cells if c.get("missing_faces"))}
    counts.update({k: 0 for k in SUMMARY_KINDS})   # a printed zero must be stored
    counts.update(kinds)
    if diff is not None:
        counts.update({k: sum(1 for v in diff.values() if v[0] == k)
                       for k in DIFF_KINDS})
    return {
        "meta": meta,
        "counts": counts,
        "cells": cells,
        "reasons": sorted({c["reason"] for c in cells if c.get("reason")}),
    }


def _add_missing_faces(entry: dict, holes: list) -> None:
    """Name a model that fills its cell yet draws no face on one of its sides.

    `minecraft:chiseled_bookshelf` is the shipped example: its five-face body has
    no front, and the blockstate draws that face with six `_slot_*` parts, one per
    slot, conditioned on the facing and on that slot's own state. So the real cause
    of a hole is geometry no *state-driven* part supplies — not a block entity, and
    not the file format: when those parts apply, the face is drawn like any other.
    The cell is labelled rather than given a face its own blockstate never draws.
    """
    if not holes:
        return
    entry["missing_faces"] = list(holes)
    entry["face_note"] = (
        f"the model draws no face on its {'/'.join(holes)} side and no state-driven "
        f"part of its blockstate supplies one, so this render sees through")


def _add_diff(entry: dict, kind: str, reason: str) -> None:
    """Add one cell's diff category (and its own reason) to a render.json entry.

    `kind` is the entry's *resolution* kind; `diff_kind` is the design-vs-world
    category the diff view paints. They answer different questions — a cell can be
    a `placeholder` to draw and still a `match` against the world — so both are
    kept, and the diff's reason only fills a field the resolution had nothing to
    say about.
    """
    entry["diff_kind"] = kind
    if reason and reason != entry.get("reason"):
        entry["diff_reason"] = reason


def _cell_entry(cell, state, kind, reason, source) -> dict:
    entry = {"x": cell[0], "y": cell[1], "z": cell[2], "state": state,
             "kind": kind, "source": source}
    if kind == "unresolved":
        entry["error"] = reason
    if reason:
        entry["reason"] = reason
    return entry

#!/usr/bin/env python3
"""Gather a rendered QC Shorts batch into one upload folder, with a handoff for Claude in Chrome.

    python3 blender/qchandoff.py 6          # batch 6 → out/shorts/batch6/

Reads the "## Batch N" section of out/shorts/UPLOAD.md. Each Short's mp4 is hard-linked (no
extra disk; copied if linking fails) from out/shorts/<name>/ or out/shorts/archive/batchN/<name>/
into the folder, next to HANDOFF.md: the instructions the user gives Claude in Chrome after
dragging the videos into TikTok Studio and YouTube Studio and saving them as drafts. The batch's
all-building review sheet, out/shorts/review/batchN.png, is moved in too. When the next batch
renders, this folder is what gets archived, as out/shorts/archive/batchN/.
"""
import argparse
import os
import re
import shutil
import sys
from pathlib import Path

SHORTS = Path("out/shorts")
TIME = "5:00 PM"


def parse_batch(text, n):
    m = re.search(rf"^## Batch {n}\b.*$", text, re.M)
    if not m:
        sys.exit(f"no '## Batch {n}' section in UPLOAD.md")
    end = re.search(r"^## Batch \d+", text[m.end():], re.M)
    body = text[m.end(): m.end() + end.start()] if end else text[m.end():]
    shorts = []
    for sec in re.split(r"^## (?=\S+\.mp4\s*$)", body, flags=re.M)[1:]:
        head, _, rest = sec.partition("\n")
        title = re.search(r"^Title:\s*(.+)$", rest, re.M).group(1).strip()
        desc = re.search(r"^Description:\s*\n(.*?)^Tags:", rest, re.M | re.S).group(1).strip()
        tags = re.search(r"^Tags:\s*(.+)$", rest, re.M).group(1).strip()
        shorts.append(dict(file=head.strip(), title=title, desc=desc, tags=tags))
    if not shorts:
        sys.exit(f"batch {n} has no Shorts in UPLOAD.md")
    return shorts


def find_video(name, n):
    stem = name[:-4]
    for d in (SHORTS / stem, SHORTS / "archive" / f"batch{n}" / stem):
        if (d / name).is_file():
            return d / name
    sys.exit(f"video not found: {name}")


def handoff(n, shorts):
    L = [f"# QC Shorts batch {n}: caption and schedule the drafts",
         "",
         f"The {len(shorts)} videos below are already uploaded as **drafts** to TikTok Studio and to",
         "YouTube Studio. Each draft is still named after its file (e.g. `qc_town_hall`). Your job:",
         "give each draft its text and schedule it. Do not publish anything immediately.",
         "",
         "## Schedule",
         f"- One Short per day at **{TIME}**, in the order listed (1 first).",
         "- Start date: open TikTok Studio → Posts, find the latest post already scheduled",
         "  (blue date label). Short 1 goes on the **day after** it; if nothing is scheduled, on",
         f"  tomorrow. Use the same dates on YouTube. Tell me the dates before you schedule.",
         "",
         "## TikTok (tiktok.com/tiktokstudio → Posts → Drafts)",
         "For each Short: open its draft (edit), then",
         "1. Replace the whole caption with the **TikTok caption** below, exactly (line breaks kept).",
         "2. Who can watch: Everyone. Leave comments on (the vote lives in the comments).",
         f"3. When to post: Schedule → the Short's date, {TIME}.",
         "4. Press **Schedule** (not Post), and check it appears under Posts with that date.",
         "",
         "## YouTube (studio.youtube.com → Content → Shorts, or the Drafts in Content)",
         "For each Short: open its draft (Edit draft), then",
         "1. Title = **Title**. Description = **Description** below, exactly.",
         "2. Audience: No, it's not made for kids. Show more → Tags = **Tags**.",
         f"3. Visibility → Schedule → the Short's date, {TIME} → Schedule.",
         "",
         "When done, list each Short with its TikTok and YouTube dates, and anything you skipped.",
         ""]
    for i, s in enumerate(shorts, 1):
        L += [f"---", "", f"## {i}. `{s['file']}`", "",
              f"**Title:** {s['title']}", "",
              "**Description:**", "", "```", s["desc"], "```", "",
              "**TikTok caption:**", "", "```", s["title"], "", s["desc"], "```", "",
              f"**Tags:** {s['tags']}", ""]
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("batch", type=int)
    a = ap.parse_args()
    shorts = parse_batch((SHORTS / "UPLOAD.md").read_text(), a.batch)
    out = SHORTS / f"batch{a.batch}"
    out.mkdir(exist_ok=True)
    sheet = SHORTS / "review" / f"batch{a.batch}.png"
    if sheet.is_file():
        shutil.move(sheet, out / sheet.name)
    for s in shorts:
        src, dst = find_video(s["file"], a.batch), out / s["file"]
        if dst.exists():
            continue
        try:
            os.link(src, dst)
        except OSError:
            shutil.copy2(src, dst)
    (out / "HANDOFF.md").write_text(handoff(a.batch, shorts))
    extra = " + review sheet" if (out / sheet.name).is_file() else ""
    print(f"{out}/: {len(shorts)} videos + HANDOFF.md{extra}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Cut 4-second clips (20 frames at 5 fps, width 1280 px) from raw videos and build a contact sheet."""

import argparse
import csv
import shutil
import subprocess
import sys
from pathlib import Path
from PIL import Image, ImageDraw


def cut_clip(video_path: Path, out_dir: Path, team: str, clip_id: str, start_time: str) -> int:
    """Run ffmpeg to extract 20 frames at 5 fps and width 1280 px."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = str(out_dir / f"{team}_{clip_id}_%03d.jpg")
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        start_time,
        "-i",
        str(video_path),
        "-vf",
        "fps=5,scale=1280:-2",
        "-frames:v",
        "20",
        "-q:v",
        "2",
        pattern,
    ]
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if result.returncode != 0:
        print(f"[ERROR] ffmpeg failed for {clip_id} ({video_path}):\n{result.stderr}", file=sys.stderr)
        return 0
    frames = sorted(out_dir.glob("*.jpg"))
    return len(frames)


def build_contact_sheet(frames_dir: Path, clip_ids: list[str], output_path: Path) -> None:
    """Create a contact sheet showing 5 evenly spaced frames per clip."""
    sample_indices = [0, 4, 9, 14, 19]
    thumb_w, thumb_h = 320, 180
    label_w = 80
    rows = []

    for cid in clip_ids:
        cdir = frames_dir / cid
        if not cdir.is_dir():
            continue
        imgs = sorted(cdir.glob("*.jpg"))
        if not imgs:
            continue
        chosen = [imgs[i] for i in sample_indices if i < len(imgs)]
        rows.append((cid, chosen))

    if not rows:
        print("[WARN] No frames found to build contact sheet.")
        return

    sheet_w = label_w + len(sample_indices) * thumb_w
    sheet_h = len(rows) * thumb_h
    sheet = Image.new("RGB", (sheet_w, sheet_h), color=(24, 24, 24))
    draw = ImageDraw.Draw(sheet)

    for row_idx, (cid, chosen) in enumerate(rows):
        y = row_idx * thumb_h
        draw.text((12, y + thumb_h // 2 - 8), cid, fill=(255, 255, 255))
        for col_idx, img_path in enumerate(chosen):
            x = label_w + col_idx * thumb_w
            with Image.open(img_path) as im:
                im_resized = im.convert("RGB").resize((thumb_w, thumb_h))
                sheet.paste(im_resized, (x, y))
            draw.text((x + 6, y + 6), img_path.stem.split("_")[-1], fill=(255, 220, 80))

    sheet.save(output_path, quality=90)
    print(f"[OK] Saved contact sheet: {output_path} ({len(rows)} clips)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract 20-frame clips from sources.csv and build contact sheet.")
    parser.add_argument("--sources", default="data/sources.csv", help="Path to sources.csv")
    parser.add_argument("--raw-dir", default="data/raw", help="Directory containing raw video files")
    parser.add_argument("--frames-dir", default="data/frames", help="Output directory for extracted frames")
    parser.add_argument("--team", default="teamA", help="Team prefix for frame filenames")
    parser.add_argument("--contact-sheet", default="data/contact_sheet.jpg", help="Output contact sheet image path")
    parser.add_argument("--sheet-only", action="store_true", help="Skip ffmpeg and only rebuild contact sheet")
    args = parser.parse_args()

    if not args.sheet_only and shutil.which("ffmpeg") is None:
        print(
            "[ERROR] 'ffmpeg' not found in PATH. Install ffmpeg (winget/choco on Windows, brew on macOS) and reopen your terminal.",
            file=sys.stderr,
        )
        return 1

    sources_path = Path(args.sources)
    if not sources_path.is_file():
        print(f"[ERROR] Missing sources file: {sources_path}", file=sys.stderr)
        return 1

    raw_dir = Path(args.raw_dir)
    frames_dir = Path(args.frames_dir)
    clip_ids = []

    with sources_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            cid = (row.get("clip_id") or "").strip()
            vfile = (row.get("video_file") or "").strip()
            start_time = (row.get("start_time") or "00:00:00").strip()
            if not cid:
                continue
            clip_ids.append(cid)

            if args.sheet_only:
                continue

            vpath = raw_dir / vfile
            if not vfile or not vpath.is_file():
                print(f"[SKIP] {cid}: raw video not found at {vpath}")
                continue

            count = cut_clip(vpath, frames_dir / cid, args.team, cid, start_time)
            status = "OK" if count == 20 else "WARN"
            print(f"[{status}] {cid}: extracted {count}/20 frames from {vfile} @ {start_time}")

    build_contact_sheet(frames_dir, clip_ids, Path(args.contact_sheet))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

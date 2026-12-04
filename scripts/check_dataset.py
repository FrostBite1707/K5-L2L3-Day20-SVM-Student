#!/usr/bin/env python3
"""Validate dataset compliance against QCD-25 (sources/licences) and QCD-27 (frames/resolution/duplicates)."""

import argparse
import csv
import hashlib
import re
import sys
from pathlib import Path
from PIL import Image

REQUIRED_COLUMNS = [
    "clip_id",
    "video_file",
    "source_type",
    "url_or_owner",
    "licence_or_consent",
    "recorded_date",
    "location",
    "start_time",
    "scene",
    "conditions",
    "overlap",
    "note",
]

VALID_SOURCE_TYPES = {"tu_quay", "dashcam_nguoi_than", "creative_commons"}


def file_md5(path: Path) -> str:
    """Compute MD5 digest for exact duplicate frame detection."""
    h = hashlib.md5()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def check_sources(sources_path: Path) -> tuple[list[dict], list[str], list[str]]:
    """Validate sources.csv structure and QCD-25 fields."""
    errors: list[str] = []
    warnings: list[str] = []
    rows: list[dict] = []

    if not sources_path.is_file():
        return [], [f"Missing {sources_path}"], []

    with sources_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        missing_cols = [c for c in REQUIRED_COLUMNS if c not in fieldnames]
        if missing_cols:
            errors.append(f"QCD-25: sources.csv missing columns: {', '.join(missing_cols)}")

        for idx, row in enumerate(reader, start=2):
            cid = (row.get("clip_id") or "").strip()
            if not cid:
                continue
            rows.append(row)

            stype = (row.get("source_type") or "").strip()
            owner = (row.get("url_or_owner") or "").strip()
            licence = (row.get("licence_or_consent") or "").strip()
            start_time = (row.get("start_time") or "").strip()

            if stype not in VALID_SOURCE_TYPES:
                errors.append(f"QCD-25 [{cid} line {idx}]: invalid source_type '{stype}'")
            if not owner:
                errors.append(f"QCD-25 [{cid} line {idx}]: missing url_or_owner")
            if not licence:
                errors.append(f"QCD-25 [{cid} line {idx}]: missing licence_or_consent")
            if not re.match(r"^\d{2}:\d{2}:\d{2}$", start_time):
                warnings.append(f"[{cid} line {idx}]: start_time '{start_time}' is not hh:mm:ss")

    if len(rows) < 8:
        errors.append(f"Dataset has only {len(rows)} clips (minimum 8 required after 10:05, target 10).")
    elif len(rows) < 10:
        warnings.append(f"Dataset has {len(rows)} clips (< 10 target; record reason in decision.md).")

    overlap_count = sum(1 for r in rows if (r.get("overlap") or "").strip().lower() == "yes")
    if overlap_count < 2:
        errors.append(f"Need at least 2 overlap clips (found {overlap_count}).")

    return rows, errors, warnings


def check_frames(rows: list[dict], frames_dir: Path, expected_width: int = 1280) -> tuple[list[str], list[str]]:
    """Validate QCD-27: 20 frames per clip, width=1280px, ordered %03d.jpg, no duplicates."""
    errors: list[str] = []
    warnings: list[str] = []

    for row in rows:
        cid = (row.get("clip_id") or "").strip()
        cdir = frames_dir / cid
        if not cdir.is_dir():
            errors.append(f"QCD-27 [{cid}]: missing directory {cdir}")
            continue

        jpgs = sorted(cdir.glob("*.jpg"))
        if len(jpgs) != 20:
            errors.append(f"QCD-27 [{cid}]: expected 20 frames, found {len(jpgs)}")

        prev_hash = None
        for expected_idx, img_path in enumerate(jpgs, start=1):
            suffix_match = re.search(rf"_{re.escape(cid)}_(\d{{3}})\.jpg$", img_path.name)
            if not suffix_match:
                errors.append(f"QCD-27 [{cid}]: invalid filename format '{img_path.name}' (expected *_{cid}_%03d.jpg)")
            else:
                num = int(suffix_match.group(1))
                if num != expected_idx:
                    errors.append(f"QCD-27 [{cid}]: frame sequence mismatch at '{img_path.name}' (expected {expected_idx:03d})")

            try:
                with Image.open(img_path) as im:
                    w, _ = im.size
                    if w != expected_width:
                        errors.append(f"QCD-27 [{cid}]: '{img_path.name}' width is {w}px (expected {expected_width}px)")
            except Exception as exc:
                errors.append(f"QCD-27 [{cid}]: cannot open '{img_path.name}': {exc}")

            digest = file_md5(img_path)
            if prev_hash == digest:
                warnings.append(f"QCD-27 [{cid}]: consecutive duplicate frame detected at '{img_path.name}'")
            prev_hash = digest

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Check dataset against QCD-25 and QCD-27.")
    parser.add_argument("--sources", default="data/sources.csv", help="Path to sources.csv")
    parser.add_argument("--frames-dir", default="data/frames", help="Path to frames directory")
    parser.add_argument("--width", type=int, default=1280, help="Expected frame width in pixels")
    args = parser.parse_args()

    rows, s_err, s_warn = check_sources(Path(args.sources))
    f_err, f_warn = check_frames(rows, Path(args.frames_dir), expected_width=args.width)

    all_errors = s_err + f_err
    all_warnings = s_warn + f_warn

    print(f"Checked {len(rows)} clip(s) from {args.sources}")
    for w in all_warnings:
        print(f"[WARN] {w}")
    for e in all_errors:
        print(f"[ERROR] {e}")

    if all_errors:
        print(f"\nFAILED: {len(all_errors)} error(s), {len(all_warnings)} warning(s).")
        return 1

    print(f"\nPASSED: 0 errors, {len(all_warnings)} warning(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

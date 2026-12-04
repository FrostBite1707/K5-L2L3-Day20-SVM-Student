#!/usr/bin/env python3
"""Self-check QCV-21..QCV-24 video quality rules on a CVAT for video 1.1 XML file."""

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cvat_utils import ShapeObs, count_track_flicker, parse_cvat_video_xml


def max_center_jump(a: ShapeObs, b: ShapeObs) -> float:
    """Compute center displacement (px) between consecutive observations."""
    def center(obs: ShapeObs) -> tuple[float, float]:
        if obs.shape_type == "box":
            return (0.5 * (obs.coords[0] + obs.coords[2]), 0.5 * (obs.coords[1] + obs.coords[3]))
        pts = obs.coords
        return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))

    ca = center(a)
    cb = center(b)
    return math.hypot(cb[0] - ca[0], cb[1] - ca[1])


def main() -> int:
    parser = argparse.ArgumentParser(description="Check QCV-21..24 on a CVAT for video 1.1 XML file.")
    parser.add_argument("xml_file", help="Path to CVAT XML file")
    parser.add_argument("--jitter-px", type=float, default=10.0, help="Threshold for QCV-23 sudden jump (px)")
    args = parser.parse_args()

    tracks = parse_cvat_video_xml(args.xml_file)
    flickers = count_track_flicker(tracks)
    jitter_issues: list[str] = []
    gap_issues: list[str] = []

    for tid, obs_list in tracks.items():
        for i in range(len(obs_list) - 1):
            cur, nxt = obs_list[i], obs_list[i + 1]
            if nxt.frame - cur.frame > 1:
                gap_issues.append(f"QCV-21/24 track {tid} ({cur.label}): gap frames {cur.frame}->{nxt.frame}")
            else:
                jump = max_center_jump(cur, nxt)
                if jump > args.jitter_px:
                    jitter_issues.append(
                        f"QCV-23 track {tid} ({cur.label}) f{cur.frame}->f{nxt.frame}: jump {jump:.1f}px"
                    )

    print(f"Checked {len(tracks)} track(s) in {args.xml_file}")
    print(f"QCV-22 Flicker count : {flickers}")
    print(f"QCV-23 Jitter (> {args.jitter_px}px): {len(jitter_issues)}")
    for msg in jitter_issues[:10]:
        print(f"  [WARN] {msg}")
    print(f"QCV-21/24 Frame gaps : {len(gap_issues)}")
    for msg in gap_issues[:10]:
        print(f"  [WARN] {msg}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Compare pre-label CVAT XML against human-edited XML: accept, edit, delete, missed, ID switches."""

import argparse
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cvat_utils import ShapeObs, group_by_frame, match_frame_shapes, parse_cvat_video_xml


def shape_changed(a: ShapeObs, b: ShapeObs, iou_thresh: float = 0.9, line_thresh: float = 3.0) -> bool:
    """Return True if geometry or attributes were noticeably edited."""
    if a.attributes != b.attributes or a.occluded != b.occluded:
        return True
    if a.shape_type == "box":
        from cvat_utils import bbox_iou
        return bbox_iou(a.coords, b.coords) < iou_thresh
    if a.shape_type == "polygon":
        from cvat_utils import polygon_iou
        return polygon_iou(a.coords, b.coords) < iou_thresh
    if a.shape_type == "polyline":
        from cvat_utils import polyline_distance
        return polyline_distance(a.coords, b.coords) > line_thresh
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate pre-label acceptance rate against edited CVAT XML.")
    parser.add_argument("prelabel_xml", help="Path to pre-label CVAT for video 1.1 XML")
    parser.add_argument("edited_xml", help="Path to human-corrected CVAT for video 1.1 XML")
    parser.add_argument("--max-tracks", type=int, default=10, help="Limit evaluation to first N pre-label tracks (0 = all)")
    args = parser.parse_args()

    pre_tracks = parse_cvat_video_xml(args.prelabel_xml)
    if args.max_tracks > 0:
        first_keys = list(pre_tracks.keys())[: args.max_tracks]
        pre_tracks = {k: pre_tracks[k] for k in first_keys}

    ed_tracks = parse_cvat_video_xml(args.edited_xml)
    pre_by_frame = group_by_frame(pre_tracks)
    ed_by_frame = group_by_frame(ed_tracks)
    all_frames = sorted(set(pre_by_frame) | set(ed_by_frame))

    track_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"accept": 0, "edit": 0, "unmatched": 0})
    pre_to_ed_ids: dict[str, set[str]] = defaultdict(set)
    missed_obs = 0

    for f in all_frames:
        matches, unm_pre, unm_ed = match_frame_shapes(pre_by_frame.get(f, []), ed_by_frame.get(f, []))
        for p_obs, e_obs, _ in matches:
            pre_to_ed_ids[p_obs.track_id].add(e_obs.track_id)
            if shape_changed(p_obs, e_obs):
                track_stats[p_obs.track_id]["edit"] += 1
            else:
                track_stats[p_obs.track_id]["accept"] += 1
        for p_obs in unm_pre:
            track_stats[p_obs.track_id]["unmatched"] += 1
        missed_obs += len(unm_ed)

    accept_tracks = edit_tracks = delete_tracks = 0
    for tid in pre_tracks:
        st = track_stats[tid]
        matched = st["accept"] + st["edit"]
        if matched == 0:
            delete_tracks += 1
        elif st["edit"] > 0 or st["unmatched"] > 0:
            edit_tracks += 1
        else:
            accept_tracks += 1

    id_switches = sum(max(0, len(ids) - 1) for ids in pre_to_ed_ids.values())
    total_pre = len(pre_tracks)

    print(f"Pre-label tracks evaluated: {total_pre}")
    print(f"  Accept (giu)  : {accept_tracks}")
    print(f"  Edit   (sua)  : {edit_tracks}")
    print(f"  Delete (xoa)  : {delete_tracks}")
    print(f"  Missed obs    : {missed_obs} (frame-level unmatched in edited XML)")
    print(f"  ID switches   : {id_switches}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

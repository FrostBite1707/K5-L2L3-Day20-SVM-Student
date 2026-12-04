#!/usr/bin/env python3
"""Compute Inter-Annotator Agreement (F1, polyline deviation, Cohen's kappa, ID switch, flicker) on CVAT XMLs."""

import argparse
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cvat_utils import (
    cohens_kappa,
    count_track_flicker,
    group_by_frame,
    match_frame_shapes,
    parse_cvat_video_xml,
)


def compare_pair(xml_a: Path, xml_b: Path, iou_thresh: float = 0.5, line_thresh: float = 20.0) -> dict:
    """Compute pairwise IAA metrics between two annotator XML files."""
    tracks_a = parse_cvat_video_xml(xml_a)
    tracks_b = parse_cvat_video_xml(xml_b)
    by_frame_a = group_by_frame(tracks_a)
    by_frame_b = group_by_frame(tracks_b)
    frames = sorted(set(by_frame_a) | set(by_frame_b))

    tp_by_cls: dict[str, int] = defaultdict(int)
    fp_by_cls: dict[str, int] = defaultdict(int)
    fn_by_cls: dict[str, int] = defaultdict(int)
    line_dists: list[float] = []
    attr_pairs: dict[str, tuple[list[str], list[str]]] = defaultdict(lambda: ([], []))
    id_map_a_to_b: dict[str, set[str]] = defaultdict(set)

    for f in frames:
        matches, unm_a, unm_b = match_frame_shapes(
            by_frame_a.get(f, []),
            by_frame_b.get(f, []),
            iou_thresh=iou_thresh,
            line_thresh=line_thresh,
        )
        for obs_a, obs_b, metric in matches:
            tp_by_cls[obs_a.label] += 1
            id_map_a_to_b[obs_a.track_id].add(obs_b.track_id)
            if obs_a.shape_type == "polyline":
                line_dists.append(metric)
            for k in set(obs_a.attributes) | set(obs_b.attributes):
                attr_pairs[k][0].append(obs_a.attributes.get(k, ""))
                attr_pairs[k][1].append(obs_b.attributes.get(k, ""))

        for obs_a in unm_a:
            fp_by_cls[obs_a.label] += 1
        for obs_b in unm_b:
            fn_by_cls[obs_b.label] += 1

    all_classes = sorted(set(tp_by_cls) | set(fp_by_cls) | set(fn_by_cls))
    f1_per_class = {}
    for cls in all_classes:
        tp, fp, fn = tp_by_cls[cls], fp_by_cls[cls], fn_by_cls[cls]
        prec = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        rec = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        f1_per_class[cls] = (prec, rec, f1)

    tot_tp = sum(tp_by_cls.values())
    tot_fp = sum(fp_by_cls.values())
    tot_fn = sum(fn_by_cls.values())
    ov_prec = tot_tp / (tot_tp + tot_fp) if (tot_tp + tot_fp) > 0 else 0.0
    ov_rec = tot_tp / (tot_tp + tot_fn) if (tot_tp + tot_fn) > 0 else 0.0
    ov_f1 = (2 * ov_prec * ov_rec / (ov_prec + ov_rec)) if (ov_prec + ov_rec) > 0 else 0.0

    kappas = {k: cohens_kappa(v1, v2) for k, (v1, v2) in attr_pairs.items()}
    mean_line_dist = sum(line_dists) / len(line_dists) if line_dists else None
    id_switches = sum(max(0, len(bs) - 1) for bs in id_map_a_to_b.values())
    flicker_a = count_track_flicker(tracks_a)
    flicker_b = count_track_flicker(tracks_b)

    return {
        "overall_f1": ov_f1,
        "f1_per_class": f1_per_class,
        "mean_line_dist": mean_line_dist,
        "kappas": kappas,
        "id_switches": id_switches,
        "flicker": flicker_a + flicker_b,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Measure IAA across 2+ CVAT for video 1.1 XML files.")
    parser.add_argument("xml_files", nargs="+", help="Paths to annotator XML files for the same overlap clip")
    parser.add_argument("--iou", type=float, default=0.5, help="IoU threshold for box/polygon matching")
    parser.add_argument("--line-thresh", type=float, default=20.0, help="Max mean px distance to match polylines")
    args = parser.parse_args()

    if len(args.xml_files) < 2:
        print("[ERROR] Provide at least 2 XML files to compare.", file=sys.stderr)
        return 1

    paths = [Path(p) for p in args.xml_files]
    for p_a, p_b in combinations(paths, 2):
        res = compare_pair(p_a, p_b, iou_thresh=args.iou, line_thresh=args.line_thresh)
        print(f"=== {p_a.name} vs {p_b.name} ===")
        print(f"Overall F1      : {res['overall_f1']:.3f}")
        for cls, (p, r, f1) in res["f1_per_class"].items():
            print(f"  {cls:15s}: P={p:.3f} R={r:.3f} F1={f1:.3f}")
        if res["mean_line_dist"] is not None:
            status = "PASS (<=5px)" if res["mean_line_dist"] <= 5.0 else "HIGH (>5px)"
            print(f"Polyline dev    : {res['mean_line_dist']:.2f} px [{status}]")
        for attr, kap in res["kappas"].items():
            kap_str = f"{kap:.3f}" if kap is not None else "N/A"
            print(f"Kappa ({attr})  : {kap_str}")
        print(f"ID switches     : {res['id_switches']}")
        print(f"Flicker (A+B)   : {res['flicker']}\n")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

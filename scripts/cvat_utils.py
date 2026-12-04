"""Shared utilities for parsing CVAT for video 1.1 XML and computing geometry/IAA metrics."""

from __future__ import annotations

import math
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ShapeObs:
    """Single shape observation of a track on a specific frame."""

    track_id: str
    label: str
    frame: int
    shape_type: str  # "box", "polygon", "polyline"
    coords: tuple | list[tuple[float, float]]
    occluded: bool = False
    attributes: dict[str, str] = field(default_factory=dict)


def parse_points(points_str: str) -> list[tuple[float, float]]:
    """Parse CVAT 'x1,y1;x2,y2;...' string into a list of (x, y) floats."""
    pts: list[tuple[float, float]] = []
    for pair in points_str.strip().split(";"):
        pair = pair.strip()
        if not pair:
            continue
        x_str, y_str = pair.split(",")[:2]
        pts.append((float(x_str), float(y_str)))
    return pts


def parse_cvat_video_xml(xml_path: str | Path) -> dict[str, list[ShapeObs]]:
    """Parse a CVAT for video 1.1 XML file into {track_id: [ShapeObs, ...]}."""
    tree = ET.parse(xml_path)
    root = tree.getroot()
    tracks: dict[str, list[ShapeObs]] = defaultdict(list)

    for track_el in root.findall("track"):
        tid = track_el.attrib.get("id", "")
        label = track_el.attrib.get("label", "")
        for child in track_el:
            if child.tag not in {"box", "polygon", "polyline"}:
                continue
            if child.attrib.get("outside", "0") == "1":
                continue

            frame = int(child.attrib.get("frame", "0"))
            occluded = child.attrib.get("occluded", "0") == "1"
            attrs = {
                a.attrib["name"]: (a.text or "").strip()
                for a in child.findall("attribute")
                if "name" in a.attrib
            }

            if child.tag == "box":
                coords = (
                    float(child.attrib["xtl"]),
                    float(child.attrib["ytl"]),
                    float(child.attrib["xbr"]),
                    float(child.attrib["ybr"]),
                )
            else:
                coords = parse_points(child.attrib.get("points", ""))

            tracks[tid].append(
                ShapeObs(
                    track_id=tid,
                    label=label,
                    frame=frame,
                    shape_type=child.tag,
                    coords=coords,
                    occluded=occluded,
                    attributes=attrs,
                )
            )

    for tid in tracks:
        tracks[tid].sort(key=lambda o: o.frame)
    return dict(tracks)


def group_by_frame(tracks: dict[str, list[ShapeObs]]) -> dict[int, list[ShapeObs]]:
    """Index all observations by frame number."""
    by_frame: dict[int, list[ShapeObs]] = defaultdict(list)
    for obs_list in tracks.values():
        for obs in obs_list:
            by_frame[obs.frame].append(obs)
    return dict(by_frame)


def bbox_iou(b1: tuple[float, float, float, float], b2: tuple[float, float, float, float]) -> float:
    """Compute IoU between two (xtl, ytl, xbr, ybr) boxes."""
    ix1 = max(b1[0], b2[0])
    iy1 = max(b1[1], b2[1])
    ix2 = min(b1[2], b2[2])
    iy2 = min(b1[3], b2[3])
    iw = max(0.0, ix2 - ix1)
    ih = max(0.0, iy2 - iy1)
    inter = iw * ih
    if inter <= 0.0:
        return 0.0
    area1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
    area2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
    union = area1 + area2 - inter
    return inter / union if union > 0.0 else 0.0


def _points_bbox(pts: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def polygon_iou(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    """Approximate polygon IoU via rasterization on a normalized local grid."""
    if len(p1) < 3 or len(p2) < 3:
        return 0.0
    b1 = _points_bbox(p1)
    b2 = _points_bbox(p2)
    if bbox_iou(b1, b2) == 0.0:
        return 0.0

    from PIL import Image, ImageDraw

    min_x = min(b1[0], b2[0])
    min_y = min(b1[1], b2[1])
    max_x = max(b1[2], b2[2])
    max_y = max(b1[3], b2[3])
    span = max(max_x - min_x, max_y - min_y, 1.0)
    grid = 128
    scale = (grid - 1) / span

    def draw_poly(pts: list[tuple[float, float]]) -> bytes:
        img = Image.new("1", (grid, grid), 0)
        scaled = [((x - min_x) * scale, (y - min_y) * scale) for x, y in pts]
        ImageDraw.Draw(img).polygon(scaled, fill=1)
        return img.tobytes()

    m1 = draw_poly(p1)
    m2 = draw_poly(p2)
    # Fast bytewise check on 1-bit packed pixels is nontrivial; use getdata() for clarity.
    img1 = Image.new("L", (grid, grid), 0)
    img2 = Image.new("L", (grid, grid), 0)
    ImageDraw.Draw(img1).polygon([((x - min_x) * scale, (y - min_y) * scale) for x, y in p1], fill=1)
    ImageDraw.Draw(img2).polygon([((x - min_x) * scale, (y - min_y) * scale) for x, y in p2], fill=1)
    d1 = img1.getdata()
    d2 = img2.getdata()
    inter = sum(1 for a, b in zip(d1, d2) if a and b)
    union = sum(1 for a, b in zip(d1, d2) if a or b)
    return inter / union if union > 0 else 0.0


def _point_to_segment_dist(px: float, py: float, ax: float, ay: float, bx: float, by: float) -> float:
    dx, dy = bx - ax, by - ay
    if dx == 0.0 and dy == 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    proj_x = ax + t * dx
    proj_y = ay + t * dy
    return math.hypot(px - proj_x, py - proj_y)


def polyline_distance(p1: list[tuple[float, float]], p2: list[tuple[float, float]]) -> float:
    """Compute symmetric mean point-to-segment distance (px) between two polylines."""
    if not p1 or not p2:
        return float("inf")

    def one_way(src: list[tuple[float, float]], dst: list[tuple[float, float]]) -> float:
        if len(dst) == 1:
            return sum(math.hypot(x - dst[0][0], y - dst[0][1]) for x, y in src) / len(src)
        total = 0.0
        for px, py in src:
            best = min(
                _point_to_segment_dist(px, py, dst[i][0], dst[i][1], dst[i + 1][0], dst[i + 1][1])
                for i in range(len(dst) - 1)
            )
            total += best
        return total / len(src)

    return 0.5 * (one_way(p1, p2) + one_way(p2, p1))


def match_frame_shapes(
    obs_a: list[ShapeObs],
    obs_b: list[ShapeObs],
    iou_thresh: float = 0.5,
    line_thresh: float = 20.0,
) -> tuple[list[tuple[ShapeObs, ShapeObs, float]], list[ShapeObs], list[ShapeObs]]:
    """Greedily match same-label observations in a frame.

    Returns (matches_with_score, unmatched_a, unmatched_b).
    For box/polygon, score is IoU (>= iou_thresh).
    For polyline, score is negative distance (distance <= line_thresh).
    """
    candidates: list[tuple[float, int, int, float]] = []
    for i, a in enumerate(obs_a):
        for j, b in enumerate(obs_b):
            if a.label != b.label or a.shape_type != b.shape_type:
                continue
            if a.shape_type == "box":
                iou = bbox_iou(a.coords, b.coords)
                if iou >= iou_thresh:
                    candidates.append((iou, i, j, iou))
            elif a.shape_type == "polygon":
                iou = polygon_iou(a.coords, b.coords)
                if iou >= iou_thresh:
                    candidates.append((iou, i, j, iou))
            elif a.shape_type == "polyline":
                dist = polyline_distance(a.coords, b.coords)
                if dist <= line_thresh:
                    candidates.append((-dist, i, j, dist))

    candidates.sort(key=lambda x: x[0], reverse=True)
    used_a: set[int] = set()
    used_b: set[int] = set()
    matches: list[tuple[ShapeObs, ShapeObs, float]] = []

    for _, i, j, metric in candidates:
        if i in used_a or j in used_b:
            continue
        used_a.add(i)
        used_b.add(j)
        matches.append((obs_a[i], obs_b[j], metric))

    unmatched_a = [obs_a[i] for i in range(len(obs_a)) if i not in used_a]
    unmatched_b = [obs_b[j] for j in range(len(obs_b)) if j not in used_b]
    return matches, unmatched_a, unmatched_b


def cohens_kappa(y1: list[str], y2: list[str]) -> float | None:
    """Compute Cohen's kappa for two aligned lists of categorical attribute values."""
    n = len(y1)
    if n == 0:
        return None
    po = sum(1 for a, b in zip(y1, y2) if a == b) / n
    c1 = Counter(y1)
    c2 = Counter(y2)
    labels = set(c1) | set(c2)
    pe = sum((c1[k] / n) * (c2[k] / n) for k in labels)
    if pe >= 1.0:
        return 1.0 if po == 1.0 else 0.0
    return (po - pe) / (1.0 - pe)


def count_track_flicker(tracks: dict[str, list[ShapeObs]]) -> int:
    """Count attribute value reversals (A -> B -> A) within consecutive frames of a track."""
    flickers = 0
    for obs_list in tracks.values():
        if len(obs_list) < 3:
            continue
        attr_names = {k for o in obs_list for k in o.attributes}
        for name in attr_names:
            seq = [o.attributes.get(name, "") for o in obs_list]
            for i in range(1, len(seq) - 1):
                if seq[i] != seq[i - 1] and seq[i + 1] == seq[i - 1]:
                    flickers += 1
    return flickers

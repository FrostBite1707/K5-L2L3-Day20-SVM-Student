#!/usr/bin/env python3
"""Convert SAM3 video segmentation output into a CVAT for video 1.1 pre-label XML.

Used by notebooks/prelabel_sam3.ipynb. The module only needs numpy + opencv, so the
conversion can be tested without a GPU (see the self-test at the bottom).

Mapping from SAM3 text prompt to CVAT label (edit PROMPTS to change prompts):
    "lane marking"          -> lane           (polyline)
    "road curb"             -> road_curb      (polyline)
    "drivable road surface" -> drivable       (polygon)
    "traffic light"         -> traffic_light  (box, colour guessed from pixels)
    "traffic sign"          -> traffic_sign   (box)
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

PROMPTS: dict[str, tuple[str, str]] = {
    "lane marking": ("lane", "polyline"),
    "road curb": ("road_curb", "polyline"),
    "drivable road surface": ("drivable", "polygon"),
    "traffic light": ("traffic_light", "box"),
    "traffic sign": ("traffic_sign", "box"),
}

# Minimum mask area (pixels) before a detection is kept, per shape type.
MIN_AREA = {"polyline": 150, "polygon": 4000, "box": 60}


@dataclass
class TrackState:
    label: str
    shape: str  # "box" | "polyline" | "polygon"
    frames: dict[int, dict] = field(default_factory=dict)


def load_label_defaults(labels_path: str | Path) -> dict[str, dict[str, str]]:
    """Return {label: {attr_name: default_value}} from scripts/cvat_labels.json."""
    spec = json.loads(Path(labels_path).read_text(encoding="utf-8"))
    return {
        lab["name"]: {a["name"]: a.get("default_value", a["values"][0]) for a in lab.get("attributes", [])}
        for lab in spec
    }


def mask_to_polyline(mask: np.ndarray, n_points: int = 8) -> list[tuple[float, float]] | None:
    """Approximate a thin mask (lane, curb) by a polyline along its longest axis."""
    ys, xs = np.nonzero(mask)
    if len(xs) < MIN_AREA["polyline"]:
        return None
    vertical = (ys.max() - ys.min()) >= (xs.max() - xs.min())
    main, other = (ys, xs) if vertical else (xs, ys)
    lo, hi = int(main.min()), int(main.max())
    if hi - lo < 10:
        return None
    pts: list[tuple[float, float]] = []
    for t in np.linspace(lo, hi, n_points):
        sel = np.abs(main - t) <= max(2.0, (hi - lo) / (2 * n_points))
        if not sel.any():
            continue
        o = float(np.median(other[sel]))
        pts.append((o, float(t)) if vertical else (float(t), o))
    return pts if len(pts) >= 2 else None


def mask_to_polygon(mask: np.ndarray, max_points: int = 40) -> list[tuple[float, float]] | None:
    """Largest outer contour of a mask, simplified to at most ~max_points vertices."""
    m = mask.astype(np.uint8)
    if int(m.sum()) < MIN_AREA["polygon"]:
        return None
    contours, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    c = max(contours, key=cv2.contourArea)
    eps = 0.002 * cv2.arcLength(c, True)
    approx = cv2.approxPolyDP(c, eps, True)
    while len(approx) > max_points:
        eps *= 1.5
        approx = cv2.approxPolyDP(c, eps, True)
    pts = [(float(p[0][0]), float(p[0][1])) for p in approx]
    return pts if len(pts) >= 3 else None


def mask_to_box(mask: np.ndarray) -> tuple[float, float, float, float] | None:
    ys, xs = np.nonzero(mask)
    if len(xs) < MIN_AREA["box"]:
        return None
    return float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1)


def guess_light_color(frame_rgb: np.ndarray, box: tuple[float, float, float, float]) -> str:
    """Rough guess of the lit colour inside a traffic-light box (do / vang / xanh / chua_ro)."""
    x1, y1, x2, y2 = (int(round(v)) for v in box)
    crop = frame_rgb[max(0, y1):max(0, y2), max(0, x1):max(0, x2)]
    if crop.size == 0:
        return "chua_ro"
    hsv = cv2.cvtColor(crop, cv2.COLOR_RGB2HSV)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    lit = (s > 90) & (v > 150)
    if lit.sum() < 6:
        return "chua_ro"
    hue = h[lit]
    counts = {
        "do": int(((hue < 10) | (hue > 165)).sum()),
        "vang": int(((hue >= 12) & (hue <= 35)).sum()),
        "xanh": int(((hue >= 40) & (hue <= 100)).sum()),
    }
    best = max(counts, key=counts.get)
    return best if counts[best] >= 0.5 * lit.sum() else "chua_ro"


def add_frame(
    tracks: dict[int, TrackState],
    frame_idx: int,
    obj_ids,
    obj_prompts: dict[int, str],
    masks,
    frame_rgb: np.ndarray,
    scores=None,
    score_thresh: float = 0.4,
) -> None:
    """Convert one frame of SAM3 output into shapes and append them to `tracks`."""
    H, W = frame_rgb.shape[:2]
    for k, oid in enumerate(obj_ids):
        oid = int(oid)
        prompt = obj_prompts.get(oid)
        if prompt not in PROMPTS:
            continue
        if scores is not None and float(scores[k]) < score_thresh:
            continue
        label, shape = PROMPTS[prompt]
        mask = np.asarray(masks[k]).astype(bool)
        if mask.ndim == 3:
            mask = mask[0]
        if mask.shape != (H, W):
            mask = cv2.resize(mask.astype(np.uint8), (W, H), interpolation=cv2.INTER_NEAREST).astype(bool)

        if shape == "polyline":
            geom = mask_to_polyline(mask)
        elif shape == "polygon":
            geom = mask_to_polygon(mask)
        else:
            geom = mask_to_box(mask)
        if geom is None:
            continue

        entry: dict = {"geom": geom, "attrs": {}}
        if label == "traffic_light":
            entry["light"] = guess_light_color(frame_rgb, geom)
        state = tracks.setdefault(oid, TrackState(label=label, shape=shape))
        state.frames[frame_idx] = entry


def finalize(
    tracks: dict[int, TrackState],
    label_defaults: dict[str, dict[str, str]],
    min_frames: int = 3,
) -> list[TrackState]:
    """Drop short (noisy) tracks and fill attributes without flicker.

    Traffic-light colour is decided once per track by majority vote, so the pre-label never
    flickers; annotators change it at the real switching frame.
    """
    out: list[TrackState] = []
    for state in tracks.values():
        if len(state.frames) < min_frames:
            continue
        defaults = dict(label_defaults.get(state.label, {}))
        if state.label == "traffic_light":
            votes = Counter(e.get("light", "chua_ro") for e in state.frames.values())
            votes.pop("chua_ro", None)
            if votes:
                defaults["color"] = votes.most_common(1)[0][0]
        for e in state.frames.values():
            e["attrs"] = dict(defaults)
        out.append(state)
    order = {"drivable": 0, "road_curb": 1, "lane": 2, "traffic_sign": 3, "traffic_light": 4}
    out.sort(key=lambda s: (order.get(s.label, 9), min(s.frames)))
    return out


def _fmt(v: float) -> str:
    return f"{v:.2f}"


def _shape_el(parent: ET.Element, state: TrackState, frame: int, entry: dict, outside: bool) -> None:
    tag = "box" if state.shape == "box" else state.shape
    el = ET.SubElement(parent, tag)
    el.set("frame", str(frame))
    el.set("keyframe", "1")
    el.set("outside", "1" if outside else "0")
    el.set("occluded", "0")
    el.set("z_order", "0")
    geom = entry["geom"]
    if tag == "box":
        x1, y1, x2, y2 = geom
        el.set("xtl", _fmt(x1))
        el.set("ytl", _fmt(y1))
        el.set("xbr", _fmt(x2))
        el.set("ybr", _fmt(y2))
    else:
        el.set("points", ";".join(f"{_fmt(x)},{_fmt(y)}" for x, y in geom))
    for name, value in entry["attrs"].items():
        a = ET.SubElement(el, "attribute", name=name)
        a.text = value


def build_xml(
    tracks: list[TrackState],
    n_frames: int,
    width: int,
    height: int,
    task_name: str,
    labels_path: str | Path,
) -> str:
    """Serialise tracks as CVAT for video 1.1 XML (importable with format 'CVAT 1.1')."""
    spec = json.loads(Path(labels_path).read_text(encoding="utf-8"))
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    meta = ET.SubElement(root, "meta")
    task = ET.SubElement(meta, "task")
    ET.SubElement(task, "name").text = task_name
    ET.SubElement(task, "size").text = str(n_frames)
    ET.SubElement(task, "mode").text = "interpolation"
    ET.SubElement(task, "start_frame").text = "0"
    ET.SubElement(task, "stop_frame").text = str(n_frames - 1)
    labels_el = ET.SubElement(task, "labels")
    for lab in spec:
        l_el = ET.SubElement(labels_el, "label")
        ET.SubElement(l_el, "name").text = lab["name"]
        ET.SubElement(l_el, "type").text = lab["type"]
        attrs_el = ET.SubElement(l_el, "attributes")
        for a in lab.get("attributes", []):
            a_el = ET.SubElement(attrs_el, "attribute")
            ET.SubElement(a_el, "name").text = a["name"]
            ET.SubElement(a_el, "mutable").text = "True" if a.get("mutable", True) else "False"
            ET.SubElement(a_el, "input_type").text = a["input_type"]
            ET.SubElement(a_el, "default_value").text = a["default_value"]
            ET.SubElement(a_el, "values").text = "\n".join(a["values"])
    orig = ET.SubElement(task, "original_size")
    ET.SubElement(orig, "width").text = str(width)
    ET.SubElement(orig, "height").text = str(height)

    for tid, state in enumerate(tracks):
        t_el = ET.SubElement(root, "track", id=str(tid), label=state.label, source="auto")
        frames = sorted(state.frames)
        for i, f in enumerate(frames):
            entry = state.frames[f]
            _shape_el(t_el, state, f, entry, outside=False)
            nxt = frames[i + 1] if i + 1 < len(frames) else None
            gap_or_end = (nxt is None and f < n_frames - 1) or (nxt is not None and nxt > f + 1)
            if gap_or_end:
                _shape_el(t_el, state, f + 1, entry, outside=True)

    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="utf-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def _self_test() -> None:
    """Build a synthetic clip, convert it and parse it back with cvat_utils."""
    import sys
    import tempfile

    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    from cvat_utils import count_track_flicker, parse_cvat_video_xml

    H, W, N = 720, 1280, 20
    obj_prompts = {1: "lane marking", 2: "drivable road surface", 3: "traffic light", 4: "traffic sign", 5: "road curb"}
    tracks: dict[int, TrackState] = {}
    for f in range(N):
        frame = np.zeros((H, W, 3), np.uint8)
        frame[100:160, 900:930] = (255, 0, 0)  # red light pixels
        masks, ids = [], []
        lane = np.zeros((H, W), bool)
        cv2.line(lane.view(np.uint8), (600 + f, 700), (640 + f, 420), 1, 6)
        masks.append(lane); ids.append(1)
        road = np.zeros((H, W), bool)
        cv2.fillPoly(road.view(np.uint8), [np.array([[100, 719], [1180, 719], [700, 400], [580, 400]])], 1)
        masks.append(road); ids.append(2)
        light = np.zeros((H, W), bool); light[100:160, 900:930] = True
        masks.append(light); ids.append(3)
        if f < 12:  # sign leaves the frame after f11
            sign = np.zeros((H, W), bool); sign[200:240, 1000:1040] = True
            masks.append(sign); ids.append(4)
        if f % 2 == 0:  # curb seen every other frame -> gaps
            curb = np.zeros((H, W), bool)
            cv2.line(curb.view(np.uint8), (1200, 719), (760, 420), 1, 5)
            masks.append(curb); ids.append(5)
        add_frame(tracks, f, ids, obj_prompts, masks, frame, scores=[0.9] * len(ids))

    defaults = load_label_defaults(here / "cvat_labels.json")
    final = finalize(tracks, defaults)
    xml = build_xml(final, N, W, H, "selftest", here / "cvat_labels.json")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "selftest.xml"
        p.write_text(xml, encoding="utf-8")
        parsed = parse_cvat_video_xml(p)
    labels = sorted({obs[0].label for obs in parsed.values()})
    light = next(o for obs in parsed.values() for o in obs if o.label == "traffic_light")
    sign_frames = [o.frame for obs in parsed.values() for o in obs if o.label == "traffic_sign"]
    print("tracks:", len(parsed), "labels:", labels)
    print("traffic_light colour:", light.attributes)
    print("traffic_sign frames:", min(sign_frames), "-", max(sign_frames))
    print("flicker:", count_track_flicker(parsed))
    assert labels == ["drivable", "lane", "road_curb", "traffic_light", "traffic_sign"], labels
    assert light.attributes["color"] == "do"
    assert max(sign_frames) == 11
    assert count_track_flicker(parsed) == 0
    print("self-test OK")


if __name__ == "__main__":
    _self_test()

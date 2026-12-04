#!/usr/bin/env python3
"""Create (or export) one member's CVAT task from scripts/cvat_assignment.json.

Each member runs this on their own machine with their own CVAT access token. The task is created
in the member's personal workspace on app.cvat.ai (free plan) unless --org is given.

  python scripts/create_cvat_tasks.py hieu            # tao task cua Hieu
  python scripts/create_cvat_tasks.py hieu --dry-run  # chi xem truoc, khong can token
  python scripts/create_cvat_tasks.py hieu --export   # tai nhan da gan ve data/cvat_export/

Name lookup ignores case and Vietnamese diacritics (hieu = Hiếu = HIEU).
The token is read from CVAT_TOKEN, or asked for once if it is not set (it is never saved).

The CVAT Online free plan allows only 3 tasks per account, so each member gets ONE task,
<team>_<Name> (e.g. NewHorizon_Hieu), holding all of their clips in the order of the assignment
file, with one job per clip (job 1 = first clip, ...). The per-clip pre-labels are merged into
that task on creation, and --export splits the task's annotations back into one file per clip,
data/cvat_export/<team>_<clip>_<Name>.xml with frames 0..19, so the QC scripts work unchanged.

The result is fixed: the assignment, labels and pre-label files are all in the repo, the task
name is fixed, and a task that already exists is reused, so running the same command again, on
any machine, gives the same task and never duplicates it. If an earlier run stopped after
creating the task but before loading the pre-label, the next run loads it into the empty task.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HOST = "https://app.cvat.ai"
IMPORT_FORMAT = "CVAT 1.1"
EXPORT_FORMAT = "CVAT for video 1.1"
SHAPE_TAGS = {"box", "polygon", "polyline", "points", "ellipse", "cuboid", "mask", "skeleton"}
CLIP_RE = re.compile(r"_(c\d+)_(\d+)\.[A-Za-z]+$")


def norm(text: str) -> str:
    """Lower-case and strip Vietnamese diacritics so 'Phí' matches 'phi'."""
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in text if unicodedata.category(c) != "Mn").strip().lower()


def find_member(assignment: dict, who: str) -> dict:
    wanted = norm(who)
    for m in assignment["members"]:
        if wanted in {norm(m["key"]), norm(m.get("name") or "")} - {""}:
            return m
    names = ", ".join(norm(m.get("name") or m["key"]) for m in assignment["members"])
    sys.exit(f"[ERROR] Khong tim thay thanh vien '{norm(who)}'. Go mot trong cac ten: {names}")


def plan_tasks(assignment: dict, member: dict, frames_dir: Path, prelabel_dir: Path) -> dict:
    team, key = assignment["team"], member["key"]
    clips = []
    for clip in member["clips"]:
        prelabel = prelabel_dir / f"{clip}.xml"
        clips.append(
            {
                "clip": clip,
                "file_name": f"{team}_{clip}_{key}",
                "overlap": clip in assignment.get("overlap_clips", []),
                "frames": sorted((frames_dir / clip).glob("*.jpg")),
                "prelabel": prelabel if prelabel.is_file() else None,
            }
        )
    return {"name": f"{team}_{key}", "team": team, "key": key, "clips": clips}


def _rel(p: Path) -> str:
    try:
        return str(p.resolve().relative_to(ROOT))
    except ValueError:
        return str(p)


def print_plan(member: dict, plan: dict) -> bool:
    ok = True
    who = norm(member.get("name") or member["key"]).title()  # ASCII: safe on any console
    total = sum(len(c["frames"]) for c in plan["clips"])
    print(f"Thanh vien: {who} ({member['role']})")
    print(f"Task CVAT: {plan['name']} ({total} frame, {len(plan['clips'])} job - moi clip 1 job)")
    for i, c in enumerate(plan["clips"], 1):
        tag = "overlap" if c["overlap"] else "rieng"
        pre = _rel(c["prelabel"]) if c["prelabel"] else "KHONG CO pre-label"
        print(f"  Job {i}: {c['clip']}  {tag:<7} {len(c['frames']):>2} frame  pre-label: {pre}")
        if len(c["frames"]) != 20:
            print(f"    [ERROR] {c['clip']} co {len(c['frames'])} frame, can dung 20.")
            ok = False
    return ok


def clip_offsets(frame_names: list[str], plan: dict) -> dict[str, int]:
    """Map each clip to its first frame index in the task, from the frame file names on the server."""
    clip_of = []
    for name in frame_names:
        m = CLIP_RE.search(Path(name).name)
        clip_of.append(m.group(1) if m else None)
    offsets = {}
    for c in plan["clips"]:
        n = len(c["frames"])
        if c["clip"] not in clip_of:
            sys.exit(f"[ERROR] Task tren CVAT khong co frame cua {c['clip']}. Xoa task do tren CVAT roi chay lai.")
        off = clip_of.index(c["clip"])
        if clip_of[off : off + n] != [c["clip"]] * n:
            sys.exit(f"[ERROR] Frame cua {c['clip']} tren CVAT khong lien nhau. Xoa task do tren CVAT roi chay lai.")
        offsets[c["clip"]] = off
    return offsets


def _shapes(track: ET.Element) -> list[ET.Element]:
    return [s for s in track if s.tag in SHAPE_TAGS]


def merge_prelabels(plan: dict, offsets: dict[str, int], total: int) -> str | None:
    """One CVAT 1.1 XML for the whole task: each clip's tracks shifted to the clip's frames."""
    root = ET.Element("annotations")
    ET.SubElement(root, "version").text = "1.1"
    next_id = 0
    for c in plan["clips"]:
        if c["prelabel"] is None:
            continue
        off, n = offsets[c["clip"]], len(c["frames"])
        for track in ET.parse(c["prelabel"]).getroot().findall("track"):
            new = copy.deepcopy(track)
            for s in _shapes(new):
                f = int(s.get("frame", "0"))
                if f >= n:  # a closing 'outside' past the clip end
                    new.remove(s)
                else:
                    s.set("frame", str(f + off))
            shapes = _shapes(new)
            if not shapes:
                continue
            last = max(shapes, key=lambda s: int(s.get("frame")))
            if last.get("outside", "0") != "1" and off + n < total:
                # Close the track at the clip boundary so it does not run on into the next clip.
                end = copy.deepcopy(last)
                end.set("frame", str(off + n))
                end.set("outside", "1")
                end.set("keyframe", "1")
                new.append(end)
            new.set("id", str(next_id))
            next_id += 1
            root.append(new)
    if next_id == 0:
        return None
    ET.indent(root)
    return ET.tostring(root, encoding="unicode", xml_declaration=True)


def split_export(xml_bytes: bytes, plan: dict, offsets: dict[str, int], out_dir: Path) -> list[tuple[Path, int]]:
    """Cut the whole-task export into one CVAT-for-video file per clip, frames renumbered from 0."""
    src = ET.fromstring(xml_bytes)
    meta = src.find("meta")
    written = []
    for c in plan["clips"]:
        off, n = offsets[c["clip"]], len(c["frames"])
        root = ET.Element("annotations")
        ET.SubElement(root, "version").text = src.findtext("version") or "1.1"
        if meta is not None:
            m = copy.deepcopy(meta)
            for holder in (m.find("task"), m.find("job"), m.find("project")):
                if holder is None:
                    continue
                for tag, val in (("name", c["file_name"]), ("size", n), ("start_frame", 0), ("stop_frame", n - 1)):
                    el = holder.find(tag)
                    if el is not None:
                        el.text = str(val)
                for tag in ("segments", "frames"):
                    el = holder.find(tag)
                    if el is not None:
                        holder.remove(el)
            root.append(m)
        count = 0
        for track in src.findall("track"):
            inside = [s for s in _shapes(track) if off <= int(s.get("frame", "-1")) < off + n]
            if not any(s.get("outside", "0") != "1" for s in inside):
                continue
            new = ET.SubElement(root, "track", dict(track.attrib))
            for s in inside:
                s2 = copy.deepcopy(s)
                s2.set("frame", str(int(s.get("frame")) - off))
                new.append(s2)
            count += 1
        ET.indent(root)
        path = out_dir / f"{c['file_name']}.xml"
        ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
        written.append((path, count))
    return written


def require_sdk() -> None:
    try:
        import cvat_sdk  # noqa: F401
    except ImportError:
        sys.exit(
            f"[ERROR] Python nay ({sys.executable}) chua cai cvat-sdk. Chay:\n"
            f"  \"{sys.executable}\" -m pip install -r requirements.txt"
        )


def connect(args):
    from cvat_sdk import make_client

    token = args.token or os.environ.get("CVAT_TOKEN")
    if not token and sys.stdin.isatty():
        import getpass

        print("Chua co CVAT_TOKEN. Tao token trong CVAT: avatar > Profile > Security > Personal access tokens.")
        token = getpass.getpass("Dan access token cua ban (khong hien tren man hinh): ").strip()
    if not token:
        sys.exit(
            "[ERROR] Thieu access token. Tao token trong CVAT (avatar > Profile > Security > "
            "Personal access tokens), roi chay trong PowerShell:  $env:CVAT_TOKEN = \"<token>\""
        )
    client = make_client(args.host, access_token=token)
    # "" = personal workspace; a slug = that organization.
    client.organization_slug = args.org or ""
    return client


def frame_names(task) -> list[str]:
    return [f.name for f in task.get_frames_info()]


def load_prelabel(task, plan: dict, offsets: dict[str, int], total: int) -> str:
    xml = merge_prelabels(plan, offsets, total)
    if xml is None:
        return "khong co pre-label"
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / f"{plan['name']}_prelabel.xml"
        path.write_text(xml, encoding="utf-8")
        task.import_annotations(IMPORT_FORMAT, str(path))
    return "da nap pre-label"


def print_jobs(args, task, plan: dict, offsets: dict[str, int]) -> None:
    clip_at = {off: clip for clip, off in offsets.items()}
    jobs = sorted(task.get_jobs(), key=lambda j: j.start_frame)
    for i, job in enumerate(jobs, 1):
        clip = clip_at.get(job.start_frame, "?")
        print(f"    Job {i} = {clip}: {args.host}/tasks/{task.id}/jobs/{job.id}")


def limit_message(args, tasks: list) -> str:
    lines = [
        "[ERROR] Tai khoan CVAT mien phi da dung het so task cho phep (goi Free: toi da 3 task).",
        "        Task dang co trong workspace nay:",
    ]
    lines += [f"          - {t.name}: {args.host}/tasks/{t.id}" for t in tasks] or ["          (khong liet ke duoc)"]
    lines += [
        "        Xoa task khong dung nua (mo link > Actions > Delete; muon giu nhan thi Actions > Backup",
        "        Task truoc), roi chay lai dung lenh nay.",
    ]
    return "\n".join(lines)


def create(args, plan: dict) -> int:
    from cvat_sdk.api_client.exceptions import ForbiddenException

    labels = json.loads(Path(args.labels).read_text(encoding="utf-8"))
    total = sum(len(c["frames"]) for c in plan["clips"])
    clip_len = len(plan["clips"][0]["frames"])
    use_prelabel = not args.no_prelabel
    with connect(args) as client:
        user = client.users.retrieve_current_user()
        where = f"organization '{args.org}'" if args.org else "workspace ca nhan"
        print(f"Dang nhap {args.host} voi tai khoan '{user.username}', tao task trong {where}.")
        tasks = list(client.tasks.list())
        old = [
            t for t in tasks
            if re.fullmatch(rf"{re.escape(plan['team'])}_c\d+_\w+", t.name) and not t.name.endswith("_gold")
        ]
        if old:
            print("[WARN] Ban con task kieu cu (moi clip 1 task), dang chiem cho cua goi Free. Nen xoa:")
            for t in old:
                print(f"         - {t.name}: {args.host}/tasks/{t.id}")

        task = next((t for t in tasks if t.name == plan["name"]), None)
        if task is not None:
            url = f"{args.host}/tasks/{task.id}"
            if task.size != total:
                print(f"[WARN] {plan['name']} da ton tai nhung co {task.size} frame (can {total}): {url}")
                print("       Xoa task nay tren CVAT roi chay lai lenh de tao lai.")
                return 1
            offsets = clip_offsets(frame_names(task), plan)
            ann = task.get_annotations()
            if use_prelabel and not (ann.tracks or ann.shapes or ann.tags):
                note = load_prelabel(task, plan, offsets, total)
                print(f"[OK] {plan['name']} da ton tai, vua nap bo sung ({note}): {url}")
            else:
                print(f"[SKIP] {plan['name']} da ton tai, giu nguyen: {url}")
            print_jobs(args, task, plan, offsets)
            return 0

        if use_prelabel and any(c["prelabel"] is None for c in plan["clips"]):
            missing = ", ".join(c["clip"] for c in plan["clips"] if c["prelabel"] is None)
            print(f"[WARN] Chua co pre-label cho: {missing} (data/prelabel/<clip>.xml); cac job do se trong.")
        try:
            task = client.tasks.create_from_data(
                spec={"name": plan["name"], "labels": labels, "segment_size": clip_len, "overlap": 0},
                resources=[str(p) for c in plan["clips"] for p in c["frames"]],
                data_params={"image_quality": 95, "sorting_method": "predefined"},
            )
        except ForbiddenException as e:
            if "maximum number of tasks" in str(getattr(e, "body", "") or e):
                print(limit_message(args, tasks))
                return 1
            raise
        offsets = clip_offsets(frame_names(task), plan)
        note = load_prelabel(task, plan, offsets, total) if use_prelabel else "khong nap pre-label"
        print(f"[OK] {plan['name']} ({task.size} frame, {note}): {args.host}/tasks/{task.id}")
        print_jobs(args, task, plan, offsets)
    return 0


def export(args, plan: dict) -> int:
    from cvat_sdk.core.proxies.types import Location

    out_dir = Path(args.export_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with connect(args) as client:
        task = next((t for t in client.tasks.list() if t.name == plan["name"]), None)
        if task is None:
            print(f"[ERROR] Chua co task {plan['name']} tren CVAT. Chay lenh tao task truoc (bo --export).")
            return 1
        offsets = clip_offsets(frame_names(task), plan)
        with tempfile.TemporaryDirectory() as d:
            zpath = Path(d) / "export.zip"
            task.export_dataset(EXPORT_FORMAT, zpath, include_images=False, location=Location.LOCAL)
            with zipfile.ZipFile(zpath) as z:
                xml = z.read("annotations.xml")
        for path, count in split_export(xml, plan, offsets, out_dir):
            print(f"[OK] {_rel(path)} ({count} track)")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Tao hoac export task CVAT cua mot thanh vien.")
    p.add_argument("name", nargs="?", help="Ten khong dau: hieu, phi, tuong, binh, dieu")
    p.add_argument("--member", default="", help="Giong 'name' (giu de tuong thich)")
    p.add_argument("--host", default=DEFAULT_HOST, help=f"May chu CVAT (mac dinh {DEFAULT_HOST})")
    p.add_argument("--org", default="", help="Slug organization; bo trong = workspace ca nhan")
    p.add_argument("--token", default="", help="Access token (mac dinh doc bien moi truong CVAT_TOKEN)")
    p.add_argument("--assignment", default=str(ROOT / "scripts" / "cvat_assignment.json"))
    p.add_argument("--labels", default=str(ROOT / "scripts" / "cvat_labels.json"))
    p.add_argument("--frames-dir", default=str(ROOT / "data" / "frames"))
    p.add_argument("--prelabel-dir", default=str(ROOT / "data" / "prelabel"))
    p.add_argument("--export-dir", default=str(ROOT / "data" / "cvat_export"))
    p.add_argument("--no-prelabel", action="store_true", help="Tao task trong, khong nap pre-label")
    p.add_argument("--dry-run", action="store_true", help="Chi in ke hoach, khong ket noi CVAT")
    p.add_argument("--export", action="store_true", help="Tai nhan da gan ve data/cvat_export/<team>_<clip>_<Ten>.xml")
    args = p.parse_args()

    who = args.name or args.member
    if not who:
        p.error("can ten thanh vien, vi du: python scripts/create_cvat_tasks.py hieu")
    assignment = json.loads(Path(args.assignment).read_text(encoding="utf-8"))
    member = find_member(assignment, who)
    plan = plan_tasks(assignment, member, Path(args.frames_dir), Path(args.prelabel_dir))
    ok = print_plan(member, plan)
    if args.dry_run:
        return 0 if ok else 1
    if not ok:
        return 1
    require_sdk()
    return export(args, plan) if args.export else create(args, plan)


if __name__ == "__main__":
    raise SystemExit(main())

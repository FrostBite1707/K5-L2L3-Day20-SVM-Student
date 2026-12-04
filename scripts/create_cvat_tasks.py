#!/usr/bin/env python3
"""Create (or export) one member's CVAT tasks from scripts/cvat_assignment.json.

Each member runs this on their own machine with their own CVAT access token. Tasks are created
in the member's personal workspace on app.cvat.ai (free plan) unless --org is given.

  python scripts/create_cvat_tasks.py hieu            # tao task cua Hieu
  python scripts/create_cvat_tasks.py hieu --dry-run  # chi xem truoc, khong can token
  python scripts/create_cvat_tasks.py hieu --export   # tai nhan da gan ve data/cvat_export/

Name lookup ignores case and Vietnamese diacritics (hieu = Hiếu); member keys (ann1, ...) also work.
The token is read from CVAT_TOKEN, or asked for once if it is not set (it is never saved).

The result is fixed: the assignment, labels and pre-label files are all in the repo, task names
are <team>_<clip>_<key> (e.g. NewHorizon_c06_ann1), and a task that already exists is reused, so
running the same command again, on any machine, gives the same tasks and never duplicates them.
If an earlier run stopped after creating a task but before loading its pre-label, the next run
loads the pre-label into that empty task.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import unicodedata
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_HOST = "https://app.cvat.ai"
IMPORT_FORMAT = "CVAT 1.1"
EXPORT_FORMAT = "CVAT for video 1.1"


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


def plan_tasks(assignment: dict, member: dict, frames_dir: Path, prelabel_dir: Path) -> list[dict]:
    team = assignment["team"]
    plan = []
    for clip in member["clips"]:
        frames = sorted((frames_dir / clip).glob("*.jpg"))
        prelabel = prelabel_dir / f"{clip}.xml"
        plan.append(
            {
                "clip": clip,
                "name": f"{team}_{clip}_{member['key']}",
                "overlap": clip in assignment.get("overlap_clips", []),
                "frames": frames,
                "prelabel": prelabel if prelabel.is_file() else None,
            }
        )
    return plan


def print_plan(member: dict, plan: list[dict]) -> bool:
    ok = True
    who = norm(member.get("name") or member["key"]).title()  # ASCII: safe on any console
    print(f"Thanh vien: {who} [{member['key']}, {member['role']}] - {len(plan)} task")
    for t in plan:
        tag = "overlap" if t["overlap"] else "rieng"
        pre = t["prelabel"].relative_to(ROOT) if t["prelabel"] else "KHONG CO pre-label"
        print(f"  - {t['name']:<32} {tag:<7} {len(t['frames']):>2} frame  pre-label: {pre}")
        if len(t["frames"]) != 20:
            print(f"    [ERROR] {t['clip']} co {len(t['frames'])} frame, can dung 20.")
            ok = False
    return ok


def connect(args):
    try:
        from cvat_sdk import make_client
    except ImportError:
        sys.exit("[ERROR] Chua cai cvat-sdk. Chay: python -m pip install -r requirements.txt")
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


def create(args, plan: list[dict]) -> int:
    from cvat_sdk.core.proxies.tasks import ResourceType

    labels = json.loads(Path(args.labels).read_text(encoding="utf-8"))
    with connect(args) as client:
        user = client.users.retrieve_current_user()
        where = f"organization '{args.org}'" if args.org else "workspace ca nhan"
        print(f"Dang nhap {args.host} voi tai khoan '{user.username}', tao task trong {where}.")
        existing = {t.name: t for t in client.tasks.list()}
        for t in plan:
            if t["name"] in existing:
                task = existing[t["name"]]
                url = f"{args.host}/tasks/{task.id}"
                if task.size != len(t["frames"]):
                    print(f"[WARN] {t['name']} da ton tai nhung co {task.size} frame (can {len(t['frames'])}): {url}")
                    print("       Xoa task nay tren CVAT roi chay lai lenh de tao lai.")
                    continue
                ann = task.get_annotations()
                empty = not (ann.tracks or ann.shapes or ann.tags)
                if empty and t["prelabel"] is not None and not args.no_prelabel:
                    task.import_annotations(IMPORT_FORMAT, str(t["prelabel"]))
                    print(f"[OK] {t['name']} da ton tai, vua nap bo sung pre-label: {url}")
                else:
                    print(f"[SKIP] {t['name']} da ton tai, giu nguyen: {url}")
                continue
            if t["prelabel"] is None and not args.no_prelabel:
                print(f"[WARN] {t['name']}: chua co data/prelabel/{t['clip']}.xml, tao task trong.")
            task = client.tasks.create_from_data(
                spec={"name": t["name"], "labels": labels},
                resource_type=ResourceType.LOCAL,
                resources=[str(p) for p in t["frames"]],
                data_params={"image_quality": 95, "sorting_method": "natural"},
            )
            if t["prelabel"] is not None and not args.no_prelabel:
                task.import_annotations(IMPORT_FORMAT, str(t["prelabel"]))
                note = "da nap pre-label"
            else:
                note = "khong co pre-label"
            print(f"[OK] {t['name']} ({task.size} frame, {note}): {args.host}/tasks/{task.id}")
    return 0


def export(args, plan: list[dict]) -> int:
    from cvat_sdk.core.proxies.types import Location

    out_dir = Path(args.export_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    with connect(args) as client:
        existing = {t.name: t for t in client.tasks.list()}
        for t in plan:
            task = existing.get(t["name"])
            if task is None:
                print(f"[SKIP] {t['name']}: chua co task tren CVAT.")
                continue
            with tempfile.TemporaryDirectory() as d:
                zpath = Path(d) / "export.zip"
                task.export_dataset(EXPORT_FORMAT, zpath, include_images=False, location=Location.LOCAL)
                with zipfile.ZipFile(zpath) as z:
                    xml = z.read("annotations.xml")
            target = out_dir / f"{t['name']}.xml"
            target.write_bytes(xml)
            print(f"[OK] {t['name']} -> {target.relative_to(ROOT) if target.is_relative_to(ROOT) else target}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(description="Tao hoac export task CVAT cua mot thanh vien.")
    p.add_argument("name", nargs="?", help="Ten khong dau: hieu, phi, tuong, binh, dieu")
    p.add_argument("--member", default="", help="Giong 'name' (giu de tuong thich); nhan ca key ann1, ...")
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
    p.add_argument("--export", action="store_true", help="Tai nhan da gan ve data/cvat_export/<task>.xml")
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
    return export(args, plan) if args.export else create(args, plan)


if __name__ == "__main__":
    raise SystemExit(main())

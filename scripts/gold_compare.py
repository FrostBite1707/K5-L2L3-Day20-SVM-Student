#!/usr/bin/env python3
"""Compare annotator XMLs against team-gold and suggest Release / Hold / Rework."""

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from iaa_video import compare_pair


def suggest_decision(qc_csv: Path | None, pending_cr: int) -> tuple[str, str]:
    """Apply Section 7 decision rules in order."""
    if qc_csv is None or not qc_csv.is_file():
        return "Hold", "Chua co qc2_sheet.csv de kiem tra du 60 nhan."

    with qc_csv.open("r", encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("sample_id") or "").strip()]

    total = len(rows)
    if total < 60:
        return "Hold", f"Mau kiem moi co {total}/60 nhan; can kiem them cho du 60."

    heavy = [r for r in rows if (r.get("severity") or "").strip().lower() == "nang"]
    if heavy:
        only_qcd25 = all((r.get("qc_code") or "").strip().upper() == "QCD-25" for r in heavy)
        if only_qcd25:
            return "Hold", f"Co {len(heavy)} loi nang QCD-25 (thieu thong tin nguon)."
        return "Rework", f"Co {len(heavy)} loi nang."

    major = [r for r in rows if (r.get("severity") or "").strip().lower() == "chinh"]
    major_pct = (len(major) / total) * 100.0
    if major_pct > 5.0:
        return "Rework", f"Loi chinh {len(major)}/{total} ({major_pct:.1f}% > 5%)."

    if pending_cr > 0:
        return "Hold", f"Con {pending_cr} ca/form dang cho coach duyet."

    return "Release", f"Dat chuan: {total} nhan, loi nang 0, loi chinh {major_pct:.1f}% (<= 5%)."


def main() -> int:
    parser = argparse.ArgumentParser(description="Compare annotators vs team-gold and suggest Release/Hold/Rework.")
    parser.add_argument("--gold", required=True, help="Path to team-gold CVAT XML")
    parser.add_argument("--annotators", nargs="+", required=True, help="Paths to annotator CVAT XMLs")
    parser.add_argument("--qc-sheet", default="qc/qc2_sheet.csv", help="Path to qc2_sheet.csv")
    parser.add_argument("--pending-cr", type=int, default=0, help="Number of edge cases/CRs still awaiting coach approval")
    args = parser.parse_args()

    gold_path = Path(args.gold)
    f1_scores: list[float] = []

    print(f"Comparing against team-gold: {gold_path.name}")
    for ann in args.annotators:
        ann_path = Path(ann)
        res = compare_pair(ann_path, gold_path)
        f1 = res["overall_f1"]
        f1_scores.append(f1)
        print(f"  {ann_path.name}: F1={f1:.3f}, ID_switch={res['id_switches']}, Flicker={res['flicker']}")

    if f1_scores:
        print(f"Mean F1 vs team-gold: {sum(f1_scores) / len(f1_scores):.3f}")

    decision, reason = suggest_decision(Path(args.qc_sheet), args.pending_cr)
    print(f"\nSuggested Decision: {decision} — {reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

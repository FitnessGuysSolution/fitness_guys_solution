"""Summarize the official benchmark runner CSV for the defense materials."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path
from statistics import fmean

METHODS = ("distance", "earliest", "selected")
METRICS = ("distance_km", "makespan_minutes")


def read_cases(file: Path) -> dict[str, dict[str, dict]]:
    cases: dict[str, dict[str, dict]] = defaultdict(dict)
    with file.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            case_id, method, status = row["case_id"], row["method"], row["status"]
            if not case_id or method not in METHODS or method in cases[case_id]:
                raise ValueError(f"Invalid or duplicate record for {case_id!r}, {method!r}")
            if status not in {"ok", "incomplete", "error"} or (row["complete"] == "True") != (status == "ok"):
                raise ValueError(f"Invalid status for {case_id}, {method}")
            if status == "ok":
                for metric in METRICS:
                    value = float(row[metric])
                    if not isfinite(value) or value < 0:
                        raise ValueError(f"Invalid {metric} for {case_id}, {method}")
                    row[metric] = value
            cases[case_id][method] = row
    if not cases:
        raise ValueError("The runner CSV has no cases")
    for case_id, rows in cases.items():
        if set(rows) != set(METHODS) or len({r["difficulty"] for r in rows.values()}) != 1:
            raise ValueError(f"Inconsistent or missing records for {case_id}")
        verified = [rows[method] for method in METHODS[:2] if rows[method]["status"] == "ok"]
        chosen = rows["selected"]
        if not verified:
            if chosen["status"] == "ok":
                raise ValueError(f"{case_id} has no verified candidate for its selected result")
            continue
        best = min(verified, key=lambda row: tuple(row[metric] for metric in METRICS))
        if (chosen["status"] != "ok" or chosen["selected_from"] != best["method"]
                or any(chosen[metric] != best[metric] for metric in METRICS)):
            raise ValueError(f"{case_id} has an inconsistent selected result")
    return dict(cases)


def means(rows: list[dict]) -> dict:
    return {f"mean_{metric}": fmean(row[metric] for row in rows) if rows else None
            for metric in METRICS}


def summarize(cases: list[dict[str, dict]]) -> dict:
    verified = {method: [case[method] for case in cases if case[method]["status"] == "ok"]
                for method in METHODS}
    paired = [case for case in cases if all(case[method]["status"] == "ok" for method in METHODS[:2])]
    return {
        "cases": len(cases),
        "complete": {method: len(rows) for method, rows in verified.items()},
        "errors": {method: sum(case[method]["status"] == "error" for case in cases) for method in METHODS},
        "selected_from": dict(Counter(row["selected_from"] for row in verified["selected"])),
        "selected_means": means(verified["selected"]),
        "matched_cases": len(paired),
        "matched_means": {method: means([case[method] for case in paired]) for method in METHODS[:2]},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path, help="Per-case CSV emitted by scooter_rebalance.run_benchmarks")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--commit", required=True, help="Project revision used for the run")
    parser.add_argument("--archive", type=Path, help="Optional original archive for provenance")
    args = parser.parse_args()
    try:
        if args.csv.resolve() == args.output.resolve():
            raise ValueError("Use a distinct output path")
        cases = read_cases(args.csv)
        groups = defaultdict(list)
        for case in cases.values():
            groups[case["selected"]["difficulty"]].append(case)
        result = {
            "scope": "Course Benchmark v2 runner CSV, official evaluator replay for complete explicit routes",
            "source_commit": args.commit,
            "source_csv": args.csv.name,
            "archive_sha256": sha256(args.archive.read_bytes()).hexdigest() if args.archive else None,
            "overall": summarize(list(cases.values())),
            "by_difficulty": {label: summarize(rows) for label, rows in sorted(groups.items())},
            "completion_gaps": [
                {"case_id": case_id, **{method: case[method]["status"] for method in METHODS}}
                for case_id, case in cases.items()
                if case["distance"]["status"] != "ok" or case["earliest"]["status"] != "ok"
            ],
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    except (OSError, TypeError, KeyError, ValueError) as error:
        parser.exit(1, f"Cannot summarize benchmark: {error}\n")


if __name__ == "__main__":
    main()

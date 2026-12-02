"""Run both Greedy rules and check the driven routes with benchmark v2."""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from dataclasses import dataclass
from importlib.util import module_from_spec, spec_from_file_location
from math import isclose
from pathlib import Path
from time import perf_counter
from typing import Callable

from .benchmark_io import parse_case, to_benchmark_solution
from .greedy import plan_greedy
from .models import EPS, Case
from .routing import AStarRouter
from .simulation import simulate


_METHODS = ("distance", "earliest")
_COLUMNS = (
    "case_id", "difficulty", "period", "method", "selected_from", "status",
    "complete", "unmet_target", "distance_km", "makespan_minutes", "reroute_count",
    "runtime_ms", "error",
)
_CASE_ERRORS = (OSError, ValueError, TypeError, KeyError, RuntimeError)


@dataclass
class _Outcome:
    row: dict
    solution: dict | None = None


def _read_json(path: Path):
    with path.open(encoding="utf-8-sig") as stream:
        return json.load(stream)


def _case_entries(directory: Path, case_ids: list[str]) -> list[dict]:
    manifest = _read_json(directory / "manifest.json")
    if not isinstance(manifest, dict) or manifest.get("version") != 2:
        raise ValueError("Expected a version 2 benchmark manifest")
    entries = manifest.get("cases")
    if not isinstance(entries, list) or not entries or manifest.get("total_cases") != len(entries):
        raise ValueError("The benchmark manifest must contain all its declared cases")
    by_id = {}
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Invalid case entry in the benchmark manifest")
        case_id = entry.get("id")
        if not isinstance(case_id, str) or re.fullmatch(r"[A-Za-z0-9_-]+", case_id) is None:
            raise ValueError(f"Invalid case ID in benchmark manifest: {case_id!r}")
        if case_id in by_id:
            raise ValueError(f"Duplicate case ID in benchmark manifest: {case_id}")
        by_id[case_id] = entry
    unknown = [case_id for case_id in case_ids if case_id not in by_id]
    if unknown:
        raise ValueError(f"Unknown benchmark case IDs: {', '.join(unknown)}")
    return [by_id[case_id] for case_id in dict.fromkeys(case_ids)] if case_ids else entries


def _load_evaluator(path: Path) -> Callable[[dict, dict], dict]:
    spec = spec_from_file_location("_course_benchmark_v2", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot load benchmark evaluator from {path}")
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    evaluate = getattr(module, "evaluate", None)
    if not callable(evaluate):
        raise ValueError(f"{path} does not provide an evaluate function")
    return evaluate


def _run_strategy(case: Case, raw: dict, method: str, evaluate: Callable) -> _Outcome:
    row = {"method": method, "status": "error", "complete": False}
    start = perf_counter()
    solution = None
    try:
        router = AStarRouter(case)
        plan = plan_greedy(case, router.find_path, strategy=method)
        result = simulate(case, plan, router.find_path)
        row.update(
            unmet_target=result.unmet_target,
            distance_km=result.distance_km,
            makespan_minutes=result.makespan_minutes,
            reroute_count=sum(len(trace.reroutes) for trace in result.traces.values()),
        )
        if not result.complete:
            row.update(status="incomplete", error="; ".join(result.errors) or "The plan did not meet all targets")
        else:
            candidate = to_benchmark_solution(result)
            if any("edge_ids" not in stop for route in candidate["routes"] for stop in route["stops"]):
                raise ValueError("The solution must specify edge_ids on every stop")
            checked = evaluate(raw, candidate)
            if checked["complete"] is not True or checked["final_stock"] != result.final_stock:
                raise ValueError("Evaluator and simulator disagree on final stock or completeness")
            for metric in ("distance_km", "makespan_minutes"):
                if not isclose(checked[metric], row[metric], rel_tol=0.0, abs_tol=EPS):
                    raise ValueError(f"Evaluator and simulator disagree on {metric}: {checked[metric]} vs {row[metric]}")
            row.update(status="ok", complete=True)
            solution = candidate
    except Exception as error:
        row["error"] = str(error) or type(error).__name__
    row["runtime_ms"] = (perf_counter() - start) * 1000
    return _Outcome(row, solution)


def _select(outcomes: list[_Outcome]) -> _Outcome:
    runtime = sum(outcome.row["runtime_ms"] for outcome in outcomes)
    eligible = [outcome for outcome in outcomes if outcome.row["status"] == "ok"]
    if eligible:
        best = min(eligible, key=lambda outcome: (outcome.row["distance_km"], outcome.row["makespan_minutes"]))
        row = dict(best.row, method="selected", selected_from=best.row["method"], runtime_ms=runtime)
        return _Outcome(row, best.solution)
    status = "error" if any(outcome.row["status"] == "error" for outcome in outcomes) else "incomplete"
    failures = "; ".join(f"{outcome.row['method']}: {outcome.row['error']}" for outcome in outcomes)
    return _Outcome(dict(method="selected", status=status, complete=False, runtime_ms=runtime, error=failures))


def _run_case(directory: Path, entry: dict, evaluate: Callable) -> tuple[dict, list[_Outcome]]:
    case_id = entry["id"]
    fields = {"case_id": case_id, "difficulty": entry.get("difficulty", ""), "period": entry.get("period", "")}
    try:
        path = (directory / entry["file"]).resolve()
        if not path.is_relative_to(directory):
            raise ValueError("Case file must be inside the benchmark directory")
        raw = _read_json(path)
        case = parse_case(raw)
        if case.id != case_id:
            raise ValueError(f"Manifest ID {case_id!r} does not match case ID {case.id!r}")
        fields.update(difficulty=case.difficulty, period=case.period)
        return fields, [_run_strategy(case, raw, method, evaluate) for method in _METHODS]
    except _CASE_ERRORS as error:
        return fields, [
            _Outcome(dict(method=method, status="error", complete=False, runtime_ms=0.0, error=str(error)))
            for method in _METHODS
        ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmark-dir", type=Path, required=True, help="directory containing manifest.json and benchmark.py")
    parser.add_argument("--output", type=Path, required=True, help="path to the CSV report")
    parser.add_argument("--case-id", action="append", default=[], help="restrict the run to this manifest case; repeatable")
    parser.add_argument("--solutions-dir", type=Path, help="optionally save evaluator-approved route JSON files")
    args = parser.parse_args(argv)

    directory = args.benchmark_dir.resolve()
    counts = Counter()
    try:
        cases = _case_entries(directory, args.case_id)
        evaluate = _load_evaluator(directory / "benchmark.py")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        if args.solutions_dir is not None:
            args.solutions_dir.mkdir(parents=True, exist_ok=True)

        with args.output.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=_COLUMNS)
            writer.writeheader()
            for entry in cases:
                fields, outcomes = _run_case(directory, entry, evaluate)
                for outcome in (*outcomes, _select(outcomes)):
                    method, status = outcome.row["method"], outcome.row["status"]
                    writer.writerow({**fields, **outcome.row})
                    counts[method, status] += 1
                    if args.solutions_dir is not None and outcome.solution is not None:
                        target = args.solutions_dir / f"{fields['case_id']}.{method}.json"
                        target.write_text(json.dumps(outcome.solution, indent=2) + "\n", encoding="utf-8")
    except _CASE_ERRORS as error:
        parser.exit(1, f"Benchmark error: {error}\n")

    print(f"Checked {len(cases)} cases. CSV: {args.output}")
    for method in (*_METHODS, "selected"):
        print(f"{method}: {counts[method, 'ok']} complete, {counts[method, 'incomplete']} incomplete, "
              f"{counts[method, 'error']} errors")
    errors = any(counts[method, "error"] for method in _METHODS)
    return int(errors or counts["selected", "ok"] != len(cases))


if __name__ == "__main__":
    raise SystemExit(main())

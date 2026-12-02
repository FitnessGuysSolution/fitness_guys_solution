# Scooter Rebalancing

**Version 0.1.0 · Python prototype**

The prototype moves shared scooters from surplus stations to deficit stations on
a directed road graph. A greedy planner assigns trips to vans, A* finds paths
using travel times for the selected period, and the simulator reroutes vans when
roads close. The simulation reports total distance and the time when the last
van finishes.

## Requirements

- Python 3.10 or later
- Run the commands below from the repository root. The prototype uses the Python
  standard library.
- To replay results with the official evaluator, obtain the course benchmark v2
  directory containing `benchmark.py`, `manifest.json`, and `cases/`.

## Launch the interactive demo

Run the road closure scenario with the fixed reference plan:

```bash
python3 -B -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --reference-plan
```

To demonstrate automatic trip assignment on `easy_daytime_s11`, run this in
PowerShell with benchmark v2 extracted next to the repository.

```powershell
python -B -m scooter_rebalance.demo --case "..\benchmarks_v2\benchmarks_v2\cases\easy_daytime_s11.json" --strategy earliest
```

The English dashboard uses Tkinter. Click **Play** to advance automatically or
use **Previous step** and **Next step** to review one event at a time. A manual
step pauses playback and shows the map, metrics and activity at that moment.
**Activity** explains road closures, pickups, deliveries and detours. The
**Vans** tab shows loads and assignments.
Map badges show station numbers such as **01**, and the **Stations** tab lists
them as **Station 01**, including labels omitted on dense maps where they would
overlap. A station marker opens its details. The simulator and benchmark JSON
use the original identifiers.

Add `--text` for the same activity in the terminal. For a different benchmark
case, pass its path to `--case` and use `--strategy earliest` or
`--strategy distance` in place of `--reference-plan`.

## Run the road closure example from Python

The included fixture starts two vans at pickup stations. One road closes while
the first van is moving. The fixed plan makes the detour and its expected metrics
reproducible.

```bash
python3 -B - <<'PY'
import json
from pathlib import Path

from scooter_rebalance.benchmark_io import load_case, to_benchmark_solution
from scooter_rebalance.models import Trip
from scooter_rebalance.routing import AStarRouter
from scooter_rebalance.simulation import simulate

case = load_case("tests/fixtures/edge_closure_detour.json")
router = AStarRouter(case)
plan = {
    "v0": (Trip("a", "d", 6),),
    "v1": (Trip("b", "d", 6),),
}
result = simulate(case, plan, router.find_path)
print(f"Complete: {result.complete}")
print(f"Distance: {result.distance_km:.1f} km")
print(f"Makespan: {result.makespan_minutes:.1f} minutes")
for trace in result.traces.values():
    for reroute in trace.reroutes:
        print(f"{trace.truck_id} rerouted from {reroute.node_id}: {reroute.new_edge_ids}")

solution = to_benchmark_solution(result)
Path("solution.json").write_text(json.dumps(solution, indent=2) + "\n", encoding="utf-8")
PY
```

Expected output includes `Complete: True`, `Distance: 4.9 km`, and
`Makespan: 8.0 minutes`. Van `v0` reroutes from `X` through `C`. The command
writes `solution.json` with the actual edges driven to each stop, including
empty lists for stops at the van's current node. The exporter raises
`ValueError` if the simulation is incomplete.

## Plan a benchmark case automatically

In the example above, change the path passed to `load_case` to a case from the
benchmark manifest. Replace the fixed plan with the greedy planner:

```python
from scooter_rebalance.greedy import plan_greedy

plan = plan_greedy(case, router.find_path, strategy="earliest")
```

Use `distance` to prioritize additional kilometers per scooter or `earliest`
to prioritize predicted trip completion time. Inspect `result.unmet_target`
and `result.errors` when `result.complete` is false. The demo and Python API use the same planner and simulator.

To replay the road closure example with the official evaluator, set
`BENCHMARK_DIR` to the extracted course benchmark directory:

```bash
BENCHMARK_DIR=/path/to/benchmarks_v2
PYTHONPATH="$BENCHMARK_DIR" python3 -B - <<'PY'
from benchmark import evaluate, read_json

case = read_json("tests/fixtures/edge_closure_detour.json")
solution = read_json("solution.json")
report = evaluate(case, solution)
for key in ("complete", "distance_km", "makespan_minutes"):
    print(f"{key}: {report[key]}")
PY
```

When replaying a different case, pass the same case path that you used to
generate `solution.json`.

## Run the tests

```bash
python3 -B -m unittest discover -s tests -v
```

## Run and verify the full benchmark

In PowerShell with Python 3.10+, set `$bench` to the extracted folder that
contains `manifest.json`, `benchmark.py`, and `cases/`.

```powershell
$bench = "PATH_TO_EXTRACTED_BENCHMARKS_V2"
python -B -m scooter_rebalance.run_benchmarks --benchmark-dir $bench --output results/smoke.csv --case-id edge_closure_detour --case-id easy_daytime_s11 --case-id medium_daytime_s11 --case-id hard_daytime_s11 --case-id hard_morning_s101 --solutions-dir results/solutions
python -B -m scooter_rebalance.run_benchmarks --benchmark-dir $bench --output results/v2.csv
```

The runner tries both strategies and replays completed plans with the official
evaluator. Each scenario gets two candidate rows and a `selected` row for the
verified plan with the shortest total distance, using makespan to break ties.
The runner returns a nonzero exit code if a scenario has no verified plan or if a
candidate raises an error. The optional JSON exports contain actual `edge_ids`
and can be verified independently:

```powershell
python -B "$bench/benchmark.py" evaluate "$bench/cases/edge_closure_detour.json" results/solutions/edge_closure_detour.selected.json
```

In the 1,000-case benchmark v2 integration run, the official evaluator
accepted 999 complete results with `distance` and 1,000 with `earliest`.
All 1,000 scenarios had a verified `selected` plan. `hard_morning_s101`
completed with `earliest`.

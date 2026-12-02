# Participant 1 Contribution Report

| Field | Details |
| --- | --- |
| Participant | Iaroslav Berezovskii |
| Project | FitnessGuysSolution scooter rebalancing prototype |
| Prototype version | 0.1.0 |
| Benchmark format | Course benchmark v2 |

## My responsibility

I implemented the shared Python data contracts, benchmark input validation,
inventory rules for pickup and drop-off, and export of completed simulations.
These pieces connect the course benchmark to our planner, router, simulator, and
visualization. I added a road closure fixture and tests, checked the exported
routes with the official evaluator, and wrote the usage guide for version 0.1.0.

## What I implemented

### Shared Python data contracts

I defined the records in [models.py](../scooter_rebalance/models.py) so that the
team could use the same field names and types across modules. `Case` indexes
nodes, directed edges, stations, and trucks by ID and carries the scenario
period, deadline, and road closures. `Trip` and `Plan` represent the requested
scooter transfers, while `PathFinder` and `PathResult` define how the other
modules call the router and receive directions, distance, and travel time.

I also defined records for traversals, station visits, reroutes, and simulation
results. `TruckFrame` and `SimulationFrame` describe the state shown by the
visualization. The records use frozen dataclasses, and the shared contract
treats the dictionaries inside input records as read-only. The simulator
maintains its own changing inventory and vehicle state. I defined
`EPS = 1e-9` as the shared time comparison tolerance.

### Benchmark v2 input and validation

I implemented `load_case(path)` and `parse_case(raw)` in
[benchmark_io.py](../scooter_rebalance/benchmark_io.py). The loader accepts UTF-8
JSON with an optional byte order mark. The parser checks the weekday weighted
graph header, the selected period, and its deadline. It validates unique IDs,
references between entities, positive finite distances and travel times for
all four periods, and nonnegative integer station counts. It also checks
matching inventory and target totals, the 150–200 scooter range, and the
requirement for two to five empty vans with capacity for ten scooters each.

For road closures, I checked that each event falls strictly between the start
and deadline and identifies a nonempty set of known, distinct roads. The
parser sorts events by time and preserves values without rounding. It keeps
station IDs separate from road graph node IDs, including intersections that
have no station. Invalid input raises a `ValueError` that identifies the
affected field or ID.

### Pickup and drop-off rules

I implemented `apply_stop` in [inventory.py](../scooter_rebalance/inventory.py)
as a pure function. It verifies integer counts, a positive capacity, and an
initial load within capacity. It then checks that the van can unload the
requested quantity, that the station can supply the pickup after the
unloading, and that the resulting van load fits. A valid stop returns the new
station stock and truck load together. The simulator can apply both values
after the checks pass.

For example, a truck carrying five scooters can drop three and pick up four
at a station holding two. The function returns a station stock of one and a
truck load of six.

### Export of driven routes

I implemented `to_benchmark_solution(result)` to export a completed
simulation. It sorts routes by truck ID, skips trucks with no visits, and
preserves the order of each truck's stops. Every stop carries its station ID,
pickup and drop quantities, and the edge IDs that the van actually traversed
since its previous stop or start. An empty list records a stop at the current
node. The exporter raises `ValueError` for an incomplete result, so benchmark
submissions contain explicit routes for completed work.

## How I verified the work

I added [inventory tests](../tests/test_inventory.py),
[input and export tests](../tests/test_benchmark_io.py), and the
[road closure fixture](../tests/fixtures/edge_closure_detour.json). The tests
cover drop-before-pickup order, insufficient station stock or truck load,
capacity limits, BOM handling, invalid references, event ordering, numeric
precision, exports with empty pickup paths, and rejection of incomplete runs.

In the control scenario, two vans each carry six scooters to station `d`.
The road `X_D` closes at minute 1. Van `v0` reaches `X` at minute 2 and
reroutes through `C`. Its exported delivery path is
`["A_X", "X_C", "C_D"]`. Van `v1` arrives at minute 3 and `v0` arrives at
minute 8. The official v2 evaluator replayed the exported routes and confirmed
a complete result, **4.9 km** of total distance, and an **8.0-minute** makespan.

I loaded every case from the official 1,000-case manifest and exercised the
team's two greedy strategies with the same A* router and simulator. For every
complete result, I exported the explicit routes and checked completeness,
distance, and makespan against the official evaluator.

| Strategy | Complete exports verified | Manifest cases |
| --- | ---: | ---: |
| `distance` | 999 | 1,000 |
| `earliest` | 1,000 | 1,000 |

The `distance` run left `hard_morning_s101` incomplete. The `earliest` run
completed that case. The official evaluator and simulator agreed on distance
and makespan for every verified export. After the README merge, all **29**
repository tests passed on `main`.

To reproduce the control scenario from the repository root:

```bash
python3 -B -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --reference-plan --text
python3 -B -m unittest discover -s tests -v
```

The [project README](../README.md) shows how to export the example as
`solution.json` and replay it with the external benchmark evaluator. I kept
the course benchmark archive external and committed the small control fixture
for local testing.

## Delivery and team integration

| Commit | Contribution |
| --- | --- |
| `26f0588` | Defined the shared package and Python records for the team. |
| `217e47c` | Implemented and tested the pickup and drop-off rules. |
| `2f07c91` | Added benchmark input validation, explicit route export, the control fixture, and tests. |
| `7de6f8a` | Documented version 0.1.0, including demo commands, Python usage, evaluator replay, and tests. |

My modules plug into the team's A* router, greedy planner, simulator, and
visualization. The implementation and documentation were merged into `main`.
[Implementation pull request #3](https://github.com/FitnessGuysSolution/fitness_guys_solution/pull/3)
[Documentation pull request #4](https://github.com/FitnessGuysSolution/fitness_guys_solution/pull/4)

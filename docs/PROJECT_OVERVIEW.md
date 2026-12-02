# Scooter Rebalancing

**FitnessGuysSolution · Introduction to Artificial Intelligence hackathon · Python prototype 0.1.0**

## Problem and scope

An urban scooter-sharing operator needs to move scooters from stations with surplus stock to stations with a shortfall before the next demand window. The case supplies the present and target stock. Vans start empty and have limited capacity. Travel times vary by weekday period, and road closures can invalidate a path while a van is moving. The prototype assigns transfers to vans, routes their stops and simulates what the fleet actually does. [Hackathon brief, lecture pp. 21–25](presentations/Week%2014%20Lecture%20Slides.pdf).

The v2 input represents the city as a directed weighted graph. Each edge has its own distance in kilometers and travel time in minutes for morning, daytime, evening and night. Stations refer to map nodes, which may also be ordinary junctions. The loader validates the selected period and deadline, matching stock and target totals, 150–200 scooters, two to five empty vans with capacity for ten scooters each, and timed closures of known directed edges. Demand targets already come from the case. Loading and unloading are instantaneous in the simulator. [Input implementation](../scooter_rebalance/benchmark_io.py) · [Implementation plan](../IMPLEMENTATION_PLAN.md).

## How the prototype works

| Stage | Method and output |
| --- | --- |
| Read and validate a case | The loader produces typed records for the graph, stations, vans and closure events. The simulator owns mutable stock and truck state. [Data contracts](../scooter_rebalance/models.py) · [Loader and exporter](../scooter_rebalance/benchmark_io.py). |
| Allocate transfers | The greedy planner evaluates an available surplus station, a deficit station and a van together. The quantity is the minimum of the surplus, the shortfall and the van capacity. It includes both the empty approach and the loaded trip, skips unreachable or late candidates, then updates predicted stock balance, van location and availability. `distance` ranks by additional kilometers per scooter, then predicted finish time. `earliest` reverses those criteria. IDs break remaining ties. [Greedy planner](../scooter_rebalance/greedy.py). |
| Find paths between stops | A* minimizes travel time for the case period and breaks time ties by shorter road distance. Its heuristic is direct geometric distance multiplied by a conservative minimum ratio of edge travel time to geometric length. A zero heuristic covers graphs without usable coordinates. The path cache includes the known set of closed edges. [Routing](../scooter_rebalance/routing.py). |
| Execute and reroute | An event queue advances all vans on one simulated clock. Closures at a given time apply before new edge entries. An in-flight van finishes its current edge. If a closure affects its remaining path, A* replans from the next reached node. If no feasible continuation remains, the van stalls with its cargo and the result records a shortfall or execution error. [Simulation](../scooter_rebalance/simulation.py) · [Inventory rules](../scooter_rebalance/inventory.py). |
| Inspect and export | The Tkinter and terminal views read snapshots from the same simulator. Completed runs export a route sheet per used van with pickup and drop quantities and the exact driven edge IDs for every stop. An empty edge list represents a stop at the current node. The external v2 evaluator can replay the resulting JSON. [Demo](../scooter_rebalance/demo.py) · [Usage and evaluator replay](../README.md). |

The planner decides **who moves how many scooters and in what order**. The router decides **which roads carry that leg**. The simulator records **what was driven** after events. A complete result meets all station targets, empties the vans, finishes their stops and respects the scenario deadline without errors. Fleet distance sums the kilometers of every actual traversal. Makespan is the maximum completion time across vans.

## Evidence and benchmark results

| Evidence | Reported outcome | Scope |
| --- | --- | --- |
| Local automated tests | 37 passed | Re-run on the participant 5 branch after updating evaluator error handling. Includes the English playback controls and benchmark runner. |
| Closure demonstration | Complete, 4.9 km total, 8 minutes makespan, zero unmet demand | The automatic `earliest` run and the official evaluator’s explicit-route replay agree on the control fixture. |
| Five-case smoke run | 5 of 5 selected plans verified | Includes the closure fixture, one case per difficulty and the earliest fallback on `hard_morning_s101`. |
| Course benchmark v2, `distance` | 999 of 1,000 cases exported complete and verified by the evaluator | `hard_morning_s101` was incomplete with this rule. |
| Course benchmark v2, `earliest` | 1,000 of 1,000 cases exported complete and verified by the evaluator | Zero evaluator errors. |
| Selected plan | 1,000 of 1,000 cases verified | The runner chooses the shortest verified fleet distance and uses makespan to break ties. It selected `distance` 801 times and `earliest` 199 times. |

The closure fixture starts two vans with pickups of six scooters each. Both directions of the `X–D` road close at minute 1. Van `v0` finishes `A–X`, replans at minute 2 and continues via `X–C–D`. Van `v1` reaches `D` at minute 3 and `v0` at minute 8.

The participant 5 branch reproduced the archived benchmark results from prototype revision `772df14`. On the 999 cases completed by both rules, `distance` averaged 66.51 km and a 63.29 min makespan, while `earliest` averaged 78.78 km and 55.51 min. The selected plans averaged 65.95 km and 60.89 min over all 1,000 cases. [Benchmark report and reproduction commands](participant-5-report.md) · [Per-case CSV](presentations/assets/data/benchmark-v2.csv).

Run from the repository root:

~~~bash
python -B -m unittest discover -s tests -v
python -B -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --reference-plan --text
python -B -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --strategy earliest
~~~

Omit `--text` for the graphical fixed-plan demo if Tkinter is available. The final English dashboard provides Play, Previous step, Next step and Reset, plus Activity, Vans and Stations tabs. Its numbered display labels map to the original IDs in the benchmark export. For fresh PNGs, install Pillow and give the capture script an explicit destination. [Image capture script](../scripts/capture_demo_frames.py).

## Team responsibilities

| ID | Member | Responsibilities and evidence |
| --- | --- | --- |
| 1 | Iaroslav Berezovskii | Shared models, benchmark intake and validation, inventory rules, explicit-route export, the closure fixture, related tests and documented evaluator verification. [Contribution report](participant-1-report.md). |
| 2 | Sergey | A* routing, period-dependent weights, open-path caching, blocked-leg replacement and routing tests. [Implementation](../scooter_rebalance/routing.py) · [Tests](../tests/test_routing.py). |
| 3 | Ivan | Greedy trip assignment and discrete-event execution, including shared stock, deadlines and actual route traces. [Planner](../scooter_rebalance/greedy.py) · [Simulator](../scooter_rebalance/simulation.py) · [Tests](../tests/test_participant3.py). |
| 4 | Egor | Snapshot-driven map and terminal views, route and reroute display, English frame capture and display tests. [Demo](../scooter_rebalance/demo.py) · [Capture](../scripts/capture_demo_frames.py) · [Tests](../tests/test_demo.py). |
| 5 | Ruslan | Benchmark runner error handling, full and short evaluator replays, verification of the control case, benchmark aggregates and defense materials. [Participant 5 report](participant-5-report.md) · [Visual guide](presentations/VISUAL_STYLE_GUIDE.md). |

The team number mapping comes from the supplied roster. Confirm actual delivered contributions with each member before submitting the responsibilities slide. The lecture requires disclosure of inactive members and of extra functionality borrowed from other teams when applicable. [Lecture p. 17](presentations/Week%2014%20Lecture%20Slides.pdf#page=17).

## Strengths, limitations and future work

- **Strengths.** The pipeline separates allocation, routing and execution. It is deterministic for the same inputs, records actual driven roads and exposes state changes for live demonstration or independent replay.
- **Limitations.** Greedy allocation is heuristic and gives no guarantee of globally minimum fleet distance. A* optimizes time per leg before distance. The planner estimates on the open graph, then simulation reveals closures. A failed detour stalls the van. Charging, stochastic demand and real traffic ingestion lie outside this prototype.
- **Future work.** Improve recovery by reassigning work when a van stalls. Compare Greedy against local search or Tabu Search on identical cases and stress-test revised demand targets and further closures. Label these as proposed extensions until they have implementation and results.

## Hackathon requirements

The Week 14 lecture asks for a responsibilities slide, an explanation of the algorithms, pros and cons, future work, benchmark results, a source-code link and disclosure of any extra functionality used from another team. It also requires a working prototype demonstration using the benchmark. Expected outputs are a van allocation plan, each van’s route sheet with paths and travel times, fleet distance and makespan, with road-closure handling visible. [Lecture pp. 17–19, 23–24](presentations/Week%2014%20Lecture%20Slides.pdf#page=17).

The lecture specifies **TeamName.PDF** in Moodle by **3 December 2026, 08:50**, submitted by one team member. The defense starts at **11:00** with up to **10 minutes** for the presentation and **5 minutes** for questions. The team roster PDF is due in the Telegram chat on **2 December 2026 at 19:00** and lists five members and their IU email addresses. Check the assigned room and order in the instructors’ notice. In-person attendance is required unless an absence is formally excused. The lecture describes a bonus for relevant extra functionality or creating the shared benchmark. Treat bonus eligibility as unconfirmed until the judges accept the evidence. The lecture’s baseline weights are 3 percentage points for benchmark demonstration, 2 for methodology, 2 for individual impact and 1 each for presentation quality, pros and cons, and future work. [Lecture pp. 15–19](presentations/Week%2014%20Lecture%20Slides.pdf#page=15).

**Approved submission link.** Use [FitnessGuysSolution/fitness_guys_solution on GitHub](https://github.com/FitnessGuysSolution/fitness_guys_solution). Ruslan confirmed that the instructor approved GitHub for this team. Follow the instructor’s visibility instructions and check judge access to the linked repository before the defense. The lecture also expects methods from the course to form the core approach. [Lecture pp. 17 and 20](presentations/Week%2014%20Lecture%20Slides.pdf#page=17) · [Team implementation plan](../IMPLEMENTATION_PLAN.md).

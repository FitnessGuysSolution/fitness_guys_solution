# Hackathon evidence and demo runbook

The route figures here are inputs for the deck. Keep evidence scope visible. Use the [storyboard](../planning/STORYBOARD.md) for the slide copy and the [English script](../planning/SPEAKER_NOTES.md) for the spoken demonstration.

## Evidence register

| Claim | Verified source | How to phrase it |
| --- | --- | --- |
| Benchmark conditions and outputs | [Lecture pp. 21–25](../Week%2014%20Lecture%20Slides.pdf#page=21) and [input validation](../../../scooter_rebalance/benchmark_io.py) | Directed weekday graph, per-period travel time, capacity limits and timed road closures. |
| The team implements Greedy and A* | [Planner](../../../scooter_rebalance/greedy.py), [router](../../../scooter_rebalance/routing.py) and [simulator](../../../scooter_rebalance/simulation.py) | Greedy allocates trips. A* prioritizes time per leg. The simulator responds to closures and logs actual driven edges. |
| Control fixture metrics and route | [Input](../../../tests/fixtures/edge_closure_detour.json), [local detailed run](../assets/data/closure-demo.json) and [evaluator-format route export](../assets/data/closure-demo-solution.json) | “One morning fixture, 4.9 km, 8 minutes, zero unmet demand.” The locally reproduced automatic `earliest` plan matches the fixed reference plan. |
| Course Benchmark v2 results | [Reproduction report](../../participant-5-report.md), [benchmark summary](../assets/data/benchmark-completion.json), [per-case CSV](../assets/data/benchmark-v2.csv) | “The official evaluator verified 999 of 1,000 `distance` plans, 1,000 `earliest` plans and 1,000 selected plans.” |
| Responsibility and attribution | [Project overview](../../PROJECT_OVERVIEW.md#team-responsibilities), [role assignments](../../../IMPLEMENTATION_PLAN.md) | Credit Ruslan with benchmark verification, runner error handling, analysis and defense materials. Credit the course benchmark and evaluator on the source slide. |

## Verified benchmark results

The archived CSV contains 3,000 rows from prototype revision `772df14`. The participant 5 branch reproduced all results in manifest order after updating the runner’s evaluator error handling. Both full runs used the official course Benchmark v2 archive and reported zero evaluator errors. The updated runner also passed the five-case smoke run with a verified selected plan for every case. All 37 repository tests passed. [Runner](../../../scooter_rebalance/run_benchmarks.py) · [Reproduction commands](../../participant-5-report.md#reproduce) · [Archived CSV](../assets/data/benchmark-v2.csv) · [Benchmark summary and archive fingerprint](../assets/data/benchmark-completion.json).

| Scope | What to show |
| --- | --- |
| All 1,000 cases | `distance` completed 999, `earliest` completed 1,000 and `selected` completed 1,000. The rule priority is lower distance, then lower makespan. |
| Selected plans | Mean fleet distance **65.95 km**, mean makespan **60.89 min**. The runner selected 801 `distance` and 199 `earliest` plans. |
| 999 matched cases | Compare candidate rules only where both completed. `distance` averaged **66.51 km and 63.29 min**, and `earliest` averaged **78.78 km and 55.51 min**. |
| Only incomplete candidate | `distance` left `hard_morning_s101` incomplete. The `earliest` candidate completed it. |
| Results by difficulty | Use the [selected plans table](../../participant-5-report.md#selected-plans-by-difficulty) for verified completion, distance and makespan. The [matched cases table](../../participant-5-report.md#comparison-on-the-same-cases) gives the corresponding comparison for both Greedy rules. The overall results include nine edge cases. |

The course control case is also in the full run. Its **4.9 km and 8 min** describe that example. The official evaluator reports zero reroutes when it replays the corrected roads from the exported JSON. The simulator’s Activity timeline records one reroute during the live run.

## Live demo

Run from the repository root:

~~~bash
python -B -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --strategy earliest
~~~

The English Tk dashboard opens if Tkinter is available. Use **Next step** for each event, **Previous step** to revisit an event, and **Reset** to return to the initial frame. **Activity** records the closure and detour, **Vans** shows assignments and loads, and **Stations** shows current and target stock. Use **Play** only when you want the timeline to advance automatically. The English terminal replay uses the same events:

~~~bash
python -B -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --strategy earliest --text
~~~

The GUI is driven by the same simulator as the terminal output. The dashboard calls A/B/D Station 01/02/03, C Junction 01 and X Junction 02. It calls v0 Van 1 and v1 Van 2. The dataset and route sheet retain the original IDs. Keep the GUI on the initial snapshot and assign Egor control of the window. If the GUI is unavailable or time is short, show the four English captures from the verified automatic run and keep the terminal command ready.

| Checkpoint | What to show |
| --- | --- |
| Initial snapshot | A and B each have 6 scooters above target, D is 138/150 and vans are empty. |
| First step, still minute 0 | Both vans pick up 6. v0 enters A → X, and v1 travels B → D. |
| Minute 1 | X_D and D_X close. v0 is on A → X and still carries 6. |
| Minute 2 | v0 reaches X. The log records the detour `X_C → C_D` and v0 enters X → C. |
| Minutes 3, 5 and 8 | v1 arrives at D at minute 3, v0 reaches C at minute 5 and D at minute 8. The final stock at D is 150. |
| Final metrics | `complete=True`, 4.9 km fleet distance, 8 minutes makespan and 0 unmet scooters. |

| Capture | Use |
| --- | --- |
| [Initial](../assets/images/closure-demo/01_initial_min0.png) | Stock imbalance and starting positions. |
| [Closure](../assets/images/closure-demo/02_closure_min1.png) | Closed segment while a loaded van is on the preceding edge. |
| [Reroute](../assets/images/closure-demo/03_reroute_min2.png) | New route log. Use this as the main static screenshot in the presentation. |
| [Final](../assets/images/closure-demo/04_final_min8.png) | Complete run, final stock, fleet distance and makespan. |

To regenerate the English captures from the checked source code:

~~~bash
python -B scripts/capture_demo_frames.py --case tests/fixtures/edge_closure_detour.json --strategy earliest --out-dir docs/presentations/assets/images/closure-demo
~~~

The capture helper requires Pillow. The [exported solution JSON](../assets/data/closure-demo-solution.json) matches the final automatic run. The same route was replayed successfully by the official evaluator. See the [repository’s evaluator instructions](../../../README.md).

## Attribution and submission

The course benchmark and its official evaluator are the recorded outside materials. The inspected evidence identifies no additional peer-team feature. If the team confirms that it used one, add its name, function and location on S09 before export. The deck’s platform selection is GitHub, which the instructor approved per Ruslan’s update. For submission, verify that the judge can follow the approved [GitHub source link](https://github.com/FitnessGuysSolution/fitness_guys_solution) under the instructor’s agreed access conditions. The approval concerns the hosting platform. Follow the instructor’s visibility instructions for access.

Submit `FitnessGuysSolution.PDF` through Moodle as specified in the [brief](../BRIEF.md). Note the difference between the Moodle PDF deadline and the defense start in [lecture p. 15](../Week%2014%20Lecture%20Slides.pdf#page=15).

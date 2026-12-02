# Outline · Scooters Where They’re Needed

The judges should be able to explain who moves the scooters, how the system chooses a path and what changes when that path becomes blocked. Start with the operator’s constraints, explain the two algorithmic decisions, then prove the handoff with a real simulation.

| ID | On-slide title | Speaker | Budget | Takeaway and visual | Evidence |
| --- | --- | --- | ---: | --- | --- |
| S01 | Scooters Where They’re Needed | Ruslan | 0:20 | Title and one quiet, original route diagram derived from the demo graph. | [Brief](../BRIEF.md), [fixture](../../../tests/fixtures/edge_closure_detour.json). |
| S02 | Demand moves faster than the fleet | Iaroslav | 0:45 | Contrast a station with too many scooters and one with too few. Show the weekday graph, target stock, van capacity and deadline. | [Lecture pp. 21–24](../Week%2014%20Lecture%20Slides.pdf#page=21), [loader](../../../scooter_rebalance/benchmark_io.py). |
| S03 | Who built each part | Ruslan | 0:40 | Dedicated five-row contributor table. Pair a name with a delivered part or documented defense work. | [Team mapping and sources](../../PROJECT_OVERVIEW.md#team-responsibilities), [Implementation plan](../../../IMPLEMENTATION_PLAN.md). |
| S04 | Greedy assigns feasible transfers | Ivan | 1:00 | Show candidate selection and the two greedy rankings. Use the actual fixture counts to illustrate a six-scooter batch. | [Planner](../../../scooter_rebalance/greedy.py), [fixture](../../../tests/fixtures/edge_closure_detour.json). |
| S05 | A* reroutes from the next junction | Sergey | 1:05 | Overlay the fastest open path with the closed segment and the actual detour. Distinguish the cost in minutes from measured fleet kilometers. | [Router](../../../scooter_rebalance/routing.py), [simulator](../../../scooter_rebalance/simulation.py), [control trace](../assets/data/closure-demo.json). |
| S06 | A closed road changes the route | Egor | 3:00 | Show the live `earliest` run with the English captures as fallback. Leave a static route sheet and outcome on the PDF slide. | [Demo runbook](../materials/HACKATHON_EVIDENCE.md#live-demo), [local trace](../assets/data/closure-demo.json). |
| S07 | Verified plans for all 1,000 cases | Ruslan | 1:00 | Show completion for both rules and the selected plan. Use an editable table for selected-plan means by difficulty and explain the matched-case comparison. | [Verified evaluator run](../materials/HACKATHON_EVIDENCE.md#verified-benchmark-results), [chart data](../assets/data/benchmark-completion.json). |
| S08 | What works and where it breaks | Ivan | 0:45 | Dedicated pros-and-cons comparison. Determinism and traceability on one side. Greedy trade-offs and failed detours on the other. | [Planner](../../../scooter_rebalance/greedy.py), [simulation tests](../../../tests/test_participant3.py). |
| S09 | From rerouting to recovery | Ruslan | 0:40 | Dedicated future work. Add the approved GitHub link and credit the benchmark and evaluator. Close with the project's tested capability. | [Overview](../../PROJECT_OVERVIEW.md#strengths-limitations-and-future-work), [source code](https://github.com/FitnessGuysSolution/fitness_guys_solution). |

**Presentation 9:15** · **Buffer 0:45** · **Q&A 5:00**

## Flow and handoffs

Ruslan opens with the closure problem. Iaroslav explains what the benchmark gives the team. Ruslan names the contributors, then Ivan explains the allocation and Sergey explains the route. Egor demonstrates the closure in the running prototype. Ruslan shows the separate corpus-level evidence, Ivan explains trade-offs and Ruslan closes on the most valuable next improvement.

## Rubric coverage

| Required element | Where it appears |
| --- | --- |
| Responsibilities and individual contribution | S03 and the speaker assignments |
| Methodology and algorithms | S04–S05 |
| Working prototype and the benchmark demo | S06 |
| Allocation, route sheet, distance and makespan | S04–S06 |
| Benchmark results | S07 |
| Pros and cons | S08 |
| Future work and GitHub source link | S09 |
| Extra functionality used from other teams, if applicable | S09 credit line and [evidence register](../materials/HACKATHON_EVIDENCE.md#attribution-and-submission) |

[Storyboard and slide copy](STORYBOARD.md) · [English speech and Q&A](SPEAKER_NOTES.md)

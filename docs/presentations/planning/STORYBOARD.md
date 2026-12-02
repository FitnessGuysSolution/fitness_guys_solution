# Storyboard and final slide copy

**Scooters Where They’re Needed · FitnessGuysSolution**\
Use the timing and speaker assignments in the [outline](OUTLINE.md). The copy below is ready to place on English slides. Use native text, shapes and tables. The demo capture is the principal raster exhibit. Use the [reference decisions](REFERENCE_ANALYSIS.md) for visual treatment.

## S01 · Scooters Where They’re Needed

**Speaker and budget.** Ruslan, 0:20.\
**Layout.** Title Slide, approximately 55/45. Left title, subtitle and a quiet team line. Right original line diagram with nodes and one cool cyan route. Reprise the exact graph on S05.\
**On-slide copy**

> Scooters Where They’re Needed\
> Greedy rebalancing and A* rerouting on a dynamic road graph\
> FitnessGuysSolution · Introduction to AI Hackathon

**Build and check.** Keep the schematic unlabelled or limited to the endpoint labels so it reads as a cover image. Keep glow local, away from letters. [Fixture geometry and connectivity](../../../tests/fixtures/edge_closure_detour.json).

## S02 · Demand moves faster than the fleet

**Speaker and budget.** Iaroslav, 0:45.\
**Layout.** Problem Statement. On the left, an operator card with one objective and concise constraints. On the right, two station labels joined by a van arrow.\
**On-slide copy**

> Meet station stock targets before the next demand window\
> 150–200 scooters · 2–5 empty vans · 10 scooters per van\
> Directed roads · travel times vary by weekday period

| Simplified example | Start | Target |
| --- | ---: | ---: |
| Station A · surplus | 6 | 0 |
| Station D · shortfall | 138 | 150 |

**Build and check.** Add a subdued note “Two stations shown from the demo fixture.” Give the table numeric alignment and equal columns. Avoid depicting the arrow as the full route. The fixture also includes station B. [Lecture brief](../Week%2014%20Lecture%20Slides.pdf#page=21) · [Fixture](../../../tests/fixtures/edge_closure_detour.json).

## S03 · Who built each part

**Speaker and budget.** Ruslan, 0:40.\
**Layout.** Flat native table, with one narrow name column and a wide work column. Left-align names and short contribution phrases. Separate rows with faint rules.\
**On-slide copy**

| Member | Contribution |
| --- | --- |
| Iaroslav | Data contracts, benchmark I/O, inventory rules and evaluator replay |
| Sergey | A* router, traffic weights and closure-aware detours |
| Ivan | Greedy allocation and the event-driven simulator |
| Egor | Step-by-step visualization, route log and demo captures |
| Ruslan | Final benchmark replay, results analysis and defense materials |

**Build and check.** Use the requested first names, no avatars or workload percentages. Show work that the source record supports. Credit Iaroslav for the original evaluator verification and Ruslan for rerunning and reporting the benchmark on the final revision. [Contribution evidence](../../PROJECT_OVERVIEW.md#team-responsibilities).

## S04 · Greedy assigns feasible transfers

**Speaker and budget.** Ivan, 1:00.\
**Layout.** Algorithm Explanation. A thin three-node diagram across the upper body. In the lower half, two aligned scoring rules and an illustrative candidate quantity.\
**On-slide copy**

> Check approach and loaded legs before the deadline\
> Pickup quantity = min(surplus, shortfall, van capacity)\
> Demo candidate, A → D: min(6, 12, 10) = 6 scooters

| Greedy rule | Primary ranking | Tiebreak |
| --- | --- | --- |
| `distance` | Additional km per delivered scooter | Earlier finish |
| `earliest` | Earlier predicted finish | Fewer km per delivered scooter |

**Editable diagram.** Vacant van position → surplus station → deficit station. Finally place the fixture’s resulting assignments in one line, “v0 · A → D · 6 scooters | v1 · B → D · 6 scooters.” Use “candidate” for the example to avoid implying that A → D is selected first. [Planner](../../../scooter_rebalance/greedy.py) · [Executed routes](../assets/data/closure-demo.json).

## S05 · A* reroutes from the next junction

**Speaker and budget.** Sergey, 1:05.\
**Layout.** System Architecture adapted for a path diagram. Put A and B to the left, X in the middle, C on the lower detour and D to the right. Show the open-route state and replan with labelled arrows or two small matched maps. Keep B → D in the background to preserve the fleet context.\
**On-slide copy**

> A* uses the case period’s travel time. Equal-time paths are ranked by distance.\
> Open path · A → X → D · 4 min from A\
> Closure at minute 1 · X ↔ D\
> Reroute at minute 2 · X → C → D · 6 min from X

**Build and check.** Draw the blocked segment with a red dashed edge and cross, plus a written label. Draw the detour as a solid cyan path with arrowheads. The 6 min is the replacement leg from X. The full v0 trip takes 8 elapsed minutes. The graph uses fixture topology and a schematic layout. [Routing](../../../scooter_rebalance/routing.py) · [Control trace](../assets/data/closure-demo.json).

## S06 · A closed road changes the route

**Speaker and budget.** Egor, 3:00 including the live run.\
**Layout.** Text + Image with the map from the minute-2 frame large on the left and a native route table on the right. Place the key results underneath the table. Leave the PDF slide readable on its own when the live app is closed.\
**On-slide copy**

> Morning control case · earliest strategy

| Van | Allocation | Driven delivery route | Finish |
| --- | --- | --- | ---: |
| v0 | Pick up 6 at A, drop 6 at D | A → X → C → D | 8 min |
| v1 | Pick up 6 at B, drop 6 at D | B → D | 3 min |

> Complete · 4.9 km fleet distance · 8 min makespan · 0 unmet scooters

Road travel in minutes is 2 + 3 + 3 for v0 and 3 for v1. Both vans pick up at minute 0.

**Build and check.** Use two editable crops from the same [minute-2 frame](../assets/images/closure-demo/03_reroute_min2.png), one for the map and one for Activity. Keep the red dashed closure, the detour and the Activity entry visible. Add a readable caption mapping Station 01/02/03 to A/B/D and Van 1/2 to v0/v1. Put pickup and delivery actions directly below the native route sheet. The [runbook](../materials/HACKATHON_EVIDENCE.md#live-demo) has the step order and all four original frames. [Local trace](../assets/data/closure-demo.json) · [Explicit route export](../assets/data/closure-demo-solution.json).

## S07 · Verified plans for all 1,000 cases

**Speaker and budget.** Ruslan, 1:00.\
**Layout.** Experimental Results. Put three completion counts in a row with the selected plan emphasized. Put the native table of selected-plan means on the left and a compact matched-case comparison on the right.

**On-slide copy**

> Course Benchmark v2 · official evaluator · final revision `772df14`\
> `distance` 999/1,000 · `earliest` 1,000/1,000 · selected 1,000/1,000

| Difficulty | Verified selected plans | Mean fleet km | Mean makespan, min |
| --- | ---: | ---: | ---: |
| Easy | 331/331 | 14.95 | 22.47 |
| Medium | 330/330 | 51.32 | 57.63 |
| Hard | 330/330 | 133.45 | 104.21 |
| Edge | 9/9 | 2.96 | 5.33 |
| All cases | 1,000/1,000 | 65.95 | 60.89 |

> `earliest` recovered the one incomplete `distance` case, `hard_morning_s101`.

| Rule on 999 matched cases | Mean fleet km | Mean makespan, min |
| --- | ---: | ---: |
| `distance` | 66.51 | 63.29 |
| `earliest` | 78.78 | 55.51 |

The runner selected 801 `distance` plans and 199 `earliest` plans.

**Build and check.** Label all table values as means for selected plans. Keep the 999-case matched strategy comparison distinct from the selected-plans table and the one-case demo. [Evidence and method](../materials/HACKATHON_EVIDENCE.md#verified-benchmark-results) · [Editable data](../assets/data/benchmark-completion.json).

## S08 · What works and where it breaks

**Speaker and budget.** Ivan, 0:45.\
**Layout.** Two-column Comparison. Use open columns with one thin rule and consistent body sizes. Limit state color to understated column tags.\
**On-slide copy**

| Pros | Cons |
| --- | --- |
| Deterministic plans for the same inputs | Greedy allocation gives no fleet-wide optimality guarantee |
| Reroutes respond to known closures | A van stalls when it cannot find a feasible continuation |
| Explicit edge traces support evaluator replay | The model uses simplified operations and input-defined events |

**Build and check.** Avoid badges implying production maturity or real-time traffic integration. [Planner](../../../scooter_rebalance/greedy.py) · [Execution](../../../scooter_rebalance/simulation.py).

## S09 · From rerouting to recovery

**Speaker and budget.** Ruslan, 0:40.\
**Layout.** Conclusion with three concise next steps on the left and a small source-code block on the right. Plain native text is sufficient for the link. A QR code is optional only if it preserves readability and resolves to the exact same URL.\
**On-slide copy**

> Next steps\
> Reassign unfinished deliveries when a van stalls\
> Compare Greedy with local search on matched cases\
> Stress-test revised demand targets and further closures\
> Source code · FitnessGuysSolution/fitness_guys_solution\
> Benchmark credit · Course Benchmark v2 and its official evaluator

**Build and check.** Apply the active link [GitHub source](https://github.com/FitnessGuysSolution/fitness_guys_solution) to the displayed source text. Use the [attribution note](../materials/HACKATHON_EVIDENCE.md#attribution-and-submission) to add any specifically confirmed peer-team feature. Label all three items as future work. [Context and scope](../../PROJECT_OVERVIEW.md#strengths-limitations-and-future-work).

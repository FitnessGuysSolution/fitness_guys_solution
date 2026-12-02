# Speaker notes · Scooters Where They’re Needed

Target 9:15 of presentation including demonstration. Keep the planned 0:45 buffer for screen switching and handoffs. Open the app and the English fallback captures before the defense. Speak in English. Pronounce A* “A-star” and define makespan as the time when the last van finishes.

## S01 · Ruslan · 0:20

“Imagine that two vans are moving scooters to the same station when the next road closes. Our prototype decides what to move, finds a path, and adapts when that path changes. We’ll show how it does that and how we checked the result.”

**Handoff.** “Iaroslav, what does the operator need to balance?”

## S02 · Iaroslav · 0:45

“Scooters follow demand during the day, so the operator can finish a period with too many at some stations and too few at others. The benchmark supplies current and target stock, a deadline, and a directed road graph. Travel times depend on the weekday period. We start with two to five empty vans and a capacity of ten scooters each. In this example, A has six scooters above target and D needs twelve. The planner has to choose where those scooters come from and which vans make the trips.”

**Handoff.** “Those constraints shape how we split the system. Ruslan will introduce the team.”

## S03 · Ruslan · 0:40

“Iaroslav implemented the input and export contracts and verified the benchmark replay. Sergey built the A-star router and its closure handling. Ivan wrote the greedy allocator and the event-driven simulator. Egor built the visualization and the demonstration views. I verified the final benchmark run, summarized the results, and prepared the defense materials. Ivan will now explain what gets assigned before a van takes the road.”

## S04 · Ivan · 1:00

“A candidate is a surplus station, a deficit station, and a van. First we estimate the empty approach and the loaded leg. A candidate is eligible only if those legs exist and the predicted trip finishes before the deadline. The payload is the smallest of the surplus, the shortfall, and the van’s capacity. For A to D, the minimum of six, twelve, and ten is six scooters. The distance strategy ranks candidates by additional kilometers per scooter first. The earliest strategy ranks them by predicted finish time first. After choosing a trip, we update the projected stock and van availability, then repeat. On this case, the chosen plan gives each van six scooters to deliver.”

**Handoff.** “Sergey will explain how we turn the stops into a path through the road graph.”

## S05 · Sergey · 1:05

“A-star works on directed edges. We use travel time for the selected period, with distance as a tiebreak when two paths take the same time. When the graph has usable coordinates, a conservative straight-line estimate guides the search. Otherwise the estimate is zero. In the open morning graph, A to X to D takes four minutes. If X to D becomes blocked while the van is on A to X, it finishes that edge first. When it reaches X, the router finds an open path from X through C to D. The replacement route takes six minutes from X. That combination gives the eight-minute trip we will see in the demo.”

**Handoff.** “Egor, show what the simulation records at the moment the road closes.”

## S06 · Egor · 3:00 including interaction

Use the [live runbook](../materials/HACKATHON_EVIDENCE.md#live-demo). On the English dashboard, A/B/D appear as Station 01/02/03, X as Junction 02 and C as Junction 01. v0/v1 appear as Van 1/2. Use Next step and point to the Activity panel.

| Time within S06 | Action and speech |
| --- | --- |
| 0:00–0:35 | Open the prepared morning fixture. “A and B each have six to move. D starts at 138 and needs 150. The vans are empty at the initial snapshot.” Advance once to show both loaded vans. |
| 0:35–1:15 | Advance to minute 1. “Both directions between X and D close. Van v0 is already on A to X, so it can finish that segment. Its load still shows six.” Point to the red closure and the current edge. Use Previous step and Next step if an event needs a second look. |
| 1:15–1:55 | Advance to minute 2. “The van reaches X. The route log records the replacement through C. It is already entering X to C at this snapshot. The planned delivery and its cargo stay the same.” |
| 1:55–2:35 | Advance to minutes 3, 5 and 8. “At minute three, v1 raises D’s stock to 144. At minute eight, v0 delivers the remaining six and both vans are empty.” |
| 2:35–3:00 | Return to the PDF slide. “The two driven routes sum to 4.9 kilometers. The last van finishes at eight minutes, so the makespan is eight. The final shortfall is zero.” |

**Handoff.** “That is one reproducible case. Ruslan will show the separate benchmark results.”

## S07 · Ruslan · 1:00

“We reran all one thousand cases against the official evaluator on the final revision. Distance completed 999 cases, and earliest completed all one thousand, including hard morning s101. The selected plan was verified for every case. We chose shorter fleet distance first, then makespan. The table shows mean kilometers and minutes for those selected plans. In the 999 cases both rules completed, distance averaged about 67 kilometers and earliest about 79. Earliest tended to finish sooner on those same cases. The 4.9 kilometers we showed before come from a single demo.”

**Handoff.** “Ivan, what does the prototype offer, and what can still go wrong?”

## S08 · Ivan · 0:45

“The main strengths are repeatability, closure handling, and an export that lists the roads actually driven. That trace makes the run available for evaluator replay. The limitation is that greedy decisions are local, so the current allocation can miss a globally better plan. The router can replace a blocked path, but if there is no feasible onward leg, the van stalls. The simulation also uses simplified operations with input-defined closures. That gives a measurable test environment without modelling every city operation.”

**Handoff.** “Ruslan will close with the next improvements.”

## S09 · Ruslan · 0:40

“Our next improvement is to reassign deliveries when a van stalls. Then we would compare greedy allocation with local search on matching cases and stress-test it with revised demand targets and further closures. The GitHub link points to the prototype, tests, and usage instructions. The benchmark and official evaluator are credited here. The prototype’s main result is that it can allocate the work, adapt a route to a closure, and show the route it actually drove.”

## Likely questions

| Question | Suggested answer | Evidence |
| --- | --- | --- |
| Does A* minimize the fleet’s total distance? | A* optimizes each leg’s travel time and breaks ties by distance. Greedy uses a local ranking for fleet assignments. We do not claim a globally distance-optimal plan. | [A* implementation](../../../scooter_rebalance/routing.py), [greedy selection](../../../scooter_rebalance/greedy.py). |
| How are closures applied? | The event loop adds closures before new entries at the same time. A vehicle already on a road finishes that edge. The router replans only when the remaining path now intersects a closed edge. | [Simulator](../../../scooter_rebalance/simulation.py), [test cases](../../../tests/test_participant3.py). |
| What makes a case complete? | All station targets are met, stops are finished, vans are empty, and the run stays within the deadline without errors. | [Simulation result](../../../scooter_rebalance/simulation.py). |
| Which rule saved distance and which finished sooner? | On the 999 matched cases, distance averaged 66.51 km and 63.29 min. Earliest averaged 78.78 km and 55.51 min. The slide table reports the selected-plan means over every case instead of a comparison on unequal denominators. | [Matched comparison](../materials/HACKATHON_EVIDENCE.md#verified-benchmark-results). |
| How often was each rule selected? | Distance was selected 801 times and earliest 199 times. The latter includes the unique incomplete distance case. Equal distance and makespan keep the first rule, distance. | [Final benchmarks](../../participant-5-report.md). |
| What if no route remains? | The van stalls and retains its cargo. Other vans can continue. The output exposes remaining tasks and unmet station demand. | [Failed-detour test](../../../tests/test_participant3.py). |
| Is the example an actual allocation run? | The live command uses the project’s earliest greedy rule. On the control fixture its assignments match the deterministic reference plan. | [Verified demonstration data](../assets/data/closure-demo.json). |
| Which external sources did you use? | The project used the course’s Benchmark v2 and official evaluator. Add any other team’s confirmed extra functionality to the attribution if applicable. | [Attribution register](../materials/HACKATHON_EVIDENCE.md#attribution-and-submission). |

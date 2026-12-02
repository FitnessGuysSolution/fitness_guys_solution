# Presentation brief

## Scooters Where They’re Needed

| Field | Decision |
| --- | --- |
| Subtitle | Greedy rebalancing and A* rerouting on a dynamic road graph |
| Topic | Dispatching a limited van fleet to rebalance shared scooters and adapt to road closures during a weekday demand period. |
| Team | FitnessGuysSolution. 1 Iaroslav, 2 Sergey, 3 Ivan, 4 Egor, 5 Ruslan. |
| Objective | Show the judges how the prototype turns station imbalances into feasible van trips, changes a route after a closure, and reports results that can be checked. |
| Takeaway | Greedy assigns the transfers, A* chooses the roads, and the simulator records what the vans actually drive when a road closes. |
| Audience | Introduction to AI hackathon instructors and students. Assume familiarity with search and graphs. Define fleet distance and makespan in plain English. |
| Setting | In-person defense with projected slides, a live prototype and a PDF submitted through Moodle. |
| Timing | Plan for 9:15 including a 3:00 demo, leaving 0:45 within the 10:00 presentation cap. The lecture assigns a separate 5:00 for Q&A. |
| Slide count | Nine core slides. Place technical detail in speaker notes. |
| Language | English for slide copy, captions and spoken delivery. The final Tk dashboard, activity log and fallback captures are in English. |
| Required content | Dedicated responsibility slide, algorithm explanation, live prototype demonstration using benchmark data, benchmark results, pros and cons, future work, the approved source link and attribution of any verified extra functionality from other teams. |
| Source repository | [FitnessGuysSolution/fitness_guys_solution on GitHub](https://github.com/FitnessGuysSolution/fitness_guys_solution). The instructor approved GitHub, as reported by Ruslan. |
| Visual direction | Dark Tech, 16:9. Near-black canvas, cool cyan active paths, muted secondary data, red dashed closures and flat graphite panels when needed. [Visual decisions](planning/REFERENCE_ANALYSIS.md). |
| Formats | Editable `FitnessGuysSolution.pptx`, `FitnessGuysSolution.PDF` for Moodle and English [speaker notes](planning/SPEAKER_NOTES.md). Keep the layout and native charts, route labels and tables editable. |
| Submission | One team member uploads `FitnessGuysSolution.PDF` to Moodle by 08:50 on 3 December 2026. Defense sessions begin at 11:00. [Lecture pp. 15–19](Week%2014%20Lecture%20Slides.pdf#page=15). |
| Design review | Use the agreed visual direction in the storyboard. During production, compare a cover, a technical frame and the benchmark slide before final export. |
| Materials | [Project overview](../PROJECT_OVERVIEW.md), [evidence and demo runbook](materials/HACKATHON_EVIDENCE.md), [visual guide](VISUAL_STYLE_GUIDE.md), [all visual references](references/README.md). |

## Claim and evidence rules

- Use the locally reproduced `earliest` run of `edge_closure_detour` for the demo and route sheet. Its 4.9 km, 8 min and zero unmet demand belong to this one fixture.
- Use the official Benchmark v2 run reproduced on revision `772df14`. `distance` completed 999/1,000, `earliest` completed 1,000/1,000, and the runner verified a selected plan for all 1,000. Use the 999 matched cases for comparisons between both rules and the full 1,000 for selected-plan statistics. [Benchmark evidence](materials/HACKATHON_EVIDENCE.md#verified-benchmark-results).
- Credit Course Benchmark v2 and its official evaluator. The local sources identify no named peer-team feature. Add any team-confirmed contribution to the exact disclosure row before submission.
- Treat the assignment objective of minimizing total distance as a target. The prototype uses a greedy allocation and time-first path search, so make no claim of fleet-wide optimality.

## Acceptance criteria

The defense demonstrates one actual run from the benchmark case to a completed reroute. From the PDF alone, a judge can identify the two algorithms, each person’s work, both types of evidence, the limitations, future work and the GitHub source link. [Outline](planning/OUTLINE.md) · [Storyboard](planning/STORYBOARD.md).

The active brief is for this defense. Start a later project from the [reusable blank brief](planning/templates/BRIEF.md).

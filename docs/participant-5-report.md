# Participant 5 Contribution Report

**Ruslan · FitnessGuysSolution · Benchmark verification and defense**

## Responsibility

My part covers benchmark verification, results analysis and the English defense materials. I reproduced the team’s Benchmark v2 results with the official course evaluator and prepared the benchmark figures, slide copy and speaker notes. I also updated the integrated runner so an evaluator exception becomes a diagnostic CSV row and the runner continues to the next candidate. [Assigned scope](../IMPLEMENTATION_PLAN.md#участник-5-прогоны-и-презентация) · [Runner source](../scooter_rebalance/run_benchmarks.py).

## Verification and results

The runner evaluated both Greedy rules with the same A* router and simulator on all **1,000** cases in the official version 2 manifest. Completed exports contain the exact driven edge IDs. The evaluator and simulator agreed on completeness, final stock, fleet distance and makespan for every accepted export. The runner selects the candidate with the lowest verified fleet distance and uses makespan to break ties.

The archived run comes from prototype revision `772df14`. A fresh run on `codex/participant-5-deliverables` after the runner update reproduced all **3,000** rows in manifest order. Every field except measured runtime matched, and the recomputed aggregates and source archive fingerprint agreed with the saved summary. [Archived per-case CSV](presentations/assets/data/benchmark-v2.csv) · [Benchmark summary and archive fingerprint](presentations/assets/data/benchmark-completion.json).

| Rule | Verified complete | Incomplete | Errors |
| --- | ---: | ---: | ---: |
| `distance` | 999 / 1,000 | 1 | 0 |
| `earliest` | 1,000 / 1,000 | 0 | 0 |
| `selected` | 1,000 / 1,000 | 0 | 0 |

The selected result came from `distance` in 801 cases and `earliest` in 199. The one case where `distance` was incomplete, `hard_morning_s101`, completed with `earliest`.

### Selected plans by difficulty

These means include all verified selected plans in each row. Fleet distance is the sum of driven kilometers. Makespan is the last van’s finish time.

| Difficulty | Verified cases | Mean fleet distance, km | Mean makespan, min |
| --- | ---: | ---: | ---: |
| Easy | 331 / 331 | 14.95 | 22.47 |
| Medium | 330 / 330 | 51.32 | 57.63 |
| Hard | 330 / 330 | 133.45 | 104.21 |
| Edge | 9 / 9 | 2.96 | 5.33 |
| All | 1,000 / 1,000 | 65.95 | 60.89 |

### Comparison on the same cases

Each pair of means includes only cases where both candidates were verified. The completion counts use all cases at that difficulty. The results describe the trade-off between the two Greedy rules on this benchmark.

| Difficulty | `distance` complete | `earliest` complete | Matched cases | `distance` mean km / min | `earliest` mean km / min |
| --- | ---: | ---: | ---: | ---: | ---: |
| Easy | 331 / 331 | 331 / 331 | 331 | 15.77 / 24.65 | 16.52 / 22.98 |
| Medium | 330 / 330 | 330 / 330 | 330 | 52.22 / 60.87 | 59.51 / 53.90 |
| Hard | 329 / 330 | 330 / 330 | 329 | 133.64 / 106.18 | 162.81 / 91.24 |
| Edge | 9 / 9 | 9 / 9 | 9 | 2.96 / 5.33 | 2.96 / 5.33 |
| All | 999 / 1,000 | 1,000 / 1,000 | 999 | 66.51 / 63.29 | 78.78 / 55.51 |

### Short run, control case and test suite

The five-case smoke run verified **4 / 5** for `distance` and **5 / 5** for both `earliest` and `selected`, with zero errors and exit code 0. The full run also exited with code 0. All **37** repository tests passed after the runner update, including a regression test that records an evaluator exception, selects the other verified candidate and returns a nonzero exit code while preserving the CSV. [Runner tests](../tests/test_run_benchmarks.py).

The official evaluator independently replayed the explicit `edge_closure_detour` route and verified **4.9 km**, **8 minutes**, all targets met and empty vans. The simulator’s automatic `earliest` run records one reroute at X. The evaluator reports zero reroutes because it receives the corrected path and verifies the roads that the vans drove. [Demo evidence and commands](presentations/materials/HACKATHON_EVIDENCE.md#live-demo).

## Reproduce

Run the following from the repository root in PowerShell. Point `$bench` at the extracted official benchmark and `$archive` at its original ZIP for the fingerprint.

~~~powershell
$bench = "PATH_TO_EXTRACTED_BENCHMARKS_V2"
$archive = "PATH_TO_BENCHMARKS_V2_ZIP"
python -B -m unittest discover -s tests -v
python -B -m scooter_rebalance.run_benchmarks --benchmark-dir $bench --output results/smoke.csv --case-id edge_closure_detour --case-id easy_daytime_s11 --case-id medium_daytime_s11 --case-id hard_daytime_s11 --case-id hard_morning_s101 --solutions-dir results/solutions
python -B "$bench/benchmark.py" evaluate "$bench/cases/edge_closure_detour.json" results/solutions/edge_closure_detour.selected.json
python -B -m scooter_rebalance.run_benchmarks --benchmark-dir $bench --output results/v2.csv
python -B docs/presentations/scripts/summarize_benchmark.py results/v2.csv --commit (git rev-parse HEAD) --archive $archive --output results/v2-summary.json
~~~

## Defense handoff

- The [Moodle PDF](presentations/output/FitnessGuysSolution.PDF) and [editable PowerPoint](presentations/output/FitnessGuysSolution.pptx) contain nine English slides.
- The [storyboard](presentations/planning/STORYBOARD.md) includes the contribution table, the per-difficulty results and the approved source link.
- The [English speaker notes](presentations/planning/SPEAKER_NOTES.md) distinguish the individually reproduced result, the 999-case paired comparison and the 1,000 selected plans.
- The [runbook](presentations/materials/HACKATHON_EVIDENCE.md) includes live controls, numbered dashboard labels and four captures from the final prototype.

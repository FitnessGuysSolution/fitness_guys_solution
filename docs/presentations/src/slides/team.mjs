import { evidenceTable, heading, sourceLine } from '../components/defense.mjs';

const contributions = [
  ['Iaroslav', 'Data contracts, benchmark I/O, inventory rules and evaluator replay'],
  ['Sergey', 'A* router, traffic weights and closure-aware detours'],
  ['Ivan', 'Greedy allocation and the event-driven simulator'],
  ['Egor', 'Step-by-step visualization, route log and demo captures'],
  ['Ruslan', 'Final benchmark replay, results analysis and defense materials'],
];

export default {
  id: 'team',
  notes: {
    cues: [
      'Ruslan, 0:40. Walk through the handoff from Iaroslav’s validated case to the assigned transfers, then the drives. Sergey’s router serves both planning and live rerouting. Ivan’s simulator produces the actual edge traces that Egor displays.',
      'Credit Iaroslav with the original evaluator verification and Ruslan with rerunning and reporting the final integrated benchmark. The exported route connects those two pieces of work.',
      'Handoff to Ivan. How does the planner choose the next van and transfer?',
    ],
    sources: [
      'docs/PROJECT_OVERVIEW.md, Team responsibilities.',
      'IMPLEMENTATION_PLAN.md, participants 1–5.',
      'docs/participant-1-report.md and docs/participant-5-report.md, evaluator verification.',
    ],
  },
  render(slide, { theme }) {
    heading(slide, 'Who built each part', null, theme);
    evidenceTable(slide, ['Member', 'Contribution'], contributions, {
      x: 0.60, y: 1.95, w: 12.13, h: 4.20,
    }, theme, {
      widths: [1.89, 10.24], rowH: 0.70, fontSize: 19, margin: [4, 10, 4, 10],
    });
    sourceLine(slide, 'Sources  Project overview and team implementation plan', theme);
  },
};

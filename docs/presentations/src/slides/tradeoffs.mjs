import { addText } from '../components/elements.mjs';
import { heading, segment, sourceLine } from '../components/defense.mjs';

const pros = [
  'Deterministic plans for the same inputs',
  'Reroutes respond to known closures',
  'Explicit edge traces support evaluator replay',
];
const cons = [
  'Greedy allocation gives no fleet-wide\noptimality guarantee',
  'A van stalls when it cannot find\na feasible continuation',
  'The model uses simplified operations\nand input-defined events',
];

function comparisonColumn(slide, title, items, x, color, theme) {
  const w = 5.75;
  addText(slide, title, { x, y: 1.95, w, h: 0.40 }, theme, 'body', {
    color, fontSize: 21, bold: true, objectName: 'Panel heading',
  });
  segment(slide, x, 2.48, x + w, 2.48, { color: theme.colors.divider, width: 0.9 });
  for (const [index, item] of items.entries()) {
    addText(slide, item, { x, y: 2.75 + index * 1.07, w, h: 0.79 }, theme, 'body', {
      fontSize: 20, valign: 'top',
    });
  }
}

export default {
  id: 'tradeoffs',
  notes: {
    cues: [
      'Ivan, 0:45. Another run with the same inputs makes the same choices. The export lists the roads the vans drove, so an independent evaluator can replay those moves and measure both outcomes.',
      'Each greedy choice uses the current estimates. A different order could shorten the combined route. If the router cannot supply a feasible continuation, the van stops with its load and the shortfall remains visible.',
      'The prototype loads and unloads instantly and receives closure events from the case. Handoff to Ruslan. How could the system recover when a van stops?',
    ],
    sources: [
      'scooter_rebalance/greedy.py, deterministic ranking and local candidate selection.',
      'scooter_rebalance/simulation.py and tests/test_participant3.py, closed paths and stalled vans.',
      'scooter_rebalance/benchmark_io.py, explicit-route export.',
    ],
  },
  render(slide, { theme }) {
    heading(slide, 'What works and where it breaks', null, theme);
    comparisonColumn(slide, 'Pros', pros, 0.60, theme.colors.success, theme);
    comparisonColumn(slide, 'Cons', cons, 6.98, theme.colors.warning, theme);
    sourceLine(slide, 'Sources  Greedy planner, simulator and evaluator replay', theme);
  },
};

import { addText } from '../components/elements.mjs';
import { evidenceTable, heading, label, segment, sourceLine } from '../components/defense.mjs';

export default {
  id: 'greedy',
  notes: {
    cues: [
      'Ivan · 1:00. The planner evaluates one van, one surplus station and one deficit station together. It checks that both paths exist and that the predicted finish meets the deadline. These estimates use the open graph.',
      'A has six extra scooters, D needs twelve, and the van holds ten. Six is the candidate quantity. After choosing a trip, Greedy updates the forecast balance, van location and availability. It repeats until no eligible trip remains.',
      'The earlier-finishing strategy is the one we will run in the live demo. Its two assignments both happen to match the reference plan.',
      'Handoff to Sergey. How does a list of stops become a path through the road graph?',
    ],
    sources: ['scooter_rebalance/greedy.py, plan_greedy.', 'tests/fixtures/edge_closure_detour.json, morning station stocks and van capacity.', 'docs/presentations/assets/data/closure-demo.json, v0 and v1 visits.'],
  },
  render(slide, { theme }) {
    heading(slide, 'Greedy assigns feasible transfers', 'A trip needs a path to pickup, a path to delivery and time to finish by the deadline', theme);

    const steps = ['Empty van', 'Surplus station', 'Deficit station'];
    const stepXs = [0.60, 4.81, 9.03];
    for (const [index, step] of steps.entries()) {
      addText(slide, step, { x: stepXs[index], y: 2.24, w: 3.70, h: 0.49 }, theme, 'body', {
        fontSize: 23, bold: true, align: 'center', fill: { color: theme.colors.surface },
      });
    }
    segment(slide, 4.34, 2.48, 4.76, 2.48, { color: theme.colors.accent, width: 1.45, arrow: true });
    segment(slide, 8.56, 2.48, 8.98, 2.48, { color: theme.colors.accent, width: 1.45, arrow: true });
    label(slide, 'EMPTY APPROACH', 3.56, 1.93, 1.95, theme, { align: 'center' });
    label(slide, 'LOADED LEG', 7.79, 1.93, 1.95, theme, { align: 'center' });

    addText(slide, 'Pickup quantity = min(surplus, shortfall, van capacity)', {
      x: 0.60, y: 3.04, w: 12.13, h: 0.43,
    }, theme, 'body', { fontSize: 23, bold: true });
    addText(slide, 'A to D example     min(6, 12, 10) = 6 scooters', {
      x: 0.60, y: 3.55, w: 12.13, h: 0.34,
    }, theme, 'label', { fontSize: 17, color: theme.colors.accent });

    evidenceTable(slide, ['Greedy rule', 'Primary ranking', 'Tiebreak'], [
      ['distance', 'Additional km per delivered scooter', 'Earlier predicted finish'],
      ['earliest', 'Earlier predicted finish', 'Fewer km per delivered scooter'],
    ], { x: 0.60, y: 4.15, w: 12.13, h: 1.56 }, theme, { widths: [2.13, 5, 5], rowH: 0.52 });

    label(slide, 'ASSIGNMENTS IN THE CONTROL CASE', 0.60, 6.00, 11.45, theme);
    addText(slide, 'v0 carries 6 from A to D', { x: 0.60, y: 6.33, w: 5.35, h: 0.38 }, theme, 'body', { bold: true });
    addText(slide, 'v1 carries 6 from B to D', { x: 6.81, y: 6.33, w: 5.90, h: 0.38 }, theme, 'body', { bold: true });
    sourceLine(slide, 'Sources  Team Greedy planner and Course Benchmark v2 control case', theme);
  },
};

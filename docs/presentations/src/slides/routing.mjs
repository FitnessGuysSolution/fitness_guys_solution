import { addText } from '../components/elements.mjs';
import { heading, label, panel, segment, sourceLine } from '../components/defense.mjs';
import { addRouteGraph } from '../components/route-graph.mjs';

export default {
  id: 'routing',
  notes: {
    cues: [
      'Sergey · 1:05. A* adds the travel time of roads in the weekday period. Equal travel times favor the shorter path. A conservative straight-line estimate guides the search where coordinates exist. This fixture has no coordinates, so its estimate is zero.',
      'At minute 1 the closure blocks future entries. The loaded van can finish A to X. At X, A* searches the open graph and returns a six-minute suffix through C. The two minutes already driven bring its finish time to minute 8.',
      'Handoff to Egor. Show the actual route change in the simulator.',
    ],
    sources: ['scooter_rebalance/routing.py, AStarRouter and resolve_leg.', 'scooter_rebalance/simulation.py, Simulator.step.', 'docs/presentations/assets/data/closure-demo.json, direct path and v0 reroute.'],
  },
  render(slide, { theme }) {
    heading(slide, 'A* reroutes from the next junction', 'A* ranks paths by travel time for the case period, then by distance', theme);
    const stages = [
      ['OPEN MORNING ROUTE', 'A → X → D', '4 min from A', theme.colors.accent],
      ['CLOSURE AT MINUTE 1', 'X ↔ D', 'Both directions close', theme.colors.danger],
      ['REROUTE AT MINUTE 2', 'X → C → D', '6 min from X', theme.colors.accent],
    ];
    for (const [index, [title, path, detail, color]] of stages.entries()) {
      const y = 1.97 + index * 1.53;
      label(slide, title, 0.60, y, 4.17, theme, { color });
      addText(slide, path, { x: 0.60, y: y + 0.34, w: 4.17, h: 0.45 }, theme, 'body', { bold: true, fontSize: 27 });
      addText(slide, detail, { x: 0.60, y: y + 0.90, w: 4.17, h: 0.27 }, theme, 'label');
    }
    panel(slide, { x: 5.03, y: 1.91, w: 7.70, h: 4.75 }, theme);
    label(slide, 'MORNING CONTROL CASE', 5.31, 2.16, 5.4, theme);
    addRouteGraph(slide, { x: 5.41, y: 2.56, w: 6.83, h: 3.31 }, theme);
    segment(slide, 5.40, 6.30, 5.76, 6.30, { color: theme.colors.accent, width: 3 });
    label(slide, 'Van v0’s driven path', 5.88, 6.16, 2.60, theme);
    segment(slide, 8.71, 6.30, 9.07, 6.30, { color: theme.colors.danger, width: 2.0, dashType: 'dash' });
    label(slide, 'Closed road', 9.20, 6.16, 3.10, theme);
    sourceLine(slide, 'Sources  Course Benchmark v2 control case and simulator trace', theme);
  },
};

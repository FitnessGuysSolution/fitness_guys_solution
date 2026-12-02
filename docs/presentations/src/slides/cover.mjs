import { addText } from '../components/elements.mjs';
import { label, segment } from '../components/defense.mjs';
import { addRouteGraph } from '../components/route-graph.mjs';

export default {
  id: 'cover',
  notes: {
    cues: [
      'Ruslan · 0:20. Imagine two vans taking scooters to the same station when the next road closes. We’ll show how the prototype assigns the work, responds on the road and checks what the vans drove.',
      'Handoff to Iaroslav. What does the operator need to balance?',
    ],
    sources: ['Presentation brief and tests/fixtures/edge_closure_detour.json. The cover graphic uses the fixture’s topology.'],
  },
  render(slide, { theme }) {
    const { accent, divider, muted } = theme.colors;
    for (let x = 7.70; x < 12.85; x += 0.48) {
      segment(slide, x, 1.52, x, 6.28, { color: divider, width: 0.55, transparency: 59 });
    }
    for (let y = 1.52; y < 6.31; y += 0.48) {
      segment(slide, 7.70, y, 12.50, y, { color: divider, width: 0.55, transparency: 59 });
    }
    addRouteGraph(slide, { x: 7.48, y: 1.62, w: 5.27, h: 4.70 }, theme, { cover: true });

    label(slide, 'INTRODUCTION TO AI HACKATHON', 0.60, 1.18, 6.6, theme, { color: accent });
    addText(slide, 'Scooters Where\nThey’re Needed', { x: 0.60, y: 1.86, w: 6.88, h: 1.82 }, theme, 'cover', {
      fontSize: 56, breakLine: false, objectName: 'Title',
    });
    addText(slide, 'Greedy rebalancing and A* rerouting\non a dynamic road graph', {
      x: 0.63, y: 4.00, w: 6.58, h: 0.82,
    }, theme, 'subtitle', { fontSize: 22, bold: false, color: muted, objectName: 'Subtitle' });
    segment(slide, 0.64, 5.45, 1.42, 5.45, { color: accent, width: 1.4 });
    addText(slide, 'FitnessGuysSolution', { x: 0.63, y: 5.72, w: 6.4, h: 0.35 }, theme, 'body', { fontSize: 18 });
    addText(slide, '3 December 2026', { x: 0.63, y: 6.13, w: 6.4, h: 0.28 }, theme, 'label', { italic: true });
  },
};

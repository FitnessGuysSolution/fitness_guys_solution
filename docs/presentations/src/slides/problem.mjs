import { addText } from '../components/elements.mjs';
import { evidenceTable, heading, segment, sourceLine } from '../components/defense.mjs';

export default {
  id: 'problem',
  notes: {
    cues: [
      'Iaroslav, 0:45. A scooter operator can end a weekday period with too many scooters at some stations and too few at others. Every case specifies the current stock, the target and a deadline for the transfers.',
      'Explain that the road graph is directed and the travel times depend on the period. At dispatch every van is empty. In the morning example, A can send six scooters, and D needs twelve. Station B provides the other six.',
      'Handoff to Ruslan. These decisions are split across five parts of the prototype.',
    ],
    sources: [
      'Week 14 Lecture Slides, pp. 21–24, scooter-rebalancing brief and expected results.',
      'scooter_rebalance/benchmark_io.py, benchmark v2 input validation.',
      'tests/fixtures/edge_closure_detour.json, stations and truck capacity.',
    ],
  },
  render(slide, { theme }) {
    heading(slide, 'Demand moves faster than the fleet', 'Meet station stock targets before the next demand window', theme);
    const { accent, divider } = theme.colors;
    const limits = [
      ['150–200', 'scooters in the system'],
      ['2–5', 'vans, empty at dispatch'],
      ['10', 'scooters per van'],
    ];

    addText(slide, 'Operating constraints', { x: 0.60, y: 1.95, w: 5.14, h: 0.34 }, theme, 'body', {
      bold: true, objectName: 'Panel heading',
    });
    segment(slide, 0.60, 2.42, 5.74, 2.42, { color: divider, width: 0.9 });
    for (const [index, [value, detail]] of limits.entries()) {
      const y = 2.61 + index * 0.69;
      addText(slide, value, { x: 0.60, y, w: 1.79, h: 0.51 }, theme, 'body', {
        fontSize: 27, bold: true, color: accent,
      });
      addText(slide, detail, { x: 2.46, y, w: 3.27, h: 0.51 }, theme, 'body', { fontSize: 17 });
    }
    addText(slide, 'Directed roads, times vary by weekday period', { x: 0.60, y: 4.95, w: 5.14, h: 0.34 }, theme, 'label', {
      fontSize: 17,
    });
    addText(slide, 'Minimize fleet distance within the deadline', { x: 0.60, y: 5.44, w: 5.14, h: 0.34 }, theme, 'label', {
      fontSize: 17,
    });

    addText(slide, 'Morning demo stock (scooters)', { x: 6.40, y: 1.95, w: 6.33, h: 0.34 }, theme, 'body', {
      bold: true, objectName: 'Panel heading',
    });
    evidenceTable(slide, ['Station', 'Start', 'Target'], [
      ['A (surplus)', '6', '0'],
      ['D (shortfall)', '138', '150'],
    ], { x: 6.40, y: 2.42, w: 6.33, h: 1.59 }, theme, {
      widths: [3.19, 1.57, 1.57], numeric: [1, 2], rowH: 0.53, fontSize: 17,
    });
    addText(slide, '6 scooters', { x: 8.30, y: 4.53, w: 2.53, h: 0.32 }, theme, 'label', {
      fontSize: 17, color: accent, align: 'center',
    });
    segment(slide, 7.37, 5.06, 11.76, 5.06, { color: accent, width: 2.1, arrow: true });
    addText(slide, 'A', { x: 6.59, y: 4.87, w: 0.55, h: 0.38 }, theme, 'body', {
      bold: true, align: 'center',
    });
    addText(slide, 'D', { x: 11.98, y: 4.87, w: 0.55, h: 0.38 }, theme, 'body', {
      bold: true, align: 'center',
    });
    addText(slide, 'Two stations shown from the demo fixture', { x: 6.40, y: 5.64, w: 6.33, h: 0.27 }, theme, 'foot', {
      fontSize: 13,
    });
    sourceLine(slide, 'Sources  Week 14 hackathon brief and Course Benchmark v2 control case', theme);
  },
};

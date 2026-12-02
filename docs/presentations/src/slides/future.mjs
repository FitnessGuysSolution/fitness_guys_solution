import { addText } from '../components/elements.mjs';
import { heading, segment, sourceLine, sourceUrl } from '../components/defense.mjs';

const nextSteps = [
  'Reassign unfinished deliveries when a van stalls',
  'Compare Greedy with local search on matched cases',
  'Stress-test revised demand targets and further closures',
];

export default {
  id: 'future',
  notes: {
    cues: [
      'Ruslan, 0:40. First, recover a stalled van’s unfinished deliveries by reallocating the work to vans that can still reach those stops. Then compare how much the same set of cases costs under Greedy and local search.',
      'Use revised targets and further closures to see which failures remain. The GitHub link gives judges the code, tests and commands needed to reproduce the results.',
      'Close with the tested capability. The prototype allocates the work, adjusts the route when a road closes and records the roads the vans actually drive.',
    ],
    sources: [
      'docs/PROJECT_OVERVIEW.md, Strengths, limitations and future work.',
      'docs/presentations/materials/HACKATHON_EVIDENCE.md, Attribution and submission.',
      'Week 14 Lecture Slides, p. 17, submission and source-code link.',
      sourceUrl,
    ],
  },
  render(slide, { theme }) {
    heading(slide, 'From rerouting to recovery', null, theme);
    const { accent, divider } = theme.colors;
    addText(slide, 'Future work', { x: 0.60, y: 1.95, w: 6.82, h: 0.40 }, theme, 'body', {
      fontSize: 21, bold: true, objectName: 'Panel heading',
    });
    segment(slide, 0.60, 2.48, 7.42, 2.48, { color: divider, width: 0.9 });
    for (const [index, step] of nextSteps.entries()) {
      addText(slide, step, { x: 0.60, y: 2.74 + index * 0.85, w: 6.82, h: 0.53 }, theme, 'body', {
        fontSize: 19,
      });
    }

    addText(slide, 'Source code', { x: 7.96, y: 1.95, w: 4.77, h: 0.40 }, theme, 'body', {
      fontSize: 21, bold: true, objectName: 'Panel heading',
    });
    segment(slide, 7.96, 2.48, 12.73, 2.48, { color: divider, width: 0.9 });
    addText(slide, 'FitnessGuysSolution/fitness_guys_solution', {
      x: 7.96, y: 2.76, w: 4.77, h: 0.46,
    }, theme, 'body', {
      fontSize: 17, color: accent, underline: true,
      hyperlink: { url: sourceUrl, tooltip: 'Open the source repository on GitHub' },
      objectName: 'GitHub source link',
    });
    addText(slide, 'Benchmark credit', { x: 7.96, y: 3.67, w: 4.77, h: 0.33 }, theme, 'label', {
      fontSize: 17, bold: true, objectName: 'Panel heading',
    });
    addText(slide, 'Course Benchmark v2\nand its official evaluator', {
      x: 7.96, y: 4.11, w: 4.77, h: 0.77,
    }, theme, 'body', { fontSize: 19 });
    sourceLine(slide, 'Sources  FitnessGuysSolution project plan and Week 14 hackathon brief', theme);
  },
};

import { readFileSync } from 'node:fs';
import { addText } from '../components/elements.mjs';
import { evidenceTable, heading, label, segment, sourceLine } from '../components/defense.mjs';

const summaryAsset = 'data/benchmark-completion.json';
const count = value => value.toLocaleString('en-US');
const pair = (completed, cases) => `${count(completed)}/${count(cases)}`;
const means = values => [values.mean_distance_km.toFixed(2), values.mean_makespan_minutes.toFixed(2)];

export default {
  id: 'benchmark',
  assets: [summaryAsset],
  notes: {
    cues: [
      'Ruslan · 1:00. The official evaluator replayed the actual road IDs and agreed with our simulator on completeness, kilometres and minutes. The runner picked the verified plan with the shortest fleet distance and used makespan to break ties.',
      'Only hard_morning_s101 needed earliest to complete. Earliest was selected 199 times in total. Compare the two rules in the table on the right. Each row uses the same 999 cases, which shows the trade-off between distance and finish time.',
      'Handoff to Ivan. What can still go wrong when the prototype faces a closure?',
    ],
    sources: [
      'Course Benchmark v2, manifest and official evaluator. Prototype revision 772df1442de756951ee3e1c4da129a997a5e8e70.',
      'docs/presentations/assets/data/benchmark-v2.csv, 3,000 rows of candidate and selected results. benchmark-completion.json, overall and by_difficulty.',
    ],
  },
  render(slide, { theme, asset }) {
    const { overall, by_difficulty: tiers, source_commit: commit } = JSON.parse(readFileSync(asset(summaryAsset), 'utf8'));
    heading(slide, `Verified plans for all ${count(overall.cases)} cases`, 'The official evaluator replayed each complete plan with explicit road IDs', theme);

    ['distance', 'earliest', 'selected'].forEach((method, index) => {
      const x = 0.60 + index * 4.13;
      const color = method === 'selected' ? theme.colors.success : theme.colors.text;
      label(slide, method, x, 1.88, 3.82, theme, { color: method === 'selected' ? color : theme.colors.muted });
      addText(slide, pair(overall.complete[method], overall.cases), { x, y: 2.23, w: 3.85, h: 0.55 }, theme, 'metric', {
        fontSize: 36, color,
      });
    });
    segment(slide, 0.60, 3.01, 12.73, 3.01, { color: theme.colors.divider, width: 0.8 });

    const left = ['easy', 'medium', 'hard', 'edge'].map(key => [key[0].toUpperCase() + key.slice(1), tiers[key]]);
    left.push(['All cases', overall]);
    label(slide, 'SELECTED PLANS BY DIFFICULTY', 0.60, 3.24, 6.75, theme, { objectName: 'Panel heading' });
    evidenceTable(slide, ['Difficulty', 'Verified', 'Mean km', 'Mean min'], left.map(([name, tier]) => [
      name, pair(tier.complete.selected, tier.cases), ...means(tier.selected_means),
    ]), { x: 0.60, y: 3.67, w: 6.88, h: 2.76 }, theme, {
      widths: [1.63, 1.81, 1.73, 1.71], numeric: [1, 2, 3], rowH: 0.46, fontSize: 16, emphasizedRow: 4,
    });

    label(slide, `RULE COMPARISON ON ${count(overall.matched_cases)} MATCHED CASES`, 7.89, 3.24, 4.83, theme, {
      objectName: 'Panel heading',
    });
    evidenceTable(slide, ['Rule', 'Mean km', 'Mean min'], Object.entries(overall.matched_means).map(([rule, values]) => [rule, ...means(values)]), {
      x: 7.89, y: 3.67, w: 4.84, h: 1.38,
    }, theme, { widths: [1.54, 1.65, 1.65], numeric: [1, 2], rowH: 0.46, fontSize: 16 });
    addText(slide, 'Earliest supplied the only complete plan\nfor hard_morning_s101.', { x: 7.89, y: 5.24, w: 4.80, h: 0.64 }, theme, 'label', { fontSize: 15 });
    const { distance, earliest } = overall.selected_from;
    addText(slide, `Selected ${count(distance)} distance plans\nand ${count(earliest)} earliest plans.`, { x: 7.89, y: 6.05, w: 4.80, h: 0.58 }, theme, 'label', { fontSize: 15 });
    sourceLine(slide, `Source  Course Benchmark v2 official evaluator, prototype revision ${commit.slice(0, 7)}. Mean min is mean makespan.`, theme);
  },
};

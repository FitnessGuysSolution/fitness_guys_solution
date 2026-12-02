import { readFileSync } from 'node:fs';
import { imageSize } from 'image-size';
import { addText } from '../components/elements.mjs';
import { evidenceTable, heading, label, panel, segment, sourceLine } from '../components/defense.mjs';

const capture = 'images/closure-demo/03_reroute_min2.png';
const traceAsset = 'data/closure-demo.json';

function croppedPicture(slide, path, picture, crop, position, description) {
  const scale = position.w / crop.w;
  slide.addImage({
    path, x: position.x, y: position.y, w: picture.width * scale, h: picture.height * scale,
    sizing: { type: 'crop', x: crop.x * scale, y: crop.y * scale, w: position.w, h: crop.h * scale },
    objectName: description, altText: description,
  });
}

export default {
  id: 'demo',
  assets: [capture, traceAsset],
  notes: {
    cues: [
      'Egor · 3:00. Open the prepared Tk window. Use Next step to advance. If the window is unavailable, show the four English captures from assets/images/closure-demo/ in order.',
      '0:00–0:35. Stations 01 and 02 start with six extra scooters each. Station 03 needs twelve. Advance once at minute zero and point out both pickups.',
      '0:35–1:15. At minute one, the road between Junction 02 and Station 03 closes in both directions. Van 1 is already on the preceding road and still carries six.',
      '1:15–1:55. At minute two, Van 1 reaches Junction 02. Point to the Activity entry and the detour through Junction 01. Van 1 can keep its current delivery.',
      '1:55–2:35. Advance to minutes 3, 5 and 8. Van 2 raises Station 03’s stock to 144 at minute three. Van 1 delivers the final six and finishes at minute eight.',
      '2:35–3:00. Return to the slide. The roads driven by both vans add up to 4.9 km. The last van finishes at minute eight and all station targets are met.',
      'Handoff to Ruslan. This case shows the route change. How often did the team get a complete plan across the whole benchmark?',
    ],
    sources: [
      'Run from the repository root: python -B -m scooter_rebalance.demo --case tests/fixtures/edge_closure_detour.json --strategy earliest',
      'docs/presentations/materials/HACKATHON_EVIDENCE.md, Live demo. Add --text for terminal replay.',
      'docs/presentations/assets/images/closure-demo/03_reroute_min2.png and assets/data/closure-demo.json, case trace and dashboard labels.',
    ],
  },
  render(slide, { theme, asset }) {
    const trace = JSON.parse(readFileSync(asset(traceAsset), 'utf8'));
    const frame = asset(capture);
    const picture = imageSize(readFileSync(frame));
    heading(slide, 'A closed road changes the route', 'Morning control case with the earliest strategy', theme);

    panel(slide, { x: 0.60, y: 1.91, w: 7.14, h: 4.02 }, theme);
    croppedPicture(slide, frame, picture, { x: 220, y: 145, w: 596, h: 599 }, {
      x: 0.75, y: 2.06, w: 3.70,
    }, 'Prototype screenshot of the map at minute 2');
    label(slide, 'MINUTE 2', 4.63, 2.10, 2.92, theme, { color: theme.colors.accent });
    croppedPicture(slide, frame, picture, { x: 1040, y: 285, w: 345, h: 183 }, {
      x: 4.63, y: 2.54, w: 2.93,
    }, 'Prototype Activity log with the closure and reroute');
    addText(slide, 'Van 1 detours through\nJunction 01 (C).', { x: 4.63, y: 4.26, w: 2.93, h: 0.57 }, theme, 'body', {
      fontSize: 16, bold: true,
    });
    addText(slide, 'Station 01, 02, 03 = A, B, D\nVan 1 and Van 2 = v0 and v1', { x: 4.63, y: 5.07, w: 2.96, h: 0.60 }, theme, 'label', {
      fontSize: 13,
    });

    label(slide, 'DRIVEN ROUTE SHEET', 8.08, 2.05, 4.65, theme, { objectName: 'Panel heading' });
    const rows = trace.routes.map(route => {
      const [, drop] = route.visits;
      const roads = drop.edge_ids.map(edge => edge.split('_'));
      const nodes = [roads[0][0], ...roads.map(([, end]) => end)];
      return [route.truck_id, nodes.join(' → '), `${route.finish_minute} min`];
    });
    evidenceTable(slide, ['Van', 'Delivery path', 'Finish'], rows, {
      x: 8.08, y: 2.53, w: 4.65, h: 1.65,
    }, theme, { widths: [0.67, 2.95, 1.03], numeric: [2], rowH: 0.55, fontSize: 16 });

    const allocation = trace.routes.map(({ truck_id: van, visits: [pickup, drop] }) =>
      `${van} picks up ${pickup.pickup} at ${pickup.station_id.toUpperCase()} and drops off at ${drop.station_id.toUpperCase()}.`);
    addText(slide, allocation.join('\n'), { x: 8.08, y: 4.36, w: 4.65, h: 0.65 }, theme, 'label', { fontSize: 15 });
    addText(slide, 'Road times (min)    v0  2 + 3 + 3    v1  3', { x: 8.08, y: 5.12, w: 4.65, h: 0.29 }, theme, 'label', { fontSize: 14 });
    addText(slide, 'D reaches 150 scooters at minute 8.', { x: 8.08, y: 5.55, w: 4.65, h: 0.30 }, theme, 'body', {
      fontSize: 15, color: theme.colors.success, bold: true,
    });

    segment(slide, 0.60, 6.08, 12.73, 6.08, { color: theme.colors.divider, width: 0.8 });
    const metrics = [
      [`${trace.distance_km.toFixed(1)} km`, 'Fleet distance', 1.35],
      [`${trace.makespan_minutes} min`, 'Makespan (last van finishes)', 1.35],
      [`${trace.unmet_target}`, 'Unmet scooters', 0.42],
    ];
    for (const [index, [value, meaning, labelOffset]] of metrics.entries()) {
      const x = 0.60 + index * 4.13;
      addText(slide, value, { x, y: 6.22, w: labelOffset - 0.04, h: 0.47 }, theme, 'metric', { fontSize: 27, color: theme.colors.success });
      addText(slide, meaning, { x: x + labelOffset, y: 6.33, w: 2.72, h: 0.25 }, theme, 'label', { fontSize: 13 });
    }
    sourceLine(slide, 'Source  FitnessGuysSolution simulator, automatic earliest run of the Course Benchmark v2 control case', theme);
  },
};

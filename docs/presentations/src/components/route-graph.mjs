import { addText } from './elements.mjs';
import { segment } from './defense.mjs';

// The control fixture supplies the topology. It has no geographic coordinates.
const nodes = {
  A: [0.10, 0.44], X: [0.44, 0.44], D: [0.89, 0.44],
  C: [0.61, 0.83], B: [0.72, 0.11],
};

const roads = [['A', 'X'], ['X', 'D'], ['X', 'C'], ['C', 'D'], ['B', 'D']];

export function addRouteGraph(slide, box, theme, { cover = false } = {}) {
  const { x, y, w, h } = box;
  const point = key => [x + w * nodes[key][0], y + h * nodes[key][1]];
  const { accent, danger, background, divider, elevated, muted } = theme.colors;
  const radius = cover ? 0.105 : 0.205;

  for (const [from, to] of roads) {
    const [x1, y1] = point(from);
    const [x2, y2] = point(to);
    const length = Math.hypot(x2 - x1, y2 - y1);
    const dx = radius * (x2 - x1) / length;
    const dy = radius * (y2 - y1) / length;
    const blocked = from === 'X' && to === 'D';
    const detour = to === 'C' || from === 'C';
    const active = detour || from === 'A';
    const line = blocked
      ? { color: cover ? divider : danger, width: 2.0, dashType: 'dash' }
      : { color: active ? accent : divider, width: active ? 3.5 : 1.5, arrow: active && !cover };
    if (cover && active) {
      segment(slide, x1, y1, x2, y2, { color: accent, width: 17, transparency: 91 });
    }
    segment(slide, x1 + dx, y1 + dy, x2 - dx, y2 - dy, line);
  }

  for (const key of Object.keys(nodes)) {
    const [nx, ny] = point(key);
    const junction = key === 'X' || key === 'C';
    const color = key === 'B' ? muted : accent;
    if (cover && key !== 'B') {
      slide.addShape('ellipse', {
        x: nx - 0.26, y: ny - 0.26, w: 0.52, h: 0.52,
        line: { color, width: 1, transparency: 78 },
        fill: { color, transparency: 93 }, objectName: 'decor:route halo',
      });
    }
    slide.addShape(cover || junction ? 'ellipse' : 'roundRect', {
      x: nx - radius, y: ny - radius, w: 2 * radius, h: 2 * radius,
      line: { color, width: cover ? 1.3 : 1.2 },
      fill: { color: cover ? color : junction ? background : elevated },
      objectName: 'decor:node ' + key,
    });
    if (!cover) {
      addText(slide, key, { x: nx - radius, y: ny - radius, w: 2 * radius, h: 2 * radius }, theme, 'code', {
        align: 'center', fontSize: 16, bold: true, color, objectName: 'Junction or station ' + key,
      });
    }
  }
  if (!cover) {
    const [nx, ny] = point('X');
    const [dx] = point('D');
    const mid = (nx + dx) / 2;
    segment(slide, mid - 0.08, ny - 0.08, mid + 0.08, ny + 0.08, { color: danger, width: 2.3 });
    segment(slide, mid - 0.08, ny + 0.08, mid + 0.08, ny - 0.08, { color: danger, width: 2.3 });
  }
}

import { addTable, addText } from './elements.mjs';
import { addHeader } from '../layouts/common.mjs';

export const sourceUrl = 'https://github.com/FitnessGuysSolution/fitness_guys_solution';

export function label(slide, value, x, y, w, theme, options = {}) {
  addText(slide, value, { x, y, w, h: 0.28 }, theme, 'code', {
    fontSize: 13, color: theme.colors.muted, ...options,
  });
}

export function heading(slide, title, subtitle, theme) {
  addHeader(slide, title, theme);
  if (subtitle) {
    addText(slide, subtitle, { x: 0.60, y: 1.24, w: 12.10, h: 0.34 }, theme, 'label', {
      fontSize: 17, objectName: 'Subtitle',
    });
  }
}

export function sourceLine(slide, text, theme) {
  addText(slide, text, { x: 0.60, y: 7.03, w: 11.55, h: 0.21 }, theme, 'foot', {
    fontSize: 11, italic: true, objectName: 'Source',
  });
}

export function segment(slide, x1, y1, x2, y2, options) {
  const forward = x1 <= x2;
  const { arrow = false, ...line } = options;
  const arrowhead = arrow ? { [forward ? 'endArrowType' : 'beginArrowType']: 'triangle' } : {};
  slide.addShape('line', {
    x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.abs(x2 - x1), h: Math.abs(y2 - y1),
    flipV: (x2 - x1) * (y2 - y1) < 0,
    line: { ...line, ...arrowhead },
    objectName: 'decor:connector',
  });
}

export function panel(slide, box, theme) {
  slide.addShape('rect', {
    ...box, line: { color: theme.colors.divider, width: 0.8 }, fill: { color: theme.colors.surface },
    objectName: 'decor:panel',
  });
}

export function evidenceTable(slide, headers, rows, box, theme, options = {}) {
  const { widths, numeric = [], emphasizedRow, ...tableOptions } = options;
  const cells = (values, rowIndex) => values.map((text, index) => {
    const header = rowIndex < 0;
    const emphasized = rowIndex === emphasizedRow;
    const rule = { type: 'solid', color: theme.colors.divider, pt: 0.7 };
    const clear = { type: 'none' };
    return {
      text,
      options: {
        align: numeric.includes(index) ? 'right' : 'left',
        bold: header || emphasized,
        color: header ? theme.colors.muted : theme.colors.text,
        fill: { color: header ? theme.colors.surface : theme.colors.background },
        border: [emphasized ? rule : clear, clear, emphasized ? clear : rule, clear],
      },
    };
  });
  addTable(slide, [cells(headers, -1), ...rows.map(cells)], box, theme, {
    colW: widths, rowH: 0.50, fontSize: 17, margin: [4, 8, 4, 8], valign: 'ctr',
    ...tableOptions,
  });
}

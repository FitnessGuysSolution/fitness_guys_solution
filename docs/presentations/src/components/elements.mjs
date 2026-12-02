import { readFileSync } from 'node:fs';
import { imageSize } from 'image-size';

export function addText(slide, value, box, style, role = 'body', options = {}) {
  const fontSize = style.sizes[role];
  if (!fontSize) throw new Error('Unknown text role: ' + role);
  slide.addText(value, {
    ...box,
    fontFace: role === 'code' ? style.fonts.mono : style.fonts.sans,
    fontSize,
    bold: ['cover', 'title', 'subtitle', 'metric'].includes(role),
    color: ['label', 'foot'].includes(role) ? style.colors.muted : style.colors.text,
    margin: 0,
    valign: 'mid',
    ...options,
  });
}

export function addImage(slide, assetPath, box, { fit = 'contain', ...options } = {}) {
  const { width, height } = imageSize(readFileSync(assetPath));
  const { x, y, w, h } = box;
  if (!width || !height || !(w > 0 && h > 0)) throw new Error('Image and box must have positive dimensions');
  if (fit === 'cover') {
    slide.addImage({ path: assetPath, ...options, x, y, w: width / height, h: 1, sizing: { type: 'cover', w, h } });
  } else if (fit === 'contain') {
    const scale = Math.min(w / width, h / height);
    const imageW = width * scale;
    const imageH = height * scale;
    slide.addImage({ path: assetPath, ...options, x: x + (w - imageW) / 2, y: y + (h - imageH) / 2, w: imageW, h: imageH });
  } else {
    throw new Error('Image fit must be contain or cover');
  }
}

export function addChart(slide, type, series, box, style, options = {}) {
  slide.addChart(type, series, {
    ...box,
    chartColors: [...style.colors.series],
    catAxisLabelColor: style.colors.muted,
    valAxisLabelColor: style.colors.muted,
    legendColor: style.colors.muted,
    catAxisLabelFontFace: style.fonts.sans,
    valAxisLabelFontFace: style.fonts.sans,
    ...options,
  });
}

export function addTable(slide, rows, box, style, options = {}) {
  slide.addTable(rows, {
    ...box,
    fontFace: style.fonts.sans,
    fontSize: style.sizes.label,
    color: style.colors.text,
    fill: { color: style.colors.surface },
    border: { type: 'solid', color: style.colors.divider, pt: 0.65 },
    margin: 6,
    autoPage: false,
    ...options,
  });
}

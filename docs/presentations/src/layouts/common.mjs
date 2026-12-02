import { addText } from '../components/elements.mjs';

export function bodyBox(style) {
  const top = style.margins.y + 1.0;
  return {
    x: style.margins.x, y: top,
    w: style.canvas.w - style.margins.x * 2,
    h: style.canvas.h - style.margins.y - top,
  };
}

export function columns(box, leftShare, gutter) {
  if (leftShare <= 0 || leftShare >= 1 || gutter < 0 || gutter >= box.w) {
    throw new Error('Invalid column proportions');
  }
  const usable = box.w - gutter;
  const left = { ...box, w: usable * leftShare };
  return [left, { ...box, x: box.x + left.w + gutter, w: usable - left.w }];
}

export function addHeader(slide, title, style) {
  addText(slide, title, {
    x: style.margins.x,
    y: style.margins.y,
    w: style.canvas.w - 2 * style.margins.x,
    h: 0.8,
  }, style, 'title', { objectName: 'Title' });
}

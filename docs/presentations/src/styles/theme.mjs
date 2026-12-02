// Colors omit the # prefix because PptxGenJS expects six hexadecimal digits.
export const theme = Object.freeze({
  canvas: Object.freeze({ w: 13 + 1 / 3, h: 7.5 }),
  margins: Object.freeze({ x: 0.60, y: 0.45 }),
  grid: Object.freeze({ columns: 12, gutter: 0.22 }),
  spacing: Object.freeze({ xs: 0.12, sm: 0.24, md: 0.36, lg: 0.48 }),
  colors: Object.freeze({
    background: '080A10', surface: '111722', elevated: '192232',
    text: 'F3F3EF', muted: 'A7B2C4', accent: '8FCDE0', divider: '334155',
    success: '78C9A7', warning: 'F2C66D', danger: 'F58D9B',
    series: Object.freeze(['8FCDE0', 'B5A1F1', '78C9A7', 'F2C66D', 'F58D9B']),
  }),
  fonts: Object.freeze({
    sans: process.env.PRESENTATION_FONT_SANS || 'Inter',
    mono: process.env.PRESENTATION_FONT_MONO || 'JetBrains Mono',
  }),
  sizes: Object.freeze({ cover: 54, title: 36, subtitle: 24, body: 20, metric: 52, label: 16, foot: 12, code: 16 }),
});

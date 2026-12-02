import { readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const JSZip = createRequire(require.resolve('pptxgenjs'))('jszip');

const NOTES_BODY = /(<p:txBody><a:bodyPr\/><a:lstStyle\/>)[\s\S]*?(<\/p:txBody>)/;
const NO_BULLET = '<a:pPr><a:buNone/></a:pPr>';
const BULLET = '<a:pPr marL="228600" indent="-228600">'
  + '<a:buFont typeface="Arial"/><a:buChar char="•"/></a:pPr>';
const PARAGRAPH_END = '<a:endParaRPr lang="en-US"/>';

function escapeXml(text) {
  return text.replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;');
}

function paragraph(text, { bold = false, bullet = false } = {}) {
  const properties = bullet ? BULLET : NO_BULLET;
  const run = text === undefined ? '' : '<a:r>'
    + `<a:rPr lang="en-US"${bold ? ' b="1"' : ''}/>`
    + `<a:t>${escapeXml(text)}</a:t></a:r>`;
  return `<a:p>${properties}${run}${PARAGRAPH_END}</a:p>`;
}

function notesParagraphs({ cues = [], sources = [] }) {
  const paragraphs = [];
  if (cues.length) {
    paragraphs.push(paragraph('Notes', { bold: true }));
    paragraphs.push(...cues.map(cue => paragraph(cue, { bullet: true })));
  }
  if (cues.length && sources.length) {
    paragraphs.push(paragraph(), paragraph());
  }
  if (sources.length) {
    paragraphs.push(paragraph('Sources', { bold: true }));
    paragraphs.push(...sources.map(source => paragraph(source, { bullet: true })));
  }
  return paragraphs.length ? paragraphs.join('') : paragraph();
}

export async function formatSpeakerNotes(pptxPath, descriptors) {
  const formattedNotes = descriptors.flatMap((notes, index) => (
    notes && typeof notes === 'object' && !Array.isArray(notes)
      ? [[index + 1, notesParagraphs(notes)]]
      : []
  ));
  if (!formattedNotes.length) return;

  // PptxGenJS creates the native notes part but adds the text as a single run.
  const archive = await JSZip.loadAsync(await readFile(pptxPath));
  for (const [number, paragraphs] of formattedNotes) {
    const path = `ppt/notesSlides/notesSlide${number}.xml`;
    const part = archive.file(path);
    if (!part) throw new Error(`Missing PowerPoint notes part: ${path}`);
    const xml = await part.async('string');
    if (!NOTES_BODY.test(xml)) throw new Error(`Missing PowerPoint notes body: ${path}`);
    archive.file(path, xml.replace(NOTES_BODY, (_, start, end) => start + paragraphs + end));
  }
  const updated = await archive.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' });
  await writeFile(pptxPath, updated);
}

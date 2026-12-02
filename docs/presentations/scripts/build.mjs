import { createRequire } from 'node:module';
import { mkdir, mkdtemp, realpath, rename, rmdir, stat, unlink } from 'node:fs/promises';
import { dirname, extname, isAbsolute, join, relative, resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';
import { theme } from '../src/styles/theme.mjs';
import { formatSpeakerNotes } from '../src/components/notes.mjs';

const PptxGenJS = createRequire(import.meta.url)('pptxgenjs');
const root = fileURLToPath(new URL('../', import.meta.url));
const assetsRoot = join(root, 'assets');

async function resolveAssets(modules) {
  const absoluteAssets = await realpath(assetsRoot);
  const paths = new Map();
  const errors = [];
  for (const module of modules) {
    for (const name of module.assets ?? []) {
      try {
        if (typeof name !== 'string' || !name || isAbsolute(name)) throw new Error('use a path relative to assets/');
        const path = await realpath(resolve(absoluteAssets, name));
        const inner = relative(absoluteAssets, path);
        if (!inner || inner === '..' || inner.startsWith('..' + sep) || isAbsolute(inner)) {
          throw new Error('outside assets/');
        }
        if (!(await stat(path)).isFile()) throw new Error('not a file');
        paths.set(name, path);
      } catch (error) {
        errors.push(module.id + ' / ' + name + ': ' + error.message);
      }
    }
  }
  if (errors.length) throw new Error('Missing or invalid assets:\n' + errors.join('\n'));
  return paths;
}

async function main() {
  const { values } = parseArgs({ options: {
    deck: { type: 'string' }, out: { type: 'string' },
    slide: { type: 'string', multiple: true, default: [] },
    check: { type: 'boolean' }, help: { type: 'boolean' },
  } });
  if (values.help) {
    console.log('node scripts/build.mjs [--deck src/deck.mjs] [--out output/deck.pptx] [--slide ID ...] [--check]');
    return;
  }

  const manifest = values.deck ? resolve(values.deck) : join(root, 'src', 'deck.mjs');
  const { slides, metadata = {} } = await import(pathToFileURL(manifest).href);
  if (!Array.isArray(slides)) throw new Error('The deck must export a slides array.');
  const ids = new Set();
  for (const slide of slides) {
    if (!slide || typeof slide.id !== 'string' || !/^[a-zA-Z0-9][\w-]*$/.test(slide.id)
        || typeof slide.render !== 'function' || ids.has(slide.id)
        || (slide.assets !== undefined && !Array.isArray(slide.assets))) {
      throw new Error('Each slide needs a unique id, a render function and an optional assets array.');
    }
    ids.add(slide.id);
  }
  for (const id of values.slide) {
    if (!ids.has(id)) throw new Error('Unknown slide id: ' + id);
  }

  const selected = values.slide.length ? slides.filter(slide => values.slide.includes(slide.id)) : slides;
  const paths = await resolveAssets(selected);
  if (values.check) {
    console.log('Asset check: ' + selected.length + ' slide(s), ' + paths.size + ' unique asset(s).');
    return;
  }
  if (!selected.length) throw new Error('The manifest is empty. Add slide modules after completing the brief and planning.');
  if (values.slide.length && !values.out) throw new Error('Set --out for a partial preview to protect the full deck.');
  const destination = values.out ? resolve(values.out) : join(root, 'output', 'deck.pptx');
  if (extname(destination).toLowerCase() !== '.pptx') throw new Error('Output must have a .pptx suffix.');

  const pptx = new PptxGenJS();
  pptx.defineLayout({ name: 'WORKSPACE', width: theme.canvas.w, height: theme.canvas.h });
  pptx.layout = 'WORKSPACE';
  if (metadata.title) pptx.title = metadata.title;
  if (metadata.author) pptx.author = metadata.author;
  pptx.theme = { headFontFace: theme.fonts.sans, bodyFontFace: theme.fonts.sans, lang: metadata.language ?? 'en-US' };

  for (const module of selected) {
    const slide = pptx.addSlide();
    slide.background = { color: theme.colors.background };
    const declared = new Set(module.assets ?? []);
    function asset(name) {
      if (!declared.has(name)) throw new Error(module.id + ' uses an undeclared asset: ' + name);
      return paths.get(name);
    }
    await module.render(slide, { pptx, theme, asset });
    if (Array.isArray(module.notes)) slide.addNotes(module.notes.join('\n'));
    if (typeof module.notes === 'string') slide.addNotes(module.notes);
  }

  await mkdir(dirname(destination), { recursive: true });
  const scratch = await mkdtemp(join(dirname(destination), '.build-'));
  const temporary = join(scratch, 'slides.pptx');
  try {
    await pptx.writeFile({ fileName: temporary });
    await formatSpeakerNotes(temporary, selected.map(module => module.notes));
    await rename(temporary, destination);
  } finally {
    await unlink(temporary).catch(error => { if (error.code !== 'ENOENT') throw error; });
    await rmdir(scratch);
  }
  console.log('Built ' + selected.length + ' slide(s): ' + destination);
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 1;
});

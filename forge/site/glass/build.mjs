// Hosted CI rebuilds the book bundles. After npm ci the build is offline.
import { createHash } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { build } from 'esbuild';
import { buildCSS } from './styles.mjs';

const dir = 'src/vendor/liquid-glass';
const { revision, files } = JSON.parse(await readFile(`${dir}.lock.json`, 'utf8'));
const snapshot = await readdir(dir, { recursive: true, withFileTypes: true });
for (const entry of snapshot) {
  if (entry.isDirectory() || entry.name.startsWith('.')) continue;
  const file = `${entry.parentPath}/${entry.name}`.replaceAll('\\', '/');
  if (!entry.isFile() || !Object.hasOwn(files, file.slice(dir.length + 1))) {
    throw new Error(`Unexpected vendor file: ${file}`);
  }
}
await Promise.all(Object.entries(files).map(async ([name, hash]) => {
  const file = `${dir}/${name}`;
  const digest = createHash('sha256').update(await readFile(file)).digest('hex');
  if (digest !== hash) throw new Error(`Modified vendor source: ${file} (${revision})`);
}));

const options = { bundle: true, jsx: 'automatic', format: 'esm', target: 'es2022' };
if (process.argv.includes('--check-vendor')) {
  // Resolve all optional controls without writing JS.
  const entryPoints = Object.keys(files).filter(name => /\.tsx?$/.test(name)).map(name => `${dir}/${name}`);
  await build({ ...options, splitting: true, entryPoints, outdir: 'check-vendor', write: false });
  console.log(`Verified ${entryPoints.length} Liquid Glass modules at ${revision}`);
} else {
  const surface = await readFile(`${dir}/glass-surface.tsx`, 'utf8');
  const notice = surface.match(/\/\/   MIT License[\s\S]*?SOFTWARE\./)[0].replace(/^\/\/ */gm, '');
  const assets = '../../../site/assets';
  const ui = 'ui-v8';
  const renderer = `./${ui}/glass-layer.js`;
  // Independent bundles: esbuild splitting would hoist the engine (including GLSL)
  // into a static shared chunk just to share its math helpers and design tokens.
  const adapters = {
    name: 'optional-webgl',
    setup(build) {
      build.onResolve({ filter: /^\.\/glass-layer\.jsx$/ }, () => ({ path: renderer, external: true }));
      build.onResolve({ filter: /^\.\/(engine|runtime|glass-gather|glass-layer|glass-popup)$/ }, ({ importer, path }) => {
        if (!importer.startsWith(resolve(dir) + '/')) return;
        if (path === './glass-layer' || path === './glass-popup') {
          if (importer.endsWith('/glass-popup.tsx')) return;
          return { path: resolve('src/ui/layers.jsx') };
        }
        return { path: resolve('src/ui/engine.js') };
      });
    },
  };
  // Keep the kit's fixed lighting. cursorLight:false alone still wakes both renderers
  // on every mouse move, and hybrid faces can follow the cursor independently.
  const fixedLighting = {
    name: 'fixed-glass-lighting',
    setup(build) {
      build.onLoad({ filter: /\/liquid-glass\/(engine|controls\/glass\/runtime)\.ts$/ }, async ({ path }) => {
        const source = await readFile(path, 'utf8');
        // Only the ambient light sets pointer.active. Leave press, drag and hover handlers intact.
        const move = /  window\.addEventListener\(\n    'pointermove',\n    \(e\) => \{[^{}]*pointer\.active = true[^{}]*\},\n    \{ passive: true \},\n  \)\n/g;
        const leave = /  document\.documentElement\.addEventListener\('pointerleave', \(\) => \{[^{}]*pointer\.active = false[^{}]*\}\)\n/g;
        if (source.match(move)?.length !== 1 || source.match(leave)?.length !== 1) {
          throw new Error(`Unexpected Liquid Glass cursor light listeners: ${path}`);
        }
        return { contents: source.replace(move, '').replace(leave, ''), loader: 'ts' };
      });
    },
  };
  const bundle = { ...options, minify: true, write: false, metafile: true };
  const [app, graphics] = await Promise.all([
    build({ ...bundle, entryPoints: ['src/app.jsx'], plugins: [adapters] }),
    build({ ...bundle, entryPoints: ['src/ui/glass-layer.jsx'], plugins: [fixedLighting] }),
  ]);
  const [main] = Object.values(app.metafile.outputs);
  const [gpu] = Object.values(graphics.metafile.outputs);
  const js = app.outputFiles[0].text;
  const gl = graphics.outputFiles[0].text;
  if (main.imports.length !== 1 || main.imports[0].kind !== 'dynamic-import' ||
      main.imports[0].path !== renderer || gpu.imports.length || js.includes('#version 300 es') ||
      !gl.includes('#version 300 es')) throw new Error('Unexpected graphics dependency');

  // Include each distinct license once (React/DOM/scheduler and both UI SDK packages share theirs).
  async function licenses(paths) {
    const texts = await Promise.all(paths.map(d => readFile(`${d}/LICENSE`, 'utf8')));
    return [...new Set(texts.map(text => text.trim()))].join('\n');
  }
  const inputs = Object.keys(main.inputs);
  const packages = new Set(inputs.map(file => file.match(/^node_modules\/(?:@[^/]+\/)?[^/]+/)?.[0]).filter(Boolean));
  const header = `/*! Generated by forge/site/glass/build.mjs. Liquid Glass ${revision}\n${notice}\n${await licenses([dir])}`;
  const deps = `${[...packages].join(', ')}\n${await licenses([...packages])}`;
  const css = await buildCSS(inputs);
  await mkdir(`${assets}/${ui}`, { recursive: true });
  await Promise.all([
    writeFile(`${assets}/app.min.js`, `${header}\n${deps}\n*/\n${js}`),
    writeFile(`${assets}/${renderer}`, `${header}\n*/\n${gl}`),
    writeFile(`${assets}/${ui}/controls.css`, `/*! ${await licenses(['node_modules/tailwindcss'])}\n*/\n${css}`),
  ]);
  console.log(`App: ${main.bytes} bytes, CSS: ${css.length}, lazy WebGL: ${gpu.bytes}.`, main.imports);
}

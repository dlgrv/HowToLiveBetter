import { readFile } from 'node:fs/promises';
import { Scanner } from '@tailwindcss/oxide';
import { transform } from 'esbuild';
import { compile } from 'tailwindcss';

// Include the widgets themselves as well as their children (including portals).
// :where keeps specificity unchanged; the book's unlayered styles take precedence.
const roots = '[data-glass-host], [data-glass-popup], .toggle, .group\\/toaster';

export async function buildCSS(inputs) {
  const sources = inputs
    .filter(file => file.startsWith('src/') && (/\.[jt]sx$/.test(file) || file.endsWith('/controls/shared.ts')))
    .map(pattern => ({ base: import.meta.dirname, pattern, negated: false }));
  const candidates = new Scanner({ sources }).scan();

  // Only the theme and utilities, never Preflight or document-wide theme tokens.
  const compiler = await compile(`
    @import "tailwindcss/theme.css" theme(inline);
    @custom-variant dark (&:where(html.dark *));
    @custom-variant widget (&:where(${roots}, :is(${roots}) *));
    @layer utilities { @tailwind utilities; }
  `, {
    async loadStylesheet(id) {
      const url = new URL(import.meta.resolve(id));
      return { path: url.pathname, base: import.meta.dirname, content: await readFile(url, 'utf8') };
    },
  });

  // Apply the scope as an outer variant, then restore the original JSX class names.
  const utilities = compiler.build(candidates.map(name => `widget:${name}`)).replaceAll('.widget\\:', '.');
  const menu = await readFile(new URL('./src/ui/menu.css', import.meta.url), 'utf8');
  return (await transform(utilities + menu, { loader: 'css', minify: true })).code;
}

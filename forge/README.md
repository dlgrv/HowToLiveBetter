# Forge — site, OG, repo gates

Repo-facing tooling that is **not** the translation conveyor.

| Path | Role |
|---|---|
| `forge/site/` | Pages builders (`build_pages`, `pages_artifact`) |
| `forge/site/glass/src/` | React 19 pages and model |
| `forge/site/glass/src/ui/` | Internal UI kit and optional Liquid Glass adapters |
| `forge/site/glass/src/vendor/liquid-glass/` | Unmodified component library, engine and license |
| `forge/og/` | OG HTML templates + `build_og_html.py` |
| `forge/v2.css` | skin source copied into `site/assets/` |
| `forge/ops/` | `check_content`, `check_links`, `check_commit_msg`, `update_readme`, `strip_zh_readme_ads` |

Translation publish path lives under [`translate/`](../translate/README.md).

```bash
make web-build    # forge/site/build_pages.py
make og           # forge/og → site/assets/og/
make check-content
make check-links
```

## Web interface

Edit React components in `forge/site/glass/src/`. To regenerate the checked-in JS after a
source change (Node 22+, only `npm ci` may need the network):

```bash
npm ci --prefix forge/site/glass
npm run check:vendor --prefix forge/site/glass
npm run build --prefix forge/site/glass
make web-build
make test
```

The build verifies the pinned Liquid Glass sources and bundles them locally. Ship
`site/assets/app.min.js` together with `site/assets/ui-v8/`: `controls.css` is
required, while `glass-layer.js` loads only with hardware WebGL2 and user preferences
that permit it. `site/assets/interactive.js`
provides the separate session/API service, not a second UI. No npm step is needed
for normal content edits or publication. The HTML template still holds translations
and static navigation. Sections open on the same page (`/{lang}/#sec-N`); without
JavaScript the table of contents links directly to the Markdown sources.
Staging generates redirects for former chapter URLs, including `#advice-N-M`
bookmarks. Only the root and locale pages belong in the sitemap.

### Liquid Glass

The [vendored library](site/glass/src/vendor/liquid-glass/) is the complete upstream
`src/components/liquid-glass/` directory, not the upstream documentation site.
See the [component guide](https://github.com/bilalgursen/liquid-glass/blob/64e81488d06060c6e5d3a4625a25d8fcf31afc0b/src/docs/content.ts).
The book uses `GlassButton`, `Checkbox`, `GlassInput`, `GlassSelect`, `GlassDropdownMenu`,
`GlassPopover`, `GlassToaster` and `GlassCard` through `src/ui/`. Search is a
controlled filter, not a command palette. Descriptions keep their original links
and use a card as a tooltip, not a second interactive trigger.

`build.mjs` maps the kit's internal rendering imports to `src/ui/` adapters; do not
patch the snapshot. The controls mount before the optional renderer, even if its
download fails. `styles.mjs` scans bundled controls for scoped Tailwind utilities
without Preflight. Test new controls both with and without hardware acceleration.

To update, copy the complete component directory and root `LICENSE` from a single
reviewed revision. Update the [manifest](site/glass/src/vendor/liquid-glass.lock.json)
with the commit ID and SHA-256 of each original file (paths relative to the vendored
directory). Check dependency versions and notices, refresh the upstream links here
and in `deploy/THIRD_PARTY.md`, then run the commands above. Do not patch vendor files.

### Internal UI kit

Import shared controls from [`./ui/index.js`](site/glass/src/ui/index.js) in React feature
files. Keep translations, requests, routing and application state in the feature.
Add reusable behavior to the kit instead of copying SVGs or glass attributes.

```jsx
import { ActionButton, Checkbox, Icon, IconButton } from './ui/index.js';

<>
  <ActionButton primary onClick={onConfirm}>{t.scYes}</ActionButton>
  <IconButton label={t.compactAria} aria-pressed={compact} onClick={toggleCompact}>
    <Icon name="compact" />
  </IconButton>
  <Checkbox id="f-todo" label={t.fTodo} checked={todo} onChange={setTodo} />
</>
```

- `Button` defaults to `type="button"` and forwards native props and refs. Use
  `glass` for a custom styled control or `ActionButton` for the shared pill style.
  `primary` selects both the CSS contrast and the tinted glass material.
- Use `Button glass asChild` around a single anchor to keep native navigation.
  `Surface glass={{ bar: true }}` shares one lens across a toolbar. `GlassProvider`
  loads the optional engine; never import the engine from a page.
- Share one `useMenus()` result across related `Menu` triggers. Use `MenuLink`
  for navigation or `actions` with `MenuItem` and `MenuNote` for commands.
  `ChoiceMenu` accepts `{ value, label, icon }` options. `useTheme()` returns
  `[value, setTheme]` and follows the OS when the value is `system`.
- Mount `Tooltip` with a unique `id`, `tip` and `onDismiss={hideTip}` from
  `useTooltip()`. Call `showTip(anchor, title, summary)` for immediate display or
  pass `{ side: true, cx: event.clientX }` for delayed side previews.
- `useMedia`, `reducedMotion` and `afterMotion` handle media changes and
  cancelable exits. Return the cleanup from the layout effect.

Edit shared tokens (`--tap-h`, `--pill`, theme colors) and component styles in
[`forge/v2.css`](v2.css), not the generated copy. Keep page layout overrides local.
Run the build and tests above after changing the kit.

# Third-party components

## Web UI

- [React](https://github.com/facebook/react): `react` and `react-dom` 19.3.1, `scheduler` 0.28.0 (MIT). See the [lockfile](../forge/site/glass/package-lock.json).
- [Liquid Glass](https://github.com/bilalgursen/liquid-glass/tree/64e81488d06060c6e5d3a4625a25d8fcf31afc0b/src/components/liquid-glass) ([MIT](../forge/site/glass/src/vendor/liquid-glass/LICENSE)), vendored with its original source notices and [SHA-256 manifest](../forge/site/glass/src/vendor/liquid-glass.lock.json).
- Liquid Glass widgets use `@ui-sdk/core` and `@ui-sdk/react` 0.1.0-beta.13 (Apache-2.0), bundled in `app.min.js` with the license text.
- Tailwind CSS 4.3.3 (MIT) generates the scoped utilities in `ui-v8/controls.css`, which includes its license.

The generated JS includes the MIT notices for React, Liquid Glass and its frosted material. The browser loads these assets locally, not from a CDN.

## PocketBase

- **Project:** [github.com/pocketbase/pocketbase](https://github.com/pocketbase/pocketbase)
- **Version (pinned):** v0.40.4 (see `api/go.mod`); JS SDK `pocketbase@0.28.1` in `site/assets/pocketbase.umd.js`
- **License:** MIT

`htlb-api` embeds PocketBase as a Go library (not a separate PocketBase binary).

Copyright notice (MIT):

```
Copyright (c) 2022-present Gani Georgiev

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

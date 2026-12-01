# Vendored libraries

| File | What | Version | Licence | How it was made |
|---|---|---|---|---|
| `three.iife.min.js` | three.js, the whole library as one classic script that sets `window.THREE` | 0.187.0 (r187, tag commit `456a78fd22f4ce11d929fd62c8579b83be06008a`) | MIT, `three-LICENSE` | The npm tarball `three-0.187.0.tgz`, its `build/three.module.js` bundled with `esbuild@0.25.10 --bundle --format=iife --global-name=THREE --minify`. Nothing edited by hand |

Vendored, not loaded from a CDN, so a render never depends on the network for it and the bytes are the ones that
were read. To update: the same two commands with the new version, and change this table. A scene that uses it says
`window.THREE` in its file; the build then ships this file with the reel.

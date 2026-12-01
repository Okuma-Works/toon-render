# Vendored libraries

| File | What | Version | Licence | How it was made |
|---|---|---|---|---|
| `three.iife.min.js` | three.js, the whole library as one classic script that sets `window.THREE` | 0.187.0 (r187, tag commit `456a78fd22f4ce11d929fd62c8579b83be06008a`) | MIT, `three-LICENSE` | The npm tarball `three-0.187.0.tgz`, its `build/three.module.js` bundled with `esbuild@0.25.10 --bundle --format=iife --global-name=THREE --minify`. Nothing edited by hand |

| `pixelfx.iife.min.js` | pixelfx: its core (frames, painter, particles, the two pixel fonts drawn in code, the stock figure) and twelve of its effects (ui: damage-number, level-up, quest-complete; pickups: power-star, collect-burst, coin-spin; impacts: hit-spark, crit-hit; transitions: iris, pixel-dissolve, diamond-wipe, blinds), as one classic script that sets `window.PixelFX` | 0.3.1, commit `5294518ce7c72e48b6100a744596e0acf57f2826` | MIT, `pixelfx-LICENSE`; its notices (Sprite Fusion's VFX by Hugo Duprez, Hollow Crown) in `pixelfx-NOTICE.md` | The repository at that commit; an entry file re-exporting `src/core/index.js` and those twelve `src/fx` files, bundled with `esbuild@0.25.10 --bundle --format=iife --global-name=PixelFX --minify`. Nothing edited by hand. Its display font "Patch Pixel" is not MIT and is not in here |

Vendored, not loaded from a CDN, so a render never depends on the network for it and the bytes are the ones that
were read. To update: the same two commands with the new version, and change this table. A scene that uses it says
`window.THREE` in its file; the build then ships this file with the reel.

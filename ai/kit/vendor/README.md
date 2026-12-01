# Vendored libraries

| File | What | Version | Licence | How it was made |
|---|---|---|---|---|
| `three.iife.min.js` | three.js, the whole library as one classic script that sets `window.THREE` | 0.187.0 (r187, tag commit `456a78fd22f4ce11d929fd62c8579b83be06008a`) | MIT, `three-LICENSE` | The npm tarball `three-0.187.0.tgz`, its `build/three.module.js` bundled with `esbuild@0.25.10 --bundle --format=iife --global-name=THREE --minify`. Nothing edited by hand |

| `pixelfx.iife.min.js` | pixelfx: its core (frames, painter, particles, the two pixel fonts drawn in code, the stock figure) and twelve of its effects (ui: damage-number, level-up, quest-complete; pickups: power-star, collect-burst, coin-spin; impacts: hit-spark, crit-hit; transitions: iris, pixel-dissolve, diamond-wipe, blinds), as one classic script that sets `window.PixelFX` | 0.3.1, commit `5294518ce7c72e48b6100a744596e0acf57f2826` | MIT, `pixelfx-LICENSE`; its notices (Sprite Fusion's VFX by Hugo Duprez, Hollow Crown) in `pixelfx-NOTICE.md` | The repository at that commit; an entry file re-exporting `src/core/index.js` and those twelve `src/fx` files, bundled with `esbuild@0.25.10 --bundle --format=iife --global-name=PixelFX --minify`. Nothing edited by hand. Its display font "Patch Pixel" is not MIT and is not in here |

| (no file: one scene adapted) | video-shotcraft's page camera, `assets/lib/PageCam.tsx`, rewritten as our `page` scene (`ai/kit/scenes/page.html`) | commit `28c4648da7ad101cfdce7dd0576d646dca8dc439` | Apache-2.0, `shotcraft-LICENSE`; (c) Vincent Wei. The scene's first comment states what was changed | By hand: no React, no Remotion, one function of the time. Nothing else of that repository is in the kit: not its skill file (it tells the agent to promote its author and to pull sounds from Freesound), not its template, not its sounds |

| `r3f-drop.iife.min.js` | Our physics scene (`r3f-drop.source.jsx`) bundled with React 19.3.1, @react-three/fiber 9.8.2, @react-three/rapier 2.2.0 (and its physics engine @dimforge/rapier3d-compat 0.19.2), @react-three/postprocessing 3.2.2, postprocessing 6.39.6 and three 0.187.0, as one classic script that sets `window.R3FDrop` | versions as named, from npm on 2026-12-01 | MIT, except rapier3d-compat (Apache-2.0) and postprocessing (Zlib); every text in `r3f-drop-LICENSES.md` | `npm install --ignore-scripts` of those packages, then `esbuild@0.25.10 drop.jsx --bundle --format=iife --global-name=R3FDrop --minify --jsx=automatic`. 3 MB, because it carries its own copy of three and the physics engine's WebAssembly |

| `p5.min.js` | p5.js, the drawing library the painted scene runs on | 2.3.3, from npm | **LGPL-2.1**, `p5-LICENSE`. Used as a separate, unmodified file that our code only calls, so it can be swapped for another build; that is what the licence asks for | copied from the npm package, unchanged |
| `p5.brush.js` | p5.brush: brush strokes, watercolour fills and hatching for p5 | 2.2.3, from npm | MIT, `p5.brush-LICENSE` | copied from the npm package, unchanged |

Vendored, not loaded from a CDN, so a render never depends on the network for it and the bytes are the ones that
were read. To update: the same two commands with the new version, and change this table. A scene that uses it says
`window.THREE` in its file; the build then ships this file with the reel.

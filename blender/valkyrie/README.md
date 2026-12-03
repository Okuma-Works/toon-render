# Valkyrie scroll film

Renders the frames for a scroll-driven concept page of an Aston Martin Valkyrie that comes apart. An independent
concept piece, not affiliated with Aston Martin Lagonda.

- `choreo.py` places every part and the camera for a given frame (nothing is keyframed).
- `render_frames.py` renders five passes per frame and packs them into one image, so the page can recolour paint,
  wheels, calipers, leather, trim, carbon and badge live.
- The scene file is the `valkyrie-assets` release of this repository. Run the `valkyrie` workflow with `probe` on
  first: it times two frames so the full run can be sized.

Credit: the car body is "Aston Martin Valkyrie" by Jojoking0611
(https://sketchfab.com/3d-models/aston-martin-valkyrie-62925942d1b94097bd778c320cb0439a), CC BY 4.0, split into
parts and re-lit. The engine and studio are original.

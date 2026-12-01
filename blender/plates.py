"""A 3D set piece that renders with nobody at the desk: the three Okuma plates as a real object, stacking themselves
on a dark floor while the camera circles them. Blender Python, no add-on, no file but this one.

    blender -b --factory-startup --python blender/plates.py -- --out <folder> [--preview] [--frames N] [--seconds S]

    --preview   a quarter-size pass (270 x 480, 12 frames spread over the shot): ALWAYS look at this first
    default     1080 x 1920, 30 frames a second, 4 seconds

Writes PNG frames to <folder>/frames/ and prints what it used. Turning the frames into a clip is ffmpeg's job
(blender/README.md). Everything is set from the frame number alone: the same frame renders the same on any run.
Written for Blender 5.2 (EEVEE); anything that differs between versions is wrapped so the script says what it
could not set instead of stopping.
"""
import argparse, math, sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--preview", action="store_true")
ap.add_argument("--frames", type=int, default=0)
ap.add_argument("--seconds", type=float, default=4.0)
A = ap.parse_args(argv)
FPS = 30
N = int(A.seconds * FPS)
notes = []


def note(what, e=None):
    notes.append(what + (f" ({type(e).__name__}: {e})" if e else ""))


# ---- an empty scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.fps = FPS
scene.frame_start, scene.frame_end = 1, N
scene.render.resolution_x, scene.render.resolution_y = (270, 480) if A.preview else (1080, 1920)
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
try:
    scene.eevee.taa_render_samples = 16 if A.preview else 64
except Exception as e:
    note("render samples left at the default", e)
try:
    scene.view_settings.view_transform = "Standard"       # the brand's colours as they are, not through a film curve
except Exception as e:
    note("view transform left at the default", e)

world = bpy.data.worlds.new("world")
scene.world = world
try:
    world.use_nodes = True
except Exception:
    pass
try:
    bg = world.node_tree.nodes.get("Background") or world.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (0.0018, 0.0021, 0.0030, 1)     # #0B0C0F in linear light
    bg.inputs[1].default_value = 1.0
except Exception as e:
    note("world colour not set", e)


def srgb(hexcol):
    c = [int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(((v / 12.92) if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c) + (1,)


def material(name, hexcol, rough=0.45, metal=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    b = m.node_tree.nodes.get("Principled BSDF")
    if b is None:
        note(f"material {name}: no Principled node, plain colour used")
        m.diffuse_color = srgb(hexcol)
        return m
    b.inputs["Base Color"].default_value = srgb(hexcol)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        try:
            b.inputs["Emission Color"].default_value = srgb(hexcol)
            b.inputs["Emission Strength"].default_value = emit
        except Exception as e:
            note(f"material {name}: no emission", e)
    return m


def slab(name, size, loc, mat):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    try:
        mod = o.modifiers.new("bevel", "BEVEL")
        mod.width, mod.segments = 0.035, 3
    except Exception as e:
        note("no bevel", e)
    o.data.materials.append(mat)
    try:
        bpy.ops.object.shade_smooth()
        o.data.use_auto_smooth = True
    except Exception:
        pass
    return o


# ---- the floor and the three plates (bottom to top; the top one is the accent)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
bpy.context.active_object.data.materials.append(material("floor", "#15171D", 0.85))
STEEL, STEEL2, ULTRA = material("steel", "#C9CDD3", 0.35, 0.2), material("steel2", "#A7ABB3", 0.35, 0.2), material("ultra", "#3B5BFF", 0.3, 0.0, 0.25)
REST = [0.11, 0.37, 0.63]                                   # where each plate's middle comes to rest
plates = [slab("plate1", (1.9, 1.9, 0.2), (0, 0, REST[0]), STEEL2), slab("plate2", (1.9, 1.9, 0.2), (0, 0, REST[1]), STEEL),
          slab("plate3", (1.9, 1.9, 0.2), (0.28, -0.28, REST[2]), ULTRA)]


def drop(i, f):
    """Height and tilt of plate i at frame f: it falls, lands at its frame, overshoots a little and settles."""
    land = 12 + i * 16                                       # frames 12, 28, 44: one plate every half second or so
    if f < land - 10:
        return REST[i] + 5.0, 0.25
    if f < land:
        k = (f - (land - 10)) / 10
        return REST[i] + 5.0 * (1 - k * k), 0.25 * (1 - k)
    d = (f - land) / FPS
    return REST[i] + 0.09 * math.exp(-d * 9) * abs(math.sin(d * 22)), 0.05 * math.exp(-d * 8) * math.sin(d * 26)


for f in range(1, N + 1):
    for i, p in enumerate(plates):
        z, tilt = drop(i, f)
        p.location.z = z
        p.rotation_euler = (tilt, tilt * 0.5, 0)
        p.keyframe_insert("location", index=2, frame=f)
        p.keyframe_insert("rotation_euler", frame=f)

# ---- light: one soft key from the front-left, an accent rim from behind
for name, loc, energy, size, col in (("key", (-3.2, -4.0, 5.2), 330, 5.0, (1, 1, 1)), ("rim", (3.5, 3.0, 2.2), 380, 3.0, (0.23, 0.36, 1.0)),
                                     ("fill", (4.0, -3.0, 1.6), 90, 4.0, (1, 1, 1))):          # the first preview burnt the top faces out at 900
    L = bpy.data.lights.new(name, "AREA")
    L.energy, L.size, L.color = energy, size, col
    o = bpy.data.objects.new(name, L)
    scene.collection.objects.link(o)
    o.location = loc
    try:
        c = o.constraints.new("TRACK_TO")
        tgt = bpy.data.objects.get("aim") or bpy.data.objects.new("aim", None)
        if tgt.name not in scene.collection.objects:
            scene.collection.objects.link(tgt)
        tgt.location = (0, 0, 0.4)
        c.target, c.track_axis, c.up_axis = tgt, "TRACK_NEGATIVE_Z", "UP_Y"
    except Exception as e:
        note(f"light {name} not aimed", e)

# ---- the camera: on an arm that turns a quarter circle round the stack, a little above it, always looking at it
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens = 58
try:
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = bpy.data.objects["aim"]
    cam.data.dof.aperture_fstop = 2.2
except Exception as e:
    note("no depth of field", e)
try:
    c = cam.constraints.new("TRACK_TO")
    c.target, c.track_axis, c.up_axis = bpy.data.objects["aim"], "TRACK_NEGATIVE_Z", "UP_Y"
except Exception as e:
    note("camera not aimed", e)
for f in range(1, N + 1):
    a = math.radians(-58 + 46 * (f - 1) / max(1, N - 1))
    r = 9.2 - 0.9 * (f - 1) / max(1, N - 1)
    cam.location = (r * math.sin(a), -r * math.cos(a), 3.3)
    cam.keyframe_insert("location", frame=f)

# ---- render
frames = list(range(1, N + 1))
if A.preview:
    frames = sorted({max(1, round(1 + i * (N - 1) / 11)) for i in range(12)})
elif A.frames:
    frames = frames[:A.frames]
import os
os.makedirs(os.path.join(A.out, "frames"), exist_ok=True)
for f in frames:
    scene.frame_set(f)
    scene.render.filepath = os.path.join(A.out, "frames", f"f{f:04d}.png")
    bpy.ops.render.render(write_still=True)
print(f"PLATES: {len(frames)} frames at {scene.render.resolution_x} x {scene.render.resolution_y}, Blender {bpy.app.version_string}, engine {scene.render.engine}")
for n in notes:
    print("PLATES NOTE:", n)

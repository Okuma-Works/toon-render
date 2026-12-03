"""Render scroll frames for the repaintable page, headless.

blender -b valkyrie.blend --python scripts/render_frames.py -- --out renders/test --res 960 --samples 24
        [--start 1 --end 48 --step 1] [--chunk i/n] [--device GPU|CPU] [--check r,g,b] [--fmt jpg|webp]

For each frame the paint is rendered twice in scene-linear light: A with a white base colour, B with a black
one. The paint shader is affine in its base colour, so any colour c is exactly  B + (A - B) * c.  Two 8-bit
images are packed into one file per frame (fNNNN), each holding linear light divided by HEADROOM, sRGB-encoded:
    B  top:    the car with every configurable material black (everything that never touches an option colour)
    D  middle: A - B, the part of the picture that carries the paint colour (car body and its floor reflection)
    E  bottom left, half size: a third pass minus B: red = calipers, green = seat leather, blue = wheels
    F  beside E, half size: a fourth pass minus B: red = cam covers, green = steering wheel, blue = cabin trim
    G  last row, half size: a fifth pass minus B: red = exposed carbon, green = roof / engine cover / wing, blue = badge
The page computes (B + D * paint + E.r * caliper + E.g * leather + E.b * wheel) * HEADROOM and tone-maps it. --check also renders a literal colour and prints
how far the rebuilt picture is from it.
"""
import bpy, sys, os, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import choreo
choreo.register()                                       # parts and camera are placed per frame by code, not keyframes

HEADROOM = 4.0

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default

S = bpy.context.scene
out = os.path.abspath(arg("--out", "renders/test"))
res = int(arg("--res", "960")); samples = int(arg("--samples", "24"))
start = int(arg("--start", 1)); end = int(arg("--end", choreo.FRAMES)); step = int(arg("--step", "1"))
device = arg("--device", "GPU"); fmt = arg("--fmt", "jpg"); quality = int(arg("--quality", "92"))
check = arg("--check")
frames = list(range(start, end + 1, step))
names = {f: (k + 1 if "--seq" in argv else f) for k, f in enumerate(frames)}   # --seq: number files 1..N for a thinned preview
if arg("--chunk"):
    i, n = (int(v) for v in arg("--chunk").split("/"))
    frames = frames[i::n]                               # interleaved, so every chunk gets easy and hard frames

def base_of(name):
    return next(n for n in bpy.data.materials[name].node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"]
BASE = {k: base_of(k) for k in ("PAINT", "CALIPER", "SEAT", "RIM", "ENG_COVER", "STEER", "INTERIOR", "CARBON", "PAINT2", "BADGE")}
BLACK = {k: (0, 0, 0) for k in BASE}

R = S.render
R.resolution_x = res // 2 * 2; R.resolution_y = round(res * 9 / 32) * 2      # even height, the atlas halves it; R.resolution_percentage = 100
R.image_settings.file_format = "OPEN_EXR"; R.image_settings.color_depth = "32"; R.image_settings.color_mode = "RGB"
S.cycles.samples = samples; S.cycles.seed = 0; S.cycles.use_animated_seed = False
R.use_persistent_data = True                           # the three passes of a frame share one scene build
S.cycles.denoiser = "OPENIMAGEDENOISE"
if device == "GPU":
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"; prefs.get_devices()
        for d in prefs.devices: d.use = d.type == "CUDA"
        S.cycles.device = "GPU"
    except Exception as e:
        print("no GPU, using CPU:", e); S.cycles.device = "CPU"
else:
    S.cycles.device = "CPU"

tmp = tempfile.mkdtemp(prefix="valk_")
W, H = R.resolution_x, R.resolution_y

def shot(colours, tag):
    for k, c in {**BLACK, **colours}.items():
        BASE[k].default_value = (*c, 1)
    path = os.path.join(tmp, f"{tag}.exr")
    R.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path)
    px = np.empty(W * H * 4, dtype=np.float32); img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return px.reshape(H, W, 4)[..., :3].astype(np.float64)

def oetf(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055)

def half(x):
    return (x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]) / 4

def write_atlas(Bp, Dp, Ep, Fp, Gp, path):
    """One image per frame, so the page fetches and decodes once. Top to bottom: B, D, then a row with E and F at
    half size, then a row with G at half size (the parts those carry are small or soft). Blender images are bottom-up."""
    hh = H // 2
    rgba = np.zeros((3 * H, W, 4), dtype=np.float32); rgba[..., 3] = 1
    rgba[2 * H:, :, :3] = oetf(Bp / HEADROOM)
    rgba[H:2 * H, :, :3] = oetf(Dp / HEADROOM)
    rgba[hh:H, :W // 2, :3] = oetf(half(Ep) / HEADROOM)
    rgba[hh:H, W // 2:, :3] = oetf(half(Fp) / HEADROOM)
    rgba[:hh, :W // 2, :3] = oetf(half(Gp) / HEADROOM)
    img = bpy.data.images.new("atlas", W, 3 * H, alpha=False, float_buffer=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path; img.file_format = "WEBP" if fmt == "webp" else "JPEG"
    try: img.save(quality=quality)
    except TypeError: img.save()
    bpy.data.images.remove(img)

os.makedirs(out, exist_ok=True)
for f in frames:
    pa = os.path.join(out, f"f{names[f]:04d}.{fmt}")
    if os.path.exists(pa) and not check:
        continue
    S.frame_set(f)
    B = shot({}, "B")
    A = shot({"PAINT": (1, 1, 1)}, "A")
    # one more pass carries three more options, one per colour channel: calipers in red, leather in green, wheels in blue
    A2 = shot({"CALIPER": (1, 0, 0), "SEAT": (0, 1, 0), "RIM": (0, 0, 1)}, "A2")
    A3 = shot({"ENG_COVER": (1, 0, 0), "STEER": (0, 1, 0), "INTERIOR": (0, 0, 1)}, "A3")     # cam covers, steering wheel, cabin trim
    A4 = shot({"CARBON": (1, 0, 0), "PAINT2": (0, 1, 0), "BADGE": (0, 0, 1)}, "A4")           # carbon tint, roof and wing colour, badge
    D = np.maximum(A - B, 0); E = np.maximum(A2 - B, 0); F = np.maximum(A3 - B, 0); G = np.maximum(A4 - B, 0)
    write_atlas(B, D, E, F, G, pa)
    print(f"DONE {f}  B p99 {np.percentile(B, 99):.2f}  A p99 {np.percentile(A, 99):.2f} max {A.max():.1f}", flush=True)
    if check:
        c = np.array([float(v) for v in check.split(",")])
        g2, cb = np.array([0.02, 0.1, 0.4]), np.array([0.02, 0.06, 0.04])
        C = shot({"PAINT": tuple(c), "CALIPER": (0.8, 0.02, 0.02), "SEAT": (0.02, 0.02, 0.03), "RIM": (0.6, 0.6, 0.62), "PAINT2": tuple(g2), "CARBON": tuple(cb)}, "C")
        rebuilt = B + D * c + G[..., 1:2] * g2 + G[..., 0:1] * cb + E[..., 0:1] * np.array([0.8, 0.02, 0.02]) + E[..., 1:2] * np.array([0.02, 0.02, 0.03]) + E[..., 2:3] * np.array([0.6, 0.6, 0.62])
        err = np.abs(rebuilt - C); lum = C.mean(axis=2) > 0.02
        print(f"CHECK {f}: mean abs err {err.mean():.5f}, p99 {np.percentile(err, 99):.5f}, "
              f"relative on lit pixels {(err.mean(axis=2)[lum] / C.mean(axis=2)[lum]).mean() * 100:.2f}%", flush=True)

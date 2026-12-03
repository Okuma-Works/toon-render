"""Choreography: where every part and the camera are at a given frame.

One source of truth for the live Blender file and for headless renders. `register()` installs a
frame-change handler; nothing is keyframed. Parts carry `home`, `nrm`, `grp`, `side` (see prep_car.py /
build_engine.py). Each group has an explode window on the timeline; a part's pose is its home plus
its explode vector times the eased amount for that window.
"""
import bpy, math, random
from mathutils import Vector, Euler, Matrix

FRAMES = 644

# ---- timeline ------------------------------------------------------------------------------------------
# Story: hero -> nose badge -> one full orbit (the page tours the paint colours; roof and wing from behind) -> the body comes apart -> panels rise clear
# -> wheel close-up -> carbon tub -> cockpit -> steering wheel -> the car closes up except the engine cover ->
# the V12 lifts out, comes apart, and the camera visits intake, pistons and crank, exhaust, gearbox -> all returns.
# (start, peak_start, peak_end, end): amount ramps 0->1 between start and peak_start, holds, ramps back to 0.
WINDOWS = {
    "paint":      (170, 212, 392, 424),
    "glass":      (174, 214, 390, 422),
    "badge":      (170, 212, 392, 424),
    "wiper":      (174, 214, 390, 422),
    "lens":       (178, 216, 388, 420),
    "lighthw":    (180, 218, 386, 418),
    "lightliner": (180, 218, 386, 418),
    "tyre":       (176, 214, 392, 422),
    "rim":        (176, 214, 392, 422),
    "disc":       (176, 214, 392, 422),
    "caliper":    (176, 214, 392, 422),
    "far":        (218, 244, 380, 404),      # loose panels rise clear of the wheel, tub, cockpit and steering shots
    "cover":      (170, 212, 606, 632),      # engine cover, its carbon liner and the wing stay off until the engine is back
    "coverfar":   (394, 420, 592, 614),      # ...and slide well clear while the engine is out
    "engine":     (420, 442, 592, 614),      # the whole engine lifts out of the bay
    "enginepart": (438, 464, 570, 594),      # then comes apart
}
STILL = {"carbon", "interior", "seat", "steer"}   # the tub and everything in the cabin stay put
COVER_FAR = (0.0, 1.9, -0.25)                # extra travel for the cover group during the engine chapter

def ease(t):
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)            # smootherstep

def amount(grp, f, delay=0.0):
    if grp in STILL: return 0.0
    a, b, c, d = WINDOWS[grp]
    f = f - delay
    if f <= a or f >= d: return 0.0
    if f < b: return ease((f - a) / (b - a))
    if f <= c: return 1.0
    return 1.0 - ease((f - c) / (d - c))

# ---- explode vectors -----------------------------------------------------------------------------------
DIST = {"paint": 1.55, "glass": 1.5, "numbers": 1.7, "badge": 1.2, "wiper": 1.7, "lens": 1.25, "lighthw": 0.95,
        "lightliner": 0.75, "carbon": 0.85, "interior": 0.5, "seat": 0.85}
WHEEL = {"tyre": 1.55, "rim": 1.0, "disc": 0.55, "caliper": 0.3}

def explode_vector(o):
    """Offset and tilt of a car part at full explode. Deterministic per part name."""
    rnd = random.Random(o.name)
    home = Vector(o["home"]); nrm = Vector(o["nrm"]); grp = o["grp"]
    if grp in WHEEL:
        return Vector((o["side"] * WHEEL[grp], 0, 0)), Euler((0, 0, 0))
    if grp == "glass":
        return Vector((0, -0.1, 2.2)), Euler((0.05, 0, 0))
    if grp in STILL:
        return Vector((0, 0, 0)), Euler((0, 0, 0))
    side = o["side"]
    if grp in ("paint", "carbon"):
        reg = o.get("reg", "MC")
        d = {"FC": (0, -0.95, 0.5), "FS": (side * 0.9, -0.55, 0.3), "MC": (0, -0.12, 1.0), "MS": (side * 1.0, -0.05, 0.28),
             "RC": (0, 0.5, 0.95), "RS": (side * 0.85, 0.55, 0.38), "W": (0, 0.9, 0.7), "FLOOR": (0, 0, 0)}[reg]
        k = {"FC": 1.5, "FS": 1.35, "MC": 2.5, "MS": 1.45, "RC": 2.0, "RS": 1.45, "W": 1.7, "FLOOR": 0}[reg]
        if grp == "carbon": k = k * 0.78 if reg == "RC" else 0.0     # the carbon tub is the chassis: it stays whole, only the bay liner lifts
        v = Vector(d).normalized() * k if k else Vector((0, 0, 0))
        tilt = {"FC": (-0.16, 0, 0), "FS": (-0.06, side * 0.1, side * -0.12), "MC": (0.05, 0, 0), "MS": (0, side * 0.22, 0),
                "RC": (0.16, 0, 0), "RS": (0.06, side * 0.1, side * 0.12), "W": (0.2, 0, 0), "FLOOR": (0, 0, 0)}[reg]
        if grp == "carbon": tilt = tuple(t * 0.4 for t in tilt)
        return v, Euler(tilt)
    # small loose items: outward from the car's spine, nudged along their own facing
    axis = Vector((0, home.y, 0.42))
    r = home - axis
    r.y = home.y * 0.55
    if r.length < 1e-4: r = Vector((0, 0, 1))
    d = (r.normalized() * 0.6 + nrm * 0.4)
    if side == 0: d.x = 0
    d.z = max(d.z, -0.1) + 0.25
    d.normalize()
    v = d * DIST[grp] * rnd.uniform(0.85, 1.15)
    if home.z + v.z < 0.12: v.z = 0.12 - home.z
    return v, Euler((0, 0, 0))

_cache = {}
def part_plan(o):
    p = _cache.get(o.name)
    if p is None:
        rnd = random.Random(o.name + "d")
        if o["grp"] == "enginepart":
            v, rot = Vector(o["ex"]), Euler((0, 0, 0))
        else:
            v, rot = explode_vector(o)
        home = Vector(o["home"])
        # mirrored parts share a delay so left and right move together
        key = o.name[:-2] if o["side"] and o.name[-2:] in ("_L", "_R") else o.name      # mirrored parts move together
        delay = random.Random(key + "d").uniform(0, 12) if o["grp"] not in WHEEL and o["grp"] != "enginepart" else float(o.get("delay", 0))
        p = _cache[o.name] = (home, v, rot, delay)
    return p

LIFTED = {"paint", "glass", "lens", "lighthw", "lightliner", "wiper", "badge"}
SHIFT_X = -0.10                              # frames the car right of centre, leaving the left for the page's text
ENGINE_LIFT = Vector((0, 0.0, 1.38))                         # the assembled engine rises straight out of the bay

# ---- camera path ---------------------------------------------------------------------------------------
# frame: (camera position, look-at point, focal length)
CAM = [
    (1,   (4.3, -6.1, 1.25), (0.0, -0.1, 0.55), 55),         # hero, front three-quarter
    (24,  (1.25, -4.3, 0.95), (0.0, -2.12, 0.46), 70),       # nose badge
    (56,  (6.6, -2.0, 1.0),  (0.0, 0.1, 0.55), 55),          # low along the right side
    (90,  (5.6, 3.4, 1.5),   (0.0, 0.2, 0.58), 50),          # rear three-quarter
    (120, (0.9, 6.6, 2.7),   (0.0, 0.5, 0.70), 50),          # behind and above: roof spine, engine cover, wing
    (150, (-5.6, 3.2, 1.5),  (0.0, 0.2, 0.58), 50),          # round the left side
    (180, (-5.9, -3.4, 1.6), (0.0, -0.1, 0.60), 48),         # front left; the body starts to lift
    (198, (-0.5, -7.6, 3.0), (0.0, 0.0, 0.75), 40),          # across the nose, climbing
    (215, (6.4, -4.6, 4.3),  (0.0, 0.0, 0.85), 34),          # high and wide: the car in pieces
    (252, (4.9, -4.1, 1.15), (2.0, -1.32, 0.40), 60),        # wheel: tyre, rim, disc and caliper in a line
    (284, (4.5, -3.0, 0.72), (1.9, -1.32, 0.37), 70),        # ...closer and lower along the stack
    (310, (4.2, -3.2, 2.4),  (0.0, 0.0, 0.50), 40),          # the carbon tub
    (342, (1.6, -2.3, 1.7),  (0.0, -0.1, 0.62), 32),         # over the cockpit: seats and trim
    (372, (0.62, -0.02, 1.12), (0.23, -0.56, 0.60), 50),     # steering wheel, from over the passenger's shoulder
    (420, (4.6, -1.2, 2.3),  (0.0, 1.0, 1.20), 45),          # swing to the engine bay as the car closes up
    (466, (5.3, -1.0, 2.2),  (0.0, 1.2, 1.95), 40),          # the V12 in pieces above the car
    (492, (1.55, -0.35, 3.0), (0.0, 1.0, 2.45), 60),         # intake and cam covers
    (516, (1.75, -0.25, 1.95), (0.14, 0.95, 1.86), 72),      # pistons, rods and crank
    (540, (2.4, 2.0, 2.15),  (0.68, 1.15, 1.84), 75),        # exhaust headers
    (564, (2.0, 3.6, 2.15),  (0.0, 2.0, 1.74), 60),          # flywheel, clutch and gearbox
    (592, (5.4, 1.6, 1.9),   (0.0, 0.9, 1.50), 42),          # pull back, engine closing up
    (644, (4.6, -5.6, 1.35), (0.0, -0.1, 0.55), 55),         # assembled again
]

def _catmull(p0, p1, p2, p3, t):
    t2, t3 = t * t, t * t * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)

def camera_at(f):
    f = max(CAM[0][0], min(CAM[-1][0], f))
    i = max(j for j in range(len(CAM) - 1) if CAM[j][0] <= f) if f < CAM[-1][0] else len(CAM) - 2
    k0, k1 = CAM[i], CAM[i + 1]
    t = (f - k0[0]) / (k1[0] - k0[0])
    te = t * t * (3 - 2 * t) * 0.5 + t * 0.5                  # half-eased: slows through each viewpoint without stopping dead
    km, kn = CAM[max(i - 1, 0)], CAM[min(i + 2, len(CAM) - 1)]
    out = []
    for idx in (1, 2):
        out.append(_catmull(Vector(km[idx]), Vector(k0[idx]), Vector(k1[idx]), Vector(kn[idx]), te))
    lens = k0[3] + (k1[3] - k0[3]) * (te * te * (3 - 2 * te))
    return out[0], out[1], lens

# Fill lights that exist only for a close-up: name -> ((start, full, full_end, end), watts)
LIGHTS = {"LT_Wheel": ((236, 250, 290, 302), 170.0), "LT_Cockpit": ((326, 344, 384, 398), 60.0)}

# ---- apply ---------------------------------------------------------------------------------------------
def apply(scene, *_):
    f = scene.frame_current
    D = bpy.data
    parts = D.collections.get("Parts")
    if parts:
        for o in parts.objects:
            home, v, rot, delay = part_plan(o)
            if o.get("reg") in ("RC", "W"):
                a = amount("cover", f, delay)
                o.location = home + v * a + Vector(COVER_FAR) * amount("coverfar", f)
            else:
                a = amount(o["grp"], f, delay)
                o.location = home + v * a
                if o["grp"] in LIFTED:
                    o.location += Vector((o["side"] * 0.2, 0, 2.9)) * amount("far", f)
            o.rotation_euler = Euler((rot.x * a, rot.y * a, rot.z * a))
    eng = D.collections.get("EngineParts")
    if eng:
        lift = ENGINE_LIFT * amount("engine", f)
        for o in eng.objects:
            home, v, rot, delay = part_plan(o)
            a = amount("enginepart", f, delay)
            o.location = home + lift + v * a
    for name, ((a, b, c, d), watts) in LIGHTS.items():
        lt = D.objects.get(name)
        if lt:
            k = 0.0 if f <= a or f >= d else ease((f - a) / (b - a)) if f < b else 1.0 if f <= c else 1.0 - ease((f - c) / (d - c))
            lt.data.energy = watts * k
    cam = D.objects.get("CAM"); tgt = D.objects.get("CAM_Target")
    if cam and tgt:
        pos, look, lens = camera_at(f)
        cam.location = pos; tgt.location = look; cam.data.lens = lens; cam.data.shift_x = SHIFT_X
        cam.data.dof.focus_distance = (pos - look).length

def register():
    _cache.clear()
    h = bpy.app.handlers.frame_change_pre
    for fn in list(h):
        if getattr(fn, "__name__", "") == "apply": h.remove(fn)
    h.append(apply)
    bpy.context.scene.frame_start = 1; bpy.context.scene.frame_end = FRAMES

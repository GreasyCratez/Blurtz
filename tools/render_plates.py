"""Optional art bake (Blender 5.x), after python tools/panel_paint.py:

    blender -b -P tools/render_plates.py -- --page BOX|BRAIN|PEAKS|PLAY|FX [--draft]     the panel with its dials
    blender -b -P tools/render_plates.py -- --knobs                                     the three knob film strips
    blender -b -P tools/render_plates.py -- --page BOX --down | --tile                  the keys pressed; the tile
    blender -b -P tools/render_plates.py -- --alive eye1|eye2|lure|arma|armb|mouth|bitsa|bitsb     the creature's patches

Writes tools/chassis/ and build/bake/, which tools/pack.py turns into film strips in tools/chassis/ (checked in; the normal MPC build never runs Blender). Positions come from panel_geom.py in
screen pixels; the camera is orthographic, tilted G.TILT degrees, so the skin needs no anchors. All geometry is
original. A knob is a whole film strip (its pointer casts a shadow); everything alive in the tank is an opaque patch of
the same scene, so light, reflections and contact shadows are right in every frame.
"""
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import panel_geom as G  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DRAFT = "--draft" in ARGS
OUT = TOOLS / "chassis"
WORK = TOOLS.parent / "build" / "bake"
WORK.mkdir(parents=True, exist_ok=True)
T = math.radians(G.TILT)
ST, CT = math.sin(T), math.cos(T)
Z = G.PANEL_Z

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.use_denoising = True
scene.render.use_persistent_data = False
prefs = bpy.context.preferences.addons["cycles"].preferences
for backend in ("OPTIX", "CUDA", "HIP", "METAL"):
    try:
        prefs.compute_device_type = backend
        prefs.refresh_devices()
        if any(dev.type == backend for dev in prefs.devices):
            for dev in prefs.devices:
                dev.use = dev.type == backend
            scene.cycles.device = "GPU"
            break
    except (TypeError, RuntimeError):
        continue
scene.render.resolution_x, scene.render.resolution_y = G.W, G.H
scene.render.resolution_percentage = 100
scene.render.image_settings.color_mode = "RGB"
scene.world = bpy.data.worlds.new("Studio")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.20, 0.21, 0.22, 1)
scene.world.node_tree.nodes["Background"].inputs[1].default_value = 0.62
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.42


def wx(px):
    return (px - G.W / 2.0) / G.PPU


def wy(py, z):
    return ((G.H / 2.0 - py) / G.PPU - z * ST) / CT


def srgb(c):
    return tuple(((v / 255.0) / 12.92) if v / 255.0 <= 0.04045 else (((v / 255.0) + 0.055) / 1.055) ** 2.4 for v in c)


def material(name, color, metal=0.0, rough=0.4, coat=0.0, spec=None, sss=0.0, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    if coat:
        p.inputs["Coat Weight"].default_value = coat
        p.inputs["Coat Roughness"].default_value = 0.08
    if spec is not None:
        p.inputs["Specular IOR Level"].default_value = spec
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.35, 0.9, 0.75)
        p.inputs["Subsurface Scale"].default_value = 0.22
    if emit:
        p.inputs["Emission Color"].default_value = (*color, 1)
        p.inputs["Emission Strength"].default_value = emit
    return m


PANEL = srgb((226, 233, 237))
cream = material("Cream knob", srgb((233, 218, 178)), 0.0, 0.36, 0.25, 0.4)
keymat = material("Key", srgb((250, 238, 208)), 0.0, 0.42, 0.15, 0.4)
blackk = material("Black knob", (0.014, 0.014, 0.016), 0.0, 0.34, 0.25, 0.45)
redk = material("Red knob", srgb((186, 34, 22)), 0.0, 0.34, 0.3, 0.45)
white = material("White line", srgb((250, 248, 240)), 0.0, 0.5)
dark = material("Dark line", srgb((24, 20, 16)), 0.0, 0.5)
rimm = material("Rim", (0.012, 0.013, 0.015), 0.0, 0.26, 0.4)
slot = material("Slot", (0.002, 0.002, 0.003), 0.0, 0.8)
glass = material("Read-out glass", (0.006, 0.007, 0.008), 0.0, 0.16, 0.0, 0.5)
steel = material("Screw", (0.62, 0.64, 0.66), 1.0, 0.34)
base = material("Chassis", (0.010, 0.010, 0.011), 0.0, 0.6)


def projected(m, picture, z):
    """Project a page-sized picture straight down onto the top face at height z; the walls keep the plain colour."""
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (G.PPU / G.W, G.PPU * CT / G.H, 1)
    mp.inputs["Location"].default_value = (0.5, 0.5 + z * ST * G.PPU / G.H, 0)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(str(OUT / picture))
    tex.extension, tex.interpolation = "EXTEND", "Cubic"
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def beech():
    """Light beech: a fine straight figure with short flecks, waxed rather than varnished."""
    m = material("Beech", srgb((206, 164, 112)), 0.0, 0.52, 0.0, 0.3)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (16.0, 0.55, 16.0)
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.inputs["Scale"].default_value = 2.4
    fine.inputs["Detail"].default_value = 7.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.30, (*srgb((184, 138, 88)), 1)
    e[1].position, e[1].color = 0.72, (*srgb((222, 184, 134)), 1)
    nt.links.new(geo.outputs["Position"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], fine.inputs["Vector"])
    nt.links.new(fine.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m


def finish(o, name, mat, bevel=0.0, segments=4):
    o.name = name
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("Rolled edge", "BEVEL")
        mod.width, mod.segments = bevel, segments
        o.modifiers.new("Machined normals", "WEIGHTED_NORMAL").keep_sharp = True
    return o


def box(name, loc, dims, mat, bevel=0.03, segments=4):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object
    o.dimensions = dims
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(o, name, mat, bevel, segments)


def slab(name, x0, y0, x1, y1, z1, h, mat, bevel=0.03, segments=4):
    """A box whose TOP face covers the screen rectangle x0 y0 x1 y1 when its top is at height z1."""
    ya, yb = wy(y0, z1), wy(y1, z1)
    return box(name, (wx((x0 + x1) / 2.0), (ya + yb) / 2.0, z1 - h / 2.0), ((x1 - x0) / G.PPU, ya - yb, h), mat, bevel, segments)


def mesh(name, bm, mat, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for f in me.polygons:
        f.use_smooth = smooth
    o = bpy.data.objects.new(name, me)
    scene.collection.objects.link(o)
    me.materials.append(mat)
    return o


def lathe(name, x, y, z0, profile, mat, seg=96):
    bm = bmesh.new()
    loops = [[bm.verts.new((r * math.cos(i * math.tau / seg), r * math.sin(i * math.tau / seg), z)) for i in range(seg)] for z, r in profile]
    for la, lb in zip(loops, loops[1:]):
        for i in range(seg):
            j = (i + 1) % seg
            bm.faces.new((la[i], la[j], lb[j], lb[i]))
    bm.faces.new(loops[-1])
    bm.faces.new(list(reversed(loops[0])))
    o = mesh(name, bm, mat)
    for f in o.data.polygons:
        f.use_smooth = len(f.vertices) == 4
    o.location = (x, y, z0)
    return o


def ring(name, rect, radius, profile, z, mat):
    """A frame round a rounded screen rectangle: profile is a list of (outwards in px, height over z)."""
    x0, y0, x1, y1 = rect
    pts = []
    for cx, cy, a0 in ((x1 - radius, y0 + radius, -90), (x1 - radius, y1 - radius, 0), (x0 + radius, y1 - radius, 90), (x0 + radius, y0 + radius, 180)):
        for k in range(17):
            a = math.radians(a0 + 90 * k / 16.0)
            pts.append((cx, cy, math.cos(a), math.sin(a)))
    bm = bmesh.new()
    loops = [[bm.verts.new((wx(cx + (radius + d) * nx), wy(cy + (radius + d) * ny, z), z + h)) for cx, cy, nx, ny in pts] for d, h in profile]
    for la, lb in zip(loops, loops[1:]):
        for i in range(len(pts)):
            j = (i + 1) % len(pts)
            bm.faces.new((la[i], lb[i], lb[j], la[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return mesh(name, bm, mat)


def area(name, loc, power, color, size, height, aim=(0, 0, 0.3)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = (Vector(aim) - o.location).to_track_quat("-Z", "Y").to_euler()
    o.data.energy, o.data.color = power, color
    o.data.shape = "RECTANGLE"
    o.data.size, o.data.size_y = size, height
    return o


def camera(width_units):
    bpy.ops.object.camera_add(location=(0, -ST * 40, CT * 40), rotation=(T, 0, 0))
    cam = bpy.context.object
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = width_units
    cam.data.clip_end = 500
    scene.camera = cam


def render(path, samples, patch=None):
    scene.cycles.samples = samples
    if patch:
        x0, y0, x1, y1 = patch
        r = scene.render
        r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x = x0 / G.W, x1 / G.W
        r.border_min_y, r.border_max_y = 1 - y1 / G.H, 1 - y0 / G.H
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


# ---- the knobs -------------------------------------------------------------------------------------------------------
def chicken_head(x, y, turn, body, line):
    """A round foot and a long nose. turn: clockwise from 12 o'clock, in radians."""
    lathe("Foot", x, y, 0, [(0, 0.235), (0.02, 0.245), (0.05, 0.245), (0.075, 0.232), (0.09, 0.20)], body)
    outline = []
    half = [(-0.235, 0.0), (-0.225, 0.055), (-0.19, 0.095), (-0.12, 0.128), (-0.03, 0.138), (0.06, 0.122), (0.15, 0.088), (0.24, 0.060), (0.315, 0.042), (0.345, 0.024), (0.353, 0.0)]
    outline = [(w, a) for a, w in half] + [(-w, a) for a, w in reversed(half[1:-1])]
    bm = bmesh.new()

    def top(a):                                            # the back is highest, the nose slopes down
        return 0.335 - 0.10 * max(0.0, (a + 0.05) / 0.40) ** 1.2
    rings = []
    for k, (grow, zf) in enumerate(((1.06, 0.0), (1.0, 0.25), (0.95, 0.82), (0.90, 0.95), (0.78, 1.0))):
        rings.append([bm.verts.new((w * grow, a * (1 - (1 - grow) * 0.5), 0.07 + (top(a) - 0.07) * zf)) for w, a in outline])
    n = len(outline)
    for la, lb in zip(rings, rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((la[i], la[j], lb[j], lb[i]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    o = mesh("Head", bm, body)
    sub = o.modifiers.new("Moulded", "SUBSURF")
    sub.levels = sub.render_levels = 2
    bm = bmesh.new()
    cells = [(0.035 + 0.275 * k / 8.0) for k in range(9)]
    left = [bm.verts.new((-0.019, a, top(a) + 0.006)) for a in cells]
    right = [bm.verts.new((0.019, a, top(a) + 0.006)) for a in cells]
    for k in range(8):
        bm.faces.new((left[k], right[k], right[k + 1], left[k + 1]))
    p = mesh("Line", bm, line)
    for q in (o, p):
        q.location = (x, y, 0)
        q.rotation_euler = (0, 0, -turn)


def knobs():
    step, cols = 1.30, 10
    n = G.KNOB_FRAMES
    rows = -(-n // cols)
    side = cols * step
    scene.render.resolution_x = scene.render.resolution_y = int(round(side * 100))
    scene.render.film_transparent = True
    scene.render.image_settings.color_mode = "RGBA"
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.is_shadow_catcher = True
    bpy.context.object.data.materials.append(material("Ground", PANEL, 0, 0.6))
    for loc, power, soft in (((-5, 6, 9), 2.5, 14), ((3, -6, 7), 0.7, 40), ((8, 2, 5), 0.5, 30)):      # suns: every knob gets the same light
        bpy.ops.object.light_add(type="SUN", location=loc)
        o = bpy.context.object
        o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        o.data.energy, o.data.angle = power, math.radians(soft)
    camera(side)
    for colour, body, line in (("cream", cream, dark), ("black", blackk, white), ("red", redk, white)):
        made = set(bpy.data.objects)
        for f in range(n):
            cx, cy = (f % cols + 0.5) * step - side / 2, side / 2 - (f // cols + 0.5) * step
            chicken_head(cx, cy / CT, math.radians(-G.SWEEP / 2 + G.SWEEP * f / (n - 1)), body, line)
        render(WORK / ("knobs_%s.png" % colour), 48 if DRAFT else 320)
        for o in set(bpy.data.objects) - made:
            bpy.data.objects.remove(o, do_unlink=True)


# ---- the tank and what lives in it -----------------------------------------------------------------------------------
ZC = Z - 0.86                                                     # the creature's middle is this deep


def spheres(name, balls, mat, voxel=0.02):
    """One smooth skin over a heap of (centre, (rx, ry, rz)) balls."""
    bm = bmesh.new()
    for c, r in balls:
        bmesh.ops.create_icosphere(bm, subdivisions=3 if max(r) > 0.3 else 2, radius=1.0, matrix=Matrix.Translation(c) @ Matrix.Diagonal((*r, 1)))
    o = mesh(name, bm, mat)
    rem = o.modifiers.new("Skin", "REMESH")
    rem.mode, rem.voxel_size, rem.use_smooth_shade = "VOXEL", voxel, True
    sm = o.modifiers.new("Soft", "SMOOTH")
    sm.factor, sm.iterations = 0.5, 9
    return o


def limb(start, turn0, bend, length, r0, r1, z0, z1, n=34):
    """Balls along a curling arm in the picture plane."""
    out, a, p = [], turn0, Vector((start[0], start[1], 0))
    for k in range(n + 1):
        u = k / n
        out.append((Vector((p.x, p.y, z0 + (z1 - z0) * u)), (r0 + (r1 - r0) * u ** 0.8,) * 3))
        a = turn0 + bend * u ** 1.3
        p += Vector((math.cos(a), math.sin(a), 0)) * (length / n)
    return out


def at(px, py, z):
    return (wx(px), wy(py, z), z)


def ball(name, c, r, mat, rot=None, seg=48):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=seg // 2, radius=1, location=c)
    o = bpy.context.object
    o.scale = r if isinstance(r, tuple) else (r, r, r)
    if rot:
        o.rotation_euler = rot
    o.name = name
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o


def tank_shell():
    x0, y0, x1, y1 = G.TANK
    back = Z - G.TANK_DEEP
    water = material("Water", (0.02, 0.10, 0.12), 0, 0.9, 0, 0.0)
    nt = water.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = wy(y1, back), wy(y0, back)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (*srgb((6, 22, 32)), 1), (*srgb((38, 118, 128)), 1)
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Y"], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 0.55
    wa, wb = wx(x0 - 3), wx(x1 + 3)
    ya, yb = wy(y0 - 3, Z), wy(y1 + 3, Z)
    under = Z - 0.29                                               # the walls start under the panel
    mid, deep = (under + back) / 2, under - back
    box("Back", ((wa + wb) / 2, (ya + yb) / 2, back - 0.05), (wb - wa + 0.4, ya - yb + 1.6, 0.1), water, 0)
    for loc, dims in (((wa - 0.05, (ya + yb) / 2, mid), (0.1, ya - yb + 0.2, deep)), ((wb + 0.05, (ya + yb) / 2, mid), (0.1, ya - yb + 0.2, deep)),
                      (((wa + wb) / 2, ya + 0.05, mid), (wb - wa + 0.2, 0.1, deep)), (((wa + wb) / 2, yb - 0.05, mid), (wb - wa + 0.2, 0.1, deep))):
        box("Wall", loc, dims, water, 0)
    rnd = random.Random(7)
    stones = [material("Stone %d" % k, srgb(c), 0, 0.45, 0.2, 0.4) for k, c in enumerate(((196, 178, 146), (126, 138, 140), (222, 208, 182), (92, 104, 112), (170, 128, 98)))]
    for k in range(150):
        r = rnd.uniform(0.05, 0.13)
        zz = rnd.uniform(back + 0.1, Z - 0.14)
        o = ball("Stone", (rnd.uniform(wa + 0.08, wb - 0.08), yb + rnd.uniform(0.0, 0.20), zz), (r * rnd.uniform(0.9, 1.5), r * 0.75, r), rnd.choice(stones), (0, 0, rnd.uniform(-0.4, 0.4)), 20)
    weed = material("Weed", srgb((40, 120, 74)), 0, 0.4, 0.2, 0.4, 0.2)
    for px, tall, lean in ((84, 0.8, 0.25), (104, 0.55, -0.2), (352, 1.2, -0.35), (368, 1.05, 0.10), (330, 0.7, 0.2)):
        pts = limb((wx(px), yb + 0.05), math.radians(90 + 14 * lean * 3), -lean * 1.6, tall, 0.055, 0.032, back + 0.25, back + 0.32, 60)
        spheres("Weed", [(c, (r[0] * 1.5, r[1], r[2] * 0.6)) for c, r in pts], weed, 0.018)
    lamp = area("Tank lamp", ((wa + wb) / 2, ya - 0.12, Z - 0.55), 52, (0.86, 1.0, 0.98), 2.9, 0.7, ((wa + wb) / 2, yb, Z - 0.9))
    lamp.visible_camera = False
    side = area("Tank rim light", (wa + 0.1, (ya + yb) / 2, Z - 1.3), 7, (0.55, 0.85, 1.0), 0.4, 2.6, (wx(224), wy(380, ZC), ZC))
    side.visible_camera = False


def skin_material():
    m = material("Skin", srgb((52, 196, 160)), 0.0, 0.24, 0.55, 0.5, 0.35)
    nt = m.node_tree                                                # lighter towards the belly, deeper at the back
    bsdf = nt.nodes["Principled BSDF"]
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    rng = nt.nodes.new("ShaderNodeMapRange")
    rng.inputs["From Min"].default_value, rng.inputs["From Max"].default_value = ZC - 0.1, ZC + 0.62
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].color, e[1].color = (*srgb((10, 138, 126)), 1), (*srgb((142, 240, 192)), 1)
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], rng.inputs["Value"])
    nt.links.new(rng.outputs["Result"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return m


class Creature:
    """Drawn from its state; draw() replaces what is there."""

    def __init__(self):
        self.skin = skin_material()
        self.white = material("Eye", srgb((248, 246, 236)), 0, 0.08, 0.8, 0.5)
        self.pupil = material("Pupil", (0.004, 0.004, 0.006), 0, 0.06, 0.8, 0.5)
        self.iris = material("Iris", srgb((240, 150, 34)), 0, 0.12, 0.8, 0.5)
        self.inside = material("Mouth inside", srgb((70, 10, 26)), 0, 0.4)
        self.tongue = material("Tongue", srgb((236, 92, 112)), 0, 0.3, 0.4, 0.5, 0.2)
        self.tooth = material("Tooth", srgb((250, 246, 230)), 0, 0.2, 0.4)
        self.lure = material("Lure", srgb((255, 214, 120)), 0, 0.2, 0.0, 0.5, 0.0, 2.2)
        self.off = {"a": material("Spot A", srgb((112, 70, 30)), 0, 0.2, 0.6), "b": material("Spot B", srgb((112, 40, 72)), 0, 0.2, 0.6)}
        self.on = {"a": material("Lit A", srgb((255, 170, 44)), 0, 0.3, 0, 0.5, 0, 1.25), "b": material("Lit B", srgb((255, 84, 150)), 0, 0.3, 0, 0.5, 0, 1.35)}
        self.mine = {}                                              # part of the creature -> (its state, its objects)
        self.s = dict(eye1=0.5, eye2=0.5, lure=0.5, arma=0.5, armb=0.5, mouth=0.0, bitsa=0, bitsb=0)

    def surface(self, px, py):
        """The body's front at a screen point: place and slope (found by walking the line of sight)."""
        for k in range(400):
            z = ZC + 0.75 - k * 0.003
            x, y = wx(px), wy(py, z)
            v = self.inside_body(x, y, z)
            if v <= 1:
                break
        e = 0.01
        n = Vector([self.inside_body(x + e, y, z) - self.inside_body(x - e, y, z), self.inside_body(x, y + e, z) - self.inside_body(x, y - e, z),
                    self.inside_body(x, y, z + e) - self.inside_body(x, y, z - e)]).normalized()
        return Vector((x, y, z)), n

    def inside_body(self, x, y, z):
        return min(sum(((p - c) / r) ** 2 for p, c, r in zip((x, y, z), cen, rad)) for cen, rad in self.body)

    def draw(self, **new):
        """Only the parts whose state changed are built again."""
        self.s.update(new)
        s = self.s
        for part, keys in (("body", ("eye1", "eye2", "arma", "armb")), ("lure", ("lure",)), ("mouth", ("mouth",)), ("spots", ("bitsa", "bitsb"))):
            state = tuple(s[k] for k in keys)
            old = self.mine.get(part, (None, ()))
            if old[0] == state:
                continue
            for o in old[1]:
                bpy.data.objects.remove(o, do_unlink=True)
            had = set(bpy.data.objects)
            getattr(self, "draw_" + part)(s)
            self.mine[part] = (state, list(set(bpy.data.objects) - had))

    def draw_body(self, s):
        cx, cy = wx(G.BODY[0]), wy(G.BODY[1], ZC)
        self.body = [((cx, cy + 0.10, ZC), (0.80, 0.86, 0.62)), ((cx, cy - 0.32, ZC + 0.02), (0.93, 0.56, 0.66))]
        balls = [(Vector(c), r) for c, r in self.body]
        for k in range(5):                                          # stubby feet
            balls.append((Vector((cx + (k - 2) * 0.38, cy - 0.80, ZC + 0.22 - 0.07 * abs(k - 2))), (0.17, 0.13, 0.20)))
        for side, key in ((-1, "arma"), (1, "armb")):
            t = s[key] * 2 - 1
            straight = 1 - abs(t)
            heading = math.pi if side < 0 else 0.0
            balls += limb((cx + side * 0.80, cy - 0.12), heading, -side * t * 2.3 * -1 if side > 0 else -t * 2.3, 1.02 - 0.42 * straight, 0.17, 0.062, ZC + 0.12, ZC + 0.36)
        eyes = []
        for side, key, ex in ((-1, "eye1", G.EYE_X[0]), (1, "eye2", G.EYE_X[1])):
            v = s[key]
            up = max(0.0, (v * 23 - 1) / 22.0) if v > 0 else 0.0
            py = G.EYE_Y[0] + (G.EYE_Y[1] - G.EYE_Y[0]) * up
            ze = ZC + 0.16
            top = Vector(at(ex, py, ze))
            foot = Vector((cx + side * 0.52, cy + 0.62, ZC + 0.04))
            for k in range(31):
                u = k / 30.0
                m1, m2 = foot + Vector((side * 0.06, 0.30, 0.03)), top - Vector((0, 0.30 + 0.35 * up, 0.0))      # the root never moves
                c = foot * (1 - u) ** 3 + m1 * 3 * u * (1 - u) ** 2 + m2 * 3 * u * u * (1 - u) + top * u ** 3
                balls.append((c, (0.26 - 0.17 * min(1.0, u * 1.9) + 0.02 * u,) * 3))
            eyes.append((side, v, up, top))
        spheres("Creature", balls, self.skin, 0.021)
        for side, v, up, top in eyes:
            r = 0.285
            c = top + Vector((0, 0.03, 0.05))
            ball("Eye", c, r, self.white)
            look = Vector((-side * 0.20, -0.16 + 0.10 * up, 1)).normalized()
            rot = look.to_track_quat("Z", "Y").to_euler()
            ball("Iris", c + look * (r * 0.60), (r * 0.62, r * 0.62, r * 0.46), self.iris, rot)
            ball("Pupil", c + look * (r * 0.73), (r * 0.42, r * 0.42, r * 0.38), self.pupil, rot)
            ball("Glint", c + look * (r * 1.04) + Vector((-0.055, 0.065, 0)), 0.026, self.white)
            shut = 1.0 if v == 0 else 0.62 - 0.62 * up ** 0.6       # the lids: shut asleep, wide open at the top
            for upper in (1, -1):
                bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=r * 1.13, location=c)
                lid = bpy.context.object
                bm = bmesh.new()
                bm.from_mesh(lid.data)
                bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, 0), plane_no=(0, 1, 0), clear_inner=True)
                bm.to_mesh(lid.data)
                bm.free()
                open_ = 78 if upper > 0 else 62                     # degrees away from the middle when open
                a = math.radians(open_ * (1 - shut) + (6 if upper > 0 else -4) * shut - (0 if upper > 0 else 0))
                lid.rotation_euler = (-a, 0, 0) if upper > 0 else (math.pi + a, 0, 0)
                sol = lid.modifiers.new("Thick", "SOLIDIFY")
                sol.thickness = 0.035
                bpy.ops.object.shade_smooth()
                lid.data.materials.append(self.skin)

    def draw_lure(self, s):
        cx, cy = wx(G.BODY[0]), wy(G.BODY[1], ZC)
        # the lure: a thin feeler from the forehead with a light on it, swinging with the held value
        t = s["lure"] * 2 - 1
        pts = limb((cx, cy + 0.86), math.radians(90) + t * 0.05, -t * 0.42, 1.12, 0.055, 0.022, ZC + 0.02, ZC + 0.30, 40)
        spheres("Feeler", pts, self.skin, 0.014)
        ball("Lure", pts[-1][0] + Vector((0, 0.05, 0)), 0.095, self.lure)

    def draw_mouth(self, s):
        p, n = self.surface(224, 362)
        o = s["mouth"]
        frame = n.to_track_quat("Z", "Y").to_matrix().to_4x4()
        put = Matrix.Translation(p) @ frame @ (Matrix.Rotation(math.pi, 4, "Z") if (frame @ Vector((0, 1, 0))).y < 0 else Matrix.Identity(4))
        w, h = 0.30 + 0.05 * math.sin(math.pi * o), 0.012 + 0.265 * o
        hole = ball("Mouth", (0, 0, 0), (1, 1, 1), self.inside)
        hole.matrix_world = put @ Matrix.Translation((0, 0, -0.005)) @ Matrix.Diagonal((w, h, 0.05, 1))
        lips = []
        for k in range(72):
            a = math.tau * k / 72
            sag = -0.10 * (1 - o) * (1 - math.cos(a) ** 2) + 0.05 * (1 - o)        # closed, it smiles
            lips.append((put @ Vector((w * 1.04 * math.cos(a), (h + 0.015) * math.sin(a) + sag, 0.012 - 0.12 * (w * math.cos(a)) ** 2 * 1.6)), (0.043, 0.043, 0.043)))
        spheres("Lips", lips, self.skin, 0.014)
        if o < 0.12:
            hole.matrix_world = put @ Matrix.Translation((0, -0.05, -0.02)) @ Matrix.Diagonal((w * 0.8, 0.01, 0.03, 1))
        else:
            tongue = ball("Tongue", (0, 0, 0), (1, 1, 1), self.tongue)
            tongue.matrix_world = put @ Matrix.Translation((0, -h * 0.55, 0.012)) @ Matrix.Diagonal((w * 0.62, h * 0.36, 0.055, 1))
            for q in (-1, 1):
                tooth = box("Tooth", (0, 0, 0), (0.085, min(0.10, h * 0.55), 0.04), self.tooth, 0.015)
                tooth.matrix_world = put @ Matrix.Translation((q * 0.055, h * 0.80, 0.030))

    def draw_spots(self, s):
        for row, key in enumerate(("bitsa", "bitsb")):
            for k, px in enumerate(G.BIT_X):
                q, n = self.surface(px, G.BIT_Y[row])
                lit = (s[key] >> (3 - k)) & 1
                spot = ball("Spot", (0, 0, 0), (1, 1, 1), (self.on if lit else self.off)["ab"[row]], None, 32)
                spot.matrix_world = Matrix.Translation(q) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((0.088, 0.088, 0.035, 1))


def key_cap(rect, down):
    x0, y0, x1, y1 = rect
    slab("Key well", x0 - 4, y0 - 4, x1 + 4, y1 + 4, Z + 0.004, 0.02, slot, 0.02)
    slab("Key", x0, y0, x1, y1, Z + (0.05 if down else 0.15), 0.2, keymat, 0.045, 6)


def instrument(page):
    slab("Chassis", -120, -120, G.W + 120, G.H + 160, 0.10 - (1.5 if page == "BOX" else 0), 0.4, base, 0)
    panel_m = projected(material("Panel", PANEL, 0.0, 0.56, 0.0, 0.25), "print_%s.png" % page.lower(), Z)
    X0, X1, Y0, Y1 = G.CHEEK - 2, G.W - G.CHEEK + 2, -60, G.H + 90
    if page == "BOX":
        x0, y0, x1, y1 = G.TANK
        x0, y0, x1, y1 = x0 - 2, y0 - 2, x1 + 2, y1 + 2
        for r in ((X0, Y0, X1, y0), (X0, y1, X1, Y1), (X0, y0, x0, y1), (x1, y0, X1, y1)):
            slab("Panel", *r, Z, 0.30, panel_m, 0)
        w = G.RIM
        ring("Rim", G.TANK, G.TANK_R, [(0, -0.30), (0, 0.06), (1.5, 0.10), (4, 0.125), (w - 5, 0.125), (w - 2, 0.10), (w, 0.05), (w, -0.02)], Z, rimm)
        for k in G.KEYS.values():
            key_cap(k, "--down" in ARGS)
        tank_shell()
    else:
        slab("Panel", X0, Y0, X1, Y1, Z, 0.30, panel_m, 0.02, 3)
    wood = beech()
    slab("Cheek L", -80, -90, G.CHEEK, G.H + 140, Z + 0.34, 0.9, wood, 0.06, 8)
    slab("Cheek R", G.W - G.CHEEK, -90, G.W + 80, G.H + 140, Z + 0.34, 0.9, wood, 0.06, 8)
    for i, cell in G.cells(page):
        x0, y0, x1, y1 = G.parts(cell)["window"]
        slab("Well", x0 - 2, y0 - 2, x1 + 2, y1 + 2, Z + 0.004, 0.02, slot, 0)
        slab("Glass", x0, y0, x1, y1, Z + 0.012, 0.02, glass, 0)
        ring("Glass rim", (x0, y0, x1, y1), 5, [(0, 0.0), (0, 0.035), (1, 0.045), (3, 0.045), (4, 0.03), (4, -0.01)], Z, rimm)
    for px in (50, G.W - 50):
        x, y = wx(px), wy(G.HEADER_Y, Z)
        lathe("Screw", x, y, Z, [(0, 0.075), (0.02, 0.075), (0.035, 0.06), (0.04, 0.037), (0.04, 0.0075)], steel, 48)
        box("Screw slot", (x, y, Z + 0.04), (0.11, 0.0165, 0.02), slot, 0)
    area("Key softbox", (-8, 6, 15), 700, (1.0, 0.98, 0.95), 9, 6)
    area("Front fill", (2, -12, 9), 280, (1.0, 0.99, 0.98), 14, 4)
    area("Right edge", (12, 2, 7), 220, (0.92, 0.96, 1.0), 4, 8)
    area("Back strip", (0, 10, 7), 200, (1.0, 0.97, 0.92), 13, 1.2)
    camera(G.W / G.PPU)


if "--knobs" in ARGS:
    knobs()
elif "--page" in ARGS:
    page = ARGS[ARGS.index("--page") + 1]
    instrument(page)
    if page == "BOX":
        awake = "--awake" in ARGS
        Creature().draw(**(dict(eye1=0.55, eye2=0.9, lure=0.8, arma=0.9, armb=0.2, mouth=0.7, bitsa=5, bitsb=6) if awake else {}))
    name = ("draft_" if DRAFT else "plate_") + page.lower() + ("_awake" if "--awake" in ARGS else "_down" if "--down" in ARGS else "") + ".png"
    render((WORK if DRAFT or "--down" in ARGS else OUT) / name, 40 if DRAFT else 300, G.KEY_PATCH if "--down" in ARGS else None)
elif "--tile" in ARGS:                                             # the Sounds mode tile: both eyes, far apart
    G.EYE_X, G.EYE_Y = (108, 340), (292, 150)
    instrument("BOX")
    Creature().draw(eye1=0.86, eye2=1.0, lure=0.5)
    scene.render.resolution_percentage = 250
    render(OUT / "tile.png", 40 if DRAFT else 300, (62, 112, 386, 244))
elif "--alive" in ARGS:
    part = ARGS[ARGS.index("--alive") + 1]
    n = {"eye1": 24, "eye2": 24, "mouth": 10}.get(part, 16)
    instrument("BOX")
    c = Creature()
    for f in range(n):
        c.draw(**{part: f if part.startswith("bits") else f / (n - 1.0)})
        render(WORK / ("%s_%02d.png" % (part, f)), 32 if DRAFT else 200, G.PATCH[part])

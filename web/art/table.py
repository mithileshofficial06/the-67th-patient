"""Everything that lies on the drape, path-traced in Blender and seen from straight above. 1 unit is 1 centimetre.

    blender -b --python table.py -- <out folder> [names, comma separated] [samples]
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy

args = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(args[0]).resolve()
ONLY = args[1].split(",") if len(args) > 1 and args[1] != "all" else None
SAMPLES = int(args[2]) if len(args) > 2 else 160
STUDIO = Path(bpy.utils.resource_path("LOCAL")) / "datafiles/studiolights/world/interior.exr"


def material(name, colour, rough=0.4, metal=0.0, coat=0.0, soft=0.0, bump=0.0, bump_size=40.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nodes, links = m.node_tree.nodes, m.node_tree.links
    b = nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*colour, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.12
    b.inputs["Subsurface Weight"].default_value = soft
    b.inputs["Subsurface Radius"].default_value = (0.12, 0.10, 0.09)
    if bump:
        noise, bumped, where = nodes.new("ShaderNodeTexNoise"), nodes.new("ShaderNodeBump"), nodes.new("ShaderNodeTexCoord")
        noise.inputs["Scale"].default_value = bump_size
        noise.inputs["Detail"].default_value = 3
        bumped.inputs["Strength"].default_value = bump
        bumped.inputs["Distance"].default_value = 0.01
        links.new(where.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bumped.inputs["Height"])
        links.new(bumped.outputs["Normal"], b.inputs["Normal"])
    return m


def add(mesh, name, *materials, smooth=True):
    thing = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(thing)
    for m in materials:
        mesh.materials.append(m)
    if smooth:
        for face in mesh.polygons:
            face.use_smooth = True
    return thing


def lathe(profile, name, m, at=(0, 0, 0), steps=96):
    """Turns a profile of (radius, height) around the upright axis."""
    bm = bmesh.new()
    rings = [[bm.verts.new((r * math.cos(2 * math.pi * s / steps), r * math.sin(2 * math.pi * s / steps), z)) for s in range(steps)] for r, z in profile]
    for a, b in zip(rings, rings[1:]):
        for s in range(steps):
            bm.faces.new((a[s], a[(s + 1) % steps], b[(s + 1) % steps], b[s]))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    thing = add(mesh, name, m)
    thing.location = at
    return thing


def band(plastic, stud):
    """A hospital wristband, laid out flat: a wide part to print on, a press stud on one end, holes on the other."""
    long, wide, strap, body = 13.5, 1.75, 0.72, 10.6
    right = [(-body, wide), (body, wide)]
    for n in range(1, 13):      # the shoulder where the wide part becomes the strap
        t = n / 12
        right.append((body + 0.95 * t, wide - (wide - strap) * (t * t * (3 - 2 * t))))
    end = [(long - strap + strap * math.sin(a), strap * math.cos(a)) for a in [math.pi / 2 * n / 14 for n in range(15)]]
    half = right + end                                          # the upper edge, from the left body corner to the right tip
    left = [(-x, y) for x, y in reversed(half[1:])]
    upper = left + half[1:]
    outline = upper + [(x, -y) for x, y in reversed(upper[1:-1])]
    curve = bpy.data.curves.new("band", "CURVE")
    curve.dimensions, curve.fill_mode, curve.extrude, curve.bevel_depth, curve.bevel_resolution = "2D", "BOTH", 0.018, 0.022, 3
    shapes = [outline] + [[(12.98 - n * 0.36 + 0.095 * math.cos(a), 0.095 * math.sin(a)) for a in [2 * math.pi * k / 20 for k in range(20)]] for n in range(5)]
    for shape in shapes:
        spline = curve.splines.new("POLY")
        spline.points.add(len(shape) - 1)
        for point, (x, y) in zip(spline.points, shape):
            point.co = (x, y, 0, 1)
        spline.use_cyclic_u = True
    thing = bpy.data.objects.new("band", curve)
    bpy.context.collection.objects.link(thing)
    mesh = bpy.data.meshes.new_from_object(thing.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(thing)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    for n in range(1, 220):      # slices, so that it can bend
        x = -long + 2 * long * n / 220
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    for v in bm.verts:           # it was rolled up in a box, so its ends still lift a little
        x = v.co.x / long
        v.co.z += 0.36 + 0.42 * max(0, abs(x) - 0.70) ** 1.6 * 7 + 0.20 * math.sin(x * 8.4 + 0.9) + 0.09 * math.sin(x * 17 + 2)
    bm.to_mesh(mesh)
    add(mesh, "band", plastic)
    lathe([(0.50, 0.0), (0.52, 0.10), (0.49, 0.17), (0.40, 0.20), (0.36, 0.17), (0.30, 0.16), (0.27, 0.22), (0.20, 0.27), (0.08, 0.29)], "stud", stud, at=(-12.75, 0, 0.36))


def needle(steel):
    """A curved suture needle: round and sharp at one end, with a hole for the thread in the other."""
    curve = bpy.data.curves.new("needle", "CURVE")
    curve.dimensions, curve.bevel_depth, curve.bevel_resolution = "3D", 0.085, 10
    spline = curve.splines.new("NURBS")
    count = 40
    spline.points.add(count - 1)
    for n, point in enumerate(spline.points):
        t = n / (count - 1)
        a = math.radians(205 - 168 * t)
        point.co = (1.9 * math.cos(a), 1.9 * math.sin(a), 0.12 + 0.10 * math.sin(math.pi * t), 1)
        point.radius = 1.0 if t < 0.66 else max(0.03, 1 - ((t - 0.66) / 0.34) ** 1.5)
    spline.use_endpoint_u, spline.order_u = True, 4
    curve.materials.append(steel)
    thing = bpy.data.objects.new("needle", curve)
    bpy.context.collection.objects.link(thing)


def stud_open(steel, _):
    lathe([(0.62, 0.0), (0.66, 0.05), (0.64, 0.12), (0.56, 0.16), (0.47, 0.15), (0.42, 0.10), (0.36, 0.06), (0.30, 0.06), (0.28, 0.13), (0.23, 0.15), (0.19, 0.12), (0.17, 0.02), (0.05, 0.01)], "open", steel)


def stud_shut(steel, enamel):
    lathe([(0.70, 0.0), (0.74, 0.05), (0.72, 0.11), (0.66, 0.14)], "rim", steel)
    lathe([(0.67, 0.10), (0.665, 0.16), (0.61, 0.215), (0.48, 0.265), (0.30, 0.295), (0.10, 0.305)], "cap", enamel)


def dish(steel):
    """A steel kidney dish."""
    def ring(grow, z, count=160):
        points = []
        for n in range(count):
            t = 2 * math.pi * n / count
            x, y = (9.4 + grow) * math.copysign(abs(math.cos(t)) ** 0.86, math.cos(t)), (4.1 + grow) * math.copysign(abs(math.sin(t)) ** 0.92, math.sin(t))
            r = 10.5
            points.append(((r + y) * math.sin(x / r), (r + y) * math.cos(x / r) - r + 1.6, z))
        return points
    levels = [(0.30, 3.05), (0.42, 3.18), (0.36, 3.32), (0.18, 3.36), (0.02, 3.28), (-0.10, 3.0), (-0.45, 1.4), (-0.75, 0.55), (-1.05, 0.22), (-1.5, 0.09), (-2.2, 0.05), (-3.2, 0.05)]
    bm = bmesh.new()
    rings = [[bm.verts.new(p) for p in ring(*level)] for level in levels]
    for a, b in zip(rings, rings[1:]):
        for s in range(len(a)):
            bm.faces.new((a[s], a[(s + 1) % len(a)], b[(s + 1) % len(a)], b[s]))
    bmesh.ops.triangle_fill(bm, edges=[e for e in bm.edges if all(v in rings[-1] for v in e.verts)], use_beauty=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("dish")
    bm.to_mesh(mesh)
    thing = add(mesh, "dish", steel)
    thing.modifiers.new("thick", "SOLIDIFY").thickness = 0.07


def scene(width, height, across):
    """A camera straight above, a surgical lamp at the top left, and a cloth that only catches shadows."""
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for device in prefs.devices:
        device.use = device.type == "OPTIX"
    s.cycles.device, s.cycles.samples, s.cycles.use_denoising, s.cycles.denoiser = "GPU", SAMPLES, True, "OPENIMAGEDENOISE"
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = width, height, 100
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.55
    s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
    world = bpy.data.worlds.new("room")
    s.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    picture = nodes.new("ShaderNodeTexEnvironment")
    picture.image = bpy.data.images.load(str(STUDIO))
    links.new(picture.outputs["Color"], nodes["Background"].inputs["Color"])
    nodes["Background"].inputs["Strength"].default_value = 0.55
    lamp = bpy.data.lights.new("lamp", "AREA")
    lamp.shape, lamp.size, lamp.energy, lamp.color = "DISK", 30, 30000, (1.0, 0.985, 0.96)
    light = bpy.data.objects.new("lamp", lamp)
    light.location = (-46, 52, 62)
    light.rotation_euler = (-light.location).to_track_quat("-Z", "Y").to_euler()
    strip = bpy.data.lights.new("strip", "AREA")      # a long window overhead, so that plastic and steel shine a little
    strip.shape, strip.size, strip.size_y, strip.energy = "RECTANGLE", 5, 60, 5200
    window = bpy.data.objects.new("strip", strip)
    window.location, window.rotation_euler = (16, 0, 74), (0, math.atan2(16, 74), 0)
    bpy.context.collection.objects.link(window)
    camera = bpy.data.cameras.new("camera")
    camera.type, camera.ortho_scale = "ORTHO", across
    eye = bpy.data.objects.new("camera", camera)
    eye.location = (0, 0, 60)
    bpy.context.collection.objects.link(light)
    bpy.context.collection.objects.link(eye)
    s.camera = eye
    bpy.ops.mesh.primitive_plane_add(size=200)
    cloth = bpy.context.object
    cloth.is_shadow_catcher = True
    cloth.data.materials.append(material("cloth", (0.010, 0.10, 0.075), rough=0.9))


STEEL = dict(colour=(0.62, 0.64, 0.65), rough=0.16, metal=1.0)
THINGS = {      # name: (what to build, width, height in pixels, centimetres across)
    "band-white": (lambda: band(material("vinyl", (0.90, 0.91, 0.90), 0.30, coat=0.35, soft=0.2, bump=0.12, bump_size=9), material("clasp", (0.88, 0.89, 0.88), 0.28, coat=0.4)), 2800, 520, 28.6),
    "band-pink": (lambda: band(material("vinyl", (0.97, 0.014, 0.20), 0.30, coat=0.35, bump=0.12, bump_size=9), material("clasp", (0.88, 0.89, 0.88), 0.28, coat=0.4)), 2800, 520, 28.6),
    "needle": (lambda: needle(material("steel", **STEEL)), 900, 900, 4.8),
    "stud-open": (lambda: stud_open(material("steel", **STEEL), None), 300, 300, 1.9),
    "stud-shut": (lambda: stud_shut(material("steel", **STEEL), material("enamel", (0.97, 0.014, 0.20), 0.18, coat=0.7)), 300, 300, 1.9),
    "dish": (lambda: dish(material("steel", (0.60, 0.62, 0.63), 0.24, 1.0, bump=0.05, bump_size=2.5)), 1800, 1280, 32),
}

for name, (build, width, height, across) in THINGS.items():
    if ONLY and name not in ONLY:
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene(width, height, across)
    build()
    bpy.context.scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name, flush=True)

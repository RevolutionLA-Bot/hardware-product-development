"""Photorealistic product render of enclosure STL files with headless Blender (no AI image service needed).

Usage:
  blender.exe -b -P render_product.py -- <out.png> [--quick] [--mirror] [--exposure=-0.4] <a.stl> [b.stl ...]
  --quick      48 samples / 800x600 for exposure checks (20 s); default 160 samples / 1600x1200
  --mirror     camera from the opposite side (shows the other walls)
  STL is assumed to be in mm. The script recentres the camera on the mesh bounding box.

Gotchas learned the hard way (spy-cam, 2026-11-29):
  * Blender light power is in watts with inverse-square falloff: a 5 cm-wide scene lit by 1 W at 4 cm is
    overexposed ~20x and a 0.035-albedo black plastic renders WHITE. Keep area lights ~0.01-0.06 W here.
  * STL import pre-creates one material slot that is OBJECT-linked: clear slots, set slot.link='DATA',
    then assign, or the material silently does nothing.
  * Scale the imported object by 0.001 (mm -> m) on the object itself; a scaled parent does not propagate
    because of matrix_parent_inverse.
  * read_factory_settings(use_empty=True) can still leave a default Cube: delete all objects explicitly.
  * Aim camera/lights with TRACK_TO constraints instead of guessing Euler angles.
"""
import bpy, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
QUICK = "--quick" in argv
MIRROR = "--mirror" in argv
EXPOSURE = -0.4
for a in argv:
    if a.startswith("--exposure="):
        EXPOSURE = float(a.split("=")[1])
pos = [a for a in argv if not a.startswith("--")]
OUT, STLS = pos[0], pos[1:]

bpy.ops.wm.read_factory_settings(use_empty=True)
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
scene = bpy.context.scene


def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


black, b = principled("MatteBlackPLA")
b.inputs["Base Color"].default_value = (0.030, 0.030, 0.033, 1)
b.inputs["Roughness"].default_value = 0.55
b.inputs["Specular IOR Level"].default_value = 0.4
noise = black.node_tree.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 900
bump = black.node_tree.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.08
black.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
black.node_tree.links.new(bump.outputs["Normal"], b.inputs["Normal"])

objs = []
for path in STLS:
    bpy.ops.wm.stl_import(filepath=path)
    ob = bpy.context.selected_objects[0]
    ob.scale = (0.001, 0.001, 0.001)
    ob.data.materials.clear()
    ob.data.materials.append(black)
    for slot in ob.material_slots:
        slot.link = 'DATA'
        slot.material = black
    for poly in ob.data.polygons:
        poly.material_index = 0
    objs.append(ob)

bpy.context.view_layer.update()
lo = Vector((min(min((ob.matrix_world @ Vector(c))[i] for c in ob.bound_box) for ob in objs) for i in range(3)))
hi = Vector((max(max((ob.matrix_world @ Vector(c))[i] for c in ob.bound_box) for ob in objs) for i in range(3)))
centre = (lo + hi) / 2
size = max((hi - lo).x, (hi - lo).y, (hi - lo).z)
print("BBOX", tuple(round(v, 4) for v in lo), tuple(round(v, 4) for v in hi))

grey, g = principled("StudioGrey")
g.inputs["Base Color"].default_value = (0.55, 0.55, 0.57, 1)
g.inputs["Roughness"].default_value = 0.4
bpy.ops.mesh.primitive_plane_add(size=size * 60, location=(centre.x, centre.y, lo.z))
bpy.context.selected_objects[0].data.materials.append(grey)

target = bpy.data.objects.new("Target", None)
scene.collection.objects.link(target)
target.location = (centre.x, centre.y, lo.z + (hi.z - lo.z) * 0.45)


def Y(y):
    return 2 * centre.y - y if MIRROR else y


cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam.location = (centre.x + 2.5 * size, Y(centre.y - 3.1 * size), lo.z + 2.3 * size)
cam_data.lens = 85
scene.camera = cam
tt = cam.constraints.new('TRACK_TO')
tt.target = target
tt.track_axis = 'TRACK_NEGATIVE_Z'
tt.up_axis = 'UP_Y'


def area(name, energy, sx, loc, sy=None):
    L = bpy.data.lights.new(name, 'AREA')
    L.energy = energy * (size / 0.05) ** 2          # scale power with scene size so exposure stays sane
    L.size = sx * size / 0.05
    if sy:
        L.shape = 'RECTANGLE'
        L.size_y = sy * size / 0.05
    o = bpy.data.objects.new(name, L)
    scene.collection.objects.link(o)
    o.location = (loc[0], Y(loc[1]), loc[2])
    c = o.constraints.new('TRACK_TO')
    c.target = target
    c.track_axis = 'TRACK_NEGATIVE_Z'
    c.up_axis = 'UP_Y'


s = size / 0.05
area("Key", 0.045, 0.06, (centre.x - 0.019 * s, centre.y - 0.068 * s, lo.z + 0.064 * s))
area("Fill", 0.016, 0.10, (centre.x + 0.066 * s, centre.y - 0.033 * s, lo.z + 0.019 * s))
area("RimL", 0.060, 0.015, (centre.x - 0.059 * s, centre.y + 0.042 * s, lo.z + 0.034 * s), 0.08)
area("RimR", 0.050, 0.015, (centre.x + 0.071 * s, centre.y + 0.047 * s, lo.z + 0.029 * s), 0.08)

w = bpy.data.worlds.new("W")
scene.world = w
w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.55, 0.56, 0.58, 1)
bg.inputs["Strength"].default_value = 1.0

scene.render.engine = 'CYCLES'
scene.cycles.samples = 48 if QUICK else 160
scene.cycles.use_denoising = True
scene.render.resolution_x = 800 if QUICK else 1600
scene.render.resolution_y = 600 if QUICK else 1200
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
scene.view_settings.exposure = EXPOSURE
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)

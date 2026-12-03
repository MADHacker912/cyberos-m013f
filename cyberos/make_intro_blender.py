import math
import os
import bpy

OUT_DIR = "/home/obito/m013f-cyberdeck/cyberos/intro_frames"
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 8
scene.cycles.use_denoising = False
scene.cycles.max_bounces = 2

scene.render.resolution_x = 360
scene.render.resolution_y = 670
scene.render.resolution_percentage = 100
scene.frame_start = 1
scene.frame_end = 36
scene.render.fps = 24
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(OUT_DIR, "frame_")

world = bpy.data.worlds.new("CyberWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.008, 0.012, 0.025, 1.0)
    bg.inputs[1].default_value = 1.0


def make_emissive(name, rgba, strength=4.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    em = nodes.new("ShaderNodeEmission")
    em.inputs[0].default_value = rgba
    em.inputs[1].default_value = strength
    mat.node_tree.links.new(em.outputs[0], out.inputs[0])
    return mat


mat_cyan = make_emissive("CyanNeon", (0.0, 0.94, 1.0, 1.0), 5.0)
mat_mag = make_emissive("MagNeon", (1.0, 0.0, 0.33, 1.0), 5.0)
mat_grn = make_emissive("GrnNeon", (0.22, 1.0, 0.08, 1.0), 4.5)

# Camera
cam_data = bpy.data.cameras.new("Cam")
cam_obj = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj
cam_obj.location = (0, -7.5, 0)
cam_obj.rotation_euler = (math.radians(90), 0, 0)

# Outer octagonal neon ring
bpy.ops.mesh.primitive_circle_add(vertices=8, radius=1.7, location=(0, 0, 0.5))
ring = bpy.context.active_object
ring.rotation_euler = (math.radians(90), math.radians(22.5), 0)
bpy.ops.object.convert(target="CURVE")
ring.data.bevel_depth = 0.055
ring.data.materials.append(mat_cyan)

# Inner diamond chip
bpy.ops.mesh.primitive_circle_add(vertices=4, radius=1.05, location=(0, 0, 0.5))
chip = bpy.context.active_object
chip.rotation_euler = (math.radians(90), 0, 0)
bpy.ops.object.convert(target="CURVE")
chip.data.bevel_depth = 0.055
chip.data.materials.append(mat_mag)

# 3D Extruded "CK" Core Emblem
bpy.ops.object.text_add(location=(0, -0.05, 0.25))
ck = bpy.context.active_object
ck.data.body = "C//K"
ck.data.align_x = "CENTER"
ck.data.size = 0.72
ck.data.extrude = 0.08
ck.rotation_euler = (math.radians(90), 0, 0)
ck.data.materials.append(mat_grn)

# 3D Text: CYBEROS // KALI
bpy.ops.object.text_add(location=(0, 0, -1.65))
title = bpy.context.active_object
title.data.body = "CYBEROS // KALI"
title.data.align_x = "CENTER"
title.data.size = 0.34
title.data.extrude = 0.04
title.rotation_euler = (math.radians(90), 0, 0)
title.data.materials.append(mat_cyan)

# Keyframe smooth 3D spin & zoom animation
for obj, z0, z1, rot0, rot1 in [
    (ring, 0.5, 0.5, -math.pi, 0),
    (chip, 0.5, 0.5, math.pi, 0),
    (ck, 0.25, 0.25, math.radians(-180), 0),
]:
    obj.scale = (0.05, 0.05, 0.05)
    obj.rotation_euler[2] = rot0
    obj.keyframe_insert(data_path="scale", frame=1)
    obj.keyframe_insert(data_path="rotation_euler", frame=1)

    obj.scale = (1.0, 1.0, 1.0)
    obj.rotation_euler[2] = rot1
    obj.keyframe_insert(data_path="scale", frame=24)
    obj.keyframe_insert(data_path="rotation_euler", frame=24)

    obj.scale = (1.04, 1.04, 1.04)
    obj.keyframe_insert(data_path="scale", frame=36)

title.scale = (0.01, 0.01, 0.01)
title.keyframe_insert(data_path="scale", frame=8)
title.scale = (1.0, 1.0, 1.0)
title.keyframe_insert(data_path="scale", frame=26)

cam_obj.location = (0, -11.5, 0)
cam_obj.keyframe_insert(data_path="location", frame=1)
cam_obj.location = (0, -6.8, 0)
cam_obj.keyframe_insert(data_path="location", frame=30)

bpy.ops.render.render(animation=True)
print("BLENDER_RENDER_DONE")

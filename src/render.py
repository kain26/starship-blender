"""Render the main illustration and three detail views from a saved scene."""

from pathlib import Path

import bpy

scene = bpy.context.scene
assert bpy.app.background and bpy.data.filepath
out = Path(bpy.data.filepath).parent
scene.frame_set(1)
cameras = sorted((o for o in scene.objects if o.type == "CAMERA"), key=lambda o: o.name)
backdrop = next(n for n in scene.world.node_tree.nodes if n.type == "MIX_RGB")
space_color = tuple(backdrop.inputs[2].default_value)
for i, name in ((5, "Tiles"), (1, "Engines"), (2, "Nose"), (0, "Orbit")):
    scene.camera = cameras[i]
    bpy.data.collections["03   EARTH   /   render only"].hide_render = bool(i)
    if i:
        backdrop.inputs[2].default_value = (0.047, 0.06, 0.09, 1)
        scene.render.resolution_percentage = 50
    else:
        backdrop.inputs[2].default_value = space_color
        scene.render.resolution_percentage = 100
    scene.render.filepath = str(out / f"Starship-{name}.png")
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images["Render Result"]
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92
    image.save_render(filepath=str(out / f"{name.lower()}.jpg"), scene=scene)
    scene.render.image_settings.file_format = "PNG"

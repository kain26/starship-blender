"""Check the saved scene in a fresh Blender background process."""

import math
import re

import bpy
import numpy as np
from mathutils import Vector

scene = bpy.context.scene
assert bpy.app.background and bpy.data.filepath
scene.frame_set(1)
root = bpy.data.objects["Starship   /   Turntable"]
parts = root.children_recursive
assert len([o for o in parts if o.name.endswith("Hinge axis")]) == 4
for kind in ("Raptor", "RVac"):
    assert {o.name for o in parts if o.name.startswith(kind)} == {
        f"{kind} 0{i}" for i in range(1, 4)
    }
assert abs(bpy.data.objects["Hull   /   21 welded courses"].dimensions.x - 9) < 0.01
assert (
    abs(max(v.co.z for v in bpy.data.objects["TPS    /   Nose cap"].data.vertices) - 52)
    < 0.001
)
tiles = sum(o.get("ceramic pieces", 0) for o in parts)
assert tiles == root["modeled tile count"] and tiles > 17000
assert scene.frame_start == 1 and scene.frame_end == 240 and scene.render.fps == 24
assert len(bpy.data.cameras) == 6
assert not scene.render.use_stamp_filename
for mesh in bpy.data.meshes:
    assert not mesh.validate(clean_customdata=False), mesh.name
assert bpy.data.images["studio.exr"].packed_file
assert not bpy.utils.blend_paths(absolute=True, packed=False)
for text in bpy.data.texts:
    assert not re.search(r"[\u3400-\u9fff]", text.name + text.as_string())
for obj in scene.objects:
    assert not re.search(r"[\u3400-\u9fff]", obj.name)

# Project every part's local bounds across the full turn in homogeneous coordinates.
cam = scene.camera
projection = (
    cam.calc_matrix_camera(
        bpy.context.evaluated_depsgraph_get(),
        x=scene.render.resolution_x,
        y=scene.render.resolution_y,
    )
    @ cam.matrix_world.inverted()
)
bounds = np.array(
    [
        (*tuple(o.matrix_world @ v), 1)
        for o in parts
        if o.type != "EMPTY"
        for v in map(Vector, o.bound_box)
    ]
)
limit = 0
for frame in range(1, 242):
    scene.frame_set(frame)
    assert math.isclose(
        root.rotation_euler.z, math.tau * (frame - 1) / 240, abs_tol=1e-5
    )
    projected = bounds @ np.asarray(projection @ root.matrix_world).T
    assert (projected[:, 3] > 0).all()
    limit = max(limit, float(np.max(np.abs(projected[:, :2] / projected[:, 3:]))))
scene.frame_set(1)
assert limit < 1, f"Turntable exceeds frame ({limit=})"
print(
    f"PASS | 52 m | 4 pivots | 3+3 bells | {tiles} tiles | 240 frames | min. margin {(1 - limit) / 2:.1%}"
)

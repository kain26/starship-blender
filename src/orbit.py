"""Camera-relative, fully procedural Earth for a 52 mm orbital portrait."""

import math
import random

import bpy
from mathutils import Matrix, Vector


def orbit(scene, camera, coll):
    bpy.context.view_layer.update()
    pose = camera.matrix_world.normalized()
    p = (0.14 - 0.5) * 36 / 52 / 1.6
    n = Vector((-0.226, 1.0, p)).normalized()
    direction = Vector((0.0, p, -1.0)).normalized()
    radius = 755.0
    center = 580.0 * direction - radius * n
    assert center.length - 1.008 * radius > 180.0

    def geometry(name, mesh, matrix):
        obj = bpy.data.objects.new(name, mesh)
        coll.objects.link(obj)
        obj.matrix_world = pose @ matrix
        for kind in ("diffuse", "glossy", "transmission", "volume_scatter", "shadow"):
            setattr(obj, "visible_" + kind, False)
        obj.hide_set(True)
        material = bpy.data.materials.new(name)
        material.use_nodes = True
        material.cycles.emission_sampling = "NONE"
        material.node_tree.nodes.clear()
        mesh.materials.append(material)
        return material.node_tree

    def node(kind, x, y, name, **inputs):
        o = tree.nodes.new("ShaderNode" + kind)
        o.label = name
        o.location = x, y
        for key, value in inputs.items():
            if isinstance(value, bpy.types.NodeSocket):
                tree.links.new(value, o.inputs[key])
            else:
                o.inputs[key].default_value = value
        return o

    def ramp(x, y, name, factor, colors):
        a = node("ValToRGB", x, y, name, Fac=factor)
        r = a.color_ramp
        r.elements.remove(r.elements[1])
        for i, (f, c) in enumerate(colors):
            entry = r.elements.new(f) if i else r.elements[0]
            entry.position = f
            entry.color = (*c, 1) if isinstance(c, tuple) else (c, c, c, 1)
        return a.outputs[0]

    def mix(x, y, name, method, factor, a, b):
        o = node("MixRGB", x, y, name, Fac=factor, Color1=a, Color2=b)
        o.blend_type = method
        return o.outputs[0]

    def field(x, y, name, scale, detail, rough, distortion):
        return node(
            "TexNoise",
            x,
            y,
            name,
            Vector=local,
            Scale=scale,
            Detail=detail,
            Roughness=rough,
            Distortion=distortion,
        ).outputs["Fac"]

    def dot(x, y, name, a, b):
        o = node("VectorMath", x, y, name)
        o.operation = "DOT_PRODUCT"
        tree.links.new(a, o.inputs[0])
        if isinstance(b, tuple):
            o.inputs[1].default_value = b
        else:
            tree.links.new(b, o.inputs[1])
        return o.outputs["Value"]

    def fade(x, y, name, fac, a, b):
        o = node("MapRange", x, y, name, Value=fac)
        o.inputs["From Min"].default_value = a
        o.inputs["From Max"].default_value = b
        o.interpolation_type = "SMOOTHSTEP"
        o.clamp = True
        return o.outputs[0]

    def emit(x, y, color, strength=1.0):
        return node(
            "Emission", x, y, "Orbital radiance", Color=color, Strength=strength
        ).outputs[0]

    for shell in (False, True):
        import bmesh

        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=384, v_segments=240, radius=1.0)
        mesh = bpy.data.meshes.new("Atmosphere" if shell else "Ocean planet")
        bm.to_mesh(mesh)
        bm.free()
        mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
        size = radius * (1.008 if shell else 1)
        tree = geometry(
            mesh.name, mesh, Matrix.Translation(center) @ Matrix.Scale(size, 4)
        )
        local = node("TexCoord", -1950, 600, "Planet coordinates").outputs["Object"]
        geo = node("NewGeometry", -1200, -1050, "Grazing rays")
        mu = dot(
            -910, -800, "View elevation", geo.outputs["Normal"], geo.outputs["Incoming"]
        )
        sun_angle = dot(
            -1510, -500, "Incident sunlight", local, (-0.955, 0.124, -0.268)
        )
        sun = fade(-1290, -500, "Daylight", sun_angle, -0.03, 0.53)
        if not shell:
            primary = field(-1560, 1050, "Marine cloud systems", 32, 8.0, 0.61, 1.6)
            haze = field(-1560, 580, "Stratus", 95, 6.0, 0.62, 0.38)
            detail = field(-1560, 100, "Convection", 385, 4.0, 0.58, 0.16)
            p1 = mix(-1260, 950, "Wind bands", "MIX", 0.29, primary, haze)
            p2 = mix(-1010, 810, "Fine detail", "MIX", 0.21, p1, detail)
            base = ramp(
                -790,
                780,
                "Cloud deck",
                p2,
                [
                    (0.33, (0.002, 0.009, 0.040)),
                    (0.45, (0.003, 0.023, 0.065)),
                    (0.478, (0.012, 0.045, 0.10)),
                    (0.499, (0.084, 0.15, 0.235)),
                    (0.525, (0.33, 0.42, 0.53)),
                    (0.548, (0.72, 0.78, 0.85)),
                    (0.587, (1.28, 1.27, 1.25)),
                    (0.67, (1.95, 1.92, 1.85)),
                ],
            )
            shadow = ramp(
                -870,
                -330,
                "Earthshine",
                sun,
                [
                    (0.0, (0.008, 0.024, 0.060)),
                    (0.2, (0.125, 0.19, 0.31)),
                    (0.7, (0.63, 0.77, 0.93)),
                    (1.0, (1.0, 1.03, 1.10)),
                ],
            )
            surface = mix(-430, 560, "Sunlit ocean", "MULTIPLY", 1.0, base, shadow)
            air = ramp(
                -390,
                -240,
                "Aerial perspective",
                mu,
                [
                    (0.0, (0.62, 1.9, 3.05)),
                    (0.024, (0.52, 1.35, 2.15)),
                    (0.07, (0.255, 0.66, 1.18)),
                    (0.15, (0.095, 0.28, 0.61)),
                    (0.3, (0.011, 0.085, 0.21)),
                    (0.8, (0.004, 0.033, 0.08)),
                ],
            )
            twilight = ramp(
                -710,
                -600,
                "Rayleigh scattering",
                sun,
                [
                    (0.0, (0.02, 0.065, 0.16)),
                    (0.3, (0.32, 0.45, 0.76)),
                    (1.0, (1.0, 1.0, 1.0)),
                ],
            )
            shade = mix(-80, -280, "Terminator", "MULTIPLY", 1.0, air, twilight)
            mist = ramp(
                -355,
                40,
                "Optical depth",
                mu,
                [(0.0, 1.0), (0.055, 0.94), (0.1, 0.61), (0.18, 0.24), (0.4, 0.06)],
            )
            radiance = mix(
                170, 480, "Clouds through atmosphere", "MIX", mist, surface, shade
            )
            output = emit(405, 480, radiance)
        else:
            glow = ramp(
                -630,
                -600,
                "Blue limb",
                mu,
                [
                    (0.0, (0.0001, 0.0004, 0.0015)),
                    (0.04, (0.0002, 0.0018, 0.007)),
                    (0.075, (0.001, 0.008, 0.048)),
                    (0.100, (0.002, 0.043, 0.21)),
                    (0.113, (0.009, 0.15, 0.54)),
                    (0.120, (0.063, 0.53, 1.34)),
                    (0.125, (0.46, 1.43, 2.35)),
                    (0.126, (0.53, 1.67, 2.67)),
                    (0.129, (0.12, 0.52, 0.91)),
                    (0.135, (0.015, 0.080, 0.16)),
                    (0.145, (0.0, 0.0, 0.0)),
                ],
            )
            daylight = ramp(
                -690,
                -260,
                "Sunward bloom",
                sun,
                [
                    (0.0, (0.015, 0.055, 0.118)),
                    (0.3, (0.35, 0.48, 0.73)),
                    (1.0, (1.0, 1.0, 1.0)),
                ],
            )
            color = mix(-340, -320, "Atmospheric edge", "MULTIPLY", 1.0, glow, daylight)
            emission = emit(-70, -300, color)
            opacity = node(
                "MixShader", 175, -330, "Near hemisphere", Fac=geo.outputs["Backfacing"]
            )
            tree.links.new(emission, opacity.inputs[1])
            transparency = node("BsdfTransparent", 135, -30, "Unobstructed view")
            add = node("AddShader", 435, -30, "Airglow")
            tree.links.new(transparency.outputs[0], add.inputs[0])
            tree.links.new(opacity.outputs[0], add.inputs[1])
            output = add.outputs[0]
        node("OutputMaterial", 720, 160, "Camera rays", Surface=output)

    # The stars only occupy the field of this camera.
    rng = random.Random(9981)
    vertices, faces, values = [], [], []
    sx = 855 * 36 / 52
    for i in range(1180):
        x, y = rng.uniform(-0.5, 0.5) * sx, rng.uniform(-0.5, 0.5) * sx / 1.6
        mag = rng.random() ** 7
        r = (0.28 + 0.54 * mag) * sx / 1600.0
        color = (0.021 + mag * 0.47) * rng.uniform(0.5, 1.3)
        tint = rng.uniform(-0.23, 0.23)
        a = len(vertices)
        for j in range(7):
            angle = 2 * math.pi * j / 7
            vertices.append((x + r * math.cos(angle), y + r * math.sin(angle), -855.0))
            values.extend((color * (1 - tint), color, color * (1.2 + tint), 1.0))
        faces.append(tuple(range(a, a + 7)))
    stars = bpy.data.meshes.new("Distant stars")
    stars.from_pydata(vertices, [], faces)
    colors = stars.color_attributes.new("Starlight", "FLOAT_COLOR", "POINT")
    colors.data.foreach_set("color", values)
    tree = geometry("Distant stars", stars, Matrix.Identity(4))
    color = node("VertexColor", -110, 20, "Apparent magnitude")
    color.layer_name = "Starlight"
    output = emit(120, 20, color.outputs[0])
    node("OutputMaterial", 355, 20, "Camera rays", Surface=output)

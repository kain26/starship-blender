from itertools import pairwise
from math import cos, pi, sin, tau

import bpy
from mathutils import Vector


def engines(coll, root):
    # Exterior surfaces seen from below the skirt. All dimensions are visual estimates.
    mats = []

    def metal(name, rgb, metallic, roughness, lined=False):
        m = bpy.data.materials.new("Aft • " + name)
        m.diffuse_color = (*rgb, 1)
        m.metallic, m.roughness = metallic, roughness
        m.use_nodes = True
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = m.diffuse_color
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if lined:
            bands = nt.nodes.new("ShaderNodeTexWave")
            bands.location = (-800, 180)
            bands.bands_direction = "Z"
            bands.inputs["Scale"].default_value = 36
            bands.inputs["Distortion"].default_value = 0.09
            patina = nt.nodes.new("ShaderNodeTexNoise")
            patina.location = (-800, -240)
            patina.inputs["Scale"].default_value = 4.8
            patina.inputs["Detail"].default_value = 4
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            ramp.location = (-490, -180)
            a, b = ramp.color_ramp.elements
            a.position = 0.28
            a.color = (rgb[0] * 0.6, rgb[1] * 0.74, rgb[2] * 0.9, 1)
            b.position = 0.72
            b.color = (rgb[0] * 1.48, rgb[1] * 1.07, rgb[2] * 0.87, 1)
            nt.links.new(patina.outputs["Fac"], ramp.inputs["Fac"])
            nt.links.new(ramp.outputs[0], bsdf.inputs["Base Color"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.location = (-450, 190)
            bump.inputs["Strength"].default_value = 0.32
            bump.inputs["Distance"].default_value = 0.0016
            nt.links.new(bands.outputs["Fac"], bump.inputs["Height"])
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        mats.append(m)
        return len(mats) - 1

    dark = metal("Carbon", (0.006, 0.007, 0.01), 0.24, 0.68)
    iron = metal("Inconel", (0.082, 0.095, 0.11), 0.76, 0.39)
    skin = metal("Rolled alloy", (0.257, 0.277, 0.305), 0.85, 0.3, True)
    lining = metal("Annealed lining", (0.086, 0.09, 0.105), 0.62, 0.51, True)
    rim = metal("Satin rim", (0.5, 0.51, 0.54), 0.85, 0.25)
    brass = metal("Heat tint", (0.37, 0.22, 0.135), 0.78, 0.34)
    plate = metal("Shield", (0.174, 0.182, 0.20), 0.71, 0.43)
    panel = metal("Shield · washed", (0.238, 0.237, 0.227), 0.73, 0.47)
    bright = metal("Nickel", (0.72, 0.738, 0.75), 0.85, 0.24)
    verts, faces, indices, smooth = [], [], [], []

    def finish(name):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        for m in mats:
            mesh.materials.append(m)
        mesh.polygons.foreach_set("material_index", indices)
        mesh.polygons.foreach_set("use_smooth", smooth)
        mesh.update()
        verts.clear()
        faces.clear()
        indices.clear()
        smooth.clear()
        return mesh

    def place(mesh, name, x=0, y=0, turn=0):
        obj = bpy.data.objects.new(name, mesh)
        coll.objects.link(obj)
        obj.parent = root
        obj.location = x, y, 0
        obj.rotation_euler.z = turn

    def face(f, i, soft=False):
        faces.append(f)
        indices.append(i)
        smooth.append(soft)

    def polar(rad, angle, z):
        return (rad * cos(angle), rad * sin(angle), z)

    def spin(profile, mat, n=80, x=0, y=0, soft=True):
        # Increasing height traverses the outside. The return profile faces inward.
        base = len(verts)
        for k, (r, z) in enumerate(profile):
            verts.extend(
                (r * cos(tau * i / n) + x, r * sin(tau * i / n) + y, z)
                for i in range(n)
            )
            if k:
                for i in range(n):
                    a = base + (k - 1) * n + i
                    b = base + (k - 1) * n + (i + 1) % n
                    face((a, b, b + n, a + n), mat, soft)

    def band(r, z, w, h, mat, n=80, x=0, y=0):
        l, u = z - h / 2, z + h / 2
        b = min(w * 0.36, h * 0.27)
        spin(
            [
                (r - w, l),
                (r - b, l),
                (r, l + b),
                (r, u - b),
                (r - b, u),
                (r - w, u),
                (r - w, l),
            ],
            mat,
            n,
            x,
            y,
            False,
        )

    def rivet(rad, z, x, y, mat=bright):
        n = 6
        spin([(0.82 * rad, z), (rad, z + 0.005), (rad, z + 0.021)], mat, n, x, y, False)
        face(tuple(reversed(range(len(verts) - 3 * n, len(verts) - 2 * n))), mat)

    def span(p0, p1, r, mat, n=8):
        p0, p1 = Vector(p0), Vector(p1)
        d = (p1 - p0).normalized()
        u = d.orthogonal().normalized() * r
        v = d.cross(u)
        a = len(verts)
        for p in (p0, p1):
            verts.extend(
                p + cos(i * tau / n) * u + sin(i * tau / n) * v for i in range(n)
            )
        for i in range(n):
            j = (i + 1) % n
            face((a + i, a + j, a + j + n, a + i + n), mat, True)

    for wide in (True, False):
        r = 1.225 if wide else 0.645
        z = 0.064 if wide else 0.105
        h = 1.305 - z

        def profile(t, r=r, z=z, h=h):
            return r * (1 - 0.26 * t - 0.29 * t * t - 0.12 * t**6), z + h * t

        shell = [profile(i / 24) for i in range(25)]
        spin(shell, skin, 96)
        spin([(a - 0.029, b) for a, b in shell[::-1]], lining, 96)
        spin([(0.001, 1.281), (0.41 * r, 1.281)], dark)
        band(r + 0.019, z + 0.013, 0.059, 0.038, rim, 96)
        band(r - 0.017, z + 0.007, 0.020, 0.008, brass, 96)
        for i in range(1, 15):
            s, b = profile(0.057 * i)
            band(s + 0.007, b, 0.014, 0.01, iron if i % 3 else rim, 96)
        for t in (0.085, 0.313, 0.646, 0.804):
            s, b = profile(t)
            band(s + 0.031, b, 0.033, 0.064, iron, 96)
            for w in (-0.028, 0.028):
                band(s + 0.038, b + w, 0.021, 0.012, rim, 96)
            band(s + 0.033, b - 0.005, 0.006, 0.012, brass if t == 0.085 else plate, 96)
        # Profiled close-out collar, with an inner lining and a ring of bolt heads.
        footprint = r * (1.075 if wide else 1.17)
        spin(
            [
                (0.61 * r, 1.018),
                (0.66 * r, 0.989),
                (0.69 * r, 0.982),
                (0.76 * r, 1.052),
                (0.9 * r, 1.145),
                (footprint, 1.192),
                (footprint, 1.34),
            ],
            iron,
        )
        band(footprint, 1.215, 0.105, 0.058, plate)
        band(footprint - 0.074, 1.176, 0.036, 0.034, rim)
        band(0.8 * r, 1.097, 0.070, 0.030, rim)
        for k in range(24):
            a = k * tau / 24
            rivet(0.022, 1.169, *polar(footprint - 0.04, a, 0)[:2])
            if k % 3 == 0:
                for ta, tb in zip((0.064, 0.315, 0.643), (0.315, 0.643, 0.78)):
                    A, Z = profile(ta)
                    B, Y = profile(tb)
                    span(polar(A + 0.035, a, Z), polar(B + 0.035, a, Y), 0.02, rim)
        label = "RVac" if wide else "Raptor"
        mesh = finish(label + " · bell & shroud")
        for k in range(3):
            ang = (0.5 if wide else 0) * tau / 3 + k * tau / 3 + pi / 2
            place(
                mesh,
                f"{label} 0{k + 1}",
                *polar(2.89 if wide else 0.93, ang, 0)[:2],
                ang,
            )

    spin([(4.47, 1.4), (4.47, 0.01)], iron, 144)
    for h in (0.085, 0.37, 1.05, 1.28):
        band(4.47, h, 0.072, 0.061, plate, 144)
        band(4.41, h, 0.018, 0.021, rim, 144)
    for k in range(120):
        a = tau * (k + 0.5) / 120
        span(
            polar(4.43, a, 0.1), polar(4.43, a, 1.3), 0.042, plate if k % 5 else rim, 6
        )
        rivet(0.03, 0.022, *polar(4.433, a, 0)[:2], plate)
    for k in range(24):
        a = k * tau / 24
        span(polar(4.395, a, 0.34), polar(4.395, a, 1.29), 0.051, iron)
        span(polar(4.395, a, 0.41), polar(4.05, a, 1.306), 0.045, rim)
        span(polar(4.395, a, 0.39), polar(4.00, a, 1.306), 0.019, iron)
    place(finish("Skirt • fluting"), "Skirt • inner fluting")

    spin([(0.001, 1.366), (4.49, 1.366)], dark, 144)
    for k in range(24):
        a = tau * k / 24
        for l, (r1, r2) in enumerate(((0.051, 1.92), (1.938, 3.20), (3.218, 4.455))):
            m = len(verts)
            z = 1.318 + 0.006 * ((k + l) % 3)
            for i in range(9):
                theta = a + 0.003 + (tau / 24 - 0.006) * i / 8
                verts.extend((polar(r1, theta, z), polar(r2, theta, z)))
            for i in range(8):
                t = m + 2 * i
                face((t, t + 2, t + 3, t + 1), plate if (k + l * 2) % 5 else panel)
            for rad in (r1 + 0.06, r2 - 0.06):
                rivet(0.021, z - 0.015, *polar(rad, a + 0.022, 0)[:2])
                rivet(0.021, z - 0.015, *polar(rad, a + tau / 24 - 0.022, 0)[:2])
    for rad in (1.925, 3.21, 4.27):
        band(rad + 0.02, 1.302, 0.04, 0.038, iron, 144)
    place(finish("Close-out plates"), "Close-out • segmented plates")
    for k in range(3):
        a = pi / 2 + k * tau / 3
        x, y, _ = polar(3.19, a, 0)
        spin(
            [(0.001, 1.165), (0.43, 1.165), (0.47, 1.206), (0.485, 1.35)],
            iron,
            48,
            x,
            y,
        )
        for r, w, z, mat in (
            (0.49, 0.065, 1.189, rim),
            (0.39, 0.05, 1.15, plate),
            (0.31, 0.04, 1.118, iron),
            (0.265, 0.052, 1.109, brass),
            (0.213, 0.031, 1.094, rim),
        ):
            band(r, z, w, 0.088, mat, 48, x, y)
        for i in range(12):
            rivet(
                0.025,
                1.127,
                x + 0.425 * cos(i * tau / 12),
                y + 0.425 * sin(i * tau / 12),
            )
        spin([(0.001, 1.128), (0.195, 1.128)], dark, 48, x, y)
        for s in (-1, 1):
            for j in range(3):
                q = s * (0.33 + j * 0.073)
                seq = [
                    polar(r, a + f * q, z + 0.02 * j)
                    for r, f, z in (
                        (1.76, 0.08, 1.30),
                        (2.07, 0.38, 1.12),
                        (2.38, 0.68, 1.08),
                        (3.45, 0.72, 1.08),
                        (3.72, 0.62, 1.08),
                        (4.03, 0.33, 1.21),
                        (4.13, 0.32, 1.33),
                    )
                ]
                for p1, p2 in pairwise(seq):
                    span(p1, p2, 0.026 if j == 2 else 0.044, (rim, iron, brass)[j])
                    between = Vector(p2) - Vector(p1)
                    span(
                        Vector(p1) + between * 0.36,
                        Vector(p1) + between * 0.46,
                        0.055 if j != 2 else 0.037,
                        plate,
                    )
    place(finish("Skirt • service covers"), "Skirt • service covers & lines")

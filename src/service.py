def service(coll, root):
    """Leeward fittings. Coordinates are developed shell arc, station and stand-off (metres)."""
    from math import ceil, cos, pi, sin

    import bpy
    from mathutils import Vector

    mats = []

    def finish(name, rgb, metal, rough):
        m = bpy.data.materials.new(name)
        m.diffuse_color = (*rgb, 1)
        m.use_nodes = True
        shader = m.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = m.diffuse_color
        shader.inputs["Roughness"].default_value = rough
        shader.inputs["Metallic"].default_value = metal
        mats.append(m)
        return len(mats) - 1

    steel = finish("Service • Satin alloy", (0.49, 0.50, 0.52), 0.89, 0.29)
    bright = finish("Service • Polished edge", (0.70, 0.72, 0.74), 0.95, 0.185)
    dark = finish("Service • Smoked titanium", (0.16, 0.172, 0.19), 0.85, 0.35)
    gap = finish("Service • Gasket", (0.009, 0.011, 0.013), 0.16, 0.67)
    copper = finish("Service • Heat tint", (0.34, 0.136, 0.055), 0.76, 0.4)

    verts, faces, colors, smooth = [], [], [], []

    def flush(label):
        me = bpy.data.meshes.new(label)
        me.from_pydata(verts, [], faces)
        for m in mats:
            me.materials.append(m)
        me.polygons.foreach_set("material_index", colors)
        me.polygons.foreach_set("use_smooth", smooth)
        me.update()
        obj = bpy.data.objects.new(label, me)
        coll.objects.link(obj)
        obj.parent = root
        verts.clear()
        faces.clear()
        colors.clear()
        smooth.clear()
        return obj

    def point(s, z, h):
        return (-(4.5 + h) * sin(s / 4.5), (4.5 + h) * cos(s / 4.5), z)

    def face(ids, col, soft=False):
        faces.append(ids)
        colors.append(col)
        smooth.append(soft)

    def shell(section, col, soft=False):
        # Section loops are counterclockwise as seen from the positive end.
        n = len(section[0])
        base = len(verts)
        for ring in section:
            verts.extend(ring)
        for j in range(len(section) - 1):
            k = base + n * j
            for i in range(n):
                a = k + i
                b = k + (i + 1) % n
                face((a, b, b + n, a + n), col, soft)
        face(tuple(range(base + n - 1, base - 1, -1)), col)
        b = base + n * (len(section) - 1)
        face(tuple(range(b, b + n)), col)

    def plate(s, z, w, h, b, t, col, r=0, bevel=0.003):
        # Sweeping in arc length keeps the entire door concentric, even at the two ends.
        edge = min(bevel, h * 0.23, (t - b) * 0.39)
        r = min(r, w * 0.499, h * 0.495)
        k = max(1, ceil((w - 2 * r) / 0.095))
        spans = [((w - 2 * r) * (i / k - 0.5), h / 2) for i in range(k + 1)]
        if r:
            steps = 12 if r > 0.28 else 5
            for i in range(1, steps + 1):
                a = pi * 0.5 * i / steps
                u = w / 2 - r + r * sin(a)
                v = h / 2 - r + r * cos(a)
                spans.insert(0, (-u, v))
                spans.append((u, v))
        rings = []
        for u, v in spans:
            d = min(edge, v * 0.42)
            rings.append(
                [
                    point(s + u, z + dv, dh)
                    for dv, dh in [
                        (-v, b),
                        (v, b),
                        (v, t - d),
                        (v - d, t),
                        (-v + d, t),
                        (-v, t - d),
                    ]
                ]
            )
        shell(rings, col)

    def boss(s, z, r, b, t, col, n=24):
        d = min(r * 0.12, (t - b) * 0.44)
        shell(
            [
                [
                    point(
                        s + rad * cos(i * 2 * pi / n), z + rad * sin(i * 2 * pi / n), e
                    )
                    for i in range(n)
                ]
                for rad, e in [(r, b), (r, t - d), (r - d, t)]
            ],
            col,
        )

    def cap(s, z, b, r=0.014):
        boss(s, z, r, b, b + 0.008, bright, 6)

    def socket(s, z, r, b, metal=bright, n=8):
        boss(s, z, r, b, b + 0.090 * r, dark, 36)
        boss(s, z, 0.95 * r, b + 0.08 * r, b + 0.19 * r, metal, 36)
        boss(s, z, 0.73 * r, b + 0.18 * r, b + 0.21 * r, gap, 36)
        boss(s, z, 0.62 * r, b + 0.20 * r, b + 0.255 * r, dark, 36)
        boss(s, z, 0.55 * r, b + 0.25 * r, b + 0.27 * r, gap, 36)
        for j in range(n):
            a = (j + 0.5) * 2 * pi / n
            cap(
                s + 0.842 * r * cos(a), z + 0.842 * r * sin(a), b + 0.185 * r, 0.065 * r
            )

    def tube(points, r, col, n=12):
        path = [Vector(point(*p)) for p in points]
        loops = []
        for i, v in enumerate(path):
            dz = (path[min(i + 1, len(path) - 1)] - path[max(0, i - 1)]).normalized()
            u = dz.cross(Vector((0, 1, 0))).normalized()
            w = dz.cross(u)
            loops.append(
                [
                    v + r * (u * cos(a * 2 * pi / n) + w * sin(a * 2 * pi / n))
                    for a in range(n)
                ]
            )
        shell(loops, col, True)

    # Closed Starlink deployment hatch with a welded perimeter, compression seal and keepers.
    z = 35.73
    for w, h, b, t, col in [
        (8.91, 0.97, -0.01, 0.021, dark),
        (8.877, 0.94, 0.020, 0.027, bright),
        (8.78, 0.84, 0.026, 0.036, gap),
        (8.68, 0.74, 0.035, 0.043, steel),
    ]:
        plate(0, z, w, h, b, t, col, h / 2)
    for i in range(-20, 21):
        for side in [-1, 1]:
            cap(i * 0.195, z + side * 0.445, 0.026, 0.010)
    for i in range(-4, 5):
        plate(i * 0.891, z - 0.431, 0.258, 0.089, 0.027, 0.056, dark, 0.02)
        tube(
            [(i * 0.891 + dx, z - 0.427, 0.055) for dx in (-0.094, 0.094)],
            0.025,
            bright,
        )
    for s in [-4.16, 4.16]:
        boss(s, z, 0.059, 0.042, 0.053, dark)
        boss(s, z, 0.042, 0.052, 0.057, bright)
    flush("Payload bay | Closed deployment door")

    for side in [-1, 1]:
        s = side * 1.085
        plate(s, 18.67, 0.529, 32.04, -0.017, 0.026, dark, 0.238)
        plate(s, 18.69, 0.50, 32.04, 0.019, 0.041, steel, 0.230)

        # Raised shoulders of the cable fairing.
        def cover(a, b, w, h, col, s=s):
            section = []
            for zz in (a, b):
                profile = [
                    (-1, 0.021),
                    (-1, h * 0.52),
                    (-0.88, h * 0.8),
                    (-0.65, h * 0.974),
                    (-0.5, h),
                    (0.5, h),
                    (0.65, h * 0.974),
                    (0.88, h * 0.8),
                    (1, h * 0.52),
                    (1, 0.021),
                ]
                section.append([point(s + u * w, zz, y) for u, y in profile])
            shell(section, col)

        cover(2.72, 34.37, 0.209, 0.163, dark)
        for j in range(26):
            z0 = 2.72 + j * 1.217
            cover(z0 + 0.012, z0 + 1.206, 0.214, 0.172, steel)
            cover(z0 + 0.015, z0 + 0.046, 0.220, 0.179, bright)
            for shift in [-0.235, 0.235]:
                for zz in (0.092, 0.626, 1.125):
                    cap(s + shift, z0 + zz, 0.040, 0.012)
            if j in (3, 10, 15, 21, 24):
                cover(z0 + 0.608, z0 + 0.734, 0.224, 0.186, dark)
                cover(
                    z0 + 0.618,
                    z0 + 0.725,
                    0.228,
                    0.190,
                    copper if j in (15, 21) else bright,
                )
                for dx in (-0.071, 0.071):
                    cap(s + dx, z0 + 0.674, 0.190, 0.018)
        plate(s, 34.50, 0.412, 0.352, 0.024, 0.154, steel, 0.168, 0.040)
        plate(s, 34.38, 0.432, 0.046, 0.029, 0.168, bright, 0.017)
        # The aft ends widen into vent hoods.
        plate(s, 2.80, 0.642, 0.869, -0.01, 0.16, dark, 0.117, 0.042)
        plate(s, 2.87, 0.585, 0.791, 0.053, 0.215, steel, 0.111, 0.053)
        plate(s, 2.53, 0.505, 0.183, 0.209, 0.225, gap, 0.05)
        for z in [2.47, 2.53, 2.59]:
            plate(s, z, 0.466, 0.022, 0.215, 0.241, bright, 0.006)
        for z in [7.38, 11.02, 16.53, 22.02, 27.48, 32.98]:
            for sign in [-1, 1]:
                plate(
                    s + sign * 0.255, z, 0.16, 0.117, -0.012, 0.065, steel, 0.025, 0.016
                )
                cap(s + sign * 0.293, z, 0.064, 0.021)
        x = side * 1.534
        tube(
            [
                (x, 0.89, 0.085),
                (x, 2.4, 0.085),
                (x, 4.84, 0.085),
                (x, 5, 0.085),
                (x - 0.03 * side, 5.11, 0.085),
                (x - 0.17 * side, 5.24, 0.085),
                (x - 0.219 * side, 5.36, 0.085),
                (x - 0.231 * side, 5.46, 0.085),
                (x - 0.249 * side, 5.64, 0.075),
            ],
            0.032,
            bright,
        )
        tube([(x, 0.845, 0.085), (x, 0.985, 0.085)], 0.041, copper)
        for z in [1.22, 1.91, 2.6, 3.29, 3.98, 4.67]:
            plate(x, z, 0.168, 0.058, -0.008, 0.083, dark, 0.014)
            tube([(x, z - 0.031, 0.085), (x, z + 0.031, 0.085)], 0.041, steel)
            for i in [-1, 1]:
                cap(x + 0.065 * i, z, 0.083, 0.011)
        flush(
            "Fairing | " + ("Port" if side < 0 else "Starboard") + " raceway and vent"
        )

    # Umbilical interface, concentric ferrules and a small bank of contacts.
    z = 3.68
    plate(0, z, 1.454, 1.537, -0.015, 0.061, steel, 0.18, 0.016)
    plate(0, z, 1.321, 1.431, 0.059, 0.090, dark, 0.13, 0.008)
    plate(0, z, 1.232, 1.345, 0.089, 0.119, steel, 0.094, 0.007)
    for i in [-1, 1]:
        socket(i * 0.277, z + 0.259, 0.245, 0.118, bright, 12)
        socket(i * 0.413, z - 0.232, 0.133, 0.118, bright)
        socket(i * 0.149, z - 0.184, 0.097, 0.118, copper, 6)
        for n in range(9):
            cap(i * 0.679, z + (n - 4) * 0.145, 0.062, 0.017)
            cap((n - 4) * 0.135, z + i * 0.715, 0.062, 0.017)
    plate(0, z - 0.47, 0.902, 0.176, 0.118, 0.145, dark, 0.046)
    for i in range(-5, 6):
        boss(
            i * 0.074,
            z - 0.470,
            0.028,
            0.144,
            0.165,
            copper if abs(i) == 5 else bright,
            12,
        )
        boss(i * 0.074, z - 0.470, 0.016, 0.164, 0.168, gap, 10)
    for side in [-1, 1]:
        for k in [0, 1]:
            s = side * (0.295 + k * 0.145)
            tube(
                [
                    (s, 2.927, 0.05),
                    (s, 2.764, 0.122),
                    (s, 2.616, 0.127),
                    (s + side * 0.038, 2.508, 0.127),
                    (s + side * 0.141, 2.401, 0.125),
                    (s + side * 0.184, 2.332, 0.099),
                    (s + side * 0.206, 2.270, 0.010),
                ],
                0.035 if k else 0.044,
                bright,
            )
            tube([(s, 2.693, 0.127), (s, 2.75, 0.127)], 0.052, dark)
    flush("Umbilical | Ground servicing plate")

    for side in [-1, 1]:
        for ss, z, r in [
            (2.583, 31.36, 0.154),
            (3.346, 31.36, 0.115),
            (2.79, 11.81, 0.155),
        ]:
            socket(ss * side, z, r, 0.003, bright, 8)
        s = side * 3.76
        z = 1.43
        plate(s, z, 0.679, 1.135, -0.008, 0.014, dark, 0.147)
        plate(s, z, 0.635, 1.097, 0.013, 0.025, steel, 0.128)
        for n in range(-4, 5):
            plate(s, z + n * 0.089, 0.448, 0.043, 0.024, 0.034, dark, 0.021)
            plate(s, z + n * 0.089 + 0.018, 0.468, 0.025, 0.029, 0.05, bright, 0.011)
        for dx in [-0.28, 0.28]:
            for dz in [-0.426, 0, 0.426]:
                cap(s + dx, z + dz, 0.025)
    for s, z, r in [
        (3.409, 8.542, 0.465),
        (-3.305, 27.203, 0.323),
        (-0.135, 34.476, 0.142),
    ]:
        boss(s, z, r, -0.008, 0.025, dark, 52)
        boss(s, z, 0.961 * r, 0.024, 0.047, steel, 52)
        boss(s, z, 0.763 * r, 0.046, 0.053, dark, 48)
        boss(s, z, 0.728 * r, 0.052, 0.068, steel, 48)
        num = 20 if r > 0.3 else 10
        for n in range(num):
            angle = 2 * pi * n / num
            cap(
                s + 0.854 * r * cos(angle),
                z + 0.854 * r * sin(angle),
                0.046,
                min(0.019, 0.07 * r),
            )
    flush("Skin | Access covers and vent flanges")

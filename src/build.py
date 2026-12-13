import math
import random
import sys
import time
from array import array
from itertools import pairwise
from math import asin, atan2, ceil, cos, pi, radians, sin, sqrt, tau
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion
from mathutils import Vector as V

D = Path(__file__).resolve().parent
OUT = D.parent / "build"
OUT.mkdir(exist_ok=True)
if not bpy.app.background:
    raise RuntimeError("Run in a separate Blender process with --background")
sys.path.insert(0, str(D))
from engines import engines
from orbit import orbit
from service import service

start = time.time()
rng = random.Random(372)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.name = "STARSHIP  |  Second generation"
sc.unit_settings.system = "METRIC"
sc.unit_settings.length_unit = "METERS"
sc.render.engine = "CYCLES"
sc.cycles.samples = 32
sc.cycles.max_bounces = 5
sc.cycles.diffuse_bounces = 1
sc.cycles.glossy_bounces = 3
sc.cycles.use_denoising = True
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.025
sc.render.resolution_x = 3840
sc.render.resolution_y = 2400
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.fps = 24
sc.render.use_stamp_filename = False
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.film_transparent = False
sc.render.filepath = "//Starship-Orbit.png"


def group(s, parent=None):
    c = bpy.data.collections.new(s)
    (parent or sc.collection).children.link(c)
    return c


model = group("01   STARSHIP    /    1 : 1")
shell = group("01   Stainless steel   •   9 m", model)
tiles = group("02   Heat shield   •   hexagons", model)
fins = group("03   Flaps   •   four pivots", model)
panel = group("04   Payload & raceways", model)
bay = group("05   Engine bay   •   3 + 3", model)
studio = group("02   CAMERAS   +   LIGHT")
space = group("03   EARTH   /   render only")


def obj(name, data, col, par=None):
    o = bpy.data.objects.new(name, data)
    col.objects.link(o)
    if par:
        o.parent = par
    return o


root = obj("Starship   /   Turntable", None, model)
root.empty_display_size = 1.75
root["height (m)"] = 52.0
root["diameter (m)"] = 9.0
root["prototype"] = "Starship V2 • exterior study • free artwork"
root["reference"] = "https://new.spacex.com/vehicles/starship"


def material(name, c, met, rough):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*c, 1)
    m.metallic = met
    m.roughness = rough
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*c, 1)
    b.inputs["Metallic"].default_value = met
    b.inputs["Roughness"].default_value = rough
    return m


def rolled(m, scale, amp, w):
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]

    def n(t, x, y):
        a = nt.nodes.new("ShaderNode" + t)
        a.location = (x, y)
        return a

    coord = n("TexCoord", -1110, 0)
    vec = n("VectorMath", -875, 0)
    vec.operation = "MULTIPLY"
    vec.inputs[1].default_value = (1, 1, 3.3)
    wave = n("TexNoise", -640, 0)
    wave.inputs["Scale"].default_value = scale
    wave.inputs["Detail"].default_value = 3.6
    wave.inputs["Roughness"].default_value = 0.5
    bump = n("Bump", -336, -65)
    bump.inputs["Strength"].default_value = 0.52
    bump.inputs["Distance"].default_value = amp
    ran = n("MapRange", -333, 225)
    ran.inputs[3].default_value = w[0]
    ran.inputs[4].default_value = w[1]
    for src, dest in [
        (coord.outputs["Object"], vec.inputs[0]),
        (vec.outputs[0], wave.inputs[0]),
        (wave.outputs[0], bump.inputs["Height"]),
        (bump.outputs[0], b.inputs["Normal"]),
        (wave.outputs[0], ran.inputs[0]),
        (ran.outputs[0], b.inputs["Roughness"]),
    ]:
        nt.links.new(src, dest)


steel = []
for i, t in enumerate([1, 0.953, 1.018, 0.972]):
    m = material(
        f"301   /   Rolled stainless   {1 + i}",
        (0.62 * t, 0.64 * t, 0.66 * t),
        0.91,
        0.25,
    )
    rolled(m, 1.15, 0.0029, (0.164 + i * 0.009, 0.302 + i * 0.008))
    steel.append(m)
nickel = material("Nickel   /   Bright edge", (0.58, 0.61, 0.63), 0.92, 0.185)
weld = material("Steel   /   Heat affected zone", (0.265, 0.249, 0.227), 0.83, 0.36)
iron = material("Gunmetal   /   Collar", (0.1, 0.117, 0.139), 0.85, 0.31)
under = material("Inconel   /   Underlay", (0.082, 0.087, 0.093), 0.25, 0.67)
joint = material("Seal   /   Shadow gap", (0.006, 0.007, 0.009), 0.1, 0.6)
gold = material("Heat tint   /   Bronze", (0.395, 0.19, 0.088), 0.81, 0.33)
rim = material("Refractory   /   Corners", (0.02, 0.024, 0.03), 0.13, 0.44)
ceramics = []
for i, k in enumerate([0.82, 0.89, 0.96, 1, 1.05, 1.12, 1.18, 1.28]):
    m = material(
        f"Ceramic   /   Carbon {i + 1:02d}",
        (0.026 * k, 0.029 * k, 0.034 * k),
        0.07,
        0.55 + 0.009 * i,
    )
    m.node_tree.nodes["Principled BSDF"].inputs[
        "Specular IOR Level"
    ].default_value = 0.325
    ceramics.append(m)


def mesh(name, col, vs, fs, mats, ids=None, smooth=False, parent=root):
    m = bpy.data.meshes.new(name)
    m.from_pydata(vs, [], fs)
    for mat in mats:
        m.materials.append(mat)
    if ids is not None:
        m.polygons.foreach_set("material_index", array("i", ids))
    if smooth:
        m.polygons.foreach_set("use_smooth", array("b", [1]) * len(fs))
    m.update()
    return obj(name, m, col, parent)


def roundover(o, w=0.012, seg=3):
    b = o.modifiers.new("Rolled edges", "BEVEL")
    b.width = w
    b.segments = seg
    b.harden_normals = True
    return o


def lathe(name, col, profile, mats, idx=None, n=192, parent=root):
    vs = []
    fs = []
    ids = []
    for j, (r, z) in enumerate(profile):
        for i in range(n):
            a = i * tau / n
            vs.append((r * sin(a), -r * cos(a), z))
            if j:
                k = (j - 1) * n + i
                u = (j - 1) * n + (i + 1) % n
                fs.append((k, u, u + n, k + n))
                ids.append(idx[j - 1] if idx else 0)
    return mesh(name, col, vs, fs, mats, ids, True, parent)


def paths(name, col, lines, mat, d, parent=root, seg=2):
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions = "3D"
    c.resolution_u = 1
    c.bevel_depth = d
    c.bevel_resolution = seg
    c.use_fill_caps = True
    c.materials.append(mat)
    for line in lines:
        s = c.splines.new("POLY")
        s.points.add(len(line) - 1)
        s.points.foreach_set("co", array("f", [u for p in line for u in (*p, 1)]))
    return obj(name, c, col, parent)


def ring(z, r, a=0, b=tau, n=192):
    return [
        (r * sin(a + (b - a) * i / n), -r * cos(a + (b - a) * i / n), z)
        for i in range(n + 1)
    ]


# profile: a tangent ogive with a spherical, tiled nose
R = 4.5
H = 21 * 1.83
cap = 0.84
zc = 52 - cap
rho = ((zc - H) ** 2 + R * R - cap * cap) / (2 * (R - cap))
theta = asin((zc - H) / (rho - cap))
S = H + rho * theta
end = S + cap * (pi / 2 - theta)


def profile(s):
    if s <= H:
        return R, s
    if s < S:
        return R + rho * (cos((s - H) / rho) - 1), H + rho * sin((s - H) / rho)
    t = theta + (s - S) / cap
    return max(0.00001, cap * cos(t)), zc + cap * sin(t)


def point(a, s, dr=0):
    r, z = profile(s)
    return ((r + dr) * sin(a), -(r + dr) * cos(a), z)


assert abs(profile(end)[1] - 52) < 1e-6 and abs(profile(end)[0]) < 0.001


def barrel():
    rows = []
    mi = []
    for j in range(21):
        z0 = j * 1.83
        k = rng.randrange(4)
        for dz, dr, idx in [
            (0, -0.007, 4),
            (0.014, -0.004, 4),
            (0.031, 0, k),
            (0.061, 0.002, k),
            (0.12, 0.002, k),
            (0.28, 0, k),
            (0.91, rng.uniform(-0.004, 0.003), k),
            (1.63, 0, k),
            (1.75, 0.001, k),
            (1.80, 0.002, k),
            (1.816, -0.004, 4),
        ]:
            rows.append((R + dr, z0 + dz))
            mi.append(idx)
    rows.append((R - 0.007, H))
    lathe("Hull   /   21 welded courses", shell, rows, steel + [weld], mi, 288)
    paths(
        "Weld crowns   /   1.83 m pitch",
        shell,
        [ring(j * 1.83, R - 0.002, 1.759, tau - 1.759, 144) for j in range(1, 22)],
        nickel,
        0.009,
    )
    paths(
        "Vertical lap joints",
        shell,
        [
            [(R * sin(a), -R * cos(a), 1.83 * j + h) for h in (0.02, 1.81)]
            for j in range(21)
            for a in [pi + (-1) ** j * (0.58 + 0.23 * sin(j * 0.83))]
        ],
        weld,
        0.007,
    )
    rows = [profile(H + i * (end - H) / 158) for i in range(159)]
    lathe("Ogive   /   Formed steel", shell, rows, [steel[2]], n=224)
    paths(
        "Fairing   /   Gore seams",
        shell,
        [
            [
                point(pi + radians(a), H + (end - H - 0.5) * i / 126, 0.002)
                for i in range(127)
            ]
            for a in (-45, -15, 15, 45)
        ],
        weld,
        0.009,
    )
    for mi, d in [(weld, 0.015), (nickel, 0.006)]:
        paths(
            "Fairing   /   Circumferential joints",
            shell,
            [
                ring(z, r + 0.002, 2.13, tau - 2.13, 85)
                for r, z in map(
                    profile, [H + 2.28, H + 5.01, H + 7.61, H + 10.15, H + 12.48]
                )
            ],
            mi,
            d,
        )
    lathe(
        "Skirt   /   Machined edge",
        shell,
        [
            (4.40, 0.27),
            (4.395, 0.045),
            (4.41, 0),
            (4.495, 0),
            (4.514, 0.018),
            (4.514, 0.052),
            (4.506, 0.065),
            (4.506, 0.12),
            (4.498, 0.15),
        ],
        [iron, nickel, weld],
        [0, 0, 0, 1, 1, 2, 0, 1],
        n=256,
    )
    paths(
        "Skirt   /   Contact bands",
        shell,
        [ring(h, 4.505) for h in (0.19, 0.23, 1.38, 1.43)],
        iron,
        0.012,
    )


barrel()


# convex polygon clipping in the two surface coordinates
def clip(poly, axis, v, sign):
    if not poly:
        return []
    out = []
    p = poly[-1]
    b = sign * (p[axis] - v)
    for q in poly:
        e = sign * (q[axis] - v)
        if (b < 0) != (e < 0):
            u = b / (b - e)
            out.append((p[0] + u * (q[0] - p[0]), p[1] + u * (q[1] - p[1])))
        if e >= 0:
            out.append(q)
        p = q
        b = e
    return out


def clip2(poly, k, lo, hi):
    return clip(clip(poly, k, lo, 1), k, hi, -1)


pitch = 0.245
q = pitch / sqrt(3)
basis = [(q * cos(pi / 6 + i * pi / 3), q * sin(pi / 6 + i * pi / 3)) for i in range(6)]
tilecount = 0


def tile_batch(name, col, polys, wrap, thick, flip=False, parent=root):
    global tilecount
    vs = []
    fs = []
    ids = []
    count = 0
    for poly in polys:
        n = len(poly)
        if n < 3:
            continue
        if flip:
            poly = poly[::-1]
        x = sum(t[0] for t in poly) / n
        y = sum(t[1] for t in poly) / n
        if (
            abs(
                sum(
                    (a - x) * (poly[(i + 1) % n][1] - y)
                    - (b - y) * (poly[(i + 1) % n][0] - x)
                    for i, (a, b) in enumerate(poly)
                )
            )
            < 0.002
        ):
            continue
        idx = int(rng.triangular(0, 7.999, 3.8))
        height = thick + rng.uniform(-0.0011, 0.0011)
        h = len(vs)
        count += 1
        for sz, d in ((0.976, 0), (0.976, height - 0.004), (0.936, height)):
            vs.extend(wrap(x + sz * (a - x), y + sz * (b - y), d) for a, b in poly)
        fs.append(tuple(range(h + n - 1, h - 1, -1)))
        ids.append(8)
        for k in range(2):
            for i in range(n):
                a = h + k * n + i
                b = h + k * n + ((i + 1) % n)
                fs.append((a, b, b + n, a + n))
                ids.append(8 if k == 0 else idx)
        fs.append(tuple(range(h + n * 2, h + n * 3)))
        ids.append(idx)
    o = mesh(name, col, vs, fs, ceramics + [rim], ids, parent=parent)
    o["ceramic pieces"] = count
    tilecount += count
    return o


def tile_band(i, lo, hi):
    radius = profile((lo + hi) / 2)[0] + 0.029
    angle = radians(105 if lo < 39.47 else 127 if lo < 51.87 else 180)
    limit = angle * radius
    ncols = max(2, ceil(limit / pitch) + 1)
    u = round((hi - lo) / (1.5 * q))
    rows = max(1, u)
    step = (hi - lo) / rows

    def polys():
        for row in range(rows + 1):
            cy = lo + row * step
            for c in range(-ncols, ncols + 1):
                cx = (c + 0.5 * (row % 2)) * pitch
                p = [(cx + a, cy + b * step / (q * 1.5)) for a, b in basis]
                yield clip2(clip2(p, 0, -limit, limit), 1, lo + 0.003, hi - 0.003)

    name = f"TPS  {i + 1:02d}   /   {profile(lo)[1]:05.2f} – {profile(hi)[1]:05.2f} m"

    def wrap(x, s, d):
        return point(x / radius, s, 0.011 + d)

    tile_batch(name, tiles, polys(), wrap, 0.041)
    vs = []
    fs = []
    rows2 = max(6, ceil((hi - lo) / 0.21))
    for j in range(rows2 + 1):
        for x in range(193):
            vs.append(
                point((2 * x / 192 - 1) * angle, lo + (hi - lo) * j / rows2, 0.012)
            )
            if j and x:
                a = len(vs) - 1
                fs.append((a - 194, a - 193, a, a - 1))
    mesh(f"Felt  {i + 1:02d}   /   backing", tiles, vs, fs, [under], smooth=True)


def tps():
    # Retile over successively shorter circumferences to avoid stretched nose tiles.
    bounds = [
        0.109,
        8.39,
        16.64,
        24.89,
        33.16,
        39.48,
        43.01,
        45.4,
        47.0,
        48.3,
        49.52,
        50.47,
        51.26,
        51.88,
        52.41,
        52.84,
        end - 0.36,
    ]
    bounds = sorted({s for s in bounds if s < end - 0.34})
    for i, (lo, hi) in enumerate(pairwise(bounds)):
        tile_band(i, lo, hi)
    first = bounds[-1]
    lathe(
        "TPS    /   Nose cap",
        tiles,
        [
            (r + 0.05 * (1 - t / 30), z)
            for t in range(31)
            for r, z in [profile(first + (end - first) * t / 30)]
        ],
        [ceramics[2]],
        n=80,
    )
    for sgn in (-1, 1):
        for a, lo, hi in [(105, 0.11, 39.48), (127, 39.48, 51.88)]:
            paths(
                "TPS   /   Boundary trim",
                tiles,
                [
                    [
                        point(sgn * radians(a), lo + (hi - lo) * j / 114, 0.032)
                        for j in range(115)
                    ]
                ],
                iron,
                0.026,
            )
    print("TPS", tilecount, "s", time.time() - start, flush=True)


tps()


def inside(poly, edge, margin):
    for p, t in zip(edge, edge[1:] + edge[:1]):
        x = t[0] - p[0]
        y = t[1] - p[1]

        def dist(a, x=x, y=y, p=p):
            return x * (a[1] - p[1]) - y * (a[0] - p[0]) - margin * math.hypot(x, y)

        if not poly:
            break
        out = []
        a = poly[-1]
        f = dist(a)
        for b in poly:
            g = dist(b)
            if (f < 0) != (g < 0):
                out.append(
                    (
                        a[0] + (b[0] - a[0]) * f / (f - g),
                        a[1] + (b[1] - a[1]) * f / (f - g),
                    )
                )
            if g >= 0:
                out.append(b)
            a = b
            f = g
        poly = out
    return poly


def slab(name, poly, t, mat, parent, w):
    count = len(poly)
    vs = [(x, k * t(x), z) for k in (-1, 1) for x, z in poly]
    fs = [tuple(range(count)), tuple(range(2 * count - 1, count - 1, -1))]
    for i in range(count):
        j = (i + 1) % count
        fs.append((j, i, i + count, j + count))
    return roundover(mesh(name, fins, vs, fs, [mat], parent=parent), w, 5)


def hinge_boss(parent, n, x, y, z, r, h, mat):
    shape = [
        (0.002, z),
        (0.92 * r, z),
        (r, z + 0.018),
        (r, z + h - 0.018),
        (0.92 * r, z + h),
        (0.002, z + h),
    ]
    o = lathe(n, fins, shape, [mat], n=48, parent=parent)
    o.location = (x, y, 0)
    return o


def flap(forward):
    label = "Fore" if forward else "Aft"
    sub = group(label + "   /   starboard", fins)
    pivot = obj(label + "   /   R   •   Hinge axis", None, sub, root)
    pivot.empty_display_type = "ARROWS"
    if forward:
        slope = atan2(1.72, 5.36)
        pivot.location = (4.158, 0.59, 43.27)
        pivot.rotation_euler = (
            Matrix.Rotation(radians(8), 3, "Z")
            @ Matrix.Rotation(-slope, 3, "Y")
            @ Matrix.Rotation(radians(13), 3, "Z")
        ).to_euler()
        outline = [
            (0.105, -0.035),
            (3.78, -2.075),
            (4.406, -0.125),
            (0.21, 5.514),
            (0.105, 5.49),
        ]
        t = lambda x: 0.134
        extent = 5.58
    else:
        pivot.location = (4.91, 0.012, 0.06)
        pivot.rotation_euler.z = radians(5)
        outline = [
            (0.092, 0.18),
            (3.62, 0.018),
            (3.62, 8.54),
            (0.235, 14.19),
            (0.092, 14.22),
        ]
        t = lambda x: 0.306 - 0.044 * x
        extent = 14.19
    slab(
        label + "   /   Airfoil",
        outline,
        t,
        steel[0] if forward else rim,
        pivot,
        0.105 if forward else 0.132,
    )

    def wingpolys():
        for j in range(-11 if forward else 0, ceil(extent / 0.21) + 1):
            for i in range(21 if forward else 17):
                x = pitch * (i + 0.5 * (j % 2))
                y = j * 1.5 * q
                yield inside([(x + a, y + b) for a, b in basis], outline, 0.084)

    for sign in [-1] if forward else [-1, 1]:
        tile_batch(
            label + "   /   " + ("Windward" if sign < 0 else "Leeward"),
            fins,
            wingpolys(),
            lambda x, z, d, sign=sign: (x, sign * (t(x) - 0.003 + d), z),
            0.035,
            sign > 0,
            pivot,
        )
    if forward:
        strips = []
        for i in range(-3, 12):
            z = i * 0.41
            section = inside(
                [(-1, z), (6, z), (6, z + 0.004), (-1, z + 0.004)], outline, 0.10
            )
            if len(section) >= 3:
                strips.append(
                    [
                        (min(a for a, b in section), 0.134, z),
                        (max(a for a, b in section), 0.134, z),
                    ]
                )
        paths("Fore   /   Joint lines", fins, strips, weld, 0.009, pivot)
        paths(
            "Fore   /   Doubler",
            fins,
            [
                [(0.26, 0.14, 0.045), (0.26, 0.14, 5.24)],
                [(0.36, 0.14, 0.02), (0.36, 0.14, 5.12)],
            ],
            nickel,
            0.018,
            pivot,
        )
    else:
        paths(
            "Aft   /   Refractory edge",
            fins,
            [
                [
                    (3.614, k * 0.04, 0.16),
                    (3.614, k * 0.04, 8.51),
                    (0.264, k * 0.04, 14.165),
                ]
                for k in (-1, 1)
            ],
            joint,
            0.012,
            pivot,
        )
    # Sealed hinge barrels, segmented shoulders and actuator collars.
    xoff = -0.205 if not forward else -0.11
    rr = 0.252 if forward else 0.405
    hinges = (
        [(0.35, 0.4), (2.6, 0.84), (4.95, 0.38)]
        if forward
        else [(0.78, 0.78), (5.32, 1.66), (9.35, 0.79), (13.22, 0.71)]
    )
    half = rr * 0.98
    height = extent + 0.045
    slab(
        label + "   /   Fixed seal",
        [
            (xoff - rr, 0.01),
            (xoff + rr * 0.36, 0.01),
            (xoff + rr * 0.36, height),
            (xoff - rr, height),
        ],
        lambda x: half,
        rim,
        pivot,
        0.081,
    )
    hinge_boss(
        pivot,
        "Root   /   Flexible joint",
        0.05,
        0,
        0.05,
        rr * 0.805,
        extent - 0.06,
        joint,
    )
    for z, h in hinges:
        hinge_boss(pivot, "Pivot   /   Knuckle", 0.064, 0, z - h / 2, rr * 0.9, h, iron)
        for f in (-0.44, -0.35, 0.35, 0.44):
            hinge_boss(
                pivot,
                "Pivot   /   Bush",
                0.064,
                0,
                z + f * h,
                rr * 0.928,
                0.046,
                gold if abs(f) == 0.35 else nickel,
            )
        for sign in (-1, 1):
            paths(
                "Root   /   Link",
                fins,
                [
                    [
                        (-0.13, sign * 0.166, z + a),
                        (0.15, sign * 0.181, z + a * 0.65),
                        (0.38, sign * 0.137, z + a * 0.6),
                    ]
                    for a in [-h * 0.31, h * 0.31]
                ],
                iron,
                0.055,
                pivot,
            )
    for sign in (-1, 1):
        paths(
            "Root   /   Thermal blanket",
            fins,
            [[(-0.025, half * sign, 0.04), (-0.025, half * sign, height - 0.04)]],
            weld,
            0.024,
            pivot,
        )
        xa = xoff - rr + 0.044
        xb = xoff + rr * 0.36 - 0.034
        span = [(xa, 0.06), (xb, 0.06), (xb, height - 0.06), (xa, height - 0.06)]

        def pa(span=span):
            for i in range(-3, 2):
                for j in range(ceil(height / 0.21) + 1):
                    yield inside(
                        [
                            (pitch * (i + 0.5 * (j % 2)) + a, j * 1.5 * q + b)
                            for a, b in basis
                        ],
                        span,
                        0,
                    )

        tile_batch(
            label + "   /   Hinge tiles",
            fins,
            pa(),
            lambda x, z, d, sign=sign: (x, sign * (half - 0.002 + d), z),
            0.021,
            sign == 1,
            pivot,
        )
    if not forward:
        slab(
            "Aft   /   Shoulder fairing",
            [
                (-0.775, 14.1),
                (0.155, 14.1),
                (0.13, 14.51),
                (-0.335, 15.87),
                (-0.79, 15.89),
            ],
            lambda x: 0.356,
            ceramics[1],
            pivot,
            0.142,
        )
        paths(
            "Aft   /   Shoulder seam",
            fins,
            [
                [
                    (-0.36, k * 0.357, 15.53),
                    (0.055, k * 0.357, 14.45),
                    (0.066, k * 0.357, 14.216),
                ]
                for k in [-1, 1]
            ],
            joint,
            0.014,
            pivot,
        )
    items = [ch for ch in list(fins.objects) if ch.parent == pivot]
    leftc = group(label + "   /   port", fins)
    left = obj(label + "   /   L   •   Hinge axis", None, leftc, root)
    left.empty_display_type = "ARROWS"
    left.matrix_basis = Matrix.Diagonal((-1, 1, 1, 1)) @ pivot.matrix_basis
    for child in items:
        fins.objects.unlink(child)
        sub.objects.link(child)
        other = child.copy()
        leftc.objects.link(other)
        other.parent = left
    return sum(c.get("ceramic pieces", 0) for c in items)


for f in (False, True):
    mirrored = flap(f)
    tilecount += mirrored
root["modeled tile count"] = tilecount
print("Total ceramic tiles", tilecount, flush=True)


def hardware():
    # Twinned lifting pads and tiled ramps on the shoulder.
    for side in (-1, 1):
        dummy = obj(
            "Lifting fittings   /   " + ("Port" if side < 0 else "Starboard"),
            None,
            panel,
            root,
        )
        dummy.location = (4.472 * side, 0, 0)
        dummy.rotation_euler.z = (1 - side) * pi / 2

        def shroud(name, z, span, h, b, depth, dummy=dummy):
            shape = [
                (z - 0.07, b * 0.80, -0.06),
                (z, b, depth),
                (z + 0.13, b, depth),
                (z + h * 0.7, b * 0.81, depth * 0.45),
                (z + h, b * 0.53, -0.033),
            ]
            vs = []
            fs = []
            ids = []
            for i, (height, w, dx) in enumerate(shape):
                for x, y in [
                    (-0.15, -w),
                    (dx - 0.075, -w),
                    (dx, -0.68 * w),
                    (dx, 0.68 * w),
                    (dx - 0.075, w),
                    (-0.15, w),
                ]:
                    vs.append((x, y, height))
                if i:
                    for j in range(6):
                        a = (i - 1) * 6 + j
                        c = (i - 1) * 6 + (j + 1) % 6
                        fs.append((a, c, c + 6, a + 6))
                        ids.append(0 if j in (1, 3) else 1)
            fs.extend([(5, 4, 3, 2, 1, 0), (24, 25, 26, 27, 28, 29)])
            ids.extend((0, 1))
            roundover(
                mesh(name, panel, vs, fs, [iron, ceramics[2]], ids, parent=dummy), 0.018
            )
            vs = []
            fs = []
            for zslot in [z - 0.16, z - 0.18]:
                vs.extend(
                    (x, y, zslot)
                    for x, y in [
                        (0.02, -span),
                        (0.88 * depth, -span),
                        (0.88 * depth, span),
                        (0.02, span),
                    ]
                )
            for i in range(4):
                fs.append((i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i))
            fs.extend([(3, 2, 1, 0), (4, 5, 6, 7)])
            roundover(
                mesh("Seat   /   Wear plate", panel, vs, fs, [iron], parent=dummy),
                0.008,
            )
            nozzle = lathe(
                "Lift point   /   Bearing",
                panel,
                [
                    (0.006, 0.05),
                    (0.11, 0.053),
                    (0.124, 0.08),
                    (0.124, depth * 0.8),
                    (0.137, 0.8 * depth + 0.01),
                    (0.135, depth * 0.92),
                    (0.089, depth * 0.92),
                    (0.082, 0.89 * depth),
                    (0.004, 0.88 * depth),
                ],
                [iron, nickel, joint],
                [0, 0, 0, 1, 0, 0, 2, 2],
                n=40,
                parent=dummy,
            )
            nozzle.location.z = z - 0.082
            nozzle.rotation_euler.y = pi / 2

        shroud("Tiled shoulder ramp", 37.32, 0.176, 1.50, 0.375, 0.425)
        shroud("Lifting lug", 34.59, 0.162, 1.07, 0.278, 0.30)
        # External seams on both fixed aft hinge shrouds.
        paths(
            "Sidewall   /   Recessed tubes",
            panel,
            [
                [
                    (0.16, k * 0.392, 0.18),
                    (0.16, k * 0.392, 0.47),
                    (0.20, k * 0.372, 0.63),
                    (0.25, k * 0.317, 0.79),
                    (0.25, k * 0.315, 1.54),
                ]
                for k in [-1, 1]
            ],
            iron,
            0.055,
            dummy,
        )
    # Shallow surface fittings oriented along the local normal of the ogive.
    for a, s, sz in [
        (152, 42.45, 0.109),
        (208, 42.45, 0.109),
        (174, 47.48, 0.115),
        (186, 47.48, 0.115),
        (180, 47.01, 0.084),
        (146, 41.08, 0.052),
        (214, 41.08, 0.052),
    ]:
        ang = radians(a)
        r, z = profile(s)
        o = lathe(
            "Nose   /   Vent collar",
            panel,
            [
                (sz, -0.036),
                (1.05 * sz, 0.015),
                (0.98 * sz, 0.028),
                (0.72 * sz, 0.034),
                (0.63 * sz, 0.027),
                (0.6 * sz, 0.013),
                (0.003, 0.012),
            ],
            [nickel, iron, joint],
            [1, 1, 0, 0, 1, 2],
            n=40,
        )
        o.location = point(ang, s, 0)
        o.rotation_euler = (
            (
                V(point(ang, s, 0.2))
                - V(point(ang, s, 0))
                + V((0, 0, 0.2 * math.tan((s - H) / rho)))
            )
            .to_track_quat("Z", "Y")
            .to_euler()
        )
    # Small weld marks along the skin, and attachment bolts around the skirt.
    vs = []
    fs = []
    ids = []
    for z, r, count, w, dep in [
        (0.097, 4.506, 105, 0.019, 0.009),
        (0.302, 4.5, 84, 0.011, 0.005),
    ] + [
        (j * 1.83 + d, 4.50, 132, 0.008, 0.004)
        for j in (1, 2, 3, 4, 6, 9, 11, 14, 17, 18, 19, 20)
        for d in (-0.062, 0.062)
    ]:
        for j in range(count):
            a = pi - 1.276 + (j + 0.5) * 2.552 / count
            base = len(vs)
            for rad, wi in [(r - 0.001, w), (r + dep, w * 0.86)]:
                for k in range(6):
                    u = a + wi / r * cos(k * tau / 6)
                    vs.append((rad * sin(u), -rad * cos(u), z + wi * sin(k * tau / 6)))
            for k in range(6):
                fs.append(
                    (base + k, base + (k + 1) % 6, base + (k + 1) % 6 + 6, base + k + 6)
                )
                ids.append(0)
            fs.append(tuple(range(base + 6, base + 12)))
            ids.append(1 if z <= 0.30 else 2)
    mesh("Seams   /   Attachment marks", panel, vs, fs, [iron, nickel, weld], ids)


hardware()

service(panel, root)
engines(bay, root)


def view(pos, at, ang=0):
    return (V(at) - V(pos)).to_track_quat("-Z", "Y") @ Quaternion(
        (0, 0, 1), radians(ang)
    )


def camera(name, azi, el, dist, z, tilt, lens=52):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_fit = "HORIZONTAL"
    data.clip_end = 3000
    c = obj(name, data, studio)
    a = radians(azi)
    b = radians(el)
    c.location = V((cos(a) * cos(b), sin(a) * cos(b), sin(b))) * dist + V((0, 0, z))
    c.rotation_euler = view(c.location, (0, 0, z), tilt).to_euler()
    c.hide_set(True)
    return c


cam = camera("01   /   Earthrise", 130, -38, 77, 19, 69)
camera("02   /   Engine bay", 115, -78, 19.8, 0.55, 31, 38).data.shift_x = 0.016
camera("03   /   Nose", 139, -15, 23.8, 44.2, 57, 40)
camera("04   /   Service side", 100, -4, 82, 25.5, 78, 47)
camera("05   /   Heat shield", -90, 5, 82, 25.5, 78, 47)
hinge_camera = camera("06   /   Aft hinge", 0, 0, 24, 8, 48, 53)
hinge_camera.location = (16, -19, 3)
hinge_camera.rotation_euler = view(hinge_camera.location, (3, -1, 8), 48).to_euler()
sc.camera = cam
cam.data.shift_y = -0.016


def lamp(name, xyz, target, energy, size, col, sy=0):
    data = bpy.data.lights.new(name, "AREA")
    o = obj(name, data, studio)
    o.location = xyz
    o.rotation_euler = view(xyz, target).to_euler()
    data.color = col
    data.energy = energy
    data.shape = "RECTANGLE"
    data.size = size
    data.size_y = sy or size
    o.hide_set(True)
    return o


lamp("01   Sunlit edge", (1, -35, 37), (0, 0, 24), 13920, 12, (1, 0.93, 0.82), 44)
lamp("02   Sky bounce", (27, 1, 22), (0, 0, 24), 2400, 12, (0.68, 0.81, 1), 55)
lamp("03   Earth albedo", (-9, 21, 11), (0, 0, 24), 11000, 12, (0.46, 0.68, 1), 54)
lamp("04   Sunlight", (14, 16, 62), (0, 0, 34), 20000, 13, (1, 0.88, 0.72), 32)
lamp("05   Rim", (-21, -4, 32), (0, 0, 27), 16400, 6, (0.62, 0.8, 1), 62)
lamp("06   Aft fill", (6, 7, -15), (0, 0, 1), 8950, 12, (0.77, 0.86, 1), 9)
world = sc.world = bpy.data.worlds.new("Orbit    /    Reflection field")
world.use_nodes = True
nt = world.node_tree
nodes = nt.nodes
bg = nodes["Background"]
env = nodes.new("ShaderNodeTexEnvironment")
env.location = (-850, 100)
env.image = bpy.data.images.load(
    str(
        Path(bpy.utils.resource_path("LOCAL"))
        / "datafiles/studiolights/world/studio.exr"
    )
)
env.image.pack()
env.image.filepath = "//studio.exr"
env.image.packed_files[0].filepath = "//studio.exr"
bg.inputs[1].default_value = 0.22
mix = nodes.new("ShaderNodeMixRGB")
mix.location = (-305, 250)
mix.inputs[2].default_value = (0.0014, 0.0026, 0.0058, 1)
path = nodes.new("ShaderNodeLightPath")
path.location = (-580, 535)
nt.links.new(path.outputs[0], mix.inputs[0])
nt.links.new(env.outputs[0], mix.inputs[1])
nt.links.new(mix.outputs[0], bg.inputs[0])
orbit(sc, cam, space)
sc.frame_start = 1
sc.frame_end = 240
for j, angle in [(1, 0), (241, tau)]:
    root.rotation_euler.z = angle
    root.keyframe_insert(data_path="rotation_euler", index=2, frame=j)
for f in root.animation_data.action.layers[0].strips[0].channelbags[0].fcurves:
    for k in f.keyframe_points:
        k.interpolation = "LINEAR"
sc.frame_set(1)
bpy.context.view_layer.update()
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        s = area.spaces.active
        s.overlay.show_overlays = False
        s.shading.type = "SOLID"
        s.shading.color_type = "MATERIAL"
        s.shading.light = "STUDIO"
        s.shading.studio_light = "studio.sl"
        s.shading.show_cavity = True
        s.shading.cavity_type = "WORLD"
        s.shading.curvature_ridge_factor = 1.28
        s.shading.show_specular_highlight = True
        s.region_3d.view_perspective = "ORTHO"
        s.region_3d.view_location = (0, 0, 25.5)
        s.region_3d.view_rotation = view((-53, 49, -10), (0, 0, 25.5), 67)
        s.region_3d.view_distance = 50
        s.clip_end = 3000.0
print(
    "parts",
    len(model.all_objects),
    "tiles",
    tilecount,
    "built in",
    time.time() - start,
    flush=True,
)
assert sum(ob.get("ceramic pieces", 0) for ob in model.all_objects) == tilecount
assert 17000 < tilecount < 25000
for frame, marker in [
    (1, "Orbit"),
    (28, "Steel"),
    (88, "Profile"),
    (148, "Thermal protection"),
    (208, "Profile"),
]:
    sc.timeline_markers.new(marker, frame=frame)
notes = bpy.data.texts.new("START HERE • Scene guide")
notes.write("""STARSHIP V2   /   External study
1 m per unit   /   frame 1–240   /   24 fps
Press Space for one full turn in ten seconds. Render frame 1 for Earthrise.
To edit a tile, select its band, switch to Edit Mode and hover over it, then press L.
The four hinge empties group the flap assemblies. Mirrored pairs share mesh data.
The three bells of each size also use linked geometry. Make single-user for independent edits.
Earth and the light rig are hidden in the modeling viewport. Render the main camera to see them.

For the auxiliary cameras, disable the EARTH collection in renders.
This is an exterior reconstruction with estimated details and a display turntable.
No flight physics are simulated.
https://github.com/kain26/starship-blender
Independent artwork by kain26. MIT license, see repository. Packed studio HDRI by Greg Zaal / Poly Haven, CC0.
""")
# Blender's default Shading workspace stores the local home directory.
for screen in bpy.data.screens:
    for area in screen.areas:
        for editor in area.spaces:
            if editor.type == "FILE_BROWSER" and editor.params:
                editor.params.directory = b" " * len(editor.params.directory)
                editor.params.directory = b"//"
path = OUT / "Starship-V2.blend"
bpy.context.preferences.filepaths.save_version = 1
bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)

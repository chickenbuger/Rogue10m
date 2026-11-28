"""Author original volumetric knuckle filaments, coil and contact star in UE."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
GEOMETRY = runpy.run_path(str(HERE / "PrepareKnuckleWuxiaMeshes.py"))
FOLDER = GEOMETRY["FOLDER"]
MATERIAL = GEOMETRY["MATERIAL"]


def path_stroke(points, radius, phase, *, segments=None, taper=0.55):
    """Keep the bends in the axial path while varying its round tube radius."""

    def sample(t):
        location = t * (len(points) - 1)
        index = min(int(location), len(points) - 2)
        fraction = location - index
        point = tuple(a + (b - a) * fraction for a, b in zip(points[index], points[index + 1]))
        angle = phase + 0.74 * t
        band = math.sin(math.pi * t) ** taper
        pulse = 0.88 + 0.12 * math.sin((7 * t + phase) * math.tau)
        return point, (0, math.cos(angle), math.sin(angle)), radius * band * pulse

    return sample, segments or 2 * (len(points) - 1), 0.94


def strike_arc():
    central = (
        (-67, -3.8, -0.6), (-57, -2.0, 1.8), (-50, -3.1, 0.7), (-43, 1.7, 3.1),
        (-33, 0.1, 0), (-25, 4.3, 0.4), (-16, 2.5, -2.8), (-8, 0.3, 0.3),
        (0, 4.1, 2.5), (8, 0.4, 0), (14, -2.6, 1.5), (20, 0.4, -0.4),
        (26, -2.0, 0.4), (31, 2.3, -2.7), (39, 0.2, 1.2), (45, 2.7, 0),
        (53, -0.4, -1.9), (61, 1.1, 0.9), (74, -0.4, -0.4),
    )
    longer = (
        ((-52, 6.3, -4.1), (-45, 3.2, -1.6), (-36, 5.1, 0), (-29, -3.0, 1.3),
         central[6], (-6, 1.9, -5.3), (2, 5.1, -5.0), (14, 6.3, -1.8),
         (23, 6.4, -4.0), (35, 11.1, -2.0), (46, 12.5, 0.4), (59, 14.4, 1.0)),
        ((-48, -8.5, 4.4), (-40, -11, 6.6), (-31, -7.4, 3.1), (-24, -9.9, 6.2),
         (-15, -5.0, 5.0), (-4, -7.0, 8.8), (3, -1.6, 6.2), (11, -3.7, 11.2),
         (22, -0.9, 13.5), (29, 1.7, 12.8), (44, 4.0, 15.2)),
    )
    forks = (
        (central[4], (-29, -4.2, -4.5), (-23, -2.2, -7.6), (-16, -6.4, -10.6), (-6, -8.1, -11.0)),
        (central[6], (-9, 7.7, 0.3), (-6, 9.0, 5.4), (0, 11.5, 7.7), (7, 10.4, 9.3), (10, 12.8, 10.2)),
        (central[10], (19, -4.1, -4.9), (24, -7.2, -6.1), (29, -5.8, -9.2),
         (37, -8.1, -9.9), (46, -10.6, -14.1), (54, -11.2, -15.4)),
        (central[12], (30, 0.7, 5.1), (36, -2.4, 7.0), (43, -1.0, 9.6), (50, -6.5, 11.8)),
        (central[14], (44, 4.1, 4.7), (50, 9.0, 5.4), (58, 8.8, 6.6), (65, 13.5, 9.6)),
        (longer[0][8], (26, 9.9, -5.4), (34, 11.5, -8.2), (37, 15.7, -8.4), (43, 17.6, -10.8)),
        (longer[1][7], (17, -8.7, 10.4), (24, -10.9, 12.1), (29, -14.9, 10.8)),
    )
    return (
        path_stroke(central, .78, .29),
        *(path_stroke(points, .50, .52 + .91 * i) for i, points in enumerate(longer)),
        *(path_stroke(points, .32 + .055 * (i % 3), .19 + .47 * i)
          for i, points in enumerate(forks)),
    )


def coil_arc(start_degrees, sweep_degrees, ring_radius, depth, twist, thickness, phase):
    start = math.radians(start_degrees)
    sweep = math.radians(sweep_degrees)

    def sample(t):
        angle = start + sweep * t
        bulge = math.sin(math.pi * t)
        radial = ring_radius * (1 + .055 * math.sin(3 * angle + phase) + .031 * math.sin(7 * angle))
        radial += 1.35 * math.sin(17 * angle + phase) * bulge
        x = depth + twist * (t - .5) + 4.7 * math.sin(2 * angle + phase) + 1.2 * math.sin(9 * angle)
        point = (x, radial * math.cos(angle), .86 * radial * math.sin(angle))
        width = thickness * bulge ** .49 * (.84 + .16 * math.sin(8 * angle + phase))
        return point, (0, math.cos(angle), math.sin(angle)), width

    return sample, max(6, round(abs(sweep_degrees) / 7)), .91


def amber_coil():
    return (
        coil_arc(-41, 141, 49, 2, 19, .83, .35),
        coil_arc(128, 112, 49, -9, -18, .71, 1.13),
        coil_arc(262, 42, 43, 5, 12, .69, 2.3),
        coil_arc(-18, 71, 41, -15, 10, .48, 1.45),
        coil_arc(70, 83, 37, 3, 8, .44, .82),
        coil_arc(180, 54, 39, 8, -12, .47, 3.13),
        coil_arc(221, 54, 27, -16, -9, .42, 2.05),
    )


def contact_star():
    add = GEOMETRY["add"]
    scale = GEOMETRY["scale"]
    unit = GEOMETRY["unit"]
    cross = GEOMETRY["cross"]
    rays = []
    for index in range(18):
        direction_x = (index + .5) / 9 - 1
        angle = index * math.pi * (3 - math.sqrt(5)) + .23
        radius = math.sqrt(1 - direction_x ** 2)
        direction = (direction_x, radius * math.cos(angle), radius * math.sin(angle))
        side = unit(cross(direction, (0, 0, 1) if abs(direction[2]) < .86 else (1, 0, 0)))
        ray_length = (48, 23, 37, 28, 43, 17, 32)[index % 7]
        thickness = (1.46, 1.25, .92, 1.13)[index % 4]

        def sample(t, ray=direction, perpendicular=side, reach=ray_length, width=thickness):
            bow = math.sin(math.pi * t)
            tip_extension = reach * t
            center = add(scale(ray, tip_extension), scale(perpendicular, bow * (1.3 + 2 * t)))
            # Most of the mass sits near the source end. The outer section narrows to a point.
            flare = width * bow ** .44 * (1.6 - 1.15 * t)
            return center, perpendicular, flare

        rays.append((sample, 7, .64))
    return tuple(rays)


MESHES = {
    "SM_KnuckleStrikeArc": (strike_arc(), "local X runs from fist to target"),
    "SM_KnuckleStrikeCoil": (amber_coil(), "thin separated arcs around local X"),
    "SM_KnuckleImpactStar": (contact_star(), "radial rays begin at the impact pivot"),
}


def describe_geometry():
    result = {}
    for name, (strokes, axis) in MESHES.items():
        vertices, faces, _, _ = GEOMETRY["geometry"](strokes)
        bounds_min = [round(min(v[i] for v in vertices), 3) for i in range(3)]
        bounds_max = [round(max(v[i] for v in vertices), 3) for i in range(3)]
        if len(faces) > 2500 or not all(math.isfinite(x) for x in bounds_min + bounds_max):
            raise RuntimeError(f"Invalid strike geometry: {name}")
        result[name] = {"package": f"{FOLDER}/{name}", "material": MATERIAL, "axis": axis,
                        "strands": len(strokes), "vertices": len(vertices), "triangles": len(faces),
                        "bounds_min_cm": bounds_min, "bounds_max_cm": bounds_max}
    return result


def main():
    import unreal

    actual_root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    if actual_root != PROJECT.resolve():
        raise RuntimeError(f"Wrong project for Knuckle strike geometry: {actual_root}")
    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Missing existing particle material {MATERIAL}")
    receipt = describe_geometry()
    for name, (strokes, _) in MESHES.items():
        GEOMETRY["author"](unreal, name, strokes, material)
    unreal.log(f"KNUCKLE_REFERENCE43_MESHES_READY count={len(MESHES)}")
    return receipt


if __name__ == "__main__":
    main()

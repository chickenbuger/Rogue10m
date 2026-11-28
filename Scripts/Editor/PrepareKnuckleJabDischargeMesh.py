"""Author the forward Niagara mesh for the opening Knuckle jab."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
DISCHARGE = runpy.run_path(str(HERE / "PrepareKnuckleFighterDischargeMeshes.py"))
GEOMETRY = DISCHARGE["GEOMETRY"]
MATERIAL = DISCHARGE["MATERIAL"]
NAME = "SM_KnuckleJabDischarge"
PACKAGE = f"{DISCHARGE['FOLDER']}/{NAME}"


def flow_wisp(start, end, sweep, width, phase, segments, depth_ratio):
    """Shape the broad part of the current as a closed, tapered volume."""
    def sample(t):
        swell = math.sin(math.pi * t)
        x = start[0] + (end[0] - start[0]) * t
        y = start[1] + (end[1] - start[1]) * t + sweep[0] * swell
        y += 2.7 * swell * math.sin(math.tau * t + phase)
        descent = math.sin(math.pi * 0.5 * t) ** 1.35
        z = start[2] + (end[2] - start[2]) * descent + sweep[1] * swell
        twist = phase + 0.34 * math.sin(math.tau * t)
        taper = swell ** 0.68 * (0.84 + 0.24 * t)
        return (x, y, z), (0, math.cos(twist), math.sin(twist)), width * taper

    return sample, segments, depth_ratio


def discharge_strokes():
    filaments = (
        ((-4, 1, 2), (13, 0, -5), (29, 2, -9), (52, 3, -22), (73, 9, -26),
         (97, 4, -35), (118, 11, -41), (139, 7, -42), (166, 16, -47),
         (191, 10, -49), (220, 13, -50)),
        ((2, -3, -3), (23, -6, -12), (43, -14, -19), (68, -27, -33),
         (96, -32, -37), (118, -41, -45), (145, -37, -47), (169, -43, -48),
         (198, -30, -52)),
        ((12, 4, -6), (31, 12, -14), (56, 15, -19), (82, 27, -26),
         (107, 30, -32), (132, 44, -37), (158, 41, -44), (178, 43, -48),
         (206, 36, -48)),
        ((25, -3, -11), (45, 4, -24), (74, 2, -33), (97, -5, -47),
         (119, -3, -51), (148, -12, -53), (170, -8, -57), (195, -13, -60)),
        ((74, 9, -26), (94, 16, -24), (115, 19, -29), (137, 27, -31),
         (163, 34, -32), (185, 39, -37)),
    )
    path_stroke = DISCHARGE["path_stroke"]
    return (
        flow_wisp((-8, -2, 2), (217, 10, -48), (3, -10), 13.5, 0.25, 24, 0.53),
        flow_wisp((-5, -1, -3), (195, -22, -43), (-23, -15), 10.5, -0.55, 22, 0.43),
        flow_wisp((4, 5, 0), (207, 33, -52), (15, -5), 9.5, 0.35, 20, 0.55),
        flow_wisp((18, 3, -9), (168, -2, -54), (13, -12), 11.3, -0.30, 18, 0.48),
        *(path_stroke(points, width, phase) for points, width, phase in zip(
            filaments, (1.6, 1.1, 1.25, 1.05, 0.85), (0.28, 1.19, 0.76, 1.54, 0.48), strict=True)),
    )


def describe_geometry(strokes):
    vertices, faces, _, _ = GEOMETRY["geometry"](strokes)
    bounds_min = [round(min(vertex[axis] for vertex in vertices), 2) for axis in range(3)]
    bounds_max = [round(max(vertex[axis] for vertex in vertices), 2) for axis in range(3)]
    if (len(faces) > 2500 or not all(math.isfinite(value) for value in bounds_min + bounds_max)
            or not (-12 <= bounds_min[0] <= 0 and 205 <= bounds_max[0] <= 225)
            or not (-50 <= bounds_min[1] <= -35 and 35 <= bounds_max[1] <= 50)
            or not (-65 <= bounds_min[2] <= -48 and 0 <= bounds_max[2] <= 10)):
        raise RuntimeError(f"Unexpected jab discharge bounds or triangle count: {bounds_min}, {bounds_max}, {len(faces)}")
    return {"package": PACKAGE, "material": MATERIAL, "strands": len(strokes),
            "vertices": len(vertices), "triangles": len(faces),
            "bounds_min_cm": bounds_min, "bounds_max_cm": bounds_max}


def main():
    import unreal

    actual_root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    if actual_root != PROJECT.resolve():
        raise RuntimeError(f"Wrong project for the jab discharge mesh: {actual_root}")
    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material) or material.get_path_name() != f"{MATERIAL}.{MATERIAL.rsplit('/', 1)[1]}":
        raise RuntimeError(f"Missing the existing Niagara material {MATERIAL}")

    strokes = discharge_strokes()
    receipt = describe_geometry(strokes)
    GEOMETRY["author"](unreal, NAME, strokes, material)
    mesh = unreal.load_asset(PACKAGE)
    if not isinstance(mesh, unreal.StaticMesh) or mesh.get_path_name() != f"{PACKAGE}.{NAME}":
        raise RuntimeError(f"Cannot reload the jab discharge mesh at {PACKAGE}")
    unreal.log(f"KNUCKLE_JAB_DISCHARGE_MESH_READY {receipt}")
    return receipt


if __name__ == "__main__":
    main()

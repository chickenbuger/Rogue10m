"""Author the fist-to-ground Niagara mesh for the last Knuckle flurry punch."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
DISCHARGE = runpy.run_path(str(HERE / "PrepareKnuckleFighterDischargeMeshes.py"))
GEOMETRY = DISCHARGE["GEOMETRY"]
MATERIAL = DISCHARGE["MATERIAL"]
NAME = "SM_KnuckleFlurryFinisherStream"
PACKAGE = f"{DISCHARGE['FOLDER']}/{NAME}"

# X follows the punch, and the shared emitter spawns with a horizontal forward vector.
# The center reaches the low stretch around X=145, then runs almost parallel to the floor.
CENTER = (
    (-3, 0, 1), (14, 0, -3), (31, 1, -12), (46, -1, -25), (64, -3, -43),
    (80, -1, -59), (99, 2, -77), (113, 3, -91), (130, 2, -101), (148, 0, -104),
    (169, -2, -102), (190, 1, -105), (209, 2, -103), (232, -1, -104),
    (252, 1, -101), (275, 1, -102),
)


def finisher_strokes():
    path_stroke = DISCHARGE["path_stroke"]
    companions = (
        (CENTER[1], (33, 2, -9), (55, 4, -29), (79, 6, -54), (104, 8, -76),
         (126, 7, -94), (153, 9, -99), (182, 8, -101), (211, 12, -98), (252, 8, -99)),
        (CENTER[2], (49, -3, -30), (75, -7, -57), (96, -7, -79), (123, -5, -97),
         (147, -7, -104), (178, -9, -107), (204, -7, -105), (234, -5, -106), (259, -6, -104)),
    )
    # The fork bases sit on the center or one of the companions. Their ends alternate
    # across the line and vary in height, keeping the ribbon readable from oblique views.
    forks = (
        (CENTER[3], (58, 6, -31), (72, 13, -42), (90, 18, -56), (106, 23, -64)),
        (CENTER[5], (93, -7, -66), (110, -12, -78), (125, -20, -85), (142, -24, -93)),
        (CENTER[7], (126, 8, -92), (140, 15, -97), (155, 20, -95), (176, 26, -96)),
        (CENTER[9], (162, -8, -106), (178, -13, -103), (188, -22, -105), (206, -25, -104)),
        (CENTER[11], (202, 8, -102), (218, 15, -100), (234, 18, -96), (252, 23, -97)),
        (CENTER[12], (220, -5, -105), (234, -12, -103), (251, -13, -107), (266, -20, -104)),
    )
    return (
        path_stroke(CENTER, 5.7, 0.23, taper=0.44),
        path_stroke(companions[0], 1.68, 0.76),
        path_stroke(companions[1], 1.46, 0.39),
        *(path_stroke(points, radius, phase) for points, radius, phase in zip(
            forks, (1.33, 1.18, 1.47, 1.38, 1.15, 1.02),
            (0.46, 1.22, 0.81, 0.30, 1.48, 0.98), strict=True)),
    )


def describe_geometry(strokes):
    vertices, faces, _, _ = GEOMETRY["geometry"](strokes)
    bounds_min = [round(min(v[axis] for v in vertices), 2) for axis in range(3)]
    bounds_max = [round(max(v[axis] for v in vertices), 2) for axis in range(3)]
    if (len(faces) > 2000 or not all(math.isfinite(value) for value in bounds_min + bounds_max)
            or not (-8 <= bounds_min[0] <= 0 and 270 <= bounds_max[0] <= 280)
            or not (-30 <= bounds_min[1] <= -22 and 23 <= bounds_max[1] <= 30)
            or not (-112 <= bounds_min[2] <= -103 and -1 <= bounds_max[2] <= 4)):
        raise RuntimeError(f"Unexpected finisher stream bounds or triangle count: {bounds_min}, {bounds_max}, {len(faces)}")
    return {"package": PACKAGE, "material": MATERIAL, "strands": len(strokes),
            "vertices": len(vertices), "triangles": len(faces),
            "bounds_min_cm": bounds_min, "bounds_max_cm": bounds_max,
            "low_run_center_cm": [point for point in CENTER if point[0] >= 130]}


def main():
    import unreal

    actual_root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    if actual_root != PROJECT.resolve():
        raise RuntimeError(f"Wrong project for the Flurry finisher stream: {actual_root}")
    material = unreal.load_asset(MATERIAL)
    material_name = MATERIAL.rsplit("/", 1)[1]
    if not isinstance(material, unreal.Material) or material.get_path_name() != f"{MATERIAL}.{material_name}":
        raise RuntimeError(f"Missing the existing Niagara material {MATERIAL}")

    strokes = finisher_strokes()
    receipt = describe_geometry(strokes)
    GEOMETRY["author"](unreal, NAME, strokes, material)
    mesh = unreal.load_asset(PACKAGE)
    if not isinstance(mesh, unreal.StaticMesh) or mesh.get_path_name() != f"{PACKAGE}.{NAME}":
        raise RuntimeError(f"Cannot reload the Flurry finisher stream at {PACKAGE}")
    unreal.log(f"KNUCKLE_FLURRY_FINISHER_STREAM_MESH_READY {receipt}")
    return receipt


if __name__ == "__main__":
    main()

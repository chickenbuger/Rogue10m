"""Author the fist-rooted rising discharge mesh for Knuckle Cross."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
DISCHARGE = runpy.run_path(str(HERE / "PrepareKnuckleFighterDischargeMeshes.py"))
GEOMETRY = DISCHARGE["GEOMETRY"]
MATERIAL = DISCHARGE["MATERIAL"]
NAME = "SM_KnuckleCrossStorm"
PACKAGE = f"{DISCHARGE['FOLDER']}/{NAME}"


def rising_stroke(points, radius, phase, segments, depth_ratio):
    # Reorient the shared axial tube so its section stays transverse to local Z.
    axial_points = tuple((z, y, -x) for x, y, z in points)
    sample_axial, _, _ = DISCHARGE["path_stroke"](axial_points, radius, phase, segments=segments)

    def sample(t):
        (height, lateral, back), (_, lateral_axis, back_axis), width = sample_axial(t)
        return (-back, lateral, height), (-back_axis, lateral_axis, 0), width

    return sample, segments, depth_ratio


def storm_strokes():
    # The broad core opens into separate narrow tips across the forward and lateral axes.
    core = (
        rising_stroke(((-8, -4, -29), (0, 0, -14), (8, 2, 4), (12, 4, 23), (19, 3, 45),
                       (23, -4, 66), (35, -5, 85), (40, 0, 104), (49, 4, 119)),
                      17.2, 0.38, 24, 0.53),
        rising_stroke(((2, 4, -25), (5, 7, -14), (15, 11, 0), (24, 9, 14), (28, 15, 35),
                       (27, 21, 55), (34, 25, 71), (45, 34, 86), (54, 36, 101)),
                      12.0, 1.06, 24, 0.62),
        rising_stroke(((-3, -3, -18), (7, -9, -3), (17, -14, 16), (25, -21, 35),
                       (34, -24, 53), (47, -28, 65), (59, -29, 74), (69, -23, 81)),
                      9.0, 0.79, 20, 0.59),
    )
    filaments = (
        rising_stroke(((5, -2, -8), (13, -5, 15), (18, -10, 39), (26, -15, 61), (28, -23, 82),
                       (38, -31, 104), (51, -33, 118), (62, -38, 132), (77, -42, 147)),
                      2.6, 0.26, 16, 0.90),
        rising_stroke(((11, 4, 5), (14, 9, 30), (25, 20, 52), (30, 27, 75), (35, 32, 95),
                       (43, 39, 114), (58, 43, 124), (80, 45, 131)),
                      2.4, 1.04, 14, 0.85),
        rising_stroke(((18, 1, 34), (24, -1, 54), (31, 4, 72), (37, 12, 92),
                       (41, 18, 110), (43, 14, 129), (51, 20, 143)),
                      2.1, 0.64, 12, 0.92),
        rising_stroke(((25, -10, 44), (35, -14, 60), (45, -10, 73), (51, -13, 84),
                       (59, -18, 98), (73, -26, 106), (83, -30, 124)),
                      1.75, 1.57, 12, 0.88),
        rising_stroke(((18, -10, 16), (30, -25, 32), (42, -31, 46), (49, -40, 61),
                       (57, -44, 77), (68, -41, 94)),
                      1.65, 0.33, 10, 0.85),
        rising_stroke(((22, 18, 40), (31, 28, 55), (42, 35, 66), (55, 40, 77),
                       (68, 43, 91), (80, 46, 104)),
                      1.42, 0.89, 10, 0.85),
        rising_stroke(((34, 25, 71), (34, 30, 84), (31, 26, 97), (36, 32, 112), (44, 33, 129)),
                      1.25, 1.38, 8, 0.84),
    )
    return core + filaments


def describe_geometry(strokes):
    vertices, faces, _, _ = GEOMETRY["geometry"](strokes)
    bounds_min = [round(min(vertex[axis] for vertex in vertices), 2) for axis in range(3)]
    bounds_max = [round(max(vertex[axis] for vertex in vertices), 2) for axis in range(3)]
    if (len(faces) > 2500 or not all(math.isfinite(value) for value in bounds_min + bounds_max)
            or not (-16 <= bounds_min[0] <= 0 and 70 <= bounds_max[0] <= 90)
            or not (-50 <= bounds_min[1] <= -35 and 35 <= bounds_max[1] <= 50)
            or not (-35 <= bounds_min[2] <= -20 and 130 <= bounds_max[2] <= 150)):
        raise RuntimeError(f"Unexpected Cross storm bounds or triangle count: {bounds_min}, {bounds_max}, {len(faces)}")
    return {"package": PACKAGE, "material": MATERIAL, "strands": len(strokes),
            "vertices": len(vertices), "triangles": len(faces),
            "bounds_min_cm": bounds_min, "bounds_max_cm": bounds_max}


def main():
    import unreal

    actual_root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    if actual_root != PROJECT.resolve():
        raise RuntimeError(f"Wrong project for the Cross storm mesh: {actual_root}")
    material = unreal.load_asset(MATERIAL)
    material_name = MATERIAL.rsplit("/", 1)[1]
    if not isinstance(material, unreal.Material) or material.get_path_name() != f"{MATERIAL}.{material_name}":
        raise RuntimeError(f"Missing the existing Niagara material {MATERIAL}")

    strokes = storm_strokes()
    receipt = describe_geometry(strokes)
    GEOMETRY["author"](unreal, NAME, strokes, material)
    mesh = unreal.load_asset(PACKAGE)
    if not isinstance(mesh, unreal.StaticMesh) or mesh.get_path_name() != f"{PACKAGE}.{NAME}":
        raise RuntimeError(f"Cannot reload the Cross storm mesh at {PACKAGE}")
    unreal.log(f"KNUCKLE_CROSS_STORM_MESH_READY {receipt}")
    return receipt


if __name__ == "__main__":
    main()

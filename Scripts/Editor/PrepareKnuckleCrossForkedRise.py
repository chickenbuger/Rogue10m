"""Build the open blue-white branch paths for the Knuckle Cross release."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
CROSS = runpy.run_path(str(HERE / "PrepareKnuckleCrossStormMesh.py"))
GEOMETRY = CROSS["GEOMETRY"]
MATERIAL = CROSS["MATERIAL"]
NAME = "SM_KnuckleCrossForkedRise"
PACKAGE = f"{CROSS['DISCHARGE']['FOLDER']}/{NAME}"


def strokes():
    rising = CROSS["rising_stroke"]
    return (
        # The fist-facing foot of the glow holds together while its upper third tapers away.
        rising(((-5, 0, -16), (3, 0, -8), (8, 0, 4), (14, 1, 19), (19, 2, 36),
                (23, -1, 56), (28, 2, 78), (37, 2, 99), (44, 4, 130)), 6.4, .34, 24, .70),
        rising(((5, -1, -3), (10, -6, 10), (14, -13, 27), (13, -24, 44), (20, -32, 64),
                (27, -37, 86), (31, -37, 106), (42, -43, 140)), 3.8, .85, 22, .75),
        rising(((7, 5, -5), (12, 8, 9), (17, 15, 23), (18, 22, 43), (24, 28, 61),
                (27, 38, 83), (37, 44, 108), (55, 42, 127)), 3.9, 1.35, 22, .74),
        rising(((16, -15, 30), (24, -20, 50), (32, -20, 68), (42, -25, 79),
                (49, -37, 93), (52, -45, 109)), 2.35, 1.89, 15, .85),
        rising(((18, 13, 25), (25, 18, 40), (27, 20, 59), (33, 19, 78),
                (39, 25, 97), (46, 25, 114)), 2.25, 2.33, 15, .86),
        rising(((18, 1, 39), (15, -3, 54), (13, -9, 73), (18, -11, 89),
                (21, -10, 105), (28, -13, 123)), 1.9, 1.2, 15, .82),
        rising(((28, 38, 83), (37, 42, 94), (42, 47, 103), (53, 50, 112)),
               1.5, .13, 8, .90),
        # These lower side curls turn outward and down into the area occupied by the floor seal.
        rising(((8, -8, 5), (21, -14, 16), (31, -23, 19), (40, -32, 14),
                (48, -42, 7), (60, -49, -4)), 2.8, 2.64, 12, .68),
        rising(((8, 6, 2), (19, 14, 8), (30, 22, 13), (42, 33, 12),
                (54, 41, 5), (67, 44, -9)), 2.1, 3.05, 12, .76),
    )


def main():
    import unreal

    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if project != HERE.parents[1].resolve() or not levels or levels.is_in_play_in_editor():
        raise RuntimeError("Author the Cross's branches in the target project outside PIE")
    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Missing the owned Niagara mesh material at {MATERIAL}")
    branches = strokes()
    vertices, faces, _, _ = GEOMETRY["geometry"](branches)
    minimum = [round(min(point[axis] for point in vertices), 3) for axis in range(3)]
    maximum = [round(max(point[axis] for point in vertices), 3) for axis in range(3)]
    if (not all(map(math.isfinite, minimum + maximum)) or len(faces) > 2300
            or minimum[1] > -42 or maximum[1] < 45 or not 130 <= maximum[2] <= 143):
        raise RuntimeError(f"Unexpected Cross branch geometry: {minimum}, {maximum}, {len(faces)}")
    GEOMETRY["author"](unreal, NAME, branches, material)
    receipt = {"package": PACKAGE, "material": MATERIAL, "closed_strands": len(branches),
               "vertices": len(vertices), "triangles": len(faces), "min_cm": minimum, "max_cm": maximum}
    unreal.log(f"KNUCKLE_CROSS_FORKED_RISE_READY {receipt}")
    return receipt


if __name__ == "__main__":
    main()

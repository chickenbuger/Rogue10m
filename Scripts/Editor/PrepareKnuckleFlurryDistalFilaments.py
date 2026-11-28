"""Build the branched arc fragments at the leading edge of the Flurry release."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
DISCHARGE = runpy.run_path(str(HERE / "PrepareKnuckleFighterDischargeMeshes.py"))
GEOMETRY = DISCHARGE["GEOMETRY"]
MATERIAL = DISCHARGE["MATERIAL"]
NAME = "SM_KnuckleFlurryDistalFilaments"
PACKAGE = f"{DISCHARGE['FOLDER']}/{NAME}"


def radial_point(x, degrees, radius):
    angle = math.radians(degrees)
    return x, radius * math.cos(angle), 14 + .78 * radius * math.sin(angle)


def strokes():
    make_stroke = DISCHARGE["path_stroke"]
    arcs = []
    # Non-overlapping endpoints, staggered axial positions and a gap along the floor.
    spans = ((-39, 53, 81, -33), (17, 67, 93, -24), (84, 50, 94, -12),
             (133, 59, 86, -37), (194, 40, 94, -23))
    for index, (start, sweep, radius, base_x) in enumerate(spans):
        spine = []
        for knot in range(7):
            t = knot / 6
            angle = start + sweep * t + 4.1 * math.sin(knot * 2.29 + index * 1.7)
            reach = radius + 9 * math.sin(1.6 * knot + index) + 4 * math.sin(knot * 2.9)
            x = base_x + (32 + 4 * index) * t + 5.5 * math.sin(2.17 * knot + index)
            spine.append((x, angle, reach))
        points = [radial_point(*node) for node in spine]
        arcs.append(make_stroke(points, 2.35 + .25 * (index % 3), .62 * index, taper=.75))
        for branch, anchor in enumerate((2, 4)):
            x, angle, reach = spine[anchor]
            side = 1 if (index + branch) % 2 == 0 else -1
            fork = ((x, angle, reach),
                    (x + 8, angle + 6 * side, reach + 5),
                    (x + 19, angle + 10 * side, reach + 13),
                    (x + 27, angle + 21 * side, reach + 9),
                    (x + 34, angle + 25 * side, reach + 27))
            arcs.append(make_stroke([radial_point(*node) for node in fork], 1.22 + .3 * branch,
                                    .55 * index + branch, taper=.9))

    for index, (x, angle, reach) in enumerate(((-36, -17, 109), (12, 33, 112), (18, 72, 125),
                                               (7, 104, 131), (24, 151, 119), (2, 198, 114))):
        spark = (radial_point(x, angle, reach), radial_point(x + 9, angle + 5, reach + 1),
                 radial_point(x + 20, angle + 2, reach + 9))
        arcs.append(make_stroke(spark, .98 + .28 * (index % 2), .39 * index))
    return arcs


def main():
    import unreal

    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if project != HERE.parents[1].resolve() or not levels or levels.is_in_play_in_editor():
        raise RuntimeError("Author the Flurry fragments in the target project outside PIE")
    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Missing existing Knuckle energy material at {MATERIAL}")
    arcs = strokes()
    vertices, faces, _, _ = GEOMETRY["geometry"](arcs)
    lo = [round(min(point[axis] for point in vertices), 3) for axis in range(3)]
    hi = [round(max(point[axis] for point in vertices), 3) for axis in range(3)]
    if (not all(map(math.isfinite, lo + hi)) or len(faces) > 2500
            or not (lo[0] < -25 < 30 < hi[0] and lo[1] < -90 < 90 < hi[1]
                    and lo[2] < -20 < 90 < hi[2])):
        raise RuntimeError(f"Unexpected Flurry fragment geometry: {lo}, {hi}, {len(faces)}")
    GEOMETRY["author"](unreal, NAME, arcs, material)
    return {"package": PACKAGE, "material": MATERIAL, "closed_strands": len(arcs),
            "vertices": len(vertices), "triangles": len(faces), "min_cm": lo, "max_cm": hi}


if __name__ == "__main__":
    main()

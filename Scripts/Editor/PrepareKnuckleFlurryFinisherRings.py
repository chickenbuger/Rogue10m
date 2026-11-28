"""Author the three open energy rings used by the last Knuckle punch."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
DISCHARGE = runpy.run_path(str(HERE / "PrepareKnuckleFighterDischargeMeshes.py"))
GEOMETRY = DISCHARGE["GEOMETRY"]
MATERIAL = DISCHARGE["MATERIAL"]
NAME = "SM_KnuckleFlurryFinisherRings"
PACKAGE = f"{DISCHARGE['FOLDER']}/{NAME}"

# (start, sweep, radius, forward depth, axial twist, tube radius, phase, center height)
# Each front has two main arcs and a thin filament. The gaps rotate from front to front.
FRONTS = (
    ((-53, 140, 31, 19, 11, 2.10, .38, 1),
     (113, 151, 32, 20, -13, 1.80, 1.31, 1),
     (14, 83, 28, 12, 9, .88, 2.12, 1)),
    ((-76, 162, 49, 53, 17, 2.58, .51, -7),
     (112, 145, 48, 51, -16, 2.12, 1.57, -7),
     (151, 79, 43, 44, 11, 1.10, 2.35, -7)),
    ((-52, 171, 68, 91, 21, 2.70, .68, -17),
     (140, 143, 65, 92, -18, 2.32, 1.79, -17),
     (1, 110, 61, 82, 14, 1.24, 2.73, -17)),
)


def offset_arc(spec):
    sample_arc, segments, ratio = DISCHARGE["coil_arc"](*spec[:-1])
    center_height = spec[-1]

    def sample(t):
        (x, y, z), normal, width = sample_arc(t)
        return (x, y, z + center_height), normal, width

    return sample, round(segments * .86), ratio


def describe_geometry(strokes):
    vertices, faces, _, _ = GEOMETRY["geometry"](strokes)
    low = [round(min(vertex[axis] for vertex in vertices), 2) for axis in range(3)]
    high = [round(max(vertex[axis] for vertex in vertices), 2) for axis in range(3)]
    if (not all(math.isfinite(value) for value in low + high)
            or not (0 <= low[0] < 24 and 90 <= high[0] < 117)
            or not (low[1] < -59 and high[1] > 59 and low[2] < -63 and high[2] > 35)
            or len(faces) > 2300):
        raise RuntimeError(f"Unexpected bounds or triangle count for {PACKAGE}: {low}, {high}, {len(faces)}")
    return {"mesh": PACKAGE, "material": MATERIAL, "fronts": len(FRONTS), "strands": len(strokes),
            "vertices": len(vertices), "triangles": len(faces), "bounds_min_cm": low, "bounds_max_cm": high}


def main():
    import unreal

    actual_root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    if actual_root != PROJECT.resolve():
        raise RuntimeError(f"Wrong project for the Flurry finisher rings: {actual_root}")
    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Cannot load the existing energy material: {MATERIAL}")
    strokes = tuple(offset_arc(spec) for front in FRONTS for spec in front)
    receipt = describe_geometry(strokes)
    GEOMETRY["author"](unreal, NAME, strokes, material)
    unreal.log(f"KNUCKLE_FLURRY_FINISHER_RINGS_MESH_READY {receipt}")
    return receipt


if __name__ == "__main__":
    main()

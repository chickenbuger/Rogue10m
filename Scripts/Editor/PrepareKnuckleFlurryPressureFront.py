"""Author two closed, staggered pressure arcs around the start of the last Knuckle punch."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
GEOMETRY = runpy.run_path(str(HERE / "PrepareKnuckleWuxiaMeshes.py"))
FOLDER = GEOMETRY["FOLDER"]
NAME = "SM_KnuckleFlurryPressureFront"
MATERIAL = f"{FOLDER}/M_KnuckleFlurryTerminalSurge"


def arc(start, sweep, radius, depth, travel, width, phase, height):
    start, sweep = math.radians(start), math.radians(sweep)

    def sample(t):
        angle = start + sweep * t
        taper = math.sin(math.pi * t)
        bulge = radius * (1 + .10 * math.sin(3 * angle + phase) + .04 * math.sin(7 * angle))
        axial = depth + travel * t + 12 * taper + 4.7 * math.sin(2 * angle + phase)
        point = (axial, bulge * math.cos(angle), height + .83 * bulge * math.sin(angle))
        cross_section = width * taper ** .65 * (1 + .14 * math.sin(8 * angle + phase))
        return point, (0, math.cos(angle), math.sin(angle)), cross_section

    return sample, max(12, round(abs(math.degrees(sweep)) / 5.5)), .86


def strokes():
    # The unequal, axially separated arcs leave the lower approach and the pale center open.
    return (
        arc(-48, 169, 72, 13, 57, 11.5, .67, 8),
        arc(132, 107, 62, 34, 48, 8.4, 1.64, 10),
    )


def describe_geometry(source):
    vertices, faces, _, _ = GEOMETRY["geometry"](source)
    lower = [round(min(axis), 3) for axis in zip(*vertices)]
    upper = [round(max(axis), 3) for axis in zip(*vertices)]
    if (not all(math.isfinite(value) for value in (*lower, *upper))
            or not (0 < lower[0] < 24 and 65 < upper[0] < 100
                    and lower[1] < -60 and upper[1] > 60 and lower[2] < -32 and upper[2] > 58)
            or not 600 < len(faces) <= 1150):
        raise RuntimeError(f"Unexpected pressure-front geometry: {lower}, {upper}, {len(faces)} triangles")
    return {"mesh": f"{FOLDER}/{NAME}", "material": MATERIAL, "arcs": len(source),
            "vertices": len(vertices), "triangles": len(faces), "min_cm": lower, "max_cm": upper}


def main():
    import unreal

    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if project != HERE.parents[1].resolve() or not levels or levels.is_in_play_in_editor():
        raise RuntimeError("Author the pressure front in the isolated project outside PIE")
    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Missing existing pressure-front material at {MATERIAL}")
    source = strokes()
    report = describe_geometry(source)
    GEOMETRY["author"](unreal, NAME, source, material)
    unreal.log(f"KNUCKLE_FLURRY_PRESSURE_FRONT_MESH_READY {report}")
    return report


if __name__ == "__main__":
    main()

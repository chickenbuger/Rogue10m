"""Author the open fronts, curved stream and pressure wake for the terminal Knuckle release."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
DISCHARGE = runpy.run_path(str(HERE / "PrepareKnuckleFighterDischargeMeshes.py"))
GEOMETRY = DISCHARGE["GEOMETRY"]
MATERIAL = DISCHARGE["MATERIAL"]
FOLDER = DISCHARGE["FOLDER"]
FRONT = "SM_KnuckleFlurryTravelingFront"
STREAM = "SM_KnuckleFlurryTravelingStream"
SURGE = "SM_KnuckleFlurryTerminalSurge"
ROLLING_SURGE = "SM_KnuckleFlurryRollingSurge"
PRESSURE = "SM_KnuckleFlurryPressureWake"

# X runs down the punch. The end settles close to the floor before the residual wake.
CENTER = (
    (-2, 0, 0), (14, 0, -1), (32, 2, -3), (55, -1, -5), (77, -3, -10),
    (101, 0, -15), (123, 3, -23), (144, 4, -35), (166, 2, -50), (187, -1, -68),
    (208, -3, -84), (229, -1, -94), (252, 2, -97), (275, 4, -96),
    (300, 0, -97), (324, -2, -97),
)


def front_strokes():
    arc = DISCHARGE["coil_arc"]
    # The openings are unequal and interrupt the bottom so the range and ground can show through.
    return (
        arc(-52, 195, 51, -2, 16, 3.6, .44),
        arc(156, 103, 49, 2, -21, 2.25, 1.72),
        arc(222, 59, 44, -4, 14, 1.65, 2.36),
        arc(15, 71, 43, -9, 16, .91, 1.15),
        arc(154, 56, 56, 8, -12, 1.03, 2.81),
    )


def stream_strokes():
    stroke = DISCHARGE["path_stroke"]
    wrapped = []
    for phase, radius in ((.15, 2.65), (math.pi + .15, 2.25)):
        strand = []
        for x, y, z in CENTER:
            progress = max(0.0, x) / CENTER[-1][0]
            swell = math.sin(math.pi * progress) ** 1.22
            angle = phase + progress * 7.7
            strand.append((x, y + math.cos(angle) * 27.5 * swell, z + math.sin(angle) * 17.0 * swell))
        wrapped.append(stroke(tuple(strand), radius, phase, taper=.57))
    forks = (
        (CENTER[4], (95, -10, -11), (116, -22, -14), (134, -24, -24), (158, -28, -32)),
        (CENTER[5], (108, 8, -13), (128, 13, -13), (150, 24, -20), (172, 29, -30)),
        (CENTER[7], (157, -6, -38), (171, -18, -48), (189, -27, -65), (210, -24, -78)),
        (CENTER[9], (205, 6, -72), (226, 17, -79), (250, 25, -87), (278, 27, -91)),
        (CENTER[11], (239, -8, -93), (255, -16, -92), (274, -24, -93), (294, -20, -96)),
    )
    return (
        stroke(CENTER, 7.4, .23, taper=.40),
        *wrapped,
        *(stroke(points, 1.18 + .10 * index, .47 + .38 * index)
          for index, points in enumerate(forks)),
    )


def surge_strokes():
    # Keep the first section on the fist, then carry a continuous oval section through the fronts.
    # The asymmetric fins peel away from the body before the leading tip drops toward the floor.
    center = (
        (-2, 0, 0), (18, 0, 0), (39, -1, -2), (63, -4, -5), (91, -5, -8),
        (123, -1, -11), (158, 4, -14), (194, 5, -17), (229, 1, -22),
        (262, -4, -30), (294, -7, -42), (320, -5, -53), (344, 0, -63), (365, 4, -68),
    )
    stroke = DISCHARGE["path_stroke"]
    body, segments, _ = stroke(center, 15.4, .22, taper=.74)
    left = (center[3], (88, -14, -3), (121, -23, 2), (162, -30, -2),
            (209, -29, -15), (252, -20, -32), (284, -15, -45), center[11])
    right = (center[4], (125, 12, -5), (163, 23, -6), (203, 28, -12),
             (242, 25, -23), (284, 13, -41), (315, 9, -53), center[12])
    return (body, segments, .63), stroke(left, 4.6, .43), stroke(right, 3.8, 1.18)


def rolling_surge_strokes():
    # Each knot stores the axial position, center offsets and section radius.
    # Keep the first bend at the fist narrow, then vary the radius and close the nose over a short span.
    sections = (
        (-2, 0, 0, 0), (13, 0, 0, 4), (39, -1, -2, 7.5), (63, -4, -5, 10),
        (91, -5, -8, 12), (123, -1, -9, 17), (151, 4, -11, 20), (178, 7, -15, 16),
        (211, 2, -18, 21), (243, -5, -24, 23), (271, -10, -32, 18), (294, -9, -39, 20),
        (319, -4, -46, 15), (342, 1, -51, 14), (356, 5, -55, 11), (363, 6, -58, 7),
        (368, 6, -61, 0),
    )

    def body(t):
        x = sections[0][0] + t * (sections[-1][0] - sections[0][0])
        left, right = next((a, b) for a, b in zip(sections, sections[1:]) if x <= b[0])
        blend = (x - left[0]) / (right[0] - left[0])
        y, z, radius = (a + (b - a) * blend for a, b in zip(left[1:], right[1:]))
        roll = .22 + 1.56 * t
        return (x, y, z), (0, math.cos(roll), math.sin(roll)), radius

    # The outer flows peel independently. Their endpoints never converge at the main tip.
    upper = (
        (59, -3, -2), (91, -15, 2), (125, -29, 13), (161, -36, 17),
        (197, -34, 13), (226, -28, 14), (255, -37, 4), (283, -37, -3), (313, -30, -14),
    )
    lower = (
        (82, -1, -7), (116, 15, -10), (147, 28, -14), (172, 29, -24),
        (201, 38, -26), (225, 45, -33), (249, 37, -37), (278, 35, -43),
    )
    stroke = DISCHARGE["path_stroke"]
    return (body, 44, .76), stroke(upper, 9.0, .38, taper=.68), stroke(lower, 7.2, 1.08, taper=.61)


def pressure_shell(start, sweep, x_start, length, spread, rise, thickness, phase):
    """A closed, tapered crescent whose turning edge sweeps ahead of its root."""
    start = math.radians(start)
    sweep = math.radians(sweep)

    def sample(t):
        envelope = math.sin(math.pi * t)
        angle = start + sweep * t
        ripple = 2.4 * math.sin(7 * angle + phase) * envelope
        radius = 19 + spread * envelope ** .77 + ripple
        point = (x_start + length * t + 12 * envelope,
                 radius * math.cos(angle), rise + .64 * radius * math.sin(angle) - 10 * t)
        broad_axis = (0, math.cos(angle), math.sin(angle))
        width = thickness * envelope ** .64 * (1 + .13 * math.sin(10 * angle + phase))
        return point, broad_axis, width

    return sample, 24, .53


def pressure_strokes():
    stroke = DISCHARGE["path_stroke"]
    return (
        pressure_shell(-44, 165, 34, 125, 53, 9, 12.0, .29),
        pressure_shell(161, 113, 62, 109, 52, 7, 8.4, 1.35),
        stroke(((18, 0, 1), (41, 8, -2), (65, 23, 0), (89, 42, 7), (111, 46, 14)),
               3.6, .41, taper=.63),
        stroke(((29, 0, -1), (53, -9, 0), (84, -23, 10), (108, -43, 16), (128, -56, 11)),
               2.55, 1.82, taper=.70),
    )


def build(unreal, name, strokes, material):
    vertices, faces, _, _ = GEOMETRY["geometry"](strokes)
    lower = [round(min(vertex[axis] for vertex in vertices), 3) for axis in range(3)]
    upper = [round(max(vertex[axis] for vertex in vertices), 3) for axis in range(3)]
    if not all(math.isfinite(number) for number in (*lower, *upper)) or not 0 < len(faces) <= 2200:
        raise RuntimeError(f"Unexpected mesh data for {name}: {lower}, {upper}, {len(faces)}")
    if name == FRONT:
        expected = lower[0] >= -30 and upper[0] <= 31 and lower[1] < -50 and upper[1] > 45
    elif name == STREAM:
        expected = -8 < lower[0] <= 0 and 320 < upper[0] < 330 and -116 < lower[2] < -95 and upper[2] < 12
    elif name == SURGE:
        expected = (-6 < lower[0] <= 0 and 360 < upper[0] < 370 and -80 < lower[2] < -64
                    and lower[1] < -30 and upper[1] > 28)
    elif name == ROLLING_SURGE:
        expected = (-6 < lower[0] <= 0 and 365 < upper[0] < 375 and -78 < lower[2] < -55
                    and lower[1] < -38 and upper[1] > 43 and upper[2] > 19)
    else:
        expected = 10 < lower[0] < 30 and 155 < upper[0] < 180 and lower[1] < -60 and upper[1] > 50
    if not expected:
        raise RuntimeError(f"Unexpected forward or lateral bounds for {name}: {lower}, {upper}")
    GEOMETRY["author"](unreal, name, strokes, material)
    return {"path": f"{FOLDER}/{name}", "material": material.get_path_name(), "vertices": len(vertices),
            "triangles": len(faces), "min_cm": lower, "max_cm": upper}


def author_rolling_surge():
    import unreal

    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if project != HERE.parents[1].resolve() or not editor or editor.is_in_play_in_editor():
        raise RuntimeError("Author the rolling surge mesh in the isolated project outside PIE")
    energy_material = runpy.run_path(str(HERE / "PrepareKnuckleEnergyMaterial.py"))
    material = energy_material["author"](energy_material["ROLLING_SURGE_NAME"])
    return build(unreal, ROLLING_SURGE, rolling_surge_strokes(), material)


def main():
    import unreal

    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    editor = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if project != HERE.parents[1].resolve() or not editor or editor.is_in_play_in_editor():
        raise RuntimeError("Author the release meshes in the isolated project outside PIE")
    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Missing existing Knuckle energy material at {MATERIAL}")
    receipt = {name: build(unreal, name, strokes, material)
               for name, strokes in ((FRONT, front_strokes()), (STREAM, stream_strokes()),
                                     (PRESSURE, pressure_strokes()))}
    energy_material = runpy.run_path(str(HERE / "PrepareKnuckleEnergyMaterial.py"))
    surge_material = energy_material["author"](energy_material["SURGE_NAME"])
    receipt[SURGE] = build(unreal, SURGE, surge_strokes(), surge_material)
    rolling_material = energy_material["author"](energy_material["ROLLING_SURGE_NAME"])
    receipt[ROLLING_SURGE] = build(unreal, ROLLING_SURGE, rolling_surge_strokes(), rolling_material)
    unreal.log(f"KNUCKLE_FLURRY_TRAVELING_MESHES_READY {receipt}")
    return receipt


if __name__ == "__main__":
    main()

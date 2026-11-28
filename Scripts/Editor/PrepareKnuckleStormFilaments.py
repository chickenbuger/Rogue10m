"""Build the original branching filament mesh for the Knuckle strike effects."""
import math
from pathlib import Path
import runpy


NAME = "SM_KnuckleStormFilaments"
BRUSH = runpy.run_path(str(Path(__file__).with_name("PrepareKnuckleWuxiaMeshes.py")))

# The main strand starts behind the particle pivot and pulls forward along +X.
# Shorter strands split from it at distinct depths, with fine sparks in the gaps.
SPINE = (
    (-68, 0.4, -0.9), (-59, 0.1, 0.8), (-52, -1.9, 1.3), (-43, 2.1, -1.6),
    (-32, 3.0, -0.9), (-23, 0.4, 2.1), (-16, -2.2, 0.4), (-7, -0.6, -1.9),
    (3, 2.8, -3.3), (13, 3.7, -0.2), (25, 0.1, 1.7), (38, -2.5, 2.5),
    (47, -1.0, 0.5), (58, 1.5, -2.2), (67, 0.0, -0.3), (74, 0.5, 0.6),
)

FORKS = (
    ((SPINE[3], (-36, -2.4, 0.1), (-27, -4.2, 1.4), (-20, -4.0, 4.9),
      (-12, -8.1, 6.8), (-3, -8.6, 8.2)), 0.94, 2.1),
    ((SPINE[5], (-15, 2.0, 4.2), (-5, 3.0, 7.0), (4, 1.7, 9.5),
      (12, 4.0, 10.7), (22, 4.6, 12.6)), 1.06, 0.3),
    ((SPINE[9], (19, 5.5, -3.3), (28, 7.1, -4.8), (37, 6.0, -8.5),
      (48, 9.9, -7.6), (58, 12.4, -9.5)), 1.12, 1.6),
    ((SPINE[11], (45, -4.7, 4.6), (55, -6.4, 3.9), (64, -8.3, 6.1),
      (71, -10.6, 7.5)), 0.83, 2.9),
)

SPARKS = (
    (((-45, 7.1, -4.0), (-40, 8.2, -5.2), (-34, 10.6, -4.5)), 0.76, 0.1),
    (((-32, -7.1, 8.0), (-26, -10.5, 9.4), (-21, -12.2, 9.0)), 0.74, 1.8),
    (((-10, 6.8, 10.2), (-3, 8.5, 11.0), (3, 8.3, 13.4)), 0.76, 0.8),
    (((8, -7.8, -5.4), (13, -9.1, -5.8), (20, -10.0, -7.1)), 0.78, 2.3),
    (((31, 10.3, -2.6), (37, 13.6, -3.0), (42, 14.8, -4.1)), 0.73, 1.1),
    (((52, -9.2, 0.8), (57, -10.9, 1.1), (62, -12.1, 1.7)), 0.73, 2.6),
)


def tapered_polyline(points, radius, phase):
    def sample(t):
        position = t * (len(points) - 1)
        index = min(int(position), len(points) - 2)
        alpha = position - index
        point = tuple(a + (b - a) * alpha for a, b in zip(points[index], points[index + 1]))
        angle = phase + 0.9 * t
        taper = math.sin(math.pi * t) ** 0.39
        pulse = 0.93 + 0.11 * math.cos(math.tau * 3 * t + phase)
        return point, (0, math.cos(angle), math.sin(angle)), radius * taper * pulse

    return sample


def strokes():
    strands = ((SPINE, 1.72, 0.6), *FORKS, *SPARKS)
    return [(tapered_polyline(points, radius, phase), 2 * (len(points) - 1), 0.79)
            for points, radius, phase in strands]


def main():
    import unreal

    material = unreal.load_asset(BRUSH["MATERIAL"])
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Prepare the energy material first: {BRUSH['MATERIAL']}")
    BRUSH["author"](unreal, NAME, strokes(), material)
    print(f"RESULT=KNUCKLE_STORM_FILAMENTS_READY path={BRUSH['FOLDER']}/{NAME}")


if __name__ == "__main__":
    main()

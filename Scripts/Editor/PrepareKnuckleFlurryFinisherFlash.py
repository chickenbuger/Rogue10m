"""Author a narrower core and long tapered rays for the Flurry's final flash."""

from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
SOURCE = runpy.run_path(str(HERE / "PrepareKnuckleImpactFlash.py"))
BRUSH = SOURCE["BRUSH"]
MATERIAL = f"{SOURCE['FOLDER']}/{SOURCE['MATERIAL_NAME']}"
NAME = "SM_KnuckleFlurryFinisherFlash"


def scaled_stroke(stroke, axes, width_factor, *, bias_forward=0.0):
    sample, segments, depth_ratio = stroke

    def scaled(t):
        position, side, width = sample(t)
        x, y, z = (point * axis for point, axis in zip(position, axes, strict=True))
        tangent_side = BRUSH["unit"](tuple(component * axis for component, axis in zip(side, axes, strict=True)))
        return (x + bias_forward, y, z), tangent_side, width * width_factor

    return scaled, segments, depth_ratio


def main():
    import unreal

    actual_root = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    if actual_root != PROJECT.resolve():
        raise RuntimeError(f"Wrong project for the Flurry impact flash: {actual_root}")
    material = unreal.load_asset(MATERIAL)
    if not isinstance(material, unreal.Material):
        raise RuntimeError(f"Cannot load existing flash material {MATERIAL}")

    center = scaled_stroke(SOURCE["core"](), (1.28, 1.0, 1.0), .57, bias_forward=2.5)
    rays = tuple(scaled_stroke(ray, (1.22, 1.08, .88), .85) for ray in SOURCE["impact_rays"]())
    strokes = (center, *rays)
    vertices, faces, _, _ = BRUSH["geometry"](strokes)
    BRUSH["author"](unreal, NAME, strokes, material)
    unreal.log(f"KNUCKLE_FINISHER_FLASH_MESH_READY vertices={len(vertices)} triangles={len(faces)} material={MATERIAL}")


if __name__ == "__main__":
    main()

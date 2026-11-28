"""Author the depth-tested volumetric flash used at a Knuckle contact."""

import math
from pathlib import Path
import runpy


HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
BRUSH = runpy.run_path(str(HERE / "PrepareKnuckleWuxiaMeshes.py"))
FOLDER = BRUSH["FOLDER"]
MATERIAL_NAME = "M_KnuckleImpactFlash"
MESH_NAME = "SM_KnuckleImpactFlash"
MATERIAL_TAG = "Rogue10m.KnuckleImpactFlashVersion"
VERSION = "1"
IN_PROGRESS = "authoring"
EMISSIVE_STRENGTH = 7.1
RIM_EXPONENT = 0.8
RIM_BASE = 0.012
INTERSECTION_FADE_CM = 2.6


def core():
    def sample(t):
        angle = math.pi * t
        return (-16.0 * math.cos(angle), 0.0, 0.0), (0.0, 1.0, 0.0), 15.2 * math.sin(angle)

    return sample, 18, 0.89


def impact_rays():
    add, scale, unit, cross = (BRUSH[key] for key in ("add", "scale", "unit", "cross"))
    reaches = (39.0, 32.0, 37.0, 30.0, 34.0, 38.0, 31.0, 35.0, 29.0, 33.0)
    rays = []
    for index, reach in enumerate(reaches):
        axial = 2.0 * (index + 0.5) / len(reaches) - 1.0
        angle = index * math.pi * (3.0 - math.sqrt(5.0)) + 0.33
        lateral = math.sqrt(1.0 - axial * axial)
        direction = (axial, lateral * math.cos(angle), lateral * math.sin(angle))
        side = unit(cross(direction, (0, 0, 1) if abs(direction[2]) < 0.86 else (1, 0, 0)))
        width = (2.1, 1.43, 1.16, 1.82)[index % 4]
        curl = (2.1, -1.5, 0.86)[index % 3]

        def sample(t, axis=direction, across=side, end=reach, thickness=width, bow=curl):
            envelope = math.sin(math.pi * t)
            distance = 8.0 + (end - 8.0) * t
            position = add(scale(axis, distance), scale(across, bow * envelope))
            return position, across, thickness * envelope ** 0.55 * (1.38 - 0.92 * t)

        rays.append((sample, 6, 0.72))
    return tuple(rays)


def describe_mesh(strokes):
    vertices, triangles, _, _ = BRUSH["geometry"](strokes)
    center, _, _, _ = BRUSH["geometry"](strokes[:1])

    def bounds(points):
        axes = tuple(zip(*points, strict=True))
        return [round(min(axis), 3) for axis in axes], [round(max(axis), 3) for axis in axes]

    low, high = bounds(vertices)
    core_low, core_high = bounds(center)
    return {
        "package": f"{FOLDER}/{MESH_NAME}",
        "bounds_min_cm": low,
        "bounds_max_cm": high,
        "core_size_cm": [round(end - start, 3) for start, end in zip(core_low, core_high, strict=True)],
        "vertices": len(vertices),
        "triangles": len(triangles),
        "tapered_rays": len(strokes) - 1,
    }


def prepare_material(unreal):
    assets = unreal.EditorAssetLibrary
    graph = unreal.MaterialEditingLibrary
    path = f"{FOLDER}/{MATERIAL_NAME}"
    package = PROJECT / "Content" / f"{path.removeprefix('/Game/')}.uasset"
    usage = unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES
    properties = {
        "blend_mode": unreal.BlendMode.BLEND_ADDITIVE,
        "shading_model": unreal.MaterialShadingModel.MSM_UNLIT,
        "two_sided": False,
        "disable_depth_test": False,
    }
    if assets.does_asset_exist(path):
        material = unreal.load_asset(path)
        if not isinstance(material, unreal.Material):
            raise RuntimeError(f"Unexpected asset at {path}")
        revision = assets.get_metadata_tag(material, MATERIAL_TAG)
        if revision == VERSION:
            if (not graph.has_material_usage(material, usage)
                    or any(material.get_editor_property(key) != value for key, value in properties.items())):
                raise RuntimeError(f"Flash material configuration changed at {path}")
            if not package.is_file() and not assets.save_loaded_asset(material, only_if_is_dirty=False):
                raise RuntimeError(f"Cannot save {path}")
            return material
        if revision != IN_PROGRESS or package.is_file():
            raise RuntimeError(f"Unexpected material version at {path}")
        graph.delete_all_material_expressions(material)
    else:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            MATERIAL_NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        raise RuntimeError(f"Cannot create {path}")
    assets.set_metadata_tag(material, MATERIAL_TAG, IN_PROGRESS)
    material.set_editor_properties(properties)

    def node(expression, x, y, **settings):
        result = graph.create_material_expression(material, expression, x, y)
        if not result:
            raise RuntimeError(f"Cannot create {expression} in {path}")
        if settings:
            result.set_editor_properties(settings)
        return result

    color = node(unreal.MaterialExpressionParticleColor, -1000, -320)
    strength = node(unreal.MaterialExpressionScalarParameter, -1000, -485,
                    parameter_name="EmissiveStrength", default_value=EMISSIVE_STRENGTH)
    emission = node(unreal.MaterialExpressionMultiply, -420, -350)
    rim = node(unreal.MaterialExpressionFresnel, -1260, 215,
               exponent=RIM_EXPONENT, base_reflect_fraction=RIM_BASE)
    front = node(unreal.MaterialExpressionOneMinus, -1000, 215)
    age = node(unreal.MaterialExpressionParticleRelativeTime, -1260, 20)
    remaining = node(unreal.MaterialExpressionOneMinus, -1000, 20)
    particle_alpha = node(unreal.MaterialExpressionMultiply, -770, 35)
    opacity = node(unreal.MaterialExpressionMultiply, -500, 155)
    contact = node(unreal.MaterialExpressionDepthFade, -240, 155, fade_distance_default=INTERSECTION_FADE_CM)

    # Face-on normals fill the flash center, and the silhouette fades before intersecting the target.
    links = (
        (color, "RGB", emission, "A"), (strength, "", emission, "B"),
        (rim, "", front, ""), (age, "", remaining, ""),
        (color, "A", particle_alpha, "A"), (remaining, "", particle_alpha, "B"),
        (front, "", opacity, "A"), (particle_alpha, "", opacity, "B"),
        (opacity, "", contact, "Opacity"),
    )
    for source, output, target, slot in links:
        if not graph.connect_material_expressions(source, output, target, slot):
            raise RuntimeError(f"Cannot connect {source.get_name()} to {target.get_name()}.{slot}")
    if not (graph.connect_material_property(emission, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            and graph.connect_material_property(contact, "", unreal.MaterialProperty.MP_OPACITY)):
        raise RuntimeError(f"Cannot connect outputs for {path}")

    graph.set_base_material_usage(material, usage)
    issues = list(graph.recompile_material(material) or [])
    if issues or not graph.has_material_usage(material, usage):
        raise RuntimeError(f"Cannot compile Niagara mesh material {path}: {issues}")
    assets.set_metadata_tag(material, MATERIAL_TAG, VERSION)
    if not assets.save_loaded_asset(material, only_if_is_dirty=False):
        raise RuntimeError(f"Cannot save {path}")
    return material


def main():
    import unreal

    current = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    if current != PROJECT.resolve():
        raise RuntimeError(f"Wrong project for Knuckle impact flash: {current}")
    strokes = (core(), *impact_rays())
    receipt = describe_mesh(strokes)
    material = prepare_material(unreal)
    BRUSH["author"](unreal, MESH_NAME, strokes, material)
    receipt["material"] = {
        "object_path": material.get_path_name(),
        "emissive_strength": EMISSIVE_STRENGTH,
        "inverse_fresnel_exponent": RIM_EXPONENT,
        "fresnel_base_fraction": RIM_BASE,
        "depth_fade_cm": INTERSECTION_FADE_CM,
    }
    unreal.log(f"RESULT=KNUCKLE_IMPACT_FLASH_READY mesh={receipt['package']} material={material.get_path_name()}")
    return receipt


if __name__ == "__main__":
    main()

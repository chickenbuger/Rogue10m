"""Author the depth-tested Niagara mesh material for the Knuckle energy pulses."""
import os
from pathlib import Path

import unreal


FOLDER = "/Game/Rogue10m/VFX/Character/Combat/Knuckle"
NAME = "M_KnuckleEnergyVolume"
SURGE_NAME = "M_KnuckleFlurryTerminalSurge"
ROLLING_SURGE_NAME = "M_KnuckleFlurryRollingSurge"
TAG = "Rogue10m.KnuckleEnergyVolumeVersion"
VERSION = "1"
IN_PROGRESS = "authoring"
SURGE_FLOW_OPACITY = """
float axial = UV.x;
float angle = UV.y * 6.2831853;
float wave = sin(22.0 * axial - 7.8 * Age + 0.9 * sin(angle));
float filaments = sin(37.0 * axial - 13.0 * Age + 2.0 * angle + 1.25 * wave);
float brokenBand = saturate(0.55 + 0.28 * wave + 0.30 * filaments);
float body = lerp(0.47, 1.10, brokenBand);
float nearRoot = smoothstep(0.08, 0.29, axial);
float tip = 1.0 - 0.38 * smoothstep(0.82, 1.0, axial);
return lerp(1.0, body, nearRoot) * tip;
"""


def author(name=NAME):
    assets = unreal.EditorAssetLibrary
    graph = unreal.MaterialEditingLibrary
    usage = unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES
    rim_base, emissive_strength = {
        NAME: (.15, 2.2), SURGE_NAME: (.36, 2.0), ROLLING_SURGE_NAME: (.31, 2.05),
    }[name]
    path = f"{FOLDER}/{name}"
    package_file = Path(__file__).resolve().parents[2] / "Content" / f"{path.removeprefix('/Game/')}.uasset"
    properties = {
        "blend_mode": unreal.BlendMode.BLEND_ADDITIVE,
        "shading_model": unreal.MaterialShadingModel.MSM_UNLIT,
        "two_sided": False,
    }
    if assets.does_asset_exist(path):
        material = unreal.load_asset(path)
        if not isinstance(material, unreal.Material):
            raise RuntimeError(f"Unexpected existing material at {path}")
        revision = assets.get_metadata_tag(material, TAG)
        if revision == VERSION:
            if (not graph.has_material_usage(material, usage)
                    or any(material.get_editor_property(key) != value for key, value in properties.items())):
                raise RuntimeError(f"Material settings changed at {path}")
            if not package_file.exists() and not assets.save_loaded_asset(material, only_if_is_dirty=False):
                raise RuntimeError(f"Cannot save {path}")
            return material

        resume_unmarked = not revision and os.environ.get("ROGUE_KNUCKLE_ENERGY_RESUME_UNSAVED") == "1"
        if package_file.exists() or (revision != IN_PROGRESS and not resume_unmarked):
            raise RuntimeError(f"Unexpected existing material at {path}")
        graph.delete_all_material_expressions(material)
    else:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        raise RuntimeError(f"Cannot create {path}")
    assets.set_metadata_tag(material, TAG, IN_PROGRESS)
    material.set_editor_properties(properties)

    def node(expression, x, y, **settings):
        result = graph.create_material_expression(material, expression, x, y)
        if not result:
            raise RuntimeError(f"Cannot create {expression} in {path}")
        if settings:
            result.set_editor_properties(settings)
        return result

    particles = node(unreal.MaterialExpressionParticleColor, -850, -220)
    strength = node(unreal.MaterialExpressionScalarParameter, -850, -380,
                    parameter_name="EmissiveStrength", default_value=emissive_strength)
    emission = node(unreal.MaterialExpressionMultiply, -420, -280)

    rim = node(unreal.MaterialExpressionFresnel, -850, -5, exponent=2.15, base_reflect_fraction=rim_base)
    age = node(unreal.MaterialExpressionParticleRelativeTime, -1080, 235)
    remaining = node(unreal.MaterialExpressionOneMinus, -850, 235)
    fade = node(unreal.MaterialExpressionMultiply, -630, 125)
    opacity = node(unreal.MaterialExpressionMultiply, -420, 30)
    intersection = node(unreal.MaterialExpressionDepthFade, -190, 30, fade_distance_default=5.0)

    # Real mesh normals shape the brighter rim. Keep the front face faint so overlapping
    # lobes still read as separate volumes, and soften intersections with characters.
    links = [
        (particles, "RGB", emission, "A"), (strength, "", emission, "B"),
        (age, "", remaining, ""), (particles, "A", fade, "A"), (remaining, "", fade, "B"),
        (rim, "", opacity, "A"), (fade, "", opacity, "B"),
    ]
    depth_input = opacity
    if name == ROLLING_SURGE_NAME:
        coordinates = node(unreal.MaterialExpressionTextureCoordinate, -1080, 430)
        inputs = []
        for label in ("UV", "Age"):
            entry = unreal.CustomInput()
            entry.set_editor_property("input_name", label)
            inputs.append(entry)
        movement = node(unreal.MaterialExpressionCustom, -820, 435, inputs=inputs, code=SURGE_FLOW_OPACITY,
                        output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                        description="Rolling bands along the mesh")
        depth_input = node(unreal.MaterialExpressionMultiply, -280, 205)
        links.extend(((coordinates, "", movement, "UV"), (age, "", movement, "Age"),
                      (movement, "", depth_input, "A"), (opacity, "", depth_input, "B")))
    links.append((depth_input, "", intersection, "Opacity"))
    for source, output, target, slot in links:
        if not graph.connect_material_expressions(source, output, target, slot):
            raise RuntimeError(f"Cannot connect {source.get_name()} to {target.get_name()}.{slot}")
    if not graph.connect_material_property(emission, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"Cannot connect emission for {path}")
    if not graph.connect_material_property(intersection, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"Cannot connect opacity for {path}")

    graph.set_base_material_usage(material, usage)
    issues = list(graph.recompile_material(material) or [])
    if issues or not graph.has_material_usage(material, usage):
        raise RuntimeError(f"Cannot compile Niagara mesh material {path}: {issues}")
    assets.set_metadata_tag(material, TAG, VERSION)
    if not assets.save_loaded_asset(material, only_if_is_dirty=False):
        raise RuntimeError(f"Cannot save {path}")
    return material


if __name__ == "__main__":
    material = author()
    print(f"RESULT=KNUCKLE_ENERGY_MATERIAL_READY path={material.get_path_name()}")

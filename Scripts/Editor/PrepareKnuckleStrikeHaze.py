"""Author the soft translucent mesh material for the Knuckle impact haze."""
from pathlib import Path

import unreal


FOLDER = "/Game/Rogue10m/VFX/Character/Combat/Knuckle"
NAME = "M_KnuckleStrikeHaze"
SMOKE_TEXTURE = "/Game/StarterContent/Textures/T_Smoke_Tiled_D.T_Smoke_Tiled_D"
TAG = "Rogue10m.KnuckleStrikeHazeVersion"
VERSION = "1"
IN_PROGRESS = "authoring"


def author():
    assets = unreal.EditorAssetLibrary
    graph = unreal.MaterialEditingLibrary
    path = f"{FOLDER}/{NAME}"
    package_file = Path(__file__).resolve().parents[2] / "Content" / f"{path.removeprefix('/Game/')}.uasset"
    usage = unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES
    properties = {
        "blend_mode": unreal.BlendMode.BLEND_TRANSLUCENT,
        "shading_model": unreal.MaterialShadingModel.MSM_UNLIT,
        "two_sided": False,
    }
    texture = unreal.load_asset(SMOKE_TEXTURE)
    if not isinstance(texture, unreal.Texture2D):
        raise RuntimeError(f"Cannot load the existing smoke texture: {SMOKE_TEXTURE}")

    if assets.does_asset_exist(path):
        material = unreal.load_asset(path)
        if not isinstance(material, unreal.Material):
            raise RuntimeError(f"Unexpected existing material at {path}")
        version = assets.get_metadata_tag(material, TAG)
        if version == VERSION:
            if (not graph.has_material_usage(material, usage)
                    or any(material.get_editor_property(key) != value for key, value in properties.items())):
                raise RuntimeError(f"Haze material settings changed at {path}")
            if not package_file.exists() and not assets.save_loaded_asset(material, only_if_is_dirty=False):
                raise RuntimeError(f"Cannot save {path}")
            return material
        if version != IN_PROGRESS or package_file.exists():
            raise RuntimeError(f"Unexpected existing material version at {path}")
        graph.delete_all_material_expressions(material)
    else:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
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

    color = node(unreal.MaterialExpressionParticleColor, -960, -240)
    sampler = (unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if texture.get_editor_property("srgb")
               else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    smoke = node(unreal.MaterialExpressionTextureSample, -960, 0, texture=texture, sampler_type=sampler)
    rim = node(unreal.MaterialExpressionFresnel, -1180, 250, exponent=0.78, base_reflect_fraction=0.0)
    body = node(unreal.MaterialExpressionOneMinus, -955, 255)
    age = node(unreal.MaterialExpressionParticleRelativeTime, -1180, 420)
    remaining = node(unreal.MaterialExpressionOneMinus, -955, 420)
    mask = node(unreal.MaterialExpressionMultiply, -690, 125)
    fade = node(unreal.MaterialExpressionMultiply, -690, 330)
    opacity = node(unreal.MaterialExpressionMultiply, -440, 155)
    contact = node(unreal.MaterialExpressionDepthFade, -215, 155, fade_distance_default=14.0)

    # Fill the center of the sphere with mottled smoke and fade its rim and surface contacts.
    links = (
        (rim, "", body, ""), (age, "", remaining, ""),
        (smoke, "R", mask, "A"), (body, "", mask, "B"),
        (color, "A", fade, "A"), (remaining, "", fade, "B"),
        (mask, "", opacity, "A"), (fade, "", opacity, "B"),
        (opacity, "", contact, "Opacity"),
    )
    for source, output, target, slot in links:
        if not graph.connect_material_expressions(source, output, target, slot):
            raise RuntimeError(f"Cannot connect {source.get_name()} to {target.get_name()}.{slot}")
    if not graph.connect_material_property(color, "RGB", unreal.MaterialProperty.MP_EMISSIVE_COLOR):
        raise RuntimeError(f"Cannot connect haze color for {path}")
    if not graph.connect_material_property(contact, "", unreal.MaterialProperty.MP_OPACITY):
        raise RuntimeError(f"Cannot connect haze opacity for {path}")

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
    print(f"RESULT=KNUCKLE_STRIKE_HAZE_READY path={material.get_path_name()} texture={SMOKE_TEXTURE}")

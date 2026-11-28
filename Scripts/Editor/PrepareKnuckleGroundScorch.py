"""Create the unlit ground scorch driven by the Knuckle wake's mesh colors."""

import unreal


FOLDER = "/Game/Rogue10m/VFX/Character/Combat/Melee20261121"
NAME = "M_KnuckleGroundScorch"
TEXTURE = "/Game/StarterContent/Textures/T_Smoke_Tiled_D.T_Smoke_Tiled_D"
TAG = "Rogue10m.KnuckleGroundScorch"
VERSION = "1"


def main():
    assets = unreal.EditorAssetLibrary
    graph = unreal.MaterialEditingLibrary
    path = f"{FOLDER}/{NAME}"
    if assets.does_asset_exist(path):
        material = unreal.load_asset(path)
        if not isinstance(material, unreal.Material) or assets.get_metadata_tag(material, TAG) != VERSION:
            raise RuntimeError(f"Unexpected material at {path}")
        print(f"RESULT=KNUCKLE_SCORCH_READY path={material.get_path_name()}")
        return

    smoke = unreal.load_asset(TEXTURE)
    if not isinstance(smoke, unreal.Texture2D):
        raise RuntimeError(f"Missing project breakup texture {TEXTURE}")
    material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
    if not material:
        raise RuntimeError(f"Could not create {path}")
    material.set_editor_properties({
        "blend_mode": unreal.BlendMode.BLEND_TRANSLUCENT,
        "shading_model": unreal.MaterialShadingModel.MSM_UNLIT,
        "two_sided": True,
    })

    def node(kind, x, y, **properties):
        expression = graph.create_material_expression(material, kind, x, y)
        if not expression:
            raise RuntimeError(f"Could not create {kind}")
        if properties:
            expression.set_editor_properties(properties)
        return expression

    tint = node(unreal.MaterialExpressionConstant3Vector, -370, -230,
                constant=unreal.LinearColor(0.021, 0.013, 0.007, 1.0))
    sampler = (unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if smoke.get_editor_property("srgb")
               else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    breakup = node(unreal.MaterialExpressionTextureSample, -820, 20, texture=smoke, sampler_type=sampler)
    scale = node(unreal.MaterialExpressionMultiply, -545, 20, const_b=0.77)
    bias = node(unreal.MaterialExpressionAdd, -350, 20, const_b=0.23)
    vertex = node(unreal.MaterialExpressionVertexColor, -545, 230)
    alpha = node(unreal.MaterialExpressionMultiply, -180, 90)
    links = (
        graph.connect_material_expressions(breakup, "R", scale, "A"),
        graph.connect_material_expressions(scale, "", bias, "A"),
        graph.connect_material_expressions(bias, "", alpha, "A"),
        graph.connect_material_expressions(vertex, "A", alpha, "B"),
        graph.connect_material_property(alpha, "", unreal.MaterialProperty.MP_OPACITY),
        graph.connect_material_property(tint, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR),
    )
    if not all(links):
        raise RuntimeError(f"Could not connect {path}")
    issues = list(graph.recompile_material(material) or [])
    if issues:
        raise RuntimeError(f"Material compilation failed: {issues}")
    assets.set_metadata_tag(material, TAG, VERSION)
    if not assets.save_loaded_asset(material, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {path}")
    print(f"RESULT=KNUCKLE_SCORCH_READY path={material.get_path_name()}")


if __name__ == "__main__":
    main()

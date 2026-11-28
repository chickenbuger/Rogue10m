"""Author the ground scorch driven by Knuckle wake UVs and vertex opacity."""

from pathlib import Path

import unreal


FOLDER = "/Game/Rogue10m/VFX/Character/Combat/Melee20261121"
NAME = "M_KnuckleGroundScorch"
TEXTURE = "/Game/StarterContent/Textures/T_Smoke_Tiled_D.T_Smoke_Tiled_D"
TAG = "Rogue10m.KnuckleGroundScorch"
VERSION = "2"
LEGACY_VERSION = "1"
CREATING = "creating"

# The existing texture varies both sides of the wake independently. Keep a nearly
# continuous charcoal interior and combine its feathered edge with the mesh fade.
OPACITY = """\
float Variation = Smoke - 0.44;
float Across = UV.y * 2.0 - 1.0 + 0.36 * Variation;
float Feather = saturate((1.08 - abs(Across)) * 2.65 + 0.72 * Variation);
return VertexAlpha * Feather;
"""


def require_density_chain(graph, material, smoke):
    def input_node(node, index, expected):
        inputs = list(graph.get_inputs_for_material_expression(material, node))
        if index >= len(inputs) or not isinstance(inputs[index], expected):
            raise RuntimeError(f"Unexpected {node.get_name()} input {index} in {material.get_path_name()}")
        return inputs[index]

    opacity = graph.get_material_property_input_node(material, unreal.MaterialProperty.MP_OPACITY)
    tint = graph.get_material_property_input_node(material, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if (not isinstance(opacity, unreal.MaterialExpressionMultiply)
            or not isinstance(tint, unreal.MaterialExpressionConstant3Vector)):
        raise RuntimeError(f"Unexpected scorch graph at {material.get_path_name()}")
    density = input_node(opacity, 0, unreal.MaterialExpressionAdd)
    scale = input_node(density, 0, unreal.MaterialExpressionMultiply)
    texture = input_node(scale, 0, unreal.MaterialExpressionTextureSample)
    if texture.get_editor_property("texture") != smoke:
        raise RuntimeError(f"Unexpected scorch texture at {material.get_path_name()}")
    return {"opacity": opacity, "tint": tint, "density": density, "scale": scale, "texture": texture}


def require_graph(graph, material, smoke):
    chain = require_density_chain(graph, material, smoke)
    opacity_inputs = list(graph.get_inputs_for_material_expression(material, chain["opacity"]))
    if (len(opacity_inputs) != 2 or not isinstance(opacity_inputs[1], unreal.MaterialExpressionCustom)
            or opacity_inputs[1].get_editor_property("code") != OPACITY
            or abs(chain["density"].get_editor_property("const_b") - 0.73) > 1e-5
            or abs(chain["scale"].get_editor_property("const_b") - 0.24) > 1e-5):
        raise RuntimeError(f"Unexpected scorch opacity at {material.get_path_name()}")
    inputs = list(graph.get_inputs_for_material_expression(material, opacity_inputs[1]))
    if (len(inputs) != 3 or not isinstance(inputs[0], unreal.MaterialExpressionTextureCoordinate)
            or inputs[1] != chain["texture"]
            or not isinstance(inputs[2], unreal.MaterialExpressionVertexColor)
            or graph.get_inputs_for_material_expression(material, inputs[1])[0] != inputs[0]):
        raise RuntimeError(f"Unexpected scorch graph inputs at {material.get_path_name()}")


def main():
    assets = unreal.EditorAssetLibrary
    graph = unreal.MaterialEditingLibrary
    path = f"{FOLDER}/{NAME}"
    properties = {
        "blend_mode": unreal.BlendMode.BLEND_TRANSLUCENT,
        "shading_model": unreal.MaterialShadingModel.MSM_UNLIT,
        "two_sided": True,
    }
    smoke = unreal.load_asset(TEXTURE)
    if not isinstance(smoke, unreal.Texture2D):
        raise RuntimeError(f"Missing project breakup texture {TEXTURE}")

    package_file = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir()))
    package_file /= f"{path.removeprefix('/Game/')}.uasset"
    if assets.does_asset_exist(path):
        material = unreal.load_asset(path)
        if not isinstance(material, unreal.Material):
            raise RuntimeError(f"Unexpected material at {path}")
        previous = assets.get_metadata_tag(material, TAG)
        if previous == VERSION:
            require_graph(graph, material, smoke)
            if (not package_file.exists()
                    or any(material.get_editor_property(key) != value for key, value in properties.items())):
                raise RuntimeError(f"Unexpected saved scorch settings at {path}")
            print(f"RESULT=KNUCKLE_SCORCH_READY path={material.get_path_name()} version={VERSION} action=verified")
            return
        if previous != LEGACY_VERSION and (previous != CREATING or package_file.exists()):
            raise RuntimeError(f"Unexpected scorch version {previous!r} at {path}")
    else:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
        if not material:
            raise RuntimeError(f"Could not create {path}")
        previous = CREATING
        assets.set_metadata_tag(material, TAG, previous)

    legacy = require_density_chain(graph, material, smoke) if previous == LEGACY_VERSION else {}
    material.set_editor_properties(properties)
    existing = list(graph.get_material_expressions(material))

    def node(kind, x, y, reuse=None, **properties):
        expression = legacy.get(reuse)
        if not expression:
            matches = [entry for entry in existing if isinstance(entry, kind)]
            if kind == unreal.MaterialExpressionMultiply:
                matches = [entry for entry in matches
                           if tuple(graph.get_material_expression_node_position(entry)) == (x, y)]
            if len(matches) > 1:
                raise RuntimeError(f"Ambiguous existing scorch expression: {kind}")
            expression = matches[0] if matches else graph.create_material_expression(material, kind, x, y)
        if not expression:
            raise RuntimeError(f"Could not create {kind}")
        if properties:
            expression.set_editor_properties(properties)
        return expression

    tint = node(unreal.MaterialExpressionConstant3Vector, -365, -235, reuse="tint",
                constant=unreal.LinearColor(0.0085, 0.0060, 0.0045, 1.0))
    sampler = (unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if smoke.get_editor_property("srgb")
               else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    uv = node(unreal.MaterialExpressionTextureCoordinate, -1040, -30)
    breakup = node(unreal.MaterialExpressionTextureSample, -820, 20, reuse="texture",
                   texture=smoke, sampler_type=sampler)
    vertex = node(unreal.MaterialExpressionVertexColor, -630, 310)
    scale = node(unreal.MaterialExpressionMultiply, -545, 20, reuse="scale", const_b=0.24)
    density = node(unreal.MaterialExpressionAdd, -350, 20, reuse="density", const_b=0.73)
    opacity = node(unreal.MaterialExpressionMultiply, -180, 90, reuse="opacity")
    inputs = []
    for name in ("UV", "Smoke", "VertexAlpha"):
        entry = unreal.CustomInput()
        entry.set_editor_property("input_name", name)
        inputs.append(entry)
    feather = node(unreal.MaterialExpressionCustom, -375, 240, inputs=inputs, code=OPACITY,
                   output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                   description="Textured feather × display fade")
    links = (
        graph.connect_material_expressions(uv, "", breakup, "UVs"),
        graph.connect_material_expressions(uv, "", feather, "UV"),
        graph.connect_material_expressions(breakup, "R", feather, "Smoke"),
        graph.connect_material_expressions(vertex, "A", feather, "VertexAlpha"),
        graph.connect_material_expressions(breakup, "R", scale, "A"),
        graph.connect_material_expressions(scale, "", density, "A"),
        graph.connect_material_expressions(density, "", opacity, "A"),
        graph.connect_material_expressions(feather, "", opacity, "B"),
        graph.connect_material_property(opacity, "", unreal.MaterialProperty.MP_OPACITY),
        graph.connect_material_property(tint, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR),
    )
    if not all(links):
        raise RuntimeError(f"Could not connect {path}")
    issues = list(graph.recompile_material(material) or [])
    if issues:
        raise RuntimeError(f"Material compilation failed: {issues}")
    require_graph(graph, material, smoke)
    assets.set_metadata_tag(material, TAG, VERSION)
    if not assets.save_loaded_asset(material, only_if_is_dirty=False):
        assets.set_metadata_tag(material, TAG, previous)
        raise RuntimeError(f"Could not save {path}")
    action = "upgraded" if previous == LEGACY_VERSION else "created"
    print(f"RESULT=KNUCKLE_SCORCH_READY path={material.get_path_name()} version={VERSION} action={action}")


if __name__ == "__main__":
    main()

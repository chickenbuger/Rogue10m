"""Author Flurry's world-space dust material using the existing Knuckle haze texture."""

import json
from pathlib import Path

import unreal


FOLDER = "/Game/Rogue10m/VFX/Character/Combat/Knuckle"
NAME = "M_KnuckleFlurryDriftingDust"
PATH = f"{FOLDER}/{NAME}"
SOURCE_MATERIAL = f"{FOLDER}/M_KnuckleStrikeHaze"
SMOKE_TEXTURE = "/Game/StarterContent/Textures/T_Smoke_Tiled_D.T_Smoke_Tiled_D"
VERSION_TAG = "Rogue10m.KnuckleFlurryDriftingDustVersion"
SOURCE_TAG = "Rogue10m.MaterialSource"
VERSION = "1"


def author(report_path=None):
    assets = unreal.EditorAssetLibrary
    graph = unreal.MaterialEditingLibrary
    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    if project != Path(__file__).resolve().parents[2]:
        raise RuntimeError(f"Run the ground haze author from the target checkout: {project}")
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    if not levels or levels.is_in_play_in_editor():
        raise RuntimeError("The ground haze author requires an editor outside PIE")

    usage = unreal.MaterialUsage.MATUSAGE_NIAGARA_MESH_PARTICLES
    properties = {
        "blend_mode": unreal.BlendMode.BLEND_TRANSLUCENT,
        "shading_model": unreal.MaterialShadingModel.MSM_UNLIT,
        "two_sided": False,
    }
    source = unreal.load_asset(SOURCE_MATERIAL)
    texture = unreal.load_asset(SMOKE_TEXTURE)
    if not isinstance(source, unreal.Material) or not isinstance(texture, unreal.Texture2D):
        raise RuntimeError("Missing the existing Knuckle haze material or smoke texture")

    created = not assets.does_asset_exist(PATH)
    if created:
        material = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())
        if not material:
            raise RuntimeError(f"Cannot create {PATH}")
        material.set_editor_properties(properties)
        build_graph(material, graph, texture)
        graph.set_base_material_usage(material, usage)
        issues = list(graph.recompile_material(material) or [])
        if issues:
            raise RuntimeError(f"Cannot compile the Knuckle ground haze: {issues}")
    else:
        material = unreal.load_asset(PATH)
        if (not isinstance(material, unreal.Material)
                or assets.get_metadata_tag(material, VERSION_TAG) != VERSION
                or assets.get_metadata_tag(material, SOURCE_TAG) != SOURCE_MATERIAL):
            raise RuntimeError(f"Unexpected existing material at {PATH}")

    if (not graph.has_material_usage(material, usage)
            or any(material.get_editor_property(key) != value for key, value in properties.items())):
        raise RuntimeError(f"Invalid ground haze material settings at {PATH}")
    stats = graph.get_statistics(material)
    if stats.num_pixel_shader_instructions <= 0:
        raise RuntimeError("Ground haze has no compiled pixel shader on the active RHI")
    textures = {asset.get_path_name() for asset in graph.get_material_used_textures(material)}
    if textures != {SMOKE_TEXTURE}:
        raise RuntimeError(f"Unexpected textures in the compiled ground haze: {textures}")
    factories = {str(shader.vertex_factory_name) for shader in graph.list_shaders(material)}
    if created:
        assets.set_metadata_tag(material, VERSION_TAG, VERSION)
        assets.set_metadata_tag(material, SOURCE_TAG, SOURCE_MATERIAL)
        if not assets.save_loaded_asset(material, only_if_is_dirty=False):
            raise RuntimeError(f"Cannot save {PATH}")

    report = {
        "status": "saved" if created else "verified",
        "material": material.get_path_name(),
        "source_material": source.get_path_name(),
        "texture": texture.get_path_name(),
        "shader_model_pixel_instructions": stats.num_pixel_shader_instructions,
        "pixel_texture_samples": stats.num_pixel_texture_samples,
        "samplers": stats.num_samplers,
        "vertex_factories": sorted(factories),
    }
    if report_path:
        Path(report_path).write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_FLURRY_GROUND_HAZE_MATERIAL_READY {json.dumps(report)}")
    return report


def build_graph(material, graph, texture):
    def node(kind, x, y, **properties):
        expression_class = getattr(unreal, f"MaterialExpression{kind}")
        expression = graph.create_material_expression(material, expression_class, x, y)
        if not expression:
            raise RuntimeError(f"Cannot create {kind} in {PATH}")
        if properties:
            expression.set_editor_properties(properties)
        return expression

    def link(source, target, pin, output=""):
        if not graph.connect_material_expressions(source, output, target, pin):
            raise RuntimeError(f"Cannot connect {source.get_name()} to {target.get_name()}.{pin}")

    world = node("WorldPosition", -1850, -600)
    age = node("ParticleRelativeTime", -1650, 240)
    tint = node("ParticleColor", -600, 480)
    sampler = (unreal.MaterialSamplerType.SAMPLERTYPE_COLOR if texture.get_editor_property("srgb")
               else unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)

    # The first domain shapes whole billows. The slanted domain breaks their contours
    # at a smaller scale and drifts in a second direction as the particle ages.
    broad_scale = node("Multiply", -1400, -680, const_b=1.0 / 105.0)
    link(world, broad_scale, "A", "XY")
    angled = node("AppendVector", -1180, -240)
    for pin, y, axis in (("A", -440, (0.80, 0.48, 0.36)), ("B", -195, (-0.54, 0.74, 0.39))):
        direction = node("Constant3Vector", -1850, y, constant=unreal.LinearColor(*(v / 56.0 for v in axis), 1.0))
        projection = node("DotProduct", -1500, y)
        link(world, projection, "A")
        link(direction, projection, "B")
        link(projection, angled, pin)

    samples = []
    for coords, y, drift in ((broad_scale, -760, (0.30, -0.14)), (angled, -190, (-0.24, 0.41))):
        pace = node("Constant2Vector", -1160, y + 170, r=drift[0], g=drift[1])
        motion = node("Multiply", -920, y + 160)
        uv = node("Add", -690, y)
        smoke = node("TextureSample", -460, y, texture=texture, sampler_type=sampler,
                     sampler_source=unreal.SamplerSourceMode.SSM_WRAP_WORLD_GROUP_SETTINGS)
        link(pace, motion, "A")
        link(age, motion, "B")
        link(coords, uv, "A")
        link(motion, uv, "B")
        link(uv, smoke, "UVs")
        samples.append(smoke)

    noise = node("LinearInterpolate", -225, -360, const_alpha=0.43)
    link(samples[0], noise, "A", "R")
    link(samples[1], noise, "B", "R")
    contrast = node("SmoothStep", 15, -360, const_min=0.18, const_max=0.67)
    density = node("LinearInterpolate", 250, -480, const_a=0.16, const_b=0.68)
    brightness = node("LinearInterpolate", 250, -240, const_a=0.76, const_b=1.35)
    link(noise, contrast, "Value")
    link(contrast, density, "Alpha")
    link(contrast, brightness, "Alpha")

    rim = node("Fresnel", -470, 90, exponent=0.86, base_reflect_fraction=0.0)
    body = node("OneMinus", -235, 90)
    feather = node("Power", 15, 90, const_exponent=1.65)
    plume = node("Multiply", 520, -440)
    link(rim, body, "")
    link(body, feather, "Base")
    link(feather, plume, "A")
    link(density, plume, "B")

    remaining = node("OneMinus", -235, 260)
    particle_fade = node("Multiply", 15, 320)
    color = node("Multiply", 520, -215)
    opacity = node("Multiply", 760, -430)
    contact = node("DepthFade", 990, -430, fade_distance_default=17.0)
    link(age, remaining, "")
    link(tint, particle_fade, "A", "A")
    link(remaining, particle_fade, "B")
    link(tint, color, "A", "RGB")
    link(brightness, color, "B")
    link(plume, opacity, "A")
    link(particle_fade, opacity, "B")
    link(opacity, contact, "Opacity")
    if not (graph.connect_material_property(color, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
            and graph.connect_material_property(contact, "", unreal.MaterialProperty.MP_OPACITY)):
        raise RuntimeError(f"Cannot connect the ground haze outputs for {PATH}")


if __name__ == "__main__":
    author()

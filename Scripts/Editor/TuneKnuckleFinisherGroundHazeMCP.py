"""Derive the terrain-sampled Flurry wake haze from the confirmed impact's smoke emitter."""

import json

from TuneKnuckleFinisherImpactMCP import SYSTEM as SOURCE, SPHERE, expand
from TuneKnuckleJabDischargeMCP import (
    ASSET_TOOLSET, BURST, EXPRESSION, FLOAT, FOLDER, INITIALIZE, INTEGER, MESH_RENDERER,
    TOOLSET, UPDATE, VECTOR, Client, compile_state, drift, mesh_properties, object_path,
    planned_inputs, recipe_arguments, ref, renderer, topology, update_layers, vector,
)


SYSTEM = f"{FOLDER}/NS_KnuckleEnergy_FlurryGroundHaze"
SOURCE_MATERIAL = object_path(f"{FOLDER}/M_KnuckleStrikeHaze")
MATERIAL_ASSET = f"{FOLDER}/M_KnuckleFlurryDriftingDust"
MATERIAL = object_path(MATERIAL_ASSET)
LAYER = "ImpactHaze"
EMITTER_STATE = ("EmitterUpdateScript", "EmitterState")
GROWTH = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge), 2.4)"
SHAPE = "saturate((Particles.Lifetime - 0.49) / 0.07)"
FORWARD_GROWTH = f"lerp(0.67, 1.08, {GROWTH}) * lerp(0.86, 1.0, {SHAPE})"
SIDE_GROWTH = f"lerp(0.54, 1.35, {GROWTH}) * lerp(1.10, 0.92, {SHAPE})"
HEIGHT_GROWTH = f"lerp(0.82, 1.06, {GROWTH}) * lerp(0.84, 1.0, {SHAPE})"
SCALE = f"float3({FORWARD_GROWTH}, {SIDE_GROWTH}, {HEIGHT_GROWTH})"
ALPHA = (
    "saturate(Particles.NormalizedAge / 0.11) "
    "* lerp(1.0, 0.60, pow(saturate((Particles.NormalizedAge - 0.42) / 0.58), 1.7))"
)
TUNING = {
    LAYER: (
        SPHERE, mesh_properties((0.72, 0.78, 0.40), pivot=(0, 0, 0)),
        [(*BURST, "Spawn Count", INTEGER, {"value": 3}),
         (*EMITTER_STATE, "Loop Duration", FLOAT, {"value": 0.58}),
         (*INITIALIZE, "Position Offset", VECTOR, vector((0.0, 0.0, 0.0))),
         (UPDATE, "ScaleColor", "Scale Alpha", EXPRESSION, {"hlslExpression": ALPHA})]
        + planned_inputs(0.008, (0.49, 0.56), (0.125, 0.114, 0.103, 1.45))
        # At the longest lifetime, forward radius plus cone travel fits the site's 52 cm clearance.
        + drift((0.32, 0.16, 0.934), 36.0, 21.0)
        + expand(SCALE),
    ),
}


def asset_tool(client, tool, arguments, label):
    return client.tool("call_tool", {
        "toolset_name": ASSET_TOOLSET, "tool_name": tool, "arguments": arguments,
    }, label)


def system_summary(client, path, label):
    return client.niagara("GetSystemSummary", {"system": {"refPath": object_path(path)}}, label)


def check_haze(client, path, summary, label, material_paths):
    expected = {
        "emitterName": LAYER, "bEnabled": True, "simTarget": "CPUSim",
        "rendererClasses": [{"refPath": MESH_RENDERER}],
    }
    if expected not in summary["emitters"]:
        raise RuntimeError(f"Expected the active CPU mesh haze emitter on {path}")
    location = ref(path, LAYER)
    data = client.niagara("GetEmitterData", {"emitterRef": location}, f"{label}-space")
    if not json.loads(data["propertyValues"])["bLocalSpace"]:
        raise RuntimeError(f"Ground haze particles must follow the site's local transform on {path}")
    _, properties = renderer(client, path, LAYER, topology(client, path, LAYER), label)
    materials = [override["explicitMat"]["refPath"] for override in properties["OverrideMaterials"]]
    if not properties["bOverrideMaterials"] or len(materials) != 1 or materials[0] not in material_paths:
        raise RuntimeError(f"Unexpected haze material on {path}: {materials}")
    return properties["OverrideMaterials"][0]


def main():
    args = recipe_arguments(__doc__)
    client = Client(f"http://127.0.0.1:{args.port}/mcp", args.report.parent / "rpc")
    for toolset in (TOOLSET, ASSET_TOOLSET):
        schema = client.tool("describe_toolset", {"toolset_name": toolset}, toolset.rsplit(".", 1)[-1])
        if schema.get("name") != toolset:
            raise RuntimeError(f"Missing official Unreal toolset {toolset}")
    if client.tool("call_tool", {"toolset_name": "EditorToolset.EditorAppToolset",
                                 "tool_name": "IsPIERunning", "arguments": {}}, "pie-active") is not False:
        raise RuntimeError("Use an idle, isolated authoring editor")

    source = system_summary(client, SOURCE, "source-summary")
    check_haze(client, SOURCE, source, "source", (SOURCE_MATERIAL,))
    if not asset_tool(client, "exists", {"path": MATERIAL_ASSET}, "flurry-haze-material-exists"):
        raise RuntimeError(f"Author the Flurry ground haze material first: {MATERIAL_ASSET}")
    exists = asset_tool(client, "exists", {"path": SYSTEM}, "ground-haze-exists")
    if not exists and (args.verify_only or not asset_tool(client, "duplicate", {
        "path": SOURCE, "new_path": SYSTEM,
    }, "duplicate-ground-haze")):
        raise RuntimeError(f"Cannot find or create {SYSTEM}")

    before = system_summary(client, SYSTEM, "ground-haze-before")
    prior_override = check_haze(client, SYSTEM, before, "ground-haze-before", (SOURCE_MATERIAL, MATERIAL))
    source_names = {row["emitterName"] for row in source["emitters"]}
    for emitter in before["emitters"]:
        name = emitter["emitterName"]
        if name == LAYER:
            continue
        if args.verify_only or name not in source_names:
            raise RuntimeError(f"Unexpected emitter on the ground haze: {name}")
        client.niagara("RemoveEmitter", {"emitterToRemove": ref(SYSTEM, name)}, f"remove-{name}")

    after = system_summary(client, SYSTEM, "ground-haze-after")
    if [row["emitterName"] for row in after["emitters"]] != [LAYER]:
        raise RuntimeError(f"Expected only {LAYER} on the ground haze")
    desired_override = {**prior_override, "explicitMat": {"refPath": MATERIAL}}
    report = update_layers(client, SYSTEM, TUNING, verify_only=args.verify_only,
                           renderer_overrides={LAYER: {"OverrideMaterials": [desired_override]}})
    report.update(source=SOURCE, system=SYSTEM, summary=after, compile=compile_state(client, SYSTEM))
    if not args.verify_only and not asset_tool(client, "save_assets", {"asset_paths": [SYSTEM]}, "save-ground-haze"):
        raise RuntimeError(f"Failed to save {SYSTEM}")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"KNUCKLE_FLURRY_GROUND_HAZE_READY system={SYSTEM} report={args.report}")


if __name__ == "__main__":
    main()

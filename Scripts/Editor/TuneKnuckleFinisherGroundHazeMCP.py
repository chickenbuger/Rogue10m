"""Derive the terrain-sampled Flurry wake haze from the confirmed impact's smoke emitter."""

import json

from TuneKnuckleFinisherImpactMCP import SYSTEM as SOURCE, SPHERE, expand
from TuneKnuckleJabDischargeMCP import (
    ASSET_TOOLSET, BURST, EXPRESSION, FLOAT, FOLDER, INITIALIZE, INTEGER, MESH_RENDERER,
    TOOLSET, UPDATE, VECTOR, Client, compile_state, drift, mesh_properties, object_path,
    planned_inputs, recipe_arguments, ref, renderer, topology, update_layers, vector,
)


SYSTEM = f"{FOLDER}/NS_KnuckleEnergy_FlurryGroundHaze"
MATERIAL = object_path(f"{FOLDER}/M_KnuckleStrikeHaze")
LAYER = "ImpactHaze"
EMITTER_STATE = ("EmitterUpdateScript", "EmitterState")
GROWTH = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge), 2.25)"
HORIZONTAL_GROWTH = f"lerp(0.58, 1.20, {GROWTH})"
HEIGHT_GROWTH = f"lerp(0.62, 1.13, {GROWTH})"
SCALE = f"float3({HORIZONTAL_GROWTH}, {HORIZONTAL_GROWTH}, {HEIGHT_GROWTH})"
ALPHA = (
    "saturate(Particles.NormalizedAge / 0.11) "
    "* lerp(1.0, 0.60, pow(saturate((Particles.NormalizedAge - 0.42) / 0.58), 1.7))"
)
TUNING = {
    LAYER: (
        SPHERE, mesh_properties((0.70, 0.94, 0.48), pivot=(0, 0, 0)),
        [(*BURST, "Spawn Count", INTEGER, {"value": 3}),
         (*EMITTER_STATE, "Loop Duration", FLOAT, {"value": 0.58}),
         (*INITIALIZE, "Position Offset", VECTOR, vector((0.0, 0.0, 0.0))),
         (UPDATE, "ScaleColor", "Scale Alpha", EXPRESSION, {"hlslExpression": ALPHA})]
        + planned_inputs(0.008, (0.49, 0.56), (0.125, 0.114, 0.103, 1.80))
        + drift((0.0, 0.0, 1.0), 34.0, 31.0)
        + expand(SCALE),
    ),
}


def asset_tool(client, tool, arguments, label):
    return client.tool("call_tool", {
        "toolset_name": ASSET_TOOLSET, "tool_name": tool, "arguments": arguments,
    }, label)


def system_summary(client, path, label):
    return client.niagara("GetSystemSummary", {"system": {"refPath": object_path(path)}}, label)


def check_haze(client, path, summary, label):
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
    if not properties["bOverrideMaterials"] or materials != [MATERIAL]:
        raise RuntimeError(f"Expected the project haze material on {path}: {materials}")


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
    check_haze(client, SOURCE, source, "source")
    exists = asset_tool(client, "exists", {"path": SYSTEM}, "ground-haze-exists")
    if not exists and (args.verify_only or not asset_tool(client, "duplicate", {
        "path": SOURCE, "new_path": SYSTEM,
    }, "duplicate-ground-haze")):
        raise RuntimeError(f"Cannot find or create {SYSTEM}")

    before = system_summary(client, SYSTEM, "ground-haze-before")
    check_haze(client, SYSTEM, before, "ground-haze-before")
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
    report = update_layers(client, SYSTEM, TUNING, verify_only=args.verify_only)
    report.update(source=SOURCE, system=SYSTEM, summary=after, compile=compile_state(client, SYSTEM))
    if not args.verify_only and not asset_tool(client, "save_assets", {"asset_paths": [SYSTEM]}, "save-ground-haze"):
        raise RuntimeError(f"Failed to save {SYSTEM}")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"KNUCKLE_FLURRY_GROUND_HAZE_READY system={SYSTEM} report={args.report}")


if __name__ == "__main__":
    main()

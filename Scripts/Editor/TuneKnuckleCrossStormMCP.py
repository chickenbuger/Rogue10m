"""Tune the Cross's branching rise and soft low dust through Unreal MCP."""

import json

from TuneKnuckleJabDischargeMCP import (
    ASSET_TOOLSET, BURST, EXPRESSION, FOLDER, INTEGER, SCALE, TOOLSET, VECTOR, Client, compile_state, drift,
    mesh_properties, object_path, planned_inputs, recipe_arguments, renderer, topology, update_layers, vector,
)


LAUNCH = f"{FOLDER}/NS_KnuckleEnergy_CrossLaunch"
IMPACT = f"{FOLDER}/NS_KnuckleEnergy_CrossImpact"
STORM = f"{FOLDER}/SM_KnuckleCrossForkedRise"
STORM_SOURCES = {object_path(f"{FOLDER}/{name}")
                 for name in ("SM_KnuckleStrikeArc", "SM_KnuckleCrossStorm", "SM_KnuckleCrossForkedRise")}
COIL = object_path(f"{FOLDER}/SM_KnuckleStrikeCoil")
SPHERE = "/Engine/BasicShapes/Sphere.Sphere"
DUST_SOURCE = object_path(f"{FOLDER}/M_KnuckleStrikeHaze")
DUST_ASSET = f"{FOLDER}/M_KnuckleFlurryDriftingDust"
DUST_MATERIAL = object_path(DUST_ASSET)
DUST_LAYERS = ("ImpactHaze", "GroundDustNear", "GroundDustFar")

# The authored mesh rises in +Z. Let it reach its peak while its lower branches are still bright.
rise = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.67), 2.30)"
RISE_SCALE = f"float3(lerp(0.65, 1.0, {rise}), lerp(0.53, 1.0, {rise}), lerp(0.34, 1.0, {rise}))"
dust_growth = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge), 2.1)"
dust_width = f"lerp(0.64, 1.20, {dust_growth})"
DUST_SCALE = f"float3({dust_width}, {dust_width}, lerp(0.70, 1.02, {dust_growth}))"


def expand(scale):
    return [(*SCALE, "Initial Mesh Scale", VECTOR, vector((1, 1, 1))),
            (*SCALE, "Scale Factor", EXPRESSION, {"hlslExpression": scale})]


def ground_dust(scale, pivot, delay, lifetime, tint, axis, speed):
    return (SPHERE, mesh_properties(scale, pivot=pivot),
            [(*BURST, "Spawn Count", INTEGER, {"value": 3})]
            + planned_inputs(delay, lifetime, tint) + drift(axis, speed, 29) + expand(DUST_SCALE))

TUNING = {
    LAUNCH: {
        "DirectionalBurst": (
            object_path(f"{FOLDER}/SM_KnuckleEnergyWisp"), mesh_properties((.60, .15, .15)),
            planned_inputs(.010, (.076, .119), (2.55, 3.65, 5.85, .77)) + drift((.31, .03, .95), 420, 31),
        ),
        "JadeCurrent": (
            COIL, mesh_properties((.72, .93, 1.08), 48),
            planned_inputs(.012, (.042, .066), (1.21, 2.14, 4.32, .41)),
        ),
    },
    IMPACT: {
        "ImpactCore": (
            object_path(f"{FOLDER}/SM_KnuckleImpactFlash"), mesh_properties((1.07, 1.14, 1.18)),
            planned_inputs(.0, (.062, .081), (1.66, 2.00, 2.83, .98)),
        ),
        "JadeSeal": (
            COIL, mesh_properties((.76, 1.54, 1.30), 82, pivot=(0, 0, -63)),
            planned_inputs(.024, (.083, .111), (3.05, 1.82, .44, .29)),
        ),
        "ImpactHaze": ground_dust((1.52, 1.42, .43), (52, -86, -70), .025, (.308, .391),
                                  (.125, .114, .103, 1.62), (.32, -.94, .13), 136),
        "GroundDustNear": ground_dust((1.40, 1.27, .40), (-58, -13, -76), .047, (.331, .402),
                                      (.120, .110, .100, 1.44), (-.84, -.52, .15), 122),
        "GroundDustFar": ground_dust((1.61, 1.43, .46), (48, 90, -73), .058, (.328, .405),
                                     (.130, .119, .109, 1.56), (.27, .95, .14), 140),
    },
}


def asset_tool(client, tool, arguments, label):
    return client.tool("call_tool", {
        "toolset_name": ASSET_TOOLSET, "tool_name": tool, "arguments": arguments,
    }, label)


def authored_layers(client):
    _, previous = renderer(client, LAUNCH, "StormStroke", topology(client, LAUNCH, "StormStroke"), "source")
    current = previous["Meshes"][0]["mesh"]["refPath"]
    if current not in STORM_SOURCES:
        raise RuntimeError(f"Unexpected existing Cross rise mesh: {current}")
    storm = (current, mesh_properties((1.00, 1.15, .76), asset=STORM),
             planned_inputs(.014, (.109, .137), (1.40, 2.44, 4.47, .53))
             + drift((.27, 0.0, .96), 85, 9) + expand(RISE_SCALE))
    return {**TUNING, LAUNCH: {"StormStroke": storm, **TUNING[LAUNCH]}}


def dust_overrides(client):
    overrides = {}
    for layer in DUST_LAYERS:
        _, values = renderer(client, IMPACT, layer, topology(client, IMPACT, layer), "source")
        slots = values["OverrideMaterials"]
        if (not values["bOverrideMaterials"] or len(slots) != 1
                or slots[0]["explicitMat"]["refPath"] not in (DUST_SOURCE, DUST_MATERIAL)):
            raise RuntimeError(f"Unexpected existing Cross dust renderer: {layer}")
        overrides[layer] = {"OverrideMaterials": [{**slots[0], "explicitMat": {"refPath": DUST_MATERIAL}}]}
    return overrides


def main():
    args = recipe_arguments(__doc__)
    client = Client(f"http://127.0.0.1:{args.port}/mcp", args.report.parent / "rpc")
    schema = client.tool("describe_toolset", {"toolset_name": TOOLSET}, "niagara-schema")
    if schema.get("name") != TOOLSET:
        raise RuntimeError(f"Missing official Niagara toolset {TOOLSET}")
    if client.tool("call_tool", {"toolset_name": "EditorToolset.EditorAppToolset",
                                 "tool_name": "IsPIERunning", "arguments": {}}, "pie-active") is not False:
        raise RuntimeError("Use an idle, isolated authoring editor")
    for path in (STORM, DUST_ASSET):
        if not asset_tool(client, "exists", {"path": path}, f"exists-{path.rsplit('/', 1)[-1]}"):
            raise RuntimeError(f"Missing required Cross asset: {path}")
    tuning = authored_layers(client)
    overrides = dust_overrides(client)
    report = {}
    for path, layers in tuning.items():
        row = update_layers(client, path, layers, verify_only=args.verify_only,
                            renderer_overrides=overrides if path == IMPACT else None)
        row["compile"] = compile_state(client, path)
        report[path] = row
    if not args.verify_only and not asset_tool(client, "save_assets", {"asset_paths": list(tuning)}, "save-systems"):
        raise RuntimeError("Failed to save the two Cross Niagara systems")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"KNUCKLE_CROSS_STORM_NIAGARA_READY systems={len(report)} report={args.report}")


if __name__ == "__main__":
    main()

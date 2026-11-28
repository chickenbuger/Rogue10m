"""Tune the Flurry's independently timed release fronts and streamer through Unreal MCP."""

import json

from TuneKnuckleJabDischargeMCP import (
    ASSET_TOOLSET, BURST, CONE, Client, EXPRESSION, FOLDER, INITIALIZE, INTEGER, MESH_RENDERER, SCALE, TOOLSET, VECTOR,
    compile_state, drift, mesh_properties, object_path, planned_inputs, recipe_arguments, ref, update_layers, vector,
)


SYSTEM = f"{FOLDER}/NS_KnuckleEnergy_FlurryFinisherLaunch"
SYSTEM_REF = {"refPath": object_path(SYSTEM)}
STREAM = f"{FOLDER}/SM_KnuckleFlurryTravelingStream"
FRONT = f"{FOLDER}/SM_KnuckleFlurryTravelingFront"
NEAR = "DirectionalBurst"
MIDDLE = "JadeCurrent"
OUTER = "TravelingFrontOuter"
OUTER_TEMPLATE = f"{object_path(SYSTEM)}:{NEAR}"
LAYERS = ("StormStroke", NEAR, MIDDLE, OUTER)
BOOL = "/Script/Niagara.NiagaraBool"
ENUM = "/Script/NiagaraEditor.NiagaraExt_StackInputData_Enum"
SIMULATION_SPACE = {
    "enum": {"refPath": "/Script/Niagara.ENiagaraCoordinateSpace"},
    "enumName": "ENiagaraCoordinateSpace::Simulation",
    "displayName": "Simulation",
}


def expand(scale_factor):
    return [(*SCALE, "Initial Mesh Scale", VECTOR, vector((1, 1, 1))),
            (*SCALE, "Scale Factor", EXPRESSION, {"hlslExpression": scale_factor})]


def burst(delay, lifetime, tint):
    return [(*BURST, "Spawn Count", INTEGER, {"value": 1})] + planned_inputs(delay, (lifetime, lifetime), tint)


def wave_front(old_mesh, scale, position, pitch, yaw, roll, delay, lifetime, tint, speed, *, initial_radius=.47):
    # Expand across the attack while preserving the front's authored axial depth.
    progress = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.72), 1.55)"
    radial = f"lerp({initial_radius:.2f}, 1.0, {progress})"
    mesh = mesh_properties(scale, pitch, asset=FRONT, pivot=(0, 0, 0))
    mesh["rotation"].update(yaw=yaw, roll=roll)
    return (object_path(f"{FOLDER}/{old_mesh}"), mesh,
            burst(delay, lifetime, tint)
            + [(*INITIALIZE, "UsePositionOffset", BOOL, {"value": -1}),
               (*INITIALIZE, "Position Offset Coordinate Space", ENUM, SIMULATION_SPACE),
               (*INITIALIZE, "Position Offset", VECTOR, vector(position)),
               # The inherited falloff zeroes an exact zero-degree axial burst.
               (*CONE, "Module.Use Velocity Falloff On Cone Axis", BOOL, {"value": 0})]
            + drift((1, 0, 0), speed, 0)
            + expand(f"float3(1.0, {radial}, {radial})"))


# Let the blue ribbon emerge before its bend reaches the floor. A CPU Niagara expression
# uses pow and saturate rather than the unsupported VectorVM smoothstep intrinsic.
advance = "pow(saturate(Particles.NormalizedAge / 0.58), 0.86)"
STREAM_SCALE = f"float3(lerp(0.23, 1.0, {advance}), lerp(0.58, 1.0, {advance}), lerp(0.19, 1.0, {advance}))"
TUNING = {
    "StormStroke": (
        object_path(f"{FOLDER}/SM_KnuckleFlurryFinisherStream"),
        mesh_properties((1.02, 1.24, 1.04), asset=STREAM),
        burst(.008, .157, (.81, 1.43, 3.98, .78))
        + drift((.99, 0, .02), 60, 3) + expand(STREAM_SCALE),
    ),
    NEAR: wave_front("SM_KnuckleFlurryFinisherRings", (.93, .68, .68), (20, 0, 1), -6, -8, 12,
                     .004, .092, (6.05, 4.35, 2.42, .82), 285),
    MIDDLE: wave_front("SM_KnuckleStrikeCoil", (.98, 1.45, 1.52), (85, -6, 6), -8, -4, -13,
                       .017, .095, (7.55, 3.70, .82, .91), 340, initial_radius=.56),
    OUTER: wave_front("SM_KnuckleFlurryTravelingFront", (1.05, 1.90, 1.92), (151, 5, -4), -9, 5, 21,
                      .033, .098, (6.70, 2.72, .45, .86), 390, initial_radius=.56),
}


def asset_tool(client, tool, arguments, label):
    return client.tool("call_tool", {
        "toolset_name": ASSET_TOOLSET, "tool_name": tool, "arguments": arguments,
    }, label)


def emitters(client, label):
    summary = client.niagara("GetSystemSummary", {"system": SYSTEM_REF}, label)
    return {row["emitterName"]: row for row in summary["emitters"]}


def verify_layout(client, current, layers):
    for layer in layers:
        row = current[layer]
        meshes = [kind["refPath"] for kind in row["rendererClasses"]]
        if not row["bEnabled"] or row["simTarget"] != "CPUSim" or meshes != [MESH_RENDERER]:
            raise RuntimeError(f"Expected one active CPU mesh renderer for {layer}: {row}")
        raw = client.niagara("GetEmitterData", {"emitterRef": ref(SYSTEM, layer)}, f"{layer}-emitter-data")
        properties = json.loads(raw["propertyValues"])
        if not properties["bLocalSpace"]:
            raise RuntimeError(f"{layer} must move along the detached launch transform")


def main():
    args = recipe_arguments(__doc__)
    client = Client(f"http://127.0.0.1:{args.port}/mcp", args.report.parent / "rpc")
    schema = client.tool("describe_toolset", {"toolset_name": TOOLSET}, "niagara-schema")
    if schema.get("name") != TOOLSET:
        raise RuntimeError(f"Missing official Niagara toolset {TOOLSET}")
    if client.tool("call_tool", {"toolset_name": "EditorToolset.EditorAppToolset",
                                 "tool_name": "IsPIERunning", "arguments": {}}, "pie-active") is not False:
        raise RuntimeError("Use an idle, isolated authoring editor")
    for mesh in (STREAM, FRONT):
        if not asset_tool(client, "exists", {"path": mesh}, f"exists-{mesh.rsplit('/', 1)[-1]}"):
            raise RuntimeError(f"Author and save the new mesh first: {mesh}")

    current = emitters(client, "initial-emitters")
    if set(current) not in (set(LAYERS[:-1]), set(LAYERS)):
        raise RuntimeError(f"Unexpected final Flurry emitter set: {list(current)}")
    verify_layout(client, current, current)

    overrides = {layer: {"FacingMode": "Default"} for layer in (NEAR, MIDDLE, OUTER)}
    if OUTER not in current:
        if args.verify_only:
            raise RuntimeError(f"Missing independently timed emitter {OUTER}")
        # Tune the near front before taking its mesh-ready stack as the outer template.
        first = update_layers(client, SYSTEM, {NEAR: TUNING[NEAR]}, verify_only=False,
                              renderer_overrides=overrides)
        client.niagara("AddEmitter", {"system": SYSTEM_REF, "templateEmitter": {"refPath": OUTER_TEMPLATE},
                                     "emitterName": OUTER}, "add-traveling-front-outer")
    else:
        first = None

    final = emitters(client, "traveling-front-emitters")
    if set(final) != set(LAYERS):
        raise RuntimeError(f"Expected one streamer and three independent fronts, got {list(final)}")
    verify_layout(client, final, LAYERS)
    layers = TUNING if first is None else {name: row for name, row in TUNING.items() if name != NEAR}
    report = update_layers(client, SYSTEM, layers, verify_only=args.verify_only, renderer_overrides=overrides)
    if first is not None:
        report["before"].update(first["before"])
        report["after"].update(first["after"])
    report.update(emitters=list(final.values()), compile=compile_state(client, SYSTEM))
    if not args.verify_only and not asset_tool(client, "save_assets", {"asset_paths": [SYSTEM]}, "save-system"):
        raise RuntimeError(f"Failed to save {SYSTEM}")
    args.report.write_text(json.dumps({SYSTEM: report}, indent=2) + "\n", encoding="utf-8")
    print(f"KNUCKLE_FLURRY_FINISHER_NIAGARA_READY fronts=3 report={args.report}")


if __name__ == "__main__":
    main()

"""Tune the Flurry's traveling fronts, streamer, and release core through Unreal MCP."""

import json

from TuneKnuckleJabDischargeMCP import (
    ASSET_TOOLSET, BURST, CONE, Client, EXPRESSION, FOLDER, INITIALIZE, INTEGER, MESH_RENDERER, SCALE, TOOLSET, VECTOR,
    compile_state, drift, mesh_properties, object_path, planned_inputs, recipe_arguments, ref, update_layers, vector,
)


SYSTEM = f"{FOLDER}/NS_KnuckleEnergy_FlurryFinisherLaunch"
SYSTEM_REF = {"refPath": object_path(SYSTEM)}
STREAM = f"{FOLDER}/SM_KnuckleFlurryTravelingStream"
FRONT = f"{FOLDER}/SM_KnuckleFlurryTravelingFront"
PRESSURE_MESH = f"{FOLDER}/SM_KnuckleFlurryPressureWake"
STREAM_LAYER = "StormStroke"
NEAR = "DirectionalBurst"
MIDDLE = "JadeCurrent"
OUTER = "TravelingFrontOuter"
PRESSURE = "PressureWake"
CORE = "ReleaseCore"
OUTER_TEMPLATE = f"{object_path(SYSTEM)}:{NEAR}"
PRESSURE_TEMPLATE = f"{object_path(SYSTEM)}:{STREAM_LAYER}_0"
BASE_LAYERS = (STREAM_LAYER, NEAR, MIDDLE)
TRAVELING_LAYERS = (*BASE_LAYERS, OUTER)
PRESSURE_LAYERS = (*TRAVELING_LAYERS, PRESSURE)
LAYERS = (*PRESSURE_LAYERS, CORE)
BOOL = "/Script/Niagara.NiagaraBool"
ENUM = "/Script/NiagaraEditor.NiagaraExt_StackInputData_Enum"
SIMULATION_SPACE = {
    "enum": {"refPath": "/Script/Niagara.ENiagaraCoordinateSpace"},
    "enumName": "ENiagaraCoordinateSpace::Simulation",
    "displayName": "Simulation",
}
# The inherited falloff zeroes an exact zero-degree axial burst.
NO_CONE_FALLOFF = (*CONE, "Module.Use Velocity Falloff On Cone Axis", BOOL, {"value": 0})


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
               (*INITIALIZE, "Position Offset", VECTOR, vector(position)), NO_CONE_FALLOFF]
            + drift((1, 0, 0), speed, 0)
            + expand(f"float3(1.0, {radial}, {radial})"))


# Let the blue ribbon emerge before its bend reaches the floor. A CPU Niagara expression
# uses pow and saturate rather than the unsupported VectorVM smoothstep intrinsic.
advance = "pow(saturate(Particles.NormalizedAge / 0.58), 0.86)"
STREAM_SCALE = f"float3(lerp(0.23, 1.0, {advance}), lerp(0.58, 1.0, {advance}), lerp(0.19, 1.0, {advance}))"
pressure_open = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.68), 1.65)"
PRESSURE_SCALE = (f"float3(lerp(0.72, 1.05, {pressure_open}), lerp(0.56, 1.0, {pressure_open}), "
                  f"lerp(0.62, 1.0, {pressure_open}))")
CORE_SCALE = (f"float3(lerp(0.54, 1.06, {pressure_open}), lerp(0.46, 1.0, {pressure_open}), "
              f"lerp(0.52, 1.0, {pressure_open}))")
TUNING = {
    STREAM_LAYER: (
        object_path(f"{FOLDER}/SM_KnuckleFlurryFinisherStream"),
        mesh_properties((1.09, 1.82, 1.30), asset=STREAM),
        burst(.008, .157, (2.65, 3.68, 5.05, .91))
        + drift((.99, 0, .02), 60, 3) + expand(STREAM_SCALE),
    ),
    NEAR: wave_front("SM_KnuckleFlurryFinisherRings", (1.00, 1.16, 1.02), (20, 0, 1), -6, -8, 12,
                     .004, .102, (9.10, 7.30, 4.65, .94), 285, initial_radius=.54),
    MIDDLE: wave_front("SM_KnuckleStrikeCoil", (1.06, 1.96, 1.88), (85, -6, 6), -8, -4, -13,
                       .017, .121, (8.65, 5.65, 2.20, .93), 340, initial_radius=.61),
    OUTER: wave_front("SM_KnuckleFlurryTravelingFront", (1.16, 2.38, 2.25), (151, 5, -4), -9, 5, 21,
                      .033, .128, (7.35, 3.38, .76, .87), 390, initial_radius=.59),
    PRESSURE: (
        object_path(STREAM),
        mesh_properties((1.0, 1.0, 1.0), asset=PRESSURE_MESH),
        burst(.019, .140, (.57, 1.27, 3.24, .64))
        + [NO_CONE_FALLOFF] + drift((1, 0, 0), 250, 0) + expand(PRESSURE_SCALE),
    ),
    CORE: (
        object_path(STREAM),
        mesh_properties((.90, 1.35, 1.19), 2, asset=PRESSURE_MESH),
        burst(.028, .094, (7.50, 5.85, 3.40, .72))
        + [(*INITIALIZE, "UsePositionOffset", BOOL, {"value": -1}),
           (*INITIALIZE, "Position Offset Coordinate Space", ENUM, SIMULATION_SPACE),
           (*INITIALIZE, "Position Offset", VECTOR, vector((28, 0, 9))), NO_CONE_FALLOFF]
        + drift((1, 0, 0), 360, 0) + expand(CORE_SCALE),
    ),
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
    for mesh in (STREAM, FRONT, PRESSURE_MESH):
        if not asset_tool(client, "exists", {"path": mesh}, f"exists-{mesh.rsplit('/', 1)[-1]}"):
            raise RuntimeError(f"Author and save the new mesh first: {mesh}")

    current = emitters(client, "initial-emitters")
    allowed_layouts = (set(BASE_LAYERS), set(TRAVELING_LAYERS), set(PRESSURE_LAYERS), set(LAYERS))
    if set(current) not in allowed_layouts:
        raise RuntimeError(f"Unexpected final Flurry emitter set: {list(current)}")
    verify_layout(client, current, current)

    overrides = {layer: {"FacingMode": "Default"} for layer in (NEAR, MIDDLE, OUTER, PRESSURE, CORE)}
    preflight = {"before": {}, "after": {}}
    for layer, source, template in ((OUTER, NEAR, OUTER_TEMPLATE), (PRESSURE, STREAM_LAYER, PRESSURE_TEMPLATE),
                                    (CORE, STREAM_LAYER, PRESSURE_TEMPLATE)):
        if layer in current:
            continue
        if args.verify_only:
            raise RuntimeError(f"Missing independently timed emitter {layer}")
        # The added emitter inherits a mesh-ready and already tuned source stack.
        if source not in preflight["after"]:
            source_report = update_layers(client, SYSTEM, {source: TUNING[source]}, verify_only=False,
                                          renderer_overrides=overrides)
            for state in preflight:
                preflight[state].update(source_report[state])
        client.niagara("AddEmitter", {"system": SYSTEM_REF, "templateEmitter": {"refPath": template},
                                     "emitterName": layer}, f"add-{layer}")

    final = emitters(client, "traveling-front-emitters")
    if set(final) != set(LAYERS):
        raise RuntimeError(f"Expected three fronts, streamer, pressure wake and release core, got {list(final)}")
    verify_layout(client, final, LAYERS)
    layers = {name: row for name, row in TUNING.items() if name not in preflight["after"]}
    report = update_layers(client, SYSTEM, layers, verify_only=args.verify_only, renderer_overrides=overrides)
    for state in preflight:
        report[state].update(preflight[state])
    report.update(emitters=list(final.values()), compile=compile_state(client, SYSTEM))
    if not args.verify_only and not asset_tool(client, "save_assets", {"asset_paths": [SYSTEM]}, "save-system"):
        raise RuntimeError(f"Failed to save {SYSTEM}")
    args.report.write_text(json.dumps({SYSTEM: report}, indent=2) + "\n", encoding="utf-8")
    print(f"KNUCKLE_FLURRY_FINISHER_NIAGARA_READY fronts=3 pressure_wakes=1 release_cores=1 report={args.report}")


if __name__ == "__main__":
    main()

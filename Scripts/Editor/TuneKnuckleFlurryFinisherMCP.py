"""Tune the Flurry's traveling fronts, branching edge, and release wake through Unreal MCP."""

import json

from TuneKnuckleJabDischargeMCP import (
    ASSET_TOOLSET, BURST, CONE, Client, EXPRESSION, FOLDER, INITIALIZE, INTEGER, MESH_RENDERER, SCALE, TOOLSET, UPDATE,
    VECTOR, compile_state, drift, mesh_properties, object_path, planned_inputs, recipe_arguments, ref, renderer,
    topology, update_layers, vector,
)


SYSTEM = f"{FOLDER}/NS_KnuckleEnergy_FlurryFinisherLaunch"
SYSTEM_REF = {"refPath": object_path(SYSTEM)}
STREAM = f"{FOLDER}/SM_KnuckleFlurryTravelingStream"
SURGE_MESH = f"{FOLDER}/SM_KnuckleFlurryTerminalSurge"
ROLLING_SURGE_MESH = f"{FOLDER}/SM_KnuckleFlurryRollingSurge"
STREAM_TEMPLATE_MESHES = tuple(object_path(mesh) for mesh in (STREAM, SURGE_MESH, ROLLING_SURGE_MESH))
FRONT = f"{FOLDER}/SM_KnuckleFlurryTravelingFront"
PRESSURE_FRONT = f"{FOLDER}/SM_KnuckleFlurryPressureFront"
PRESSURE_MESH = f"{FOLDER}/SM_KnuckleFlurryPressureWake"
FILAMENT_MESH = f"{FOLDER}/SM_KnuckleFlurryDistalFilaments"
DUST_MATERIAL = f"{FOLDER}/M_KnuckleFlurryDriftingDust"
DUST_SYSTEM = f"{FOLDER}/NS_KnuckleEnergy_FlurryGroundHaze"
SPHERE = "/Engine/BasicShapes/Sphere.Sphere"
STREAM_LAYER = "StormStroke"
NEAR = "DirectionalBurst"
MIDDLE = "JadeCurrent"
OUTER = "TravelingFrontOuter"
PRESSURE = "PressureWake"
CORE = "ReleaseCore"
FILAMENTS = "DistalFilaments"
UPPER_FILAMENTS = "UpperFilaments"
DUST = "AirborneDust"
ROLLING_VAPOR = "RollingVapor"
TRAILING_VAPOR = "TrailingVapor"
VAPOR_LAYERS = (ROLLING_VAPOR, TRAILING_VAPOR)
OUTER_TEMPLATE = f"{object_path(SYSTEM)}:{NEAR}"
PRESSURE_TEMPLATE = f"{object_path(SYSTEM)}:{STREAM_LAYER}_0"
DUST_TEMPLATE = f"{object_path(DUST_SYSTEM)}:ImpactHaze_0"
FILAMENT_TEMPLATE = f"{object_path(SYSTEM)}:{FILAMENTS}_0"
BASE_LAYERS = (STREAM_LAYER, NEAR, MIDDLE)
TRAVELING_LAYERS = (*BASE_LAYERS, OUTER)
PRESSURE_LAYERS = (*TRAVELING_LAYERS, PRESSURE)
CORE_LAYERS = (*PRESSURE_LAYERS, CORE)
DISTAL_LAYERS = (*CORE_LAYERS, FILAMENTS, DUST)
LAYERS = (*DISTAL_LAYERS, UPPER_FILAMENTS, *VAPOR_LAYERS)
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


def local_offset(position):
    return [(*INITIALIZE, "UsePositionOffset", BOOL, {"value": -1}),
            (*INITIALIZE, "Position Offset Coordinate Space", ENUM, SIMULATION_SPACE),
            (*INITIALIZE, "Position Offset", VECTOR, vector(position))]


def wave_front(old_meshes, scale, position, pitch, yaw, roll, delay, lifetime, tint, speed, *, initial_radius=.47):
    # Expand across the attack while preserving the front's authored axial depth.
    progress = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.72), 1.55)"
    radial = f"lerp({initial_radius:.2f}, 1.0, {progress})"
    mesh = mesh_properties(scale, pitch, asset=FRONT, pivot=(0, 0, 0))
    mesh["rotation"].update(yaw=yaw, roll=roll)
    return (tuple(object_path(f"{FOLDER}/{name}") for name in old_meshes), mesh,
            burst(delay, lifetime, tint)
            + local_offset(position) + [NO_CONE_FALLOFF]
            + drift((1, 0, 0), speed, 0)
            + expand(f"float3(1.0, {radial}, {radial})"))


# Keep the traveling layers' original growth times as their visible tails lengthen.
# These are the former lifetime times the normalized growth window for each layer.
advance = "pow(saturate(Particles.Age / 0.07693), 0.86)"
STREAM_SCALE = f"float3(lerp(0.24, 1.0, {advance}), lerp(0.40, 1.0, {advance}), lerp(0.28, 1.0, {advance}))"
pressure_open = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.68), 1.65)"
pressure_wake_open = "1.0 - pow(1.0 - saturate(Particles.Age / 0.0952), 1.65)"
PRESSURE_SCALE = (f"float3(lerp(0.73, 1.12, {pressure_wake_open}), lerp(0.56, 1.0, {pressure_wake_open}), "
                  f"lerp(0.62, 1.0, {pressure_wake_open}))")
front_open = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.62), 1.8)"
NEAR_SCALE = (f"float3(lerp(0.84, 1.0, {front_open}), lerp(0.59, 1.04, {front_open}), "
              f"lerp(0.62, 1.02, {front_open}))")
CORE_SCALE = (f"float3(lerp(0.66, 1.06, {pressure_open}), lerp(0.60, 1.0, {pressure_open}), "
              f"lerp(0.64, 1.0, {pressure_open}))")
FILAMENT_RADIUS = f"lerp(0.66, 1.04, {pressure_open})"
DUST_SPREAD = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge), 1.95)"
DUST_SCALE = (f"float3(lerp(0.62, 1.20, {DUST_SPREAD}), lerp(0.71, 1.45, {DUST_SPREAD}), "
              f"lerp(0.60, 1.04, {DUST_SPREAD}))")
DUST_ALPHA = "saturate(Particles.NormalizedAge / 0.19) * (1.0 - 0.52 * Particles.NormalizedAge)"
VAPOR_ALPHA = ("saturate(Particles.NormalizedAge / 0.16) "
               "* (1.0 - 0.94 * pow(saturate((Particles.NormalizedAge - 0.52) / 0.48), 1.4))")
ROLLING_SCALE = (f"float3(lerp(0.68, 1.15, {DUST_SPREAD}), lerp(0.60, 1.46, {DUST_SPREAD}), "
                 f"lerp(0.52, 1.14, {DUST_SPREAD}))")
TRAILING_SCALE = (f"float3(lerp(0.75, 1.24, {DUST_SPREAD}), lerp(0.68, 1.44, {DUST_SPREAD}), "
                  f"lerp(0.59, 1.04, {DUST_SPREAD}))")


def vapor(scale, delay, lifetime, tint, position, axis, speed, angle, growth):
    return (
        SPHERE, mesh_properties(scale, pivot=(0, 0, 0)),
        [(*BURST, "Spawn Count", INTEGER, {"value": 2})]
        + planned_inputs(delay, lifetime, tint) + local_offset(position)
        + drift(axis, speed, angle) + expand(growth)
        + [(UPDATE, "ScaleColor", "Scale Alpha", EXPRESSION, {"hlslExpression": VAPOR_ALPHA})],
    )


TUNING = {
    STREAM_LAYER: (
        (*STREAM_TEMPLATE_MESHES, object_path(f"{FOLDER}/SM_KnuckleFlurryFinisherStream")),
        mesh_properties((1.15, 1.46, 1.30), asset=ROLLING_SURGE_MESH),
        burst(.008, .191, (2.65, 3.68, 5.05, .86))
        + drift((.99, 0, .02), 60, 3) + expand(STREAM_SCALE),
    ),
    NEAR: (
        (object_path(FRONT), object_path(f"{FOLDER}/SM_KnuckleFlurryFinisherRings")),
        mesh_properties((1.00, 1.22, 1.20), -4, asset=PRESSURE_FRONT, pivot=(0, 0, 0)),
        burst(.004, .092, (4.85, 1.72, .31, .71))
        + local_offset((21, -4, 4)) + [NO_CONE_FALLOFF]
        + drift((1, 0, 0), 325, 0) + expand(NEAR_SCALE),
    ),
    MIDDLE: wave_front(("SM_KnuckleStrikeCoil",), (1.06, 2.20, 2.08), (85, -6, 6), -8, -4, -13,
                       .017, .121, (8.65, 5.65, 2.20, .93), 340, initial_radius=.61),
    OUTER: wave_front(("SM_KnuckleFlurryTravelingFront", "SM_KnuckleFlurryPressureFront"),
                      (1.16, 2.78, 2.55), (196, 5, -4), -9, 5, 21,
                      .033, .128, (7.35, 3.38, .76, .87), 680, initial_radius=.59),
    PRESSURE: (
        STREAM_TEMPLATE_MESHES,
        mesh_properties((1.57, 1.65, 1.42), asset=PRESSURE_MESH),
        burst(.019, .182, (.56, 1.38, 3.25, .51))
        + local_offset((35, -12, 5)) + [NO_CONE_FALLOFF] + drift((1, 0, 0), 500, 0) + expand(PRESSURE_SCALE),
    ),
    CORE: (
        STREAM_TEMPLATE_MESHES,
        mesh_properties((.90, 1.82, 1.55), 2, asset=PRESSURE_MESH),
        burst(.012, .083, (4.55, 2.52, .69, .46))
        + local_offset((56, 12, 10)) + [NO_CONE_FALLOFF]
        + drift((1, 0, 0), 430, 0) + expand(CORE_SCALE),
    ),
    FILAMENTS: (
        STREAM_TEMPLATE_MESHES,
        mesh_properties((1.06, 1.28, 1.17), -6, asset=FILAMENT_MESH, pivot=(0, 0, 0)),
        burst(.052, .139, (7.25, 5.54, 2.92, .68))
        + local_offset((215, 0, -2)) + [NO_CONE_FALLOFF]
        + drift((1, 0, 0), 560, 0) + expand(f"float3(1.0, {FILAMENT_RADIUS}, {FILAMENT_RADIUS})"),
    ),
    DUST: (
        SPHERE,
        mesh_properties((2.10, 1.42, .59), pivot=(0, 0, 0)),
        [(*BURST, "Spawn Count", INTEGER, {"value": 2})]
        + planned_inputs(.080, (.174, .198), (.21, .18, .148, .55))
        + local_offset((172, 4, -95))
        + drift((.97, .05, .20), 142, 27) + expand(DUST_SCALE)
        + [(UPDATE, "ScaleColor", "Scale Alpha", EXPRESSION, {"hlslExpression": DUST_ALPHA})],
    ),
    UPPER_FILAMENTS: (
        object_path(FILAMENT_MESH),
        mesh_properties((0.70, 0.74, 0.69), -12, asset=FILAMENT_MESH, pivot=(0, 0, 0)),
        burst(.068, .128, (5.00, 3.70, 2.25, .53))
        + local_offset((170, 30, 30)) + [NO_CONE_FALLOFF] + drift((.97, .12, .17), 340, 0)
        + expand(f"float3(1.0, {FILAMENT_RADIUS}, {FILAMENT_RADIUS})"),
    ),
    # The earlier lobe climbs along the blue crest; the flatter lobe rolls
    # into its lee from the other side without moving the terrain haze.
    ROLLING_VAPOR: vapor((1.56, 1.34, .94), .061, (.157, .183), (.09, .12, .17, 1.08),
                         (160, -30, -15), (.97, -.16, .20), 198, 25, ROLLING_SCALE),
    TRAILING_VAPOR: vapor((1.64, 1.45, .76), .086, (.167, .185), (.14, .11, .085, 1.02),
                          (202, 30, -42), (.93, .25, .15), 182, 24, TRAILING_SCALE),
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
    for mesh in (ROLLING_SURGE_MESH, FRONT, PRESSURE_FRONT, PRESSURE_MESH, FILAMENT_MESH, DUST_MATERIAL):
        if not asset_tool(client, "exists", {"path": mesh}, f"exists-{mesh.rsplit('/', 1)[-1]}"):
            raise RuntimeError(f"Missing the local release dependency: {mesh}")

    current = emitters(client, "initial-emitters")
    allowed_layouts = (set(BASE_LAYERS), set(TRAVELING_LAYERS), set(PRESSURE_LAYERS), set(CORE_LAYERS),
                       set((*CORE_LAYERS, FILAMENTS)), set(DISTAL_LAYERS), set(LAYERS))
    if set(current) not in allowed_layouts:
        raise RuntimeError(f"Unexpected final Flurry emitter set: {list(current)}")
    verify_layout(client, current, current)

    overrides = {layer: {"FacingMode": "Default"} for layer in (NEAR, MIDDLE, OUTER, PRESSURE, CORE, FILAMENTS, DUST)}
    overrides[NEAR]["bOverrideMaterials"] = False
    overrides[STREAM_LAYER] = {"bOverrideMaterials": False}
    overrides.update({layer: {"FacingMode": "Default", "SortOrderHint": -1} for layer in VAPOR_LAYERS})
    overrides[UPPER_FILAMENTS] = {"FacingMode": "Default"}
    preflight = {"before": {}, "after": {}}
    for layer, source, template in ((OUTER, NEAR, OUTER_TEMPLATE), (PRESSURE, STREAM_LAYER, PRESSURE_TEMPLATE),
                                    (CORE, STREAM_LAYER, PRESSURE_TEMPLATE),
                                    (FILAMENTS, STREAM_LAYER, PRESSURE_TEMPLATE),
                                    (DUST, None, DUST_TEMPLATE), (UPPER_FILAMENTS, FILAMENTS, FILAMENT_TEMPLATE),
                                    (ROLLING_VAPOR, None, DUST_TEMPLATE), (TRAILING_VAPOR, None, DUST_TEMPLATE)):
        if layer in current:
            continue
        if args.verify_only:
            raise RuntimeError(f"Missing independently timed emitter {layer}")
        # The added emitter inherits a mesh-ready and already tuned source stack.
        if source and source not in preflight["after"]:
            source_report = update_layers(client, SYSTEM, {source: TUNING[source]}, verify_only=False,
                                          renderer_overrides=overrides)
            for state in preflight:
                preflight[state].update(source_report[state])
        client.niagara("AddEmitter", {"system": SYSTEM_REF, "templateEmitter": {"refPath": template},
                                     "emitterName": layer}, f"add-{layer}")

    final = emitters(client, "traveling-front-emitters")
    if set(final) != set(LAYERS):
        raise RuntimeError(f"Unexpected release layer set: {list(final)}")
    verify_layout(client, final, LAYERS)
    for layer in (DUST, *VAPOR_LAYERS):
        _, dust_properties = renderer(client, SYSTEM, layer, topology(client, SYSTEM, layer), "wake")
        materials = [member["explicitMat"]["refPath"] for member in dust_properties["OverrideMaterials"]]
        if not dust_properties["bOverrideMaterials"] or materials != [object_path(DUST_MATERIAL)]:
            raise RuntimeError(f"Incorrect Niagara haze material on {layer}: {materials}")
    layers = {name: row for name, row in TUNING.items() if name not in preflight["after"]}
    report = update_layers(client, SYSTEM, layers, verify_only=args.verify_only, renderer_overrides=overrides)
    for state in preflight:
        report[state].update(preflight[state])
    report.update(emitters=list(final.values()), compile=compile_state(client, SYSTEM))
    if not args.verify_only and not asset_tool(client, "save_assets", {"asset_paths": [SYSTEM]}, "save-system"):
        raise RuntimeError(f"Failed to save {SYSTEM}")
    args.report.write_text(json.dumps({SYSTEM: report}, indent=2) + "\n", encoding="utf-8")
    print(f"KNUCKLE_FLURRY_FINISHER_NIAGARA_READY fronts=3 distal_filaments=2 airy_wakes=3 report={args.report}")


if __name__ == "__main__":
    main()

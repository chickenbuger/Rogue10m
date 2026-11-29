"""Tune the project-owned Jab launch and impact via the official Unreal Niagara toolset."""
from __future__ import annotations

import argparse
import copy
import json
import math
from pathlib import Path
import time

from InspectWeaponFantasyVFX20261110 import Client, TOOLSET, object_path, ref


FOLDER = "/Game/Rogue10m/VFX/Character/Combat/Knuckle"
LAUNCH = f"{FOLDER}/NS_KnuckleEnergy_JabLaunch"
IMPACT = f"{FOLDER}/NS_KnuckleEnergy_JabImpact"
DISCHARGE = f"{FOLDER}/SM_KnuckleJabDischarge"
MESH_RENDERER = "/Script/Niagara.NiagaraMeshRendererProperties"
ASSET_TOOLSET = "editor_toolset.toolsets.asset.AssetTools"
UPDATE = "ParticleUpdateScript"
SCALE_MODULE = "ScaleMeshSize"
SCALE_ASSET = "/Niagara/Modules/Update/Size/ScaleMeshSize.ScaleMeshSize"
FLOAT = "/Script/Niagara.NiagaraFloat"
INTEGER = "/Script/Niagara.NiagaraInt32"
COLOR = "/Script/CoreUObject.LinearColor"
VECTOR = "/Script/CoreUObject.Vector3f"
EXPRESSION = "/Script/NiagaraEditor.NiagaraExt_StackInputData_HlslExpression"
VELOCITY = "AddVelocityInCone"
BURST = ("EmitterUpdateScript", "SpawnBurst_Instantaneous")
INITIALIZE = ("ParticleSpawnScript", "InitializeParticle")
CONE = ("ParticleSpawnScript", VELOCITY)
SCALE = (UPDATE, SCALE_MODULE)
SCALE_COLOR = (UPDATE, "ScaleColor")


def vector(values):
    return dict(zip("xyz", values, strict=True))


def color(values):
    return dict(zip("rgba", values, strict=True))


def planned_inputs(delay, lifetime, tint):
    return [
        (*BURST, "Spawn Time", FLOAT, {"value": delay}),
        (*INITIALIZE, "Lifetime Min", FLOAT, {"value": lifetime[0]}),
        (*INITIALIZE, "Lifetime Max", FLOAT, {"value": lifetime[1]}),
        (*INITIALIZE, "Color", COLOR, color(tint)),
    ]


def drift(axis, speed=None, angle=None):
    rows = [(*CONE, "Cone Axis", VECTOR, vector(axis))]
    if speed is not None:
        rows.append((*CONE, "Velocity Strength", FLOAT, {"value": speed}))
    if angle is not None:
        rows.append((*CONE, "Cone Angle", FLOAT, {"value": angle}))
    return rows


def plume(count, delay, lifetime, tint, axis):
    return [(*BURST, "Spawn Count", INTEGER, {"value": count})] + planned_inputs(delay, lifetime, tint) + drift(axis)


def mesh_properties(scale, pitch=0, *, asset=None, pivot=None):
    values = {"scale": vector(scale), "rotation": {"pitch": pitch, "yaw": 0, "roll": 0}}
    if asset:
        values["mesh"] = {"refPath": object_path(asset)}
    if pivot is not None:
        values.update(pivotOffset=vector(pivot), pivotOffsetSpace="Local")
    return values


unfold = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.66), 2.15)"
UNFOLD_SCALE = f"float3(lerp(0.26, 1.0, {unfold}), lerp(0.62, 1.0, {unfold}), lerp(0.44, 1.0, {unfold}))"
contact_open = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge), 3.5)"
CONTACT_SCALE = f"float3(1.0, lerp(0.68, 1.42, {contact_open}), lerp(0.49, 1.22, {contact_open}))"
CONTACT_ALPHA = "0.88 * pow(1.0 - saturate(Particles.NormalizedAge), 0.72)"
TUNING = {
    LAUNCH: {
        "StormStroke": (
            object_path(f"{FOLDER}/SM_KnuckleStrikeArc"),
            mesh_properties((1.05, 1.62, 1.0), asset=DISCHARGE),
            planned_inputs(.016, (.122, .146), (5.50, 3.30, .91, .78))
            + drift((1, 0, .0), 95, 7)
            + [(*SCALE, "Initial Mesh Scale", VECTOR, vector((1, 1, 1))),
               (*SCALE, "Scale Factor", EXPRESSION, {"hlslExpression": UNFOLD_SCALE})],
        ),
        "JadeCurrent": (
            object_path(f"{FOLDER}/SM_KnuckleStrikeCoil"), mesh_properties((.90, 1.10, .66), -15),
            planned_inputs(.012, (.035, .052), (2.05, .96, .24, .38)),
        ),
    },
    IMPACT: {
        "JadeSeal": (
            object_path(f"{FOLDER}/SM_KnuckleStrikeCoil"),
            mesh_properties((.85, 2.82, .78), -10, pivot=(-22, 0, -32)),
            planned_inputs(.008, (.094, .129), (5.10, 2.76, .53, .86))
            # The inherited Initial.Scale binding evaluates to zero for this emitter.
            + [(*SCALE, "Initial Mesh Scale", VECTOR, vector((1, 1, 1))),
               (*SCALE, "Scale Factor", EXPRESSION, {"hlslExpression": CONTACT_SCALE}),
               (*SCALE_COLOR, "Scale Alpha", EXPRESSION, {"hlslExpression": CONTACT_ALPHA})],
        ),
        "ImpactHaze": (
            "/Engine/BasicShapes/Sphere.Sphere", mesh_properties((1.80, 1.29, .72), pivot=(44, -63, -107)),
            plume(5, .020, (.180, .231), (.37, .27, .155, .99), (.94, -.34, .08)),
        ),
        "GroundDustNear": (
            "/Engine/BasicShapes/Sphere.Sphere", mesh_properties((1.48, 1.29, .62), pivot=(-55, 44, -112)),
            plume(4, .036, (.176, .222), (.33, .25, .156, 1.0), (-.73, .67, .09)),
        ),
        "GroundDustFar": (
            "/Engine/BasicShapes/Sphere.Sphere", mesh_properties((1.82, 1.34, .63), pivot=(143, 62, -116)),
            plume(4, .050, (.181, .235), (.40, .30, .18, .98), (.90, .42, .07)),
        ),
    },
}


def matches(actual, desired):
    if isinstance(desired, dict):
        return (isinstance(actual, dict) and actual.keys() == desired.keys()
                and all(matches(actual[key], value) for key, value in desired.items()))
    if isinstance(desired, float):
        return isinstance(actual, (int, float)) and math.isclose(actual, desired, abs_tol=0.0001)
    return actual == desired


def topology(client, path, layer):
    return client.niagara("GetEmitterTopology", {"emitterRef": ref(path, layer)}, f"{layer}-topology")


def renderer(client, path, layer, graph, prefix):
    indices = [row["rendererIndex"] for row in graph["renderers"]
               if row["rendererClass"]["refPath"] == MESH_RENDERER]
    if len(indices) != 1:
        raise RuntimeError(f"Expected one mesh renderer on {path}/{layer}")
    location = ref(path, layer, index=indices[0])
    data = client.niagara("GetRendererData", {"rendererRef": location}, f"{prefix}-{layer}-renderer")
    values = json.loads(data["propertyValues"])
    if len(values["Meshes"]) != 1:
        raise RuntimeError(f"Expected one mesh slot on {path}/{layer}")
    return location, values


def update_layers(client, path, layers, *, verify_only, renderer_overrides=None):
    before, after = {}, {}
    for layer, (source, changes, inputs) in layers.items():
        graph = topology(client, path, layer)
        loc, values = renderer(client, path, layer, graph, "before")
        mesh = values["Meshes"][0]
        previous_meshes = (source,) if isinstance(source, str) else source
        known_meshes = {*previous_meshes, changes.get("mesh", {}).get("refPath", previous_meshes[0])}
        if mesh["mesh"]["refPath"] not in known_meshes:
            raise RuntimeError(f"Unexpected mesh on {path}/{layer}: {mesh['mesh']}")
        before[layer] = {"mesh": copy.deepcopy(mesh), "inputs": {}}
        desired = {**mesh, **changes}
        overrides = (renderer_overrides or {}).get(layer, {})
        previous_overrides = {key: values[key] for key in overrides}
        renderer_changed = not matches(mesh, desired) or not matches(previous_overrides, overrides)
        if renderer_changed and not verify_only:
            client.niagara("SetRendererData", {"renderer": loc, "rendererData": {
                "propertyValues": json.dumps({"meshes": [desired], **overrides})}}, f"{layer}-set-renderer")
        _, checked = renderer(client, path, layer, graph, "after")
        checked_overrides = {key: checked[key] for key in overrides}
        if not matches(checked["Meshes"][0], desired) or not matches(checked_overrides, overrides):
            raise RuntimeError(f"Renderer readback failed on {path}/{layer}")
        after[layer] = {"mesh": checked["Meshes"][0], "inputs": {}}
        if overrides:
            before[layer]["renderer"] = previous_overrides
            after[layer]["renderer"] = checked_overrides

        if any(script == UPDATE for script, *_ in inputs):
            present = any(module["moduleName"] == SCALE_MODULE for module in graph["particleUpdateScript"]["modules"])
            if not present and verify_only:
                raise RuntimeError(f"Missing {SCALE_MODULE} on {path}/{layer}")
            if not present:
                client.niagara("AddModule", {"moduleLocationRef": ref(path, layer, UPDATE),
                                            "moduleAsset": {"refPath": SCALE_ASSET}}, f"{layer}-add-scale")
        for script, module, label, kind, value in inputs:
            args = {"stackInputRef": ref(path, layer, script, module, names=(label,))}
            desired_value = {"struct": {"refPath": kind}, "value": value}
            key = f"{layer}-{label.replace(' ', '-')}"
            prior = client.niagara("GetStackInputData", args, f"before-{key}")
            before[layer]["inputs"][label] = prior
            if not matches(prior, desired_value) and not verify_only:
                client.niagara("SetStackInputData", {**args, "inputData": desired_value}, f"edit-{key}")
            current = client.niagara("GetStackInputData", args, f"after-{key}")
            if not matches(current, desired_value):
                raise RuntimeError(f"Input readback failed on {path}/{layer}/{label}: {current}")
            after[layer]["inputs"][label] = current
    return {"before": before, "after": after}


def compile_state(client, path):
    key = path.rsplit("/", 1)[-1]
    args = {"system": {"refPath": object_path(path)}}
    for index in range(30):
        state = client.niagara("GetSystemCompileState", args, f"{key}-compile-{index}")
        if state["aggregateStatus"] == "UpToDate":
            break
        time.sleep(.35)
    issues = client.niagara("GetStackIssues", args, f"{key}-issues")
    if state["aggregateStatus"] != "UpToDate" or issues["numErrors"] or issues["numWarnings"]:
        raise RuntimeError(f"Unclean Niagara compile state for {path}: {state}; {issues}")
    return {"status": state["aggregateStatus"], "errors": issues["numErrors"], "warnings": issues["numWarnings"]}


def tune_systems(port, report_path, mesh, tuning, *, verify_only, renderer_overrides=None):
    client = Client(f"http://127.0.0.1:{port}/mcp", report_path.parent / "rpc")
    schema = client.tool("describe_toolset", {"toolset_name": TOOLSET}, "niagara-schema")
    if schema.get("name") != TOOLSET:
        raise RuntimeError(f"Missing official Niagara toolset {TOOLSET}")
    if client.tool("call_tool", {"toolset_name": "EditorToolset.EditorAppToolset",
                                 "tool_name": "IsPIERunning", "arguments": {}}, "pie-active") is not False:
        raise RuntimeError("Use an idle, isolated authoring editor")
    if not client.tool("call_tool", {"toolset_name": ASSET_TOOLSET, "tool_name": "exists",
                                     "arguments": {"path": mesh}}, "authored-mesh-exists"):
        raise RuntimeError(f"Author and save the new mesh first: {mesh}")
    report = {}
    for path, layers in tuning.items():
        row = update_layers(client, path, layers, verify_only=verify_only,
                            renderer_overrides=(renderer_overrides or {}).get(path))
        row["compile"] = compile_state(client, path)
        report[path] = row
    if not verify_only and not client.tool("call_tool", {
        "toolset_name": ASSET_TOOLSET, "tool_name": "save_assets", "arguments": {"asset_paths": list(tuning)}
    }, "save-systems"):
        raise RuntimeError("Failed to save the Niagara systems")
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return report


def recipe_arguments(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--verify-only", action="store_true")
    return parser.parse_args()


def main():
    args = recipe_arguments(__doc__)
    report = tune_systems(args.port, args.report, DISCHARGE, TUNING, verify_only=args.verify_only)
    print(f"KNUCKLE_JAB_DISCHARGE_NIAGARA_READY systems={len(report)} report={args.report}")


if __name__ == "__main__":
    main()

"""Tune the terminal Flurry stream and its release rings with the Unreal Niagara toolset."""

from TuneKnuckleJabDischargeMCP import (
    BURST, EXPRESSION, FOLDER, INTEGER, SCALE, UPDATE, VECTOR, drift, mesh_properties,
    object_path, planned_inputs, recipe_arguments, tune_systems, vector,
)


SYSTEM = f"{FOLDER}/NS_KnuckleEnergy_FlurryFinisherLaunch"
STREAM = f"{FOLDER}/SM_KnuckleFlurryFinisherStream"
FRONTS = f"{FOLDER}/SM_KnuckleFlurryFinisherRings"
COIL = object_path(f"{FOLDER}/SM_KnuckleStrikeCoil")


def expand(scale_factor):
    return [(*SCALE, "Initial Mesh Scale", VECTOR, vector((1, 1, 1))),
            (*SCALE, "Scale Factor", EXPRESSION, {"hlslExpression": scale_factor})]


# As the streamer grows, unfold its descent at the same time as its forward length.
advance = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.60), 2.20)"
STREAM_SCALE = f"float3(lerp(0.30, 1.0, {advance}), lerp(0.54, 1.0, {advance}), lerp(0.24, 1.0, {advance}))"
ring = "lerp(0.58, 1.0, saturate(Particles.NormalizedAge / 0.60))"
RING_SCALE = f"float3(1.0, {ring}, {ring})"
RING_MESH = mesh_properties((.98, 1.29, 1.22), -6, pivot=(175, 0, -65))
RING_MESH["rotation"]["yaw"] = -24

open_fronts = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.78), 1.65)"
FRONT_SCALE = (f"float3(lerp(0.58, 1.12, {open_fronts}), "
               f"lerp(0.44, 1.12, {open_fronts}), lerp(0.49, 1.08, {open_fronts}))")


TUNING = {
    SYSTEM: {
        "StormStroke": (
            object_path(f"{FOLDER}/SM_KnuckleStrikeArc"),
            mesh_properties((1.01, .89, 1.13), asset=STREAM),
            planned_inputs(.008, (.141, .156), (1.25, 2.15, 4.15, .57))
            + drift((.99, 0, .04), 68, 4) + expand(STREAM_SCALE),
        ),
        "JadeCurrent": (
            COIL, RING_MESH,
            planned_inputs(.026, (.106, .148), (6.35, 2.97, .55, .91))
            + drift((.99, 0, -.08), 290, 7) + expand(RING_SCALE),
        ),
        "DirectionalBurst": (
            object_path(f"{FOLDER}/SM_KnuckleEnergyWisp"), mesh_properties((1.0, 1.0, 1.0), -5, asset=FRONTS),
            [(*BURST, "Spawn Count", INTEGER, {"value": 1})]
            + planned_inputs(.004, (.096, .096), (8.4, 4.05, .82, .88))
            + drift((1, 0, 0), 330, 0)
            + [(UPDATE, "GravityForce", "Gravity", VECTOR, vector((0, 0, 0)))]
            + expand(FRONT_SCALE),
        ),
    },
}


def main():
    args = recipe_arguments(__doc__)
    report = tune_systems(args.port, args.report, FRONTS, TUNING, verify_only=args.verify_only,
                          renderer_overrides={SYSTEM: {"DirectionalBurst": {"FacingMode": "Default"}}})
    print(f"KNUCKLE_FLURRY_FINISHER_NIAGARA_READY systems={len(report)} report={args.report}")


if __name__ == "__main__":
    main()

"""Tune the terminal Flurry stream and its amber front with the Unreal Niagara toolset."""

from TuneKnuckleJabDischargeMCP import (
    EXPRESSION, FOLDER, SCALE, VECTOR, drift, mesh_properties, object_path,
    planned_inputs, recipe_arguments, tune_systems, vector,
)


SYSTEM = f"{FOLDER}/NS_KnuckleEnergy_FlurryFinisherLaunch"
STREAM = f"{FOLDER}/SM_KnuckleFlurryFinisherStream"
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
            object_path(f"{FOLDER}/SM_KnuckleEnergyWisp"), mesh_properties((.48, .20, .17), -16),
            planned_inputs(.006, (.061, .103), (2.18, 2.64, 4.60, .55))
            + drift((.91, 0, -.42), 318, 17),
        ),
    },
}


def main():
    args = recipe_arguments(__doc__)
    report = tune_systems(args.port, args.report, STREAM, TUNING, verify_only=args.verify_only)
    print(f"KNUCKLE_FLURRY_FINISHER_NIAGARA_READY systems={len(report)} report={args.report}")


if __name__ == "__main__":
    main()

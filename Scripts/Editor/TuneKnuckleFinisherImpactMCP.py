"""Tune the Flurry's confirmed final flash and three low dust lobes in Niagara."""

from TuneKnuckleJabDischargeMCP import (
    BURST, EXPRESSION, FOLDER, INTEGER, SCALE, VECTOR, drift, mesh_properties, object_path,
    planned_inputs, recipe_arguments, tune_systems, vector,
)


SYSTEM = f"{FOLDER}/NS_KnuckleEnergy_FlurryFinisherImpact"
SOURCE_FLASH = f"{FOLDER}/SM_KnuckleImpactFlash"
FLASH = f"{FOLDER}/SM_KnuckleFlurryFinisherFlash"
FOCUSED_FLASH = f"{FOLDER}/SM_KnuckleFlurryFocusedFlash"
COIL = object_path(f"{FOLDER}/SM_KnuckleStrikeCoil")
SPHERE = "/Engine/BasicShapes/Sphere.Sphere"


def expand(expression):
    return [(*SCALE, "Initial Mesh Scale", VECTOR, vector((1, 1, 1))),
            (*SCALE, "Scale Factor", EXPRESSION, {"hlslExpression": expression})]


flash_age = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.59), 2.35)"
flash_size = f"lerp(0.65, 1.0, {flash_age})"
DUST_AGE = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge), 2.7)"
DUST_XY = f"lerp(0.66, 1.33, {DUST_AGE})"
DUST_Z = f"lerp(0.76, 1.12, {DUST_AGE})"
DUST_SCALE = f"float3({DUST_XY}, {DUST_XY}, {DUST_Z})"


def dust(scale, pivot, count, delay, lifetime, tint, axis, speed, angle):
    return (SPHERE, mesh_properties(scale, pivot=pivot),
            [(*BURST, "Spawn Count", INTEGER, {"value": count})]
            + planned_inputs(delay, lifetime, tint) + drift(axis, speed, angle) + expand(DUST_SCALE))


TUNING = {
    SYSTEM: {
        "ImpactCore": (
            (object_path(SOURCE_FLASH), object_path(FLASH)),
            mesh_properties((2.72, 3.08, 2.72), asset=FOCUSED_FLASH),
            planned_inputs(0, (.064, .074), (1.80, 1.58, 1.27, .78))
            + expand(f"float3({flash_size}, {flash_size}, {flash_size})"),
        ),
        "JadeSeal": (
            COIL, mesh_properties((.84, 1.24, 1.03), 35, pivot=(31, 0, -55)),
            planned_inputs(.025, (.076, .105), (2.80, 1.55, .49, .35)),
        ),
        "ImpactHaze": dust((2.04, 1.40, .58), (29, -139, -110), 4, .019, (.161, .195),
                           (.180, .149, .118, .71), (.30, -.95, .13), 194, 29),
        "GroundDustNear": dust((1.64, 1.10, .48), (-106, -31, -108), 3, .037, (.153, .179),
                               (.157, .133, .106, .64), (-.91, -.13, .10), 158, 31),
        "GroundDustFar": dust((2.13, 1.52, .57), (94, 137, -108), 4, .052, (.149, .175),
                              (.183, .167, .143, .74), (.43, .88, .17), 211, 31),
    },
}


def main():
    args = recipe_arguments(__doc__)
    report = tune_systems(args.port, args.report, FOCUSED_FLASH, TUNING, verify_only=args.verify_only)
    print(f"KNUCKLE_FLURRY_FINISHER_IMPACT_READY systems={len(report)} report={args.report}")


if __name__ == "__main__":
    main()

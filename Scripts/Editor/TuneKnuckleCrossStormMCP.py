"""Author the Cross upward discharge and lingering dust with official Niagara tools."""

from TuneKnuckleJabDischargeMCP import (
    EXPRESSION, FOLDER, SCALE, VECTOR, drift, mesh_properties, object_path, planned_inputs,
    plume, recipe_arguments, tune_systems, vector,
)


LAUNCH = f"{FOLDER}/NS_KnuckleEnergy_CrossLaunch"
IMPACT = f"{FOLDER}/NS_KnuckleEnergy_CrossImpact"
STORM = f"{FOLDER}/SM_KnuckleCrossStorm"
COIL = object_path(f"{FOLDER}/SM_KnuckleStrikeCoil")
SPHERE = "/Engine/BasicShapes/Sphere.Sphere"

# The authored mesh rises in +Z. Let it reach its peak while its lower branches are still bright.
rise = "1.0 - pow(1.0 - saturate(Particles.NormalizedAge / 0.67), 2.30)"
RISE_SCALE = f"float3(lerp(0.65, 1.0, {rise}), lerp(0.50, 1.0, {rise}), lerp(0.30, 1.0, {rise}))"

TUNING = {
    LAUNCH: {
        "StormStroke": (
            object_path(f"{FOLDER}/SM_KnuckleStrikeArc"),
            mesh_properties((1.02, 1.08, .81), asset=STORM),
            planned_inputs(.014, (.112, .146), (1.44, 2.53, 4.91, .52))
            + drift((.27, 0.0, .96), 85, 9)
            + [(*SCALE, "Initial Mesh Scale", VECTOR, vector((1, 1, 1))),
               (*SCALE, "Scale Factor", EXPRESSION, {"hlslExpression": RISE_SCALE})],
        ),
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
            planned_inputs(.024, (.083, .111), (.89, 1.65, 3.04, .38)),
        ),
        "ImpactHaze": (
            SPHERE, mesh_properties((1.43, 1.12, .77), pivot=(55, -108, -67)),
            plume(5, .025, (.308, .391), (.11, .14, .179, .99), (.41, -.89, .22)),
        ),
        "GroundDustNear": (
            SPHERE, mesh_properties((1.24, .98, .72), pivot=(-69, -11, -73)),
            plume(4, .047, (.331, .402), (.119, .146, .183, .99), (-.92, -.14, .26)),
        ),
        "GroundDustFar": (
            SPHERE, mesh_properties((1.46, 1.13, .86), pivot=(48, 103, -74)),
            plume(5, .058, (.328, .405), (.124, .151, .188, .99), (.37, .90, .24)),
        ),
    },
}


def main():
    args = recipe_arguments(__doc__)
    report = tune_systems(args.port, args.report, STORM, TUNING, verify_only=args.verify_only)
    print(f"KNUCKLE_CROSS_STORM_NIAGARA_READY systems={len(report)} report={args.report}")


if __name__ == "__main__":
    main()

"""Stagger the two recovery steps on the existing Manny Flurry sequence."""

import json
import math
from pathlib import Path
import runpy

import unreal


HERE = Path(__file__).resolve().parent
WEIGHTED = runpy.run_path(str(HERE / "ApplyKnuckleFinisherWeightedRelease.py"))
WEIGHT = WEIGHTED["WEIGHT"]
BOXING = WEIGHT["BOXING"]
elements = WEIGHT["elements"]
require = WEIGHT["require"]
RATE = WEIGHT["RATE"]
START, END = 241, 283
REAR_LIFT, LEAD_LIFT = 6.7, 6.0
FEET = ("ball_l", "ball_r")


def progress(frame, start, end):
    return min(1.0, max(0.0, (frame - start) / (end - start)))


def step_target(poses, first, last, side, alpha, lift):
    start_toe = poses.component(first, f"ball_{side}")
    end_toe = poses.component(last, f"ball_{side}")
    ease = WEIGHT["ease"](alpha)
    point = start_toe.translation + (end_toe.translation - start_toe.translation) * ease
    # A short swing with zero upward speed at both contacts.
    point.z += lift * 16 * (alpha * (1 - alpha)) ** 2
    slerp = unreal.MathLibrary.quat_slerp
    ankle = slerp(poses.component(first, f"foot_{side}").rotation,
                  poses.component(last, f"foot_{side}").rotation, ease)
    toe = slerp(start_toe.rotation, end_toe.rotation, ease)
    return point, ankle, toe


def recovery(poses, source):
    # Use the same post-punch pelvis and endpoint poses. Prefer allowing the
    # rear step to finish before the lead leg swings, within actual leg reach.
    for transition in (262, 259, 256):
        planned = {}
        try:
            for frame in range(START + 1, END):
                original = source[frame]
                pose = original.copy()
                for side, beginning, ending, lift in (
                    ("r", START + 2, transition, REAR_LIFT),
                    ("l", transition, END, LEAD_LIFT),
                ):
                    alpha = progress(frame, beginning, ending)
                    target = step_target(poses, source[START], source[END], side, alpha, lift)
                    WEIGHT["planted_ankle"](poses, pose, original, side, *target)
                planned[frame] = pose
            return planned, transition
        except RuntimeError as error:
            if "leg's reach" not in str(error):
                raise
            last_error = error
    raise RuntimeError(f"Could not stagger the steps on the original loaded pelvis: {last_error}")


def inspect(poses, source, candidate, transition):
    def samples(data):
        return [{bone: elements(poses.component(pose, bone).translation) for bone in FEET}
                for _, pose in sorted(data.items())]

    before, after = samples(source), samples({**source, **candidate})
    split = transition - START
    drift = {}
    movement = {}
    for bone, held in (("ball_l", after[:split + 1]), ("ball_r", after[split:])):
        drift[bone] = max(math.dist(held[0][bone], row[bone]) for row in held)
        movement[bone] = max(math.dist(a[bone], b[bone]) for a, b in zip(after, after[1:]))
    lift = {bone: max(row[bone][2] for row in after) - max(after[0][bone][2], after[-1][bone][2])
            for bone in FEET}
    require(max(drift.values()) <= 0.10 and max(movement.values()) <= 4.0 and min(lift.values()) >= 3.0,
            f"Recovery foot support or lift failed: drift={drift}, travel={movement}, lift={lift}")
    return {"first_key": START, "last_key": END, "rear_land_and_lead_release_key": transition,
            "support_drift_cm": drift, "largest_ball_key_step_cm": movement, "swing_above_endpoints_cm": lift,
            "baseline_ball_positions_component_cm": before, "candidate_ball_positions_component_cm": after}


def main(*, apply=False, report_path=None):
    chamber = runpy.run_path(str(HERE / "ApplyKnuckleFinisherChamber.py"))
    installed = chamber["main"]()
    require(installed["status"] == "verified" and "weighted_release_fingerprint" in installed,
            "Install the verified weighted Flurry before editing its recovery")
    assets = unreal.EditorAssetLibrary
    sequence = BOXING["require_asset"](WEIGHT["SEQUENCE"], unreal.AnimSequence)
    tag = WEIGHT["RECOVERY_FOOTWORK_TAG"]
    version = WEIGHT["RECOVERY_FOOTWORK_VERSION"]
    baseline_fingerprint = installed["weighted_release_fingerprint"]
    receipt = {"sequence": WEIGHT["SEQUENCE"], "montage": WEIGHT["MONTAGE"], "skill": WEIGHT["SKILL"],
               "frame_rate": RATE, "play_rate": WEIGHT["PLAY_RATE"], "source_fingerprint": baseline_fingerprint,
               "authored_contacts": installed["authored_contacts_seconds"], "effect_bindings": installed["effect_bindings"]}
    if assets.get_metadata_tag(sequence, tag):
        receipt.update(status="verified", key_fingerprint=installed["recovery_footwork_fingerprint"])
    else:
        poses = BOXING["BoxingPoses"]()
        poses.options.set_editor_property("should_retarget", False)
        poses.options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
        head_chain = [str(bone) for bone in unreal.AnimationLibrary.find_bone_path_to_root(sequence, "head")]
        require(head_chain and head_chain[0] == "head" and head_chain[-1] == "root", "Could not resolve Manny head chain")
        poses.parents.update(zip(head_chain, head_chain[1:]))
        tracks = {str(name) for name in WEIGHT["prop"](sequence, "data_model_interface").get_bone_track_names()}
        bones = tuple(bone for bone in (*WEIGHT["UPPER"], *WEIGHT["LEGS"]) if bone in tracks)
        require(all(bone in tracks for bone in (*WEIGHT["LEGS"], "root")), "Manny is missing required recovery tracks")
        preserved = (*installed["authored_contacts_seconds"], installed["authored_contacts_seconds"][-1]
                     + 0.100 * WEIGHT["PLAY_RATE"], START / RATE, END / RATE)
        require(preserved[-3] < preserved[-2], "The recovery overlaps the protected first 100ms")
        source = {frame: poses.local(unreal.AnimPoseExtensions.get_anim_pose_at_frame(sequence, frame, poses.options))
                  for frame in range(START, END + 1)}
        planned, transition = recovery(poses, source)
        receipt.update(status="probed", telemetry=inspect(poses, source, planned, transition))
        if apply:
            keys = WEIGHT["sampled_keys"](sequence, poses, (*bones, "root"))
            require(WEIGHT["digest"](keys, bones) == baseline_fingerprint, "Flurry changed during the recovery probe")
            before = chamber["pose_signatures"](poses, sequence, preserved)
            terminal, key_deltas = WEIGHTED["save_tracks"](sequence, poses, bones, keys, source, planned)
            after = chamber["pose_signatures"](poses, sequence, preserved)
            distance = max(math.dist(a[0], b[0]) for first, second in zip(before, after, strict=True)
                           for a, b in zip(first, second, strict=True))
            rotation = max(chamber["quaternion_delta"](a[1], b[1]) for first, second in zip(before, after, strict=True)
                           for a, b in zip(first, second, strict=True))
            require(terminal != baseline_fingerprint and distance <= .01 and rotation <= 2e-6,
                    "A protected Flurry pose changed or the edited footwork did not write")
            assets.set_metadata_tag(sequence, tag, f"{version}:{baseline_fingerprint}:{terminal}")
            if not assets.save_loaded_asset(sequence, only_if_is_dirty=False):
                assets.remove_metadata_tag(sequence, tag)
                raise RuntimeError("Could not save the recovery footwork")
            receipt.update(status="saved", key_fingerprint=terminal, max_readback_deltas=key_deltas,
                           protected_pose_delta_cm=distance, protected_pose_quaternion_delta=rotation)
    if report_path:
        Path(report_path).write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_FINISHER_RECOVERY_FOOTWORK_READY status={receipt['status']} report={report_path}")
    return receipt


if __name__ == "__main__":
    main()

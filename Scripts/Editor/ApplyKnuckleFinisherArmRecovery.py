"""Ease the right-arm return on the existing boxing Flurry after the discharge hold."""

import json
import math
from pathlib import Path
import runpy

import unreal


HERE = Path(__file__).resolve().parent
WEIGHTED = runpy.run_path(str(HERE / "ApplyKnuckleFinisherWeightedRelease.py"))
WEIGHT = WEIGHTED["WEIGHT"]
BOXING = WEIGHT["BOXING"]
require = WEIGHT["require"]
RATE, PLAY_RATE = WEIGHT["RATE"], WEIGHT["PLAY_RATE"]
START, END = 240, 274
ARM = ("upperarm_r", "lowerarm_r", "hand_r")
FRAMES = range(START, END + 1)


def solve_arm(poses, sample, target, hand_rotation):
    math_api = unreal.MathLibrary
    upper, lower, hand = (poses.component(sample, bone) for bone in ARM)
    elbow_axis = lower.translation - upper.translation
    upper_length = BOXING["length"](elbow_axis)
    lower_length = BOXING["length"](hand.translation - lower.translation)
    reach = target - upper.translation
    distance = BOXING["length"](reach)
    direction = reach / distance
    safe_distance = min(upper_length + lower_length - .01,
                        max(abs(upper_length - lower_length) + .01, distance))
    require(abs(distance - safe_distance) <= .25, "Flurry guard path reaches outside the arm")
    target = upper.translation + direction * safe_distance
    distance = safe_distance
    side = elbow_axis - direction * BOXING["dot"](elbow_axis, direction)
    side_length = BOXING["length"](side)
    require(side_length > .1, "Flurry arm recovery is missing its elbow bend plane")
    along = (upper_length ** 2 + distance ** 2 - lower_length ** 2) / (2 * distance)
    lift = math.sqrt(max(0., upper_length ** 2 - along ** 2))
    elbow = direction * along + side * (lift / side_length)

    value = sample.copy()
    upper.rotation = math_api.quat_find_between_vectors(elbow_axis, elbow) * upper.rotation
    value[ARM[0]] = math_api.make_relative_transform(upper, poses.component(sample, poses.parents[ARM[0]]))
    lower, hand = (poses.component(value, bone) for bone in ARM[1:])
    lower.rotation = math_api.quat_find_between_vectors(hand.translation - lower.translation,
                                                        target - lower.translation) * lower.rotation
    value[ARM[1]] = math_api.make_relative_transform(lower, upper)
    hand.rotation = hand_rotation
    value[ARM[2]] = math_api.make_relative_transform(hand, lower)

    for bone in ARM:
        value[bone].translation = sample[bone].translation
        value[bone].scale3d = sample[bone].scale3d
    return value


def recovery_poses(poses, source, tangent_strength):
    samples = {frame: poses.component(pose, "hand_r") for frame, pose in source.items()}
    start, end = samples[START], samples[END]
    duration = END - START
    incoming = (start.translation - samples[START - 1].translation) * (duration * tangent_strength)
    outgoing = (samples[END + 1].translation - end.translation) * (duration * tangent_strength)
    slerp = unreal.MathLibrary.quat_slerp
    output = {}
    for frame in range(START + 1, END):
        t = (frame - START) / duration
        progress = WEIGHT["ease"](t)
        # Carry the measured endpoint motion into the new wrist path while keeping the Manny arm lengths.
        target = (start.translation + (end.translation - start.translation) * progress
                  + incoming * (t * (1 - t) ** 2) - outgoing * (t ** 2 * (1 - t)))
        rotation = slerp(start.rotation, end.rotation, progress)
        output[frame] = solve_arm(poses, source[frame], target, rotation)
    return output


def hand_path(poses, data):
    points = [WEIGHT["elements"](poses.component(data[frame], "hand_r").translation) for frame in FRAMES]
    elbows, trunk_gaps = [], []
    for frame, point in zip(FRAMES, points, strict=True):
        chest = poses.component(data[frame], "spine_02").translation
        trunk_gaps.append(math.dist(point, WEIGHT["elements"](chest)))
        elbows.append(WEIGHT["elements"](poses.component(data[frame], "lowerarm_r").translation))
    return {
        "peak_step_cm": max(math.dist(a, b) for a, b in zip(points, points[1:])),
        "peak_upward_step_cm": max(b[2] - a[2] for a, b in zip(points, points[1:])),
        "below_first_wrist_cm": points[0][2] - min(point[2] for point in points),
        "min_wrist_to_chest_cm": min(trunk_gaps),
        "peak_elbow_step_cm": max(math.dist(a, b) for a, b in zip(elbows, elbows[1:])),
        "positions_component_cm": points,
    }


def improves(before, after):
    return (after["peak_step_cm"] <= .88 * before["peak_step_cm"]
            and after["peak_upward_step_cm"] <= .85 * before["peak_upward_step_cm"]
            and after["below_first_wrist_cm"] <= .75 * before["below_first_wrist_cm"]
            and after["peak_elbow_step_cm"] <= 1.10 * before["peak_elbow_step_cm"]
            and after["min_wrist_to_chest_cm"] >= .92 * before["min_wrist_to_chest_cm"])


def main(*, apply=False, report_path=None):
    chamber = runpy.run_path(str(HERE / "ApplyKnuckleFinisherChamber.py"))
    installed = chamber["main"]()
    baseline = installed.get("recovery_footwork_fingerprint")
    require(installed["status"] == "verified" and baseline, "Install the verified Flurry footwork first")
    sequence = BOXING["require_asset"](WEIGHT["SEQUENCE"], unreal.AnimSequence)
    assets = unreal.EditorAssetLibrary
    tag, version = WEIGHT["ARM_RECOVERY_TAG"], WEIGHT["ARM_RECOVERY_VERSION"]
    contacts = installed["authored_contacts_seconds"]
    preserved = (*contacts, contacts[-1] + .100 * PLAY_RATE, START / RATE, END / RATE)
    require(preserved[-3] < preserved[-2], "Arm recovery would change a protected release pose")
    receipt = {"sequence": WEIGHT["SEQUENCE"], "montage": WEIGHT["MONTAGE"], "skill": WEIGHT["SKILL"],
               "binding_paths": installed["effect_bindings"], "authored_contacts_seconds": contacts,
               "raw_frame_rate": RATE, "play_rate": PLAY_RATE, "source_fingerprint": baseline,
               "edited_bones": ARM, "edited_key_window": [START + 1, END - 1],
               "protected_pose_seconds": preserved}
    if installed.get("arm_recovery_fingerprint"):
        receipt.update(status="verified", key_fingerprint=installed["arm_recovery_fingerprint"])
    else:
        poses = BOXING["BoxingPoses"]()
        poses.options.set_editor_property("should_retarget", False)
        poses.options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
        model = WEIGHT["prop"](sequence, "data_model_interface")
        tracks = {str(name) for name in model.get_bone_track_names()}
        bones = tuple(bone for bone in (*WEIGHT["UPPER"], *WEIGHT["LEGS"]) if bone in tracks)
        require(all(bone in tracks for bone in (*ARM, "root")), "Missing Manny arm or root track")
        source = {frame: poses.local(unreal.AnimPoseExtensions.get_anim_pose_at_frame(sequence, frame, poses.options))
                  for frame in range(START - 1, END + 2)}
        before = hand_path(poses, source)
        trials = {}
        for strength in (.70, .52, .88):
            planned = recovery_poses(poses, source, strength)
            after = hand_path(poses, {**source, **planned})
            if improves(before, after):
                break
            trials[strength] = {key: round(value, 4) for key, value in after.items() if isinstance(value, float)}
        else:
            base = {key: round(value, 4) for key, value in before.items() if isinstance(value, float)}
            raise RuntimeError(f"No arm blend improved recovery and clearance: baseline={base}, candidates={trials}")
        receipt.update(status="probed", tangent_strength=strength, wrist_path_before=before, wrist_path_after=after)
        if apply:
            keys = WEIGHT["sampled_keys"](sequence, poses, (*bones, "root"))
            require(WEIGHT["digest"](keys, bones) == baseline, "Flurry changed during the arm probe")
            old_pose = chamber["pose_signatures"](poses, sequence, preserved)
            terminal, deltas = WEIGHTED["save_tracks"](sequence, poses, bones, keys, source, planned)
            new_pose = chamber["pose_signatures"](poses, sequence, preserved)
            pairs = [(a, b) for first, second in zip(old_pose, new_pose, strict=True)
                     for a, b in zip(first, second, strict=True)]
            position_delta = max(math.dist(a[0], b[0]) for a, b in pairs)
            rotation_delta = max(chamber["quaternion_delta"](a[1], b[1]) for a, b in pairs)
            require(terminal != baseline and position_delta <= .01 and rotation_delta <= 2e-6,
                    "Protected Flurry pose changed or arm keys did not write")
            assets.set_metadata_tag(sequence, tag, f"{version}:{baseline}:{terminal}")
            if not assets.save_loaded_asset(sequence, only_if_is_dirty=False):
                assets.remove_metadata_tag(sequence, tag)
                raise RuntimeError("Could not save the Flurry arm recovery")
            receipt.update(status="saved", key_fingerprint=terminal, max_readback_deltas=deltas,
                           protected_pose_delta_cm=position_delta, protected_pose_quaternion_delta=rotation_delta)
    if report_path:
        Path(report_path).write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_FINISHER_ARM_RECOVERY_READY status={receipt['status']} report={report_path}")
    return receipt


if __name__ == "__main__":
    main()

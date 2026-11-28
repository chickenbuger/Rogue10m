"""Shape the charged Flurry's final drive and loaded recovery on the existing boxing sequence."""

from bisect import bisect_left
import json
import math
from pathlib import Path
import runpy

import unreal


HERE = Path(__file__).resolve().parent
WEIGHT = runpy.run_path(str(HERE / "ApplyKnuckleFinisherWeightTransfer.py"))
BOXING = WEIGHT["BOXING"]
prop = BOXING["prop"]
require = WEIGHT["require"]
elements = WEIGHT["elements"]
evaluate = WEIGHT["evaluate"]
ease = WEIGHT["ease"]
RATE = WEIGHT["RATE"]
PLAY_RATE = WEIGHT["PLAY_RATE"]
TAG = WEIGHT["WEIGHTED_RELEASE_TAG"]
VERSION = WEIGHT["WEIGHTED_RELEASE_VERSION"]
DRIVE_START, DRIVE_END = 207, 223
SETTLE_START, SETTLE_PEAK, SETTLE_HOLD, SETTLE_END = 241, 252, 256, 283
MARKERS = ("pelvis", "spine_02", "head", "hand_l", "hand_r", "ball_l", "ball_r")


def component_positions(poses, sample, bones=MARKERS):
    return {bone: elements(poses.component(sample, bone).translation) for bone in bones}


def drive_poses(poses, sequence, baseline, upper):
    frames = range(DRIVE_START, DRIVE_END + 1)
    wrists = [component_positions(poses, baseline[frame], ("hand_r",))["hand_r"] for frame in frames]
    arc = [0.0]
    for first, second in zip(wrists, wrists[1:]):
        arc.append(arc[-1] + math.dist(first, second))
    require(55.0 < arc[-1] < 155.0, f"Unexpected final wrist path: {arc[-1]:.2f} cm")
    planned = {}
    for frame in range(DRIVE_START + 1, DRIVE_END):
        progress = ease((frame - DRIVE_START) / (DRIVE_END - DRIVE_START))
        distance = progress * arc[-1]
        next_key = bisect_left(arc, distance, 1)
        previous_key = next_key - 1
        fraction = (distance - arc[previous_key]) / (arc[next_key] - arc[previous_key])
        donor = evaluate(poses, sequence, (DRIVE_START + previous_key + fraction) / RATE)
        sample = baseline[frame].copy()
        for bone in upper:
            sample[bone] = donor[bone]
        planned[frame] = sample
    return planned


def settled_pose(poses, original, amount):
    math_api = unreal.MathLibrary
    pose = original.copy()
    pelvis = poses.component(pose, "pelvis")
    pelvis.translation += unreal.Vector(0.0, 5.8, -3.5) * amount
    pose["pelvis"] = math_api.make_relative_transform(pelvis, pose["root"])

    chest = poses.component(pose, "spine_02")
    pitch, scalar = BOXING["half_angle"](-7.5 * amount)
    chest.rotation = unreal.Quat(pitch, 0.0, 0.0, scalar) * chest.rotation
    pose["spine_02"] = math_api.make_relative_transform(chest, poses.component(pose, poses.parents["spine_02"]))

    for side in ("l", "r"):
        toe = poses.component(original, f"ball_{side}")
        ankle = poses.component(original, f"foot_{side}")
        rotation = ankle.rotation
        if side == "r":
            forward = toe.translation - ankle.translation
            side_length = math.hypot(forward.x, forward.y)
            require(side_length > 0.01, "The rear foot has no horizontal pivot axis")
            pitch, scalar = BOXING["half_angle"](-4.0 * amount)
            rotation = unreal.Quat(pitch * forward.y / side_length, -pitch * forward.x / side_length,
                                   0.0, scalar) * rotation
        WEIGHT["planted_ankle"](poses, pose, original, side, toe.translation, rotation, toe.rotation)
    return pose


def recovery_poses(poses, baseline):
    error = None
    for amplitude in (1.0, 0.82, 0.66):
        try:
            planned = {}
            for frame in range(SETTLE_START + 1, SETTLE_END):
                ramp = ease((frame - SETTLE_START) / (SETTLE_PEAK - SETTLE_START))
                recover = 1.0 - ease((frame - SETTLE_HOLD) / (SETTLE_END - SETTLE_HOLD))
                planned[frame] = settled_pose(poses, baseline[frame], amplitude * ramp * recover)
            return planned, amplitude
        except RuntimeError as failure:
            if "leg's reach" not in str(failure):
                raise
            error = failure
    raise RuntimeError(f"Could not keep both toes supported through recovery: {error}")


def summarize(poses, baseline, planned, release):
    current = {**baseline, **planned}
    report = {}
    for label, frames in (("before", baseline), ("after", current)):
        wrist = [component_positions(poses, frames[frame], ("hand_r",))["hand_r"]
                 for frame in range(DRIVE_START, DRIVE_END + 1)]
        report[label] = {
            "largest_wrist_step_cm_per_120hz_key": max(math.dist(a, b) for a, b in zip(wrist, wrist[1:])),
            "largest_forward_step_cm_per_120hz_key": max(b[1] - a[1] for a, b in zip(wrist, wrist[1:])),
            "poses_component_cm": {str(frame): component_positions(poses, frames[frame])
                                   for frame in (207, 213, 218, 223, 239, 246, 252, 266, 283)},
        }
    before, after = report["before"], report["after"]
    toes = ("ball_l", "ball_r")
    foot_drift = 0.0
    for frame in planned:
        original_feet = component_positions(poses, baseline[frame], toes)
        planned_feet = component_positions(poses, current[frame], toes)
        for bone in toes:
            foot_drift = max(foot_drift, math.dist(original_feet[bone], planned_feet[bone]))
    peak = str(SETTLE_PEAK)
    hips_before = before["poses_component_cm"][peak]["pelvis"]
    hips_after = after["poses_component_cm"][peak]["pelvis"]
    initial_step = before["largest_forward_step_cm_per_120hz_key"]
    final_step = after["largest_forward_step_cm_per_120hz_key"]
    forward = hips_after[1] - hips_before[1]
    drop = hips_before[2] - hips_after[2]
    require(final_step < 0.80 * initial_step and foot_drift <= 0.10 and forward >= 3.5 and drop >= 2.0,
            f"Weighted release pose limits: step {initial_step:.3f}->{final_step:.3f} cm, "
            f"toe delta {foot_drift:.3f} cm, pelvis forward {forward:.3f} cm and down {drop:.3f} cm")
    report["largest_toe_position_delta_cm"] = foot_drift
    report["window_boundaries_seconds_relative_to_authored_contact"] = {
        key: [(frame / RATE - release) / PLAY_RATE for frame in interval]
        for key, interval in (("drive", (DRIVE_START, DRIVE_END)), ("recovery", (SETTLE_START, SETTLE_END)))
    }
    return report


def save_tracks(sequence, poses, bones, keys, baseline, planned):
    expected = {bone: tuple(list(channel) for channel in channels) for bone, channels in keys.items()}
    for frame, sample in planned.items():
        for bone in bones:
            pose = sample[bone]
            if pose is baseline[frame][bone]:
                continue
            expected[bone][0][frame] = elements(pose.translation)
            expected[bone][1][frame] = elements(pose.rotation, "xyzw")
            expected[bone][2][frame] = elements(pose.scale3d)

    controller = prop(sequence, "controller")
    controller.open_bracket("Shape Flurry final drive and recovery", False)
    try:
        for bone in bones:
            positions, rotations, scales = expected[bone]
            if expected[bone] != keys[bone]:
                require(controller.set_bone_track_keys(bone, [unreal.Vector(*v) for v in positions],
                                                       [unreal.Quat(*v) for v in rotations],
                                                       [unreal.Vector(*v) for v in scales], False),
                        f"Failed to write the planned keys for {bone}")
    finally:
        controller.close_bracket(False)

    actual = WEIGHT["sampled_keys"](sequence, poses, (*bones, "root"))
    require(actual["root"] == keys["root"], "The in-place sequence root track changed")
    peaks = [0.0, 0.0, 0.0]
    for bone in bones:
        for channel, (wanted, loaded) in enumerate(zip(expected[bone], actual[bone], strict=True)):
            for a, b in zip(wanted, loaded, strict=True):
                error = math.dist(a, b)
                if channel == 1:
                    error = min(error, math.dist(a, tuple(-x for x in b)))
                peaks[channel] = max(peaks[channel], error)
    # Fractional RAW samples become float quaternions in the controller.
    # Five millionths in quaternion distance is below 0.001 degrees.
    require(peaks[0] <= 1e-4 and peaks[1] <= 5e-6 and peaks[2] <= 1e-6, f"Key readback delta: {peaks}")
    return WEIGHT["digest"](actual, bones), peaks


def main(*, apply=False, report_path=None):
    # Reuse the installed chamber's strict skill, montage, root, rate, and provenance checks.
    chamber = runpy.run_path(str(HERE / "ApplyKnuckleFinisherChamber.py"))
    provenance = chamber["main"]()
    require(provenance["status"] == "verified", "The final drive requires the installed chamber revision")
    assets = unreal.EditorAssetLibrary
    sequence = BOXING["require_asset"](WEIGHT["SEQUENCE"], unreal.AnimSequence)
    poses = BOXING["BoxingPoses"]()
    poses.options.set_editor_property("should_retarget", False)
    poses.options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
    head_chain = [str(bone) for bone in unreal.AnimationLibrary.find_bone_path_to_root(sequence, "head")]
    require(head_chain and head_chain[0] == "head" and head_chain[-1] == "root", "Could not resolve the Manny head chain")
    poses.parents.update(zip(head_chain, head_chain[1:]))
    model = prop(sequence, "data_model_interface")
    tracks = {str(name) for name in model.get_bone_track_names()}
    bones = tuple(bone for bone in (*WEIGHT["UPPER"], *WEIGHT["LEGS"]) if bone in tracks)
    upper = tuple(bone for bone in WEIGHT["UPPER"] if bone in tracks and bone != "pelvis")
    release = provenance["authored_contacts_seconds"][-1]
    require(DRIVE_END / RATE < release < SETTLE_START / RATE and
            SETTLE_START / RATE > release + 0.100 * PLAY_RATE, "Final contact or early hold overlaps the edit")
    receipt = {"sequence": WEIGHT["SEQUENCE"], "montage": WEIGHT["MONTAGE"], "skill": WEIGHT["SKILL"],
               "frame_rate": RATE, "play_rate": PLAY_RATE, "authored_contacts": provenance["authored_contacts_seconds"],
               "effect_bindings": provenance["effect_bindings"]}
    current = assets.get_metadata_tag(sequence, TAG)
    if current:
        receipt.update(status="verified", baseline_fingerprint=current.split(":")[1], key_fingerprint=current.split(":")[2])
    else:
        base = {frame: poses.local(unreal.AnimPoseExtensions.get_anim_pose_at_frame(sequence, frame, poses.options))
                for frame in range(DRIVE_START, SETTLE_END + 1)}
        planned = drive_poses(poses, sequence, base, upper)
        recovery, strength = recovery_poses(poses, base)
        planned.update(recovery)
        receipt.update(status="probed", telemetry=summarize(poses, base, planned, release), recovery_strength=strength)
        if apply:
            keys = WEIGHT["sampled_keys"](sequence, poses, (*bones, "root"))
            baseline_fingerprint = WEIGHT["digest"](keys, bones)
            require(baseline_fingerprint == provenance["key_fingerprint"], "The chamber changed during editing")
            preserved = (*provenance["authored_contacts_seconds"], 193 / RATE, release + 0.100 * PLAY_RATE)
            before = chamber["pose_signatures"](poses, sequence, preserved)
            terminal, key_deltas = save_tracks(sequence, poses, bones, keys, base, planned)
            after = chamber["pose_signatures"](poses, sequence, preserved)
            pose_delta = max(math.dist(a[0], b[0])
                             for original, actual in zip(before, after, strict=True)
                             for a, b in zip(original, actual, strict=True))
            quat_delta = max(chamber["quaternion_delta"](a[1], b[1])
                             for original, actual in zip(before, after, strict=True)
                             for a, b in zip(original, actual, strict=True))
            require(pose_delta <= 0.01 and quat_delta <= 2e-6, "A protected contact, chamber peak, or early hold changed")
            assets.set_metadata_tag(sequence, TAG, f"{VERSION}:{baseline_fingerprint}:{terminal}")
            require(assets.save_loaded_asset(sequence, only_if_is_dirty=False), "Could not save the weighted release")
            receipt.update(status="saved", baseline_fingerprint=baseline_fingerprint, key_fingerprint=terminal,
                           max_readback_deltas=key_deltas, protected_pose_delta_cm=pose_delta,
                           protected_pose_quaternion_delta=quat_delta)
    if report_path:
        Path(report_path).write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_FINISHER_WEIGHTED_RELEASE_READY status={receipt['status']} report={report_path}")
    return receipt


if __name__ == "__main__":
    main()

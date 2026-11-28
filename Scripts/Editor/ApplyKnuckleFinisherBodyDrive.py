"""Bring the planted hip drive ahead of the final punch in the boxing Flurry."""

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
elements = WEIGHT["elements"]
RATE, PLAY_RATE = WEIGHT["RATE"], WEIGHT["PLAY_RATE"]
START, END = 201, 222
FEET = ("ball_l", "ball_r", "foot_l", "foot_r")
PUNCH_ARM = ("clavicle_r", "upperarm_r", "lowerarm_r", "hand_r")
MARKERS = ("pelvis", "spine_05", "hand_l", "hand_r", *FEET)


def envelope(frame, start, peak, end):
    ease = WEIGHT["ease"]
    return ease((frame - start) / (peak - start)) * (1 - ease((frame - peak) / (end - peak)))


def drive_poses(poses, sequence, source, strength):
    math_api = unreal.MathLibrary
    candidates = {}
    for frame in range(START + 1, END):
        original = source[frame]
        value = original.copy()
        hip_amount = strength * envelope(frame, START, 212, END)
        pelvis = poses.component(original, "pelvis")
        pelvis.translation += unreal.Vector(0.0, 5.1 * hip_amount, -2.2 * hip_amount)
        value["pelvis"] = math_api.make_relative_transform(pelvis, value["root"])

        chest = poses.component(value, "spine_02")
        pitch, cosine = BOXING["half_angle"](-4.1 * strength * envelope(frame, 205, 215, END))
        chest.rotation = unreal.Quat(pitch, 0.0, 0.0, cosine) * chest.rotation
        value["spine_02"] = math_api.make_relative_transform(chest, poses.component(value, poses.parents["spine_02"]))

        delay = 1.65 * strength * envelope(frame, 205, 215, END)
        if delay > 0.0:
            donor = WEIGHT["evaluate"](poses, sequence, (frame - delay) / RATE)
            # Keep the original upper-arm and shoulder roll as the weighted torso gets ahead of the fist.
            for bone in PUNCH_ARM:
                transform = unreal.Transform()
                transform.translation = original[bone].translation
                transform.rotation = donor[bone].rotation
                transform.scale3d = original[bone].scale3d
                value[bone] = transform

        for side in ("l", "r"):
            ball = poses.component(original, f"ball_{side}")
            foot = poses.component(original, f"foot_{side}")
            WEIGHT["planted_ankle"](poses, value, original, side, ball.translation, foot.rotation, ball.rotation)
        candidates[frame] = value
    return candidates


def sample_motion(poses, data):
    points = {frame: {bone: elements(poses.component(pose, bone).translation) for bone in MARKERS}
              for frame, pose in sorted(data.items())}
    values = list(points.values())
    halfway = {}
    for bone in ("pelvis", "spine_05", "hand_r"):
        initial, final = points[START][bone][1], points[END][bone][1]
        require(final > initial + 2.0, f"{bone} does not move forward through the Flurry drive")
        halfway[bone] = min(frame for frame, row in points.items() if row[bone][1] >= (initial + final) / 2)

    def steps(bone):
        return [(a[bone], b[bone]) for a, b in zip(values, values[1:])]

    return {
        "forward_halfway_raw_frames": halfway,
        "pelvis_backward_travel_cm": sum(max(0.0, a[1] - b[1]) for a, b in steps("pelvis")),
        "peak_pelvis_step_cm": max(math.dist(a, b) for a, b in steps("pelvis")),
        "peak_wrist_step_cm": max(math.dist(a, b) for a, b in steps("hand_r")),
        "peak_wrist_forward_step_cm": max(b[1] - a[1] for a, b in steps("hand_r")),
        "positions_component_cm": points,
    }


def compare_motion(before, after):
    first, last = (row["positions_component_cm"] for row in (before, after))
    contact_errors = {bone: max(math.dist(first[frame][bone], last[frame][bone]) for frame in first) for bone in FEET}
    body_lead = before["forward_halfway_raw_frames"]["pelvis"] - after["forward_halfway_raw_frames"]["pelvis"]
    fist_delay = after["forward_halfway_raw_frames"]["hand_r"] - after["forward_halfway_raw_frames"]["pelvis"]
    return {"foot_anchor_max_delta_cm": contact_errors, "pelvis_halfway_lead_raw_frames": body_lead,
            "fist_halfway_after_pelvis_raw_frames": fist_delay}


def improves(before, after, comparison):
    return (max(comparison["foot_anchor_max_delta_cm"].values()) <= WEIGHT["MAX_IK_ERROR_CM"]
            and comparison["pelvis_halfway_lead_raw_frames"] >= 2
            and comparison["fist_halfway_after_pelvis_raw_frames"] >= 2
            and after["pelvis_backward_travel_cm"] <= before["pelvis_backward_travel_cm"] * .75
            and after["peak_pelvis_step_cm"] <= before["peak_pelvis_step_cm"] + .12
            and after["peak_wrist_step_cm"] <= before["peak_wrist_step_cm"] + .30
            and after["peak_wrist_forward_step_cm"] <= before["peak_wrist_forward_step_cm"] + .25)


def main(*, apply=False, report_path=None):
    chamber = runpy.run_path(str(HERE / "ApplyKnuckleFinisherChamber.py"))
    installed = chamber["main"]()
    baseline = installed.get("arm_recovery_fingerprint")
    require(installed["status"] == "verified" and baseline, "Install the verified Flurry arm recovery first")
    sequence = BOXING["require_asset"](WEIGHT["SEQUENCE"], unreal.AnimSequence)
    assets = unreal.EditorAssetLibrary
    tag, version = WEIGHT["BODY_DRIVE_TAG"], WEIGHT["BODY_DRIVE_VERSION"]
    contacts = installed["authored_contacts_seconds"]
    prior_game_tick = 1.855041
    preserved = (*contacts, 193 / RATE, START / RATE, END / RATE, prior_game_tick,
                 contacts[-1] + .100 * PLAY_RATE, 248 / RATE, 274 / RATE)
    require(END / RATE < prior_game_tick < contacts[-1], "Drive overlaps the evaluated launch socket")
    receipt = {"sequence": WEIGHT["SEQUENCE"], "montage": WEIGHT["MONTAGE"], "skill": WEIGHT["SKILL"],
               "binding_paths": installed["effect_bindings"], "authored_contacts_seconds": contacts,
               "raw_frame_rate": RATE, "play_rate": PLAY_RATE, "source_fingerprint": baseline,
               "edited_key_window": [START + 1, END - 1], "protected_pose_seconds": preserved}
    if installed.get("body_drive_fingerprint"):
        receipt.update(status="verified", key_fingerprint=installed["body_drive_fingerprint"])
    else:
        poses = BOXING["BoxingPoses"]()
        poses.options.set_editor_property("should_retarget", False)
        poses.options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
        tracks = {str(name) for name in WEIGHT["prop"](sequence, "data_model_interface").get_bone_track_names()}
        bones = tuple(bone for bone in (*WEIGHT["UPPER"], *WEIGHT["LEGS"]) if bone in tracks)
        require(all(bone in tracks for bone in ("pelvis", "spine_02", "root", *PUNCH_ARM, *WEIGHT["LEGS"])),
                "Missing Manny drive tracks")
        source = {frame: poses.local(unreal.AnimPoseExtensions.get_anim_pose_at_frame(sequence, frame, poses.options))
                  for frame in range(START, END + 1)}
        before = sample_motion(poses, source)
        trials = {}
        for strength in (1.0, .85, .72):
            try:
                planned = drive_poses(poses, sequence, source, strength)
            except RuntimeError as error:
                if "leg's reach" not in str(error):
                    raise
                trials[strength] = str(error)
                continue
            after = sample_motion(poses, {**source, **planned})
            comparison = compare_motion(before, after)
            if improves(before, after, comparison):
                break
            trials[strength] = {**comparison, **{key: value for key, value in after.items() if key != "positions_component_cm"}}
        else:
            base = {key: value for key, value in before.items() if key != "positions_component_cm"}
            raise RuntimeError(f"Flurry hip lead did not pass pose limits: baseline={base}, candidates={trials}")

        receipt.update(status="probed", strength=strength, motion_before=before, motion_after=after, comparison=comparison)
        if apply:
            keys = WEIGHT["sampled_keys"](sequence, poses, (*bones, "root"))
            require(WEIGHT["digest"](keys, bones) == baseline, "Flurry changed during the drive probe")
            previous = chamber["pose_signatures"](poses, sequence, preserved)
            terminal, deltas = WEIGHTED["save_tracks"](sequence, poses, bones, keys, source, planned)
            checked = chamber["pose_signatures"](poses, sequence, preserved)
            pairs = [(a, b) for first, second in zip(previous, checked, strict=True) for a, b in zip(first, second, strict=True)]
            position_delta = max(math.dist(a[0], b[0]) for a, b in pairs)
            rotation_delta = max(chamber["quaternion_delta"](a[1], b[1]) for a, b in pairs)
            require(terminal != baseline and position_delta <= .01 and rotation_delta <= 2e-6,
                    "Protected Flurry pose changed or drive keys did not write")
            assets.set_metadata_tag(sequence, tag, f"{version}:{baseline}:{terminal}")
            if not assets.save_loaded_asset(sequence, only_if_is_dirty=False):
                assets.remove_metadata_tag(sequence, tag)
                raise RuntimeError("Could not save the Flurry body drive")
            receipt.update(status="saved", key_fingerprint=terminal, max_readback_deltas=deltas,
                           protected_pose_delta_cm=position_delta, protected_pose_quaternion_delta=rotation_delta)
    if report_path:
        Path(report_path).write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_FINISHER_BODY_DRIVE_READY status={receipt['status']} report={report_path}")
    return receipt


if __name__ == "__main__":
    main()

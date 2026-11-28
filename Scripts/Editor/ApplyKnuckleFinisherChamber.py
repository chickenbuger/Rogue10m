"""Layer a short right-hand chamber onto the supported Knuckle Flurry."""

import json
import math
import os
from pathlib import Path
import runpy

import unreal


HERE = Path(__file__).resolve().parent
WEIGHT = runpy.run_path(str(HERE / "ApplyKnuckleFinisherWeightTransfer.py"))
BOXING = WEIGHT["BOXING"]
require = WEIGHT["require"]
elements = WEIGHT["elements"]
prop = BOXING["prop"]
RATE = WEIGHT["RATE"]
FRAMES = WEIGHT["FRAMES"]
BONE = "upperarm_r"
TAG = WEIGHT["CHAMBER_TAG"]
VERSION = WEIGHT["CHAMBER_VERSION"]
START, PEAK, END = 171, 193, 214
EFFECT_FIELDS = ("cast_effect", "impact_effect", "contact_launch_effect", "final_contact_launch_effect")
POSE_MARKERS = ("hand_l", "hand_r", "ball_l", "ball_r")


def chamber_weight(frame):
    start = (frame - START) / (PEAK - START)
    end = (END - frame) / (END - PEAK)
    p = max(0.0, min(1.0, start, end))
    return p**3 * (10.0 + p * (-15.0 + 6.0 * p))


def steer(poses, sample, weight):
    math_api = unreal.MathLibrary
    shoulder = poses.component(sample, BONE)
    wrist = poses.component(sample, "hand_r").translation
    reach = wrist - shoulder.translation
    # The boxing sequence faces +Y. Move the striking hand in, back and down.
    aim = reach + unreal.Vector(2.25, -6.75, -8.25) * weight
    correction = math_api.quat_find_between_vectors(reach, aim)
    shoulder.rotation = correction * shoulder.rotation
    angle = math.degrees(2.0 * math.atan2(math.hypot(*elements(correction)), abs(correction.w)))
    local = math_api.make_relative_transform(shoulder, poses.component(sample, poses.parents[BONE]))
    return local, angle


def planned_rotations(poses, sequence, keys):
    rotations = list(keys[BONE][1])
    offsets = []
    samples = {}
    max_angle = 0.0
    for frame in range(START, END + 1):
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_frame(sequence, frame, poses.options)
        sample = poses.local(pose)
        before = poses.component(sample, "hand_r").translation
        weight = chamber_weight(frame)
        if weight:
            sample[BONE], angle = steer(poses, sample, weight)
            max_angle = max(max_angle, angle)
            rotations[frame] = elements(sample[BONE].rotation, "xyzw")
        after = poses.component(sample, "hand_r").translation
        offsets.append(elements(after - before))
        if frame in (START, 183, PEAK, 204, END):
            samples[str(frame)] = {"before": elements(before), "after": elements(after)}
    peak = offsets[PEAK - START]
    max_step = max(math.dist(prior, later) for prior, later in zip(offsets, offsets[1:]))
    require(-16.0 <= peak[1] <= -4.0 and -16.0 <= peak[2] <= -5.0 and
            math.hypot(*peak) <= 17.0 and max_step <= 1.7 and max_angle <= 28.0,
            f"Unexpected chamber displacement or speed: {peak}, {max_step:.3f} cm per frame, {max_angle:.2f} degrees")
    return rotations, {"peak_offset_component_cm": peak, "max_offset_step_cm_per_raw_frame": max_step,
                       "max_shoulder_correction_degrees": max_angle,
                       "wrist_samples_component_cm": samples}


def binding_paths(skill):
    result = {}
    for field in EFFECT_FIELDS:
        asset = prop(skill, field)
        result[field] = asset.get_path_name() if asset else None
    result.update({field: str(prop(skill, field)) for field in ("effect_attach_socket", "off_hand_effect_attach_socket")})
    require(result["contact_launch_effect"] and result["final_contact_launch_effect"] and
            "/NS_KnuckleEnergy_FlurryFinisherLaunch." in result["final_contact_launch_effect"],
            f"Expected the existing last-pulse effect binding: {result}")
    return result


def pose_signatures(poses, sequence, times):
    signatures = []
    for time in times:
        sample = WEIGHT["evaluate"](poses, sequence, time)
        markers = [poses.component(sample, bone) for bone in POSE_MARKERS]
        signatures.append([(elements(marker.translation), elements(marker.rotation, "xyzw")) for marker in markers])
    return signatures


def quaternion_delta(before, after):
    flipped = tuple(-value for value in after)
    return min(math.dist(before, after), math.dist(before, flipped))


def verify_keys(before, after, expected_rotations):
    require(before["root"] == after["root"], "Flurry root track changed")
    max_deltas = [0.0, 0.0, 0.0]
    for bone, original in before.items():
        target = (original[0], expected_rotations, original[2]) if bone == BONE else original
        for channel, (expected, actual) in enumerate(zip(target, after[bone], strict=True)):
            measure = quaternion_delta if channel == 1 else math.dist
            peak = max(measure(a, b) for a, b in zip(expected, actual, strict=True))
            max_deltas[channel] = max(max_deltas[channel], peak)
    require(max_deltas[0] <= 1e-4 and max_deltas[1] <= 2e-6 and max_deltas[2] <= 1e-6,
            f"Unexpected changes beyond the planned shoulder rotations: {max_deltas}")
    return max_deltas


def main(*, apply=False, report_path=None):
    assets = unreal.EditorAssetLibrary
    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    require(project == HERE.parents[1].resolve(), f"Run the chamber author from the target checkout: {project}")
    level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    require(level and not level.is_in_play_in_editor(), "The chamber author requires an editor outside PIE")
    sequence = BOXING["require_asset"](WEIGHT["SEQUENCE"], unreal.AnimSequence)
    montage = BOXING["require_asset"](WEIGHT["MONTAGE"], unreal.AnimMontage)
    skill = BOXING["require_asset"](WEIGHT["SKILL"], unreal.Rogue10mAttackSkillData)
    model = prop(sequence, "data_model_interface")
    rate = model.get_frame_rate()
    require(model.get_number_of_frames() == FRAMES and model.get_number_of_keys() == FRAMES + 1
            and rate.numerator == RATE and rate.denominator == 1 and not prop(sequence, "enable_root_motion")
            and prop(sequence, "force_root_lock") and prop(skill, "attack_montage") == montage
            and assets.get_metadata_tag(sequence, BOXING["MOTION_REVISION_TAG"]) == BOXING["CHARGED_FLURRY_MOTION_REVISION"],
            "Expected the existing in-place charged Flurry")
    contacts = BOXING["boxing_contact_times"](skill)
    rate_scale = float(prop(skill, "animation_play_rate")) * float(prop(montage, "rate_scale"))
    require(len(contacts) == len(WEIGHT["CONTACTS"]) and
            all(abs(a - b) <= 1e-5 for a, b in zip(contacts, WEIGHT["CONTACTS"], strict=True))
            and abs(rate_scale - WEIGHT["PLAY_RATE"]) <= 1e-5, "Existing contacts or play rate changed")
    release = contacts[-1]
    require(START / RATE > 1.3053 and END / RATE < release - .050 * rate_scale,
            "Chamber overlaps the Jab donor window or final release")
    poses = BOXING["BoxingPoses"]()
    poses.options.set_editor_property("should_retarget", False)
    poses.options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
    BOXING["montage_metrics"](montage, sequence, poses, contacts, ("left", "right") * 3, FRAMES / RATE)
    tracks = {str(name) for name in model.get_bone_track_names()}
    bones = tuple(bone for bone in (*WEIGHT["UPPER"], *WEIGHT["LEGS"]) if bone in tracks)
    require(BONE in bones and "root" in tracks, "Expected the Manny shoulder and root tracks")
    markers = (*contacts, 1.3053, release - .050 * rate_scale, release + .100 * rate_scale)
    keys = WEIGHT["sampled_keys"](sequence, poses, (*bones, "root"))
    fingerprint = WEIGHT["digest"](keys, bones)
    weight_version = WEIGHT["VERSION"]
    weight_receipt = assets.get_metadata_tag(sequence, WEIGHT["TAG"])
    prior = assets.get_metadata_tag(sequence, TAG)
    weighted_release = assets.get_metadata_tag(sequence, WEIGHT["WEIGHTED_RELEASE_TAG"])
    recovery_footwork = assets.get_metadata_tag(sequence, WEIGHT["RECOVERY_FOOTWORK_TAG"])
    arm_recovery = assets.get_metadata_tag(sequence, WEIGHT["ARM_RECOVERY_TAG"])
    body_drive = assets.get_metadata_tag(sequence, WEIGHT["BODY_DRIVE_TAG"])
    spotting = assets.get_metadata_tag(sequence, WEIGHT["SPOTTING_TAG"])
    require(not weighted_release or prior, "Weighted release is missing its source chamber receipt")
    require(not recovery_footwork or weighted_release, "Recovery footwork is missing its weighted release receipt")
    require(not arm_recovery or recovery_footwork, "Arm recovery is missing its recovery footwork receipt")
    require(not body_drive or arm_recovery, "Body drive is missing its arm recovery source")
    require(not spotting or body_drive, "Spotting is missing its body drive source")
    effect_bindings = binding_paths(skill)
    receipt = {"sequence": WEIGHT["SEQUENCE"], "montage": WEIGHT["MONTAGE"], "skill": WEIGHT["SKILL"],
               "edited_bone": BONE, "runtime_seconds_before_final_contact": [
                   (release - END / RATE) / rate_scale, (release - START / RATE) / rate_scale],
               "raw_start_peak_end_frames": [START, PEAK, END], "authored_contacts_seconds": contacts,
               "guarded_marker_seconds": markers, "effect_bindings": effect_bindings}
    if prior:
        version, baseline, saved = prior.split(":")
        require(version == VERSION and weight_receipt == f"{weight_version}:{baseline}",
                "Saved chamber fingerprint or its source foot support receipt changed")
        if weighted_release:
            stages = WEIGHT["installed_recovery_fingerprints"](
                weighted_release, recovery_footwork, arm_recovery, fingerprint, body_drive, spotting)
            weighted_fingerprint = stages["weighted_release_fingerprint"]
            require(WEIGHT["is_pose_fingerprint"](baseline) and baseline != saved
                    and WEIGHT["weighted_release_matches"](weighted_release, saved, weighted_fingerprint),
                    "Weighted release does not match the saved chamber and current Flurry pose")
            receipt.update(stages)
        else:
            require(saved == fingerprint, "Saved chamber fingerprint changed")
        receipt.update(status="verified", baseline_fingerprint=baseline, key_fingerprint=saved)
    else:
        require(weight_receipt == f"{weight_version}:{fingerprint}", "Expected the verified foot support revision")
        rotations, telemetry = planned_rotations(poses, sequence, keys)
        receipt.update(status="probed", baseline_fingerprint=fingerprint, telemetry=telemetry)
        if apply:
            before = pose_signatures(poses, sequence, markers)
            positions, _, scales = keys[BONE]
            controller = prop(sequence, "controller")
            controller.open_bracket("Bake the Flurry right-hand chamber", False)
            try:
                require(controller.set_bone_track_keys(BONE, [unreal.Vector(*p) for p in positions],
                                                       [unreal.Quat(*q) for q in rotations],
                                                       [unreal.Vector(*s) for s in scales], False),
                        f"Could not write {BONE}")
            finally:
                controller.close_bracket(False)
            readback = WEIGHT["sampled_keys"](sequence, poses, (*bones, "root"))
            max_deltas = verify_keys(keys, readback, rotations)
            after = pose_signatures(poses, sequence, markers)
            wrist_and_toe_deltas = [
                max(math.dist(a[0], b[0]) for a, b in zip(first, second, strict=True))
                for first, second in zip(before, after, strict=True)]
            world_quaternion_deltas = [
                max(quaternion_delta(a[1], b[1]) for a, b in zip(first, second, strict=True))
                for first, second in zip(before, after, strict=True)]
            require(max(wrist_and_toe_deltas) <= 0.01 and max(world_quaternion_deltas) <= 2e-6
                    and effect_bindings == binding_paths(skill), "An exact scripted contact or cue anchor changed")
            terminal = WEIGHT["digest"](readback, bones)
            assets.set_metadata_tag(sequence, TAG, f"{VERSION}:{fingerprint}:{terminal}")
            if not assets.save_loaded_asset(sequence, only_if_is_dirty=False):
                assets.remove_metadata_tag(sequence, TAG)
                raise RuntimeError(f"Could not save {WEIGHT['SEQUENCE']}")
            receipt.update(status="saved", key_fingerprint=terminal, max_local_key_deltas=max_deltas,
                           exact_marker_position_deltas_cm=wrist_and_toe_deltas,
                           exact_marker_quaternion_deltas=world_quaternion_deltas)
    report_path = report_path or os.environ.get("ROGUE_KNUCKLE_FINISHER_CHAMBER_REPORT")
    if report_path:
        out = Path(report_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_FINISHER_CHAMBER_READY status={receipt['status']} report={report_path}")
    return receipt


if __name__ == "__main__":
    main()

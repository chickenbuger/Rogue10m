"""Dry-probe or bake the terminal weight transfer of the installed charged Flurry."""

import hashlib
import json
import math
import os
from pathlib import Path
import runpy
import struct

import unreal


HERE = Path(__file__).resolve().parent
BOXING = runpy.run_path(str(HERE / "PrepareKnuckleBoxingMotion.py"))
prop = BOXING["prop"]
ease = BOXING["smoothstep"]
FOLDER = BOXING["OUTPUT"]
SEQUENCE = f"{FOLDER}/A_KnuckleBoxing_Flurry"
MONTAGE = f"{FOLDER}/AM_KnuckleBoxing_Flurry"
SKILL = "/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03"
TAG = "Rogue10m.KnuckleFinisherWeightTransfer"
VERSION = "1"
CHAMBER_TAG = "Rogue10m.KnuckleFinisherChamber"
CHAMBER_VERSION = "1"
WEIGHTED_RELEASE_TAG = "Rogue10m.KnuckleFinisherWeightedRelease"
WEIGHTED_RELEASE_VERSION = "1"
RECOVERY_FOOTWORK_TAG = "Rogue10m.KnuckleFinisherRecoveryFootwork"
RECOVERY_FOOTWORK_VERSION = "1"
ARM_RECOVERY_TAG = "Rogue10m.KnuckleFinisherArmRecovery"
ARM_RECOVERY_VERSION = "1"
BODY_DRIVE_TAG = "Rogue10m.KnuckleFinisherBodyDrive"
BODY_DRIVE_VERSION = "1"
SPOTTING_TAG = "Rogue10m.KnuckleFinisherSpotting"
SPOTTING_VERSION = "1"
RATE = 120
FRAMES = 316
WINDOW = range(160, 270)
CONTACTS = (0.1800, 0.3226, 0.4652, 0.6078, 0.7504, 1.8602)
PLAY_RATE = 1.24
PLANT_START = -0.115
PLANT_END = 0.152
MAX_IK_ERROR_CM = 0.10
UPPER = ("pelvis", "spine_01", "spine_02", "spine_03", "spine_04", "spine_05", "neck_01", "neck_02", "head",
         *(f"{bone}_{side}" for side in ("l", "r") for bone in ("clavicle", "upperarm", "lowerarm", "hand")),
         "ik_hand_root", "ik_hand_gun", "ik_hand_l", "ik_hand_r")
LEGS = tuple(f"{bone}_{side}" for side in ("l", "r") for bone in ("thigh", "calf", "foot", "ball", "ik_foot"))


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def elements(value, axes="xyz"):
    return tuple(float(getattr(value, axis)) for axis in axes)


def sampled_keys(sequence, poses, bones):
    # UE 5.8 exposes integer-frame RAW evaluation, but not FRawAnimSequenceTrack's
    # native arrays or the range variant of the controller setter to Python.
    keys = {bone: ([], [], []) for bone in bones}
    for frame in range(FRAMES + 1):
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_frame(sequence, frame, poses.options)
        for bone, (positions, rotations, scales) in keys.items():
            transform = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL)
            positions.append(elements(transform.translation))
            rotations.append(elements(transform.rotation, "xyzw"))
            scales.append(elements(transform.scale3d))
    return keys


def digest(keys, bones):
    result = hashlib.sha256()
    for bone in bones:
        result.update(bone.encode("ascii") + b"\0")
        for channel in keys[bone]:
            for key in channel:
                result.update(struct.pack(f"<{len(key)}f", *key))
    return result.hexdigest()


def is_pose_fingerprint(value):
    return len(value) == 64 and all(character in "0123456789abcdef" for character in value)


def weighted_release_matches(receipt, chamber_fingerprint, current_fingerprint):
    return (is_pose_fingerprint(chamber_fingerprint) and is_pose_fingerprint(current_fingerprint)
            and chamber_fingerprint != current_fingerprint
            and receipt == f"{WEIGHTED_RELEASE_VERSION}:{chamber_fingerprint}:{current_fingerprint}")


def installed_weighted_release_fingerprint(weighted_release, recovery_footwork, current_fingerprint):
    if not recovery_footwork:
        return current_fingerprint
    weighted_fingerprint = weighted_release.rpartition(":")[2]
    require(is_pose_fingerprint(weighted_fingerprint) and is_pose_fingerprint(current_fingerprint)
            and weighted_fingerprint != current_fingerprint
            and recovery_footwork == f"{RECOVERY_FOOTWORK_VERSION}:{weighted_fingerprint}:{current_fingerprint}",
            "Recovery footwork does not match the weighted release and current Flurry pose")
    return weighted_fingerprint


def installed_recovery_fingerprints(weighted_release, recovery_footwork, arm_recovery, current, body_drive="", spotting=""):
    stages = {}
    if spotting:
        _, body, _ = spotting.split(":", 2)
        require(body_drive and is_pose_fingerprint(body) and is_pose_fingerprint(current)
                and body != current and spotting == f"{SPOTTING_VERSION}:{body}:{current}",
                "Spotting does not match its body drive source and current Flurry keys")
        stages["spotting_fingerprint"] = current
        current = body
    arm = current
    if body_drive:
        _, arm, _ = body_drive.split(":", 2)
        require(arm_recovery and is_pose_fingerprint(arm) and is_pose_fingerprint(current)
                and arm != current and body_drive == f"{BODY_DRIVE_VERSION}:{arm}:{current}",
                "Body drive does not match its arm recovery source and current Flurry keys")
    footwork = arm
    if arm_recovery:
        _, footwork, _ = arm_recovery.split(":", 2)
        require(recovery_footwork and is_pose_fingerprint(footwork) and is_pose_fingerprint(arm)
                and footwork != arm and arm_recovery == f"{ARM_RECOVERY_VERSION}:{footwork}:{arm}",
                "Arm recovery does not match its footwork source and current Flurry keys")
    stages["weighted_release_fingerprint"] = installed_weighted_release_fingerprint(
        weighted_release, recovery_footwork, footwork)
    if recovery_footwork:
        stages["recovery_footwork_fingerprint"] = footwork
    if arm_recovery:
        stages["arm_recovery_fingerprint"] = arm
    if body_drive:
        stages["body_drive_fingerprint"] = current
    return stages


def evaluate(poses, sequence, time):
    return poses.local(poses.evaluate(sequence, time))


def interpolated_position(first, second, alpha):
    return first + (second - first) * alpha


def planted_ankle(poses, sample, original, side, toe_position, rotation, toe_rotation):
    math_api = unreal.MathLibrary
    thigh, calf, foot, ball, ik = (f"{bone}_{side}" for bone in ("thigh", "calf", "foot", "ball", "ik_foot"))
    old_leg = tuple(poses.component(original, bone) for bone in (thigh, calf, foot))
    old_ankle = old_leg[-1]
    target = unreal.Transform()
    target.translation, target.rotation, target.scale3d = old_ankle.translation, rotation, old_ankle.scale3d
    offset = math_api.compose_transforms(sample[ball], target).translation
    target.translation = target.translation + toe_position - offset
    poses.keep_ankle(sample, side, *old_leg, target=target)
    solved_ankle = poses.component(sample, foot)
    target_toe = unreal.Transform()
    target_toe.translation, target_toe.rotation = toe_position, toe_rotation
    target_toe.scale3d = poses.component(original, ball).scale3d
    local_toe = math_api.make_relative_transform(target_toe, solved_ankle)
    local_toe.translation = original[ball].translation
    sample[ball] = local_toe
    error = math.dist(elements(poses.component(sample, ball).translation), elements(toe_position))
    require(error <= MAX_IK_ERROR_CM, f"{side} toe anchor error is {error:.3f} cm")
    sample[ik] = math_api.make_relative_transform(solved_ankle, poses.component(sample, poses.parents[ik]))


def torso_press(poses, sequence, sample, end, relative):
    if relative < -0.027:
        load = ease((relative + 0.345) / 0.15) * (1.0 - ease((relative + 0.135) / 0.108))
        if load <= 0.0:
            return False
        math_api = unreal.MathLibrary
        pelvis = poses.component(sample, "pelvis")
        pelvis.translation += unreal.Vector(0.8 * load, 4.1 * load, -3.3 * load)
        sample["pelvis"] = math_api.make_relative_transform(pelvis, sample["root"])
        spine = poses.component(sample, "spine_02")
        pitch, scalar = BOXING["half_angle"](-3.1 * load)
        spine.rotation = unreal.Quat(pitch, 0.0, 0.0, scalar) * spine.rotation
        sample["spine_02"] = math_api.make_relative_transform(spine, poses.component(sample, poses.parents["spine_02"]))
        return True
    # Preserve the original contact-adjacent keys and delay the original upper-body recovery.
    delay = 0.070 * ease((relative - 0.022) / 0.123) * (1.0 - ease((relative - 0.165) / 0.220))
    if delay <= 0.0:
        return False
    donor = evaluate(poses, sequence, end + relative - delay)
    for bone in UPPER:
        if bone in sample:
            sample[bone] = donor[bone]
    return True


def plan(poses, sequence, contact):
    baseline = {frame: evaluate(poses, sequence, frame / RATE) for frame in WINDOW}
    exact = evaluate(poses, sequence, contact)
    ready = evaluate(poses, sequence, 0.0)
    ready_toe = poses.component(ready, "ball_l").translation
    floor = min(ready_toe.z, poses.component(ready, "ball_r").translation.z)
    planted_rotation = poses.component(ready, "ball_l").rotation
    planted_foot_rotation = poses.component(ready, "foot_l").rotation
    contact_toe = poses.component(exact, "ball_l").translation
    prepared = {}
    for frame, base in baseline.items():
        relative = frame / RATE - contact
        sample = base.copy()
        has_press = torso_press(poses, sequence, sample, contact, relative)
        plant = ease((relative + 0.380) / (PLANT_START + 0.380)) * (1.0 - ease((relative - PLANT_END) / 0.19))
        prepared[frame] = (sample, has_press, plant)

    # Pick the furthest reachable plant near the contact stance at the original guard floor.
    last_failure = None
    for reach in (0.94, 0.82, 0.70, 0.58, 0.46, 0.34):
        toe = interpolated_position(ready_toe, contact_toe, reach)
        toe.z = floor + 0.45
        candidate = {}
        try:
            for frame, (prepared_sample, has_press, plant) in prepared.items():
                source, sample = baseline[frame], prepared_sample.copy()
                relative = frame / RATE - contact
                floor_hold = 1.0 - ease((relative - 0.266) / 0.070) if relative >= 0.0 else 0.0
                base_toe = poses.component(source, "ball_l")
                if plant > 0.0:
                    left_toe = interpolated_position(base_toe.translation, toe, plant)
                    left_toe.z += floor_hold * max(0.0, floor + 0.14 - left_toe.z)
                    left_foot = poses.component(source, "foot_l").rotation
                    slerp = unreal.MathLibrary.quat_slerp
                    # The ball stays anchored. Let the original ankle pivot partly around that point.
                    stance_yaw = 0.68 * plant
                    planted_ankle(poses, sample, source, "l", left_toe, slerp(left_foot, planted_foot_rotation, stance_yaw),
                                  slerp(base_toe.rotation, planted_rotation, stance_yaw))
                if has_press:
                    rear = poses.component(source, "ball_r")
                    rear_toe = rear.translation
                    rear_toe.z += floor_hold * max(0.0, floor + 0.14 - rear_toe.z)
                    planted_ankle(poses, sample, source, "r", rear_toe,
                                  poses.component(source, "foot_r").rotation, rear.rotation)
                candidate[frame] = sample
            return baseline, candidate, toe, reach, floor
        except RuntimeError as error:
            if "leg's reach" not in str(error):
                raise
            last_failure = f"frame {frame}: {error}"
    raise RuntimeError(f"Could not fit the left foot to the existing Manny leg: {last_failure}")


def wrist_contacts(poses, sequence, contacts):
    samples = (evaluate(poses, sequence, time) for time in contacts)
    return [{side: elements(poses.component(sample, f"hand_{side}").translation) for side in ("l", "r")}
            for sample in samples]


def summarize(poses, baseline, planned, contact):
    start = math.ceil((contact + PLANT_START) * RATE)
    end = math.floor((contact + PLANT_END) * RATE)
    rows = {}
    for name, data in (("before", baseline), ("after", planned)):
        locked = [elements(poses.component(data[frame], "ball_l").translation) for frame in range(start, end + 1)]
        rows[name] = {
            "max_lead_toe_drift_cm": max(math.dist(locked[0], point) for point in locked),
            "lead_toe_z_cm": [min(point[2] for point in locked), max(point[2] for point in locked)],
            "stages": {},
        }
        for delta in (-0.15, -0.083, 0.0, 0.05, 0.10, 0.20):
            frame = round((contact + delta * PLAY_RATE) * RATE)
            rows[name]["stages"][f"{delta:+.3f}"] = {
                "frame": frame,
                **{bone: elements(poses.component(data[frame], bone).translation)
                   for bone in ("pelvis", "hand_r", "ball_l", "ball_r")},
            }
    return rows


def write_window(sequence, poses, bones, originals, baseline, planned):
    controller = prop(sequence, "controller")
    controller.open_bracket("Bake supported Flurry finisher weight transfer", False)
    try:
        for bone in bones:
            chains = [list(channel) for channel in originals[bone]]
            for frame, sample in planned.items():
                pose, before = sample[bone], baseline[frame][bone]
                if pose is before:
                    continue
                chains[0][frame] = elements(pose.translation)
                chains[1][frame] = elements(pose.rotation, "xyzw")
                chains[2][frame] = elements(pose.scale3d)
            require(controller.set_bone_track_keys(bone, [unreal.Vector(*k) for k in chains[0]],
                                                   [unreal.Quat(*k) for k in chains[1]],
                                                   [unreal.Vector(*k) for k in chains[2]], False),
                    f"Could not write selected keys on {bone}")
    finally:
        controller.close_bracket(False)
    applied = sampled_keys(sequence, poses, (*bones, "root"))
    require(originals["root"] == applied["root"], "Flurry animation root changed")
    max_deltas = [0.0, 0.0, 0.0]
    guarded = (*range(0, WINDOW.start), *range(WINDOW.stop, FRAMES + 1))
    for bone in bones:
        for channel, (before, after) in enumerate(zip(originals[bone], applied[bone], strict=True)):
            for frame in guarded:
                delta = math.dist(before[frame], after[frame])
                if channel == 1:
                    delta = min(delta, math.dist(before[frame], tuple(-value for value in after[frame])))
                max_deltas[channel] = max(max_deltas[channel], delta)
    require(max_deltas[0] <= 1e-4 and max_deltas[1] <= 2e-6 and max_deltas[2] <= 1e-6,
            f"Poses outside the terminal window changed: {max_deltas}")
    return applied, max_deltas


def main(*, apply=False, report_path=None):
    assets = unreal.EditorAssetLibrary
    actual = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())).resolve()
    require(actual == HERE.parents[1].resolve(), f"Wrong project for Flurry finisher authoring: {actual}")
    level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    require(level and not level.is_in_play_in_editor(), "Run ownership and animation checks outside Play In Editor")
    sequence = BOXING["require_asset"](SEQUENCE, unreal.AnimSequence)
    montage = BOXING["require_asset"](MONTAGE, unreal.AnimMontage)
    skill = BOXING["require_asset"](SKILL, unreal.Rogue10mAttackSkillData)
    model = prop(sequence, "data_model_interface")
    rate = model.get_frame_rate()
    require(model.get_number_of_frames() == FRAMES and model.get_number_of_keys() == FRAMES + 1
            and rate.numerator == RATE and rate.denominator == 1 and not prop(sequence, "enable_root_motion")
            and prop(sequence, "force_root_lock") and prop(skill, "attack_montage") == montage
            and assets.get_metadata_tag(sequence, BOXING["MOTION_REVISION_TAG"]) == BOXING["CHARGED_FLURRY_MOTION_REVISION"],
            "Expected the installed 316-frame in-place charged Flurry")
    contacts = BOXING["boxing_contact_times"](skill)
    require(len(contacts) == 6 and all(abs(a - b) <= 1e-5 for a, b in zip(contacts, CONTACTS, strict=True))
            and abs(float(prop(skill, "animation_play_rate")) * float(prop(montage, "rate_scale")) - PLAY_RATE) <= 1e-5,
            "Installed Flurry hit timings have changed")
    poses = BOXING["BoxingPoses"]()
    poses.options.set_editor_property("should_retarget", False)
    poses.options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
    BOXING["montage_metrics"](montage, sequence, poses, contacts, ("left", "right") * 3, FRAMES / RATE)
    tracks = {str(name) for name in model.get_bone_track_names()}
    bones = tuple(bone for bone in (*UPPER, *LEGS) if bone in tracks)
    require(all(bone in tracks for bone in (*LEGS, "pelvis", "hand_r", "spine_02", "root")), "Required Manny bone track missing")
    tag = assets.get_metadata_tag(sequence, TAG)
    weighted_release = assets.get_metadata_tag(sequence, WEIGHTED_RELEASE_TAG)
    recovery_footwork = assets.get_metadata_tag(sequence, RECOVERY_FOOTWORK_TAG)
    arm_recovery = assets.get_metadata_tag(sequence, ARM_RECOVERY_TAG)
    body_drive = assets.get_metadata_tag(sequence, BODY_DRIVE_TAG)
    spotting = assets.get_metadata_tag(sequence, SPOTTING_TAG)
    require(not spotting or body_drive, "Spotting is missing the body drive source")
    require(not weighted_release or tag, "Weighted release is missing its source foot support receipt")
    require(not recovery_footwork or weighted_release, "Recovery footwork is missing its weighted release receipt")
    require(not arm_recovery or recovery_footwork, "Arm recovery is missing its recovery footwork receipt")
    require(not body_drive or arm_recovery, "Body drive is missing its arm recovery source")
    receipt = {"sequence": SEQUENCE, "montage": MONTAGE, "skill": SKILL, "frame_rate": RATE, "frames": FRAMES,
               "authored_contacts": contacts, "edited_key_window": [WINDOW.start, WINDOW.stop - 1],
               "lead_plant_runtime_seconds_relative_to_contact": [PLANT_START / PLAY_RATE, PLANT_END / PLAY_RATE],
               "selected_bones": list(bones)}
    if tag:
        fingerprint = digest(sampled_keys(sequence, poses, bones), bones)
        base_version, _, base_fingerprint = tag.partition(":")
        chamber = assets.get_metadata_tag(sequence, CHAMBER_TAG)
        if weighted_release:
            chamber_fingerprint = chamber.rpartition(":")[2]
            stages = installed_recovery_fingerprints(weighted_release, recovery_footwork, arm_recovery,
                                                     fingerprint, body_drive, spotting)
            weighted_fingerprint = stages["weighted_release_fingerprint"]
            require(base_version == VERSION and is_pose_fingerprint(base_fingerprint)
                    and base_fingerprint != chamber_fingerprint
                    and chamber == f"{CHAMBER_VERSION}:{base_fingerprint}:{chamber_fingerprint}"
                    and weighted_release_matches(weighted_release, chamber_fingerprint, weighted_fingerprint),
                    "Weighted release or one of its source Flurry pose receipts changed")
            receipt.update(stages)
        else:
            chamber_matches = (base_version == VERSION and len(base_fingerprint) == 64
                               and chamber == f"{CHAMBER_VERSION}:{base_fingerprint}:{fingerprint}")
            require(tag == f"{VERSION}:{fingerprint}" or chamber_matches,
                    "Previously authored Flurry keys do not match their receipt")
        receipt["status"] = "verified"
    else:
        before, candidate, toe, reach, floor = plan(poses, sequence, contacts[-1])
        receipt.update(status="probed", lead_plant_cm=elements(toe), plant_reach_fraction=reach, ready_floor_toe_z_cm=floor,
                       telemetry=summarize(poses, before, candidate, contacts[-1]))
        require(receipt["telemetry"]["after"]["max_lead_toe_drift_cm"] <= MAX_IK_ERROR_CM,
                "Candidate does not hold the lead toe through the terminal window")
        if apply:
            contacts_before = wrist_contacts(poses, sequence, contacts)
            originals = sampled_keys(sequence, poses, (*bones, "root"))
            applied_keys, preserved_deltas = write_window(sequence, poses, bones, originals, before, candidate)
            contacts_after = wrist_contacts(poses, sequence, contacts)
            delta = [max(math.dist(a[side], b[side]) for side in ("l", "r"))
                     for a, b in zip(contacts_before, contacts_after, strict=True)]
            require(max(delta) <= 0.05, f"Flurry contact wrist positions drifted: {delta}")
            applied = {frame: evaluate(poses, sequence, frame / RATE) for frame in WINDOW}
            telemetry = summarize(poses, before, applied, contacts[-1])
            require(telemetry["after"]["max_lead_toe_drift_cm"] <= MAX_IK_ERROR_CM,
                    "Read-back Flurry keys did not hold the lead toe")
            asset_fingerprint = f"{VERSION}:{digest(applied_keys, bones)}"
            assets.set_metadata_tag(sequence, TAG, asset_fingerprint)
            if not assets.save_loaded_asset(sequence, only_if_is_dirty=False):
                assets.remove_metadata_tag(sequence, TAG)
                raise RuntimeError(f"Could not save {SEQUENCE}")
            receipt.update(status="saved", telemetry=telemetry, wrist_contact_deviation_cm=delta,
                           outside_window_local_deltas=preserved_deltas, key_fingerprint=asset_fingerprint)
    report_path = report_path or os.environ.get("ROGUE_KNUCKLE_FINISHER_WEIGHT_REPORT")
    if report_path:
        out = Path(report_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_FINISHER_WEIGHT_TRANSFER_READY status={receipt['status']} report={report_path}")
    return receipt


if __name__ == "__main__":
    main()

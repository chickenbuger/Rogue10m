"""Keep the boxer's gaze closer to the target through the last Flurry punch."""

import json
import math
from pathlib import Path
import runpy

import unreal


HERE = Path(__file__).resolve().parent
CHAMBER = runpy.run_path(str(HERE / "ApplyKnuckleFinisherChamber.py"))
WEIGHT = CHAMBER["WEIGHT"]
BOXING = WEIGHT["BOXING"]
require = WEIGHT["require"]
elements = WEIGHT["elements"]
prop = BOXING["prop"]
HEAD = "head"
START, REACH, RELEASE, END = 203, 221, 245, 256
TARGET_BONE = "neck_02"
INSPECT_FRAMES = (START, 211, REACH, 224, 234, 239, RELEASE, END)


def axis_rotation(axis, degrees):
    sine, cosine = BOXING["half_angle"](degrees)
    return unreal.Quat(*(component * sine for component in axis), cosine)


def face_angles(transform):
    # Manny's face points along the head's local +Y. The boxing clip advances along component +Y.
    face = unreal.MathLibrary.transform_direction(transform, unreal.Vector(0, 1, 0))
    horizontal_length = math.hypot(face.x, face.y)
    require(horizontal_length > .20, "Unexpected near-vertical head direction")
    yaw = math.degrees(math.atan2(face.x, face.y))
    pitch = math.degrees(math.atan2(face.z, horizontal_length))
    return face, yaw, pitch


def correction(frame, yaw, pitch, side):
    smooth = WEIGHT["ease"]
    weight = smooth((frame - START) / (REACH - START)) * (1 - smooth((frame - RELEASE) / (END - RELEASE)))
    yaw_turn = 22.0 * side * weight * smooth((side * yaw - 18.0) / 40.0)
    # Lift only strongly dipped poses so the boxer keeps the tucked chin on contact.
    lift = min(8.0, max(0.0, -pitch - 15.0)) * weight * smooth((-pitch - 15.0) / 18.0)
    return yaw_turn, lift


def spot_head(poses, sample, yaw_turn, lift):
    head = poses.component(sample, HEAD)
    head.rotation = axis_rotation((0, 0, 1), yaw_turn) * head.rotation

    direction, _, _ = face_angles(head)
    width = math.hypot(direction.x, direction.y)
    head.rotation = axis_rotation((direction.y / width, -direction.x / width, 0), lift) * head.rotation
    _, spotted_yaw, spotted_pitch = face_angles(head)
    parent = poses.component(sample, TARGET_BONE)
    local = unreal.MathLibrary.make_relative_transform(head, parent)
    return elements(local.rotation, "xyzw"), spotted_yaw, spotted_pitch


def quat_step(first, second):
    dimensionless = CHAMBER["quaternion_delta"](first, second)
    return math.degrees(4 * math.asin(min(1.0, .5 * dimensionless)))


def plan(poses, sequence, before):
    expected = list(before)
    samples, originals = {}, {}
    for frame in range(START, END + 1):
        pose = unreal.AnimPoseExtensions.get_anim_pose_at_frame(sequence, frame, poses.options)
        samples[frame] = poses.local(pose)
        _, yaw, pitch = face_angles(poses.component(samples[frame], HEAD))
        originals[frame] = yaw, pitch
    side = math.copysign(1.0, originals[224][0])
    targets = {frame: correction(frame, *sample, side) for frame, sample in originals.items()}
    angles = {}
    for frame, sample in samples.items():
        # Average the correction, leaving the original weight shift and recoil in every raw pose.
        # Six frames at 120 Hz covers the short turn without delaying the strike.
        window = range(-6, 7)
        fade = WEIGHT["ease"](min(frame - START, END - frame) / 4)
        yaw_turn, lift = (fade * sum((7 - abs(offset)) * targets.get(frame + offset, (0.0, 0.0))[axis]
                                    for offset in window) / 49.0 for axis in range(2))
        rotation, spotted_yaw, spotted_pitch = spot_head(poses, sample, yaw_turn, lift)
        if START < frame < END:
            expected[frame] = rotation
        values = (*originals[frame], spotted_yaw, spotted_pitch, yaw_turn, lift)
        angles[frame] = dict(zip(("source_yaw", "source_pitch", "spotted_yaw", "spotted_pitch", "yaw_turn", "lift"), values))

    def max_step(keys):
        return max((quat_step(keys[frame - 1], keys[frame]), frame) for frame in range(START + 1, END + 1))

    (source_step, source_step_frame), (spotted_step, spotted_step_frame) = max_step(before), max_step(expected)
    improvements = {frame: abs(angles[frame]["source_yaw"]) - abs(angles[frame]["spotted_yaw"])
                    for frame in (224, 234)}
    require(min(improvements.values()) >= 15.0 and spotted_step <= source_step + 2.0
            and all(angles[frame]["spotted_pitch"] <= -15.0 for frame in (224, 234)),
            f"Flurry spotting failed: {improvements}, source {source_step} at {source_step_frame}, "
            f"candidate {spotted_step} at {spotted_step_frame}, "
            f"neighbors {angles[spotted_step_frame - 1]} → {angles[spotted_step_frame]}")
    return expected, {"samples_deg": {frame: angles[frame] for frame in INSPECT_FRAMES},
                      "yaw_reduction_at_contact_and_follow_through_deg": improvements,
                      "source_and_spotted_max_key_step_deg": [source_step, spotted_step],
                      "source_and_spotted_max_step_frames": [source_step_frame, spotted_step_frame]}


def main(*, apply=False, report_path=None):
    installed = CHAMBER["main"]()
    source = installed.get("body_drive_fingerprint")
    require(installed["status"] == "verified" and source, "Install the verified Flurry body drive first")
    sequence = BOXING["require_asset"](WEIGHT["SEQUENCE"], unreal.AnimSequence)
    receipt = {"sequence": WEIGHT["SEQUENCE"], "montage": WEIGHT["MONTAGE"], "skill": WEIGHT["SKILL"],
               "effect_bindings": installed["effect_bindings"], "raw_rate_hz": WEIGHT["RATE"],
               "play_rate": WEIGHT["PLAY_RATE"], "authored_contacts_seconds": installed["authored_contacts_seconds"],
               "source_fingerprint": source, "edited_raw_frames": [START + 1, END - 1], "edited_bone": HEAD}
    if installed.get("spotting_fingerprint"):
        receipt.update(status="verified", key_fingerprint=installed["spotting_fingerprint"])
    else:
        poses = BOXING["BoxingPoses"]()
        poses.options.set_editor_property("should_retarget", False)
        poses.options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
        chain = [str(bone) for bone in unreal.AnimationLibrary.find_bone_path_to_root(sequence, HEAD)]
        require(chain[:2] == [HEAD, TARGET_BONE] and chain[-1] == "root", "Unexpected Manny head chain")
        poses.parents.update(zip(chain, chain[1:]))
        tracks = tuple(str(name) for name in prop(sequence, "data_model_interface").get_bone_track_names())
        require(HEAD in tracks and all(bone in poses.bones for bone in tracks), "Missing evaluated Manny track")
        source_keys = WEIGHT["sampled_keys"](sequence, poses, tracks)
        receipt_bones = tuple(bone for bone in (*WEIGHT["UPPER"], *WEIGHT["LEGS"]) if bone in tracks)
        require(WEIGHT["digest"](source_keys, receipt_bones) == source, "Body drive changed during the probe")
        positions, rotations, scales = source_keys[HEAD]
        expected, telemetry = plan(poses, sequence, rotations)
        receipt.update(status="probed", motion=telemetry, raw_track_count=len(tracks))
        if apply:
            controller = prop(sequence, "controller")
            controller.open_bracket("Spot the opponent through the final Flurry punch", False)
            try:
                require(controller.set_bone_track_keys(HEAD, [unreal.Vector(*v) for v in positions],
                                                       [unreal.Quat(*v) for v in expected],
                                                       [unreal.Vector(*v) for v in scales], False),
                        "Could not set the Flurry head track")
            finally:
                controller.close_bracket(False)
            loaded = WEIGHT["sampled_keys"](sequence, poses, tracks)
            loaded_positions, loaded_rotations, loaded_scales = loaded[HEAD]
            delta = max(CHAMBER["quaternion_delta"](a, b) for a, b in zip(loaded_rotations, expected, strict=True))
            require(all(loaded[bone] == source_keys[bone] for bone in tracks if bone != HEAD)
                    and loaded_positions == positions and loaded_scales == scales and delta <= 2e-6,
                    f"A raw channel beyond the planned head keys changed or failed readback: {delta}")
            fingerprint = WEIGHT["digest"](loaded, receipt_bones)
            require(fingerprint != source, "The spotting keys did not change")
            assets = unreal.EditorAssetLibrary
            tag, version = WEIGHT["SPOTTING_TAG"], WEIGHT["SPOTTING_VERSION"]
            assets.set_metadata_tag(sequence, tag, f"{version}:{source}:{fingerprint}")
            if not assets.save_loaded_asset(sequence, only_if_is_dirty=False):
                assets.remove_metadata_tag(sequence, tag)
                raise RuntimeError("Could not save the Flurry spotting revision")
            receipt.update(status="saved", key_fingerprint=fingerprint, head_rotation_readback_delta=delta)
    if report_path:
        Path(report_path).write_text(json.dumps(receipt, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_FINISHER_SPOTTING_READY status={receipt['status']}")
    return receipt


if __name__ == "__main__":
    main()

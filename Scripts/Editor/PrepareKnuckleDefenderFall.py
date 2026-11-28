"""Bake a grounded backward follow-through from the existing heavy front reaction."""

import json
import math

import unreal


OUTPUT = "/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleDefender_Fall"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
RATE = 120
FRAMES = 96
SOURCE_END = 0.28
FLOOR_PADDING = {
    "pelvis": 12.0, "spine_02": 11.0, "head": 13.0,
    "clavicle_l": 8.0, "clavicle_r": 8.0,
    "hand_l": 4.0, "hand_r": 4.0, "foot_l": 6.0, "foot_r": 6.0,
    "ball_l": 3.0, "ball_r": 3.0,
}


def ease(begin, end, time):
    progress = min(1.0, max(0.0, (time - begin) / (end - begin)))
    return progress * progress * (3.0 - 2.0 * progress)


def rotate_about_x(vector, sine, cosine):
    return unreal.Vector(vector.x, cosine * vector.y - sine * vector.z,
                         sine * vector.y + cosine * vector.z)


def baked_root(time, local_root, model_bones, pitch_degrees=88.0):
    pitch = math.radians(pitch_degrees) * ease(0.055, 0.585, time)
    sine, cosine = math.sin(pitch), math.cos(pitch)
    pelvis = model_bones["pelvis"]
    retreat = ease(0.10, 0.55, time)
    settle = ease(0.14, 0.62, time)
    rise = 7.5 * math.sin(math.pi * retreat) ** 2
    natural_height = pelvis.z + (19.5 - pelvis.z) * settle + rise

    # Ramp anatomical padding in across the opening flinch so standing toes stay planted.
    padding = ease(0.055, 0.24, time)
    floor_height = max(thickness * padding - rotate_about_x(model_bones[bone] - pelvis, sine, cosine).z
                       for bone, thickness in FLOOR_PADDING.items())
    target = unreal.Vector(pelvis.x, pelvis.y - 54.0 * retreat, max(natural_height, floor_height))
    pelvis_from_root = rotate_about_x(pelvis - local_root.translation, sine, cosine)
    rotation = unreal.Quat(math.sin(pitch / 2.0), 0.0, 0.0, math.cos(pitch / 2.0))
    return target - pelvis_from_root, rotation * local_root.rotation, local_root.scale3d


def prepare(source: unreal.AnimSequence):
    mesh = unreal.load_asset(MANNY)
    if (not isinstance(source, unreal.AnimSequence) or not isinstance(mesh, unreal.SkeletalMesh)
            or source.get_editor_property("skeleton") != mesh.get_editor_property("skeleton")
            or source.get_editor_property("additive_anim_type") != unreal.AdditiveAnimationType.AAT_NONE
            or source.get_play_length() < SOURCE_END):
        raise RuntimeError("Defender fall requires a nonadditive front-hit clip on the Manny skeleton")
    options = unreal.AnimPoseEvaluationOptions()
    options.set_editor_property("optional_skeletal_mesh", mesh)
    options.set_editor_property("extract_root_motion", False)
    options.set_editor_property("incorporate_root_motion_into_pose", True)
    library = unreal.EditorAssetLibrary

    def evaluate(time):
        return unreal.AnimPoseExtensions.get_anim_pose_at_time(source, time, options)

    first = evaluate(0.0)
    bones = tuple(str(bone) for bone in unreal.AnimPoseExtensions.get_bone_names(first))
    if not {"root", *FLOOR_PADDING}.issubset(bones):
        raise RuntimeError("Missing Manny contact markers in the fall source")
    tracks = {bone: ([], [], []) for bone in bones}
    pose_at = -1.0
    for frame in range(FRAMES + 1):
        time = frame / RATE
        source_time = min(SOURCE_END, time)
        if source_time != pose_at:
            pose = first if source_time == 0.0 else evaluate(source_time)
            local = {bone: unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL)
                     for bone in bones}
            model = {bone: unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD).translation
                     for bone in FLOOR_PADDING}
            pose_at = source_time
        root = baked_root(time, local["root"], model)
        for bone, keys in tracks.items():
            value = local[bone]
            transform = root if bone == "root" else (value.translation, value.rotation, value.scale3d)
            for curve, key in zip(keys, transform, strict=True):
                curve.append(key)

    asset = (unreal.load_asset(OUTPUT) if library.does_asset_exist(OUTPUT)
             else library.duplicate_asset(source.get_path_name().split(".", 1)[0], OUTPUT))
    if not isinstance(asset, unreal.AnimSequence) or asset.get_editor_property("skeleton") != mesh.get_editor_property("skeleton"):
        raise RuntimeError(f"Could not create compatible {OUTPUT}")
    controller = asset.get_editor_property("controller")
    controller.open_bracket("Bake grounded defender fall", False)
    try:
        controller.remove_all_bone_tracks(False)
        for kind in (unreal.RawCurveTrackTypes.RCT_FLOAT, unreal.RawCurveTrackTypes.RCT_TRANSFORM):
            controller.remove_all_curves_of_type(kind, False)
        controller.set_frame_rate(unreal.FrameRate(RATE, 1), False)
        controller.set_number_of_frames(unreal.FrameNumber(FRAMES), False)
        for bone, (positions, rotations, scales) in tracks.items():
            if not controller.add_bone_curve(bone, False) or not controller.set_bone_track_keys(
                    bone, positions, rotations, scales, False):
                raise RuntimeError(f"Could not write {bone} in {OUTPUT}")
    finally:
        controller.close_bracket(False)

    unreal.AnimationLibrary.remove_all_animation_notify_tracks(asset)
    asset.set_editor_property("additive_anim_type", unreal.AdditiveAnimationType.AAT_NONE)
    asset.set_editor_property("rate_scale", 1.0)
    asset.set_editor_property("enable_root_motion", False)
    asset.set_editor_property("force_root_lock", False)
    library.set_metadata_tag(asset, "Rogue10m.KnuckleDefenderFall", json.dumps({
        "source": source.get_path_name(), "source_seconds": SOURCE_END,
        "pitch_degrees": 88, "retreat_cm": 54, "hold_from_seconds": 0.62,
    }, separators=(",", ":")))
    if abs(asset.get_play_length() - FRAMES / RATE) > 0.001 or not library.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save the 0.80s defender fall at {OUTPUT}")
    return asset

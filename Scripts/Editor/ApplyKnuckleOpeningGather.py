"""Bake and bind a review-only two-handed opening gather from the existing Manny boxing clips."""

import json
import math
import os
from pathlib import Path
import runpy

import unreal


BOXING = runpy.run_path(str(Path(__file__).with_name("PrepareKnuckleBoxingMotion.py")))
prop, require_asset, vector = (BOXING[name] for name in ("prop", "require_asset", "vector"))
smoothstep = BOXING["smoothstep"]
FOLDER = BOXING["OUTPUT"]
JAB = f"{FOLDER}/A_KnuckleBoxing_Jab"
FLURRY = f"{FOLDER}/A_KnuckleBoxing_Flurry"
OUTPUT = f"{FOLDER}/A_KnuckleBoxing_OpeningGather"
LEVEL = "/Game/Rogue10m/Maps/Preview/SkillReview"
STATION = "/Script/Rogue10m.Rogue10mKnuckleComboReviewStation"
STATION_TAG = "KnuckleComboReviewStation"
BINDING = "opening_gather_animation"
RECIPE_TAG = "Rogue10m.KnuckleOpeningGather"
SOURCE_TAG = "Rogue10m.Source"
RATE = 120
FRAMES = 54
DURATION = FRAMES / RATE
FLURRY_WINDOW = (0.9154, 1.3053)
RECIPE = "v1; 54/120; Jab ready endpoints; Flurry .9154–1.3053 upper rotations"
SPINE = ("spine_01", "spine_02", "spine_03", "spine_04", "spine_05")
ARMS = tuple(f"{bone}_{side}" for side in ("l", "r") for bone in ("clavicle", "upperarm", "lowerarm", "hand"))
PLANTED = ("root", "pelvis", "foot_l", "foot_r", "ball_l", "ball_r", "ik_foot_l", "ik_foot_r")
HANDS = ("hand_l", "hand_r")
MARKERS = (*PLANTED, *HANDS)
POSE_TOLERANCE_CM = 0.15
POSE_TOLERANCE_DEGREES = 0.15


def asset_path(asset):
    return asset.get_path_name() if asset else None


def station_in_current_level(editor, station_class):
    stations = [actor for actor in editor.get_all_level_actors()
                if actor.get_class() == station_class and STATION_TAG in {str(tag) for tag in actor.tags}]
    if len(stations) != 1:
        raise RuntimeError(f"Expected one saved {STATION_TAG}, found {len(stations)}")
    return stations[0]


def open_level():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    editor = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    worlds = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    station_class = unreal.load_class(None, STATION)
    if not station_class or levels.is_in_play_in_editor():
        raise RuntimeError("Build the combined review station and run authoring outside Play in Editor")
    if unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        raise RuntimeError("Save the open level before binding the review animation")
    world = worlds.get_editor_world()
    if (not world or world.get_path_name().split(".")[0] != LEVEL) and not levels.load_level(LEVEL):
        raise RuntimeError(f"Could not open {LEVEL}")
    return levels, editor, station_class, station_in_current_level(editor, station_class)


def check_source_montage(station, index, sequence):
    sources = prop(station, "combo_sources")
    if len(sources) != 3:
        raise RuntimeError("The combined station does not have the three saved boxing sources")
    source = sources[index]
    montage = prop(source, "preview_animation")
    data = prop(source, "range_attack_data")
    if (not isinstance(montage, unreal.AnimMontage) or not data
            or data.get_name() != f"DA_Attack_Knuckle_Primary{index + 1:02d}"
            or montage != prop(data, "attack_montage")):
        raise RuntimeError(f"Combo step {index + 1} no longer uses the expected combat montage")
    tracks = prop(montage, "slot_anim_tracks")
    if len(tracks) != 1:
        raise RuntimeError(f"Expected one track on {asset_path(montage)}")
    segments = prop(prop(tracks[0], "anim_track"), "anim_segments")
    if len(segments) != 1 or prop(segments[0], "anim_reference") != sequence or (
            float(prop(segments[0], "anim_start_time")) != 0.0):
        raise RuntimeError(f"Unexpected boxing source or first frame on {asset_path(montage)}")


def sample_ready_to_gather(poses, ready, flurry, frame):
    if frame in (0, FRAMES):
        return ready
    time = frame / RATE
    opening = smoothstep(time / 0.165)
    returning = smoothstep((DURATION - time) / 0.145)
    transfer = min(opening, returning)
    motion = smoothstep((time - 0.100) / 0.235)
    flurry_time = FLURRY_WINDOW[0] + (FLURRY_WINDOW[1] - FLURRY_WINDOW[0]) * motion
    source = poses.local(poses.evaluate(flurry, flurry_time))
    # Let the wrists continue to travel during the open stance as the source coil develops.
    arm_alpha = transfer * (0.91 + 0.067 * math.sin(math.pi * motion))
    sample = ready.copy()
    for bone in (*SPINE, *ARMS):
        initial = ready[bone]
        alpha = arm_alpha * (0.48 if bone in SPINE else 1.0)
        value = unreal.Transform()
        value.translation = initial.translation
        value.rotation = unreal.MathLibrary.quat_slerp(initial.rotation, source[bone].rotation, alpha)
        value.scale3d = initial.scale3d
        sample[bone] = value
    return sample


def bake(poses, jab, samples, provenance):
    library = unreal.EditorAssetLibrary
    asset = library.duplicate_asset(JAB, OUTPUT)
    if not isinstance(asset, unreal.AnimSequence) or prop(asset, "skeleton") != prop(jab, "skeleton"):
        raise RuntimeError(f"Could not create the Manny gather sequence {OUTPUT}")
    controller = prop(asset, "controller")
    controller.open_bracket("Bake the two-handed Knuckle opening gather", False)
    try:
        controller.remove_all_bone_tracks(False)
        for curve_type in (unreal.RawCurveTrackTypes.RCT_FLOAT, unreal.RawCurveTrackTypes.RCT_TRANSFORM):
            controller.remove_all_curves_of_type(curve_type, False)
        controller.set_frame_rate(unreal.FrameRate(RATE, 1), False)
        controller.set_number_of_frames(unreal.FrameNumber(FRAMES), False)
        for bone in poses.bones:
            keys = [sample[bone] for sample in samples]
            if not controller.add_bone_curve(bone, False) or not controller.set_bone_track_keys(
                    bone, [key.translation for key in keys], [key.rotation for key in keys],
                    [key.scale3d for key in keys], False):
                raise RuntimeError(f"Could not write {bone} to {OUTPUT}")
    finally:
        controller.close_bracket(False)
    unreal.AnimationLibrary.remove_all_animation_notify_tracks(asset)
    asset.set_editor_properties({
        "additive_anim_type": unreal.AdditiveAnimationType.AAT_NONE,
        "rate_scale": 1.0, "enable_root_motion": False, "force_root_lock": True,
        "root_motion_root_lock": unreal.RootMotionRootLock.ANIM_FIRST_FRAME,
    })
    for inherited in (BOXING["MOTION_REVISION_TAG"], BOXING["COMBO_STEP_PROFILE_TAG"]):
        if library.get_metadata_tag(asset, inherited):
            library.remove_metadata_tag(asset, inherited)
    library.set_metadata_tag(asset, RECIPE_TAG, RECIPE)
    library.set_metadata_tag(asset, SOURCE_TAG, provenance)
    library.set_metadata_tag(asset, "Rogue10m.Usage", "SkillReview Knuckle opening gather")
    return asset


def rotation_error(first, second):
    a = [first.x, first.y, first.z, first.w]
    b = [second.x, second.y, second.z, second.w]
    dot = abs(sum(x * y for x, y in zip(a, b, strict=True)))
    cosine = dot / (math.hypot(*a) * math.hypot(*b))
    return math.degrees(2.0 * math.acos(min(1.0, cosine)))


def measure(poses, jab, asset, planned):
    if (prop(asset, "skeleton") != poses.skeleton or abs(asset.get_play_length() - DURATION) > 0.0001
            or prop(asset, "rate_scale") != 1.0 or prop(asset, "enable_root_motion")
            or not prop(asset, "force_root_lock")
            or prop(asset, "additive_anim_type") != unreal.AdditiveAnimationType.AAT_NONE
            or unreal.AnimationLibrary.get_animation_notify_events(asset)):
        raise RuntimeError(f"Invalid authored length, pose mode, root motion or notify state on {OUTPUT}")
    ready_pose = poses.evaluate(jab, 0.0)
    model = unreal.AnimPoseSpaces.WORLD
    ready = {bone: unreal.AnimPoseExtensions.get_bone_pose(ready_pose, bone, model) for bone in MARKERS}
    ready_positions = {bone: vector(pose.translation) for bone, pose in ready.items()}
    rows = []
    endpoint_errors = {}
    planted_error = 0.0
    planted_rotation_error = 0.0
    hand_bake_error = 0.0
    for frame in range(FRAMES + 1):
        time = frame / RATE
        pose = poses.evaluate(asset, time)
        transforms = {bone: unreal.AnimPoseExtensions.get_bone_pose(pose, bone, model) for bone in MARKERS}
        positions = {bone: vector(transform.translation) for bone, transform in transforms.items()}
        if not all(math.isfinite(value) for point in positions.values() for value in point):
            raise RuntimeError(f"Non-finite gather pose at frame {frame}")
        planted_error = max(planted_error, *(math.dist(positions[bone], ready_positions[bone]) for bone in PLANTED))
        planted_rotation_error = max(planted_rotation_error, *(
            rotation_error(transforms[bone].rotation, ready[bone].rotation) for bone in PLANTED))
        hand_bake_error = max(hand_bake_error, *(math.dist(
            positions[bone], vector(poses.component(planned[frame], bone).translation)) for bone in HANDS))
        if frame in (0, FRAMES):
            endpoint_errors["first" if frame == 0 else "last"] = {
                bone: {"position_cm": math.dist(positions[bone], ready_positions[bone]),
                       "rotation_degrees": rotation_error(transforms[bone].rotation, ready[bone].rotation)}
                for bone in MARKERS}
        rows.append({"frame": frame, "seconds": time, "wrist_span_cm": math.dist(*[positions[bone] for bone in HANDS]),
                     "hands_cm": {bone: positions[bone] for bone in HANDS},
                     "feet_cm": {bone: positions[bone] for bone in ("foot_l", "foot_r", "ball_l", "ball_r")}})
    peak = max(rows, key=lambda row: row["wrist_span_cm"])
    hold = [row for row in rows if 0.18 <= row["seconds"] <= 0.28]
    hold_motion = max(math.dist(a["hands_cm"][bone], b["hands_cm"][bone])
                      for bone in HANDS for a in hold for b in hold)
    if (planted_error > POSE_TOLERANCE_CM or planted_rotation_error > POSE_TOLERANCE_DEGREES
            or hand_bake_error > POSE_TOLERANCE_CM or any(
                error["position_cm"] > POSE_TOLERANCE_CM or error["rotation_degrees"] > POSE_TOLERANCE_DEGREES
                for endpoint in endpoint_errors.values() for error in endpoint.values())
            or peak["wrist_span_cm"] < rows[0]["wrist_span_cm"] + 20.0 or hold_motion < 0.5):
        raise RuntimeError(f"Gather misses planted pose or moving hold: peak={peak['wrist_span_cm']:.2f}cm, "
                           f"hold={hold_motion:.2f}cm, planted={planted_error:.4f}cm, "
                           f"hand bake={hand_bake_error:.4f}cm, endpoints={endpoint_errors}")
    return {
        "endpoint_errors": endpoint_errors,
        "planted_max_position_error_cm": planted_error,
        "planted_max_rotation_error_degrees": planted_rotation_error,
        "hand_bake_max_position_error_cm": hand_bake_error,
        "ready_wrist_span_cm": rows[0]["wrist_span_cm"],
        "peak_wrist_span_cm": peak["wrist_span_cm"],
        "peak_frame": peak["frame"],
        "peak_seconds": peak["seconds"],
        "hold_hand_travel_cm": hold_motion,
        "samples": rows,
    }


def apply(output_dir=None):
    levels, editor, station_class, station = open_level()
    previous = prop(station, BINDING)
    poses = BOXING["BoxingPoses"]()
    jab = require_asset(JAB, unreal.AnimSequence)
    flurry = require_asset(FLURRY, unreal.AnimSequence)
    if (any(prop(sequence, "skeleton") != poses.skeleton for sequence in (jab, flurry))
            or prop(prop(station, "preview_mesh"), "skeleton") != poses.skeleton
            or not {*SPINE, *ARMS, *MARKERS}.issubset(poses.bones)
            or flurry.get_play_length() <= FLURRY_WINDOW[1]):
        raise RuntimeError("The combined stage and source clips must use the known Manny boxing skeleton")
    check_source_montage(station, 0, jab)
    check_source_montage(station, 2, flurry)
    library = unreal.EditorAssetLibrary
    previous_path = asset_path(previous)
    created = not library.does_asset_exist(OUTPUT)
    provenance = f"{asset_path(jab)}; {asset_path(flurry)}"
    ready = poses.local(poses.evaluate(jab, 0.0))
    planned = [sample_ready_to_gather(poses, ready, flurry, frame) for frame in range(FRAMES + 1)]
    if created:
        if previous:
            raise RuntimeError(f"Refusing to replace the existing gather binding {previous_path}")
        asset = bake(poses, jab, planned, provenance)
    else:
        asset = require_asset(OUTPUT, unreal.AnimSequence)
        if (library.get_metadata_tag(asset, RECIPE_TAG) != RECIPE
                or library.get_metadata_tag(asset, SOURCE_TAG) != provenance
                or (previous and previous != asset)):
            raise RuntimeError(f"Existing gather asset or binding does not match the supported authoring recipe: {OUTPUT}")
    metrics = measure(poses, jab, asset, planned)
    if created and not library.save_loaded_asset(asset, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {OUTPUT}")

    map_saved = previous != asset
    station_name = station.get_name()
    if map_saved:
        station.set_editor_property(BINDING, asset)
        if not levels.save_current_level():
            raise RuntimeError(f"Could not save the new gather binding in {LEVEL}")
        if not levels.load_level(LEVEL):
            raise RuntimeError(f"Could not reload {LEVEL} after saving its gather binding")
        station = station_in_current_level(editor, station_class)
    if station.get_name() != station_name or asset_path(prop(station, BINDING)) != asset_path(asset):
        raise RuntimeError(f"The saved station did not resolve its opening gather asset in {LEVEL}")

    default_dir = Path(unreal.Paths.project_dir()).resolve() / "tmp" / "KnuckleOpeningGather"
    output = Path(output_dir or os.environ.get("ROGUE_KNUCKLE_OPENING_GATHER_AUTHOR_DIR") or default_dir).resolve()
    output.mkdir(parents=True, exist_ok=True)
    receipt = output / "opening-gather-author.json"
    receipt.write_text(json.dumps({
        "map": LEVEL, "station": station_name, "opening_gather_asset": asset_path(asset),
        "previous_opening_gather_asset": previous_path, "map_saved": map_saved,
        "saved_binding_verified": True, "asset_saved": created, "authoring_recipe": RECIPE,
        "sources": [asset_path(jab), asset_path(flurry)], "flurry_source_window_seconds": FLURRY_WINDOW,
        "frames": FRAMES, "sample_hz": RATE, "duration_seconds": DURATION, **metrics,
    }, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_OPENING_GATHER_AUTHORED frames={FRAMES} wrist_peak_cm={metrics['peak_wrist_span_cm']:.2f} "
               f"hold_travel_cm={metrics['hold_hand_travel_cm']:.2f} asset_saved={int(created)} "
               f"map_saved={int(map_saved)} report={receipt}")
    return receipt


if __name__ == "__main__":
    apply()

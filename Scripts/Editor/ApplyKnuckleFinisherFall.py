"""Bake and bind the humanoid Azathor fall for a lethal Knuckle finisher."""

import hashlib
import json
import math
from pathlib import Path
import runpy

import unreal


BAKE = runpy.run_path(str(Path(__file__).with_name("PrepareKnuckleDefenderFall.py")))
RATE, FRAMES = BAKE["RATE"], BAKE["FRAMES"]
DURATION = FRAMES / RATE
FLOOR_PADDING = BAKE["FLOOR_PADDING"]
PITCH_DEGREES = 95.0
LEFT_THIGH = "thigh_l"
LEFT_LEG_SETTLE = (0.22, 0.62, -45.0)
FOOT_MARKERS = ("foot_l", "ball_l", "foot_r", "ball_r")
MAX_SETTLED_TOE_HEIGHT = 44.0
BOSS_ROOT = "/Game/Rogue10m/Characters/Boss/AzathorHuman20261110"
SOURCE = f"{BOSS_ROOT}/A_HumanBoss_Hit"
OUTPUT = f"{BOSS_ROOT}/A_HumanBoss_KnuckleFinisherFall"
PROFILE = f"{BOSS_ROOT}/DA_HumanBoss_AttackProfile"
MESH = "/Game/Polyart/ModularStylizedChars/Meshes/SkeletalMeshes/Characters/SK_Garret_FullBody"
MONSTER = "/Game/Rogue10m/World/OpenWorld/Monsters/DA_OW_AbyssOverlordAzathor"
SKILL = "/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary03"
PROFILE_FIELD = "directional_finisher_death_animation"
SKILL_FIELD = "use_directional_lethal_fall"
RECIPE_TAG = "Rogue10m.KnuckleFinisherFall"
IMPACT = "/Game/Rogue10m/VFX/Character/Combat/Knuckle/NS_KnuckleEnergy_Impact.NS_KnuckleEnergy_Impact"
SAMPLE_FRAMES = (0, 7, 12, 29, 60, 75, 90, FRAMES)


def get(asset, name):
    return asset.get_editor_property(name)


def path(asset):
    return asset.get_path_name() if asset else None


def require(asset_path, asset_class):
    asset = unreal.load_asset(asset_path)
    if not isinstance(asset, asset_class):
        raise RuntimeError(f"Expected {asset_class.__name__} at {asset_path}")
    return asset


def save(asset):
    if not unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=True):
        raise RuntimeError(f"Could not save {path(asset)}")


def pose_at(sequence, time, options):
    return unreal.AnimPoseExtensions.get_anim_pose_at_time(sequence, time, options)


def bone_pose(pose, bone, space=unreal.AnimPoseSpaces.WORLD):
    return unreal.AnimPoseExtensions.get_bone_pose(pose, bone, space)


def xyz(vector):
    values = (float(vector.x), float(vector.y), float(vector.z))
    if not all(math.isfinite(value) for value in values):
        raise RuntimeError(f"Invalid authored bone position: {values}")
    return values


def lower_left_leg(time, thigh, parent_rotation, pivot, markers):
    start, end, degrees = LEFT_LEG_SETTLE
    angle = math.radians(degrees) * BAKE["ease"](start, end, time)
    if angle == 0.0:
        return thigh.rotation, markers
    axis = parent_rotation.unrotate_vector(unreal.Vector(1.0, 0.0, 0.0))
    sine = math.sin(angle * 0.5)
    delta = unreal.Quat(axis.x * sine, axis.y * sine, axis.z * sine, math.cos(angle * 0.5))
    adjusted = dict(markers)
    for bone in FOOT_MARKERS[:2]:
        adjusted[bone] = pivot + BAKE["rotate_about_x"](markers[bone] - pivot, math.sin(angle), math.cos(angle))
    return delta * thigh.rotation, adjusted


def bake_fall(source, mesh, options, recipe, source_end):
    first = pose_at(source, 0.0, options)
    bones = tuple(str(bone) for bone in unreal.AnimPoseExtensions.get_bone_names(first))
    probe = unreal.SkeletalMeshComponent()
    probe.set_skeletal_mesh_asset(mesh)
    thigh_parent = str(probe.get_parent_bone(LEFT_THIGH))
    if not {"root", LEFT_THIGH, thigh_parent, *FLOOR_PADDING}.issubset(bones):
        raise RuntimeError("The target Garret pose is missing a required floor marker or thigh hierarchy")
    tracks = {bone: ([], [], []) for bone in bones}
    sampled_time = -1.0
    for frame in range(FRAMES + 1):
        time = frame / RATE
        source_time = min(source_end, time)
        if source_time != sampled_time:
            pose = first if source_time == 0.0 else pose_at(source, source_time, options)
            local = {bone: bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL) for bone in bones}
            model = {bone: bone_pose(pose, bone).translation for bone in FLOOR_PADDING}
            thigh_pivot = bone_pose(pose, LEFT_THIGH).translation
            thigh_parent_rotation = bone_pose(pose, thigh_parent).rotation
            sampled_time = source_time
        source_root = local["root"]
        thigh_rotation, floor_markers = lower_left_leg(
            time, local[LEFT_THIGH], thigh_parent_rotation, thigh_pivot, model)
        position, rotation, scale = BAKE["baked_root"](time, source_root, floor_markers, pitch_degrees=PITCH_DEGREES)
        if time < 0.055:
            # Ease any floor-height correction in after the unaltered opening pose.
            position = source_root.translation + (position - source_root.translation) * BAKE["ease"](0.0, 0.055, time)
        for bone, keys in tracks.items():
            transform = local[bone]
            if bone == "root":
                values = position, rotation, scale
            else:
                values = (transform.translation, thigh_rotation if bone == LEFT_THIGH else transform.rotation,
                          transform.scale3d)
            for channel, value in zip(keys, values, strict=True):
                channel.append(value)

    library = unreal.EditorAssetLibrary
    asset = (unreal.load_asset(OUTPUT) if library.does_asset_exist(OUTPUT)
             else library.duplicate_asset(SOURCE, OUTPUT))
    if not isinstance(asset, unreal.AnimSequence) or get(asset, "skeleton") != get(mesh, "skeleton"):
        raise RuntimeError(f"Could not create the Garret animation {OUTPUT}")
    controller = get(asset, "controller")
    controller.open_bracket("Bake Garret Knuckle finisher fall", False)
    try:
        controller.remove_all_bone_tracks(False)
        for curve_type in (unreal.RawCurveTrackTypes.RCT_FLOAT, unreal.RawCurveTrackTypes.RCT_TRANSFORM):
            controller.remove_all_curves_of_type(curve_type, False)
        controller.set_frame_rate(unreal.FrameRate(RATE, 1), False)
        controller.set_number_of_frames(unreal.FrameNumber(FRAMES), False)
        for bone, (positions, rotations, scales) in tracks.items():
            if not controller.add_bone_curve(bone, False) or not controller.set_bone_track_keys(
                    bone, positions, rotations, scales, False):
                raise RuntimeError(f"Could not write Garret bone track {bone}")
    finally:
        controller.close_bracket(False)

    unreal.AnimationLibrary.remove_all_animation_notify_tracks(asset)
    asset.set_editor_properties({
        "additive_anim_type": unreal.AdditiveAnimationType.AAT_NONE, "rate_scale": 1.0,
        "enable_root_motion": False, "force_root_lock": False,
    })
    library.set_metadata_tag(asset, RECIPE_TAG, recipe)
    return asset


def measure_fall(asset, source, options):
    markers = ("root", *FLOOR_PADDING)
    positions = []
    for frame in range(FRAMES + 1):
        pose = pose_at(asset, frame / RATE, options)
        positions.append({bone: xyz(bone_pose(pose, bone).translation) for bone in markers})
    ready = positions[0]
    settled = positions[-1]
    source_ready = pose_at(source, 0.0, options)
    first_pose_error = max(math.dist(ready[bone], xyz(bone_pose(source_ready, bone).translation)) for bone in markers)
    head_retreat = ready["head"][1] - settled["head"][1]
    pelvis_retreat = ready["pelvis"][1] - settled["pelvis"][1]
    head_behind_pelvis = settled["pelvis"][1] - settled["head"][1]
    head_above_pelvis = settled["head"][2] - settled["pelvis"][2]
    settled_frames = positions[math.ceil(LEFT_LEG_SETTLE[1] * RATE):]
    foot_heights = {bone: settled[bone][2] for bone in FOOT_MARKERS}
    highest_toe = max(row[bone][2] for row in settled_frames for bone in ("ball_l", "ball_r"))
    floor_clearance = min(
        row[bone][2] - padding for row in settled_frames
        for bone, padding in FLOOR_PADDING.items())
    if (first_pose_error > 0.5 or head_retreat < 85.0 or head_behind_pelvis < 35.0 or pelvis_retreat < 35.0
            or abs(head_above_pelvis) > 40.0 or settled["head"][2] > 48.0 or floor_clearance < -1.0
            or highest_toe > MAX_SETTLED_TOE_HEIGHT):
        raise RuntimeError("Garret fall misses the authored start or grounded backward settle: "
                           f"first_error={first_pose_error:.2f}, head_retreat={head_retreat:.2f}, "
                           f"pelvis_retreat={pelvis_retreat:.2f}, head_behind={head_behind_pelvis:.2f}, "
                           f"head_above={head_above_pelvis:.2f}, head_z={settled['head'][2]:.2f}, "
                           f"floor={floor_clearance:.2f}, highest_toe={highest_toe:.2f}, foot_heights={foot_heights}")

    return {
        "samples": [{"time_seconds": frame / RATE, "bone_positions_cm": positions[frame]} for frame in SAMPLE_FRAMES],
        "first_pose_max_position_error_cm": first_pose_error,
        "settled_head_retreat_cm": head_retreat, "settled_pelvis_retreat_cm": pelvis_retreat,
        "settled_head_behind_pelvis_cm": head_behind_pelvis, "settled_head_above_pelvis_cm": head_above_pelvis,
        "settled_floor_clearance_cm": floor_clearance,
        "settled_foot_heights_cm": foot_heights, "max_settled_toe_height_cm": highest_toe,
        "root_y_range_cm": [min(row["root"][1] for row in positions), max(row["root"][1] for row in positions)],
        "root_backward_extent_cm": max(-row["root"][1] for row in positions),
        "body_backward_extent_cm": max(-row[bone][1] for row in positions for bone in FLOOR_PADDING),
        "body_backward_with_padding_cm": max(
            padding - row[bone][1] for row in positions for bone, padding in FLOOR_PADDING.items()),
        "body_side_extent_cm": max(abs(row[bone][0]) for row in positions for bone in FLOOR_PADDING),
    }


def apply():
    source = require(SOURCE, unreal.AnimSequence)
    mesh = require(MESH, unreal.SkeletalMesh)
    profile = require(PROFILE, unreal.Rogue10mMonsterAttackPatternProfile)
    monster = require(MONSTER, unreal.Rogue10mMonsterDataAsset)
    skill = require(SKILL, unreal.Rogue10mAttackSkillData)
    skeleton = get(mesh, "skeleton")
    if (not skeleton or get(source, "skeleton") != skeleton
            or get(source, "additive_anim_type") != unreal.AdditiveAnimationType.AAT_NONE
            or source.get_play_length() < 0.1 or get(monster, "attack_pattern_profile") != profile
            or get(monster, "skeletal_mesh") != mesh or not get(profile, "use_humanoid_anim_instance")
            or str(get(skill, "skill_name")) != "백열난무" or get(skill, "hit_count") != 6
            or path(get(skill, "impact_effect")) != IMPACT):
        raise RuntimeError("The current Garret profile, fall source or six-hit Knuckle skill did not match")
    old_death = path(get(profile, "death_animation")), path(get(profile, "death_montage"))
    if old_death != (f"{BOSS_ROOT}/A_HumanBoss_Death_Right.A_HumanBoss_Death_Right",
                     f"{BOSS_ROOT}/AM_HumanBoss_Death_Right.AM_HumanBoss_Death_Right"):
        raise RuntimeError(f"Unexpected existing Azathor death bindings: {old_death}")
    old_fall = get(profile, PROFILE_FIELD)
    old_skill_setting = get(skill, SKILL_FIELD)
    if old_fall and path(old_fall) != f"{OUTPUT}.A_HumanBoss_KnuckleFinisherFall":
        raise RuntimeError(f"The profile already binds another directional fall: {path(old_fall)}")

    project = Path(unreal.Paths.project_dir()).resolve()
    source_file = project / "Content" / (SOURCE.removeprefix("/Game/") + ".uasset")
    source_hash = hashlib.sha256(source_file.read_bytes()).hexdigest()
    source_end = min(BAKE["SOURCE_END"], source.get_play_length())
    recipe = json.dumps({
        "version": 2, "source": path(source), "source_sha256": source_hash, "mesh": path(mesh),
        "rate": RATE, "intervals": FRAMES, "source_seconds": source_end,
        "pitch_degrees": PITCH_DEGREES, "pelvis_retreat_cm": 54, "hold_from_seconds": 0.62,
        "left_thigh_settle": {"start_seconds": LEFT_LEG_SETTLE[0], "end_seconds": LEFT_LEG_SETTLE[1],
                              "degrees_about_mesh_x": LEFT_LEG_SETTLE[2]},
    }, sort_keys=True, separators=(",", ":"))
    options = unreal.AnimPoseEvaluationOptions()
    options.set_editor_property("optional_skeletal_mesh", mesh)
    options.set_editor_property("extract_root_motion", False)
    options.set_editor_property("incorporate_root_motion_into_pose", True)
    library = unreal.EditorAssetLibrary
    existing = unreal.load_asset(OUTPUT) if library.does_asset_exist(OUTPUT) else None
    if existing and not isinstance(existing, unreal.AnimSequence):
        raise RuntimeError(f"The fall output is not an animation sequence: {path(existing)}")
    needs_bake = not existing or library.get_metadata_tag(existing, RECIPE_TAG) != recipe
    fall = bake_fall(source, mesh, options, recipe, source_end) if needs_bake else existing
    if (get(fall, "skeleton") != skeleton or abs(fall.get_play_length() - DURATION) > 0.001
            or get(fall, "additive_anim_type") != unreal.AdditiveAnimationType.AAT_NONE
            or get(fall, "enable_root_motion") or get(fall, "force_root_lock") or get(fall, "rate_scale") != 1.0):
        raise RuntimeError("The authored fall is not a 0.80s in-place Garret animation")
    measurements = measure_fall(fall, source, options)

    saved_assets = []
    if needs_bake:
        save(fall)
        saved_assets.append(path(fall))
    if old_fall != fall:
        profile.set_editor_property(PROFILE_FIELD, fall)
        if get(profile, PROFILE_FIELD) != fall:
            raise RuntimeError("The Garret fall binding did not round-trip")
        save(profile)
        saved_assets.append(path(profile))
    if not old_skill_setting:
        skill.set_editor_property(SKILL_FIELD, True)
        if not get(skill, SKILL_FIELD):
            raise RuntimeError("The Flurry finisher flag did not round-trip")
        save(skill)
        saved_assets.append(path(skill))
    if ((path(get(profile, "death_animation")), path(get(profile, "death_montage"))) != old_death
            or hashlib.sha256(source_file.read_bytes()).hexdigest() != source_hash):
        raise RuntimeError("An existing death asset or the source animation changed")

    receipt = Path(unreal.Paths.project_saved_dir()).resolve() / "KnuckleFinisherFall" / "binding.json"
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(json.dumps({
        "animation": path(fall), "source": path(source), "source_sha256": source_hash,
        "skeleton": path(skeleton), "mesh": path(mesh), "profile": path(profile), "skill": path(skill),
        "ordinary_death_animation": old_death[0], "ordinary_death_montage": old_death[1],
        "duration_seconds": DURATION, "coordinate_space": "Garret skeletal mesh component, backward -Y",
        "root_motion": False, "force_root_lock": False, "recipe": json.loads(recipe),
        "measurements": measurements, "saved_assets": saved_assets, "idempotent": not saved_assets,
        "map_saved": False,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_FINISHER_FALL_AUTHORED saved={len(saved_assets)} receipt={receipt}")
    return receipt


if __name__ == "__main__":
    apply()

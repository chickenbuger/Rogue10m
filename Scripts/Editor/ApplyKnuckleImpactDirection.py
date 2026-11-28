"""Bind reusable defender clips, camera angles and confirmed-impact camera values."""

import json
from pathlib import Path
import runpy

import unreal


HERE = Path(__file__).resolve().parent
BOXING = runpy.run_path(str(HERE / "ApplyKnuckleBoxingReview.py"))
FALL = runpy.run_path(str(HERE / "PrepareKnuckleDefenderFall.py"))
ANIM = "/Game/Characters/Mannequins/Anims"
OUTPUT = "/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview"
CAMERA_FOV = 49.0
CAMERA_EYE = unreal.Vector(-500, -680, 455)
CAMERA_AIM = unreal.Vector(-185, 0, 72)


def asset(path, expected_class):
    result = unreal.load_asset(path)
    if not isinstance(result, expected_class):
        raise RuntimeError(f"Missing {expected_class.__name__} {path}")
    return result


def defender_sequence(variant, source_name):
    library = unreal.EditorAssetLibrary
    source_path = f"{ANIM}/Rifle/HitReact/{source_name}"
    source = asset(source_path, unreal.AnimSequence)
    dest = f"{OUTPUT}/A_KnuckleDefender_{variant}"
    clip = asset(dest, unreal.AnimSequence) if library.does_asset_exist(dest) else library.duplicate_asset(source_path, dest)
    if not isinstance(clip, unreal.AnimSequence) or clip.get_editor_property("skeleton") != source.get_editor_property("skeleton"):
        raise RuntimeError(f"Cannot create or reuse {dest}")
    if abs(float(clip.get_play_length()) - float(source.get_play_length())) > 0.001:
        raise RuntimeError(f"{dest} does not match its source duration")
    fields = {"additive_anim_type": unreal.AdditiveAnimationType.AAT_NONE,
              "enable_root_motion": False, "force_root_lock": True}
    changed = False
    for name, value in fields.items():
        if clip.get_editor_property(name) != value:
            clip.set_editor_property(name, value)
            changed = True
    if changed and not library.save_loaded_asset(clip, only_if_is_dirty=False):
        raise RuntimeError(f"Cannot save {dest}")
    return clip, source.get_path_name()


def set_camera(actors, existing, station, index, name):
    tag = f"KnuckleFighterCamera{index:02d}"
    cameras = [camera for camera in existing if tag in [str(entry) for entry in camera.tags]]
    if len(cameras) > 1:
        raise RuntimeError(f"Duplicate authored camera tag {tag}")
    transform = station.get_actor_transform()
    eye = unreal.MathLibrary.transform_location(transform, CAMERA_EYE)
    aim = unreal.MathLibrary.transform_location(transform, CAMERA_AIM)
    rotation = unreal.MathLibrary.find_look_at_rotation(eye, aim)
    if cameras:
        camera = cameras[0]
        camera.set_actor_location_and_rotation(eye, rotation, False, True)
    else:
        camera = actors.spawn_actor_from_class(unreal.CameraActor, eye, rotation)
    if not camera:
        raise RuntimeError(f"Could not set up the review shot for {name}")
    camera.set_actor_label(f"Fighter {index:02d} {name}")
    camera.set_folder_path("Skill Review/Knuckle/Cameras")
    camera.set_editor_property("tags", [tag])
    camera.get_component_by_class(unreal.CameraComponent).set_field_of_view(CAMERA_FOV)
    return {"tag": tag, "eye_cm": [eye.x, eye.y, eye.z], "aim_cm": [aim.x, aim.y, aim.z], "fov": CAMERA_FOV}


def extend_finisher_platform(level_actors, station, name):
    platforms = [actor for actor in level_actors if isinstance(actor, unreal.StaticMeshActor)
                 and actor.get_actor_label() == f"{name} Platform"]
    if len(platforms) != 1:
        raise RuntimeError(f"Missing the existing SkillReview platform for {name}")
    platform = platforms[0]
    # Give the defender room to land while keeping the approach edge of the platform in place.
    center = station.get_actor_location() - station.get_actor_forward_vector() * 35.0
    old_location = platform.get_actor_location()
    center.z = old_location.z
    platform.set_actor_location(center, False, True)
    scale = platform.get_actor_scale3d()
    scale.x = 4.55
    platform.set_actor_scale3d(scale)


def apply():
    review, level, skills, _, names, stations = BOXING["load_review_scope"]()
    if any(not skill.get_editor_property("impact_effect") for skill in skills):
        raise RuntimeError("The three contact Niagara cues must be configured")
    mesh = asset("/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple", unreal.SkeletalMesh)
    idle = asset(f"{ANIM}/Unarmed/MM_Idle", unreal.AnimSequence)
    light, light_source = defender_sequence("Light", "MM_HitReact_Front_Lgt_01")
    heavy, heavy_source = defender_sequence("Heavy", "MM_HitReact_Front_Hvy_01")
    fall = FALL["prepare"](heavy)
    for clip in (idle, light, heavy, fall):
        if (clip.get_editor_property("skeleton") != mesh.get_editor_property("skeleton")
                or clip.get_editor_property("additive_anim_type") != unreal.AdditiveAnimationType.AAT_NONE
                or clip.get_editor_property("enable_root_motion")):
            raise RuntimeError(f"Incompatible defender clip {clip.get_path_name()}")

    library = unreal.EditorAssetLibrary
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    level_actors = actors.get_all_level_actors()
    cameras = [actor for actor in level_actors if isinstance(actor, unreal.CameraActor)]
    rows = []
    offsets = ((-130, 12, 0), (-147, -4, 0), (-115, 0, 0))
    angles = ((1.5, -0.45), (3.0, 0.75), (4.5, 1.05))
    for index, (skill, name, offset, (fov, roll)) in enumerate(zip(skills, names, offsets, angles, strict=True), start=1):
        station = stations[name]
        if station.get_editor_property("range_attack_data") != skill:
            raise RuntimeError(f"Impact data is inconsistent with the saved SkillReview {name}")
        changed = False
        for field, degrees in (("confirmed_impact_fov_degrees", fov), ("confirmed_impact_roll_degrees", roll)):
            if abs(float(skill.get_editor_property(field)) - degrees) > 0.0001:
                skill.set_editor_property(field, degrees)
                changed = True
        if changed and not library.save_loaded_asset(skill, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save camera response for {name}")
        hit = heavy if index == 2 else light
        for field, value in (("preview_defender_mesh", mesh), ("preview_defender_idle", idle),
                             ("preview_defender_hit", hit), ("preview_defender_finisher", fall if index == 3 else None),
                             ("preview_defender_offset", unreal.Vector(*offset))):
            station.set_editor_property(field, value)
        if index == 3:
            extend_finisher_platform(level_actors, station, name)
        rows.append({"name": name, "data": skill.get_path_name(), "offset_cm": offset, "gameplay_fov_degrees": fov,
                     "gameplay_roll_degrees": roll, "hit": hit.get_path_name(),
                     "fall": fall.get_path_name() if index == 3 else None,
                     "camera": set_camera(actors, cameras, station, index, name)})
    if not review.levels.save_current_level():
        raise RuntimeError(f"Could not save {level}")

    output = Path(unreal.Paths.project_saved_dir()).resolve() / "SkillReview" / "knuckle-impact-direction-author.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    report = {"map": level, "defender_mesh": mesh.get_path_name(), "idle": idle.get_path_name(),
              "skeleton": mesh.get_editor_property("skeleton").get_path_name(), "clip_sources": {
                  light.get_path_name(): light_source, heavy.get_path_name(): heavy_source,
                  fall.get_path_name(): heavy.get_path_name()}, "skills": rows}
    output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_IMPACT_DIRECTION_AUTHORED stations={len(rows)} cameras={len(rows)} report={output}")
    return output


if __name__ == "__main__":
    apply()

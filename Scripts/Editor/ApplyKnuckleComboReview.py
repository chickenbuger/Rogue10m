"""Place the shared Knuckle combo stage in the existing SkillReview map."""

import json
import math
from pathlib import Path
import runpy

import unreal


BOXING = runpy.run_path(str(Path(__file__).with_name("ApplyKnuckleBoxingReview.py")))
get = BOXING["get"]
STATION_CLASS = "/Script/Rogue10m.Rogue10mKnuckleComboReviewStation"
FOLDER = "Skill Review/Knuckle/Combo"
STATION_TAG = "KnuckleComboReviewStation"
PLATFORM_TAG = "KnuckleComboReviewPlatform"
BACKGROUND_DISPLAY_TAG = "SkillReviewBackgroundDisplay"
REVIEW_FOLDER = "Skill Review"
ORIGINAL_PLATFORM_COUNT = 72
ORIGINAL_PLATFORM_Z_CM = 1.0
STAGE_SIGNS = (
    "ROGUE10M  /  SKILL REVIEW",
    "Play to review   |   WASD + mouse to move   |   Outliner: select a skill and press F",
)
TITLE = "너클 3연계"
SUBTITLE = "K · 연계 카메라"
STATION_LOCATION = (-220.0, 1120.0, 15.0)
PLATFORM_LOCATION = (-285.0, 1120.0, 1.0)
PLATFORM_SCALE = (6.0, 5.0, 0.24)
DEFENDER_OFFSET = (-155.0, 4.0, 0.0)
SHOTS = (
    ((-420.0, -635.0, 380.0), (-125.0, -10.0, 92.0), 44.0),
    ((-390.0, -585.0, 325.0), (-138.0, -4.0, 94.0), 43.0),
    ((-470.0, -730.0, 425.0), (-170.0, 0.0, 84.0), 48.0),
)


def xyz(vector):
    return (float(vector.x), float(vector.y), float(vector.z))


def same_vector(vector, expected):
    return all(math.isclose(value, target, abs_tol=0.01) for value, target in zip(xyz(vector), expected, strict=True))


def named_actor(actors, name):
    matches = [actor for actor in actors if actor.get_actor_label() == name]
    if len(matches) != 1:
        raise RuntimeError(f"Expected one saved SkillReview actor named {name}, found {len(matches)}")
    return matches[0]


def tagged_actor(actors, tag, expected_class):
    matches = [actor for actor in actors if tag in {str(entry) for entry in actor.tags}]
    if len(matches) > 1 or (matches and matches[0].get_class() != expected_class):
        raise RuntimeError(f"Unexpected existing combo actor with tag {tag}")
    return matches[0] if matches else None


def find_background_displays(actors, base_station_class):
    stations = []
    platforms_by_folder = {}
    signs_by_label = {}
    for actor in actors:
        folder = str(actor.get_folder_path())
        if not folder.startswith(f"{REVIEW_FOLDER}/") or folder == FOLDER:
            continue
        if actor.get_class() == base_station_class:
            stations.append(actor)
        elif (isinstance(actor, unreal.StaticMeshActor) and actor.get_actor_label().endswith(" Platform")
              and math.isclose(actor.get_actor_location().z, ORIGINAL_PLATFORM_Z_CM, abs_tol=0.01)):
            platforms_by_folder.setdefault(folder, []).append(actor)
        elif isinstance(actor, unreal.TextRenderActor):
            signs_by_label.setdefault((folder, actor.get_actor_label()), []).append(actor)

    platforms = []
    group_folders = set()
    for station in stations:
        folder = str(station.get_folder_path())
        group_folders.add(folder)
        station_xy = xyz(station.get_actor_location())[:2]
        matches = []
        for actor in platforms_by_folder.get(folder, ()):
            center, extent = actor.get_actor_bounds(False)
            if abs(station_xy[0] - center.x) <= extent.x and abs(station_xy[1] - center.y) <= extent.y:
                matches.append(actor)
        if len(matches) != 1:
            raise RuntimeError(f"Expected one original platform for {folder}/{station.get_actor_label()} "
                               f"at XY {station_xy}, found {len(matches)}")
        platforms.append(matches[0])
    platform_paths = {actor.get_path_name() for actor in platforms}
    if len(platforms) != ORIGINAL_PLATFORM_COUNT or len(platform_paths) != ORIGINAL_PLATFORM_COUNT:
        raise RuntimeError(f"Expected {ORIGINAL_PLATFORM_COUNT} distinct original platforms, found {len(platform_paths)}")

    sign_keys = [(f"{REVIEW_FOLDER}/Stage", label) for label in STAGE_SIGNS]
    sign_keys.extend((folder, folder.removeprefix(f"{REVIEW_FOLDER}/").upper()) for folder in sorted(group_folders))
    signs = []
    for key in sign_keys:
        matches = signs_by_label.get(key, ())
        if len(matches) != 1:
            raise RuntimeError(f"Expected one original SkillReview sign at {key}, found {len(matches)}")
        signs.append(matches[0])

    expected_paths = platform_paths | {actor.get_path_name() for actor in signs}
    for actor in actors:
        if actor.get_path_name() not in expected_paths and BACKGROUND_DISPLAY_TAG in {str(tag) for tag in actor.tags}:
            raise RuntimeError(f"Unexpected {BACKGROUND_DISPLAY_TAG} on {actor.get_path_name()}")
    return platforms, signs


def check_platform_space(actors, managed):
    floor = named_actor(actors, "Review Floor")
    floor_origin, floor_extent = floor.get_actor_bounds(False)
    x, y, _ = PLATFORM_LOCATION
    half_x, half_y = (50.0 * scale for scale in PLATFORM_SCALE[:2])
    if (abs(x - floor_origin.x) + half_x > floor_extent.x
            or abs(y - floor_origin.y) + half_y > floor_extent.y):
        raise RuntimeError("The new combo platform would extend past the review floor")
    for actor in actors:
        if actor == floor or actor in managed or not isinstance(actor, unreal.StaticMeshActor):
            continue
        origin, extent = actor.get_actor_bounds(False)
        if abs(x - origin.x) < half_x + extent.x + 25.0 and abs(y - origin.y) < half_y + extent.y + 25.0:
            raise RuntimeError(f"The new combo platform site is occupied by {actor.get_actor_label()}")


def make_actor(editor, actor_class, label, tag, location):
    actor = editor.spawn_actor_from_class(actor_class, unreal.Vector(*location), unreal.Rotator())
    if not actor:
        raise RuntimeError(f"Could not place {label}")
    actor.set_actor_label(label)
    actor.set_folder_path(FOLDER)
    actor.set_editor_property("tags", [tag])
    return actor


def make_shots():
    result = []
    for eye, aim, fov in SHOTS:
        shot = unreal.Rogue10mKnuckleReviewShot()
        shot.set_editor_property("eye", unreal.Vector(*eye))
        shot.set_editor_property("aim", unreal.Vector(*aim))
        shot.set_editor_property("field_of_view", fov)
        result.append(shot)
    return result


def same_shots(shots):
    return len(shots) == len(SHOTS) and all(
        same_vector(get(shot, "eye"), eye) and same_vector(get(shot, "aim"), aim)
        and math.isclose(get(shot, "field_of_view"), fov, abs_tol=0.01)
        for shot, (eye, aim, fov) in zip(shots, SHOTS, strict=True)
    )


def check_station(station, source_stations, mesh):
    if (not same_vector(station.get_actor_location(), STATION_LOCATION)
            or str(get(station, "skill_name")) != TITLE
            or str(get(station, "skill_subtitle")) != SUBTITLE
            or list(get(station, "combo_sources")) != source_stations
            or get(station, "preview_mesh") != mesh
            or not same_vector(get(station, "preview_defender_offset"), DEFENDER_OFFSET)
            or not same_shots(get(station, "shot_views"))
            or str(station.get_folder_path()) != FOLDER):
        raise RuntimeError(f"Unexpected combo station bindings on {station.get_actor_label()}")


def check_platform(platform, mesh, material):
    component = platform.static_mesh_component
    if (not same_vector(platform.get_actor_location(), PLATFORM_LOCATION)
            or not same_vector(platform.get_actor_scale3d(), PLATFORM_SCALE)
            or get(component, "static_mesh") != mesh or component.get_material(0) != material
            or str(platform.get_folder_path()) != FOLDER):
        raise RuntimeError("The existing combo platform bindings do not match the requested stage")


def apply():
    review, level, skills, _, names, actors_by_name = BOXING["load_review_scope"]()
    station_class = unreal.load_class(None, STATION_CLASS)
    if not station_class:
        raise RuntimeError(f"Build the editor before creating {STATION_CLASS}")
    sources = [actors_by_name[name] for name in names]
    mesh = get(sources[0], "preview_mesh")
    defender = get(sources[0], "preview_defender_mesh")
    source_component = get(sources[0], "preview_mesh_component")
    if not mesh or not defender or any(
        get(station, "preview_mesh") != mesh or get(station, "preview_defender_mesh") != defender
        or get(station, "range_attack_data") != skill or not get(station, "phase_cues")
        or get(station, "preview_animation") != get(skill, "attack_montage")
        for station, skill in zip(sources, skills, strict=True)
    ):
        raise RuntimeError("The saved Jab, Cross and Flurry stations are not valid combo sources")

    editor = review.actors
    level_actors = editor.get_all_level_actors()
    background_platforms, background_signs = find_background_displays(level_actors, review.station_class)
    static_class = unreal.StaticMeshActor.static_class()
    station = tagged_actor(level_actors, STATION_TAG, station_class)
    platform = tagged_actor(level_actors, PLATFORM_TAG, static_class)
    plate_source = named_actor(level_actors, f"{names[0]} Platform").static_mesh_component
    plate_mesh = get(plate_source, "static_mesh")
    plate_material = plate_source.get_material(0)
    if not plate_mesh or not plate_material:
        raise RuntimeError("Missing the source Knuckle platform mesh or material")

    weapons = []
    for hand in ("hand_l", "hand_r"):
        sources_for_hand = [actor for actor in level_actors if isinstance(actor, unreal.StaticMeshActor)
                            and actor.get_attach_parent_actor() == sources[0]
                            and str(actor.get_attach_parent_socket_name()) == hand]
        if len(sources_for_hand) != 1 or source_component.get_bone_index(hand) < 0:
            raise RuntimeError(f"Missing the source Knuckle attachment on {hand}")
        source_weapon = sources_for_hand[0].static_mesh_component
        tag = f"KnuckleComboReviewWeapon_{hand}"
        weapons.append((hand, tag, source_weapon, tagged_actor(level_actors, tag, static_class)))

    check_platform_space(level_actors, [station, platform, *(row[3] for row in weapons)])
    if station:
        check_station(station, sources, mesh)
    if platform:
        check_platform(platform, plate_mesh, plate_material)
    for hand, _, source_weapon, weapon in weapons:
        if weapon and (weapon.get_attach_parent_actor() != station
                       or str(weapon.get_attach_parent_socket_name()) != hand
                       or get(weapon.static_mesh_component, "static_mesh") != get(source_weapon, "static_mesh")):
            raise RuntimeError(f"The existing combo attachment on {hand} does not match its source")

    placed = []
    if not station:
        shots = make_shots()
        station = make_actor(editor, station_class, TITLE, STATION_TAG, STATION_LOCATION)
        station.set_editor_properties({
            "skill_name": TITLE, "skill_subtitle": SUBTITLE, "combo_sources": sources,
            "shot_views": shots, "preview_mesh": mesh,
            "preview_defender_offset": unreal.Vector(*DEFENDER_OFFSET),
        })
        body = get(station, "preview_mesh_component")
        body.set_skeletal_mesh_asset(mesh)
        body.set_relative_rotation(get(source_component, "relative_rotation"), False, True)
        placed.append(station.get_name())
    check_station(station, sources, mesh)

    if not platform:
        platform = make_actor(editor, static_class, f"{TITLE} Platform", PLATFORM_TAG, PLATFORM_LOCATION)
        platform.static_mesh_component.set_static_mesh(plate_mesh)
        platform.static_mesh_component.set_material(0, plate_material)
        platform.set_actor_scale3d(unreal.Vector(*PLATFORM_SCALE))
        placed.append(platform.get_name())
    check_platform(platform, plate_mesh, plate_material)

    body = get(station, "preview_mesh_component")
    attachments = []
    for hand, tag, source_weapon, weapon in weapons:
        if not weapon:
            weapon = make_actor(editor, static_class, f"{TITLE} [{hand}]", tag, STATION_LOCATION)
            component = weapon.static_mesh_component
            component.set_mobility(unreal.ComponentMobility.MOVABLE)
            component.set_static_mesh(get(source_weapon, "static_mesh"))
            component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            for index in range(source_weapon.get_num_materials()):
                component.set_material(index, source_weapon.get_material(index))
            snap = unreal.AttachmentRule.SNAP_TO_TARGET
            if not weapon.attach_to_component(body, hand, snap, snap, snap, False):
                raise RuntimeError(f"Could not attach the combo weapon to {hand}")
            placed.append(weapon.get_name())
        attachments.append({"actor": weapon.get_name(), "socket": hand,
                            "mesh": get(source_weapon, "static_mesh").get_path_name()})

    newly_tagged = 0
    for actor in (*background_platforms, *background_signs):
        tags = list(actor.tags)
        if BACKGROUND_DISPLAY_TAG not in {str(tag) for tag in tags}:
            actor.set_editor_property("tags", [*tags, BACKGROUND_DISPLAY_TAG])
            if [str(tag) for tag in actor.tags] != [*(str(tag) for tag in tags), BACKGROUND_DISPLAY_TAG]:
                raise RuntimeError(f"Could not preserve and add tags on {actor.get_path_name()}")
            newly_tagged += 1

    map_changed = bool(placed or newly_tagged)
    if map_changed and not review.levels.save_current_level():
        raise RuntimeError(f"Could not save {level}")
    receipt = Path(unreal.Paths.project_saved_dir()).resolve() / "KnuckleComboReview" / "stage.json"
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(json.dumps({
        "map": level, "folder": FOLDER, "station": station.get_name(), "station_tag": STATION_TAG,
        "location_cm": STATION_LOCATION, "defender_offset_cm": DEFENDER_OFFSET,
        "attacker_mesh": mesh.get_path_name(), "defender_mesh": defender.get_path_name(),
        "sources": [{"name": name, "actor": source.get_name(), "attack_data": skill.get_path_name(),
                     "montage": get(source, "preview_animation").get_path_name()}
                    for name, source, skill in zip(names, sources, skills, strict=True)],
        "shots": [{"eye_cm": eye, "aim_cm": aim, "field_of_view": fov} for eye, aim, fov in SHOTS],
        "platform": {"actor": platform.get_name(), "location_cm": PLATFORM_LOCATION, "scale": PLATFORM_SCALE,
                     "mesh": plate_mesh.get_path_name(), "material": plate_material.get_path_name()},
        "attachments": attachments, "placed_actors": placed, "map_saved": map_changed,
        "background_display": {"tag": BACKGROUND_DISPLAY_TAG, "matched_platforms": len(background_platforms),
                               "matched_signs": len(background_signs), "newly_tagged": newly_tagged},
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_COMBO_REVIEW_AUTHORED placed={len(placed)} background_platforms={len(background_platforms)} "
               f"background_signs={len(background_signs)} newly_tagged={newly_tagged} report={receipt}")
    return receipt


if __name__ == "__main__":
    apply()

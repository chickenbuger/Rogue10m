"""Author or validate the saved SkillReview level with currently applied skills."""

import json
import math
from pathlib import Path
import runpy

import unreal


HERE = Path(__file__).resolve().parent
CATALOG = runpy.run_path(str(HERE / "SkillReviewCatalog.py"))
VFX_REVIEW = runpy.run_path(str(HERE / "CreateVFXReview.py"))
asset = VFX_REVIEW["asset"]
LEVEL = "/Game/Rogue10m/Maps/Preview/SkillReview"
STATION_CLASS = "/Script/Rogue10m.Rogue10mSkillReviewStation"
MOTION = "/Game/DataAsset/Character/Animation/DA_CommonCharacterMotion"
MOBILITY = {
    "C.DoubleJump": ("/Game/Rogue10m/Animation/Common/Airborne/A_CommonSecondJumpImpulse", "double_jump"),
    "C.Roll": ("/Game/Rogue10m/Animation/Common/Evade/A_CommonShoulderRoll", "dodge"),
}
WEAPONS = {
    "Knuckle": ("Knuckle", "/Game/Weapons/Starter20261110/SM_StarterKnuckle"),
    "Greatsword": ("GreatSword", "/Game/Weapons/Starter20261110/SM_StarterGreatSword"),
    "Staff": ("Staff", "/Game/Weapons/Staff20261110/SM_BattleWizardStaff01"),
}
GROUP_PRIORITY = ("Knuckle", "Greatsword", "Common", "Unarmed", "Staff", "Bow")
PHASE_NAMES = {"Cast": "시전", "Charge": "차징", "Launch": "방출", "Impact": "타격", "Motion": "동작"}
REPORT = Path(unreal.Paths.project_saved_dir()) / "SkillReview" / "stations.json"
BOXING_CONTACT_TAG = "Rogue10m.BoxingReviewContacts"
RANGE_SHAPES = {
    unreal.Rogue10mAttackShape.LINEAR_BOX: "linear-box",
    unreal.Rogue10mAttackShape.ARC: "arc",
    unreal.Rogue10mAttackShape.CIRCLE: "circle",
    unreal.Rogue10mAttackShape.PROJECTILE: "projectile",
}


def get(obj, name):
    return obj.get_editor_property(name)


def object_path(obj):
    return obj.get_path_name() if obj else None


def cue(system, phase, delay, scale, duration, *, offset=None, rotation=None, socket="None", dilation=1.0):
    result = unreal.Rogue10mSkillReviewCue()
    for name, value in {
        "phase": phase, "system": system, "delay": delay, "duration": duration,
        "scale": unreal.Vector(scale, scale, scale),
        "offset": offset or unreal.Vector(), "rotation": rotation or unreal.Rotator(),
        "socket": socket, "time_dilation": dilation,
    }.items():
        result.set_editor_property(name, value)
    return result


def cast_or_charge(data, kind, effect, delay, duration):
    cast = kind == "Cast"
    offset = get(data, "third_person_cast_effect_offset") if cast else unreal.Vector()
    rotation = get(data, "third_person_cast_effect_rotation") if cast else unreal.Rotator()
    scale = max(0.01, float(get(data, f"{kind.lower()}_effect_scale")))
    dilation = float(get(data, "attack_effect_time_dilation"))
    result = [cue(effect, kind, delay, scale, duration, offset=offset, rotation=rotation,
                  socket=get(data, "effect_attach_socket"), dilation=dilation)]
    if get(data, "spawn_effect_on_off_hand"):
        result.append(cue(effect, f"{kind}OffHand", delay, scale, duration, offset=offset,
                          rotation=rotation, socket=get(data, "off_hand_effect_attach_socket"),
                          dilation=dilation))
    return result


def attack_cues(row, data, animation_rate):
    if not get(data, "enable_attack_effects"):
        return [], "niagara_disabled_in_attack_data"
    result = []
    charge = get(data, "charge_effect")
    slot = unreal.Rogue10mAttackInputSlot.CHARGED_SPECIAL
    if charge and row["group"] != "Unarmed" and data.is_allowed_in_loadout_slot(slot):
        result.extend(cast_or_charge(data, "Charge", charge, -0.68, 0.68))
    cast = get(data, "cast_effect") or get(data, "attack_effect")
    if isinstance(cast, unreal.NiagaraSystem):
        result.extend(cast_or_charge(data, "Cast", cast, 0.0, float(get(data, "cast_effect_emission_duration"))))
    impact = get(data, "impact_effect")
    if impact:
        contacts = list(get(data, "authored_contact_times"))
        if contacts:
            times = [float(contact) / animation_rate for contact in contacts]
        else:
            delay = float(get(data, "hit_start_delay_seconds")) / max(0.01, float(get(data, "animation_play_rate")))
            interval = max(0.01, float(get(data, "hit_interval")))
            times = [delay + index * interval for index in range(max(1, int(get(data, "hit_count"))))]
            final_interval = float(get(data, "final_hit_interval"))
            if len(times) > 1 and final_interval > 0.0:
                times[-1] = times[-2] + max(0.01, final_interval)
        montage = get(data, "attack_montage")
        boxing_tag = unreal.EditorAssetLibrary.get_metadata_tag(montage, BOXING_CONTACT_TAG) if montage else ""
        boxing_contacts = json.loads(boxing_tag) if boxing_tag else []
        launch = get(data, "contact_launch_effect") if boxing_contacts else None
        finisher_launch = get(data, "final_contact_launch_effect") if launch and len(times) > 1 else None
        if boxing_contacts and len(boxing_contacts) != len(times):
            raise RuntimeError(f"Contact sample count differs for {row['name']}")
        for index, delay in enumerate(times):
            if boxing_contacts:
                sample = boxing_contacts[index]
                if abs(float(sample["delay_seconds"]) - delay) > 0.002:
                    raise RuntimeError(f"Contact sample timing differs for {row['name']}")
                offset = unreal.Vector(*sample["offset_cm"])
            else:
                offset = unreal.Vector(-140.0, 0.0, 82.0)
            suffix = "" if index == 0 else f"{index + 1:02d}"
            # The review mannequin faces -X, while the volume Niagara systems face +X locally.
            facing = unreal.Rotator(yaw=180.0)
            launch_system = (finisher_launch or launch) if index == len(times) - 1 else launch
            if launch_system:
                result.append(cue(launch_system, "Launch" + suffix, delay,
                                  max(0.01, float(get(data, "contact_launch_effect_scale"))),
                                  float(get(data, "contact_launch_effect_emission_duration")),
                                  offset=offset, rotation=facing,
                                  dilation=float(get(data, "attack_effect_time_dilation"))))
            result.append(cue(impact, "Impact" + suffix, delay,
                              max(0.01, float(get(data, "impact_effect_scale"))),
                              float(get(data, "impact_effect_emission_duration")),
                              offset=offset, rotation=facing,
                              dilation=float(get(data, "attack_effect_time_dilation"))))
    return result, None if result else "no_active_niagara_binding"


def attack_preview(row):
    data = row["attack"]
    clip = get(data, "attack_montage")
    speed = max(0.01, float(get(data, "animation_play_rate")))
    rate = speed * max(0.01, float(get(clip, "rate_scale"))) if clip else speed
    effects, absence = attack_cues(row, data, rate)
    procedural = (row["group"] in ("Knuckle", "Greatsword") and clip is not None
                  and get(data, "enable_melee_readability_vfx")
                  and get(data, "attack_shape") != unreal.Rogue10mAttackShape.PROJECTILE)
    return {**row, "clip": clip, "speed": speed, "effective_rate": rate, "cues": effects,
            "absence": absence, "procedural": bool(procedural)}


def mobility_previews():
    motion = asset(MOTION)
    rows = CATALOG["collect_common_abilities"]()
    if {row["id"] for row in rows} != set(MOBILITY):
        raise RuntimeError("Current Common movement ability names could not be resolved")
    for row in rows:
        path, prefix = MOBILITY[row["id"]]
        clip = asset(path, unreal.AnimSequence)
        effect = get(motion, f"{prefix}_effect") if get(motion, "enable_motion_effects") else None
        effects = [cue(effect, "Motion", 0.0, max(0.01, float(get(motion, f"{prefix}_effect_scale"))),
                       float(get(motion, f"{prefix}_effect_emission_duration")),
                       offset=unreal.Vector(0.0, 0.0, 5.0) + get(motion, "ground_effect_offset"))] if effect else []
        yield {**row, "clip": clip, "speed": 1.0, "effective_rate": float(get(clip, "rate_scale")),
               "cues": effects, "absence": None if effects else "no_active_motion_niagara",
               "procedural": False, "availability": "common_unlock", "binding": "movement"}


def collect_previews():
    rows = [attack_preview(row) for row in CATALOG["collect_skills"]()] + list(mobility_previews())
    groups = dict.fromkeys([*GROUP_PRIORITY, *(row["group"] for row in rows)])
    for group in groups:
        group_rows = [row for row in rows if row["group"] == group]
        if group_rows:
            yield group, group_rows


def format_card(row):
    effects = [str(get(entry, "phase")) for entry in row["cues"]]
    phrases = [label for phase, label in PHASE_NAMES.items() if any(x.startswith(phase) for x in effects)]
    if row["procedural"] and not phrases:
        phrases.append("전투 연동 VFX")
    if not phrases:
        phrases.append("VFX 미연결")
    if not row["clip"]:
        phrases.append("애니메이션 미연결")
    return " · ".join(phrases)


def range_contact_seconds(row, data, shape):
    authored = list(get(data, "authored_contact_times"))
    if authored:
        return [float(contact) / row["effective_rate"] for contact in authored]

    first = max(0.0, float(get(data, "hit_start_delay_seconds"))) / row["speed"]
    if get(data, "hit_mode") == unreal.Rogue10mAttackHitMode.SINGLE:
        return [first]

    count = max(1, min(64, int(get(data, "hit_count"))))
    interval = max(0.01, float(get(data, "hit_interval")))
    times = [first + index * interval for index in range(count)]
    final_interval = float(get(data, "final_hit_interval"))
    if len(times) > 1 and final_interval > 0.0 and row["clip"] and shape != "projectile":
        times[-1] = times[-2] + max(0.01, final_interval)
    return times


def range_inventory(row, data):
    if not data:
        return {"range_attack_data": None, "range_shape": None, "range_base": None,
                "range_contact_seconds": [], "range_query_seconds": [], "range_movement": None}

    shape = RANGE_SHAPES[get(data, "attack_shape")]
    reach = float(get(data, "attack_range"))
    if not math.isfinite(reach) or reach <= 0.0:
        raise RuntimeError(f"Invalid base attack reach for {row['name']}: {reach}")
    base = {"reach_cm": reach}
    if shape == "linear-box":
        base["width_cm"] = 2.0 * float(get(data, "box_half_width"))
        base["height_cm"] = 2.0 * float(get(data, "box_half_height"))
    elif shape == "arc":
        base["arc_angle_degrees"] = max(1.0, min(180.0, float(get(data, "arc_angle_degrees"))))
    elif shape == "circle":
        base["circle_forward_offset_cm"] = float(get(data, "circle_forward_offset"))
    else:
        diameter = 2.0 * float(get(data, "attack_trace_radius"))
        base.update(width_cm=diameter, height_cm=diameter)
    if not all(math.isfinite(value) for value in base.values()):
        raise RuntimeError(f"Invalid base attack geometry for {row['name']}: {base}")

    distance = float(get(data, "grounded_combo_step_distance"))
    fraction = float(get(data, "grounded_combo_step_duration_fraction"))
    hit_delay = float(get(data, "hit_start_delay_seconds"))
    step = None
    if (shape == "linear-box" and 0.0 < distance <= 60.0 and 0.20 <= fraction <= 1.0
            and math.isfinite(hit_delay) and hit_delay > 0.0):
        step = {"distance_cm": distance, "duration_fraction": fraction}
    if get(data, "advance_before_hit") and not get(data, "authored_contact_times"):
        step = {"distance_cm": float(get(data, "advance_distance")), "duration_fraction": None}
    contacts = range_contact_seconds(row, data, shape)
    if not all(math.isfinite(seconds) and seconds >= 0.0 for seconds in contacts):
        raise RuntimeError(f"Invalid attack contact times for {row['name']}: {contacts}")
    queries = contacts[:1] if get(data, "hit_mode") == unreal.Rogue10mAttackHitMode.MULTI_HIT else contacts
    return {"range_attack_data": object_path(data), "range_shape": shape, "range_base": base,
            "range_contact_seconds": contacts, "range_query_seconds": queries, "range_movement": step}


class SkillReviewLevel(VFX_REVIEW["ReviewLevel"]):
    outliner_root = "Skill Review"

    def __init__(self):
        super().__init__()
        self.station_class = unreal.load_class(None, STATION_CLASS)
        if not self.station_class:
            raise RuntimeError(f"Build the editor before authoring: {STATION_CLASS}")

    def add_skill(self, row, x, y, index):
        group = row["group"]
        station = self.spawn(self.station_class, row["name"], group, x, y, 15.0)
        self.apply_presentation(station, row)
        station.set_editor_property("initial_delay", 0.35 + (index % 7) * 0.10)
        if group in self.weapons:
            family, weapon_mesh = self.weapons[group]
            self.add_weapon(station, group, family, weapon_mesh)
        self.platform(f"{row['name']} Platform", group, x, y, 1.0, (3.85, 3.9, 0.24), self.platform_material)

    def apply_presentation(self, station, row):
        clip = row["clip"]
        preview_mesh = self.preferred if not clip else VFX_REVIEW["matching_mesh"](clip, self.preferred)
        delay = max((float(get(entry, "delay")) for entry in row["cues"]), default=0.0)
        lead = max((max(0.0, -float(get(entry, "delay"))) for entry in row["cues"]), default=0.0)
        motion_time = clip.get_play_length() / max(0.01, row["effective_rate"]) if clip else 0.0
        for name, value in {
            "skill_name": row["name"], "skill_subtitle": format_card(row), "phase_cues": row["cues"],
            "range_attack_data": row.get("attack"),
            "preview_mesh": preview_mesh, "preview_animation": clip, "animation_play_rate": row["speed"],
            "cycle_interval": max(3.05, lead + max(delay + 0.35, motion_time) + 0.70),
        }.items():
            station.set_editor_property(name, value)
        component = get(station, "preview_mesh_component")
        component.set_skeletal_mesh_asset(preview_mesh)
        component.set_relative_rotation(unreal.Rotator(yaw=90.0), False, True)

    def build(self, groups):
        self.cube = asset("/Engine/BasicShapes/Cube", unreal.StaticMesh)
        self.platform_material = asset(VFX_REVIEW["FLOOR_MATERIAL"], unreal.MaterialInterface)
        self.preferred = asset(VFX_REVIEW["MANNY"], unreal.SkeletalMesh)
        self.weapons = {group: (family, asset(path, unreal.StaticMesh)) for group, (family, path) in WEAPONS.items()}
        if not self.levels.new_level(LEVEL, False):
            raise RuntimeError(f"Could not create {LEVEL}")
        world = self.editor.get_editor_world()
        world.get_world_settings().set_editor_property("default_game_mode", unreal.GameModeBase.static_class())
        stage = "Stage"
        self.spawn(unreal.PlayerStart, "Skill Review Entrance", stage, -695.0, 0.0, 180.0)
        eye = unreal.Vector(-850.0, 0.0, 340.0)
        rotation = unreal.MathLibrary.find_look_at_rotation(eye, unreal.Vector(560.0, 0.0, 142.0))
        camera = self.spawn(unreal.CameraActor, "Skill Review Overview", stage, eye.x, eye.y, eye.z, rotation)
        camera.get_component_by_class(unreal.CameraComponent).set_field_of_view(62.0)
        for label, power, yaw in (("Key Light", 3.8, -42.0), ("Fill Light", 1.25, 156.0)):
            light = self.spawn(unreal.DirectionalLight, label, stage, 0, 0, 0, unreal.Rotator(pitch=-42, yaw=yaw))
            lighting = light.get_component_by_class(unreal.DirectionalLightComponent)
            lighting.set_intensity(power)
            if label == "Key Light":
                lighting.set_forward_shading_priority(1)
        self.text("ROGUE10M  /  SKILL REVIEW", stage, 690.0, 0.0, 430.0, 54.0, VFX_REVIEW["GOLD"])
        self.text("Play to review   |   WASD + mouse to move   |   Outliner: select a skill and press F",
                  stage, 690.0, 0.0, 365.0, 22.0, VFX_REVIEW["WHITE"])
        x_start = 550.0
        for group_index, (group, rows) in enumerate(groups):
            lane = group_index % 3
            y_center = (0.0, -2450.0, 2450.0)[lane]
            if lane == 0 and group_index:
                x_start += max(((len(past) + 2) // 3) * 660.0 for _, past in groups[group_index - 3:group_index]) + 1050.0
            sign_y = y_center - 600.0 if group_index == 0 else y_center
            self.text(group.upper(), group, x_start - 90.0, sign_y, 275.0, 37.0, VFX_REVIEW["BLUE"])
            for index, row in enumerate(rows):
                layer, column = divmod(index, 3)
                columns = min(3, len(rows) - layer * 3)
                self.add_skill(row, x_start + layer * 660.0,
                               y_center + (column - (columns - 1) / 2.0) * 470.0, index + group_index)
        floor_end = x_start + max(((len(rows) + 2) // 3) * 660.0 for _, rows in groups[-3:]) + 450.0
        self.platform("Review Floor", stage, (floor_end - 1400.0) / 2.0, 0.0, -48.0,
                      ((floor_end + 1400.0) / 100.0, 76.0, 0.96))
        self.editor.set_level_viewport_camera_info(eye, rotation)
        if not self.levels.save_current_level():
            raise RuntimeError(f"Could not save {LEVEL}")

    def validate(self, groups, *, sync_ranges=False):
        world = self.editor.get_editor_world()
        if world.get_path_name().split(".")[0] != LEVEL and not self.levels.load_level(LEVEL):
            raise RuntimeError(f"Could not load {LEVEL}")
        actors = {}
        for actor in self.actors.get_all_level_actors():
            if actor.get_class() == self.station_class:
                key = (str(actor.get_folder_path()).partition("/")[2], str(get(actor, "skill_name")),
                       object_path(get(actor, "preview_animation")))
                actors.setdefault(key, []).append(actor)
        output = []
        range_updates = []
        for group, rows in groups:
            for row in rows:
                key = group, row["name"], object_path(row["clip"])
                matches = actors.get(key)
                if not matches:
                    raise RuntimeError(f"Saved station missing for {group} / {row['name']}")
                actor = matches.pop(0)
                effects = [{"phase": str(get(entry, "phase")), "asset": object_path(get(entry, "system")),
                            "delay_seconds": float(get(entry, "delay"))} for entry in get(actor, "phase_cues")]
                expected = [(str(get(entry, "phase")), object_path(get(entry, "system")), float(get(entry, "delay")))
                            for entry in row["cues"]]
                if [(entry["phase"], entry["asset"], entry["delay_seconds"]) for entry in effects] != expected:
                    raise RuntimeError(f"Saved effects differ for {group} / {row['name']}")
                range_data = row.get("attack")
                if get(actor, "range_attack_data") != range_data:
                    if not sync_ranges:
                        raise RuntimeError(f"Saved range source differs for {group} / {row['name']}")
                    range_updates.append((actor, range_data))
                output.append({"id": f"{group}/{row['id']}", "name": row["name"], "actor": actor.get_name(),
                               "group": group, "source": row["source"], "availability": row["availability"],
                               "binding": row["binding"], "attack_data": object_path(row.get("attack")),
                               **range_inventory(row, range_data),
                               "animation": key[2], "animation_rate": row["speed"], "effects": effects,
                               "absence": row["absence"], "procedural_in_combat": row["procedural"]})
        if any(actors.values()) or len({row["id"] for row in output}) != len(output):
            raise RuntimeError("Unexpected or duplicate saved stations")
        for actor, data in range_updates:
            actor.set_editor_property("range_attack_data", data)
            if get(actor, "range_attack_data") != data:
                raise RuntimeError(f"Could not bind range source on {actor.get_name()}")
        if range_updates and not self.levels.save_current_level():
            raise RuntimeError(f"Could not save range bindings in {LEVEL}")
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps({"map": LEVEL, "stations": output}, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
        unreal.log(f"SKILL_REVIEW_SAVED stations={len(output)} cues={sum(len(row['effects']) for row in output)}")


def sync_saved_ranges():
    SkillReviewLevel().validate(list(collect_previews()), sync_ranges=True)


def main():
    groups = list(collect_previews())
    level = SkillReviewLevel()
    if not unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        level.build(groups)
    level.validate(groups)


if __name__ == "__main__":
    main()

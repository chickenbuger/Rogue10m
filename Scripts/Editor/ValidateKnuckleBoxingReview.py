"""Check both volumetric phases and capture the Knuckle primary skills in SkillReview."""

import json
import math
import os
from pathlib import Path
import runpy
import struct
import time
import traceback

import unreal


REVIEW = runpy.run_path(str(Path(__file__).with_name("ValidateSkillReview.py")))
ENERGY = runpy.run_path(str(Path(__file__).with_name("ApplyKnuckleEnergyReview.py")))
LEVEL = REVIEW["LEVEL"]
STATION_CLASS = REVIEW["STATION_CLASS"]
OVERVIEW = REVIEW["OVERVIEW"]
WIDTH, HEIGHT = REVIEW["WIDTH"], REVIEW["HEIGHT"]
require = REVIEW["require"]
asset_path = REVIEW["asset_path"]
SKILL_PREFIX = "/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary"
MONTAGE_PREFIX = "/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/AM_KnuckleBoxing_"
VFX_ROOT = "/Game/Rogue10m/VFX/Character/Combat/Knuckle"
LAUNCH = f"{VFX_ROOT}/NS_KnuckleEnergy_Launch"
IMPACT = f"{VFX_ROOT}/NS_KnuckleEnergy_Impact"
PHASES = ("Launch", "Impact")
HANDS = {1: ("l",), 2: ("r",), 3: ("l", "r", "l", "r", "l", "r")}
PHASE_SECONDS = 0.09
ANCHOR_CM = 24.0
RUNTIME_PALM_CM = 34.0


def prop(obj, name):
    return obj.get_editor_property(name)


def coords(vector):
    return [float(vector.x), float(vector.y), float(vector.z)]


def saved_timing(skill, montage, expected_hits):
    data_rate = float(prop(skill, "animation_play_rate"))
    montage_rate = float(prop(montage, "rate_scale"))
    effective_rate = data_rate * montage_rate
    require(effective_rate > 0, f"Invalid play rate for {asset_path(skill)}")
    authored = [float(value) for value in prop(skill, "authored_contact_times")]
    if authored:
        times = [(value, value / effective_rate) for value in authored]
    else:
        first = float(prop(skill, "hit_start_delay_seconds")) / data_rate
        interval = max(0.01, float(prop(skill, "hit_interval")))
        delays = [first + index * interval for index in range(expected_hits)]
        final_interval = float(prop(skill, "final_hit_interval"))
        if len(delays) > 1 and final_interval > 0.0:
            delays[-1] = delays[-2] + max(0.01, final_interval)
        times = [(delay * effective_rate, delay) for delay in delays]
    require(len(times) == expected_hits and all(0 < marker < montage.get_play_length() for marker, _ in times),
            f"The contact schedule falls outside {asset_path(montage)}")
    return times, effective_rate


def montage_segments(montage):
    tracks = prop(montage, "slot_anim_tracks")
    require(len(tracks) == 1, f"Expected one boxing slot in {asset_path(montage)}")
    result = []
    for segment in prop(prop(tracks[0], "anim_track"), "anim_segments"):
        sequence = prop(segment, "anim_reference")
        require(isinstance(sequence, unreal.AnimSequence), "Boxing montage segment is not a sequence")
        start = float(prop(segment, "anim_start_time"))
        end = float(prop(segment, "anim_end_time"))
        position = float(prop(segment, "start_pos"))
        rate = float(prop(segment, "anim_play_rate")) * float(prop(sequence, "rate_scale"))
        require(end > start and rate > 0 and int(prop(segment, "looping_count")) == 1,
                f"Unsupported looping or reversed boxing segment in {asset_path(montage)}")
        result.append((sequence, start, end, position, rate))
    return result


def pose_location(pose, name):
    return unreal.AnimPoseExtensions.get_bone_pose(pose, name, unreal.AnimPoseSpaces.WORLD).translation


def source_contact(segments, options, time_seconds, side, relative_mesh):
    matches = [(seq, first, last, start, rate) for seq, first, last, start, rate in segments
               if start <= time_seconds < start + (last - first) / rate + 1e-5]
    require(matches, f"No boxing segment at montage {time_seconds:.6f}s")
    sequence, first, last, start, rate = matches[-1]
    source_seconds = min(last, first + (time_seconds - start) * rate)
    pose = unreal.AnimPoseExtensions.get_anim_pose_at_time(sequence, source_seconds, options)
    wrist = pose_location(pose, f"hand_{side}")
    palm = (wrist + pose_location(pose, f"middle_01_{side}")) * 0.5
    shoulder = pose_location(pose, f"upperarm_{side}")
    return {"sequence": asset_path(sequence), "sequence_seconds": source_seconds,
            "forward_reach_cm": float(palm.y - shoulder.y), "palm_source_component_cm": coords(palm),
            "palm_station_local_cm": coords(unreal.MathLibrary.transform_location(relative_mesh, palm))}


def verified_firings(effect):
    return {entry["count"]: entry["cue_at_seconds"] for entry in effect["pie_firings"]
            if entry["count"] > 1 and abs(entry["phase_error_seconds"]) <= PHASE_SECONDS
            and entry["sample_delay_seconds"] <= 0.12 and entry["anchor_world_error_cm"] <= 0.5
            and entry["anchor_to_pie_palm_cm"] <= RUNTIME_PALM_CM and entry["active_observed"]}


class KnuckleBoxingReview:
    def __init__(self, output, manifest):
        self.output = output
        self.manifest = manifest
        self.editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        self.levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.station_class = unreal.load_class(None, STATION_CLASS)
        self.handle = None
        self.pie_requested = False
        self.world = None
        self.capture_task = None
        self.last_capture_complete = None
        self.capture_time_dilation = None
        self.capture_release_at = None
        self.capture_strike = os.environ.get("ROGUE_KNUCKLE_STRIKE_CAPTURE") == "1"
        self.capture_wuxia = self.capture_strike or os.environ.get("ROGUE_KNUCKLE_WUXIA_CAPTURE") == "1"
        self.screenshot_stages = ["ready", "contact", "airborne", "recovery"]
        if self.capture_wuxia:
            self.screenshot_stages.append("flurry")
        self.deadline = time.monotonic() + 115.0
        self.report = {"map": LEVEL, "scope": "saved SkillReview PIE using current attack Data Assets",
                       "input": "programmatic Play in Editor and staged camera", "stations": {}, "screenshots": {}}

    def start(self):
        require(self.station_class, f"Cannot find {STATION_CLASS}")
        require(not self.levels.is_in_play_in_editor(), "End any existing PIE before the boxing check")
        require(not unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages(), "Save the map before QA")
        world = self.editor.get_editor_world()
        if not world or world.get_path_name().split(".")[0] != LEVEL:
            require(self.levels.load_level(LEVEL), f"Cannot open {LEVEL}")
        inventory = json.loads(self.manifest.read_text(encoding="utf-8"))
        require(inventory["map"] == LEVEL, "Unexpected SkillReview manifest level")
        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        stations = {actor.get_name(): actor for actor in actors.get_all_level_actors()
                    if actor.get_class() == self.station_class}
        for index, hands in HANDS.items():
            skill_name = f"DA_Attack_Knuckle_Primary{index:02d}"
            matches = [row for row in inventory["stations"] if row["id"] == f"Knuckle/{skill_name}"]
            require(len(matches) == 1, f"Missing current SkillReview station for {skill_name}")
            expected = matches[0]
            actor = stations[expected["actor"]]
            row = REVIEW["check_station"](actor, expected)
            skill = unreal.load_asset(f"{SKILL_PREFIX}{index:02d}")
            require(skill, f"Cannot load applied AttackSkillData {skill_name}")
            montage = prop(skill, "attack_montage")
            require(montage and asset_path(montage).startswith(MONTAGE_PREFIX),
                    f"{skill_name} still references the previous montage: {asset_path(montage)}")
            require(asset_path(montage) == row["animation"], f"SkillReview is stale for {skill_name}")
            require(int(prop(skill, "hit_count")) == len(hands), f"Unexpected hit count for {skill_name}")
            timing, effective_rate = saved_timing(skill, montage, len(hands))
            cues = prop(actor, "phase_cues")
            launch = prop(skill, "contact_launch_effect")
            finisher_launch = prop(skill, "final_contact_launch_effect")
            impact = prop(skill, "impact_effect")
            expected_launch, expected_impact = ENERGY["target_effect_paths"](index - 1)
            require(launch and asset_path(launch).split(".")[0] == expected_launch,
                    f"{skill_name} is not using the volume launch asset")
            if index == 3:
                require(finisher_launch and asset_path(finisher_launch).split(".", 1)[0] == ENERGY["FLURRY_FINISHER_LAUNCH"],
                        f"{skill_name} is missing its dedicated finisher release")
            else:
                require(not finisher_launch, f"{skill_name} gained an unrelated finisher release")
            require(impact and asset_path(impact).split(".")[0] == expected_impact,
                    f"{skill_name} is not using the volume impact asset")
            require(bool(prop(skill, "alternate_contact_launch_hands")) == (index == 3),
                    f"Unexpected alternate-hand policy in {skill_name}")
            tuning = ((float(prop(skill, "contact_launch_effect_scale")),
                       float(prop(skill, "contact_launch_effect_emission_duration"))),
                      (float(prop(skill, "impact_effect_scale")),
                       float(prop(skill, "impact_effect_emission_duration"))))
            require(len(cues) == len(hands) * len(PHASES), f"{skill_name} has an incomplete effect pair")
            mesh = prop(actor, "preview_mesh_component")
            options = unreal.AnimPoseEvaluationOptions()
            options.set_editor_property("optional_skeletal_mesh", prop(actor, "preview_mesh"))
            options.set_editor_property("evaluation_type", unreal.AnimDataEvalType.RAW)
            options.set_editor_property("incorporate_root_motion_into_pose", True)
            options.set_editor_property("extract_root_motion", False)
            segments = montage_segments(montage)
            contacts = []
            for pulse, ((montage_time, world_delay), hand) in enumerate(zip(timing, hands)):
                source = source_contact(segments, options, montage_time, hand, mesh.get_relative_transform())
                pair = []
                require(source["forward_reach_cm"] > 12, f"Hand reach changed at {skill_name} pulse {pulse + 1}")
                pulse_launch = finisher_launch if index == 3 and pulse == len(hands) - 1 else launch
                for phase_index, (phase, system) in enumerate(zip(PHASES, (pulse_launch, impact))):
                    cue = cues[pulse * len(PHASES) + phase_index]
                    expected_name = phase + ("" if pulse == 0 else f"{pulse + 1:02d}")
                    require(str(prop(cue, "phase")) == expected_name and prop(cue, "system") == system,
                            f"Unexpected {phase} asset or phase at {skill_name} pulse {pulse + 1}")
                    require(abs(float(prop(cue, "delay")) - world_delay) < 0.004,
                            f"{phase} delay differs from applied timing at {skill_name} pulse {pulse + 1}")
                    scale, duration = tuning[phase_index]
                    require(all(abs(axis - scale) < 0.001 for axis in coords(prop(cue, "scale")))
                            and abs(float(prop(cue, "duration")) - duration) < 0.001,
                            f"{phase} tuning is stale for {skill_name} pulse {pulse + 1}")
                    require(str(prop(cue, "socket")).lower() in ("none", ""),
                            f"{phase} cue must keep its origin after the fist retracts: {skill_name}")
                    orientation = prop(cue, "rotation")
                    require(abs(orientation.pitch) < 0.01 and abs(abs(orientation.yaw) - 180) < 0.01
                            and abs(orientation.roll) < 0.01,
                            f"Volume does not face the strike direction: {skill_name} pulse {pulse + 1}")
                    offset = coords(prop(cue, "offset"))
                    distance = math.dist(offset, source["palm_station_local_cm"])
                    require(distance <= ANCHOR_CM,
                            f"{phase} anchor mismatch at {skill_name} pulse {pulse + 1}: {distance:.1f} cm")
                    pair.append({"phase": phase, "asset": asset_path(system), "scale": scale,
                                 "emission_duration_seconds": duration, "anchor_station_local_cm": offset,
                                 "anchor_to_source_palm_cm": distance, "pie_firings": []})
                require(pair[0]["anchor_station_local_cm"] == pair[1]["anchor_station_local_cm"],
                        f"The two systems do not share the authored hand sample: {skill_name} pulse {pulse + 1}")
                contacts.append({**source, "hand": f"hand_{hand}", "montage_seconds": montage_time,
                                 "cue_delay_seconds": world_delay, "effects": pair})
            self.report["stations"][actor.get_name()] = {"id": row["id"], "name": row["name"],
                "skill": asset_path(skill), "montage": asset_path(montage), "launch": asset_path(launch),
                "impact": asset_path(impact), "finisher_launch": asset_path(finisher_launch),
                "index": index, "contacts": contacts, "effective_rate": effective_rate,
                "montage_length_seconds": montage.get_play_length(), "samples": []}
            step_distance = float(prop(skill, "grounded_combo_step_distance"))
            if step_distance > 0:
                require(index in (1, 2) and prop(actor, "range_attack_data") == skill,
                        f"Step preview has an unexpected range binding on {row['id']}")
                duration = (float(prop(skill, "hit_start_delay_seconds"))
                            * float(prop(skill, "grounded_combo_step_duration_fraction"))
                            / max(0.01, float(prop(actor, "animation_play_rate"))))
                require(0 < duration < timing[0][1], f"Step preview does not finish before contact on {row['id']}")
                self.report["stations"][actor.get_name()]["preview_step"] = {
                    "distance_cm": step_distance, "duration_seconds": duration,
                    "base_mesh_location_local_cm": coords(mesh.get_relative_transform().translation),
                    "reach_cm": float(prop(skill, "attack_range")),
                    "width_cm": 2 * float(prop(skill, "box_half_width")),
                    "observed_intermediate_position": False,
                }
        self.handle = unreal.register_slate_post_tick_callback(self.tick)
        self.levels.editor_request_begin_play()
        self.pie_requested = True

    def enter_pie(self, world):
        require(world.get_name().endswith("SkillReview"), "PIE opened a different map")
        game = unreal.GameplayStatics
        controller = game.get_player_controller(world, 0)
        if not controller or not game.get_player_pawn(world, 0):
            return
        self.all_stations = {actor.get_name(): actor for actor in game.get_all_actors_of_class(world, self.station_class)
                             if actor.get_class() == self.station_class}
        self.stations = {name: self.all_stations[name] for name in self.report["stations"]}
        cameras = [actor for actor in game.get_all_actors_of_class(world, unreal.CameraActor)
                   if actor.get_actor_label() == OVERVIEW]
        require(len(cameras) == 1, "Missing persistent overview camera")
        self.world, self.controller, self.camera = world, controller, cameras[0]
        self.representative = next((actor for name, actor in self.stations.items()
                                    if self.report["stations"][name]["index"] == 2))
        controller.set_view_target_with_blend(self.camera, 0.0)

    def sample_preview_step(self, station, row, mesh):
        step = row["preview_step"]
        base = unreal.MathLibrary.transform_location(station.get_actor_transform(),
                                                     unreal.Vector(*step["base_mesh_location_local_cm"]))
        forward = station.get_actor_forward_vector() * -1.0
        displacement = mesh.get_world_location() - base
        travel = sum(a * b for a, b in zip(coords(displacement), coords(forward)))
        require(-0.1 <= travel <= step["distance_cm"] + 0.1 and (displacement - forward * travel).length() < 0.1,
                f"Preview step left its planar track on {row['id']}")
        if 0.1 < travel < step["distance_cm"] - 0.1:
            step["observed_intermediate_position"] = True
        guides = [component for component in station.get_components_by_class(unreal.ProceduralMeshComponent)
                  if component.get_name().startswith("SkillReviewAttackRange")]
        require(len(guides) == 1, f"Expected a persistent contact footprint on {row['id']}")
        center, extent, _radius = unreal.SystemLibrary.get_component_bounds(guides[0])
        expected_center = base + forward * (step["distance_cm"] + step["reach_cm"] * 0.5)
        expected_width = abs(forward.x) * step["reach_cm"] + abs(forward.y) * step["width_cm"]
        expected_depth = abs(forward.y) * step["reach_cm"] + abs(forward.x) * step["width_cm"]
        require(math.hypot(center.x - expected_center.x, center.y - expected_center.y) < 0.5
                and math.hypot(2 * extent.x - expected_width, 2 * extent.y - expected_depth) < 0.5,
                f"Contact footprint differs from the stepped position on {row['id']}")
        step.setdefault("range_center_world_cm", coords(center))
        step.setdefault("range_size_world_xy_cm", [2 * extent.x, 2 * extent.y])
        return travel, displacement

    def sample(self, now):
        for name, station in self.stations.items():
            row = self.report["stations"][name]
            mesh = prop(station, "preview_mesh_component")
            start = float(prop(station, "last_cycle_start_time"))
            position = float(mesh.get_position())
            if start <= 0:
                continue
            palms = {side: (mesh.get_socket_location(f"hand_{side}") + mesh.get_socket_location(f"middle_01_{side}")) * 0.5
                     for side in ("l", "r")}
            step = row.get("preview_step")
            travel, displacement = self.sample_preview_step(station, row, mesh) if step else (0.0, unreal.Vector())
            if len(row["samples"]) < 420:
                sample = {"world_seconds": now, "cycle_start_seconds": start,
                          "montage_seconds": position, "palm_world_cm": {side: coords(p) for side, p in palms.items()}}
                if step:
                    sample["preview_step_cm"] = travel
                    sample["ball_world_cm"] = {side: coords(mesh.get_socket_location(f"ball_{side}")) for side in ("l", "r")}
                row["samples"].append(sample)
            counts = prop(station, "cue_activation_counts")
            times = prop(station, "last_cue_activation_times")
            components = prop(station, "phase_components")
            pairs = [(contact, effect) for contact in row["contacts"] for effect in contact["effects"]]
            require(len(counts) == len(times) == len(components) == len(pairs),
                    f"Runtime cue shape differs for {row['id']}")
            for count, at, effect, (contact, planned) in zip(counts, times, components, pairs):
                firings = planned["pie_firings"]
                if not count or (firings and firings[-1]["count"] == count):
                    continue
                require(effect and asset_path(effect.get_asset()) == planned["asset"],
                        f"Wrong active {planned['phase']} cue on {row['id']}")
                phase_error = float(at) - start - contact["cue_delay_seconds"]
                effect_location = effect.get_world_location()
                expected_location = unreal.MathLibrary.transform_location(station.get_actor_transform(),
                    unreal.Vector(*planned["anchor_station_local_cm"])) + displacement
                anchor_error = (effect_location - expected_location).length()
                if step:
                    require(abs(travel - step["distance_cm"]) < 0.25 and anchor_error < 0.25,
                            f"{planned['phase']} did not fire from the stepped endpoint on {row['id']}")
                palm_distance = (effect_location - palms[contact["hand"][-1]]).length()
                facing_dot = -sum(a * b for a, b in zip(coords(effect.get_forward_vector()),
                                                        coords(station.get_actor_forward_vector())))
                require(facing_dot >= 0.999, f"{planned['phase']} faces away from the rendered strike on {row['id']}")
                firing = {"count": int(count), "cue_at_seconds": float(at), "phase_error_seconds": phase_error,
                          "sample_delay_seconds": now - at, "montage_seconds": position, "anchor_world_error_cm": anchor_error,
                          "anchor_to_pie_palm_cm": palm_distance, "forward_facing_dot": facing_dot,
                          "active_observed": bool(effect.is_active())}
                if step:
                    firing["preview_step_cm"] = travel
                firings.append(firing)

    def verified(self):
        for row in self.report["stations"].values():
            step = row.get("preview_step")
            if step and not step["observed_intermediate_position"]:
                return False
            for contact in row["contacts"]:
                launch, impact = map(verified_firings, contact["effects"])
                if sum(abs(at - impact[count]) <= 0.01 for count, at in launch.items() if count in impact) < 2:
                    return False
        return True

    def frame_station(self, station):
        self.representative = station
        for actor in self.all_stations.values():
            hidden = actor != station
            actor.set_actor_hidden_in_game(hidden)
            for attached in actor.get_attached_actors():
                attached.set_actor_hidden_in_game(hidden)
        origin = station.get_actor_location()
        eye_offset, aim_offset, fov = ((-345, -625, 205), (-155, 0, 125), 52) if self.capture_wuxia else (
            (-260, -560, 180), (-105, 0, 105), 42)
        eye = origin + unreal.Vector(*eye_offset)
        aim = origin + unreal.Vector(*aim_offset)
        rotation = unreal.MathLibrary.find_look_at_rotation(eye, aim)
        self.camera.set_actor_location_and_rotation(eye, rotation, False, True)
        self.camera.get_component_by_class(unreal.CameraComponent).set_field_of_view(fov)

    def restore_capture_time(self):
        if self.capture_time_dilation is not None:
            unreal.GameplayStatics.set_global_time_dilation(self.world, self.capture_time_dilation)
            self.capture_time_dilation = None
        self.capture_release_at = None

    def capture(self, now):
        if self.capture_release_at is not None:
            if time.monotonic() < self.capture_release_at:
                return False
            self.restore_capture_time()
        if not self.screenshot_stages:
            return self.last_capture_complete is not None and now - self.last_capture_complete >= 0.20
        stage = self.screenshot_stages[0]
        row = self.report["stations"][self.representative.get_name()]
        mesh = prop(self.representative, "preview_mesh_component")
        if self.capture_task:
            path = self.output / f"{stage}.png"
            if not self.capture_task.is_task_done() or not path.is_file():
                return False
            with path.open("rb") as file:
                header = file.read(24)
            size = struct.unpack(">II", header[16:24]) if len(header) == 24 else ()
            require(header[:8] == REVIEW["PNG_SIGNATURE"] and size == (WIDTH, HEIGHT), f"Invalid {stage} capture")
            self.report["screenshots"][stage]["complete_world_seconds"] = now
            self.screenshot_stages.pop(0)
            self.capture_task = None
            self.last_capture_complete = now
            if self.capture_time_dilation is not None:
                self.capture_release_at = time.monotonic() + 0.25
            if self.screenshot_stages and self.screenshot_stages[0] == "flurry":
                flurry = next(actor for name, actor in self.stations.items()
                              if self.report["stations"][name]["index"] == 3)
                self.frame_station(flurry)
            return False

        position = float(mesh.get_position())
        start = float(prop(self.representative, "last_cycle_start_time"))
        pulse = len(row["contacts"]) - 1 if stage == "flurry" else 0
        cue_index = pulse * len(PHASES)
        times = prop(self.representative, "last_cue_activation_times")
        components = prop(self.representative, "phase_components")
        launch_at, impact_at = float(times[cue_index]), float(times[cue_index + 1])
        launch, impact = components[cue_index], components[cue_index + 1]
        require(launch and impact, "Both volume components must be present")
        launch_age = now - launch_at
        expected_contact = row["contacts"][pulse]["montage_seconds"]
        clip_length = row["montage_length_seconds"]
        ready_start = expected_contact * 0.44 if self.capture_strike else 0.018
        ready_end = expected_contact * (0.66 if self.capture_strike else 0.75)
        in_window = {"ready": ready_start <= position < ready_end,
                     "contact": -0.001 <= launch_age <= 0.025 and abs(position - expected_contact) < 0.085
                     and launch.is_active() and impact.is_active(),
                     "airborne": 0.06 <= launch_age <= 0.13 and launch.is_active(),
                     "flurry": 0.05 <= launch_age <= 0.10 and launch.is_active()
                     and expected_contact <= position < expected_contact + 0.26,
                     "recovery": 0.70 * clip_length < position < 0.86 * clip_length}[stage]
        if not in_window or not start:
            return False
        path = self.output / f"{stage}.png"
        require(self.controller.get_view_target() == self.camera, "Close-up camera lost view target")
        freeze_preparation = self.capture_strike and stage == "ready"
        if freeze_preparation or (self.capture_wuxia and stage in ("airborne", "flurry")):
            # High-resolution capture may redraw on several later frames before writing the same path.
            self.capture_time_dilation = unreal.GameplayStatics.get_global_time_dilation(self.world)
            unreal.GameplayStatics.set_global_time_dilation(self.world, 0.02)
        self.capture_task = unreal.AutomationLibrary.take_high_res_screenshot(WIDTH, HEIGHT, str(path), force_game_view=True)
        require(self.capture_task and self.capture_task.is_valid_task(), f"Could not request {stage} screenshot")
        self.report["screenshots"][stage] = {"file": path.name, "station": row["name"], "request_world_seconds": now,
            "pulse": pulse + 1, "cycle_start_seconds": start, "requested_montage_seconds": position,
            "launch_fired_seconds": launch_at,
            "impact_fired_seconds": impact_at, "launch_age_seconds": launch_age,
            "launch_active_during_capture": launch.is_active(), "impact_active_during_capture": impact.is_active()}
        return False

    def tick(self, _delta):
        try:
            require(time.monotonic() < self.deadline, "Timed out while checking boxing volume or capturing the poses")
            world = self.editor.get_game_world()
            if not self.world:
                if world:
                    self.enter_pie(world)
                return
            require(world == self.world, "SkillReview PIE session changed during boxing verification")
            now = float(unreal.GameplayStatics.get_time_seconds(world))
            if "numeric_completed_seconds" in self.report:
                if self.capture(now):
                    self.finish()
            else:
                self.sample(now)
                if self.verified():
                    self.report["numeric_completed_seconds"] = now
                    self.frame_station(self.representative)
        except Exception:
            self.finish(traceback.format_exc())

    def finish(self, error=None):
        self.restore_capture_time()
        if self.handle is not None:
            unreal.unregister_slate_post_tick_callback(self.handle)
            self.handle = None
        if self.pie_requested:
            self.levels.editor_request_end_play()
            self.pie_requested = False
        self.report["passed"] = error is None
        if error:
            self.report["error"] = error
        receipt = self.output / "knuckle-boxing-review.json"
        receipt.write_text(json.dumps(self.report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if error:
            unreal.log_error(f"KNUCKLE_BOXING_REVIEW_FAILED report={receipt}\n{error}")
        else:
            unreal.log(f"KNUCKLE_BOXING_REVIEW_PASSED stations=3 pulses=8 launch_cues=8 impact_cues=8 report={receipt}")


def main():
    default = Path(unreal.Paths.project_saved_dir()).resolve() / "SkillReview"
    output_env = os.environ.get("ROGUE_KNUCKLE_BOXING_QA_DIR")
    require(output_env, "Set a fresh ROGUE_KNUCKLE_BOXING_QA_DIR")
    output = Path(output_env).resolve()
    evidence_names = ("knuckle-boxing-review.json", "ready.png", "contact.png", "airborne.png", "recovery.png", "flurry.png")
    require(not any((output / filename).exists() for filename in evidence_names),
            f"Preserve previous boxing QA in {output}")
    output.mkdir(parents=True, exist_ok=True)
    manifest = Path(os.environ.get("ROGUE_SKILL_REVIEW_MANIFEST") or default / "stations.json").resolve()
    runner = KnuckleBoxingReview(output, manifest)
    try:
        runner.start()
    except Exception:
        runner.finish(traceback.format_exc())


if __name__ == "__main__":
    main()

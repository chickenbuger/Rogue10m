"""Observe the saved three-move Knuckle review and its actual PIE camera."""

import json
import math
import os
from pathlib import Path
import runpy
import time
import traceback

import unreal


DIRECTION = runpy.run_path(str(Path(__file__).with_name("ValidateKnuckleImpactDirection.py")))
RANGES = runpy.run_path(str(Path(__file__).with_name("ValidateSkillReviewRanges.py")))
BOXING = DIRECTION["BOXING"]
ENERGY = BOXING["ENERGY"]
LEVEL, STATION_CLASS = BOXING["LEVEL"], BOXING["STATION_CLASS"]
COMBO_CLASS = "/Script/Rogue10m.Rogue10mKnuckleComboReviewStation"
MELEE_VFX_CLASS = "/Script/Rogue10m.Rogue10mMeleeVfxComponent"
WIDTH, HEIGHT = BOXING["WIDTH"], BOXING["HEIGHT"]
prop, coords, require = BOXING["prop"], BOXING["coords"], BOXING["require"]
asset_path = BOXING["asset_path"]
complete_png = DIRECTION["complete_png"]
POSE_BONES, VIEW_BONES = DIRECTION["POSE_BONES"], DIRECTION["VIEW_BONES"]
SKILLS = tuple(f"DA_Attack_Knuckle_Primary{index:02d}" for index in (1, 2, 3))
EXPECTED_HITS = (1, 1, 6)
FLURRY_FINISHER_IMPACT = "/Game/Rogue10m/VFX/Character/Combat/Knuckle/NS_KnuckleEnergy_FlurryFinisherImpact"
FLURRY_GROUND_HAZE = "/Game/Rogue10m/VFX/Character/Combat/Knuckle/NS_KnuckleEnergy_FlurryGroundHaze"
FINISHER_LIGHT_TAG = "Rogue10m.FinisherLight"
FINISHER_LIGHT_TRAVEL_CM = 215.0
FINISHER_LIGHT_FLIGHT_SECONDS = .185
FIXED_FRAME = 1.0 / 60.0
PHASE_TOLERANCE = 2 * FIXED_FRAME + .004
LINKED_TEMPO = (((.125, .55),), (), ((.150, .35), (.605, .55), (1.350, 1.)))
LINKED_CONTACT_HOLDS = (1.10, .73, 1.20)
FINISHER_ORBIT_LEAD_SECONDS = .590
FINISHER_ORBIT_END_LEAD_SECONDS = .018
EARLY_ORBIT_AGE_WINDOW = (.70, .78)
FLURRY_CAMERA_BUILD = (.20, .55)
FLURRY_CAMERA_GRADE_END = (-.035, .18)
FLURRY_CAMERA_RESIDUAL_END = (.30, .62)
FLURRY_CAMERA_RESIDUAL_STRENGTH = .62
FLURRY_CAMERA_LENS_END = (-.11, .07)
FLURRY_CAMERA_ZOOM_DEGREES = 5.0
FLURRY_CAMERA_FOLLOW = (-.17, .05)
FLURRY_CAMERA_RETURN = (.13, .33)
FLURRY_CAMERA_CHARGE_OFFSETS = ((142, 130, -142), (-8, 0, -7))
FLURRY_CAMERA_WAVE_OFFSETS = ((82, 54, -105), (-54, 0, -23))
FLURRY_NAMEPLATE_LOCAL_CM = (120, 180, 146)
RANGE_NAMEPLATE_LOCAL_CM = (-184, 154, 56)
FOCUS_BACKGROUND_TAG = "SkillReviewBackgroundDisplay"
COMBO_PLATFORM_TAG = "KnuckleComboReviewPlatform"
COMBO_WEAPON_TAGS = ("KnuckleComboReviewWeapon_hand_l", "KnuckleComboReviewWeapon_hand_r")
PULSE_HOLD = .16
OPENING_GATHER_SECONDS = .450
GATHER_HANDS = ("hand_l", "hand_r")
GATHER_FEET = ("ball_l", "ball_r")
FLURRY_FEET = ("foot_l", "foot_r", *GATHER_FEET)
ORBIT_SECTION = 5
ORBIT_CAPTURES = ("flurry-weight", "flurry-ready", "flurry-orbit-late")
CAPTURES = ((0, "jab-gather"), (0, "jab-contact"), (0, "jab-dust"),
            (1, "cross-lift"), (1, "cross-contact"), (1, "cross-smoke"),
            (2, "flurry-weight"), (2, "flurry-ready"), (2, "flurry-orbit-late"), (2, "flurry-drive"),
            (2, "flurry-release-onset"), (2, "flurry-contact"), (2, "flurry-release"),
            (2, "flurry-follow-through"), (2, "flurry-ground"),
            (2, "flurry-aftermath"), (2, "flurry-scorch"), (2, "flurry-held"))
GROUND_SECTIONS = {"wake": ("MeleeVfxMesh", 3), "filaments": ("MeleeVfxMesh", 6),
                   "scorch": ("KnuckleGroundScorch", 0)}
MAX_GROUND_FILAMENT_TRIANGLES = 14 * 4 * 4
HAZE_CAPTURES = ("jab-dust", "cross-smoke", "flurry-drive", "flurry-release-onset", "flurry-contact", "flurry-release",
                 "flurry-follow-through", "flurry-ground", "flurry-aftermath", "flurry-scorch", "flurry-held")


def rotation_values(rotation):
    return [float(rotation.pitch), float(rotation.yaw), float(rotation.roll)]


def rotation_distance(first, second):
    return max(abs((a - b + 180.0) % 360.0 - 180.0) for a, b in zip(first, second))


def smooth_step(start, end, seconds):
    alpha = max(0.0, min(1.0, (seconds - start) / (end - start)))
    return alpha * alpha * (3.0 - 2.0 * alpha)


def flurry_camera_weights(since_fifth, since_sixth):
    build = smooth_step(*FLURRY_CAMERA_BUILD, since_fifth)
    charge_grade = build * (1.0 - smooth_step(*FLURRY_CAMERA_GRADE_END, since_sixth))
    residual = FLURRY_CAMERA_RESIDUAL_STRENGTH * build * (1.0 - smooth_step(*FLURRY_CAMERA_RESIDUAL_END, since_sixth))
    lens = build * (1.0 - smooth_step(*FLURRY_CAMERA_LENS_END, since_sixth))
    return charge_grade + (1.0 - charge_grade) * residual, lens


def flurry_camera_move(since_fifth, since_sixth):
    amount = smooth_step(*FLURRY_CAMERA_BUILD, since_fifth) * (1.0 - smooth_step(*FLURRY_CAMERA_RETURN, since_sixth))
    return amount, smooth_step(*FLURRY_CAMERA_FOLLOW, since_sixth)


def linked_seconds(beat, nominal_seconds):
    if nominal_seconds <= 0:
        return nominal_seconds
    previous, elapsed, rate = 0.0, 0.0, 1.0
    for boundary, next_rate in LINKED_TEMPO[beat]:
        if nominal_seconds <= boundary:
            break
        elapsed += (boundary - previous) / rate
        previous, rate = boundary, next_rate
    return elapsed + (nominal_seconds - previous) / rate


def range_delays(source, skill, montage, pulse_count):
    rate = max(.01, float(prop(source, "animation_play_rate")))
    authored = [float(value) for value in prop(skill, "authored_contact_times")]
    if authored:
        require(len(authored) == pulse_count, f"Wrong authored range schedule in {skill.get_name()}")
        effective_rate = rate * max(.01, float(prop(montage, "rate_scale")))
        return [time / effective_rate for time in authored]
    first = max(0.0, float(prop(skill, "hit_start_delay_seconds"))) / rate
    interval = max(.01, float(prop(skill, "hit_interval")))
    times = [first + pulse * interval for pulse in range(pulse_count)]
    final_interval = float(prop(skill, "final_hit_interval"))
    if len(times) > 1 and final_interval > 0:
        times[-1] = times[-2] + max(.01, final_interval)
    return times


def configured_launches(data, effects, beat, impacts):
    base_path, _ = ENERGY["target_effect_paths"](beat)
    base = prop(data, "contact_launch_effect")
    require(base and asset_path(base).split(".", 1)[0] == base_path,
            f"Wrong ordinary launch asset in {SKILLS[beat]}")
    finisher = prop(data, "final_contact_launch_effect")
    if beat == 2:
        require(finisher and asset_path(finisher).split(".", 1)[0] == ENERGY["FLURRY_FINISHER_LAUNCH"],
                "Flurry is missing its dedicated final release")
    else:
        require(not finisher, f"Unexpected finisher launch override in {SKILLS[beat]}")
    launches = [(index, item) for index, item in enumerate(effects) if str(prop(item, "phase")).startswith("Launch")]
    require(len(launches) == len(impacts), f"Wrong original launch count in {SKILLS[beat]}")
    rows = []
    for pulse, ((index, cue), impact_delay) in enumerate(zip(launches, impacts, strict=True), start=1):
        phase = "Launch" if pulse == 1 else f"Launch{pulse:02d}"
        system = finisher if finisher and pulse == len(launches) else base
        require(str(prop(cue, "phase")) == phase and prop(cue, "system") == system
                and abs(float(prop(cue, "delay")) - impact_delay) < .002,
                f"Wrong launch binding or timing in {SKILLS[beat]} pulse {pulse}")
        rows.append({"cue_index": index, "phase": phase, "asset": asset_path(system)})
    return rows


def configured_impacts(data, effects, beat):
    _, base_path = ENERGY["target_effect_paths"](beat)
    base = prop(data, "impact_effect")
    require(base and asset_path(base).split(".", 1)[0] == base_path,
            f"Wrong ordinary impact asset in {SKILLS[beat]}")
    finisher = prop(data, "final_impact_effect")
    if beat == 2 and (finisher or os.environ.get("ROGUE_KNUCKLE_FINISHER_IMPACT_QA") == "1"):
        require(finisher and asset_path(finisher).split(".", 1)[0] == FLURRY_FINISHER_IMPACT,
                "Flurry is missing its dedicated final impact")
    elif beat != 2:
        require(not finisher, f"Unexpected finisher impact override in {SKILLS[beat]}")

    impacts = [(index, cue) for index, cue in enumerate(effects) if str(prop(cue, "phase")).startswith("Impact")]
    require(len(impacts) == EXPECTED_HITS[beat], f"Wrong original impact count in {SKILLS[beat]}")
    rows = []
    for pulse, (index, cue) in enumerate(impacts, start=1):
        phase = "Impact" if pulse == 1 else f"Impact{pulse:02d}"
        require(str(prop(cue, "phase")) == phase and prop(cue, "system") == base,
                f"Wrong saved impact binding in {SKILLS[beat]} pulse {pulse}")
        system = finisher if finisher and pulse == len(impacts) else base
        rows.append({"cue_index": index, "phase": phase, "asset": asset_path(system)})
    return rows


def mesh_section_geometry(mesh, section):
    triangles = 0
    used = set()
    if section < mesh.get_num_sections() and mesh.is_mesh_section_visible(section):
        vertices, index_buffer, *_ = unreal.ProceduralMeshLibrary.get_section_from_procedural_mesh(mesh, section)
        indices = list(index_buffer)
        require(len(indices) % 3 == 0 and all(0 <= index < len(vertices) for index in indices),
                f"Invalid triangle indices in {mesh.get_name()} section {section}")
        for a, b, c in zip(indices[::3], indices[1::3], indices[2::3], strict=True):
            edge_ab, edge_ac = vertices[b] - vertices[a], vertices[c] - vertices[a]
            area_twice = math.hypot(edge_ab.y * edge_ac.z - edge_ab.z * edge_ac.y,
                                    edge_ab.z * edge_ac.x - edge_ab.x * edge_ac.z,
                                    edge_ab.x * edge_ac.y - edge_ab.y * edge_ac.x)
            # The renderer pads reusable topology with zero-area triangles at the last vertex.
            if area_twice > 1e-6:
                triangles += 1
                used.update((a, b, c))
    result = {"component": mesh.get_name(), "section": section, "triangles": triangles}
    if used:
        transform = mesh.get_world_transform()
        points = [coords(unreal.MathLibrary.transform_location(transform, vertices[index])) for index in used]
        lower, upper = [[pick(axis) for axis in zip(*points)] for pick in (min, max)]
        result.update(bounds_world_cm=[lower, upper], size_cm=[b - a for a, b in zip(lower, upper)],
                      material=asset_path(mesh.get_material(section)))
    return result


class ComboReview:
    def __init__(self, output):
        self.output = output
        self.receipt = output / "knuckle-combo-review.json"
        self.levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        self.combo_class = unreal.load_class(None, COMBO_CLASS)
        self.station_class = unreal.load_class(None, STATION_CLASS)
        self.melee_vfx_class = unreal.load_class(None, MELEE_VFX_CLASS)
        self.capture_finisher_sim_cache = os.environ.get("ROGUE_KNUCKLE_FINISHER_IMPACT_QA") == "1"
        self.report = {"map": LEVEL, "input": "programmatic K and G press and release through the PIE PlayerController input path",
                       "keyboard": [], "beats": [], "camera_samples": [], "screenshots": {}}
        self.deadline = time.monotonic() + 175.0
        self.handle = None
        self.world = None
        self.pending = None
        self.pie_requested = False
        self.in_tick = False
        self.pose_clock = None
        self.command_clock = None
        self.capture_index = 0
        self.range_projection_baselines = {}
        self.flurry_range_focal_px = None
        self.beat = -1
        self.pressed_key = None
        self.mode = "initialize"

    def config(self, combo):
        sources, views = prop(combo, "combo_sources"), prop(combo, "shot_views")
        require(len(sources) == len(views) == 3, "Saved combo must use three sources and three shots")
        require(len({source.get_name() for source in sources if source}) == 3, "Duplicate original source")
        gather = prop(combo, "opening_gather_animation")
        mesh = prop(combo, "preview_mesh")
        require(isinstance(gather, unreal.AnimSequence) and mesh and prop(gather, "skeleton") == prop(mesh, "skeleton"),
                "The opening gather must be a compatible authored animation sequence")
        gather_seconds = float(gather.get_play_length())
        gather_keys = int(unreal.AnimationLibrary.get_num_keys(gather))
        require(abs(gather_seconds - OPENING_GATHER_SECONDS) <= .001 and gather_keys == 55,
                f"Expected a .450-second opening gather with 55 sampled keys, got {gather_seconds:.5f}s and {gather_keys}")
        rows = []
        for index, (source, shot) in enumerate(zip(sources, views)):
            require(source.get_class() == self.station_class, "Combo references a derived or unrelated station")
            data = prop(source, "range_attack_data")
            require(data and data.get_name() == SKILLS[index], f"Wrong source order for beat {index}")
            require(prop(data, "attack_shape") == unreal.Rogue10mAttackShape.LINEAR_BOX, f"{SKILLS[index]} no longer uses a rectangular hit query")
            reach = float(prop(data, "attack_range"))
            half_width = float(prop(data, "box_half_width"))
            require(abs(reach - 165.0) < .01 and abs(half_width - 44.0) < .01, f"{SKILLS[index]} changed its committed attack dimensions")
            montage = prop(source, "preview_animation")
            require(isinstance(montage, unreal.AnimMontage) and montage == prop(data, "attack_montage"),
                    f"Stale boxing animation in {SKILLS[index]}")
            require(int(prop(data, "hit_count")) == EXPECTED_HITS[index], f"Wrong authored hit count in {SKILLS[index]}")
            effects = prop(source, "phase_cues")
            impacts = [float(prop(effect, "delay")) for effect in effects if str(prop(effect, "phase")).startswith("Impact")]
            require(len(impacts) == EXPECTED_HITS[index], f"Wrong original impact schedule in {SKILLS[index]}")
            launches = configured_launches(data, effects, index, impacts)
            impact_systems = configured_impacts(data, effects, index)
            cue_delays = [float(prop(effect, "delay")) for effect in effects if prop(effect, "system")]
            lead = max(0.0, *(-delay for delay in cue_delays))
            if index == 0:
                lead += gather_seconds
            ranges = range_delays(source, data, montage, EXPECTED_HITS[index])
            effective_rate = float(prop(source, "animation_play_rate")) * float(prop(montage, "rate_scale"))
            length = float(montage.get_play_length())
            require(math.isfinite(effective_rate) and effective_rate > 0.0 and math.isfinite(length) and length > 0.0,
                    f"Invalid saved animation duration or rate for {SKILLS[index]}")
            linked_impacts = [linked_seconds(index, delay) for delay in impacts]
            motion_duration = linked_seconds(index, length / effective_rate)
            contact_hold = LINKED_CONTACT_HOLDS[index]
            last_cue = linked_seconds(index, max(0.0, *cue_delays))
            transform = combo.get_actor_transform()
            eye = unreal.MathLibrary.transform_location(transform, prop(shot, "eye"))
            aim = unreal.MathLibrary.transform_location(transform, prop(shot, "aim"))
            fov = float(prop(shot, "field_of_view"))
            require(20 < fov < 90 and (aim - eye).length() > 50, f"Invalid shot for {SKILLS[index]}")
            rows.append({"source": source.get_name(), "skill": asset_path(data), "montage": asset_path(montage),
                         "eye_cm": coords(eye), "aim_cm": coords(aim), "fov": fov,
                         "rotation": rotation_values(unreal.MathLibrary.find_look_at_rotation(eye, aim)),
                         "motion_lead_seconds": lead,
                         "authored_effective_animation_rate": effective_rate,
                         "opening_gather_asset": asset_path(gather) if index == 0 else None,
                         "opening_gather_sampled_keys": gather_keys if index == 0 else None,
                         "impact_delays_seconds": [lead + delay for delay in impacts],
                         "launches": launches,
                         "impacts": impact_systems,
                         "range_delays_seconds": [lead + delay for delay in ranges],
                         "linked_impact_delays_seconds": [lead + delay for delay in linked_impacts],
                         "linked_range_delays_seconds": [lead + linked_seconds(index, delay) for delay in ranges],
                         "linked_motion_duration_seconds": motion_duration,
                         "linked_contact_hold_seconds": contact_hold,
                         "linked_beat_duration_seconds": lead + max(motion_duration, last_cue + contact_hold),
                         "range_size_cm": [reach, 2.0 * half_width],
                         "step_cm": float(prop(data, "grounded_combo_step_distance")),
                         "hit_asset": asset_path(prop(source, "preview_defender_hit")),
                         "finisher_asset": asset_path(prop(source, "preview_defender_finisher"))})
            if index == 2:
                authored_charge = impacts[-1] - impacts[-2]
                linked_charge = linked_impacts[-1] - linked_impacts[-2]
                require(authored_charge > 0.0 and linked_charge > authored_charge,
                        "The linked finisher charge must have a longer, valid presentation gap")
                rows[-1].update(linked_finisher_charge_seconds=linked_charge,
                                linked_finisher_orbit_lead_seconds=FINISHER_ORBIT_LEAD_SECONDS * linked_charge / authored_charge,
                                linked_finisher_weight_window_seconds=[
                                    lead + linked_seconds(index, impacts[-2] + offset) for offset in (.535, .565)])
                origin = unreal.MathLibrary.transform_location(transform, unreal.Vector())
                rows[-1]["camera_offsets_world_cm"] = {
                    name: [coords(unreal.MathLibrary.transform_location(transform, unreal.Vector(*offset)) - origin)
                           for offset in offsets]
                    for name, offsets in (("charge", FLURRY_CAMERA_CHARGE_OFFSETS), ("wave", FLURRY_CAMERA_WAVE_OFFSETS))
                }
        require(all(math.dist(a["eye_cm"], b["eye_cm"]) > 5 or abs(a["fov"] - b["fov"]) > 1
                    or rotation_distance(a["rotation"], b["rotation"]) > 1 for a, b in zip(rows, rows[1:])),
                "Each authored camera cut must change framing")
        return rows

    def runtime_cue(self, beat, pulse, reaction_time, cue_type):
        planned = self.shots[beat][cue_type][pulse - 1]
        index = planned["cue_index"]
        components = prop(self.combo, "phase_components")
        counts = prop(self.combo, "cue_activation_counts")
        times = prop(self.combo, "last_cue_activation_times")
        require(index < len(components) == len(counts) == len(times) and counts[index] == 1,
                f"{SKILLS[beat]} did not play {planned['phase']} exactly once")
        component = components[index]
        fired = float(times[index])
        require(component and asset_path(component.get_asset()) == planned["asset"]
                and abs(fired - reaction_time) <= FIXED_FRAME + .004,
                f"{SKILLS[beat]} played the wrong system or timing for {planned['phase']}")
        return {**planned, "activated_seconds": fired, "active_observed": bool(component.is_active())}

    def finisher_sim_cache(self, component):
        origin = coords(component.get_world_location())
        forward = coords(component.get_forward_vector())
        sample = {
            "component": component.get_path_name(),
            "advanced_simulation": False,
            "basis": {
                "origin_world_cm": origin,
                "forward_world": forward,
                "right_world": coords(component.get_right_vector()),
                "up_world": coords(component.get_up_vector()),
                "scale": coords(component.get_world_transform().scale3d),
            },
        }
        if not component.is_active() or component.is_paused():
            return {**sample, "status": "unavailable", "reason": "The existing launch component is inactive or paused."}
        try:
            api = unreal.NiagaraSimCacheFunctionLibrary
            cache = api.create_niagara_sim_cache(self.world)
            params = unreal.NiagaraSimCacheCreateParameters()
            params.set_editor_property("attribute_capture_mode", unreal.NiagaraSimCacheAttributeCaptureMode.ALL)
            captured = api.capture_niagara_sim_cache_immediate(cache, params, component, False, FIXED_FRAME)
            if not captured or captured.get_num_frames() != 1:
                return {**sample, "status": "unavailable", "reason": "Immediate capture did not return one completed frame."}
            emitters = {}
            for name in captured.get_emitter_names():
                positions = [coords(value) for value in captured.read_position_attribute("Position", name, True, 0)]
                axial = [sum((coordinate - start) * axis for coordinate, start, axis in
                             zip(position, origin, forward, strict=True)) for position in positions]
                ages = [float(value) for value in captured.read_float_attribute("Age", name, 0)]
                scales = [coords(value) for value in captured.read_vector_attribute("Scale", name, 0)]
                emitters[str(name)] = {
                    "position_sample_count": len(positions),
                    "live_particle_count": len(positions) if len(ages) == len(positions) else None,
                    "particle_ages_seconds": ages,
                    "positions_world_cm": positions,
                    "axial_positions_from_launch_cm": axial,
                    "particle_scales": scales,
                }
            if not any(row["position_sample_count"] for row in emitters.values()):
                return {**sample, "status": "unavailable", "reason": "The cache did not return any particle positions.",
                        "system_simulated_age_seconds": float(captured.get_start_seconds()), "emitters": emitters}
            return {**sample, "status": "captured", "system_simulated_age_seconds": float(captured.get_start_seconds()),
                    "emitters": emitters}
        except (AttributeError, RuntimeError, TypeError, ValueError) as error:
            return {**sample, "status": "unavailable", "reason": f"{type(error).__name__}: {error}"}

    def start(self):
        require(self.combo_class and self.station_class and self.melee_vfx_class,
                "Cannot load Knuckle combo, SkillReview or melee VFX classes")
        require(unreal.EditorAssetLibrary.does_asset_exist(FLURRY_GROUND_HAZE), "Missing Flurry ground haze package")
        require(not self.levels.is_in_play_in_editor(), "This test requires its own PIE session")
        require(not unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages(), "Save the map before QA")
        world = self.editor.get_editor_world()
        if not world or world.get_path_name().split(".")[0] != LEVEL:
            require(self.levels.load_level(LEVEL), f"Could not load saved {LEVEL}")
        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        combo = [actor for actor in actors if actor.get_class() == self.combo_class]
        require(len(combo) == 1, f"Expected one combined station, found {len(combo)}")
        self.originals = {actor.get_name() for actor in actors if actor.get_class() == self.station_class}
        require(len(self.originals) == 72, f"Expected 72 original stations, found {len(self.originals)}")
        self.saved_focus_displays = {actor.get_name() for actor in actors if actor.actor_has_tag(FOCUS_BACKGROUND_TAG)}
        self.report["saved_shots"] = self.config(combo[0])
        self.handle = unreal.register_slate_post_tick_callback(self.tick)
        self.levels.editor_request_begin_play()
        self.pie_requested = True

    def enter_pie(self, world):
        require(world.get_name().endswith("SkillReview"), "Opened a different PIE map")
        game = unreal.GameplayStatics
        controller = game.get_player_controller(world, 0)
        manager = game.get_player_camera_manager(world, 0)
        if not controller or not manager or not game.get_player_pawn(world, 0) or not controller.get_view_target():
            return
        actors = game.get_all_actors_of_class(world, self.station_class)
        originals = {actor.get_name() for actor in actors if actor.get_class() == self.station_class}
        require(originals == self.originals, "PIE changed the original station roster")
        combo = game.get_all_actors_of_class(world, self.combo_class)
        require(len(combo) == 1, "PIE did not load the saved combined review")
        self.world, self.controller, self.manager, self.combo = world, controller, manager, combo[0]
        self.shots = self.config(self.combo)
        require(self.shots == self.report["saved_shots"], "PIE shots differ from the saved map")
        self.prepare_focus_inventory(actors)
        self.previous_view = self.controller.get_view_target()
        require(self.previous_view != self.combo, "Camera was active before opting in")
        self.check_review_focus("before_k", active=False)
        self.initial_camera_fov = float(self.manager.get_fov_angle())
        initial_weights = self.camera_weights()
        require(math.isfinite(self.initial_camera_fov) and self.initial_camera_fov > 0.0 and max(initial_weights) <= .001,
                "K charge lighting was not inactive at the original view")
        self.report["camera_before_k"] = {"view_target": self.previous_view.get_name(),
                                          "fov_deg": self.initial_camera_fov, "weights": initial_weights,
                                          "location_cm": coords(self.manager.get_camera_location()),
                                          "rotation_deg": rotation_values(self.manager.get_camera_rotation()),
                                          "nameplate_local_cm": self.nameplate_position()}
        self.report["finisher_light_before_k"] = self.finisher_light("before K", active=False)
        self.start_counts = self.counts()
        self.previous_counts = self.start_counts
        self.start_counter = int(prop(self.combo, "combo_start_count"))
        self.initial_dilation = game.get_global_time_dilation(world)
        require(abs(self.initial_dilation - 1.) < .001, "Numeric proof must run at normal game speed")
        self.mode = "activate"
        self.command_clock = time.monotonic() + 5.0
        self.set_review_key(True)

    def prepare_focus_inventory(self, skill_actors):
        actors = unreal.GameplayStatics.get_all_actors_of_class(self.world, unreal.Actor)
        stations = {actor.get_name(): actor for actor in skill_actors if actor.get_class() == self.station_class}
        displays = {actor.get_name(): actor for actor in actors if actor.actor_has_tag(FOCUS_BACKGROUND_TAG)}
        require(set(displays) == self.saved_focus_displays, "PIE changed the saved stage focus tags")
        plates = [name for name, actor in displays.items() if isinstance(actor, unreal.StaticMeshActor)]
        signs = [name for name, actor in displays.items() if isinstance(actor, unreal.TextRenderActor)]
        require(len(plates) == len(stations) == 72 and signs and len(plates) + len(signs) == len(displays),
                f"Unexpected background display inventory: {len(plates)} platforms, {len(signs)} signs")

        hidden = {**stations, **displays}
        pending = list(hidden.values())
        while pending:
            for attached in pending.pop().get_attached_actors():
                name = attached.get_name()
                if name not in hidden:
                    hidden[name] = attached
                    pending.append(attached)

        protected = {self.combo.get_name(): self.combo}
        for tag in (COMBO_PLATFORM_TAG, *COMBO_WEAPON_TAGS):
            matches = [actor for actor in actors if actor.actor_has_tag(tag)]
            require(len(matches) == 1, f"Expected one visible K stage actor tagged {tag}")
            protected[matches[0].get_name()] = matches[0]
        require(not (set(hidden) & set(protected)) and not any(prop(actor, "hidden") for actor in protected.values()),
                "The focus inventory would hide the K platform, fighter or weapons")

        self.focus_expected = set(hidden)
        self.focus_protected = set(protected)
        self.focus_world_actors = {**hidden, **protected}
        self.focus_global_hidden = {name for name, actor in self.focus_world_actors.items() if prop(actor, "hidden")}
        self.report["review_focus"] = {
            "inventory": {"stations": sorted(stations), "platforms": sorted(plates), "signs": sorted(signs),
                          "attachments": sorted(set(hidden) - set(stations) - set(displays)),
                          "protected_stage_actors": sorted(protected), "globally_hidden_before": sorted(self.focus_global_hidden)},
            "samples": {},
        }

    def check_review_focus(self, label, *, active):
        tracked = list(prop(self.combo, "focus_hidden_actors"))
        require(all(tracked), f"The K focus mask contains an invalid actor at {label}")
        names = {actor.get_name() for actor in tracked}
        expected = self.focus_expected if active else set()
        require(len(names) == len(tracked) and names == expected and not (names & self.focus_protected),
                f"Wrong K view mask at {label}: missing {sorted(expected - names)}, extra {sorted(names - expected)}")
        globally_hidden = {name for name, actor in self.focus_world_actors.items() if prop(actor, "hidden")}
        require(globally_hidden == self.focus_global_hidden, f"K changed global actor visibility at {label}")
        view = self.controller.get_view_target()
        require(view and (view == self.combo) == active, f"Focus state does not match the local view target at {label}")
        sample = {"view_target": view.get_name(), "isolated_actors": len(names), "global_visibility_unchanged": True,
                  "protected_stage_visible": True}
        self.report["review_focus"]["samples"][label] = sample
        return sample

    def set_review_key(self, pressed, key="K"):
        if pressed:
            require(self.pressed_key is None, f"Key {self.pressed_key} was not released before {key}")
            self.pressed_key = key
        else:
            if self.pressed_key is None:
                return
            key, self.pressed_key = self.pressed_key, None
        command = f"Input.{'+key' if pressed else '-key'} {key}"
        self.report["keyboard"].append({"phase": self.mode, "command": command,
                                       "world_seconds": float(unreal.GameplayStatics.get_time_seconds(self.world))})
        unreal.SystemLibrary.execute_console_command(self.world, command, self.controller)

    def counts(self):
        return (int(prop(self.combo, "defender_reaction_count")), int(prop(self.combo, "range_pulse_count")))

    def opening_gather_geometry(self, attacker):
        meshes = [component for component in self.combo.get_components_by_class(unreal.ProceduralMeshComponent)
                  if component.get_name().startswith("MeleeVfxMesh") and component.is_visible()
                  and not prop(component, "hidden_in_game")]
        if len(meshes) != 1:
            return None
        mesh = meshes[0]
        if mesh.get_num_sections() <= 4 or not mesh.is_mesh_section_visible(4) or not mesh.get_material(4):
            return None
        center, extent, _radius = unreal.SystemLibrary.get_component_bounds(mesh)
        hands = {bone: coords(attacker.get_socket_location(bone)) for bone in GATHER_HANDS}
        middle, radius = coords(center), coords(extent)
        if sorted(radius)[-2] < 5.0 or max(radius) > 115.0:
            return None
        anchored = all(all(abs(value - coordinate) <= span + 8.0 for value, coordinate, span in zip(hand, middle, radius))
                       for hand in hands.values())
        if not anchored:
            return None
        return {"name": mesh.get_name(), "center_world_cm": middle, "half_extent_cm": radius,
                "hands_world_cm": hands, "material": asset_path(mesh.get_material(4))}

    def flurry_orbit_geometry(self):
        meshes = [component for component in self.combo.get_components_by_class(unreal.ProceduralMeshComponent)
                  if component.get_name().startswith("MeleeVfxMesh") and component.is_visible()
                  and not prop(component, "hidden_in_game")]
        require(len(meshes) <= 1, "Expected a single procedural cue mesh")
        if not meshes:
            return {"section": ORBIT_SECTION, "triangles": 0}
        mesh = meshes[0]
        require(mesh.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION,
                "The procedural Flurry orbit must not add collision")
        return mesh_section_geometry(mesh, ORBIT_SECTION)

    def check_flurry_orbit_capture(self, label, attacker):
        orbit = self.flurry_orbit_geometry()
        if label == "flurry-drive":
            # The compact wrist orbit can still be fading on this pre-contact frame.
            return orbit
        if label not in (*ORBIT_CAPTURES, "flurry-orbit-early"):
            require(orbit["triangles"] == 0, f"Flurry orbit leaked into {label}")
            return orbit
        require(orbit["triangles"] > 0 and orbit.get("material"), f"Flurry orbit is missing at {label}")
        lower, upper = orbit["bounds_world_cm"]
        center = [(a + b) * .5 for a, b in zip(lower, upper, strict=True)]
        spine = "spine_05" if attacker.does_socket_exist("spine_05") else "spine_03"
        pelvis = attacker.get_socket_location("pelvis")
        torso = coords(pelvis + (attacker.get_socket_location(spine) - pelvis) * .55)
        right_hand = coords(attacker.get_socket_location("hand_r"))
        orbit.update(center_world_cm=center, torso_world_cm=torso, right_hand_world_cm=right_hand,
                     torso_horizontal_distance_cm=math.dist(center[:2], torso[:2]),
                     right_hand_distance_cm=math.dist(center, right_hand))
        x, y, z = orbit["size_cm"]
        if label == "flurry-weight":
            require(min(x, y) >= 45.0 and z >= 25.0, f"Opening Flurry orbit lacks body coverage: {orbit}")
        elif label in ("flurry-ready", "flurry-orbit-early"):
            min_width = 95.0 if label == "flurry-orbit-early" else 85.0
            require(min(x, y) >= min_width and z >= 55.0 and orbit["torso_horizontal_distance_cm"] <= 40.0,
                    f"Flurry orbit does not surround the torso in three dimensions at {label}: {orbit}")
        else:
            peak = self.report["screenshots"]["flurry-ready"]["flurry_orbit"]
            require(min(x, y, z) >= 12.0 and max(x, y) <= max(peak["size_cm"][:2]) * .85
                    and orbit["right_hand_distance_cm"] <= 45.0
                    and orbit["right_hand_distance_cm"] + 5.0 <= peak["right_hand_distance_cm"],
                    f"Late Flurry orbit does not contract towards the right hand: {orbit}; peak {peak}")
        return orbit

    def sample_opening_gather(self, now, start, motion_start, counts, attacker, row):
        record = row.setdefault("opening_gather", {"pose_samples": [], "cue_frames": 0})
        if motion_start >= start - .001:
            if "motion_started_seconds" in record:
                return
            elapsed = motion_start - start
            require(abs(elapsed - self.shots[0]["motion_lead_seconds"]) <= FIXED_FRAME + .004,
                    f"Jab started {elapsed:.5f}s after its gather started")
            samples = record["pose_samples"]
            require(len(samples) >= 12 and record["cue_frames"] >= 6, "Did not observe the opening animation and its actual wrist VFX")
            first = samples[0]
            last = samples[-1]
            motion = {bone: max(math.dist(sample["hands_local_to_pelvis_cm"][bone], first["hands_local_to_pelvis_cm"][bone])
                                for sample in samples) for bone in GATHER_HANDS}
            feet = {bone: max(math.dist(sample["feet_world_cm"][bone], first["feet_world_cm"][bone])
                              for sample in samples) for bone in GATHER_FEET}
            widen = max(sample["hand_separation_cm"] for sample in samples) - first["hand_separation_cm"]
            positions = [sample["animation_position_seconds"] for sample in samples]
            require(min(motion.values()) >= 5.0 and widen >= 8.0, f"Opening did not widen and move both hands: {motion}, spread {widen:.2f}cm")
            require(max(feet.values()) < 5.0, f"Opening gather slid a planted foot: {feet}")
            require(last["animation_position_seconds"] - first["animation_position_seconds"] >= .28
                    and all(a <= b + .001 for a, b in zip(positions, positions[1:])),
                    "Opening pose changed without a continuously advancing gather animation")
            record.update(motion_started_seconds=motion_start, measured_motion_lead_seconds=elapsed,
                          max_hand_travel_cm=motion, max_foot_drift_cm=feet, max_hand_separation_gain_cm=widen)
            return
        require(counts == self.start_counts, "Opening gather fired a damage/range cue before the real Jab began")
        elapsed = now - start
        if elapsed < FIXED_FRAME * .7:
            return
        pelvis = attacker.get_socket_location("pelvis")
        left, right = (attacker.get_socket_location(bone) for bone in GATHER_HANDS)
        record["pose_samples"].append({"elapsed_seconds": elapsed, "animation_position_seconds": float(attacker.get_position()),
                                       "hands_local_to_pelvis_cm": dict(zip(GATHER_HANDS, (coords(left - pelvis), coords(right - pelvis)))),
                                       "feet_world_cm": {bone: coords(attacker.get_socket_location(bone)) for bone in GATHER_FEET},
                                       "hand_separation_cm": (left - right).length()})
        if .10 <= elapsed <= .37:
            guide = self.opening_gather_geometry(attacker)
            if guide:
                record["cue_frames"] += 1
                record["last_cue_geometry"] = guide

    def range_guide(self):
        guides = RANGES["find_guides"](self.combo)
        require(len(guides) == 1, f"Expected one combined attack guide, found {len(guides)}")
        guide = guides[0]
        require(guide.get_num_sections() >= 1 and guide.is_mesh_section_visible(0)
                and guide.get_material(0) and guide.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION,
                "Attack guide lacks an independent noncolliding neutral section")
        return guide

    def flurry_ground_geometry(self, label):
        meshes = self.combo.get_components_by_class(unreal.ProceduralMeshComponent)
        geometry = {}
        for layer, (prefix, section) in GROUND_SECTIONS.items():
            matches = [mesh for mesh in meshes if mesh.get_name().startswith(prefix)]
            require(len(matches) == 1, f"Expected one {layer} procedural mesh at {label}")
            mesh = matches[0]
            geometry[layer] = (mesh_section_geometry(mesh, section)
                               if mesh.is_visible() and not prop(mesh, "hidden_in_game")
                               else {"section": section, "triangles": 0})
        if label != "flurry-held":
            require(geometry["scorch"]["triangles"] > 0, f"Missing rendered scorch geometry at {label}")
        require(bool(geometry["wake"]["triangles"]) == (label not in ("flurry-scorch", "flurry-held")),
                f"Rendered ground lightning has the wrong lifetime at {label}")
        filaments = geometry["filaments"]["triangles"]
        require(bool(filaments) == (label != "flurry-held") and filaments <= MAX_GROUND_FILAMENT_TRIANGLES,
                f"Rendered ground filaments have the wrong lifetime or triangle count at {label}: {filaments}")
        return geometry

    def ground_haze(self, label):
        vfx = self.combo.get_component_by_class(self.melee_vfx_class)
        require(vfx, f"Missing the production melee VFX component at {label}")
        active = int(vfx.get_active_ground_haze_count())
        require(0 <= active <= 5, f"Ground haze exceeds the component budget at {label}: {active}")
        if label in ("jab-dust", "cross-smoke", "flurry-drive", "flurry-release-onset", "flurry-held"):
            require(active == 0, f"Ground haze appeared outside its aftermath window at {label}: {active}")
        elif label in ("flurry-follow-through", "flurry-ground", "flurry-aftermath"):
            require(active > 0, f"Ground haze is missing from the aftermath at {label}")
        return {"asset": FLURRY_GROUND_HAZE, "active_components": active}

    def finisher_light(self, label, *, active):
        components = [component for component in self.combo.get_components_by_class(unreal.PointLightComponent)
                      if component.component_has_tag(FINISHER_LIGHT_TAG)]
        require(len(components) <= 1, f"Duplicate finisher point lights at {label}")
        if not components:
            require(not active, f"Missing finisher point light at {label}")
            return {"active": False, "component_count": 0}
        light = components[0]
        require(light.get_owner() == self.combo, f"Finisher light escaped the K station at {label}")
        require(prop(light, "mobility") == unreal.ComponentMobility.MOVABLE
                and prop(light, "intensity_units") == unreal.LightUnits.LUMENS,
                f"Expected a movable finisher point light measured in lumens at {label}")
        intensity = float(prop(light, "intensity"))
        radius = float(prop(light, "attenuation_radius"))
        position = coords(light.get_world_location())
        visible = bool(light.is_visible()) and not bool(prop(light, "hidden_in_game"))
        require(all(math.isfinite(value) for value in (*position, intensity, radius))
                and intensity >= 0.0 and 0.0 < radius <= 320.0, f"Invalid finisher light at {label}")
        is_active = visible and intensity > .01
        require(is_active == active, f"Expected finisher light active={active} at {label}, got {is_active} ({intensity:.2f} lm)")
        return {"active": is_active, "component_count": 1, "component": light.get_path_name(),
                "position_world_cm": position, "intensity_lm": intensity, "attenuation_radius_cm": radius,
                "visible": visible, "attached": light.get_attach_parent() is not None}

    def charged_light(self, label, attacker):
        sample = self.finisher_light(label, active=True)
        left, right = (attacker.get_socket_location(hand) for hand in GATHER_HANDS)
        midpoint = (left + right) * .5
        segment = right - midpoint
        relative = unreal.Vector(*sample["position_world_cm"]) - midpoint
        segment_length_sq = sum(value * value for value in coords(segment))
        fraction = sum(a * b for a, b in zip(coords(relative), coords(segment))) / max(segment_length_sq, .01)
        nearest = midpoint + segment * min(1.0, max(0.0, fraction))
        distance = math.dist(sample["position_world_cm"], coords(nearest))
        require(distance <= 25.0, f"Finisher charge light left its hand anchors at {label}: {distance:.2f} cm")
        return {**sample, "distance_to_hand_anchor_cm": distance}

    def released_light(self, label, now, launch):
        sample = self.finisher_light(label, active=True)
        component = prop(self.combo, "phase_components")[launch["cue_index"]]
        origin = coords(component.get_world_location())
        forward = coords(component.get_forward_vector())
        offset = [value - base for value, base in zip(sample["position_world_cm"], origin)]
        travel = sum(a * b for a, b in zip(offset, forward))
        off_axis = math.hypot(*(value - travel * axis for value, axis in zip(offset, forward)))
        age = now - launch["activated_seconds"]
        predicted = []
        for candidate_age in (age - FIXED_FRAME, age + FIXED_FRAME):
            progress = min(1.0, max(0.0, candidate_age / FINISHER_LIGHT_FLIGHT_SECONDS))
            predicted.append(FINISHER_LIGHT_TRAVEL_CM * (1.0 - (1.0 - progress) ** 2.0))
        require(not sample["attached"] and off_axis <= 12.0 and predicted[0] - 8.0 <= travel <= predicted[1] + 8.0,
                f"Finisher light missed the detached launch at {label}: age={age:.3f}s travel={travel:.2f}cm lateral={off_axis:.2f}cm")
        if label != "flurry-release-onset":
            previous_label = "flurry-release-onset" if label == "flurry-contact" else "flurry-contact"
            previous = self.report["screenshots"][previous_label]["finisher_light"]
            require(travel > previous["forward_travel_cm"] + 5.0 and sample["intensity_lm"] < previous["intensity_lm"],
                    f"Finisher light did not advance and fade since {previous_label}")
        return {**sample, "launch_age_seconds": age, "launch_origin_world_cm": origin, "launch_forward_world": forward,
                "forward_travel_cm": travel, "distance_off_launch_axis_cm": off_axis}

    def guide_geometry(self, beat, start_location):
        shot = self.shots[beat]
        forward = self.combo.get_actor_forward_vector()
        yaw = math.atan2(-forward.y, -forward.x)
        forward = unreal.Vector(math.cos(yaw), math.sin(yaw), 0.0)
        side = unreal.Vector(-forward.y, forward.x, 0.0)
        anchor = unreal.Vector(*start_location) + forward * shot["step_cm"] + unreal.Vector(0, 0, .5)
        reach, width = shot["range_size_cm"]
        corners = [anchor + forward * distance + side * (edge * width * .5)
                   for distance, edge in ((0, -1), (reach, -1), (reach, 1), (0, 1))]
        center, extent, _radius = unreal.SystemLibrary.get_component_bounds(self.range_guide())
        expected = [[select(getattr(point, axis) for point in corners) for axis in ("x", "y")] for select in (min, max)]
        measured = [coords(center - extent)[:2], coords(center + extent)[:2]]
        require(max(abs(a - b) for lhs, rhs in zip(expected, measured) for a, b in zip(lhs, rhs)) < .8
                and abs(center.z - anchor.z) < .35 and extent.z < .35,
                f"{SKILLS[beat]} range bounds do not match beat movement plus Data Asset reach: {measured}, expected {expected}")
        return {"data_size_cm": shot["range_size_cm"], "start_world_cm": start_location, "corners_world_cm": [coords(p) for p in corners],
                "expected_bounds_xy_cm": expected, "measured_bounds_xy_cm": measured,
                "measured_center_z_cm": float(center.z), "measured_extent_z_cm": float(extent.z)}

    def sample_guide(self, beat, now, row):
        guide = self.range_guide()
        require(guide.is_visible() and not prop(guide, "hidden_in_game"), f"Default range guide became hidden in beat {beat}")
        active = RANGES["has_contact_layer"](guide)
        if not row["range_layers"]["pulses"]:
            require(not active, f"Contact fill carried into beat {beat} before its own contact")
            row["range_layers"]["neutral_before_first_contact"] = True
            return
        pulse = row["range_layers"]["pulses"][-1]
        age = now - pulse["world_seconds"]
        hold = pulse["hold_seconds"]
        if active:
            require(guide.get_material(1) and age <= hold + FIXED_FRAME + .002,
                    f"Contact fill in beat {beat} pulse {pulse['index']} exceeds its timed window ({age:.4f} vs {hold:.4f}s)")
            require("first_hidden_world_seconds" not in pulse, f"Contact fill reappeared without beat {beat} issuing a pulse")
            pulse.setdefault("first_visible_world_seconds", now)
            pulse["contact_material"] = asset_path(guide.get_material(1))
        elif "first_visible_world_seconds" in pulse:
            require(age >= hold - FIXED_FRAME - .002, f"Contact fill in beat {beat} pulse {pulse['index']} ended early ({age:.4f}s)")
            pulse.setdefault("first_hidden_world_seconds", now)

    def players(self):
        attacker = prop(self.combo, "preview_mesh_component")
        defender = prop(self.combo, "defender_mesh_component")
        require(attacker and defender and attacker.is_visible() and defender.is_visible(), "Expected a visible fighter pair")
        ids = (attacker.get_path_name(), defender.get_path_name())
        if "pair" not in self.report:
            self.report["pair"] = ids
        require(ids == self.report["pair"], "A beat replaced one of the two existing fighter components")
        return attacker, defender

    def camera_weights(self):
        weights = self.combo.get_flurry_camera_weights()
        result = float(weights.x), float(weights.y)
        require(all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in result),
                f"Invalid K charge camera weights {result}")
        return result

    def expected_camera_weights(self, beat, now):
        if beat != 2:
            return (0.0, 0.0), None, None
        shot = self.shots[beat]
        motion_start = float(prop(self.combo, "last_cycle_start_time"))
        fifth, sixth = (delay - shot["motion_lead_seconds"] for delay in shot["linked_impact_delays_seconds"][-2:])
        since_fifth, since_sixth = now - motion_start - fifth, now - motion_start - sixth
        return flurry_camera_weights(since_fifth, since_sixth), since_fifth, since_sixth

    def expected_camera_view(self, beat, weights, since_fifth, since_sixth):
        shot = self.shots[beat]
        eye, rotation = shot["eye_cm"], shot["rotation"]
        amount, follow = 0.0, 0.0
        if beat == 2:
            amount, follow = flurry_camera_move(since_fifth, since_sixth)
            offsets = shot["camera_offsets_world_cm"]
            eye, aim = [
                [base + amount * (near + (far - near) * follow)
                 for base, near, far in zip(point, charge, wave, strict=True)]
                for point, charge, wave in zip((eye, shot["aim_cm"]), offsets["charge"], offsets["wave"], strict=True)
            ]
            rotation = rotation_values(unreal.MathLibrary.find_look_at_rotation(unreal.Vector(*eye), unreal.Vector(*aim)))
        fov = shot["fov"] - FLURRY_CAMERA_ZOOM_DEGREES * weights[1]
        return eye, rotation, fov, amount, follow

    def nameplate_position(self):
        nameplate = prop(self.combo, "nameplate")
        require(nameplate and nameplate.get_owner() == self.combo, "The K review nameplate lost its station")
        return coords(prop(nameplate, "relative_location"))

    def camera(self, beat, attacker, defender, now):
        camera = prop(self.combo, "review_camera")
        require(camera and camera.get_owner() == self.combo and self.controller.get_view_target() == self.combo,
                "The production review camera lost its view target")
        position = coords(self.manager.get_camera_location())
        rotation = rotation_values(self.manager.get_camera_rotation())
        fov = float(self.manager.get_fov_angle())
        require(all(map(math.isfinite, (*position, *rotation, fov))), "Invalid actual camera transform")
        weights = self.camera_weights()
        expected, since_fifth, since_sixth = self.expected_camera_weights(beat, now)
        require(max(abs(actual - planned) for actual, planned in zip(weights, expected)) <= .003,
                f"Unexpected K charge camera weights in {SKILLS[beat]} at {now}: {weights}, expected {expected}")
        current = self.expected_camera_view(beat, expected, since_fifth, since_sixth)
        previous = self.expected_camera_view(beat, *self.expected_camera_weights(beat, now - FIXED_FRAME))
        # Slate can sample the previous fixed-tick camera view. Require one entire matching view.
        matches = [lag for lag, (eye, aim, lens_fov, _, _) in enumerate((current, previous))
                   if math.dist(position, eye) < .8 and rotation_distance(rotation, aim) < .2
                   and abs(fov - lens_fov) < .1]
        require(matches, f"Unexpected K camera at {now:.5f} in {SKILLS[beat]}: "
                         f"actual {(position, rotation, fov)}, expected {current[:3]} or {previous[:3]}")
        nameplate = self.nameplate_position()
        expected_nameplate = FLURRY_NAMEPLATE_LOCAL_CM if beat == 2 else RANGE_NAMEPLATE_LOCAL_CM
        require(math.dist(nameplate, expected_nameplate) < .1,
                f"Wrong K nameplate position in {SKILLS[beat]}: {nameplate}, expected {expected_nameplate}")
        a, b = (coords(mesh.get_world_location()) for mesh in (attacker, defender))
        dx, dy = b[0] - a[0], b[1] - a[1]
        require(math.hypot(dx, dy) > 5.0, "The two fighters crossed or collapsed onto one another")
        side = (dx * (position[1] - a[1]) - dy * (position[0] - a[0])) / math.hypot(dx, dy)
        if "camera_side_sign" not in self.report:
            self.report["camera_side_sign"] = math.copysign(1, side)
        require(side * self.report["camera_side_sign"] > 30.0, f"Camera crossed the fighter axis in shot {beat}")
        return {"beat": beat, "world_seconds": now, "location_cm": position,
                "rotation_deg": rotation, "fov_deg": fov, "axis_side_cm": side,
                "authored_fov_deg": self.shots[beat]["fov"], "expected_fov_deg": current[2],
                "expected_location_cm": current[0], "expected_rotation_deg": current[1],
                "camera_sample_lag_frames": matches[0], "framing_amount": current[3], "framing_follow": current[4],
                "nameplate_local_cm": nameplate,
                "charge_grade": weights[0], "charge_lens": weights[1],
                "expected_charge_grade": expected[0], "expected_charge_lens": expected[1],
                "seconds_since_expected_fifth_hit": since_fifth, "seconds_since_expected_sixth_hit": since_sixth}

    def check_flurry_camera_curve(self):
        samples = [row for row in self.report["camera_samples"] if row["beat"] == 2]
        base = self.shots[2]["eye_cm"]
        pristine = [row for row in samples if row["seconds_since_expected_fifth_hit"] < FLURRY_CAMERA_BUILD[0]
                    and max(row["charge_grade"], row["charge_lens"], row["framing_amount"]) <= .001
                    and math.dist(row["location_cm"], base) < .8]
        peak = [row for row in samples if min(row["charge_grade"], row["charge_lens"]) >= .995
                and row["framing_amount"] >= .995 and row["framing_follow"] <= .001
                and math.dist(row["location_cm"], base) >= 100.0
                and abs(row["fov_deg"] - (row["authored_fov_deg"] - FLURRY_CAMERA_ZOOM_DEGREES)) < .1]
        wave = [row for row in samples if row["framing_follow"] >= .995 and row["framing_amount"] >= .995
                and row["seconds_since_expected_sixth_hit"] > FLURRY_CAMERA_FOLLOW[1] + FIXED_FRAME]
        lens_return = [row for row in samples if row["charge_grade"] >= .06 and row["charge_lens"] <= .001
                       and abs(row["fov_deg"] - row["authored_fov_deg"]) < .1]
        residual = [row for row in samples if FLURRY_CAMERA_GRADE_END[1] < row["seconds_since_expected_sixth_hit"]
                    <= FLURRY_CAMERA_RESIDUAL_END[0] and abs(row["charge_grade"] - FLURRY_CAMERA_RESIDUAL_STRENGTH) <= .003
                    and row["charge_lens"] <= .001]
        fading = [row for row in samples if row["seconds_since_expected_sixth_hit"] >= FLURRY_CAMERA_RETURN[1]
                  and .05 < row["charge_grade"] < FLURRY_CAMERA_RESIDUAL_STRENGTH - .03 and row["charge_lens"] <= .001
                  and row["framing_amount"] <= .001 and math.dist(row["location_cm"], base) < .8]
        clear = [row for row in samples if row["seconds_since_expected_sixth_hit"] >= FLURRY_CAMERA_RESIDUAL_END[1]
                 and max(row["charge_grade"], row["charge_lens"]) <= .001
                 and row["framing_amount"] <= .001 and math.dist(row["location_cm"], base) < .8
                 and abs(row["fov_deg"] - row["authored_fov_deg"]) < .1]
        require(pristine and peak and wave and lens_return and residual and fading and clear
                and math.dist(peak[0]["location_cm"], wave[0]["location_cm"]) >= 50.0,
                "Flurry camera did not demonstrate its neutral, charged, wave, lens-return, and recovered views")
        self.report["flurry_camera_curve"] = {"pristine": pristine[-1], "peak": peak[0],
                                             "wave": wave[0], "lens_return_before_grade": lens_return[0],
                                             "residual_hold": residual[0], "residual_fade_at_neutral_pose": fading[0],
                                             "fully_cleared": clear[0]}

    def hold_geometry(self, attacker, defender):
        a, b = (coords(mesh.get_world_location()) for mesh in (attacker, defender))
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        pose = DIRECTION["pose"](defender, POSE_BONES)
        metrics = DIRECTION["fall_metrics"](self.standing, pose, [dx / length, dy / length])
        DIRECTION["check_fall_geometry"](metrics, SKILLS[-1])
        return metrics

    def close_beat(self, next_start):
        row = self.report["beats"][-1]
        planned = self.shots[row["index"]]["linked_beat_duration_seconds"]
        observed = next_start - row["start_seconds"]
        require(abs(observed - planned) <= PHASE_TOLERANCE,
                f"{row['skill']} cut after {observed:.4f}s, expected {planned:.4f}s")
        require(len(row["reactions"]) == EXPECTED_HITS[row["index"]],
                f"{row['skill']} cut before its last reaction")
        if row["index"] == 2:
            require("early_finisher_orbit" in row, "Did not observe the wide torso orbit after Flurry pulse five")
            self.check_flurry_camera_curve()
        row.update(end_seconds=next_start, planned_duration_seconds=planned, observed_duration_seconds=observed,
                   observed_after_final_reaction_seconds=next_start - row["reactions"][-1]["world_seconds"])

    def numeric(self, now, beat, cycle, attacker, defender):
        if cycle <= self.start_counter:
            return
        counts = self.counts()
        locations = [coords(mesh.get_world_location()) for mesh in (attacker, defender)]
        if cycle > self.start_counter + 1:
            require(cycle == self.start_counter + 2 and beat == 0, "Loop did not return directly to Jab")
            require(self.beat == 2 and self.hold is not None, "The finisher was not held before looping")
            self.close_beat(float(prop(self.combo, "beat_start_time")))
            require(tuple(value - base for value, base in zip(counts, self.start_counts)) == (8, 8),
                    f"Expected exactly eight reactions and range pulses: {counts}, baseline {self.start_counts}")
            for index, row in enumerate(self.report["beats"]):
                require(len(row["reactions"]) == len(row["range_pulses"]) == EXPECTED_HITS[index],
                        f"Incorrect reactions or range pulses in beat {index}: {row}")
                layers = row["range_layers"]
                require(layers.get("neutral_before_first_contact")
                        and len(layers["pulses"]) == EXPECTED_HITS[index]
                        and all("first_visible_world_seconds" in pulse and "first_hidden_world_seconds" in pulse
                                for pulse in layers["pulses"]),
                        f"Not all {SKILLS[index]} contact layers appeared and cleared between contacts: {layers}")
                for hit, pulse in zip(row["reactions"], row["range_pulses"]):
                    require(abs(hit["world_seconds"] - pulse) <= FIXED_FRAME + .004,
                            f"Reaction is off range contact in beat {index}")
            require("motion_started_seconds" in self.report["beats"][0]["opening_gather"],
                    "The opening gather did not hand off to the real Jab")
            self.reset_baseline = counts
            self.mode = "reset"
            self.report["loop_reset_world_seconds"] = now
            self.reset_distances = [math.dist(location, first) for location, first in zip(locations, self.starting_locations)]
            return
        require(0 <= beat < 3, "An inactive state interrupted the single sequence")
        start = float(prop(self.combo, "beat_start_time"))
        if beat != self.beat:
            require(beat == self.beat + 1, f"Unexpected shot order {self.beat} to {beat}")
            if self.beat >= 0:
                self.close_beat(start)
            self.beat = beat
            data = prop(self.combo, "range_attack_data")
            require(asset_path(data) == self.shots[beat]["skill"] and
                    asset_path(prop(self.combo, "preview_animation")) == self.shots[beat]["montage"],
                    f"Actual combo playback differs from saved original at beat {beat}")
            range_layers = {"geometry": self.guide_geometry(beat, locations[0]), "pulses": [],
                            "neutral_material": asset_path(self.range_guide().get_material(0))}
            self.report["beats"].append({"index": beat, "skill": data.get_name(), "start_seconds": start,
                                         "reactions": [], "range_pulses": [], "range_phase_errors_seconds": [],
                                         "range_layers": range_layers})
            if beat == 0:
                self.starting_locations = locations
                self.standing = DIRECTION["pose"](defender, POSE_BONES)
                self.hold = None
            else:
                drift = [math.dist(location, last) for location, last in zip(locations, self.last_locations)]
                require(drift[0] < 15.0 and drift[1] < 1.0, f"A fighter teleported across cut {beat}: {drift}")
                total_step = math.dist(locations[0], self.starting_locations[0])
                expected_step = sum(shot["step_cm"] for shot in self.shots[:beat])
                require(abs(total_step - expected_step) < 3.0,
                        f"Cut {beat} lost the preceding advance: measured {total_step:.2f}, authored {expected_step:.2f} cm")
                self.report["beats"][-1].update(component_step_at_cut_cm=drift,
                                                 cumulative_attacker_advance_cm=total_step,
                                                 expected_attacker_advance_cm=expected_step)
            self.check_review_focus(f"active_beat_{beat}", active=True)
        self.last_locations = locations
        row = self.report["beats"][beat]
        shot = self.shots[beat]
        motion_start = float(prop(self.combo, "last_cycle_start_time"))
        if beat == 0:
            self.sample_opening_gather(now, start, motion_start, counts, attacker, row)
        changes = tuple(value - previous for value, previous in zip(counts, self.previous_counts))
        require(all(delta in (0, 1) for delta in changes), f"Dropped or repeated a fixed-step pulse: {changes}")
        if changes[0]:
            stamp = float(prop(self.combo, "last_defender_reaction_time"))
            clip = asset_path(prop(self.combo, "last_defender_reaction_asset"))
            pulse = len(row["reactions"]) + 1
            require(pulse <= EXPECTED_HITS[beat], f"Unscheduled reaction in {SKILLS[beat]}")
            expected = shot["finisher_asset" if beat == 2 and pulse == 6 else "hit_asset"]
            require(expected and clip == expected, f"Wrong reaction {clip} for {SKILLS[beat]} pulse {pulse}")
            delay = shot["linked_impact_delays_seconds"][pulse - 1]
            error = stamp - start - delay
            require(abs(error) <= PHASE_TOLERANCE,
                    f"Impact pulse {pulse} in {SKILLS[beat]} missed its linked cue by {error:.4f}s")
            lead = shot["motion_lead_seconds"]
            motion_error = stamp - motion_start - (delay - lead)
            require(motion_start >= start - .001 and abs(motion_error) <= PHASE_TOLERANCE,
                    f"{SKILLS[beat]} impact {pulse} missed the linked motion clock by {motion_error:.4f}s")
            authored_nominal = shot["range_delays_seconds"][pulse - 1] - lead
            effective_rate = shot["authored_effective_animation_rate"]
            expected_position = authored_nominal * effective_rate
            position = float(attacker.get_position())
            require(abs(position - expected_position) <= PHASE_TOLERANCE * effective_rate,
                    f"{SKILLS[beat]} impact {pulse} sampled animation at {position:.4f}s, expected {expected_position:.4f}s")
            row["reactions"].append({"world_seconds": stamp, "asset": clip, "phase_error_seconds": error,
                                     "motion_relative_error_seconds": motion_error,
                                     "authored_pose_seconds": expected_position, "observed_pose_seconds": position,
                                     "launch": self.runtime_cue(beat, pulse, stamp, "launches"),
                                     "impact": self.runtime_cue(beat, pulse, stamp, "impacts")})
        if changes[1]:
            stamp = float(prop(self.combo, "last_range_pulse_time"))
            pulse = len(row["range_pulses"])
            require(pulse < EXPECTED_HITS[beat], f"Unscheduled range pulse in {SKILLS[beat]}")
            schedule = shot["linked_range_delays_seconds"]
            error = stamp - start - schedule[pulse]
            require(abs(error) <= PHASE_TOLERANCE,
                    f"Range pulse {pulse + 1} in {SKILLS[beat]} missed its linked contact by {error:.4f}s")
            motion_error = stamp - motion_start - (schedule[pulse] - shot["motion_lead_seconds"])
            require(motion_start >= start - .001 and abs(motion_error) <= PHASE_TOLERANCE,
                    f"{SKILLS[beat]} range pulse {pulse + 1} missed the linked motion clock by {motion_error:.4f}s")
            row["range_pulses"].append(stamp)
            row["range_phase_errors_seconds"].append(error)
            row.setdefault("range_motion_relative_errors_seconds", []).append(motion_error)
            hold = min(PULSE_HOLD, .55 * (schedule[pulse + 1] - schedule[pulse])) if pulse + 1 < len(schedule) else PULSE_HOLD
            row["range_layers"]["pulses"].append({"index": pulse + 1, "world_seconds": stamp, "hold_seconds": hold})
        self.sample_guide(beat, now, row)
        if beat != 2 or len(row["reactions"]) < 5:
            self.finisher_light(f"before Flurry charge in beat {beat}", active=False)
        elif len(row["reactions"]) == 5 and now - row["reactions"][-1]["world_seconds"] <= .40:
            self.finisher_light("early fifth-hit recovery before the charge light", active=False)
        self.previous_counts = counts
        if now - start >= .033:
            camera = self.camera(beat, attacker, defender, now)
            self.report["camera_samples"].append(camera)
            if beat not in self.range_projection_baselines:
                require(abs(camera["fov_deg"] - camera["authored_fov_deg"]) < .1,
                        f"Cannot establish a neutral range projection for beat {beat}")
                size = self.controller.get_viewport_size()
                require(min(size) > 0, "PIE viewport has no size")
                geometry = row["range_layers"]["geometry"]
                corners = self.projected_range_corners(geometry, size)
                self.range_projection_baselines[beat] = corners
                if beat == 2:
                    self.flurry_range_focal_px = self.calibrate_flurry_range(geometry, corners, camera)
                    row["range_layers"]["neutral_focal_px"] = self.flurry_range_focal_px
        if beat == 2 and len(row["reactions"]) == 5 and "early_finisher_orbit" not in row:
            age = now - row["reactions"][-1]["world_seconds"]
            if EARLY_ORBIT_AGE_WINDOW[0] <= age <= EARLY_ORBIT_AGE_WINDOW[1]:
                orbit = self.check_flurry_orbit_capture("flurry-orbit-early", attacker)
                row["early_finisher_orbit"] = {"world_seconds": now, "age_since_fifth_hit_seconds": age,
                                              **self.flurry_orbit_timing(age), **orbit}
                row["early_finisher_light"] = self.charged_light("early Flurry orbit", attacker)
        if beat == 2 and changes[0] and len(row["reactions"]) == 6:
            self.check_review_focus("active_flurry_release", active=True)
        if beat == 2 and len(row["reactions"]) == 6 and now - row["reactions"][-1]["world_seconds"] >= .85:
            self.hold = self.hold_geometry(attacker, defender)
            self.report["finisher_hold"] = {"world_seconds": now, "age_seconds": now - row["reactions"][-1]["world_seconds"],
                                            "finisher_light": self.finisher_light("settled Flurry recovery", active=False),
                                            **self.hold}

    def check_reset(self, now, attacker, defender):
        pose = DIRECTION["pose"](defender, POSE_BONES)
        standing_height = self.standing["head"][2] - self.standing["pelvis"][2]
        head_above_pelvis = pose["head"][2] - pose["pelvis"][2]
        require(max(self.reset_distances) < 5.0 and head_above_pelvis > standing_height - 9.0,
                f"Loop did not reset the existing fighter pair: head offset {head_above_pelvis}, components {self.reset_distances}")
        self.report["loop_reset"] = {"component_drift_cm": self.reset_distances,
                                     "defender_head_cm_above_pelvis": head_above_pelvis,
                                     "camera": self.camera(0, attacker, defender, now)}

    def screen_position(self, world_point, label, size):
        point = self.controller.project_world_location_to_screen(world_point)
        require(point is not None, f"Could not project {label}")
        x, y = float(point.x) * WIDTH / size[0], float(point.y) * HEIGHT / size[1]
        require(6 <= x <= WIDTH - 6 and 6 <= y <= HEIGHT - 6, f"Camera crops {label} at ({x:.1f}, {y:.1f})")
        return [x, y]

    def screen_positions(self, mesh, size):
        return {bone: self.screen_position(mesh.get_socket_location(bone), bone, size) for bone in VIEW_BONES}

    def projected_range_corners(self, geometry, size):
        return [self.screen_position(unreal.Vector(*point), f"range corner {index + 1}", size)
                for index, point in enumerate(geometry["corners_world_cm"])]

    def range_camera_coordinates(self, geometry, camera):
        pitch, yaw, roll = camera["rotation_deg"]
        view = unreal.Rotator(pitch=pitch, yaw=yaw, roll=roll)
        forward, right, up = (coords(get_axis(view)) for get_axis in (
            unreal.MathLibrary.get_forward_vector, unreal.MathLibrary.get_right_vector, unreal.MathLibrary.get_up_vector))
        points = []
        for corner in geometry["corners_world_cm"]:
            offset = [value - eye for value, eye in zip(corner, camera["location_cm"], strict=True)]
            depth, x, y = (sum(value * axis for value, axis in zip(offset, direction, strict=True))
                           for direction in (forward, right, up))
            require(depth > 1.0, "The range polygon fell behind the actual camera")
            points.append((x / depth, -y / depth))
        return points

    def calibrate_flurry_range(self, geometry, screen_corners, camera):
        # The native viewport and the 720p capture may use different aspect ratios.
        # Measure the neutral focal lengths once, then project the live world polygon independently.
        points = self.range_camera_coordinates(geometry, camera)
        center = (WIDTH * .5, HEIGHT * .5)
        focal = []
        for axis, middle in enumerate(center):
            ratios = [point[axis] for point in points]
            denominator = sum(value * value for value in ratios)
            require(denominator > 1e-6, "The neutral range does not calibrate the camera projection")
            focal.append(sum(value * (corner[axis] - middle)
                             for value, corner in zip(ratios, screen_corners, strict=True)) / denominator)
        require(min(focal) > 0.0, f"Invalid measured focal lengths {focal}")
        return focal

    def range_projection_scale(self, beat, geometry, screen_corners, camera):
        neutral_fov = math.radians(camera["authored_fov_deg"])
        current_fov = math.radians(camera["fov_deg"])
        scale = math.tan(neutral_fov * .5) / math.tan(current_fov * .5)
        center = (WIDTH * .5, HEIGHT * .5)
        if beat == 2:
            points = self.range_camera_coordinates(geometry, camera)
            expected = [[c + component * focal * scale
                         for c, component, focal in zip(center, point, self.flurry_range_focal_px, strict=True)]
                        for point in points]
        else:
            baseline = self.range_projection_baselines[beat]
            expected = [[c + (value - c) * scale for value, c in zip(point, center, strict=True)] for point in baseline]
        error = max(math.dist(actual, predicted) for actual, predicted in zip(screen_corners, expected, strict=True))
        require(error <= 3.0, f"Range corners diverged from the live camera in {SKILLS[beat]}: "
                              f"{screen_corners}, expected {expected}")
        return {"projection_scale": scale, "predicted_corners_px": expected, "projection_max_error_px": error}

    def flurry_pose(self, mesh, size):
        spine = "spine_05" if mesh.does_socket_exist("spine_05") else "spine_03"
        bones = {bone: mesh.get_socket_location(bone) for bone in ("pelvis", spine, *GATHER_HANDS, *FLURRY_FEET)}
        return {"animation_position_seconds": float(mesh.get_position()), "upper_spine_bone": spine,
                "bones_world_cm": {bone: coords(point) for bone, point in bones.items()},
                "feet_screen_px": {bone: self.screen_position(bones[bone], bone, size) for bone in FLURRY_FEET}}

    def flurry_orbit_timing(self, time_since_fifth_hit):
        shot = self.shots[2]
        orbit_lead = shot["linked_finisher_orbit_lead_seconds"]
        until_charge_end = shot["linked_finisher_charge_seconds"] - time_since_fifth_hit
        progress = (orbit_lead - until_charge_end) / (orbit_lead - FINISHER_ORBIT_END_LEAD_SECONDS)
        return {"seconds_until_charge_end": until_charge_end, "normalized_progress": progress}

    def capture(self, now, beat, attacker, defender):
        if self.pending:
            label = CAPTURES[self.capture_index][1]
            require(time.monotonic() < self.command_clock, f"Timed out waiting for {label}")
            if not complete_png(self.output / f"{label}.png"):
                return
            self.pending["completed_world_seconds"] = now
            self.report["screenshots"][label] = self.pending
            self.pending = None
            self.capture_index += 1
            unreal.GameplayStatics.set_global_time_dilation(self.world, self.initial_dilation)
        if self.capture_index == len(CAPTURES):
            self.mode = "range_off_press"
            self.command_clock = time.monotonic() + 5.0
            self.set_review_key(True, "G")
            return
        target, label = CAPTURES[self.capture_index]
        if beat != target:
            return
        count = self.counts()[0] - self.reset_baseline[0]
        age = now - float(prop(self.combo, "last_defender_reaction_time"))
        start = float(prop(self.combo, "beat_start_time"))
        shot = self.shots[beat]
        orbit_timing = self.flurry_orbit_timing(age) if beat == 2 and count == 7 else None
        if label == "jab-gather":
            ready = count == 0 and self.counts()[1] == self.reset_baseline[1] and .185 <= now - start <= .315 \
                and float(prop(self.combo, "last_cycle_start_time")) < start
        elif label == "jab-dust":
            ready = count == 1 and .125 <= age <= .150
        elif label == "cross-lift":
            ready = count == 2 and .022 <= age <= .046
        elif label == "cross-contact":
            ready = count == 2 and .062 <= age <= .16
        elif label == "cross-smoke":
            ready = count == 2 and .225 <= age <= .275
        elif label == "flurry-weight":
            first, last = shot["linked_finisher_weight_window_seconds"]
            ready = orbit_timing is not None and first <= now - start <= last
        elif label == "flurry-ready":
            ready = orbit_timing is not None and .56 <= orbit_timing["normalized_progress"] <= .63
        elif label == "flurry-orbit-late":
            ready = orbit_timing is not None and .068 <= orbit_timing["seconds_until_charge_end"] <= .096
        elif label == "flurry-drive":
            last = shot["linked_impact_delays_seconds"][-1]
            ready = count == 7 and last - .042 <= now - start <= last - .025
        elif label == "flurry-release-onset":
            ready = count == 8 and .015 <= age <= .033
        elif label == "flurry-contact":
            ready = count == 8 and .035 <= age <= .065
        elif label == "flurry-release":
            ready = count == 8 and .095 <= age <= .129
        elif label == "flurry-follow-through":
            ready = count == 8 and .167 <= age <= .185
        elif label == "flurry-ground":
            ready = count == 8 and .200 <= age <= .234
        elif label == "flurry-aftermath":
            ready = count == 8 and .345 <= age <= .379
        elif label == "flurry-scorch":
            ready = count == 8 and .510 <= age <= .545
        elif label == "flurry-held":
            ready = count == 8 and age >= .85
        else:
            ready = count == beat + 1 and .055 <= age <= .16
        if not ready:
            return
        actual_camera = self.camera(beat, attacker, defender, now)
        size = self.controller.get_viewport_size()
        require(min(size) > 0, "PIE viewport has no size")
        attacker_screen, defender_screen = self.screen_positions(attacker, size), self.screen_positions(defender, size)
        require(abs(attacker_screen["pelvis"][0] - defender_screen["pelvis"][0]) > 32.0,
                f"The camera doesn't separate the fighter pair in {label}")
        guide = self.range_guide()
        contact_visible = RANGES["has_contact_layer"](guide)
        require(guide.is_visible() and not prop(guide, "hidden_in_game")
                and contact_visible == (label.endswith("-contact") or label in (
                    "jab-dust", "cross-lift", "flurry-release-onset", "flurry-release")),
                f"Wrong physical range section at {label}")
        geometry = self.report["beats"][beat]["range_layers"]["geometry"]
        screen_corners = self.projected_range_corners(geometry, size)
        projection = self.range_projection_scale(beat, geometry, screen_corners, actual_camera)
        self.pending = {"file": f"{label}.png", "camera": actual_camera, "beat_elapsed_seconds": now - start,
                        "last_reaction_age_seconds": age, "defender_reactions_this_cycle": count,
                        "range": {"neutral_visible": True, "contact_visible": contact_visible,
                                  "corners_px": screen_corners, **projection},
                        "attacker_screen_px": attacker_screen, "defender_screen_px": defender_screen,
                        "flurry_orbit": self.check_flurry_orbit_capture(label, attacker)}
        if label == "jab-gather":
            gather = self.opening_gather_geometry(attacker)
            require(gather is not None, "Gather capture has no bounded procedural geometry at both wrist sockets")
            self.pending["opening_gather"] = gather
            self.pending["attacker_animation_position_seconds"] = float(attacker.get_position())
            self.pending["hands_screen_px"] = {bone: self.screen_position(attacker.get_socket_location(bone), bone, size)
                                                for bone in GATHER_HANDS}
        if label in ("cross-lift", "cross-contact"):
            wrists = {bone: attacker.get_socket_location(bone) for bone in GATHER_HANDS}
            upper = wrists["hand_r"] + unreal.Vector(0, 0, 100)
            self.pending["vertical_reference"] = {
                "wrists_world_cm": {bone: coords(point) for bone, point in wrists.items()},
                "wrists_screen_px": {bone: self.screen_position(point, bone, size) for bone, point in wrists.items()},
                "right_wrist_plus_100_cm_world": coords(upper),
                "right_wrist_plus_100_cm_screen": self.screen_position(upper, "right wrist vertical reference", size),
            }
        if label.startswith("flurry-"):
            self.pending["attacker_pose"] = self.flurry_pose(attacker, size)
        if label in ORBIT_CAPTURES:
            self.pending["flurry_orbit"].update(orbit_timing)
            self.pending["finisher_light"] = self.charged_light(label, attacker)
        show_launch_light = label in ("flurry-release-onset", "flurry-contact", "flurry-release")
        sample_fading_launch = self.capture_finisher_sim_cache and label in (
            "flurry-follow-through", "flurry-ground", "flurry-aftermath")
        if show_launch_light or sample_fading_launch:
            stamp = float(prop(self.combo, "last_defender_reaction_time"))
            launch = self.runtime_cue(beat, EXPECTED_HITS[beat], stamp, "launches")
            if show_launch_light:
                self.pending["finisher_light"] = self.released_light(label, now, launch)
            if self.capture_finisher_sim_cache:
                component = prop(self.combo, "phase_components")[launch["cue_index"]]
                launch["sim_cache"] = self.finisher_sim_cache(component)
            self.pending["launch"] = launch
        if label in ("flurry-release-onset", "flurry-contact", "flurry-release", "flurry-ground"):
            stamp = float(prop(self.combo, "last_defender_reaction_time"))
            impact = self.runtime_cue(beat, EXPECTED_HITS[beat], stamp, "impacts")
            if label == "flurry-release-onset":
                drive = self.report["screenshots"]["flurry-drive"]
                drive["seconds_from_final_reaction"] = drive["camera"]["world_seconds"] - stamp
            if label in ("flurry-release-onset", "flurry-contact"):
                require(impact["active_observed"], f"The final impact was inactive at {label}")
            self.pending["impact"] = impact
        if label in ("flurry-release", "flurry-follow-through", "flurry-ground", "flurry-aftermath",
                     "flurry-scorch", "flurry-held"):
            self.pending["ground_geometry"] = self.flurry_ground_geometry(label)
        if label in HAZE_CAPTURES:
            self.pending["ground_haze"] = self.ground_haze(label)
        if label in ("flurry-ground", "flurry-aftermath", "flurry-scorch", "flurry-held"):
            self.pending["finisher_light"] = self.finisher_light(label, active=False)
        if label == "flurry-held":
            self.pending["fall_geometry"] = self.hold_geometry(attacker, defender)
        self.command_clock = time.monotonic() + 22.0
        unreal.GameplayStatics.set_global_time_dilation(self.world, .025)
        filename = (self.output / f"{label}.png").as_posix()
        unreal.SystemLibrary.execute_console_command(self.world, f'HighResShot {WIDTH}x{HEIGHT} filename="{filename}"', self.controller)

    def sample_range_toggle(self):
        require(time.monotonic() < self.command_clock, f"G did not finish the range toggle at {self.mode}")
        require(self.controller.get_view_target() == self.combo, "G changed the production K camera")
        if self.mode.endswith("_press"):
            self.set_review_key(False)
            self.mode = self.mode.removesuffix("_press")
            return
        guide = self.range_guide()
        visible = guide.is_visible() and not prop(guide, "hidden_in_game")
        beat = int(prop(self.combo, "active_beat_index"))
        if self.mode == "range_off":
            if "range_toggle" not in self.report:
                if visible:
                    return
                self.report["range_toggle"] = {"off_beat": beat, "off_counts": self.counts()}
                self.check_review_focus("g_range_hidden", active=True)
            require(not visible, "Range guide became visible again without G")
            if beat == self.report["range_toggle"]["off_beat"]:
                return
            self.report["range_toggle"]["still_hidden_after_cut"] = beat
            self.mode = "range_on_press"
            self.command_clock = time.monotonic() + 5.0
            self.set_review_key(True, "G")
        elif visible:
            self.report["range_toggle"].update(on_beat=beat, on_counts=self.counts())
            self.check_review_focus("g_range_restored", active=True)
            self.mode = "orbit_cancel_wait"
            self.command_clock = time.monotonic() + 15.0

    def sample_orbit_cancel(self, now, beat):
        require(time.monotonic() < self.command_clock, f"K did not complete Flurry orbit interruption at {self.mode}")
        if self.mode == "orbit_cancel_wait":
            require(self.controller.get_view_target() == self.combo, "Flurry interruption lost its review camera")
            if beat != 2:
                return
            planned = float(prop(self.combo, "beat_start_time")) + self.shots[2]["linked_impact_delays_seconds"][-1]
            if not .14 <= planned - now <= .23:
                return
            orbit = self.flurry_orbit_geometry()
            require(orbit["triangles"] > 0, "Attempted to interrupt without an active Flurry orbit")
            weights = self.camera_weights()
            fov = float(self.manager.get_fov_angle())
            location = coords(self.manager.get_camera_location())
            nameplate = self.nameplate_position()
            require(min(weights) >= .995 and abs(fov - (self.shots[2]["fov"] - FLURRY_CAMERA_ZOOM_DEGREES)) < .1,
                    "Attempted to interrupt without active charge grading and zoom")
            require(math.dist(location, self.shots[2]["eye_cm"]) >= 100.0
                    and math.dist(nameplate, FLURRY_NAMEPLATE_LOCAL_CM) < .1,
                    "Attempted to interrupt without the Flurry camera and nameplate in their authored pose")
            light = self.finisher_light("K interruption request", active=True)
            self.report["flurry_orbit_cancel"] = {"requested_world_seconds": now, "planned_final_world_seconds": planned,
                                                 "triangles_before": orbit["triangles"], "pulse_counts_before": self.counts(),
                                                 "camera_weights_before": weights, "fov_before_deg": fov,
                                                 "camera_location_before_cm": location, "nameplate_before_cm": nameplate,
                                                 "finisher_light_before": light}
            self.mode = "orbit_cancel_restore"
            self.command_clock = time.monotonic() + 5.0
            self.set_review_key(True)
            return
        cancel = self.report["flurry_orbit_cancel"]
        if self.mode == "orbit_cancel_restore":
            if self.controller.get_view_target() != self.previous_view:
                return
            self.set_review_key(False)
            self.report["restored_view_target"] = self.previous_view.get_name()
            self.check_review_focus("after_k_cancel", active=False)
            self.mode = "orbit_cancel_clear"
        require(beat < 0 and self.controller.get_view_target() == self.previous_view,
                "K did not clear the interrupted Flurry review")
        triangles = self.flurry_orbit_geometry()["triangles"]
        require(triangles == 0 and self.counts() == cancel["pulse_counts_before"],
                "Flurry orbit or a deferred pulse persisted after K cancellation")
        weights = self.camera_weights()
        require(max(weights) <= .001, f"Flurry charge camera weights persisted after pressing K: {weights}")
        light = self.finisher_light("K interruption cleanup", active=False)
        cancel.setdefault("cleared_world_seconds", now)
        fov = float(self.manager.get_fov_angle())
        if now >= cancel["cleared_world_seconds"] + 2 * FIXED_FRAME:
            require(abs(fov - self.initial_camera_fov) < .15, f"K did not restore the original camera FOV: {fov:.3f}°")
        nameplate = self.nameplate_position()
        require(math.dist(nameplate, RANGE_NAMEPLATE_LOCAL_CM) < .1,
                f"K did not restore the normal nameplate position: {nameplate}")
        if now >= cancel["planned_final_world_seconds"] + .12:
            cancel.update(verified_until_world_seconds=now, triangles_after=triangles, pulse_counts_after=self.counts(),
                          camera_weights_after=weights, fov_after_deg=fov, finisher_light_after=light,
                          camera_location_after_cm=coords(self.manager.get_camera_location()),
                          camera_rotation_after_deg=rotation_values(self.manager.get_camera_rotation()),
                          nameplate_after_cm=nameplate)
            self.mode = "external_focus_enter"
            self.command_clock = time.monotonic() + 5.0
            self.set_review_key(True)

    def sample_external_focus_loss(self, now):
        require(time.monotonic() < self.command_clock, f"External view transition did not finish at {self.mode}")
        if self.mode == "external_focus_enter":
            if self.controller.get_view_target() != self.combo:
                return
            self.set_review_key(False)
            self.check_review_focus("before_external_view_change", active=True)
            self.report["review_focus"]["external_blend"] = {"requested_seconds": now, "duration_seconds": .12}
            self.controller.set_view_target_with_blend(self.previous_view, .12)
            require(self.controller.get_view_target() == self.previous_view, "External blend did not replace the K view target")
            self.check_review_focus("at_external_view_change", active=False)
            self.mode = "external_focus_settled"
            return
        report = self.report["review_focus"]["external_blend"]
        if now - report["requested_seconds"] >= report["duration_seconds"] + 2 * FIXED_FRAME:
            require(self.controller.get_view_target() == self.previous_view and max(self.camera_weights()) <= .001,
                    "The K presentation persisted after the external camera blend")
            self.check_review_focus("after_external_view_blend", active=False)
            report["verified_seconds"] = now
            self.finish()

    def tick(self, _delta):
        if self.in_tick:
            return
        self.in_tick = True
        try:
            require(time.monotonic() < self.deadline, f"Timed out at {self.mode}, beat {self.beat}, captures {self.capture_index}")
            world = self.editor.get_game_world()
            if not self.world:
                if world:
                    self.enter_pie(world)
                return
            require(world == self.world, "The hidden PIE world changed during QA")
            if self.mode == "activate":
                require(time.monotonic() < self.command_clock, "K did not activate the review camera")
                if self.controller.get_view_target() != self.combo:
                    return
                self.set_review_key(False)
                self.mode = "numeric"
            if self.mode.startswith("range_"):
                self.sample_range_toggle()
                return
            now = float(unreal.GameplayStatics.get_time_seconds(world))
            if self.pose_clock == now and not self.pending:
                return
            self.pose_clock = now
            beat = int(prop(self.combo, "active_beat_index"))
            if self.mode.startswith("orbit_cancel_"):
                self.sample_orbit_cancel(now, beat)
                return
            if self.mode.startswith("external_focus_"):
                self.sample_external_focus_loss(now)
                return
            cycle = int(prop(self.combo, "combo_start_count"))
            if self.mode == "numeric" and cycle <= self.start_counter:
                return
            attacker, defender = self.players()
            if self.mode == "numeric":
                self.numeric(now, beat, cycle, attacker, defender)
            elif self.mode == "reset":
                if now - self.report["loop_reset_world_seconds"] >= .033:
                    self.check_reset(now, attacker, defender)
                    self.mode = "capture"
            else:
                self.capture(now, beat, attacker, defender)
        except Exception:
            self.finish(traceback.format_exc())
        finally:
            self.in_tick = False

    def finish(self, error=None):
        active_world = self.world and self.editor.get_game_world() == self.world
        if active_world and self.pressed_key:
            self.set_review_key(False)
        if active_world and self.pending:
            unreal.GameplayStatics.set_global_time_dilation(self.world, self.initial_dilation)
        if self.handle is not None:
            unreal.unregister_slate_post_tick_callback(self.handle)
            self.handle = None
        if self.pie_requested:
            self.levels.editor_request_end_play()
            self.pie_requested = False
        self.report["passed"] = error is None
        if error:
            self.report["error"] = error
        self.receipt.write_text(json.dumps(self.report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if error:
            unreal.log_error(f"KNUCKLE_COMBO_REVIEW_FAILED report={self.receipt}\n{error}")
        else:
            unreal.log(f"KNUCKLE_COMBO_REVIEW_PASSED beats=3 hits=8 range_pulses=8 screenshots={len(CAPTURES)} report={self.receipt}")


def main():
    path = os.environ.get("ROGUE_KNUCKLE_COMBO_REVIEW_QA_DIR")
    require(path and Path(path).is_absolute() and '"' not in path, "Set a fresh absolute Knuckle combo QA directory")
    output = Path(path).resolve()
    output.mkdir(parents=True, exist_ok=True)
    runner = ComboReview(output)
    require(not runner.receipt.exists() and not list(output.glob("*.png")), f"Preserve prior QA in {output}")
    try:
        runner.start()
    except Exception:
        runner.finish(traceback.format_exc())

    def quit_after_pie(_delta):
        if runner.receipt.is_file() and not runner.levels.is_in_play_in_editor():
            unreal.unregister_slate_post_tick_callback(quit_handle)
            unreal.SystemLibrary.execute_console_command(runner.editor.get_editor_world(), "QUIT_EDITOR")

    if os.environ.get("ROGUE_KNUCKLE_COMBO_REVIEW_QA_QUIT", "1") == "1":
        quit_handle = unreal.register_slate_post_tick_callback(quit_after_pie)


if __name__ == "__main__":
    main()

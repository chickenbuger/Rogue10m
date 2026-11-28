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
BOXING = DIRECTION["BOXING"]
LEVEL, STATION_CLASS = BOXING["LEVEL"], BOXING["STATION_CLASS"]
COMBO_CLASS = "/Script/Rogue10m.Rogue10mKnuckleComboReviewStation"
WIDTH, HEIGHT = BOXING["WIDTH"], BOXING["HEIGHT"]
prop, coords, require = BOXING["prop"], BOXING["coords"], BOXING["require"]
asset_path = BOXING["asset_path"]
complete_png = DIRECTION["complete_png"]
POSE_BONES, VIEW_BONES = DIRECTION["POSE_BONES"], DIRECTION["VIEW_BONES"]
SKILLS = tuple(f"DA_Attack_Knuckle_Primary{index:02d}" for index in (1, 2, 3))
EXPECTED_HITS = (1, 1, 6)
PHASE_TOLERANCE = .085
CAPTURES = ((0, "jab-contact"), (1, "cross-contact"), (2, "flurry-ready"), (2, "flurry-ground"), (2, "flurry-held"))


def rotation_values(rotation):
    return [float(rotation.pitch), float(rotation.yaw), float(rotation.roll)]


def rotation_distance(first, second):
    return max(abs((a - b + 180.0) % 360.0 - 180.0) for a, b in zip(first, second))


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


class ComboReview:
    def __init__(self, output):
        self.output = output
        self.receipt = output / "knuckle-combo-review.json"
        self.levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        self.combo_class = unreal.load_class(None, COMBO_CLASS)
        self.station_class = unreal.load_class(None, STATION_CLASS)
        self.report = {"map": LEVEL, "input": "programmatic K press and release through the PIE PlayerController input path",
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
        self.beat = -1
        self.key_down = False
        self.mode = "initialize"

    def config(self, combo):
        sources, views = prop(combo, "combo_sources"), prop(combo, "shot_views")
        require(len(sources) == len(views) == 3, "Saved combo must use three sources and three shots")
        require(len({source.get_name() for source in sources if source}) == 3, "Duplicate original source")
        rows = []
        for index, (source, shot) in enumerate(zip(sources, views)):
            require(source.get_class() == self.station_class, "Combo references a derived or unrelated station")
            data = prop(source, "range_attack_data")
            require(data and data.get_name() == SKILLS[index], f"Wrong source order for beat {index}")
            montage = prop(source, "preview_animation")
            require(isinstance(montage, unreal.AnimMontage) and montage == prop(data, "attack_montage"),
                    f"Stale boxing animation in {SKILLS[index]}")
            require(int(prop(data, "hit_count")) == EXPECTED_HITS[index], f"Wrong authored hit count in {SKILLS[index]}")
            effects = prop(source, "phase_cues")
            impacts = [float(prop(effect, "delay")) for effect in effects if str(prop(effect, "phase")).startswith("Impact")]
            require(len(impacts) == EXPECTED_HITS[index], f"Wrong original impact schedule in {SKILLS[index]}")
            lead = max(0.0, *(-float(prop(effect, "delay")) for effect in effects if prop(effect, "system")))
            transform = combo.get_actor_transform()
            eye = unreal.MathLibrary.transform_location(transform, prop(shot, "eye"))
            aim = unreal.MathLibrary.transform_location(transform, prop(shot, "aim"))
            fov = float(prop(shot, "field_of_view"))
            require(20 < fov < 90 and (aim - eye).length() > 50, f"Invalid shot for {SKILLS[index]}")
            rows.append({"source": source.get_name(), "skill": asset_path(data), "montage": asset_path(montage),
                         "eye_cm": coords(eye), "aim_cm": coords(aim), "fov": fov,
                         "rotation": rotation_values(unreal.MathLibrary.find_look_at_rotation(eye, aim)),
                         "impact_delays_seconds": [lead + delay for delay in impacts],
                         "range_delays_seconds": [lead + delay for delay in range_delays(source, data, montage, EXPECTED_HITS[index])],
                         "step_cm": float(prop(data, "grounded_combo_step_distance")),
                         "hit_asset": asset_path(prop(source, "preview_defender_hit")),
                         "finisher_asset": asset_path(prop(source, "preview_defender_finisher"))})
        require(all(math.dist(a["eye_cm"], b["eye_cm"]) > 5 or abs(a["fov"] - b["fov"]) > 1
                    or rotation_distance(a["rotation"], b["rotation"]) > 1 for a, b in zip(rows, rows[1:])),
                "Each authored camera cut must change framing")
        return rows

    def start(self):
        require(self.combo_class and self.station_class, "Cannot load Knuckle combo and SkillReview classes")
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
        self.previous_view = self.controller.get_view_target()
        require(self.previous_view != self.combo, "Camera was active before opting in")
        self.start_counts = self.counts()
        self.previous_counts = self.start_counts
        self.start_counter = int(prop(self.combo, "combo_start_count"))
        self.initial_dilation = game.get_global_time_dilation(world)
        require(abs(self.initial_dilation - 1.) < .001, "Numeric proof must run at normal game speed")
        self.mode = "activate"
        self.command_clock = time.monotonic() + 5.0
        self.set_review_key(True)

    def set_review_key(self, pressed):
        if pressed == self.key_down:
            return
        self.key_down = pressed
        command = "Input.+key K" if pressed else "Input.-key K"
        self.report["keyboard"].append({"phase": self.mode, "command": command,
                                       "world_seconds": float(unreal.GameplayStatics.get_time_seconds(self.world))})
        unreal.SystemLibrary.execute_console_command(self.world, command, self.controller)

    def counts(self):
        return (int(prop(self.combo, "defender_reaction_count")), int(prop(self.combo, "range_pulse_count")))

    def players(self):
        attacker = prop(self.combo, "preview_mesh_component")
        defender = prop(self.combo, "defender_mesh_component")
        require(attacker and defender and attacker.is_visible() and defender.is_visible(), "Expected a visible fighter pair")
        ids = (attacker.get_path_name(), defender.get_path_name())
        if "pair" not in self.report:
            self.report["pair"] = ids
        require(ids == self.report["pair"], "A beat replaced one of the two existing fighter components")
        return attacker, defender

    def camera(self, beat, attacker, defender, now):
        camera = prop(self.combo, "review_camera")
        require(camera and camera.get_owner() == self.combo and self.controller.get_view_target() == self.combo,
                "The production review camera lost its view target")
        position = coords(self.manager.get_camera_location())
        rotation = rotation_values(self.manager.get_camera_rotation())
        fov = float(self.manager.get_fov_angle())
        require(all(map(math.isfinite, (*position, *rotation, fov))), "Invalid actual camera transform")
        shot = self.shots[beat]
        require(math.dist(position, shot["eye_cm"]) < 0.8 and rotation_distance(rotation, shot["rotation"]) < 0.2
                and abs(fov - shot["fov"]) < 0.1, f"Unexpected actual camera in {SKILLS[beat]} at {now}: {position}, {rotation}, {fov}")
        a, b = (coords(mesh.get_world_location()) for mesh in (attacker, defender))
        dx, dy = b[0] - a[0], b[1] - a[1]
        require(math.hypot(dx, dy) > 5.0, "The two fighters crossed or collapsed onto one another")
        side = (dx * (position[1] - a[1]) - dy * (position[0] - a[0])) / math.hypot(dx, dy)
        if "camera_side_sign" not in self.report:
            self.report["camera_side_sign"] = math.copysign(1, side)
        require(side * self.report["camera_side_sign"] > 30.0, f"Camera crossed the fighter axis in shot {beat}")
        return {"beat": beat, "world_seconds": now, "location_cm": position,
                "rotation_deg": rotation, "fov_deg": fov, "axis_side_cm": side}

    def hold_geometry(self, attacker, defender):
        a, b = (coords(mesh.get_world_location()) for mesh in (attacker, defender))
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        pose = DIRECTION["pose"](defender, POSE_BONES)
        metrics = DIRECTION["fall_metrics"](self.standing, pose, [dx / length, dy / length])
        DIRECTION["check_fall_geometry"](metrics, SKILLS[-1])
        return metrics

    def numeric(self, now, beat, cycle, attacker, defender):
        if cycle <= self.start_counter:
            return
        counts = self.counts()
        locations = [coords(mesh.get_world_location()) for mesh in (attacker, defender)]
        if cycle > self.start_counter + 1:
            require(cycle == self.start_counter + 2 and beat == 0, "Loop did not return directly to Jab")
            require(self.beat == 2 and self.hold is not None, "The finisher was not held before looping")
            require(tuple(value - base for value, base in zip(counts, self.start_counts)) == (8, 8),
                    f"Expected exactly eight reactions and range pulses: {counts}, baseline {self.start_counts}")
            for index, row in enumerate(self.report["beats"]):
                require(len(row["reactions"]) == len(row["range_pulses"]) == EXPECTED_HITS[index],
                        f"Incorrect reactions or range pulses in beat {index}: {row}")
                for hit, pulse in zip(row["reactions"], row["range_pulses"]):
                    require(abs(hit["world_seconds"] - pulse) <= .09, f"Reaction is off range contact in beat {index}")
            self.reset_baseline = counts
            self.mode = "reset"
            self.report["loop_reset_world_seconds"] = now
            self.reset_distances = [math.dist(location, first) for location, first in zip(locations, self.starting_locations)]
            return
        require(0 <= beat < 3, "An inactive state interrupted the single sequence")
        start = float(prop(self.combo, "beat_start_time"))
        if beat != self.beat:
            require(beat == self.beat + 1, f"Unexpected shot order {self.beat} to {beat}")
            self.beat = beat
            data = prop(self.combo, "range_attack_data")
            require(asset_path(data) == self.shots[beat]["skill"] and
                    asset_path(prop(self.combo, "preview_animation")) == self.shots[beat]["montage"],
                    f"Actual combo playback differs from saved original at beat {beat}")
            self.report["beats"].append({"index": beat, "skill": data.get_name(), "start_seconds": start,
                                         "reactions": [], "range_pulses": [], "range_phase_errors_seconds": []})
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
        self.last_locations = locations
        row = self.report["beats"][beat]
        changes = tuple(value - previous for value, previous in zip(counts, self.previous_counts))
        require(all(delta in (0, 1) for delta in changes), f"Dropped or repeated a fixed-step pulse: {changes}")
        if changes[0]:
            stamp = float(prop(self.combo, "last_defender_reaction_time"))
            clip = asset_path(prop(self.combo, "last_defender_reaction_asset"))
            pulse = len(row["reactions"]) + 1
            require(pulse <= EXPECTED_HITS[beat], f"Unscheduled reaction in {SKILLS[beat]}")
            expected = self.shots[beat]["finisher_asset" if beat == 2 and pulse == 6 else "hit_asset"]
            require(expected and clip == expected, f"Wrong reaction {clip} for {SKILLS[beat]} pulse {pulse}")
            delay = self.shots[beat]["impact_delays_seconds"][pulse - 1]
            error = stamp - start - delay
            require(abs(error) <= PHASE_TOLERANCE, f"Impact pulse {pulse} in {SKILLS[beat]} missed its saved cue by {error:.3f}s")
            row["reactions"].append({"world_seconds": stamp, "asset": clip, "phase_error_seconds": error})
        if changes[1]:
            stamp = float(prop(self.combo, "last_range_pulse_time"))
            pulse = len(row["range_pulses"])
            require(pulse < EXPECTED_HITS[beat], f"Unscheduled range pulse in {SKILLS[beat]}")
            error = stamp - start - self.shots[beat]["range_delays_seconds"][pulse]
            require(abs(error) <= PHASE_TOLERANCE, f"Range pulse {pulse + 1} in {SKILLS[beat]} missed its saved contact by {error:.3f}s")
            row["range_pulses"].append(stamp)
            row["range_phase_errors_seconds"].append(error)
        self.previous_counts = counts
        if now - start >= .033:
            self.report["camera_samples"].append(self.camera(beat, attacker, defender, now))
        if beat == 2 and len(row["reactions"]) == 6 and now - row["reactions"][-1]["world_seconds"] >= .85:
            self.hold = self.hold_geometry(attacker, defender)
            self.report["finisher_hold"] = {"world_seconds": now, "age_seconds": now - row["reactions"][-1]["world_seconds"],
                                            **self.hold}

    def check_reset(self, defender):
        pose = DIRECTION["pose"](defender, POSE_BONES)
        standing_height = self.standing["head"][2] - self.standing["pelvis"][2]
        head_above_pelvis = pose["head"][2] - pose["pelvis"][2]
        require(max(self.reset_distances) < 5.0 and head_above_pelvis > standing_height - 9.0,
                f"Loop did not reset the existing fighter pair: head offset {head_above_pelvis}, components {self.reset_distances}")
        self.report["loop_reset"] = {"component_drift_cm": self.reset_distances,
                                     "defender_head_cm_above_pelvis": head_above_pelvis}

    def screen_positions(self, mesh):
        size = self.controller.get_viewport_size()
        require(min(size) > 0, "PIE viewport has no size")
        positions = {}
        for bone in VIEW_BONES:
            point = self.controller.project_world_location_to_screen(mesh.get_socket_location(bone))
            require(point is not None, f"Could not project {bone}")
            x, y = float(point.x) * WIDTH / size[0], float(point.y) * HEIGHT / size[1]
            require(6 <= x <= WIDTH - 6 and 6 <= y <= HEIGHT - 6, f"Camera crops {bone} at ({x:.1f}, {y:.1f})")
            positions[bone] = [x, y]
        return positions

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
            self.mode = "restore"
            self.command_clock = time.monotonic() + 5.0
            self.set_review_key(True)
            return
        target, label = CAPTURES[self.capture_index]
        if beat != target:
            return
        count = self.counts()[0] - self.reset_baseline[0]
        age = now - float(prop(self.combo, "last_defender_reaction_time"))
        start = float(prop(self.combo, "beat_start_time"))
        if label == "flurry-ready":
            last = self.shots[beat]["impact_delays_seconds"][-1]
            ready = count == 7 and (last - .20) <= now - start <= last - .045
        elif label == "flurry-ground":
            ready = count == 8 and .20 <= age <= .43
        elif label == "flurry-held":
            ready = count == 8 and age >= .85
        else:
            ready = count == beat + 1 and .055 <= age <= .16
        if not ready:
            return
        actual_camera = self.camera(beat, attacker, defender, now)
        attacker_screen, defender_screen = self.screen_positions(attacker), self.screen_positions(defender)
        require(abs(attacker_screen["pelvis"][0] - defender_screen["pelvis"][0]) > 32.0,
                f"The camera doesn't separate the fighter pair in {label}")
        self.pending = {"file": f"{label}.png", "camera": actual_camera, "beat_elapsed_seconds": now - start,
                        "last_reaction_age_seconds": age, "defender_reactions_this_cycle": count,
                        "attacker_screen_px": attacker_screen, "defender_screen_px": defender_screen}
        if label == "flurry-held":
            self.pending["fall_geometry"] = self.hold_geometry(attacker, defender)
        self.command_clock = time.monotonic() + 22.0
        unreal.GameplayStatics.set_global_time_dilation(self.world, .025)
        filename = (self.output / f"{label}.png").as_posix()
        unreal.SystemLibrary.execute_console_command(self.world, f'HighResShot {WIDTH}x{HEIGHT} filename="{filename}"', self.controller)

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
            if self.mode == "restore":
                require(time.monotonic() < self.command_clock, "K did not restore the original view target")
                if self.controller.get_view_target() == self.previous_view:
                    self.set_review_key(False)
                    self.report["restored_view_target"] = self.previous_view.get_name()
                    self.finish()
                return
            now = float(unreal.GameplayStatics.get_time_seconds(world))
            if self.pose_clock == now and not self.pending:
                return
            self.pose_clock = now
            beat = int(prop(self.combo, "active_beat_index"))
            cycle = int(prop(self.combo, "combo_start_count"))
            if self.mode == "numeric" and cycle <= self.start_counter:
                return
            attacker, defender = self.players()
            if self.mode == "numeric":
                self.numeric(now, beat, cycle, attacker, defender)
            elif self.mode == "reset":
                if now - self.report["loop_reset_world_seconds"] >= .033:
                    self.check_reset(defender)
                    self.mode = "capture"
            else:
                self.capture(now, beat, attacker, defender)
        except Exception:
            self.finish(traceback.format_exc())
        finally:
            self.in_tick = False

    def finish(self, error=None):
        active_world = self.world and self.editor.get_game_world() == self.world
        if active_world and self.key_down:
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

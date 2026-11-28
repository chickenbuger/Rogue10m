"""Verify the stored SkillReview roster, then sample playback in a rendered PIE session."""

import json
import os
from pathlib import Path
import struct
import time
import traceback

import unreal


LEVEL = "/Game/Rogue10m/Maps/Preview/SkillReview"
STATION_CLASS = "/Script/Rogue10m.Rogue10mSkillReviewStation"
OVERVIEW = "Skill Review Overview"
WIDTH, HEIGHT = 1280, 720
PHASE_TOLERANCE = 0.23
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def asset_path(asset):
    return asset.get_path_name() if asset else None


def read_cues(actor):
    return [
        {
            "phase": str(cue.get_editor_property("phase")),
            "asset": asset_path(cue.get_editor_property("system")),
            "delay_seconds": float(cue.get_editor_property("delay")),
        }
        for cue in actor.get_editor_property("phase_cues")
    ]


def expected_runtime_assets(actor, cues):
    assets = [cue["asset"] for cue in cues]
    attack = actor.get_editor_property("range_attack_data")
    if not attack or not attack.get_editor_property("enable_attack_effects"):
        return assets
    base_impact = asset_path(attack.get_editor_property("impact_effect"))
    final_impact = asset_path(attack.get_editor_property("final_impact_effect"))
    if not base_impact or not final_impact or final_impact == base_impact:
        return assets

    pulse_count = len(attack.get_editor_property("authored_contact_times"))
    if not pulse_count:
        if attack.get_editor_property("hit_mode") == unreal.Rogue10mAttackHitMode.SINGLE:
            return assets
        pulse_count = max(1, min(64, int(attack.get_editor_property("hit_count"))))
    if pulse_count == 1:
        return assets

    final_phase = f"impact{pulse_count:02d}"
    for index, cue in enumerate(cues):
        if cue["phase"].casefold() == final_phase and cue["asset"] == base_impact:
            assets[index] = final_impact
            break
    return assets


def check_station(actor, expected):
    name = str(actor.get_editor_property("skill_name"))
    require(name == expected["name"], f"Skill name changed: {name!r} != {expected['name']!r}.")
    require(name in actor.get_actor_label(), f"Station label does not include {name!r}.")
    animation = actor.get_editor_property("preview_animation")
    mesh = actor.get_editor_property("preview_mesh")
    require(asset_path(animation) == expected["animation"], f"{name} uses a different animation.")
    require(bool(mesh) == bool(animation), f"{name} has an incomplete animation preview.")
    if animation:
        require(mesh.get_editor_property("skeleton") == animation.get_editor_property("skeleton"),
                f"{name} has an incompatible preview skeleton.")
    cues = read_cues(actor)
    require(len(cues) == len(expected["effects"]), f"{name} has a different set of effect cues.")
    interval = float(actor.get_editor_property("cycle_interval"))
    for cue, authored in zip(cues, expected["effects"]):
        require(cue["phase"] == authored["phase"] and cue["asset"] == authored["asset"] and cue["asset"],
                f"{name} has an unexpected cue: {cue!r}.")
        require(abs(cue["delay_seconds"] - authored["delay_seconds"]) < 0.002,
                f"{name} has an unexpected {cue['phase']} delay.")
        require(abs(cue["delay_seconds"]) < interval, f"{name} cue exceeds its cycle interval.")
    return {
        "id": expected["id"], "name": name, "group": expected["group"], "source": expected["source"],
        "animation": asset_path(animation), "mesh": asset_path(mesh), "cycle_interval": interval,
        "cycles": [],
        "effects": [
            {**cue, "runtime_asset": runtime_asset, "events": [], "active_observed": False}
            for cue, runtime_asset in zip(cues, expected_runtime_assets(actor, cues))
        ],
    }


def matched_cycles(cycles, effect):
    """Exclude the first launch and align each cue with the montage cycle it serves."""
    eligible_cycles = [cycle["start"] for cycle in cycles[1:]]
    delay = effect["delay_seconds"]
    return [
        {"cycle_start": start, "actual_time": timed["time"],
         "error_seconds": timed["time"] - (start + delay)}
        for start in eligible_cycles
        for timed in [min(effect["events"], key=lambda event: abs(event["time"] - (start + delay)), default=None)]
        if timed and abs(timed["time"] - (start + delay)) <= PHASE_TOLERANCE
    ]


def verified_playback(row):
    cycles = row["cycles"]
    if row["animation"] and sum(cycle["max"] - cycle["min"] > 0.04 for cycle in cycles[1:]) < 2:
        return False
    for cue in row["effects"]:
        if not cue["active_observed"] or len(matched_cycles(cycles, cue)) < 2:
            return False
    return True


class SkillReviewCheck:
    def __init__(self, output, manifest):
        self.output = output
        self.image = output / "skill-review.png"
        self.receipt = output / "rendered-pie.json"
        self.manifest = manifest
        self.levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        self.station_class = unreal.load_class(None, STATION_CLASS)
        self.handle = None
        self.requested_play = False
        self.world = None
        self.screen_task = None
        self.deadline = time.monotonic() + 105.0
        self.report = {"map": LEVEL, "input": "programmatic Play in Editor, D3D viewport capture",
                       "phase_tolerance_seconds": PHASE_TOLERANCE, "stations": {}}

    def start(self):
        require(self.station_class, f"Cannot load {STATION_CLASS}.")
        require(not self.levels.is_in_play_in_editor(), "Stop any existing PIE session before SkillReview QA.")
        require(not unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages(), "Save the open map before QA.")
        world = self.editor.get_editor_world()
        if not world or world.get_path_name().split(".")[0] != LEVEL:
            require(self.levels.load_level(LEVEL), f"Cannot load saved {LEVEL}.")
        inventory = json.loads(self.manifest.read_text(encoding="utf-8"))
        require(inventory["map"] == LEVEL and inventory["stations"], "Missing SkillReview manifest inventory.")
        expected = {row["actor"]: row for row in inventory["stations"]}
        require(len(expected) == len(inventory["stations"]), "Duplicate station actor names in manifest.")
        require(len({row["id"] for row in expected.values()}) == len(expected), "Duplicate station IDs in manifest.")

        actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        stations = {actor.get_name(): actor for actor in actors.get_all_level_actors()
                    if actor.get_class() == self.station_class}
        require(set(stations) == set(expected), "The saved SkillReview roster differs from the manifest.")
        for name, actor in stations.items():
            self.report["stations"][name] = check_station(actor, expected[name])
        self.handle = unreal.register_slate_post_tick_callback(self.tick)
        self.levels.editor_request_begin_play()
        self.requested_play = True

    def enter_pie(self, world):
        require(world.get_name().endswith("SkillReview"), "PIE is running another map.")
        game = unreal.GameplayStatics
        controller = game.get_player_controller(world, 0)
        if not controller or not game.get_player_pawn(world, 0):
            return
        actors = [actor for actor in game.get_all_actors_of_class(world, self.station_class)
                  if actor.get_class() == self.station_class]
        require({actor.get_name() for actor in actors} == set(self.report["stations"]),
                "The PIE roster differs from the saved map.")
        camera_rows = [actor for actor in game.get_all_actors_of_class(world, unreal.CameraActor)
                       if actor.get_actor_label() == OVERVIEW]
        require(len(camera_rows) == 1, f"Expected one camera named {OVERVIEW!r}.")
        self.camera = camera_rows[0]
        self.controller = controller
        controller.set_view_target_with_blend(self.camera, 0.0)
        self.samples = []
        for actor in actors:
            row = self.report["stations"][actor.get_name()]
            mesh = actor.get_editor_property("preview_mesh_component") if row["animation"] else None
            if row["animation"]:
                require(mesh and asset_path(mesh.get_skeletal_mesh_asset()) == row["mesh"],
                        f"{row['name']} has a different mesh inside PIE.")
            self.samples.append((actor, row, mesh))
        nearby = sorted(
            (actor for actor, row, _mesh in self.samples if row["effects"]),
            key=lambda actor: (actor.get_actor_location() - self.camera.get_actor_location()).length(),
        )
        self.overview_stations = nearby[:3]
        self.world = world

    def sample(self):
        for station, row, mesh in self.samples:
            start = float(station.get_editor_property("last_cycle_start_time"))
            position = float(mesh.get_position()) if mesh else 0.0
            cycles = row["cycles"]
            if start > 0 and (not cycles or cycles[-1]["start"] != start):
                cycles.append({"start": start, "min": position, "max": position})
            if cycles and mesh:
                cycles[-1]["min"] = min(cycles[-1]["min"], position)
                cycles[-1]["max"] = max(cycles[-1]["max"], position)

            if not row["effects"]:
                continue
            counts = station.get_editor_property("cue_activation_counts")
            times = station.get_editor_property("last_cue_activation_times")
            components = station.get_editor_property("phase_components")
            require(len(counts) == len(times) == len(components) == len(row["effects"]),
                    f"{row['name']} cue runtime arrays differ from its saved shape.")
            for effect, count, at, component in zip(row["effects"], counts, times, components):
                effect["active_observed"] |= bool(component and component.is_active())
                events = effect["events"]
                if count and (not events or count > events[-1]["count"]):
                    observed = asset_path(component.get_asset()) if component else None
                    require(observed == effect["runtime_asset"],
                            f"{row['name']} {effect['phase']} in PIE: "
                            f"expected {effect['runtime_asset']}, observed {observed}.")
                    events.append({"count": count, "time": float(at)})

    def capture(self, now):
        if self.screen_task is None:
            recent = [str(station.get_editor_property("skill_name")) for station in self.overview_stations
                      if any(0.045 < now - cue <= 0.4
                             for cue in station.get_editor_property("last_cue_activation_times"))]
            elapsed = now - self.report["numeric_completed_seconds"]
            target = min(len(self.overview_stations), 2 if elapsed < 5.0 else 1)
            if len(recent) < target and elapsed < 10.0:
                return False
            require(self.controller.get_view_target() == self.camera, "The overview camera is no longer active.")
            self.screen_task = unreal.AutomationLibrary.take_high_res_screenshot(
                WIDTH, HEIGHT, str(self.image), force_game_view=True)
            require(self.screen_task and self.screen_task.is_valid_task(), "Could not start a screenshot.")
            self.report["screenshot"] = {"file": self.image.name, "camera": OVERVIEW,
                                         "recent_nearby_effects": recent, "request_world_seconds": now}
            return False
        if not self.screen_task.is_task_done() or not self.image.is_file():
            return False
        with self.image.open("rb") as stream:
            header = stream.read(24)
        require(len(header) == 24 and header[:8] == PNG_SIGNATURE
                and struct.unpack(">II", header[16:24]) == (WIDTH, HEIGHT), "Expected a 1280×720 PNG.")
        self.report["screenshot"]["size_px"] = [WIDTH, HEIGHT]
        return True

    def tick(self, _delta):
        try:
            if time.monotonic() >= self.deadline:
                pending = [row["name"] for row in self.report["stations"].values() if not verified_playback(row)]
                raise RuntimeError(f"SkillReview QA timed out. Unverified playback: {pending!r}.")
            world = self.editor.get_game_world()
            if not self.world:
                if world:
                    self.enter_pie(world)
                return
            require(world == self.world, "The SkillReview PIE session closed unexpectedly.")
            now = float(unreal.GameplayStatics.get_time_seconds(world))
            if "numeric_completed_seconds" in self.report:
                if self.capture(now):
                    self.finish()
                return
            self.sample()
            if all(verified_playback(row) for row in self.report["stations"].values()):
                self.report["numeric_completed_seconds"] = now
                for row in self.report["stations"].values():
                    for effect in row["effects"]:
                        effect["matched_steady_cycles"] = matched_cycles(row["cycles"], effect)
        except Exception:
            self.finish(traceback.format_exc())

    def finish(self, error=None):
        if self.handle is not None:
            unreal.unregister_slate_post_tick_callback(self.handle)
            self.handle = None
        if self.requested_play:
            self.levels.editor_request_end_play()
        self.report["passed"] = error is None
        if error:
            self.report["error"] = error
        self.receipt.write_text(json.dumps(self.report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if error:
            unreal.log_error(f"SKILL_REVIEW_PIE_FAILED report={self.receipt}\n{error}")
        else:
            unreal.log(f"SKILL_REVIEW_PIE_PASSED stations={len(self.report['stations'])} report={self.receipt}")
        if self.requested_play and os.environ.get("ROGUE_SKILL_REVIEW_QA_QUIT") == "1":
            unreal.SystemLibrary.quit_editor()


def main():
    default = Path(unreal.Paths.project_saved_dir()).resolve() / "SkillReview"
    output = Path(os.environ.get("ROGUE_SKILL_REVIEW_QA_DIR") or default).resolve()
    manifest = Path(os.environ.get("ROGUE_SKILL_REVIEW_MANIFEST") or default / "stations.json").resolve()
    output.mkdir(parents=True, exist_ok=True)
    runner = SkillReviewCheck(output, manifest)
    require(not runner.receipt.exists() and not runner.image.exists(), f"Preserve existing QA in {output}.")
    try:
        runner.start()
    except Exception:
        runner.finish(traceback.format_exc())


if __name__ == "__main__":
    main()

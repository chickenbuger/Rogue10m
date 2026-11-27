"""Reopen the saved VFX review map and verify its playback in a rendered PIE session."""

import json
import os
from pathlib import Path
import struct
import time
import traceback

import unreal


LEVEL = "/Game/Rogue10m/Maps/Preview/VFXReview"
OVERVIEW = "VFX Review Overview"
STATION_COUNT = 24
PAIRED_COUNT = 3
WIDTH, HEIGHT = 1280, 720
TIME_TOLERANCE = 0.23
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def asset_path(asset):
    return asset.get_path_name() if asset else None


def station_assets(station):
    return {
        name: asset_path(station.get_editor_property(name))
        for name in ("effect_system", "preview_mesh", "preview_animation")
    }


class VFXReviewCheck:
    def __init__(self, output):
        self.output = output
        self.image = output / "vfx-review.png"
        self.receipt = output / "rendered-pie.json"
        self.levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        self.handle = None
        self.requested_play = False
        self.quit_on_finish = os.environ.get("ROGUE_VFX_REVIEW_QA_QUIT") == "1"
        self.deadline = time.monotonic() + 85.0
        self.world = None
        self.screen_task = None
        self.playback_verified = False
        self.report = {
            "map": LEVEL,
            "entry": "saved level opened in a rendered Unreal Editor",
            "input": "programmatic Play in Editor and overview camera selection",
            "stations": {},
        }

    def start(self):
        require(not self.levels.is_in_play_in_editor() and not self.editor.get_game_world(),
                "Stop the existing PIE session before starting VFX review QA.")
        dirty = unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages()
        require(not dirty, "Save any open map changes before starting VFX review QA.")
        world = self.editor.get_editor_world()
        if not world or world.get_path_name().split(".")[0] != LEVEL:
            require(self.levels.load_level(LEVEL), f"Could not open saved {LEVEL}.")
        actor_subsystem = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        stations = [actor for actor in actor_subsystem.get_all_level_actors()
                    if isinstance(actor, unreal.Rogue10mVFXReviewStation)]
        require(len(stations) == STATION_COUNT, f"Expected {STATION_COUNT} saved stations, got {len(stations)}.")
        for station in sorted(stations, key=lambda actor: actor.get_actor_label()):
            assets = station_assets(station)
            label = station.get_actor_label()
            require(assets["effect_system"], f"{label} is missing its effect.")
            require(bool(assets["preview_mesh"]) == bool(assets["preview_animation"]),
                    f"{label} has an incomplete animation pairing.")
            delay = station.get_editor_property("effect_delay")
            interval = station.get_editor_property("cycle_interval")
            require(0.0 <= delay < interval, f"{label} has invalid cycle timing.")
            self.report["stations"][station.get_name()] = {
                "label": label, "assets": assets, "delay_seconds": delay,
                "interval_seconds": interval, "activations": [],
                "active_effect_observed": False, "animation_position_by_cycle": {},
            }
        self.paired = [row for row in self.report["stations"].values() if row["assets"]["preview_animation"]]
        require(len(self.paired) == PAIRED_COUNT, f"Expected {PAIRED_COUNT} saved animation pairings.")
        self.handle = unreal.register_slate_post_tick_callback(self.tick)
        self.levels.editor_request_begin_play()
        self.requested_play = True

    def enter_pie(self, world):
        require(world.get_name().endswith("VFXReview"), "PIE is running a different map.")
        game = unreal.GameplayStatics
        controller = game.get_player_controller(world, 0)
        if not controller or not game.get_player_pawn(world, 0):
            return
        stations = game.get_all_actors_of_class(world, unreal.Rogue10mVFXReviewStation)
        require({actor.get_name() for actor in stations} == set(self.report["stations"]),
                "The PIE station set differs from the saved map.")
        cameras = [camera for camera in game.get_all_actors_of_class(world, unreal.CameraActor)
                   if camera.get_actor_label() == OVERVIEW]
        require(len(cameras) == 1, f"Expected one PIE camera named {OVERVIEW}.")
        self.camera = cameras[0]
        controller.set_view_target_with_blend(self.camera, 0.0)
        self.controller = controller
        self.stations = stations
        self.paired_stations = [station for station in stations if station.get_editor_property("preview_animation")]
        self.world = world

    def sample(self):
        for station in self.stations:
            row = self.report["stations"][station.get_name()]
            label = row["label"]
            effect = station.get_editor_property("effect_component")
            require(effect, f"{label} lacks a PIE Niagara component.")
            row["active_effect_observed"] |= bool(effect.is_active())
            count = station.get_editor_property("activation_count")
            cycle = station.get_editor_property("last_cycle_start_time")
            activation = station.get_editor_property("last_activation_time")
            events = row["activations"]
            if count and (not events or count > events[-1]["count"]):
                require(asset_path(effect.get_asset()) == row["assets"]["effect_system"],
                        f"{label} activated a different Niagara system.")
                elapsed = activation - cycle
                # Startup may stall on the first rendered frame. Keep that sample
                # and verify phase and spacing across two subsequent cycles.
                if count > 1:
                    require(abs(elapsed - row["delay_seconds"]) <= TIME_TOLERANCE,
                            f"{label} fired at {elapsed:.3f}s, expected {row['delay_seconds']:.3f}s.")
                if events and events[-1]["count"] > 1:
                    previous = events[-1]
                    spacing = (activation - previous["activation_seconds"]) / (count - previous["count"])
                    require(abs(spacing - row["interval_seconds"]) <= TIME_TOLERANCE,
                            f"{label} repeated after {spacing:.3f}s, expected {row['interval_seconds']:.3f}s.")
                events.append({"count": count, "cycle_seconds": cycle, "activation_seconds": activation,
                               "delay_seconds": elapsed})

            if row["assets"]["preview_animation"]:
                mesh = station.get_editor_property("preview_mesh_component")
                require(mesh and asset_path(mesh.get_skeletal_mesh_asset()) == row["assets"]["preview_mesh"],
                        f"{label} has a different PIE skeletal mesh.")
                position = mesh.get_position()
                positions = row["animation_position_by_cycle"].setdefault(
                    f"{cycle:.6f}", {"min": position, "max": position})
                positions["min"] = min(position, positions["min"])
                positions["max"] = max(position, positions["max"])

    def capture(self, now):
        if self.screen_task is None:
            times = [station.get_editor_property("last_activation_time") for station in self.paired_stations]
            recent = sum(0.06 <= now - effect_time <= 0.42 for effect_time in times)
            desired_recent = 2 if now - self.report["numeric_completed_seconds"] < 4.0 else 1
            if recent < desired_recent:
                return False
            require(self.controller.get_view_target() == self.camera, "Overview camera is not the active PIE view.")
            self.screen_task = unreal.AutomationLibrary.take_high_res_screenshot(
                WIDTH, HEIGHT, str(self.image), force_game_view=True)
            require(self.screen_task and self.screen_task.is_valid_task(), "Could not request a PIE screenshot.")
            location = self.camera.get_actor_location()
            self.report["screenshot"] = {
                "file": self.image.name, "camera": OVERVIEW, "camera_cm": [location.x, location.y, location.z],
                "request_world_seconds": now, "recent_paired_activations": recent,
            }
            return False

        if not self.screen_task.is_task_done() or not self.image.is_file():
            return False
        with self.image.open("rb") as stream:
            header = stream.read(24)
        require(len(header) == 24 and header[:8] == PNG_SIGNATURE
                and struct.unpack(">II", header[16:24]) == (WIDTH, HEIGHT), "Expected a 1280×720 PIE screenshot.")
        self.report["screenshot"]["size_px"] = [WIDTH, HEIGHT]
        return True

    def tick(self, _delta):
        try:
            require(time.monotonic() < self.deadline, "Timed out waiting for VFX review PIE or screenshot.")
            world = self.editor.get_game_world()
            if not self.world:
                if world:
                    self.enter_pie(world)
                return
            require(world == self.world, "The VFX review PIE world closed unexpectedly.")
            now = unreal.GameplayStatics.get_time_seconds(world)
            if self.playback_verified:
                if self.capture(now):
                    self.report["world_seconds"] = now
                    self.finish()
                return
            self.sample()
            played = all(sum(event["count"] > 1 for event in row["activations"]) >= 2
                         for row in self.report["stations"].values())
            animating = all(sum(span["max"] - span["min"] > 0.06
                                for span in row["animation_position_by_cycle"].values()) >= 2 for row in self.paired)
            if played and animating:
                inactive = [row["label"] for row in self.report["stations"].values() if not row["active_effect_observed"]]
                require(not inactive, f"No active Niagara component was observed for {inactive}.")
                self.report["numeric_completed_seconds"] = now
                self.playback_verified = True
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
            unreal.log_error(f"VFX_REVIEW_PIE_FAILED report={self.receipt}\n{error}")
        else:
            unreal.log(f"VFX_REVIEW_PIE_PASSED stations={STATION_COUNT} paired={PAIRED_COUNT} report={self.receipt}")
        if self.quit_on_finish and self.requested_play:
            unreal.SystemLibrary.quit_editor()


def main():
    default_output = Path(unreal.Paths.project_saved_dir()).resolve() / "VFXReview"
    output = Path(os.environ.get("ROGUE_VFX_REVIEW_QA_DIR") or default_output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    runner = VFXReviewCheck(output)
    require(not runner.receipt.exists() and not runner.image.exists(), f"Preserve existing QA in {output}.")
    try:
        runner.start()
    except Exception:
        runner.finish(traceback.format_exc())


if __name__ == "__main__":
    main()

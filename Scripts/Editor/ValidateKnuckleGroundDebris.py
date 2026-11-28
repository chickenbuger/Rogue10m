"""Verify the owning SkillReview stations show ground debris in a rendered PIE session."""

import json
import math
import os
from pathlib import Path
import runpy
import struct
import time
import traceback

import unreal


BOXING = runpy.run_path(str(Path(__file__).with_name("ValidateKnuckleBoxingReview.py")))
WIDTH, HEIGHT = BOXING["WIDTH"], BOXING["HEIGHT"]
require, prop, coords = BOXING["require"], BOXING["prop"], BOXING["coords"]
PREFIX = "KnuckleGroundDebris"
ROCK = "/Game/StarterContent/Props/SM_Rock.SM_Rock"
POOL_SIZE = 48
STYLES = {1: "LOW", 2: "BURST", 3: "FINISHER"}
PNG_END = b"\x00\x00\x00\x00IEND\xaeB`\x82"
CAPTURES = (
    (1, "jab-flight", "flight"),
    (2, "cross-flight", "flight"),
    (3, "flurry-ready", "ready"),
    (3, "flurry-flight", "flight"),
    (3, "flurry-cleanup", "cleanup"),
)


def visible_instances(station):
    components = [component for component in station.get_components_by_class(unreal.InstancedStaticMeshComponent)
                  if component.get_name().startswith(PREFIX)]
    if not components:
        return {}
    require(len(components) == 1, f"{station.get_name()} has more than one rock pool")
    component = components[0]
    require(BOXING["asset_path"](prop(component, "static_mesh")) == ROCK,
            f"{station.get_name()} does not use the project rock")
    require(component.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION,
            f"{station.get_name()} rocks have collision")
    require(component.get_instance_count() == POOL_SIZE, f"{station.get_name()} has a wrong-sized rock pool")
    instances = {}
    for index in range(POOL_SIZE):
        transform = component.get_instance_transform(index, world_space=True)
        if isinstance(transform, tuple):
            values = [value for value in transform if isinstance(value, unreal.Transform)]
            require(len(values) == 1 and not any(value is False for value in transform),
                    "Ambiguous output reading rock transform")
            transform = values[0]
        require(isinstance(transform, unreal.Transform), "Could not read pooled rock transform")
        if min(abs(axis) for axis in coords(transform.scale3d)) <= 1e-4:
            continue
        location = coords(transform.translation)
        rotation = transform.rotation
        quaternion = [float(rotation.x), float(rotation.y), float(rotation.z), float(rotation.w)]
        require(all(math.isfinite(value) for value in (*location, *quaternion)), "Non-finite rock transform")
        instances[index] = {"world_cm": location, "world_rotation_xyzw": quaternion}
    require(not instances or component.is_visible(), f"{station.get_name()} rock transforms are hidden")
    return instances


def complete_png(path):
    if not path.is_file() or path.stat().st_size < 36:
        return False
    with path.open("rb") as image:
        header = image.read(24)
        image.seek(-12, os.SEEK_END)
        if image.read(12) != PNG_END:
            return False
    require(header[:8] == BOXING["REVIEW"]["PNG_SIGNATURE"]
            and struct.unpack(">II", header[16:24]) == (WIDTH, HEIGHT), f"Invalid PIE screenshot {path}")
    return True


class GroundDebrisReview(BOXING["KnuckleBoxingReview"]):
    def __init__(self, output, manifest):
        super().__init__(output, manifest)
        self.deadline = time.monotonic() + 175.0
        self.plan = list(CAPTURES)
        self.pending = None
        self.nominal_dilation = None
        self.camera_at = None
        self.in_tick = False
        self.station_by_index = {}
        self.initial_rock_poses = {}
        self.report["scope"] = "saved SkillReview, pooled opaque impact rocks"
        self.report["input"] = "programmatic PIE and LocalPlayer HighResShot"
        self.report["debris"] = {}

    def enter_pie(self, world):
        super().enter_pie(world)
        if not self.world:
            return
        self.nominal_dilation = unreal.GameplayStatics.get_global_time_dilation(world)
        for name, station in self.stations.items():
            row = self.report["stations"][name]
            index = row["index"]
            data = prop(station, "range_attack_data")
            expected_style = getattr(unreal.Rogue10mGroundDebrisStyle, STYLES[index])
            require(data and BOXING["asset_path"](data) == row["skill"]
                    and prop(data, "ground_debris_style") == expected_style, f"Unexpected debris data on {row['id']}")
            self.station_by_index[index] = station
            self.report["debris"][name] = {"id": row["id"], "style": STYLES[index], "rock": ROCK,
                                          "quiet_pulses": [], "peak_visible_rocks": 0,
                                          "rise_cm": 0.0, "travel_xy_cm": 0.0, "rotation_change_degrees": 0.0,
                                          "cleared_after_impact_seconds": None}
        self.representative = self.station_by_index[1]

    def timing(self, station, row, now):
        start = float(prop(station, "last_cycle_start_time"))
        times = prop(station, "last_cue_activation_times")
        hits = len(row["contacts"])
        require(len(times) == hits * 2, f"Unexpected effect schedule for {row['id']}")
        impacts = [float(times[index * 2 + 1]) for index in range(hits)]
        last = impacts[-1]
        age = now - last if start > 0.0 and last >= start else None
        return start, impacts, age

    def sample(self, now):
        for name, station in self.stations.items():
            row = self.report["stations"][name]
            result = self.report["debris"][name]
            start, impacts, age = self.timing(station, row, now)
            if start <= 0.0:
                continue
            instances = visible_instances(station)
            if age is None:
                require(not instances, f"{row['id']} launched debris before its eligible hit")
                for pulse, at in enumerate(impacts[:-1], start=1):
                    if at >= start and now - at < 0.10 and pulse not in result["quiet_pulses"]:
                        result["quiet_pulses"].append(pulse)
                continue
            if not instances:
                if result.get("last_observed_impact_seconds") == impacts[-1] and age > 0.20:
                    if result["cleared_after_impact_seconds"] is None:
                        result["cleared_after_impact_seconds"] = age
                continue
            last = impacts[-1]
            require(-0.002 <= age <= 0.88, f"{row['id']} rocks lingered beyond their contact")
            require(abs(last - start - row["contacts"][-1]["cue_delay_seconds"]) <= 0.07,
                    f"{row['id']} rock burst does not line up with its impact")
            if result.get("last_observed_impact_seconds") != last:
                result["last_observed_impact_seconds"] = last
                self.initial_rock_poses[name] = {}
            result["first_rock_seen_after_impact_seconds"] = min(
                age, result.get("first_rock_seen_after_impact_seconds", age))
            result["peak_visible_rocks"] = max(result["peak_visible_rocks"], len(instances))
            if age > 0.24:
                continue
            for index, current in instances.items():
                initial = self.initial_rock_poses[name].setdefault(index, current)
                first, latest = initial["world_cm"], current["world_cm"]
                dot = abs(sum(a * b for a, b in zip(initial["world_rotation_xyzw"], current["world_rotation_xyzw"])))
                degrees = math.degrees(2.0 * math.acos(max(0.0, min(1.0, dot))))
                result["rise_cm"] = max(result["rise_cm"], latest[2] - first[2])
                result["travel_xy_cm"] = max(result["travel_xy_cm"], math.dist(first[:2], latest[:2]))
                result["rotation_change_degrees"] = max(result["rotation_change_degrees"], degrees)

    def verified(self):
        for result in self.report["debris"].values():
            if (result["peak_visible_rocks"] < 3 or result["rise_cm"] < 4.0 or result["travel_xy_cm"] < 8.0
                    or result["rotation_change_degrees"] < 8.0 or result["cleared_after_impact_seconds"] is None
                    or result.get("first_rock_seen_after_impact_seconds", 1.0) > 0.12):
                return False
            if result["style"] == "FINISHER" and sorted(result["quiet_pulses"]) != [1, 2, 3, 4, 5]:
                return False
        return True

    def frame_station(self, station):
        super().frame_station(station)
        origin = station.get_actor_location()
        flurry = station == self.station_by_index[3]
        eye = origin + unreal.Vector(*((-535, -770, 335) if flurry else (-395, -638, 254)))
        aim = origin + unreal.Vector(*((-247, 0, 70) if flurry else (-145, 0, 74)))
        self.camera.set_actor_location_and_rotation(eye, unreal.MathLibrary.find_look_at_rotation(eye, aim), False, True)
        self.camera.get_component_by_class(unreal.CameraComponent).set_field_of_view(49.0)
        self.camera_at = unreal.GameplayStatics.get_time_seconds(self.world)
        unreal.GameplayStatics.set_global_time_dilation(self.world, 0.32)

    def capture(self, now):
        if not self.plan:
            return True
        index, label, phase = self.plan[0]
        path = self.output / f"{label}.png"
        if self.pending:
            require(time.monotonic() < self.capture_deadline, f"PIE did not write {path}")
            if not complete_png(path):
                return False
            self.pending["file_finished_world_seconds"] = now
            self.report["screenshots"][label] = self.pending
            self.pending = None
            self.plan.pop(0)
            unreal.GameplayStatics.set_global_time_dilation(self.world, 0.32)
            if self.plan and self.plan[0][0] != index:
                self.frame_station(self.station_by_index[self.plan[0][0]])
            return False
        if self.camera_at is None or now - self.camera_at < 0.075:
            return False
        station = self.station_by_index[index]
        row = self.report["stations"][station.get_name()]
        start, impacts, age = self.timing(station, row, now)
        final_offset = row["contacts"][-1]["cue_delay_seconds"]
        if phase == "ready":
            if start <= 0.0 or age is not None or not final_offset - 0.15 <= now - start <= final_offset - 0.045:
                return False
        elif phase == "flight":
            if age is None or not 0.085 <= age <= 0.145:
                return False
        elif age is None or not 0.63 <= age <= 0.93:
            return False
        instances = visible_instances(station)
        if phase == "flight":
            if not instances:
                return False
        elif instances:
            return False
        manager = unreal.GameplayStatics.get_player_camera_manager(self.world, 0)
        require(self.controller.get_view_target() == self.camera and manager
                and (manager.get_camera_location() - self.camera.get_actor_location()).length() < 1.0,
                f"Unsettled PIE camera for {label}")
        montage = prop(station, "preview_mesh_component").get_position()
        self.pending = {"file": path.name, "id": row["id"], "phase": phase, "viewport_px": [WIDTH, HEIGHT],
                        "request_world_seconds": now, "cycle_start_seconds": start,
                        "contact_world_seconds": impacts[-1] if age is not None else None,
                        "age_after_impact_seconds": age, "montage_seconds": float(montage),
                        "visible_rocks": len(instances), "rock_transforms": instances,
                        "camera_world_cm": coords(manager.get_camera_location())}
        self.capture_deadline = time.monotonic() + 22.0
        unreal.GameplayStatics.set_global_time_dilation(self.world, 0.025)
        require('"' not in path.as_posix(), f"Unsupported output path {path}")
        unreal.SystemLibrary.execute_console_command(
            self.world, f'HighResShot {WIDTH}x{HEIGHT} filename="{path.as_posix()}"', self.controller)
        return False

    def restore_capture_time(self):
        if self.world and self.nominal_dilation is not None:
            unreal.GameplayStatics.set_global_time_dilation(self.world, self.nominal_dilation)

    def tick(self, delta):
        if self.in_tick:
            return
        self.in_tick = True
        try:
            super().tick(delta)
        finally:
            self.in_tick = False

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
        receipt = self.output / "knuckle-ground-debris.json"
        receipt.write_text(json.dumps(self.report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if error:
            unreal.log_error(f"KNUCKLE_GROUND_DEBRIS_FAILED report={receipt}\n{error}")
        else:
            unreal.log(f"KNUCKLE_GROUND_DEBRIS_PASSED stations=3 screenshots={len(self.report['screenshots'])} "
                       f"report={receipt}")


def main():
    require(os.environ.get("ROGUE_KNUCKLE_DEBRIS_QA_DIR"), "Set a fresh ROGUE_KNUCKLE_DEBRIS_QA_DIR")
    output = Path(os.environ["ROGUE_KNUCKLE_DEBRIS_QA_DIR"]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    receipt = output / "knuckle-ground-debris.json"
    require(not receipt.exists() and not list(output.glob("*.png")), f"Preserve prior QA output in {output}")
    default_manifest = Path(unreal.Paths.project_saved_dir()).resolve() / "SkillReview" / "stations.json"
    manifest = Path(os.environ.get("ROGUE_SKILL_REVIEW_MANIFEST") or default_manifest).resolve()
    runner = GroundDebrisReview(output, manifest)
    try:
        runner.start()
    except Exception:
        runner.finish(traceback.format_exc())

    def quit_after_pie(_delta):
        if receipt.is_file() and not runner.levels.is_in_play_in_editor():
            unreal.unregister_slate_post_tick_callback(quit_handle)
            unreal.SystemLibrary.execute_console_command(runner.editor.get_editor_world(), "QUIT_EDITOR")

    if os.environ.get("ROGUE_KNUCKLE_DEBRIS_QA_QUIT", "1") == "1":
        quit_handle = unreal.register_slate_post_tick_callback(quit_after_pie)


if __name__ == "__main__":
    main()

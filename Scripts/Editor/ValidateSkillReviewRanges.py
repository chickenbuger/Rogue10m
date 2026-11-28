"""Validate the saved SkillReview attack footprints and capture a rendered PIE sample."""

from collections import Counter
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
require, asset_path = REVIEW["require"], REVIEW["asset_path"]
WIDTH, HEIGHT = REVIEW["WIDTH"], REVIEW["HEIGHT"]
SHAPES = {
    unreal.Rogue10mAttackShape.LINEAR_BOX: "linear-box",
    unreal.Rogue10mAttackShape.ARC: "arc",
    unreal.Rogue10mAttackShape.CIRCLE: "circle",
    unreal.Rogue10mAttackShape.PROJECTILE: "projectile",
}
STATION_COUNT, ATTACK_COUNT = 72, 70
RANGE_PREFIX = "SkillReviewAttackRange"
PULSE_HOLD = 0.16
PHASE_TOLERANCE = 0.075
PNG_END = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def prop(obj, name):
    return obj.get_editor_property(name)


def xyz(vector):
    return [float(vector.x), float(vector.y), float(vector.z)]


def expected_footprint(station, row, base_location):
    feet = unreal.MathLibrary.transform_location(station.get_actor_transform(), base_location)
    axis = station.get_actor_forward_vector()
    yaw = math.atan2(-axis.y, -axis.x)
    forward = unreal.Vector(math.cos(yaw), math.sin(yaw), 0)
    side = unreal.Vector(-forward.y, forward.x, 0)
    base = row["range_base"]
    reach, shape = base["reach_cm"], row["range_shape"]
    step = (row["range_movement"] or {}).get("distance_cm", 0.0)
    origin = feet + forward * step
    if shape in ("linear-box", "projectile"):
        half_width = base["width_cm"] * 0.5
        points = [origin + forward * along + side * across
                  for along in (0.0, reach) for across in (-half_width, half_width)]
    elif shape == "arc":
        half_angle = math.radians(min(180.0, max(1.0, base["arc_angle_degrees"])) * 0.5)
        angles = [yaw - half_angle + 2 * half_angle * i / 24 for i in range(25)]
        points = [origin] + [origin + unreal.Vector(math.cos(angle), math.sin(angle), 0) * reach for angle in angles]
    else:
        center = origin + forward * base["circle_forward_offset_cm"]
        angles = [math.tau * i / 24 for i in range(24)]
        points = [center + unreal.Vector(math.cos(angle), math.sin(angle), 0) * reach for angle in angles]
    return feet, [[sample(getattr(point, axis) for point in points) for axis in ("x", "y")] for sample in (min, max)]


def verify_data(row, data):
    require(asset_path(data) == row["range_attack_data"], f"Range data does not match on {row['id']}")
    if not data:
        return
    shape, base = row["range_shape"], row["range_base"]
    require(SHAPES.get(prop(data, "attack_shape")) == shape, f"Damage shape does not match on {row['id']}")
    values = {"reach_cm": float(prop(data, "attack_range"))}
    if shape == "linear-box":
        values["width_cm"] = 2 * float(prop(data, "box_half_width"))
        values["height_cm"] = 2 * float(prop(data, "box_half_height"))
    elif shape == "projectile":
        values["width_cm"] = 2 * float(prop(data, "attack_trace_radius"))
        values["height_cm"] = values["width_cm"]
    elif shape == "arc":
        values["arc_angle_degrees"] = min(180.0, max(1.0, float(prop(data, "arc_angle_degrees"))))
    elif shape == "circle":
        values["circle_forward_offset_cm"] = float(prop(data, "circle_forward_offset"))
    require(all(abs(float(base[name]) - value) < 0.01 for name, value in values.items()),
            f"Base dimensions do not match current data on {row['id']}")
    movement = row["range_movement"]
    expected_advance = prop(data, "advance_before_hit") and not prop(data, "authored_contact_times")
    expected_distance = float(prop(data, "advance_distance" if expected_advance else "grounded_combo_step_distance"))
    expected_fraction = None if expected_advance else float(prop(data, "grounded_combo_step_duration_fraction"))
    if movement:
        require(abs(movement["distance_cm"] - expected_distance) < 0.01 and
                (movement["duration_fraction"] is None if expected_fraction is None
                 else abs(movement["duration_fraction"] - expected_fraction) < 0.001),
                f"Preview advance does not match its Data Asset on {row['id']}")
    else:
        require(expected_distance == 0.0, f"Missing preview advance on {row['id']}")


def find_guides(station):
    return [component for component in station.get_components_by_class(unreal.ProceduralMeshComponent)
            if component.get_name().startswith(RANGE_PREFIX)]


def has_contact_layer(guide):
    return guide.get_num_sections() > 1 and guide.is_mesh_section_visible(1)


class SkillReviewRangeCheck(REVIEW["SkillReviewCheck"]):
    def __init__(self, output, manifest):
        super().__init__(output, manifest)
        self.receipt = output / "range-rendered-pie.json"
        self.deadline = time.monotonic() + 180
        self.expected = {}
        self.bindings = {}
        self.capture_queue = None
        self.pending = None
        self.camera_for = None
        self.normal_dilation = None
        self.in_tick = False
        self.report["ranges"] = {}
        self.report["screenshots"] = {}
        self.report["pulse_hold_seconds"] = PULSE_HOLD

    def start(self):
        inventory = json.loads(self.manifest.read_text(encoding="utf-8"))
        stations = inventory["stations"]
        require(len(stations) == STATION_COUNT, f"Expected {STATION_COUNT} SkillReview stations")
        require(sum(bool(row["attack_data"]) for row in stations) == ATTACK_COUNT,
                f"Expected {ATTACK_COUNT} attack Data Assets")
        for row in stations:
            require(row["range_attack_data"] == row["attack_data"], f"Missing range manifest binding for {row['id']}")
            if row["range_attack_data"]:
                require(row["range_shape"] in SHAPES.values() and row["range_query_seconds"],
                        f"Missing range shape or contact schedule for {row['id']}")
            self.expected[row["actor"]] = row
        super().start()
        editor_actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        for actor in editor_actors.get_all_level_actors():
            if actor.get_class() != self.station_class:
                continue
            name = actor.get_name()
            verify_data(self.expected[name], prop(actor, "range_attack_data"))
            mesh = prop(actor, "preview_mesh_component")
            self.bindings[name] = mesh.get_relative_transform().translation

    def enter_pie(self, world):
        super().enter_pie(world)
        if not self.world:
            return
        self.normal_dilation = unreal.GameplayStatics.get_global_time_dilation(world)
        for actor, _preview, _mesh in self.samples:
            name = actor.get_name()
            row = self.expected[name]
            data = prop(actor, "range_attack_data")
            verify_data(row, data)
            guides = find_guides(actor)
            if not data:
                require(not guides, f"Movement station should have no attack footprint on {row['id']}")
                continue
            require(len(guides) == 1, f"Expected one owned range mesh on {row['id']}")
            guide = guides[0]
            require(guide.is_visible() and guide.get_material(0) and guide.is_mesh_section_visible(0)
                    and guide.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION,
                    f"Inactive, unshaded or colliding base range on {row['id']}")
            feet, expected = expected_footprint(actor, row, self.bindings[name])
            center, extent, _radius = unreal.SystemLibrary.get_component_bounds(guide)
            measured = [xyz(center - extent)[:2], xyz(center + extent)[:2]]
            require(max(abs(a - b) for first, second in zip(expected, measured, strict=True)
                        for a, b in zip(first, second, strict=True)) < 0.8
                    and abs(center.z - feet.z - 0.5) < 0.25 and extent.z < 0.25,
                    f"Base range bounds differ from its data on {row['id']}: {measured} != {expected}")
            self.report["ranges"][name] = {
                "id": row["id"], "name": row["name"], "shape": row["range_shape"], "data": asset_path(data),
                "center_world_cm": xyz(center), "extent_world_cm": xyz(extent), "feet_world_cm": xyz(feet),
                "expected_world_xy_min_max_cm": expected, "observed_world_xy_min_max_cm": measured,
                "observed_pre_contact": False, "observed_contact": False, "observed_expiry": False,
                "max_phase_error_seconds": 0.0, "distinct_pulses_observed": 0, "last_observed_count": 0,
            }
            self.bindings[name] = actor, guide
        require(len(self.report["ranges"]) == ATTACK_COUNT, "The PIE attack range count is wrong")
        self.report["shape_counts"] = dict(Counter(row["shape"] for row in self.report["ranges"].values()))
        require(set(self.report["shape_counts"]) == set(SHAPES.values()), "Not all four shape families are bound")

    def sample_ranges(self, now):
        for name, record in self.report["ranges"].items():
            actor, guide = self.bindings[name]
            row = self.expected[name]
            count = int(prop(actor, "range_pulse_count"))
            at = float(prop(actor, "last_range_pulse_time"))
            start = float(prop(actor, "last_cycle_start_time"))
            active = has_contact_layer(guide)
            age = now - at
            schedule = row["range_query_seconds"]
            if start != record.get("cycle_start"):
                record["cycle_start"] = start
                record["count_before_cycle"] = record["last_observed_count"]
            record["last_observed_count"] = count
            require(guide.is_mesh_section_visible(0), f"Neutral footprint disappeared on {row['id']}")
            if not active and (count == 0 or at < start):
                record["observed_pre_contact"] = True
            if active:
                require(count > 0 and guide.get_material(1) and -0.002 <= age <= PULSE_HOLD + PHASE_TOLERANCE,
                        f"Contact fill exceeded its visibility window on {row['id']}")
                record["observed_contact"] = True
            elif count and age > PULSE_HOLD + 0.01:
                record["observed_expiry"] = True
                if start > 0 and at >= start and now - start > schedule[-1] + PULSE_HOLD + PHASE_TOLERANCE:
                    actual_count = count - record["count_before_cycle"]
                    require(actual_count == len(schedule),
                            f"Wrong query pulse count on {row['id']}: {actual_count} != {len(schedule)}")
                    record["verified_queries_in_cycle"] = actual_count
            if count and at >= start and (at, count) != record.get("last_pulse"):
                error = min(abs(at - start - offset) for offset in schedule)
                require(error <= PHASE_TOLERANCE,
                        f"Range pulse missed its damage schedule on {row['id']}: {error:.3f}s")
                record["last_pulse"] = (at, count)
                record["distinct_pulses_observed"] += 1
                record["max_phase_error_seconds"] = max(error, record["max_phase_error_seconds"])

    def numeric_complete(self):
        return all(row["observed_contact"] and row["observed_expiry"] and row.get("verified_queries_in_cycle")
                   for row in self.report["ranges"].values())

    def plan_captures(self):
        candidates = self.report["ranges"]
        jab = next(name for name, row in candidates.items() if row["id"].endswith("/DA_Attack_Knuckle_Primary01"))
        arc = next(name for name, row in candidates.items() if row["id"].endswith("/DA_Attack_Knuckle_Special"))
        circle = next(name for name, row in candidates.items() if row["id"].endswith("/DA_Attack_StoneFist_JumpSlam"))
        projectile = min((name for name, row in candidates.items() if row["shape"] == "projectile"),
                         key=lambda name: (len(self.expected[name]["range_query_seconds"]) != 1,
                                           self.expected[name]["range_base"]["reach_cm"]))
        self.capture_queue = [("jab-neutral", jab, False), ("jab-contact", jab, True), ("arc", arc, False),
                              ("circle", circle, False), ("projectile-neutral", projectile, False),
                              ("projectile-contact", projectile, True)]
        unreal.GameplayStatics.set_global_time_dilation(self.world, 0.30)

    def frame(self, name, now):
        target, _guide = self.bindings[name]
        for actor, _row, _mesh in self.samples:
            hide = actor != target
            actor.set_actor_hidden_in_game(hide)
            for attached in actor.get_attached_actors():
                attached.set_actor_hidden_in_game(hide)
        entry = self.report["ranges"][name]
        center = unreal.Vector(*entry["center_world_cm"])
        feet = unreal.Vector(*entry["feet_world_cm"])
        focus = feet + (center - feet) * 0.75
        scale = max(1.0, max(entry["extent_world_cm"][:2]) / 180.0)
        eye = focus + unreal.Vector(-515, -410, 380) * scale
        rotation = unreal.MathLibrary.find_look_at_rotation(eye, focus + unreal.Vector(0, 0, 48))
        self.camera.set_actor_location_and_rotation(eye, rotation, False, True)
        self.camera.get_component_by_class(unreal.CameraComponent).set_field_of_view(49.0)
        self.camera_for, self.camera_changed_at = name, now

    def capture(self, now):
        if not self.capture_queue:
            return True
        label, name, want_active = self.capture_queue[0]
        path = self.output / f"{label}.png"
        if self.pending:
            require(time.monotonic() < self.capture_deadline, f"PIE viewport did not save {path}")
            if not path.is_file() or path.stat().st_size < 36:
                return False
            with path.open("rb") as stream:
                header = stream.read(24)
                stream.seek(-12, os.SEEK_END)
                if stream.read(12) != PNG_END:
                    return False
            require(header[:8] == REVIEW["PNG_SIGNATURE"] and struct.unpack(">II", header[16:24]) == (WIDTH, HEIGHT),
                    f"Invalid {WIDTH}×{HEIGHT} PNG {path}")
            self.pending["file_finished_world_seconds"] = now
            self.report["screenshots"][label] = self.pending
            self.capture_queue.pop(0)
            self.pending = None
            unreal.GameplayStatics.set_global_time_dilation(self.world, 0.30)
            return False
        if self.camera_for != name:
            self.frame(name, now)
            return False
        if now - self.camera_changed_at < 0.09:
            return False
        actor, guide = self.bindings[name]
        at = float(prop(actor, "last_range_pulse_time"))
        active = has_contact_layer(guide)
        if active != want_active or (want_active and not 0.015 <= now - at <= 0.090):
            return False
        if label == "jab-neutral":
            motion_age = now - float(prop(actor, "last_cycle_start_time"))
            if not 0.025 <= motion_age < self.expected[name]["range_query_seconds"][0] - 0.008:
                return False
        manager = unreal.GameplayStatics.get_player_camera_manager(self.world, 0)
        require(self.controller.get_view_target() == self.camera and manager
                and (manager.get_camera_location() - self.camera.get_actor_location()).length() < 1.0,
                f"PIE camera did not settle for {label}")
        self.pending = {"file": path.name, "id": self.expected[name]["id"], "contact_layer_visible": active,
                        "camera_world_cm": xyz(manager.get_camera_location()), "request_world_seconds": now,
                        "phase_age_seconds": now - at if active else None, "viewport_px": [WIDTH, HEIGHT]}
        self.capture_deadline = time.monotonic() + 24
        unreal.GameplayStatics.set_global_time_dilation(self.world, 0.025)
        require('"' not in path.as_posix(), f"Unsupported screenshot output name: {path}")
        unreal.SystemLibrary.execute_console_command(
            self.world, f'HighResShot {WIDTH}x{HEIGHT} filename="{path.as_posix()}"', self.controller)
        return False

    def tick(self, _delta):
        if self.in_tick:
            return
        self.in_tick = True
        try:
            if time.monotonic() >= self.deadline:
                pending = [row["id"] for row in self.report["ranges"].values()
                           if not (row["observed_contact"] and row["observed_expiry"] and row.get("verified_queries_in_cycle"))]
                raise RuntimeError(f"Range QA timed out. Stations pending {pending}, captures pending {self.capture_queue}")
            world = self.editor.get_game_world()
            if not self.world:
                if world:
                    self.enter_pie(world)
                return
            require(world == self.world, "SkillReview PIE closed during range verification")
            now = float(unreal.GameplayStatics.get_time_seconds(world))
            if self.capture_queue is not None:
                if self.capture(now):
                    self.finish()
                return
            self.sample_ranges(now)
            if self.numeric_complete():
                self.plan_captures()
        except Exception:
            self.finish(traceback.format_exc())
        finally:
            self.in_tick = False

    def finish(self, error=None):
        if self.world and self.normal_dilation is not None:
            unreal.GameplayStatics.set_global_time_dilation(self.world, self.normal_dilation)
        super().finish(error)
        if not error:
            unreal.log(f"SKILL_REVIEW_RANGES_PASSED attacks={len(self.report['ranges'])} "
                       f"screenshots={len(self.report['screenshots'])} report={self.receipt}")


def main():
    default = Path(unreal.Paths.project_saved_dir()).resolve() / "SkillReview"
    output = Path(os.environ.get("ROGUE_SKILL_REVIEW_QA_DIR") or default).resolve()
    manifest = Path(os.environ.get("ROGUE_SKILL_REVIEW_MANIFEST") or default / "stations.json").resolve()
    output.mkdir(parents=True, exist_ok=True)
    runner = SkillReviewRangeCheck(output, manifest)
    require(not runner.receipt.exists() and not list(output.glob("*.png")), f"Preserve prior QA in {output}")
    try:
        runner.start()
    except Exception:
        runner.finish(traceback.format_exc())


if __name__ == "__main__":
    main()

"""Record the three SkillReview defender reactions from their saved cameras in PIE."""

import json
import math
import os
from pathlib import Path
import runpy
import time
import traceback

import unreal


DEBRIS = runpy.run_path(str(Path(__file__).with_name("ValidateKnuckleGroundDebris.py")))
BOXING = DEBRIS["BOXING"]
WIDTH, HEIGHT = BOXING["WIDTH"], BOXING["HEIGHT"]
require, prop, coords = BOXING["require"], BOXING["prop"], BOXING["coords"]
asset_path = BOXING["asset_path"]
complete_png = DEBRIS["complete_png"]
POSE_BONES = ("head", "clavicle_l", "clavicle_r", "pelvis")
VIEW_BONES = ("head", "pelvis", "ball_l", "ball_r")
STATION_COUNT = 72
DEFENDERS = "/Game/Rogue10m/Animation/Combat/Boxing/KnuckleReview/A_KnuckleDefender_"
LIGHT, HEAVY, FALL = (DEFENDERS + variant for variant in ("Light", "Heavy", "Fall"))
QUINN = "/Game/Characters/Mannequins/Meshes/SKM_Quinn_Simple.SKM_Quinn_Simple"
IDLE = "/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle"
CAPTURES = (
    (1, "jab-response", "response"),
    (2, "cross-response", "response"),
    (3, "flurry-prep", "prep"),
    (3, "flurry-response", "response"),
    (3, "flurry-held", "held"),
)


def pose(component, bones):
    positions = {bone: coords(component.get_socket_location(bone)) for bone in bones}
    require(all(math.isfinite(axis) for point in positions.values() for axis in point), "Non-finite review pose")
    return positions


def pose_distance(first, second, bones=POSE_BONES):
    return max(math.dist(first[bone], second[bone]) for bone in bones)


def fall_metrics(standing_pose, joints, away_xy):
    standing_head, head, pelvis = standing_pose["head"], joints["head"], joints["pelvis"]
    return {
        "head_drop_cm": standing_head[2] - head[2],
        "head_displaced_away_cm": sum((head[axis] - standing_head[axis]) * away for axis, away in enumerate(away_xy)),
        "head_behind_pelvis_cm": sum((head[axis] - pelvis[axis]) * away for axis, away in enumerate(away_xy)),
        "head_pelvis_vertical_split_cm": abs(head[2] - pelvis[2]),
    }


def check_fall_geometry(metrics, station):
    require(metrics["head_drop_cm"] >= 22.0 and metrics["head_displaced_away_cm"] > 55.0
            and metrics["head_behind_pelvis_cm"] > 35.0 and metrics["head_pelvis_vertical_split_cm"] < 35.0,
            f"{station} defender never reached a backward lying pose: {metrics}")


def tagged_cameras(actors):
    cameras = {}
    for index in range(1, 4):
        tag = f"KnuckleFighterCamera{index:02d}"
        matches = [actor for actor in actors if isinstance(actor, unreal.CameraActor)
                   and tag in [str(value) for value in prop(actor, "tags")]]
        require(len(matches) == 1, f"Expected one authored camera tagged {tag}")
        cameras[index] = matches[0]
    return cameras


def camera_record(actor):
    rotation = actor.get_actor_rotation()
    camera = actor.get_component_by_class(unreal.CameraComponent)
    require(camera, f"Tagged camera {actor.get_name()} has no view component")
    return {"name": actor.get_name(), "world_cm": coords(actor.get_actor_location()),
            "rotation_degrees": [rotation.pitch, rotation.yaw, rotation.roll],
            "fov_degrees": float(prop(camera, "field_of_view"))}


def defender_montage(component):
    animation = component.get_anim_instance()
    require(animation, "Defender has no native animation instance")
    montage = animation.get_current_active_montage()
    if not montage:
        return None
    return {"position_seconds": float(animation.montage_get_position(montage)),
            "duration_seconds": float(montage.get_play_length())}


class ImpactDirectionReview(BOXING["KnuckleBoxingReview"]):
    def __init__(self, output, manifest):
        super().__init__(output, manifest)
        self.deadline = time.monotonic() + 175.0
        self.station_by_index = {}
        self.defenders = {}
        self.current_cycles = {}
        self.cameras = {}
        self.plan = list(CAPTURES)
        self.pending = None
        self.nominal_dilation = None
        self.camera_at = None
        self.in_tick = False
        self.report["scope"] = "SkillReview defender poses and saved comparison cameras"
        self.report["input"] = "programmatic fixed-step PIE and LocalPlayer HighResShot"
        self.report["reaction_checks"] = {}

    def start(self):
        super().start()
        editor_actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
        self.saved_cameras = {index: camera_record(actor) for index, actor in tagged_cameras(editor_actors).items()}
        self.report["saved_cameras"] = self.saved_cameras

    def enter_pie(self, world):
        super().enter_pie(world)
        if not self.world:
            return
        self.nominal_dilation = unreal.GameplayStatics.get_global_time_dilation(world)
        cameras = unreal.GameplayStatics.get_all_actors_of_class(world, unreal.CameraActor)
        self.cameras = tagged_cameras(cameras)
        for index, camera in self.cameras.items():
            measured = camera_record(camera)
            saved = self.saved_cameras[index]
            require(math.dist(measured["world_cm"], saved["world_cm"]) < 0.1
                    and math.dist(measured["rotation_degrees"], saved["rotation_degrees"]) < 0.05
                    and abs(measured["fov_degrees"] - saved["fov_degrees"]) < 0.05,
                    f"Saved camera changed in PIE for station {index}")
        require(len(self.all_stations) == STATION_COUNT, "SkillReview station roster changed")
        for name, actor in self.all_stations.items():
            defender = prop(actor, "defender_mesh_component")
            if name not in self.stations:
                require(not defender, f"Unrelated station {name} received a defender")
                continue
            row = self.report["stations"][name]
            require(isinstance(defender, unreal.SkeletalMeshComponent) and defender.is_visible()
                    and defender.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION,
                    f"{row['id']} is missing its collisionless defender")
            require(all(defender.does_socket_exist(bone) for bone in set(POSE_BONES + VIEW_BONES)),
                    f"Defender is missing Manny pose bones at {row['id']}")
            mesh = defender.get_skeletal_mesh_asset()
            skin = prop(actor, "preview_mesh_component")
            require(asset_path(mesh) == QUINN and prop(mesh, "skeleton") == prop(skin.get_skeletal_mesh_asset(), "skeleton"),
                    f"{row['id']} defender skeleton does not match the review attack")
            require(asset_path(prop(actor, "preview_defender_idle")) == IDLE, f"{row['id']} has a stale defender idle")
            require(sum(a * b for a, b in zip(coords(skin.get_forward_vector()), coords(defender.get_forward_vector())))
                    < -0.99, f"{row['id']} defender does not face the attacker")
            station_forward = coords(actor.get_actor_forward_vector())[:2]
            forward_length = math.hypot(*station_forward)
            require(forward_length > 0.99, f"{row['id']} attack direction is not planar")
            away_xy = [-axis / forward_length for axis in station_forward]
            self.station_by_index[row["index"]] = actor
            self.defenders[name] = {"mesh": defender, "location": coords(defender.get_world_location()),
                                    "away_xy": away_xy, "range": self.range_footprint(actor, row)}
        self.representative = self.station_by_index[1]

    def range_footprint(self, station, row):
        guides = [component for component in station.get_components_by_class(unreal.ProceduralMeshComponent)
                  if component.get_name().startswith("SkillReviewAttackRange")]
        require(len(guides) == 1 and guides[0].is_mesh_section_visible(0),
                f"Range footprint missing for {row['id']}")
        data = prop(station, "range_attack_data")
        reach = float(prop(data, "attack_range"))
        half_width = float(prop(data, "box_half_width"))
        forward = station.get_actor_forward_vector() * -1.0
        mesh = prop(station, "preview_mesh_component")
        relative = row.get("preview_step", {}).get("base_mesh_location_local_cm")
        base = unreal.MathLibrary.transform_location(station.get_actor_transform(), unreal.Vector(*relative)) \
            if relative is not None else mesh.get_world_location()
        distance = row.get("preview_step", {}).get("distance_cm", 0.0)
        center_expected = base + forward * (distance + reach * 0.5)
        width = abs(forward.x) * reach + abs(forward.y) * 2 * half_width
        depth = abs(forward.y) * reach + abs(forward.x) * 2 * half_width
        center, extent, _ = unreal.SystemLibrary.get_component_bounds(guides[0])
        require(math.hypot(center.x - center_expected.x, center.y - center_expected.y) < 0.5
                and math.hypot(2 * extent.x - width, 2 * extent.y - depth) < 0.5
                and abs(center.z - base.z - 0.5) < 0.3,
                f"Range footprint changed for {row['id']}")
        return {"size_cm": [width, depth], "center_world_cm": coords(center)}

    def timing(self, station, row):
        start = float(prop(station, "last_cycle_start_time"))
        counts = list(prop(station, "cue_activation_counts"))
        stamps = list(prop(station, "last_cue_activation_times"))
        require(len(counts) == len(stamps) == 2 * len(row["contacts"]), f"Bad cue schedule for {row['id']}")
        impact_counts, impact_times = counts[1::2], stamps[1::2]
        events = [float(at) for at in impact_times if start > 0.0 and at >= start]
        reaction_at = float(prop(station, "last_defender_reaction_time"))
        require(int(prop(station, "defender_reaction_count")) == sum(impact_counts),
                f"{row['id']} did not react once per authored impact")
        require(not events or abs(reaction_at - events[-1]) <= 0.002,
                f"{row['id']} latest reaction is out of sync with its impact")
        return start, events

    def sample(self, now):
        for name, station in self.stations.items():
            if name in self.report["reaction_checks"]:
                continue
            row = self.report["stations"][name]
            entry = self.defenders[name]
            defender = entry["mesh"]
            start, impacts = self.timing(station, row)
            if start <= 0.0:
                continue
            require(math.dist(coords(defender.get_world_location()), entry["location"]) <= 0.1,
                    f"{row['id']} defender component moved on the platform")
            joints = pose(defender, POSE_BONES)
            cycle = self.current_cycles.get(name)
            if not cycle or cycle["start"] != start:
                if impacts:
                    continue
                cycle = {"start": start, "standing_pose": joints, "previous_pose": joints, "events": [],
                         "hold_at": None}
                self.current_cycles[name] = cycle

            if len(impacts) > len(cycle["events"]):
                pulse = len(impacts)
                require(pulse == len(cycle["events"]) + 1, f"{row['id']} hit sequence skipped a rendered sample")
                expected = row["contacts"][pulse - 1]["cue_delay_seconds"]
                clip = prop(station, "last_defender_reaction_asset")
                require(isinstance(clip, unreal.AnimSequence) and clip.get_play_length() > 0.0,
                        f"{row['id']} has no animation at impact {pulse}")
                finisher = row["index"] == 3 and pulse == len(row["contacts"])
                expected_clip = FALL if finisher else HEAVY if row["index"] == 2 else LIGHT
                require(asset_path(clip).split(".")[0] == expected_clip, f"{row['id']} used the wrong clip at impact {pulse}")
                cycle["events"].append({"pulse": pulse, "impact_world_seconds": impacts[-1], "reaction_asset": asset_path(clip),
                    "reaction_world_seconds": float(prop(station, "last_defender_reaction_time")),
                    "reaction_duration_seconds": float(clip.get_play_length()),
                    "authored_time_error_seconds": impacts[-1] - start - expected,
                    "previous_pose_world_cm": cycle["previous_pose"], "peak_pose_change_cm": 0.0})
                require(abs(cycle["events"][-1]["authored_time_error_seconds"]) <= 0.055,
                        f"{row['id']} impact {pulse} drifted off its authored time")
            if impacts:
                event = cycle["events"][-1]
                movement = pose_distance(event["previous_pose_world_cm"], joints, POSE_BONES[:3])
                if movement > event["peak_pose_change_cm"]:
                    event["peak_pose_change_cm"] = movement
                    event["peak_pose_world_cm"] = joints
                self.check_recovery(now - impacts[-1], name, row, entry, cycle, joints)
            else:
                cycle["standing_pose"] = joints
            cycle["previous_pose"] = joints

    def check_recovery(self, age, name, row, entry, cycle, joints):
        if len(cycle["events"]) != len(row["contacts"]):
            return
        events = cycle["events"]
        finisher = row["index"] == 3
        duration = events[-1]["reaction_duration_seconds"]
        if finisher:
            if age < duration + 0.02:
                return
            metrics = fall_metrics(cycle["standing_pose"], joints, entry["away_xy"])
            check_fall_geometry(metrics, row["id"])
            if cycle["hold_at"] is None:
                cycle["hold_at"], cycle["hold_pose"] = age, joints
                return
            if age - cycle["hold_at"] < 0.12:
                return
            require(pose_distance(cycle["hold_pose"], joints) < 0.65, f"{row['id']} fall did not hold its final pose")
            recovery = {"age_seconds": age, "held_from_age_seconds": cycle["hold_at"],
                        "held_pose_world_cm": joints, "native_montage": defender_montage(entry["mesh"]), **metrics}
        else:
            if age < duration + 0.02 or events[0]["peak_pose_change_cm"] < 2.0 or defender_montage(entry["mesh"]):
                return
            recovery = {"age_seconds": age, "observed_pose_world_cm": joints}
        require(all(event["peak_pose_change_cm"] > 1.25 for event in events),
                f"{row['id']} has an impact with no visible head/shoulder motion")
        self.report["reaction_checks"][name] = {"id": row["id"], "events": events, "attack_forward_xy": entry["away_xy"],
            "standing_pose_world_cm": cycle["standing_pose"], "defender_origin_world_cm": entry["location"],
            "defender_mesh": asset_path(entry["mesh"].get_skeletal_mesh_asset()),
            "range": entry["range"], "recovery": recovery}

    def verified(self):
        return len(self.report["reaction_checks"]) == 3

    def frame_station(self, station):
        self.representative = station
        index = self.report["stations"][station.get_name()]["index"]
        self.camera = self.cameras[index]
        self.controller.set_view_target_with_blend(self.camera, 0.0)
        self.camera_at = unreal.GameplayStatics.get_time_seconds(self.world)
        unreal.GameplayStatics.set_global_time_dilation(self.world, 0.32)

    def screen_positions(self, component):
        positions = {}
        size = self.controller.get_viewport_size()
        require(min(size) > 0, "PIE viewport has no size")
        for bone in VIEW_BONES:
            point = self.controller.project_world_location_to_screen(component.get_socket_location(bone))
            require(point is not None, f"Could not project {bone} into the actual PIE viewport")
            x, y = float(point.x) * WIDTH / size[0], float(point.y) * HEIGHT / size[1]
            require(10 <= x <= WIDTH - 10 and 10 <= y <= HEIGHT - 10, f"{bone} is cropped by the authored camera")
            positions[bone] = [x, y]
        return positions

    def capture(self, now):
        if not self.plan:
            return True
        index, label, phase = self.plan[0]
        output = self.output / f"{label}.png"
        if self.pending:
            require(time.monotonic() < self.capture_deadline, f"PIE did not finish {output}")
            if not complete_png(output):
                return False
            self.pending["file_finished_world_seconds"] = now
            self.report["screenshots"][label] = self.pending
            self.pending = None
            self.plan.pop(0)
            unreal.GameplayStatics.set_global_time_dilation(self.world, 0.32)
            if self.plan and self.plan[0][0] != index:
                self.frame_station(self.station_by_index[self.plan[0][0]])
            return False
        if self.camera_at is None or now - self.camera_at < 0.08:
            return False
        actor = self.station_by_index[index]
        row = self.report["stations"][actor.get_name()]
        start, impacts = self.timing(actor, row)
        if not start:
            return False
        final = row["contacts"][-1]["cue_delay_seconds"]
        final_fired = len(impacts) == len(row["contacts"])
        age = now - impacts[-1] if final_fired else None
        entry = self.defenders[actor.get_name()]
        defender = entry["mesh"]
        if phase == "prep":
            if len(impacts) != 5 or not final - 0.17 <= now - start <= final - 0.05:
                return False
        elif phase == "response":
            if age is None or not 0.080 <= age <= 0.135:
                return False
        else:
            proof = self.report["reaction_checks"][actor.get_name()]["recovery"]
            if age is None or age < proof["age_seconds"]:
                return False
        manager = unreal.GameplayStatics.get_player_camera_manager(self.world, 0)
        require(manager and self.controller.get_view_target() == self.camera
                and (manager.get_camera_location() - self.camera.get_actor_location()).length() < 1.0,
                f"PIE did not use the saved camera for {label}")
        attacker = prop(actor, "preview_mesh_component")
        attacker_screen = self.screen_positions(attacker)
        defender_screen = self.screen_positions(defender)
        require(abs(attacker_screen["pelvis"][0] - defender_screen["pelvis"][0]) > 38,
                f"Both fighters must read separately from the saved camera on {label}")
        defender_pose = pose(defender, POSE_BONES)
        self.pending = {"file": output.name, "id": row["id"], "phase": phase, "viewport_px": [WIDTH, HEIGHT],
            "request_world_seconds": now, "cycle_start_seconds": start, "age_after_final_impact_seconds": age,
            "reaction_asset": asset_path(prop(actor, "last_defender_reaction_asset")), "impacts_this_cycle": len(impacts),
            "attacker_montage_seconds": float(attacker.get_position()), "defender_native_montage": defender_montage(defender),
            "defender_pose_world_cm": defender_pose, "attacker_screen_px": attacker_screen,
            "defender_screen_px": defender_screen, "camera": camera_record(self.camera)}
        if phase == "held":
            standing = self.report["reaction_checks"][actor.get_name()]["standing_pose_world_cm"]
            self.pending["fall_geometry"] = fall_metrics(standing, defender_pose, entry["away_xy"])
            check_fall_geometry(self.pending["fall_geometry"], row["id"])
        self.capture_deadline = time.monotonic() + 22.0
        unreal.GameplayStatics.set_global_time_dilation(self.world, 0.025)
        require('"' not in output.as_posix(), f"Unsupported output path {output}")
        unreal.SystemLibrary.execute_console_command(
            self.world, f'HighResShot {WIDTH}x{HEIGHT} filename="{output.as_posix()}"', self.controller)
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
            self.report["incomplete_cycles"] = self.current_cycles
        receipt = self.output / "knuckle-impact-direction.json"
        receipt.write_text(json.dumps(self.report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if error:
            unreal.log_error(f"KNUCKLE_IMPACT_DIRECTION_FAILED report={receipt}\n{error}")
        else:
            reactions = sum(len(row["events"]) for row in self.report["reaction_checks"].values())
            unreal.log(f"KNUCKLE_IMPACT_DIRECTION_PASSED stations=3 reactions={reactions} "
                       f"screenshots={len(self.report['screenshots'])} report={receipt}")


def main():
    require(os.environ.get("ROGUE_KNUCKLE_IMPACT_DIRECTION_QA_DIR"),
            "Set a fresh ROGUE_KNUCKLE_IMPACT_DIRECTION_QA_DIR")
    output = Path(os.environ["ROGUE_KNUCKLE_IMPACT_DIRECTION_QA_DIR"]).resolve()
    output.mkdir(parents=True, exist_ok=True)
    receipt = output / "knuckle-impact-direction.json"
    require(not receipt.exists() and not list(output.glob("*.png")), f"Preserve prior QA in {output}")
    default_manifest = Path(unreal.Paths.project_saved_dir()).resolve() / "SkillReview" / "stations.json"
    manifest = Path(os.environ.get("ROGUE_SKILL_REVIEW_MANIFEST") or default_manifest).resolve()
    runner = ImpactDirectionReview(output, manifest)
    try:
        runner.start()
    except Exception:
        runner.finish(traceback.format_exc())

    def quit_after_pie(_delta):
        if receipt.is_file() and not runner.levels.is_in_play_in_editor():
            unreal.unregister_slate_post_tick_callback(quit_handle)
            unreal.SystemLibrary.execute_console_command(runner.editor.get_editor_world(), "QUIT_EDITOR")

    if os.environ.get("ROGUE_KNUCKLE_IMPACT_DIRECTION_QA_QUIT", "1") == "1":
        quit_handle = unreal.register_slate_post_tick_callback(quit_after_pie)


if __name__ == "__main__":
    main()

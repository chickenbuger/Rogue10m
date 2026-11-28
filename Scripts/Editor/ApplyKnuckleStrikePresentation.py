"""Refresh the owned boxing motion and the matching launch/impact anchors."""

import json
import math
from pathlib import Path
import runpy

import unreal


HERE = Path(__file__).resolve().parent
ENERGY = runpy.run_path(str(HERE / "ApplyKnuckleEnergyReview.py"))
BOXING = ENERGY["BOXING"]
AUTHOR = BOXING["AUTHOR"]
REPORT = Path(unreal.Paths.project_saved_dir()) / "KnuckleStrikePresentation" / "motion.json"
BONES = ("root", "pelvis", "foot_l", "foot_r", "hand_l", "hand_r")
HEEL_PROXY_BACK_CM = 8.0
COMBO_STEP_DISTANCES_CM = (22.0, 34.0)
COMBO_STEP_DURATION_FRACTION = 0.80


def component_bone(pose, bone):
    return unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD)


def heel_proxy_offsets(evaluator, sequence):
    pose = evaluator.evaluate(sequence, 0.0)
    offsets = {}
    for side in ("l", "r"):
        ankle = component_bone(pose, f"foot_{side}")
        toe = component_bone(pose, f"ball_{side}").translation
        dx, dy = toe.x - ankle.translation.x, toe.y - ankle.translation.y
        length = math.hypot(dx, dy)
        if length < 0.001:
            raise RuntimeError(f"Cannot define the heel proxy from the ready pose: {sequence.get_path_name()} {side}")
        heel = unreal.Vector(ankle.translation.x - HEEL_PROXY_BACK_CM * dx / length,
                             ankle.translation.y - HEEL_PROXY_BACK_CM * dy / length, toe.z)
        offsets[side] = unreal.MathLibrary.inverse_transform_location(ankle, heel)
    return offsets


def pose_samples(evaluator, sequence, timing, heel_offsets):
    times = pose_sample_times(timing)
    foot_times = dict(times)
    if len(timing["montage_seconds"]) == 1:
        foot_times.update(opening_040=0.040, opening_080=0.080, follow_through=times["first_contact"] + 0.060)
    rows = {}
    foot_rows = {}
    for stage, time in foot_times.items():
        pose = evaluator.evaluate(sequence, time)
        ankles = {side: component_bone(pose, f"foot_{side}") for side in ("l", "r")}
        if stage in times:
            positions = {bone: AUTHOR["vector"](component_bone(pose, bone).translation) for bone in BONES}
            rows[stage] = {"montage_seconds": time, "position_cm": positions}
        feet = {}
        for side, ankle in ankles.items():
            feet[f"foot_{side}"] = AUTHOR["vector"](ankle.translation)
            feet[f"ball_{side}"] = AUTHOR["vector"](component_bone(pose, f"ball_{side}").translation)
            heel = unreal.MathLibrary.transform_location(ankle, heel_offsets[side])
            feet[f"heel_proxy_{side}"] = AUTHOR["vector"](heel)
        foot_rows[stage] = {"montage_seconds": time, "position_cm": feet}
    return rows, foot_rows


def contact_timing(skill, montage):
    get = BOXING["get"]
    rate = float(get(skill, "animation_play_rate")) * float(get(montage, "rate_scale"))
    contacts = AUTHOR["boxing_contact_times"](skill)
    length = float(montage.get_play_length())
    return {
        "montage_seconds": contacts,
        "neutral_runtime_seconds": [contact / rate for contact in contacts],
        "configured_hit_interval_seconds": float(get(skill, "hit_interval")),
        "configured_final_hit_interval_seconds": float(get(skill, "final_hit_interval")),
        "montage_length_seconds": length,
        "final_contact_to_end_montage_seconds": length - contacts[-1],
    }


def pose_sample_times(timing):
    contacts = timing["montage_seconds"]
    length = timing["montage_length_seconds"]
    first, last = contacts[0], contacts[-1]
    times = {"ready": 0.0, "load": first * 0.40, "first_contact": first, "last_contact": last,
             "recovery": length * 0.86}
    if len(contacts) > 1:
        fifth = contacts[-2]
        gap = last - fifth
        times["penultimate_contact"] = fifth
        times["finisher_open"] = fifth + min(0.165, gap * 0.32)
        times["finisher_load"] = fifth + gap * 0.5
        times["finisher_follow_through"] = last + 0.062
    return times


def configure_combo_steps(skills):
    get = BOXING["get"]
    changed = []
    for skill, distance in zip(skills[:2], COMBO_STEP_DISTANCES_CM, strict=True):
        if not get(skill, "enable_combo") or int(get(skill, "hit_count")) != 1:
            raise RuntimeError(f"Grounded step requires a single-hit combo opening: {skill.get_path_name()}")
        settings = {
            "grounded_combo_step_distance": distance,
            "grounded_combo_step_duration_fraction": COMBO_STEP_DURATION_FRACTION,
        }
        if all(math.isclose(float(get(skill, key)), value, abs_tol=1e-5) for key, value in settings.items()):
            continue
        for key, value in settings.items():
            skill.set_editor_property(key, value)
        changed.append(skill)
    return changed


def configure_ground_debris(skills):
    """Set only the three owned boxing attack profiles and save edited data assets."""
    get = BOXING["get"]
    assets = unreal.EditorAssetLibrary
    changed = 0
    styles = (unreal.Rogue10mGroundDebrisStyle.LOW, unreal.Rogue10mGroundDebrisStyle.BURST,
              unreal.Rogue10mGroundDebrisStyle.FINISHER)
    for index, (skill, style) in enumerate(zip(skills, styles, strict=True), start=1):
        hits = 6 if index == 3 else 1
        if (not skill.get_name().endswith(f"_Primary{index:02d}") or int(get(skill, "hit_count")) != hits
                or not get(skill, "impact_effect")):
            raise RuntimeError(f"Unexpected boxing impact binding on {skill.get_path_name()}")
        if get(skill, "ground_debris_style") == style:
            continue
        skill.set_editor_property("ground_debris_style", style)
        if get(skill, "ground_debris_style") != style or not assets.save_loaded_asset(skill, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save ground debris on {skill.get_path_name()}")
        changed += 1
    return changed


def compose_combo_feet(samples, timing, step):
    first_contact = timing["montage_seconds"][0]
    world_feet = {}
    for stage, row in samples.items():
        capsule = AUTHOR["combo_capsule_travel"](row["montage_seconds"], first_contact, step)
        world_feet[stage] = {
            "montage_seconds": row["montage_seconds"],
            "nominal_capsule_travel_cm": capsule,
            "position_cm": {bone: [point[0], point[1] + capsule, point[2]]
                            for bone, point in row["position_cm"].items()},
        }
    return world_feet


def main():
    _, _, skills, _, names, _ = BOXING["load_review_scope"]()
    get = BOXING["get"]
    path = BOXING["path"]
    assets = unreal.EditorAssetLibrary
    read_poses = AUTHOR["BoxingPoses"]()
    contact_tag = ENERGY["REVIEW"]["BOXING_CONTACT_TAG"]
    previous = []
    for index, skill in enumerate(skills):
        ENERGY["preflight"](skill, index, *ENERGY["load_skill_effects"](index))
        montage = get(skill, "attack_montage")
        sequence_path = f"{AUTHOR['OUTPUT']}/A_KnuckleBoxing_{AUTHOR['NAMES'][index]}"
        sequence = AUTHOR["require_asset"](sequence_path, unreal.AnimSequence)
        timing = contact_timing(skill, montage)
        heel_offsets = heel_proxy_offsets(read_poses, sequence)
        poses, foot_poses = pose_samples(read_poses, sequence, timing, heel_offsets)
        previous.append({"montage": montage, "sequence": sequence, "timing": timing,
                         "poses": poses, "foot_poses": foot_poses, "heel_offsets": heel_offsets,
                         "anchors": json.loads(assets.get_metadata_tag(montage, contact_tag))})

    step_skills = configure_combo_steps(skills)
    motions = AUTHOR["prepare_motions"](skills, charge_finisher=True)
    rows = []
    for name, skill, motion, before in zip(names, skills, motions, previous):
        if motion["montage"] != before["montage"] or motion["sequence"] != before["sequence"]:
            raise RuntimeError(f"Unexpected new boxing package for {name}")
        anchors = BOXING["contact_samples"](motion, get(skill, "animation_play_rate"))
        montage = motion["montage"]
        previous_final_interval = before["timing"]["configured_final_hit_interval_seconds"]
        final_interval = motion["final_hit_interval"]
        if not math.isclose(previous_final_interval, final_interval, abs_tol=1e-6):
            skill.set_editor_property("final_hit_interval", final_interval)
        timing = contact_timing(skill, montage)
        if (not math.isclose(timing["configured_final_hit_interval_seconds"], final_interval, abs_tol=1e-6)
                or get(skill, "authored_contact_times")):
            raise RuntimeError(f"Unexpected contact time configuration for {name}")
        for index, (old, new) in enumerate(zip(before["anchors"], anchors, strict=True)):
            delay_change = new["delay_seconds"] - old["delay_seconds"]
            expected_change = (AUTHOR["FLURRY_CHARGE_ADDED_SECONDS"]
                               if final_interval and not previous_final_interval and index == len(anchors) - 1 else 0.0)
            if (old["hand"] != new["hand"] or abs(delay_change - expected_change) > 0.001
                    or abs(new["delay_seconds"] - timing["neutral_runtime_seconds"][index]) > 0.001):
                raise RuntimeError(f"Unexpected timing change for {name}")
        if anchors != before["anchors"]:
            assets.set_metadata_tag(montage, contact_tag, json.dumps(anchors))
            if not assets.save_loaded_asset(montage, only_if_is_dirty=False):
                raise RuntimeError(f"Could not save updated contact anchors on {path(montage)}")
        poses, foot_poses = pose_samples(read_poses, motion["sequence"], timing, before["heel_offsets"])
        rows.append({"name": name, "skill": path(skill), "montage": path(montage), "sequence": path(motion["sequence"]),
                     "source": motion["sources"], "duration_seconds": motion["duration"], "animation_play_rate": get(skill, "animation_play_rate"),
                     "contact_timing_before": before["timing"], "contact_timing_after": timing,
                     "poses_before": before["poses"], "poses_after": poses,
                     "foot_poses_before": before["foot_poses"], "foot_poses_after": foot_poses,
                     "combo_step": motion["combo_step"]._asdict(),
                     "feet_with_nominal_capsule_travel": compose_combo_feet(foot_poses, timing, motion["combo_step"]),
                     "heel_proxy_local_cm": {side: AUTHOR["vector"](offset) for side, offset in before["heel_offsets"].items()},
                     "anchors_before": before["anchors"], "anchors_after": anchors, "contact_poses": motion["metrics"]})

    for skill in step_skills:
        if not assets.save_loaded_asset(skill, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save grounded combo step on {path(skill)}")
    configure_ground_debris(skills)
    ENERGY["main"]()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({"foot_pose_space": "Skeletal mesh component space, centimeters",
                                  "heel_proxy_basis": f"Foot-bone point {HEEL_PROXY_BACK_CM:g} cm behind the baseline ready ankle at ready toe height",
                                  "skills": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_STRIKE_PRESENTATION_APPLIED skills={len(rows)} report={REPORT}")


if __name__ == "__main__":
    main()

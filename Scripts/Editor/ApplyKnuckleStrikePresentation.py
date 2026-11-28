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


def pose_samples(evaluator, sequence, times):
    rows = {}
    for stage, time in times.items():
        pose = evaluator.evaluate(sequence, time)
        positions = {}
        for bone in BONES:
            transform = unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.WORLD)
            positions[bone] = AUTHOR["vector"](transform.translation)
        rows[stage] = {"montage_seconds": time, "position_cm": positions}
    return rows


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


def main():
    _, _, skills, _, names, _ = BOXING["load_review_scope"]()
    get = BOXING["get"]
    path = BOXING["path"]
    assets = unreal.EditorAssetLibrary
    read_poses = AUTHOR["BoxingPoses"]()
    launch = ENERGY["REVIEW"]["asset"](ENERGY["LAUNCH"], unreal.NiagaraSystem)
    impact = ENERGY["REVIEW"]["asset"](ENERGY["IMPACT"], unreal.NiagaraSystem)
    contact_tag = ENERGY["REVIEW"]["BOXING_CONTACT_TAG"]
    previous = []
    for index, skill in enumerate(skills):
        ENERGY["preflight"](skill, index, launch, impact)
        montage = get(skill, "attack_montage")
        sequence_path = f"{AUTHOR['OUTPUT']}/A_KnuckleBoxing_{AUTHOR['NAMES'][index]}"
        sequence = AUTHOR["require_asset"](sequence_path, unreal.AnimSequence)
        timing = contact_timing(skill, montage)
        previous.append({"montage": montage, "sequence": sequence, "timing": timing,
                         "poses": pose_samples(read_poses, sequence, pose_sample_times(timing)),
                         "anchors": json.loads(assets.get_metadata_tag(montage, contact_tag))})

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
        poses = pose_samples(read_poses, motion["sequence"], pose_sample_times(timing))
        rows.append({"name": name, "skill": path(skill), "montage": path(montage), "sequence": path(motion["sequence"]),
                     "source": motion["sources"], "duration_seconds": motion["duration"], "animation_play_rate": get(skill, "animation_play_rate"),
                     "contact_timing_before": before["timing"], "contact_timing_after": timing,
                     "poses_before": before["poses"], "poses_after": poses,
                     "anchors_before": before["anchors"], "anchors_after": anchors, "contact_poses": motion["metrics"]})

    ENERGY["main"]()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({"skills": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_STRIKE_PRESENTATION_APPLIED skills={len(rows)} report={REPORT}")


if __name__ == "__main__":
    main()

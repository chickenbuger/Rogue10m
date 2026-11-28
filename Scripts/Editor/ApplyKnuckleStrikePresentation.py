"""Refresh the owned boxing motion and the matching launch/impact anchors."""

import json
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
        count = int(get(skill, "hit_count"))
        first = float(get(skill, "hit_start_delay_seconds"))
        speed = float(get(skill, "animation_play_rate"))
        last = first + (count - 1) * speed * float(get(skill, "hit_interval"))
        sequence_path = f"{AUTHOR['OUTPUT']}/A_KnuckleBoxing_{AUTHOR['NAMES'][index]}"
        sequence = AUTHOR["require_asset"](sequence_path, unreal.AnimSequence)
        times = {"ready": 0.0, "load": first * 0.40, "first_contact": first, "last_contact": last,
                 "recovery": montage.get_play_length() * 0.86}
        if count > 1:
            times["finisher_load"] = last - 0.5 * speed * float(get(skill, "hit_interval"))
            times["finisher_follow_through"] = last + 0.062
        previous.append({"montage": montage, "sequence": sequence, "timing": times,
                         "poses": pose_samples(read_poses, sequence, times),
                         "anchors": json.loads(assets.get_metadata_tag(montage, contact_tag))})

    motions = AUTHOR["prepare_motions"](skills)
    rows = []
    for name, skill, motion, before in zip(names, skills, motions, previous):
        if motion["montage"] != before["montage"] or motion["sequence"] != before["sequence"]:
            raise RuntimeError(f"Unexpected new boxing package for {name}")
        anchors = BOXING["contact_samples"](motion, get(skill, "animation_play_rate"))
        for old, new in zip(before["anchors"], anchors, strict=True):
            if old["hand"] != new["hand"] or abs(old["delay_seconds"] - new["delay_seconds"]) > 0.001:
                raise RuntimeError(f"Unexpected timing change for {name}")
        montage = motion["montage"]
        if anchors != before["anchors"]:
            assets.set_metadata_tag(montage, contact_tag, json.dumps(anchors))
            if not assets.save_loaded_asset(montage, only_if_is_dirty=False):
                raise RuntimeError(f"Could not save updated contact anchors on {path(montage)}")
        poses = pose_samples(read_poses, motion["sequence"], before["timing"])
        rows.append({"name": name, "skill": path(skill), "montage": path(montage), "sequence": path(motion["sequence"]),
                     "source": motion["sources"], "duration_seconds": motion["duration"], "animation_play_rate": get(skill, "animation_play_rate"),
                     "poses_before": before["poses"], "poses_after": poses,
                     "anchors_before": before["anchors"], "anchors_after": anchors, "contact_poses": motion["metrics"]})

    ENERGY["main"]()
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({"skills": rows}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_STRIKE_PRESENTATION_APPLIED skills={len(rows)} report={REPORT}")


if __name__ == "__main__":
    main()

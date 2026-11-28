"""Bind the three existing Knuckle combo skills to the project boxing review motions."""

import json
from pathlib import Path
import runpy

import unreal


HERE = Path(__file__).resolve().parent
REVIEW = runpy.run_path(str(HERE / "CreateSkillReview.py"))
AUTHOR = runpy.run_path(str(HERE / "PrepareKnuckleBoxingMotion.py"))
SKILL_ROOT = "/Game/DataAsset/AttackSkill/ClassCombat/Knuckle/DA_Attack_Knuckle_Primary"
IMPACT = "/Game/Rogue10m/VFX/Character/Combat/Knuckle/NS_KnuckleBoxing_Impact"
REPORT = Path(unreal.Paths.project_saved_dir()) / "KnuckleBoxing" / "bindings.json"
SCALES = (0.22, 0.28, 0.20)
DURATIONS = (0.10, 0.10, 0.08)
PRESERVED_FIELDS = (
    "damage", "min_damage_ratio_multiplier", "max_damage_ratio_multiplier", "attack_cooldown",
    "attack_range", "attack_trace_radius", "box_half_width", "box_half_height", "attack_shape",
    "hit_mode", "hit_count", "max_targets_per_hit", "max_hits_per_target", "hit_start_delay_seconds",
    "animation_play_rate", "input_slot", "enable_combo", "combo_input_slot", "next_combo_skill",
    "combo_window_open_seconds", "combo_window_close_seconds", "enable_melee_readability_vfx",
)


def get(obj, name):
    return obj.get_editor_property(name)


def path(asset):
    return asset.get_path_name() if asset else None


def summary(skill):
    return {
        "montage": path(get(skill, "attack_montage")), "cast": path(get(skill, "cast_effect")),
        "impact": path(get(skill, "impact_effect")), "first_montage_contact": get(skill, "hit_start_delay_seconds"),
        "hit_count": get(skill, "hit_count"), "neutral_hit_interval": get(skill, "hit_interval"),
        "animation_play_rate": get(skill, "animation_play_rate"), "hand_socket": str(get(skill, "effect_attach_socket")),
        "off_hand": get(skill, "spawn_effect_on_off_hand"), "impact_scale": get(skill, "impact_effect_scale"),
        "impact_duration": get(skill, "impact_effect_emission_duration"),
    }


def contact_samples(motion, rate):
    samples = []
    for hit in motion["metrics"]:
        x, y, z = hit["component_hand_cm"]
        samples.append({"hand": hit["hand"], "delay_seconds": hit["montage_seconds"] / rate,
                        # The review skeletal mesh faces -X with a relative yaw of +90 degrees.
                        "offset_cm": [-y, x, z]})
    return samples


def load_review_scope():
    review = REVIEW["SkillReviewLevel"]()
    if review.levels.is_in_play_in_editor() or unreal.EditorLoadingAndSavingUtils.get_dirty_map_packages():
        raise RuntimeError("The boxing authoring requires an idle editor and a saved review map")
    level = REVIEW["LEVEL"]
    world = review.editor.get_editor_world()
    if world.get_path_name().split(".")[0] != level and not review.levels.load_level(level):
        raise RuntimeError(f"Cannot open {level}")

    require = REVIEW["asset"]
    skills = [require(f"{SKILL_ROOT}{index:02d}", unreal.Rogue10mAttackSkillData) for index in (1, 2, 3)]
    catalog_rows = {row["attack"].get_path_name(): row for row in REVIEW["CATALOG"]["collect_skills"]()
                    if row["group"] == "Knuckle"}
    names = [catalog_rows[path(skill)]["name"] for skill in skills]
    actors = {}
    for actor in review.actors.get_all_level_actors():
        if actor.get_class() == review.station_class and str(actor.get_folder_path()) == "Skill Review/Knuckle":
            name = str(get(actor, "skill_name"))
            if name in names:
                if name in actors:
                    raise RuntimeError(f"Duplicate Knuckle review station: {name}")
                actors[name] = actor
    if set(actors) != set(names):
        raise RuntimeError(f"Could not locate precisely the three combo stations: {names}")
    return review, level, skills, catalog_rows, names, actors


def main():
    review, level, skills, catalog_rows, names, actors = load_review_scope()
    if any(get(skill, "contact_launch_effect") for skill in skills):
        # The later volume pass owns its effect tuning and uses the existing boxing mounts.
        unreal.log("KNUCKLE_BOXING_MOTION_ALREADY_APPLIED: use ApplyKnuckleEnergyReview.py to refresh active volume cues")
        return
    require = REVIEW["asset"]
    impact = require(IMPACT, unreal.NiagaraSystem)

    baseline = [summary(skill) for skill in skills]
    invariants = [{field: get(skill, field) for field in PRESERVED_FIELDS} for skill in skills]
    for skill in skills:
        bound = path(get(skill, "attack_montage")) or ""
        if not bound.startswith(("/Game/Rogue10m/Animation/Combat/FistAuthored/", AUTHOR["OUTPUT"] + "/")):
            raise RuntimeError(f"Unexpected pre-existing montage on {path(skill)}: {bound}")
    motions = AUTHOR["prepare_motions"](skills, flurry_interval=0.115)
    review.preferred = require(REVIEW["VFX_REVIEW"]["MANNY"], unreal.SkeletalMesh)
    results = []
    for index, (skill, motion, name, before, expected) in enumerate(zip(skills, motions, names, baseline, invariants)):
        montage = motion["montage"]
        samples = contact_samples(motion, get(skill, "animation_play_rate"))
        unreal.EditorAssetLibrary.set_metadata_tag(montage, REVIEW["BOXING_CONTACT_TAG"], json.dumps(samples))
        skill.set_editor_properties({
            "attack_montage": montage, "hit_interval": motion["hit_interval"],
            "cast_effect": None, "attack_effect": None, "impact_effect": impact,
            "impact_effect_scale": SCALES[index], "impact_effect_emission_duration": DURATIONS[index],
            "attack_effect_time_dilation": 1.0,
            "effect_attach_socket": motion["hands"][0], "spawn_effect_on_off_hand": index == 2,
            "off_hand_effect_attach_socket": "hand_r" if motion["hands"][0] == "hand_l" else "hand_l",
        })
        if any(get(skill, field) != value for field, value in expected.items()) or get(skill, "authored_contact_times"):
            raise RuntimeError(f"A preserved skill property changed: {path(skill)}")
        row = REVIEW["attack_preview"](catalog_rows[path(skill)])
        phases = [str(get(effect, "phase")) for effect in row["cues"]]
        if len(phases) != get(skill, "hit_count") or any(not phase.startswith("Impact") for phase in phases):
            raise RuntimeError(f"Expected contact-only cues for {name}: {phases}")
        review.apply_presentation(actors[name], row)
        results.append({"name": name, "skill": path(skill), "sequence": path(motion["sequence"]),
                        "source": motion["sources"], "source_contact_seconds": motion["source_contact_seconds"],
                        "duration": motion["duration"], "before": before, "after": summary(skill),
                        "review_contacts": samples, "pose_contacts": motion["metrics"]})

    for skill, motion in zip(skills, motions):
        for asset in (motion["montage"], skill):
            if not unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False):
                raise RuntimeError(f"Could not save {path(asset)}")
    if not review.levels.save_current_level():
        raise RuntimeError(f"Could not save {level}")
    review.validate(list(REVIEW["collect_previews"]()))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({"map": level, "skills": results}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_BOXING_APPLIED skills={len(results)} path={REPORT}")


if __name__ == "__main__":
    main()

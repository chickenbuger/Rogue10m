"""Prepare and bind owned volumetric effects for the three Knuckle boxing skills."""

import json
import math
from pathlib import Path
import runpy

import unreal


BOXING = runpy.run_path(str(Path(__file__).with_name("ApplyKnuckleBoxingReview.py")))
REVIEW = BOXING["REVIEW"]
get = BOXING["get"]
path = BOXING["path"]
VFX_ROOT = "/Game/Rogue10m/VFX/Character/Combat/Knuckle"
LAUNCH = f"{VFX_ROOT}/NS_KnuckleEnergy_Launch"
IMPACT = f"{VFX_ROOT}/NS_KnuckleEnergy_Impact"
FLURRY_FINISHER_LAUNCH = f"{VFX_ROOT}/NS_KnuckleEnergy_FlurryFinisherLaunch"
FLURRY_FINISHER_IMPACT = f"{VFX_ROOT}/NS_KnuckleEnergy_FlurryFinisherImpact"
PRIMARY_EFFECT_PATHS = (
    (f"{VFX_ROOT}/NS_KnuckleEnergy_JabLaunch", f"{VFX_ROOT}/NS_KnuckleEnergy_JabImpact"),
    (f"{VFX_ROOT}/NS_KnuckleEnergy_CrossLaunch", f"{VFX_ROOT}/NS_KnuckleEnergy_CrossImpact"),
    (LAUNCH, IMPACT),
)
CLONE_SOURCE_TAG = "Rogue10m.KnucklePrimaryNiagaraSource"
REPORT = Path(unreal.Paths.project_saved_dir()) / "KnuckleEnergy" / "bindings.json"
LAUNCH_SCALES = (0.92, 1.18, 0.82)
IMPACT_SCALES = (0.72, 1.00, 0.69)
LAUNCH_DURATION = 0.28
IMPACT_DURATION = 0.23
FIRST_PERSON_LAUNCH_MULTIPLIER = 0.24
FIRST_PERSON_IMPACT_MAX_SCALE = 0.14


def target_effect_paths(index):
    return PRIMARY_EFFECT_PATHS[index]


def load_skill_effects(index):
    return tuple(REVIEW["asset"](package, unreal.NiagaraSystem) for package in target_effect_paths(index))


def ensure_variant(base, target):
    assets = unreal.EditorAssetLibrary
    if assets.does_asset_exist(target):
        effect = REVIEW["asset"](target, unreal.NiagaraSystem)
        if assets.get_metadata_tag(effect, CLONE_SOURCE_TAG) != base:
            raise RuntimeError(f"Refusing to replace an unowned Niagara package: {target}")
        return effect

    effect = assets.duplicate_asset(base, target)
    if not isinstance(effect, unreal.NiagaraSystem) or path(effect).split(".", 1)[0] != target:
        raise RuntimeError(f"Could not duplicate {base} as {target}")
    assets.set_metadata_tag(effect, CLONE_SOURCE_TAG, base)
    if not assets.save_loaded_asset(effect, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save Niagara variant {target}")
    return effect


def ensure_variants():
    """Create the four independent packages before their Niagara stacks are tuned."""
    for base in (LAUNCH, IMPACT):
        REVIEW["asset"](base, unreal.NiagaraSystem)

    variants = {}
    for targets in PRIMARY_EFFECT_PATHS[:2]:
        for base, target in zip((LAUNCH, IMPACT), targets, strict=True):
            ensure_variant(base, target)
            variants[target] = base
    unreal.log(f"KNUCKLE_PRIMARY_NIAGARA_VARIANTS_READY count={len(variants)}")
    return variants


def ensure_flurry_finisher_variant():
    REVIEW["asset"](LAUNCH, unreal.NiagaraSystem)
    effect = ensure_variant(LAUNCH, FLURRY_FINISHER_LAUNCH)
    unreal.log(f"KNUCKLE_FLURRY_FINISHER_VARIANT_READY asset={path(effect)}")
    return effect


def ensure_flurry_finisher_impact():
    return ensure_variant(PRIMARY_EFFECT_PATHS[1][1], FLURRY_FINISHER_IMPACT)


def apply_flurry_finisher_impact():
    """Bind the final impact on the attack data used by both the game and review."""
    _, _, skills, _, names, actors = BOXING["load_review_scope"]()
    skill = skills[2]
    actor = actors[names[2]]
    launch, impact = load_skill_effects(2)
    preflight(skill, 2, launch, impact)
    final_launch = REVIEW["asset"](FLURRY_FINISHER_LAUNCH, unreal.NiagaraSystem)
    final_impact = REVIEW["asset"](FLURRY_FINISHER_IMPACT, unreal.NiagaraSystem)
    if (get(actor, "range_attack_data") != skill or get(skill, "impact_effect") != impact
            or get(skill, "final_contact_launch_effect") != final_launch
            or unreal.EditorAssetLibrary.get_metadata_tag(final_impact, CLONE_SOURCE_TAG) != PRIMARY_EFFECT_PATHS[1][1]):
        raise RuntimeError("Unexpected Flurry or Niagara source binding")
    impacts = [cue for cue in get(actor, "phase_cues") if str(get(cue, "phase")) == "Impact06"]
    if len(impacts) != 1 or get(impacts[0], "system") != impact:
        raise RuntimeError("Expected the saved base Impact06 cue on the Flurry station")

    assets = unreal.EditorAssetLibrary
    setting = "final_impact_effect"
    prior = get(skill, setting)
    if prior not in (None, final_impact):
        raise RuntimeError(f"Existing final impact belongs to another effect: {path(prior)}")
    if prior != final_impact:
        if any(package.get_name() == path(skill).split(".", 1)[0]
               for package in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()):
            raise RuntimeError(f"Save or reopen {path(skill)} before binding the final impact")
        skill.set_editor_property(setting, final_impact)
        if get(skill, setting) != final_impact or not assets.save_loaded_asset(skill, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save the final impact on {path(skill)}")
    unreal.log(f"KNUCKLE_FLURRY_FINISHER_IMPACT_APPLIED skill={path(skill)} system={path(final_impact)}")


def equivalent(current, expected):
    if isinstance(expected, float):
        return math.isclose(current, expected, rel_tol=1e-6, abs_tol=1e-7)
    return current == expected


def settings(skill, launch, impact, index):
    return {
        "contact_launch_effect": launch,
        "contact_launch_effect_scale": LAUNCH_SCALES[index],
        "contact_launch_effect_emission_duration": LAUNCH_DURATION,
        "first_person_contact_launch_scale_multiplier": FIRST_PERSON_LAUNCH_MULTIPLIER,
        "alternate_contact_launch_hands": index == 2,
        "impact_effect": impact,
        "impact_effect_scale": IMPACT_SCALES[index],
        "impact_effect_emission_duration": IMPACT_DURATION,
        "first_person_impact_scale_multiplier": min(get(skill, "first_person_impact_scale_multiplier"),
                                                   FIRST_PERSON_IMPACT_MAX_SCALE / IMPACT_SCALES[index]),
        "first_person_emission_duration_multiplier": min(get(skill, "first_person_emission_duration_multiplier"),
                                                        0.07 / IMPACT_DURATION),
    }


def serialized(settings_dict):
    return {name: path(value) if isinstance(value, unreal.Object) else value
            for name, value in settings_dict.items()}


def preflight(skill, index, launch, impact):
    montage = get(skill, "attack_montage")
    expected = f"{BOXING['AUTHOR']['OUTPUT']}/AM_KnuckleBoxing_{BOXING['AUTHOR']['NAMES'][index]}"
    if not montage or path(montage).split(".")[0] != expected:
        raise RuntimeError(f"Install the matching boxing motion before binding volume effects: {path(skill)}")
    tag = unreal.EditorAssetLibrary.get_metadata_tag(montage, REVIEW["BOXING_CONTACT_TAG"])
    contacts = json.loads(tag) if tag else []
    hands = (["hand_l"], ["hand_r"], ["hand_l", "hand_r"] * 3)[index]
    if [sample["hand"] for sample in contacts] != hands or len(contacts) != get(skill, "hit_count"):
        raise RuntimeError(f"Unexpected hand-contact metadata on {path(montage)}")
    launch_asset = get(skill, "contact_launch_effect")
    impact_asset = get(skill, "impact_effect")
    if launch_asset and launch_asset != launch and path(launch_asset).split(".", 1)[0] != LAUNCH:
        raise RuntimeError(f"Existing contact launch belongs to another setup: {path(skill)}")
    if not impact_asset or (impact_asset != impact and path(impact_asset).split(".", 1)[0] not in (IMPACT, BOXING["IMPACT"])):
        raise RuntimeError(f"Existing contact impact belongs to another setup: {path(skill)}")
    if get(skill, "cast_effect") or get(skill, "attack_effect") or not get(skill, "enable_attack_effects"):
        raise RuntimeError(f"Expected an enabled contact-only skill: {path(skill)}")
    return contacts


def apply_flurry_finisher():
    """Update only the Flurry source skill and its saved Launch06 system."""
    review, level, skills, catalog_rows, names, actors = BOXING["load_review_scope"]()
    skill = skills[2]
    actor = actors[names[2]]
    launch, impact = load_skill_effects(2)
    preflight(skill, 2, launch, impact)
    if get(actor, "range_attack_data") != skill or get(skill, "contact_launch_effect") != launch:
        raise RuntimeError("Install the existing Flurry review bindings before the finisher release")

    finisher = REVIEW["asset"](FLURRY_FINISHER_LAUNCH, unreal.NiagaraSystem)
    setting = "final_contact_launch_effect"
    prior = get(skill, setting)
    if prior and prior != finisher:
        raise RuntimeError(f"Existing Flurry finisher binding belongs to another effect: {path(prior)}")
    dirty = {package.get_name() for package in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
    if path(skill).split(".", 1)[0] in dirty:
        raise RuntimeError(f"Save or reopen {path(skill)} before applying this scoped binding")

    cues = list(get(actor, "phase_cues"))
    final_indices = [index for index, item in enumerate(cues) if str(get(item, "phase")) == "Launch06"]
    if len(final_indices) != 1:
        raise RuntimeError("Expected exactly one saved Launch06 on the Flurry station")
    final = cues[final_indices[0]]
    prior_cue = get(final, "system")
    if prior_cue not in (launch, finisher):
        raise RuntimeError(f"Existing Launch06 belongs to another effect: {path(prior_cue)}")
    final.set_editor_property("system", finisher)

    skill_changed = prior != finisher
    cue_changed = prior_cue != finisher
    if skill_changed:
        skill.set_editor_property(setting, finisher)
    try:
        row = REVIEW["attack_preview"](catalog_rows[path(skill)])
        if get(skill, setting) != finisher or (
                [item.export_text() for item in cues] != [item.export_text() for item in row["cues"]]):
            raise RuntimeError("Changing the Flurry finisher would alter another saved cue or its timing")
    except Exception:
        if skill_changed:
            skill.set_editor_property(setting, prior)
        raise

    if skill_changed and not unreal.EditorAssetLibrary.save_loaded_asset(skill, only_if_is_dirty=False):
        raise RuntimeError(f"Could not save {path(skill)}")
    if cue_changed:
        actor.set_editor_property("phase_cues", cues)
        if [item.export_text() for item in get(actor, "phase_cues")] != [item.export_text() for item in cues]:
            raise RuntimeError("Flurry cue changes did not round-trip")
        if not review.levels.save_current_level():
            raise RuntimeError(f"Could not save {level}")
    review.validate(list(REVIEW["collect_previews"]()))
    result = {"skill": path(skill), "station": actor.get_name(), "phase": "Launch06", "system": path(finisher),
              "skill_changed": skill_changed, "cue_changed": cue_changed}
    unreal.log(f"KNUCKLE_FLURRY_FINISHER_APPLIED {json.dumps(result)}")
    return result


def main():
    review, level, skills, catalog_rows, names, actors = BOXING["load_review_scope"]()
    effects = [load_skill_effects(index) for index in range(len(skills))]
    contacts = [preflight(skill, index, *effects[index]) for index, skill in enumerate(skills)]
    intended = [settings(skill, *effects[index], index) for index, skill in enumerate(skills)]
    baselines = [{name: get(skill, name) for name in properties} for skill, properties in zip(skills, intended)]
    dirty = {package.get_name() for package in unreal.EditorLoadingAndSavingUtils.get_dirty_content_packages()}
    changed_skills = []
    rows = []
    try:
        for skill, properties in zip(skills, intended):
            changes = {name: value for name, value in properties.items() if not equivalent(get(skill, name), value)}
            if changes:
                changed_skills.append(skill)
                skill.set_editor_properties(changes)
            if any(not equivalent(get(skill, name), value) for name, value in properties.items()):
                raise RuntimeError(f"Volume effect setting did not round-trip: {path(skill)}")
            row = REVIEW["attack_preview"](catalog_rows[path(skill)])
            names_by_cue = [str(get(cue, "phase")) for cue in row["cues"]]
            expected = [phase + ("" if index == 0 else f"{index + 1:02d}")
                        for index in range(get(skill, "hit_count")) for phase in ("Launch", "Impact")]
            if names_by_cue != expected:
                raise RuntimeError(f"Expected eight paired launch/impact contacts across the boxing skills: {path(skill)}")
            rows.append(row)
    except Exception:
        for skill, baseline in zip(skills, baselines):
            if skill in changed_skills:
                skill.set_editor_properties(baseline)
        raise

    changed_stations = []
    for name, row in zip(names, rows):
        actor = actors[name]
        current = [cue.export_text() for cue in get(actor, "phase_cues")]
        expected = [cue.export_text() for cue in row["cues"]]
        subtitle = REVIEW["format_card"](row)
        if current != expected or str(get(actor, "skill_subtitle")) != subtitle:
            actor.set_editor_properties({"phase_cues": row["cues"], "skill_subtitle": subtitle})
            changed_stations.append(name)

    for skill in skills:
        if skill in changed_skills or path(skill).split(".")[0] in dirty:
            if not unreal.EditorAssetLibrary.save_loaded_asset(skill, only_if_is_dirty=False):
                raise RuntimeError(f"Could not save {path(skill)}; reopen the saved review map before retrying")
    if changed_stations and not review.levels.save_current_level():
        raise RuntimeError(f"Could not save {level}; reopen the saved review map before retrying")
    review.validate(list(REVIEW["collect_previews"]()))

    result = [{"skill": path(skill), "name": name, "montage": path(get(skill, "attack_montage")),
               "contacts": markers, "before": serialized(previous),
               "after": serialized({key: get(skill, key) for key in properties})}
              for skill, name, markers, previous, properties in zip(skills, names, contacts, baselines, intended)]
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(json.dumps({"map": level, "skills": result, "changed_skills": [path(skill) for skill in changed_skills],
                                  "changed_stations": changed_stations}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_ENERGY_APPLIED skills=3 stations=3 launch_cues=8 impact_cues=8 report={REPORT}")


if __name__ == "__main__":
    main()

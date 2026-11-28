"""Bind the existing three Knuckle stations to their actual melee attack data."""

from pathlib import Path
import runpy

import unreal


BOXING = runpy.run_path(str(Path(__file__).with_name("ApplyKnuckleBoxingReview.py")))
get = BOXING["get"]


def main():
    review, level, skills, _, names, actors = BOXING["load_review_scope"]()
    bindings = list(zip(skills, (actors[name] for name in names)))
    for skill, station in bindings:
        launch = get(skill, "contact_launch_effect")
        cues = [cue for cue in get(station, "phase_cues") if str(get(cue, "phase")) == "Launch"]
        if (
            not get(skill, "enable_melee_readability_vfx")
            or get(skill, "attack_shape") == unreal.Rogue10mAttackShape.PROJECTILE
            or not launch
            or not cues
            or any(get(cue, "system") != launch for cue in cues)
            or get(station, "preview_animation") != get(skill, "attack_montage")
            or get(station, "range_attack_data") not in (None, skill)
        ):
            raise RuntimeError(f"Range binding does not match {skill.get_path_name()}")

    changed = [(skill, station) for skill, station in bindings if get(station, "range_attack_data") is None]
    for skill, station in changed:
        station.set_editor_property("range_attack_data", skill)
        if get(station, "range_attack_data") != skill:
            raise RuntimeError(f"Range binding did not round-trip for {skill.get_path_name()}")
    if changed and not review.levels.save_current_level():
        raise RuntimeError(f"Could not save {level}")
    unreal.log(f"KNUCKLE_RANGE_REVIEW_APPLIED stations={len(bindings)} changed={len(changed)}")


if __name__ == "__main__":
    main()

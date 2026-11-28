"""Configure confirmed target recoil on the three production Knuckle combo skills."""

import json
from pathlib import Path

import unreal


SKILL_ROOT = "/Game/DataAsset/AttackSkill/ClassCombat/Knuckle"
VFX_ROOT = "/Game/Rogue10m/VFX/Character/Combat/Knuckle"
GARRET_ROOT = "/Game/Polyart/ModularStylizedChars/Meshes/SkeletalMeshes/Characters"
AZATHOR_DATA = "/Game/Rogue10m/World/OpenWorld/Monsters/DA_OW_AbyssOverlordAzathor"
AZATHOR_PROFILE = "/Game/Rogue10m/Characters/Boss/AzathorHuman20261110/DA_HumanBoss_AttackProfile"
RECOIL_PROPERTY = "confirmed_target_recoil_degrees"
SKILL_CONFIG = (
    ("DA_Attack_Knuckle_Primary01", "연환권", "NS_KnuckleEnergy_JabImpact", 1, 9.5),
    ("DA_Attack_Knuckle_Primary02", "붕권", "NS_KnuckleEnergy_CrossImpact", 1, 18.0),
    ("DA_Attack_Knuckle_Primary03", "백열난무", "NS_KnuckleEnergy_Impact", 6, 28.0),
)


def asset_path(asset):
    return asset.get_path_name() if asset else None


def require_asset(path, expected_type):
    asset = unreal.load_asset(path)
    if not isinstance(asset, expected_type):
        raise RuntimeError(f"Expected {expected_type.__name__} at {path}")
    return asset


def attack_bindings(skill):
    return {
        "skill_name": str(skill.get_editor_property("skill_name")),
        "hit_count": skill.get_editor_property("hit_count"),
        "impact_effect": asset_path(skill.get_editor_property("impact_effect")),
        "attack_montage": asset_path(skill.get_editor_property("attack_montage")),
    }


def inspect_azathor():
    data = require_asset(AZATHOR_DATA, unreal.Rogue10mMonsterDataAsset)
    expected_profile = require_asset(AZATHOR_PROFILE, unreal.Rogue10mMonsterAttackPatternProfile)
    expected_mesh = require_asset(f"{GARRET_ROOT}/SK_Garret_FullBody", unreal.SkeletalMesh)
    expected_physics = require_asset(f"{GARRET_ROOT}/PHYS_Garret_FullBody_PhysicsAsset", unreal.PhysicsAsset)
    profile = data.get_editor_property("attack_pattern_profile")
    mesh = data.get_editor_property("skeletal_mesh")
    if profile != expected_profile or mesh != expected_mesh:
        raise RuntimeError(f"Unexpected Azathor profile or mesh: {asset_path(profile)}, {asset_path(mesh)}")

    physics = mesh.get_editor_property("physics_asset")
    use_humanoid = profile.get_editor_property("use_humanoid_anim_instance")
    if physics != expected_physics or not use_humanoid:
        raise RuntimeError(f"Unexpected Azathor physics or native animation setup: {asset_path(physics)}, {use_humanoid}")

    probe = unreal.SkeletalMeshComponent()
    probe.set_skeletal_mesh_asset(mesh)
    mesh_bones = {str(probe.get_bone_name(index)) for index in range(probe.get_num_bones())}
    spine = [f"spine_{index:02d}" for index in range(1, 6)]
    if not set(spine).issubset(mesh_bones):
        raise RuntimeError(f"Azathor Garret mesh is missing spine bones: {sorted(set(spine) - mesh_bones)}")

    return {
        "data_asset": asset_path(data),
        "attack_profile": asset_path(profile),
        "skeletal_mesh": asset_path(mesh),
        "physics_asset": asset_path(physics),
        "spine_bones": spine,
        "use_humanoid_anim_instance": use_humanoid,
        "blend_legacy_locomotion": profile.get_editor_property("blend_legacy_locomotion"),
    }


def apply():
    azathor = inspect_azathor()
    configured_skills = []
    for asset_name, skill_name, impact_name, hit_count, degrees in SKILL_CONFIG:
        skill = require_asset(f"{SKILL_ROOT}/{asset_name}", unreal.Rogue10mAttackSkillData)
        bindings = attack_bindings(skill)
        if (bindings["skill_name"] != skill_name or bindings["hit_count"] != hit_count
                or bindings["impact_effect"] != f"{VFX_ROOT}/{impact_name}.{impact_name}"):
            raise RuntimeError(f"Unexpected Knuckle bindings on {asset_path(skill)}: {bindings}")
        source_path = asset_path(skill).split(".", 1)[0].replace("/Game/", "Content/", 1) + ".uasset"
        configured_skills.append((skill, {
            "source_path": source_path,
            "skill": asset_path(skill),
            **bindings,
            "before_recoil_degrees": skill.get_editor_property(RECOIL_PROPERTY),
            "confirmed_target_recoil_degrees": degrees,
        }))

    saved_assets = []
    for skill, row in configured_skills:
        degrees = row["confirmed_target_recoil_degrees"]
        if row["before_recoil_degrees"] != degrees:
            skill.set_editor_property(RECOIL_PROPERTY, degrees)
            if skill.get_editor_property(RECOIL_PROPERTY) != degrees:
                raise RuntimeError(f"Could not set recoil on {row['skill']}")
            if any(row[key] != value for key, value in attack_bindings(skill).items()):
                raise RuntimeError(f"Knuckle bindings changed while setting recoil on {row['skill']}")
            if not unreal.EditorAssetLibrary.save_loaded_asset(skill, only_if_is_dirty=True):
                raise RuntimeError(f"Could not save {row['skill']}")
            saved_assets.append(row["source_path"])

    report = {
        "skills": [row for _, row in configured_skills],
        "verified_azathor_assets": azathor,
        "saved_assets": saved_assets,
        "idempotent": not saved_assets,
        "map_saved": False,
    }
    receipt = Path(unreal.Paths.project_saved_dir()).resolve() / "KnuckleLiveRecoil" / "bindings.json"
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    unreal.log(f"KNUCKLE_LIVE_RECOIL_CONFIGURED saved={len(saved_assets)} receipt={receipt}")
    return receipt


if __name__ == "__main__":
    apply()

"""Read the applied gameplay attack profiles and hybrid catalog for SkillReview."""

import re

import unreal


CHARACTER_DATA = "/Game/DataAsset/Character/DA_Character_Default"
HYBRID_CATALOG = "/Game/DataAsset/SkillTree/DA_HybridSkillTreeCatalog"
ATTACK_REF = re.compile(r"/Game/DataAsset/AttackSkill/[A-Za-z0-9_./]+")
DIRECT_SKILL_FIELD = re.compile(r"(?:^|[(,])\s*Skill\s*=\s*([^,)]+)")
GROUPS = {
    "Unarmed": "Unarmed",
    "Knuckle": "Knuckle",
    "GreatSword": "Greatsword",
    "Staff": "Staff",
    "Bow": "Bow",
    "Dagger": "Dagger",
    "DualBlades": "Dual Blades",
    "DualDaggers": "Dual Daggers",
    "LongSword": "Longsword",
    "Shield": "Shield",
    "Shuriken": "Shuriken",
    "SwordBuckler": "Sword and Buckler",
}


def require_asset(path, kind):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if not isinstance(asset, kind):
        raise RuntimeError(f"Invalid SkillReview source {path}: expected {kind.__name__}")
    return asset


def package(object_path):
    return object_path.split(".", 1)[0]


def attack_refs(exported_text):
    return list(dict.fromkeys(package(path) for path in ATTACK_REF.findall(exported_text)))


def hybrid_nodes(catalog):
    rows = {}
    for node in catalog.get_editor_property("nodes"):
        node_id = str(node.get_editor_property("node_id"))
        track = {"F": "Knuckle", "G": "Greatsword"}.get(node_id.partition(".")[0])
        if track is None:
            continue
        # Struct export retains unresolved TSoftObjectPtr paths, which the Python
        # object accessor can report as null until the referenced object is loaded.
        text = node.export_text()
        direct_field = DIRECT_SKILL_FIELD.search(text)
        direct = set(attack_refs(direct_field.group(1))) if direct_field else set()
        for path in attack_refs(text):
            row = ({"name": str(node.get_editor_property("display_name")), "id": node_id}
                   if path in direct else {"name": None, "id": node_id})
            key = (track, path)
            # The individual node supplies the visible name when the same skill
            # also appears in a bundle such as F.Basic.GrantedSkills.
            if key not in rows or path in direct:
                rows[key] = row
    if not any(row["name"] for row in rows.values()):
        raise RuntimeError("Could not resolve the applied hybrid catalog's named attack nodes")
    return rows


def is_active(attack):
    return bool(attack) and attack.get_editor_property("skill_tree_node_type") == (
        unreal.Rogue10mSkillTreeNodeType.ACTIVE_TECHNIQUE)


def effective_profile_skills(profile):
    """Yield each profile's eligible fixed, combo and equipable attacks."""
    slots = unreal.Rogue10mAttackInputSlot
    defaults = dict(profile.get_editor_property("default_skill_bindings"))
    novice = profile.get_editor_property("weapon_type") == unreal.Rogue10mWeaponType.UNARMED
    explicit = profile.has_explicit_active_technique_catalog()
    selectable = list(profile.get_validated_active_technique_catalog()) if explicit else list(
        profile.get_editor_property("skill_tree_skills"))
    if explicit and not selectable:
        raise RuntimeError(f"Invalid explicit technique catalog: {profile.get_path_name()}")

    paths = set()

    def add(attack, availability, binding):
        if not is_active(attack):
            return None
        key = attack.get_path_name()
        if key in paths:
            return None
        paths.add(key)
        return attack, availability, binding

    for slot, attack in sorted(defaults.items(), key=lambda item: str(item[0])):
        if not is_active(attack):
            continue
        target = slot
        if slot == slots.CHARGED_PRIMARY and slots.CHARGED_SPECIAL not in defaults:
            target = slots.CHARGED_SPECIAL
        if target != slots.PRIMARY and (novice or not attack.is_allowed_in_loadout_slot(target)
                                       or (explicit and attack not in selectable)):
            continue
        row = add(attack, "profile_default", str(target))
        if row:
            yield row
        while attack.get_editor_property("enable_combo"):
            following = attack.get_editor_property("next_combo_skill")
            row = add(following, "combo_followup", str(attack.get_editor_property("combo_input_slot")))
            if not row:
                break
            yield row
            attack = following

    if not novice:
        for attack in selectable:
            if is_active(attack) and any(attack.is_allowed_in_loadout_slot(slot) for slot in (
                    slots.MOUSE_CHORD, slots.CHARGED_SPECIAL, slots.SPECIAL)):
                row = add(attack, "profile_technique", str(attack.get_allowed_slot_text()))
                if row:
                    yield row


def collect_skills():
    """Return reflected active attacks with their game-visible naming and source."""
    character = require_asset(CHARACTER_DATA, unreal.Rogue10mCharacterDataAsset)
    catalog = require_asset(HYBRID_CATALOG, unreal.Rogue10mSkillTreeDataAsset)
    nodes = hybrid_nodes(catalog)
    profiles = {}
    for profile in character.get_editor_property("weapon_skill_profiles"):
        if not profile:
            continue
        suffix = profile.get_name().rsplit("_", 1)[-1]
        if suffix not in GROUPS or suffix in profiles:
            raise RuntimeError(f"Unexpected current weapon profile: {profile.get_path_name()}")
        profiles[suffix] = profile

    result = []
    for family, group in GROUPS.items():
        profile = profiles.get(family)
        if profile is None:
            continue
        included = set()
        for attack, availability, binding in effective_profile_skills(profile):
            path = package(attack.get_path_name())
            node = nodes.get((group, path))
            name = str(attack.get_editor_property("skill_name")).strip()
            result.append({
                "group": group, "name": (node and node["name"]) or name,
                "combat_name": name, "attack": attack, "id": path.rsplit("/", 1)[-1],
                "source": f"{HYBRID_CATALOG}#{node['id']}" if node and node["name"] else profile.get_path_name(),
                "availability": availability, "binding": binding,
            })
            included.add(path)

        for (track, path), node in nodes.items():
            if track != group or path in included or not node["name"]:
                continue
            attack = require_asset(path, unreal.Rogue10mAttackSkillData)
            if not is_active(attack):
                continue
            result.append({
                "group": group, "name": node["name"],
                "combat_name": str(attack.get_editor_property("skill_name")).strip(),
                "attack": attack, "id": path.rsplit("/", 1)[-1],
                "source": f"{HYBRID_CATALOG}#{node['id']}",
                "availability": "hybrid_catalog", "binding": str(attack.get_allowed_slot_text()),
            })

    if not result or any(not row["name"] for row in result):
        raise RuntimeError("Applied attack roster has no rows or an unnamed skill")
    return result


def collect_common_abilities():
    """Read the Common skills with learner-triggered movement and no attack data."""
    catalog = require_asset(HYBRID_CATALOG, unreal.Rogue10mSkillTreeDataAsset)
    node_ids = {"C.DoubleJump", "C.Roll"}
    return [{"group": "Common", "id": str(node.get_editor_property("node_id")),
             "name": str(node.get_editor_property("display_name")), "source": HYBRID_CATALOG}
            for node in catalog.get_editor_property("nodes")
            if str(node.get_editor_property("node_id")) in node_ids]

"""Author or validate the editor-only Rogue10m animation review level."""

import json
from pathlib import Path

import unreal


LEVEL = "/Game/Rogue10m/Maps/Preview/AnimationReview"
ANIM = "/Game/Rogue10m/Animation"
ARIN = "/Game/Rogue10m/Characters/Arin/RefinedV3"
BOSS = "/Game/Rogue10m/Characters/Boss/AzathorHuman20261110"
MONSTERS = "/Game/Rogue10m/World/OpenWorld/Monsters"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
GARRET = "/Game/Polyart/ModularStylizedChars/Meshes/SkeletalMeshes/Characters/SK_Garret_FullBody"
LOCATIONS = (
    ("01 - Movement and Reactions", (f"{ANIM}/Common", f"{ANIM}/Locomotion",
                                    f"{ANIM}/Combat/FighterStance"), MANNY),
    ("02 - Knuckle", (f"{ANIM}/Combat/Knuckle", f"{ANIM}/Combat/FighterSkills",
                       f"{ANIM}/Combat/FistAuthored"), MANNY),
    ("03 - Greatsword", (f"{ANIM}/Combat/GreatSword20261110",
                          f"{ANIM}/Combat/FighterSkills/GreatSword"), MANNY),
    ("04 - Other Weapon Clips", (f"{ANIM}/Combat/HeadSafe",), MANNY),
    ("05 - Arin", (ARIN,), f"{ARIN}/SK_Arin"),
    ("06 - Azathor", (BOSS,), GARRET),
)
MONSTER_NAMES = ("CrimsonSlime", "VerdantSlime", "Sporeling", "IronShell", "ThornWarden")
MONSTER_MOTIONS = ("idle_animation", "movement_animation", "attack_animation",
                   "hit_animation", "death_animation")
REPORT = Path(unreal.Paths.project_saved_dir()).resolve() / "AnimationReview" / "review.json"
CLIP_TYPES = (unreal.AnimSequence, unreal.AnimMontage)
COLUMNS = 6
SPACING = 365.0


def load_asset(path):
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is None:
        raise RuntimeError(f"Missing asset: {path}")
    return asset


def skeleton(asset):
    return asset.get_editor_property("skeleton")


class ClipCatalog:
    def __init__(self):
        self.registry = unreal.AssetRegistryHelpers.get_asset_registry()
        mesh_class = unreal.TopLevelAssetPath(package_name="/Script/Engine", asset_name="SkeletalMesh")
        self.meshes = sorted(self.registry.get_assets_by_class(mesh_class), key=lambda row: str(row.package_name))
        self.by_skeleton = {}
        self.omissions = []

    def mesh_for(self, clip, preferred):
        rig = skeleton(clip)
        if rig == skeleton(preferred):
            return preferred
        key = rig.get_path_name()
        if key not in self.by_skeleton:
            for row in self.meshes:
                tag = row.get_tag_value("Skeleton")
                if not tag or key not in str(tag):
                    continue
                candidate = row.get_asset()
                if isinstance(candidate, unreal.SkeletalMesh) and skeleton(candidate) == rig:
                    self.by_skeleton[key] = candidate
                    break
        return self.by_skeleton.get(key)

    def groups(self):
        groups = []
        for title, roots, preferred_path in LOCATIONS:
            preferred = load_asset(preferred_path)
            clips = []
            for root in roots:
                recursive = root in (f"{ANIM}/Common", f"{ANIM}/Locomotion", ARIN)
                rows = self.registry.get_assets_by_path(root, recursive=recursive)
                for row in sorted(rows, key=lambda entry: str(entry.package_name)):
                    path = str(row.package_name)
                    name = str(row.asset_name)
                    cls = str(row.asset_class_path.asset_name)
                    if cls not in ("AnimSequence", "AnimMontage"):
                        continue
                    if cls == "AnimSequence" and name.endswith(("_Raw", "_Additive")):
                        continue
                    clip = row.get_asset()
                    if not isinstance(clip, CLIP_TYPES) or not skeleton(clip):
                        raise RuntimeError(f"Invalid animation asset: {path}")
                    mesh = self.mesh_for(clip, preferred)
                    if not mesh:
                        self.omissions.append({"clip": clip.get_path_name(), "reason": "No mesh on the exact skeleton"})
                        continue
                    clips.append((name, clip, mesh, None))
            if not clips:
                raise RuntimeError(f"No animation examples found for {title}")
            groups.append((title, clips))

        for name in MONSTER_NAMES:
            data = load_asset(f"{MONSTERS}/DA_OW_{name}")
            mesh = data.get_editor_property("skeletal_mesh")
            profile = data.get_editor_property("attack_pattern_profile")
            if not profile or not mesh:
                raise RuntimeError(f"Missing field monster presentation: {name}")
            clips = []
            for motion in MONSTER_MOTIONS:
                clip = profile.get_editor_property(motion)
                if not clip:
                    continue
                if skeleton(clip) != skeleton(mesh):
                    raise RuntimeError(f"Monster skeleton mismatch: {name} {motion}")
                clips.append((motion.removesuffix("_animation").title(), clip, mesh, data))
            if not clips:
                raise RuntimeError(f"No field monster clips found: {name}")
            groups.append((f"07 - Field Monsters/{name}", clips))
        return groups


class ReviewLevel:
    def __init__(self):
        self.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)

    def spawn(self, cls, name, folder, location, rotation=None):
        actor = self.actors.spawn_actor_from_class(cls, location, rotation or unreal.Rotator())
        if not actor:
            raise RuntimeError(f"Could not place {name}")
        actor.set_actor_label(name)
        actor.set_folder_path(folder)
        return actor

    def label(self, value, folder, x, y, z, size):
        actor = self.spawn(unreal.TextRenderActor, value, folder, unreal.Vector(x, y, z),
                           unreal.Rotator(yaw=180.0))
        text = actor.get_component_by_class(unreal.TextRenderComponent)
        text.set_text(value)
        text.set_world_size(size)
        return actor

    def add_stage(self, title, clips, start, weapons):
        folder = f"Animation Review/{title}"
        self.label(title.split("/")[-1], folder, start - 160.0, -1060.0, 335.0, 43.0)
        for index, (name, clip, mesh, data) in enumerate(clips):
            x = start + index // COLUMNS * 575.0
            y = (index % COLUMNS - (COLUMNS - 1) / 2.0) * SPACING
            location = unreal.Vector(x, y, 12.0)
            rotation = unreal.Rotator(yaw=90.0)
            if data:
                offset = data.get_editor_property("mesh_relative_location")
                location.z = max(12.0, 40.0 + offset.z)
                rotation = data.get_editor_property("mesh_relative_rotation")
                rotation.yaw += 180.0

            actor = self.spawn(unreal.SkeletalMeshActor, f"Clip - {name}", folder, location, rotation)
            component = actor.skeletal_mesh_component
            component.set_skeletal_mesh_asset(mesh)
            component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            if data:
                actor.set_actor_scale3d(data.get_editor_property("mesh_relative_scale"))
            component.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
            component.override_animation_data(clip, True, True)
            component.set_update_animation_in_editor(True)

            if title.startswith("03 ") and component.get_bone_index("hand_r") >= 0:
                self.add_weapon(folder, actor, component, weapons["sword"], "hand_r",
                                unreal.Vector(-5.897337437, -0.121853419, 2.099235296),
                                unreal.Quat(0.308477411, -0.189303508, 0.598270401, 0.714897473).rotator())
            if title.startswith("02 "):
                for bone, roll in (("hand_r", 0.0), ("hand_l", 180.0)):
                    if component.get_bone_index(bone) >= 0:
                        self.add_weapon(folder, actor, component, weapons["knuckle"], bone,
                                        unreal.Vector(), unreal.Rotator(roll=roll))

            label = name.removeprefix("AM_").removeprefix("A_")
            if len(label) > 31 and "_" in label:
                index = label.rfind("_", 0, 31)
                label = label[:index] + "\n" + label[index + 1:] if index > 0 else label
            self.label(label, folder, x - 135.0, y + 149.0, 62.0, 17.0)
        return start + ((len(clips) - 1) // COLUMNS + 1) * 575.0 + 250.0

    def add_weapon(self, folder, body, component, mesh, socket, offset, rotation):
        weapon = self.spawn(unreal.StaticMeshActor, f"{body.get_actor_label()} / {socket}",
                            folder, body.get_actor_location())
        mesh_component = weapon.static_mesh_component
        mesh_component.set_static_mesh(mesh)
        mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
        mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        rule = unreal.AttachmentRule.SNAP_TO_TARGET
        if not weapon.attach_to_component(component, socket, rule, rule, rule, False):
            raise RuntimeError(f"Could not attach weapon: {body.get_actor_label()}")
        weapon.root_component.set_relative_location_and_rotation(offset, rotation, False, True)

    def build(self):
        if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
            raise RuntimeError(f"{LEVEL} already exists. Open and validate the existing map.")
        catalog = ClipCatalog()
        groups = catalog.groups()
        unreal.EditorAssetLibrary.make_directory(LEVEL.rsplit("/", 1)[0])
        if not self.levels.new_level(LEVEL, False):
            raise RuntimeError(f"Could not create {LEVEL}")
        world = self.editor.get_editor_world()
        world.get_world_settings().set_editor_property("default_game_mode", unreal.GameModeBase.static_class())
        stage = "Animation Review/Stage"
        self.spawn(unreal.PlayerStart, "Review entrance", stage, unreal.Vector(105.0, 0.0, 180.0))
        self.label("ROGUE10M  /  ANIMATION REVIEW", stage, 410.0, -745.0, 435.0, 55.0)
        self.label("Play to loop the clips   |   WASD + mouse to move   |   Outliner: select a clip and press F",
                   stage, 410.0, -757.0, 366.0, 22.0)

        key = self.spawn(unreal.DirectionalLight, "Key light", stage, unreal.Vector(),
                         unreal.Rotator(pitch=-42.0, yaw=-48.0))
        key_light = key.get_component_by_class(unreal.DirectionalLightComponent)
        key_light.set_intensity(4.3)
        key_light.set_forward_shading_priority(1)
        fill = self.spawn(unreal.DirectionalLight, "Fill light", stage, unreal.Vector(),
                          unreal.Rotator(pitch=-38.0, yaw=150.0))
        fill.get_component_by_class(unreal.DirectionalLightComponent).set_intensity(1.3)
        weapon_root = "/Game/Weapons/Starter20261110"
        weapons = {"sword": load_asset(f"{weapon_root}/SM_StarterGreatSword"),
                   "knuckle": load_asset(f"{weapon_root}/SM_StarterKnuckle")}
        x = 1000.0
        for title, clips in groups:
            x = self.add_stage(title, clips, x, weapons)

        floor = self.spawn(unreal.StaticMeshActor, "Review floor", stage, unreal.Vector(x / 2.0, 0.0, -44.0))
        floor.static_mesh_component.set_static_mesh(load_asset("/Engine/BasicShapes/Cube"))
        floor.set_actor_scale3d(unreal.Vector((x + 1000.0) / 100.0, 31.0, 0.8))
        eye = unreal.Vector(128.0, -1030.0, 575.0)
        view = unreal.MathLibrary.find_look_at_rotation(eye, unreal.Vector(1320.0, 0.0, 175.0))
        self.editor.set_level_viewport_camera_info(eye, view)
        if not self.levels.save_current_level():
            raise RuntimeError(f"Could not save {LEVEL}")
        self.validate(catalog.omissions)

    def validate(self, omissions=None):
        world = self.editor.get_editor_world()
        if not world or world.get_path_name().split(".")[0] != LEVEL:
            if not self.levels.load_level(LEVEL):
                raise RuntimeError(f"Could not reload {LEVEL}")
        actors = self.actors.get_all_level_actors()
        records = []
        for actor in actors:
            if not isinstance(actor, unreal.SkeletalMeshActor):
                continue
            comp = actor.skeletal_mesh_component
            settings = comp.get_editor_property("animation_data")
            clip = settings.get_editor_property("anim_to_play")
            mesh = comp.get_skeletal_mesh_asset()
            if not clip or not mesh or skeleton(clip) != skeleton(mesh):
                raise RuntimeError(f"Invalid saved station: {actor.get_actor_label()}")
            if not settings.get_editor_property("saved_looping") or not settings.get_editor_property("saved_playing"):
                raise RuntimeError(f"Station is not set to loop: {actor.get_actor_label()}")
            comp.set_update_animation_in_editor(True)
            records.append({"station": actor.get_actor_label(), "clip": clip.get_path_name(),
                            "mesh": mesh.get_path_name(), "skeleton": skeleton(clip).get_path_name()})
        if not records:
            raise RuntimeError("No animation stations found")
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        REPORT.write_text(json.dumps({"map": LEVEL, "stations": records, "omissions": omissions or []},
                                     indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        unreal.log(f"[AnimationReview] Validated {len(records)} looping stations in {LEVEL}")


def main():
    levels = ReviewLevel()
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        levels.validate()
    else:
        levels.build()


if __name__ == "__main__":
    main()

"""Author the Rogue10m VFX review map in Unreal Editor, or validate its saved layout."""

import json
from pathlib import Path

import unreal


LEVEL = "/Game/Rogue10m/Maps/Preview/VFXReview"
STATION_CLASS = "/Script/Rogue10m.Rogue10mVFXReviewStation"
VFX = "/Game/Rogue10m/VFX"
ATTACKS = "/Game/DataAsset/AttackSkill/ClassCombat"
MANNY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
FLOOR_MATERIAL = "/Game/Rogue10m/World/OpenWorld/RecoveredTerrain20261119/Caves/MI_CaveStoneFloor"
REPORT = Path(unreal.Paths.project_saved_dir()) / "VFXReview" / "stations.json"
PAIRS = (
    ("Knuckle Jab", "Knuckle", "/Game/Weapons/Starter20261110/SM_StarterKnuckle"),
    ("Greatsword Slash", "GreatSword", "/Game/Weapons/Starter20261110/SM_StarterGreatSword"),
    ("Staff Strike", "Staff", "/Game/Weapons/Staff20261110/SM_BattleWizardStaff01"),
)
MOVEMENT = (
    ("Walk Dust", "WalkDust"), ("Run Dust", "RunDust"), ("Jump Burst", "JumpBurst"),
    ("Landing Burst", "LandBurst"), ("Dodge Trail", "DodgeTrail"),
)
WEAPONS = (
    ("Knuckle Cast", "Knuckle", "Cast"), ("Greatsword Cast", "GreatSword", "Cast"),
    ("Staff Cast", "Staff", "Cast"), ("Bow Cast", "Bow", "Cast"),
    ("Greatsword Charge", "GreatSword", "Charge"), ("Staff Charge", "Staff", "Charge"),
    ("Knuckle Impact", "Knuckle", "Impact"), ("Greatsword Impact", "GreatSword", "Impact"),
    ("Staff Impact", "Staff", "Impact"), ("Bow Impact", "Bow", "Impact"),
)
MONSTERS = (
    ("Verdant Slime", "VerdantSlime"), ("Sporeling", "Sporeling"), ("Iron Shell", "IronShell"),
    ("Azathor Attack", "Azathor"), ("Azathor Wave", "AzathorWave"), ("Azathor Zone", "AzathorZone"),
)
WHITE = unreal.Color(r=239, g=243, b=247, a=255)
GOLD = unreal.Color(r=248, g=201, b=120, a=255)
BLUE = unreal.Color(r=142, g=211, b=246, a=255)
DISPLAY_SCALES = {"Motion and Impact": 0.55, "Movement": 0.45,
                  "Weapon Effects": 0.5, "Monster and Boss": 0.6}


def asset(path, kind=None):
    obj = unreal.EditorAssetLibrary.load_asset(path)
    if not obj or (kind is not None and not isinstance(obj, kind)):
        raise RuntimeError(f"Missing or incompatible asset: {path}")
    return obj


def matching_mesh(animation, preferred):
    rig = animation.get_editor_property("skeleton")
    if rig == preferred.get_editor_property("skeleton"):
        return preferred
    registry = unreal.AssetRegistryHelpers.get_asset_registry()
    cls = unreal.TopLevelAssetPath(package_name="/Script/Engine", asset_name="SkeletalMesh")
    rows = sorted(registry.get_assets_by_class(cls), key=lambda row: str(row.package_name))
    for row in rows:
        if rig.get_path_name() in str(row.get_tag_value("Skeleton")):
            mesh = row.get_asset()
            if mesh.get_editor_property("skeleton") == rig:
                return mesh
    raise RuntimeError(f"No mesh matches {animation.get_path_name()}")


def paired_examples():
    preferred = asset(MANNY, unreal.SkeletalMesh)
    results = []
    for title, family, weapon in PAIRS:
        path = f"{ATTACKS}/{family}/DA_Attack_{family}_Primary01"
        data = asset(path)
        clip = data.get_editor_property("attack_montage")
        effect = data.get_editor_property("impact_effect")
        if not clip or not isinstance(effect, unreal.NiagaraSystem):
            raise RuntimeError(f"{path} needs a montage and a Niagara impact")
        speed = float(data.get_editor_property("animation_play_rate"))
        montage_rate = float(clip.get_editor_property("rate_scale"))
        if speed <= 0 or montage_rate <= 0:
            raise RuntimeError(f"{path} has a nonpositive animation rate")
        contacts = data.get_editor_property("authored_contact_times")
        if contacts:
            delay = float(contacts[0]) / (speed * montage_rate)
        else:
            delay = float(data.get_editor_property("hit_start_delay_seconds")) / speed
        props = {
            "effect_system": effect,
            "preview_mesh": matching_mesh(clip, preferred),
            "preview_animation": clip,
            "animation_play_rate": speed,
            "cycle_interval": max(2.8, clip.get_play_length() / (speed * montage_rate) + 0.65, delay + 1.0),
            "effect_delay": delay,
            "effect_offset": unreal.Vector(-132.0, 0.0, 87.0),
            "effect_rotation": unreal.Rotator(yaw=180.0),
        }
        results.append((title, family, asset(weapon, unreal.StaticMesh), props))
    return results


def standalone_examples():
    return (
        ("Movement", [(title, f"{VFX}/Character/Movement/NS_Motion_{name}", 6.0) for title, name in MOVEMENT]),
        ("Weapon Effects", [(title, f"{VFX}/Character/Combat/{family}/NS_{family}_{phase}", 42.0)
                            for title, family, phase in WEAPONS]),
        ("Monster and Boss", [(title, f"{VFX}/Monsters/NS_Monster_{name}", 12.0)
                               for title, name in MONSTERS]),
    )


class ReviewLevel:
    outliner_root = "VFX Review"

    def __init__(self):
        self.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
        self.levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
        self.editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
        self.station_class = unreal.load_class(None, STATION_CLASS)
        if not self.station_class:
            raise RuntimeError(f"Build the editor before authoring: {STATION_CLASS}")

    def spawn(self, cls, label, folder, x, y, z, rotation=None):
        actor = self.actors.spawn_actor_from_class(cls, unreal.Vector(x, y, z), rotation or unreal.Rotator())
        if not actor:
            raise RuntimeError(f"Could not place {label}")
        actor.set_actor_label(label)
        actor.set_folder_path(f"{self.outliner_root}/{folder}")
        return actor

    def text(self, label, folder, x, y, z, size, color):
        actor = self.spawn(unreal.TextRenderActor, label, folder, x, y, z, unreal.Rotator(yaw=180.0))
        comp = actor.get_component_by_class(unreal.TextRenderComponent)
        comp.set_text(label)
        comp.set_world_size(size)
        comp.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
        comp.set_text_render_color(color)

    def platform(self, label, folder, x, y, z, scale, material=None):
        actor = self.spawn(unreal.StaticMeshActor, label, folder, x, y, z)
        comp = actor.static_mesh_component
        comp.set_static_mesh(self.cube)
        actor.set_actor_scale3d(unreal.Vector(*scale))
        if material:
            comp.set_material(0, material)

    def add_station(self, name, folder, x, y, props):
        actor = self.spawn(self.station_class, name, folder, x, y, 13.0)
        scale = DISPLAY_SCALES[folder]
        actor.set_editor_property("effect_scale", unreal.Vector(scale, scale, scale))
        for key, value in props.items():
            actor.set_editor_property(key, value)
        self.platform(f"{name} Platform", folder, x, y, 1.0, (3.75, 3.6, 0.22), self.platform_material)
        self.text(name, folder, x - 184.0, y, 76.0, 23.0, WHITE)
        return actor

    def add_weapon(self, station, folder, family, mesh):
        comp = station.get_editor_property("preview_mesh_component")
        # The native component is configured at BeginPlay. Set its asset here so
        # the saved attachment has a valid socket in the editor as well.
        comp.set_skeletal_mesh_asset(station.get_editor_property("preview_mesh"))
        comp.set_relative_rotation(unreal.Rotator(yaw=90.0), False, True)
        hands = ("hand_r", "hand_l") if family == "Knuckle" else ("hand_r",)
        for hand in hands:
            if comp.get_bone_index(hand) < 0:
                raise RuntimeError(f"Missing {hand} on {station.get_actor_label()}")
            location = station.get_actor_location()
            actor = self.spawn(unreal.StaticMeshActor, f"{family} [{hand}]", folder,
                               location.x, location.y, location.z)
            weapon = actor.static_mesh_component
            weapon.set_mobility(unreal.ComponentMobility.MOVABLE)
            weapon.set_static_mesh(mesh)
            weapon.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
            snap = unreal.AttachmentRule.SNAP_TO_TARGET
            if not actor.attach_to_component(comp, hand, snap, snap, snap, False):
                raise RuntimeError(f"Could not attach {family} to {hand}")
            if family == "GreatSword":
                offset = unreal.Vector(-5.897337437, -0.121853419, 2.099235296)
                rotation = unreal.Quat(0.308477411, -0.189303508, 0.598270401, 0.714897473).rotator()
            else:
                offset = unreal.Vector()
                rotation = unreal.Rotator(roll=180.0 if hand == "hand_l" else 0.0)
            actor.root_component.set_relative_location_and_rotation(offset, rotation, False, True)

    def build(self):
        self.cube = asset("/Engine/BasicShapes/Cube", unreal.StaticMesh)
        self.platform_material = asset(FLOOR_MATERIAL, unreal.MaterialInterface)
        pairs = paired_examples()
        groups = [(title, [(label, asset(path, unreal.NiagaraSystem), height) for label, path, height in rows])
                  for title, rows in standalone_examples()]
        if not self.levels.new_level(LEVEL, False):
            raise RuntimeError(f"Could not create {LEVEL}")
        world = self.editor.get_editor_world()
        world.get_world_settings().set_editor_property("default_game_mode", unreal.GameModeBase.static_class())
        stage = "Stage"
        self.platform("Review Floor", stage, 2500.0, 0.0, -48.0, (72.0, 32.0, 0.96))
        self.spawn(unreal.PlayerStart, "VFX Review Entrance", stage, -660.0, 0.0, 185.0)
        eye = unreal.Vector(-780.0, 0.0, 345.0)
        eye_rotation = unreal.MathLibrary.find_look_at_rotation(eye, unreal.Vector(550.0, 0.0, 140.0))
        camera = self.spawn(unreal.CameraActor, "VFX Review Overview", stage, eye.x, eye.y, eye.z, eye_rotation)
        camera.get_component_by_class(unreal.CameraComponent).set_field_of_view(62.0)
        for label, power, yaw in (("Review Key Light", 4.0, -42.0), ("Review Fill Light", 1.4, 156.0)):
            light = self.spawn(unreal.DirectionalLight, label, stage, 0.0, 0.0, 0.0,
                               unreal.Rotator(pitch=-44.0, yaw=yaw))
            component = light.get_component_by_class(unreal.DirectionalLightComponent)
            component.set_intensity(power)
            if label == "Review Key Light":
                component.set_forward_shading_priority(1)
        self.text("ROGUE10M  /  VFX REVIEW", stage, 670.0, 0.0, 425.0, 54.0, GOLD)
        self.text("Play to repeat   |   WASD + mouse to move   |   Select a station and press F to focus",
                  stage, 670.0, 0.0, 365.0, 21.0, WHITE)

        folder = "Motion and Impact"
        self.text(folder.upper(), folder, 600.0, 0.0, 297.0, 31.0, BLUE)
        for index, (title, family, weapon, props) in enumerate(pairs):
            station = self.add_station(title, folder, 550.0, (index - 1) * 440.0,
                                       {**props, "initial_delay": index * 0.12})
            self.add_weapon(station, folder, family, weapon)

        start = 1700.0
        for title, examples in groups:
            self.text(title.upper(), title, start - 275.0, -1450.0, 255.0, 39.0, BLUE)
            rows = (len(examples) + 4) // 5
            for index, (name, effect, height) in enumerate(examples):
                row, column = divmod(index, 5)
                columns = min(5, len(examples) - row * 5)
                x = start + row * 580.0
                y = (column - (columns - 1) / 2) * 525.0
                self.add_station(name, title, x, y, {
                    "effect_system": effect,
                    "effect_offset": unreal.Vector(0.0, 0.0, height),
                    "cycle_interval": 2.8,
                    "initial_delay": (column + row) * 0.12,
                })
            start += (rows - 1) * 580.0 + 920.0

        self.editor.set_level_viewport_camera_info(eye, eye_rotation)
        if not self.levels.save_current_level():
            raise RuntimeError(f"Could not save {LEVEL}")

    def validate(self):
        world = self.editor.get_editor_world()
        if world.get_path_name().split(".")[0] != LEVEL and not self.levels.load_level(LEVEL):
            raise RuntimeError(f"Could not open {LEVEL}")
        records = []
        for actor in self.actors.get_all_level_actors():
            if actor.get_class() != self.station_class:
                continue
            effect = actor.get_editor_property("effect_system")
            clip = actor.get_editor_property("preview_animation")
            mesh = actor.get_editor_property("preview_mesh")
            if not isinstance(effect, unreal.NiagaraSystem) or bool(clip) != bool(mesh):
                raise RuntimeError(f"Invalid effect or animation: {actor.get_actor_label()}")
            if clip and clip.get_editor_property("skeleton") != mesh.get_editor_property("skeleton"):
                raise RuntimeError(f"Skeleton mismatch: {actor.get_actor_label()}")
            position = actor.get_actor_location()
            scale = actor.get_editor_property("effect_scale")
            records.append({
                "station": actor.get_actor_label(), "folder": str(actor.get_folder_path()),
                "effect": effect.get_path_name(), "animation": clip.get_path_name() if clip else None,
                "mesh": mesh.get_path_name() if mesh else None,
                "effect_delay_seconds": actor.get_editor_property("effect_delay"),
                "cycle_seconds": actor.get_editor_property("cycle_interval"),
                "location_cm": [position.x, position.y, position.z],
                "effect_scale": [scale.x, scale.y, scale.z],
            })
        expected = len(PAIRS) + len(MOVEMENT) + len(WEAPONS) + len(MONSTERS)
        if len(records) != expected or sum(bool(row["animation"]) for row in records) != len(PAIRS):
            raise RuntimeError(f"Unexpected station inventory: {len(records)} of {expected}")
        REPORT.parent.mkdir(parents=True, exist_ok=True)
        payload = {"map": LEVEL, "stations": sorted(records, key=lambda row: (row["folder"], row["station"]))}
        REPORT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        unreal.log(f"[VFXReview] Validated {len(records)} stations in {LEVEL}")


def main():
    review = ReviewLevel()
    if not unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        review.build()
    review.validate()


if __name__ == "__main__":
    main()

"""Author in-place Knuckle montages from the project's established boxing clips."""

import math
from typing import NamedTuple

import unreal


BOXING = "/Game/Rogue10m/Animation/Combat/Boxing"
OUTPUT = f"{BOXING}/KnuckleReview"
MESH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
SOURCE = {side: f"{BOXING}/A_Boxing{side.capitalize()}Jab_Appearance" for side in ("left", "right")}
NAMES = ("Jab", "BodyStraight", "Flurry")
RATE = 120
CONTACT_FRAME = 40
SOURCE_CONTACT = CONTACT_FRAME / RATE
MOTION_REVISION_TAG = "Rogue10m.KnuckleBoxingMotionRevision"
MOTION_REVISION = "4"
FLURRY_MOTION_REVISION = "5"
FLURRY_RETURN_FRACTION = 0.62
FLURRY_FINISH_DRIVE = 1.43


class StrikeWeight(NamedTuple):
    drop_cm: float
    drive_cm: float
    hip_turn_degrees: float
    anticipation: float
    guard_lift_cm: float
    follow_through_seconds: float


WEIGHT = {
    "Jab": StrikeWeight(8.8, 6.4, 6.0, 0.17, 4.5, 0.012),
    "BodyStraight": StrikeWeight(12.0, 11.2, 11.5, 0.25, 9.5, 0.038),
    "Flurry": StrikeWeight(7.3, 6.5, 7.7, 0.18, 6.0, 0.046),
}


def require_asset(path, kind):
    asset = unreal.load_asset(path)
    if not isinstance(asset, kind):
        raise RuntimeError(f"Missing {kind.__name__}: {path}")
    return asset


def prop(owner, name):
    return owner.get_editor_property(name)


def vector(point):
    return [float(point.x), float(point.y), float(point.z)]


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)


def dot(a, b):
    return a.x * b.x + a.y * b.y + a.z * b.z


def length(delta):
    return math.sqrt(dot(delta, delta))


def half_angle(degrees):
    angle = math.radians(degrees) * 0.5
    return math.sin(angle), math.cos(angle)


def blend_pose(a, b, alpha):
    if alpha <= 0.0:
        return a
    if alpha >= 1.0:
        return b
    output = {}
    for bone, first in a.items():
        second = b[bone]
        value = unreal.Transform()
        value.translation = first.translation + (second.translation - first.translation) * alpha
        value.rotation = unreal.MathLibrary.quat_slerp(first.rotation, second.rotation, alpha)
        value.scale3d = first.scale3d + (second.scale3d - first.scale3d) * alpha
        output[bone] = value
    return output


class BoxingPoses:
    def __init__(self):
        self.sources = {side: require_asset(path, unreal.AnimSequence) for side, path in SOURCE.items()}
        mesh = require_asset(MESH, unreal.SkeletalMesh)
        self.skeleton = prop(mesh, "skeleton")
        if any(prop(source, "skeleton") != self.skeleton for source in self.sources.values()):
            raise RuntimeError("Boxing clips must use the review Manny skeleton")
        self.options = unreal.AnimPoseEvaluationOptions()
        self.options.set_editor_property("optional_skeletal_mesh", mesh)
        self.options.set_editor_property("extract_root_motion", False)
        self.options.set_editor_property("incorporate_root_motion_into_pose", True)
        guard_pose = self.evaluate(self.sources["left"], 0.0)
        self.bones = tuple(str(bone) for bone in unreal.AnimPoseExtensions.get_bone_names(guard_pose))
        self.guard = self.local(guard_pose)
        self.parents = {}
        for bone in ("pelvis", "spine_02", "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r", "hand_l", "hand_r"):
            chain = [str(parent) for parent in unreal.AnimationLibrary.find_bone_path_to_root(self.sources["left"], bone)]
            if not chain or chain[0] != bone or chain[-1] != "root":
                raise RuntimeError(f"Unexpected boxing chain: {bone}")
            self.parents.update(zip(chain, chain[1:]))
        if self.parents["pelvis"] != "root":
            raise RuntimeError("Unexpected Manny pelvis hierarchy")
        for side in ("l", "r"):
            if (self.parents[f"thigh_{side}"], self.parents[f"calf_{side}"], self.parents[f"foot_{side}"]) != (
                    "pelvis", f"thigh_{side}", f"calf_{side}"):
                raise RuntimeError(f"Unexpected Manny leg hierarchy: {side}")

    def evaluate(self, clip, time):
        return unreal.AnimPoseExtensions.get_anim_pose_at_time(clip, min(time, clip.get_play_length()), self.options)

    def local(self, pose):
        return {bone: unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL)
                for bone in self.bones}

    def source_pose(self, side, time):
        return self.local(self.evaluate(self.sources[side], time))

    def component(self, sample, bone):
        if bone == "root":
            return sample[bone]
        parent = self.component(sample, self.parents[bone])
        return unreal.MathLibrary.compose_transforms(sample[bone], parent)

    def keep_ankle(self, sample, side, hip, knee, foot):
        math_library = unreal.MathLibrary
        thigh_bone, calf_bone, foot_bone = (f"{bone}_{side}" for bone in ("thigh", "calf", "foot"))
        pelvis = self.component(sample, "pelvis")
        thigh = math_library.compose_transforms(sample[thigh_bone], pelvis)
        calf = math_library.compose_transforms(sample[calf_bone], thigh)

        # Preserve both segment lengths, and keep the source knee's side of the bend.
        upper = length(knee.translation - hip.translation)
        lower = length(foot.translation - knee.translation)
        reach = foot.translation - thigh.translation
        distance = length(reach)
        if distance <= abs(upper - lower) or distance > upper + lower + 0.01:
            raise RuntimeError(f"Weight transfer exceeds the {side} leg's reach: {distance:.3f} cm")
        axis = reach / distance
        knee_direction = knee.translation - thigh.translation
        bend = knee_direction - axis * dot(knee_direction, axis)
        along = (upper * upper + distance * distance - lower * lower) / (2.0 * distance)
        height = math.sqrt(max(0.0, upper * upper - along * along))
        knee_target = axis * along + bend * (height / max(1e-8, length(bend)))

        thigh.rotation = math_library.quat_find_between_vectors(
            calf.translation - thigh.translation, knee_target) * thigh.rotation
        sample[thigh_bone] = math_library.make_relative_transform(thigh, pelvis)
        calf = math_library.compose_transforms(sample[calf_bone], thigh)
        initial_foot = math_library.compose_transforms(sample[foot_bone], calf)
        calf.rotation = math_library.quat_find_between_vectors(
            initial_foot.translation - calf.translation, foot.translation - calf.translation) * calf.rotation
        sample[calf_bone] = math_library.make_relative_transform(calf, thigh)
        aligned_foot = math_library.make_relative_transform(foot, calf)
        aligned_foot.translation = sample[foot_bone].translation
        sample[foot_bone] = aligned_foot
        actual = math_library.compose_transforms(aligned_foot, calf)
        if length(actual.translation - foot.translation) > 0.08:
            raise RuntimeError(f"Boxing weight transfer displaced the {side} ankle")

    def add_weight(self, sample, load, drive, turn, tuning):
        math_library = unreal.MathLibrary
        ankles = {side: [self.component(sample, f"{bone}_{side}") for bone in ("thigh", "calf", "foot")]
                  for side in ("l", "r")}
        pelvis = self.component(sample, "pelvis")
        pelvis.translation += unreal.Vector(2.2 * turn, tuning.drive_cm * drive - 3.5 * load,
                                             -tuning.drop_cm * load - 3.2 * drive)
        yaw, yaw_w = half_angle(tuning.hip_turn_degrees * turn)
        pelvis.rotation = unreal.Quat(0.0, 0.0, yaw, yaw_w) * pelvis.rotation
        sample["pelvis"] = math_library.make_relative_transform(pelvis, sample["root"])

        # The sternum pitches into the strike as the hips turn and the feet stay supported.
        spine = self.component(sample, "spine_02")
        pitch, pitch_w = half_angle(-5.0 * drive - 3.0 * load)
        shoulder_yaw, shoulder_yaw_w = half_angle(tuning.hip_turn_degrees * turn * 0.34)
        spine.rotation = (unreal.Quat(0.0, 0.0, shoulder_yaw, shoulder_yaw_w)
                          * unreal.Quat(pitch, 0.0, 0.0, pitch_w) * spine.rotation)
        sample["spine_02"] = math_library.make_relative_transform(spine, self.component(sample, self.parents["spine_02"]))
        for side, leg in ankles.items():
            self.keep_ankle(sample, side, *leg)

    def lift_guard(self, sample, height_cm, final_open):
        if height_cm <= 1e-6 and final_open <= 1e-6:
            return
        math_library = unreal.MathLibrary
        for side in ("l", "r"):
            bone = f"upperarm_{side}"
            upper_arm = self.component(sample, bone)
            wrist = self.component(sample, f"hand_{side}")
            reach = wrist.translation - upper_arm.translation
            # Manny's boxing clips face +Y. Open from the shoulders, then draw the right fist back.
            shoulder_offset = (21.0, 4.0, 8.0) if side == "l" else (-21.0, -8.0, 14.0)
            lifted = (reach + unreal.Vector(0.0, -0.38 * height_cm, height_cm)
                      + unreal.Vector(*shoulder_offset) * final_open)
            # Rotate the arm from the shoulder so wrist and elbow chains retain their lengths.
            upper_arm.rotation = math_library.quat_find_between_vectors(reach, lifted) * upper_arm.rotation
            sample[bone] = math_library.make_relative_transform(upper_arm, self.component(sample, self.parents[bone]))

    def sample(self, time, contacts, hands, duration, tuning):
        def turn_for(hand):
            return 1.0 if hand == "left" else -1.0

        is_flurry = len(contacts) > 1
        final_open = 0.0
        if time <= contacts[0]:
            # Hold the gather briefly, then accelerate to the original contact clock.
            progress = time / contacts[0]
            load = math.sin(math.pi * progress) ** 2
            source_time = SOURCE_CONTACT * (progress - tuning.anticipation * load)
            sample = self.source_pose(hands[0], source_time)
            drive = smoothstep((progress - 0.45) / 0.55)
            turn = turn_for(hands[0]) * (drive - 0.55 * load)
        elif time >= contacts[-1]:
            recovery_span = duration - contacts[-1]
            if is_flurry:
                # Settle before montage blend-out so tiny late hand movements cannot emit a new trail.
                recovery_span *= FLURRY_RETURN_FRACTION
            elapsed = min(recovery_span, time - contacts[-1])
            recovery = elapsed / recovery_span
            follow = tuning.follow_through_seconds
            # Dampen the first frames out of extension without moving the contact or end pose.
            delayed_elapsed = elapsed + follow * math.expm1(-elapsed / follow)
            delayed_span = recovery_span + follow * math.expm1(-recovery_span / follow)
            follow_progress = delayed_elapsed / delayed_span
            source_time = SOURCE_CONTACT + (self.sources[hands[-1]].get_play_length() - SOURCE_CONTACT) * follow_progress
            sample = self.source_pose(hands[-1], source_time)
            sample = blend_pose(sample, self.guard, smoothstep((recovery - 0.65) / 0.35))
            load = 0.55 * math.sin(math.pi * recovery) ** 2
            drive = (FLURRY_FINISH_DRIVE if is_flurry else 1.0) * (1.0 - smoothstep(follow_progress / 0.5))
            turn = turn_for(hands[-1]) * drive
        else:
            index = next(i for i in range(len(contacts) - 1) if time < contacts[i + 1])
            progress = (time - contacts[index]) / (contacts[index + 1] - contacts[index])
            # Recover the striking hand while the other hand comes through. Both source clips
            # share the same lower-body stance and the blend lands on each full contact pose.
            outgoing = self.source_pose(hands[index], SOURCE_CONTACT + 0.24 * progress)
            gather = math.sin(math.pi * progress) ** 2
            incoming = self.source_pose(hands[index + 1], SOURCE_CONTACT - 0.22 * (1.0 - progress + 0.12 * gather))
            sample = blend_pose(outgoing, incoming, smoothstep(progress))
            is_final_transfer = index + 2 == len(contacts)
            if is_final_transfer:
                final_open = gather * gather
            release = smoothstep((progress - 0.42) / 0.58) * (FLURRY_FINISH_DRIVE if is_final_transfer else 1.0)
            recoil = 1.0 - smoothstep(progress / 0.52)
            drive = release + recoil
            load = (0.72 if is_final_transfer else 0.49) * gather
            turn = turn_for(hands[index]) * (recoil + 0.48 * final_open) + turn_for(hands[index + 1]) * release
        # Capsule travel belongs to combat. Keep the same root and source foot path.
        sample["root"] = self.guard["root"]
        if load > 1e-6 or drive > 1e-6:
            self.add_weight(sample, load, drive, turn, tuning)
        guard = min(1.0, load + 0.30 * max(0.0, 1.0 - drive))
        self.lift_guard(sample, tuning.guard_lift_cm * guard, final_open)
        return sample


def build_sequence(name, poses, contacts, hands, frames, existing=None):
    output = f"{OUTPUT}/A_KnuckleBoxing_{name}"
    asset = existing or unreal.EditorAssetLibrary.duplicate_asset(SOURCE[hands[0]], output)
    if not isinstance(asset, unreal.AnimSequence):
        raise RuntimeError(f"Could not duplicate source into {output}")
    keys = {bone: ([], [], []) for bone in poses.bones}
    for frame in range(frames + 1):
        sample = poses.sample(frame / RATE, contacts, hands, frames / RATE, WEIGHT[name])
        for bone, (positions, rotations, scales) in keys.items():
            transform = sample[bone]
            positions.append(transform.translation)
            rotations.append(transform.rotation)
            scales.append(transform.scale3d)

    controller = prop(asset, "controller")
    controller.open_bracket("Bake boxing takeoffs, contacts and recoveries", False)
    try:
        controller.remove_all_bone_tracks(False)
        for kind in (unreal.RawCurveTrackTypes.RCT_FLOAT, unreal.RawCurveTrackTypes.RCT_TRANSFORM):
            controller.remove_all_curves_of_type(kind, False)
        controller.set_frame_rate(unreal.FrameRate(RATE, 1), False)
        controller.set_number_of_frames(unreal.FrameNumber(frames), False)
        for bone, (positions, rotations, scales) in keys.items():
            if not controller.add_bone_curve(bone, False):
                raise RuntimeError(f"Could not add {bone} to {output}")
            if not controller.set_bone_track_keys(bone, positions, rotations, scales, False):
                raise RuntimeError(f"Could not write {bone} in {output}")
    finally:
        controller.close_bracket(False)

    unreal.AnimationLibrary.remove_all_animation_notify_tracks(asset)
    if unreal.AnimationLibrary.get_animation_notify_events(asset):
        raise RuntimeError(f"Source events were copied into {output}")
    asset.set_editor_property("rate_scale", 1.0)
    asset.set_editor_property("enable_root_motion", False)
    asset.set_editor_property("force_root_lock", True)
    asset.set_editor_property("root_motion_root_lock", unreal.RootMotionRootLock.ANIM_FIRST_FRAME)
    return asset


def build_montage(name, sequence, blend_in, blend_out):
    factory = unreal.AnimMontageFactory()
    factory.set_editor_property("source_animation", sequence)
    factory.set_editor_property("target_skeleton", prop(sequence, "skeleton"))
    montage = unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        f"AM_KnuckleBoxing_{name}", OUTPUT, unreal.AnimMontage, factory)
    if not isinstance(montage, unreal.AnimMontage):
        raise RuntimeError(f"Could not create Knuckle boxing montage: {name}")
    montage.set_editor_property("rate_scale", 1.0)
    for field, duration in (("blend_in", blend_in), ("blend_out", blend_out)):
        blend = prop(montage, field)
        blend.set_editor_property("blend_time", duration)
        montage.set_editor_property(field, blend)
    return montage


def contact_metrics(sequence, poses, contacts, hands):
    rows = []
    for time, hand in zip(contacts, hands):
        pose = poses.evaluate(sequence, time)
        side = hand[0]
        active = unreal.AnimPoseExtensions.get_bone_pose(pose, f"hand_{side}", unreal.AnimPoseSpaces.WORLD)
        inactive = unreal.AnimPoseExtensions.get_bone_pose(
            pose, "hand_r" if side == "l" else "hand_l", unreal.AnimPoseSpaces.WORLD)
        shoulder = unreal.AnimPoseExtensions.get_bone_pose(pose, f"upperarm_{side}", unreal.AnimPoseSpaces.WORLD)
        local = unreal.AnimPoseExtensions.get_bone_pose(pose, f"hand_{side}", unreal.AnimPoseSpaces.LOCAL)
        forward = float(active.translation.y - shoulder.translation.y)
        if not math.isfinite(forward) or forward < 20.0:
            raise RuntimeError(f"Expected a forward {hand} boxing contact at {time:.3f}s; found {forward:.2f}cm")
        rows.append({"montage_seconds": time, "hand": f"hand_{side}",
                     "component_hand_cm": vector(active.translation), "local_hand_cm": vector(local.translation),
                     "component_guard_hand_cm": vector(inactive.translation), "forward_from_shoulder_cm": forward})
    return rows


def montage_metrics(montage, sequence, poses, contacts, hands, duration):
    if abs(montage.get_play_length() - duration) > 1e-4 or abs(sequence.get_play_length() - duration) > 1e-4:
        raise RuntimeError(f"Boxing duration drift: {montage.get_path_name()}")
    if prop(montage, "skeleton") != poses.skeleton or prop(sequence, "skeleton") != poses.skeleton:
        raise RuntimeError("Boxing montage or sequence uses an incompatible skeleton")
    tracks = prop(montage, "slot_anim_tracks")
    if len(tracks) != 1 or str(prop(tracks[0], "slot_name")) != "DefaultSlot":
        raise RuntimeError("Boxing montage requires one DefaultSlot animation track")
    segments = prop(prop(tracks[0], "anim_track"), "anim_segments")
    if len(segments) != 1 or prop(segments[0], "anim_reference") != sequence:
        raise RuntimeError("Boxing montage does not reference its authored sequence")
    return contact_metrics(sequence, poses, contacts, hands)


def prepare_motions(skills, *, flurry_interval=None):
    """Build/validate three montage pairs without changing any AttackSkillData.

    Contacts are montage seconds, while hit_interval is the neutral legacy runtime interval.
    Call this with the three current Primary Data Assets in order.
    """
    skills = tuple(skills)
    if len(skills) != 3 or any(not isinstance(skill, unreal.Rogue10mAttackSkillData) for skill in skills):
        raise RuntimeError("Expected Primary01, Primary02 and Primary03 AttackSkillData")
    poses = BoxingPoses()
    jobs = []
    for index, (name, skill) in enumerate(zip(NAMES, skills)):
        if not skill.get_name().endswith(f"Primary{index + 1:02d}"):
            raise RuntimeError(f"Wrong Knuckle skill ordering: {skill.get_path_name()}")
        previous = prop(skill, "attack_montage")
        if not isinstance(previous, unreal.AnimMontage) or prop(previous, "skeleton") != poses.skeleton:
            raise RuntimeError(f"Incompatible current montage for {skill.get_path_name()}")
        speed = float(prop(skill, "animation_play_rate"))
        rate_scale = float(prop(previous, "rate_scale"))
        if speed <= 0.0 or abs(rate_scale - 1.0) > 1e-4:
            raise RuntimeError(f"Review montage speed before changing {name}")
        if prop(skill, "authored_contact_times"):
            raise RuntimeError(f"Review current authored contact schedule before changing {name}")
        first = float(prop(skill, "hit_start_delay_seconds"))
        interval = float(prop(skill, "hit_interval"))
        if index == 2 and flurry_interval is not None:
            interval = float(flurry_interval)
        hands = ("left",) if index == 0 else ("right",) if index == 1 else ("left", "right") * 3
        contacts = [first + hit * interval * speed for hit in range(len(hands))]
        frames = round(float(previous.get_play_length()) * RATE)
        if int(prop(skill, "hit_count")) != len(hands) or frames % 4 or first <= 0.0 or contacts[-1] >= frames / RATE - 0.12:
            raise RuntimeError(f"Current hit count, duration or timing could not be preserved for {name}")
        jobs.append((name, previous, contacts, hands, frames, interval))

    result = []
    dirty_assets = []
    unreal.EditorAssetLibrary.make_directory(OUTPUT)
    for name, previous, contacts, hands, frames, interval in jobs:
        target_revision = FLURRY_MOTION_REVISION if name == "Flurry" else MOTION_REVISION
        sequence_path = f"{OUTPUT}/A_KnuckleBoxing_{name}"
        montage_path = f"{OUTPUT}/AM_KnuckleBoxing_{name}"
        sequence_exists = unreal.EditorAssetLibrary.does_asset_exist(sequence_path)
        montage_exists = unreal.EditorAssetLibrary.does_asset_exist(montage_path)
        if sequence_exists != montage_exists:
            raise RuntimeError(f"Incomplete authored pair: {sequence_path} / {montage_path}")
        blend_in = min(0.075, float(prop(prop(previous, "blend_in"), "blend_time")))
        blend_out = float(prop(prop(previous, "blend_out"), "blend_time"))
        sources = list(dict.fromkeys(SOURCE[hand] for hand in hands))
        rebake = False
        if sequence_exists:
            sequence = require_asset(sequence_path, unreal.AnimSequence)
            montage = require_asset(montage_path, unreal.AnimMontage)
            revision = unreal.EditorAssetLibrary.get_metadata_tag(sequence, MOTION_REVISION_TAG)
            if revision != target_revision:
                source_tag = "; ".join(sources)
                accepted_revisions = ("2", "3", MOTION_REVISION) if name == "Flurry" else ("", "3")
                if (revision not in accepted_revisions or previous != montage
                        or any(unreal.EditorAssetLibrary.get_metadata_tag(asset, "Rogue10m.Source") != source_tag
                               for asset in (sequence, montage))):
                    raise RuntimeError(f"Cannot rebake {name} without its installed legacy boxing provenance")
                montage_metrics(montage, sequence, poses, contacts, hands, frames / RATE)
                sequence = build_sequence(name, poses, contacts, hands, frames, existing=sequence)
                rebake = True
        else:
            sequence = build_sequence(name, poses, contacts, hands, frames)
            montage = build_montage(name, sequence, blend_in, blend_out)
        metrics = montage_metrics(montage, sequence, poses, contacts, hands, frames / RATE)
        if not sequence_exists or rebake:
            # The installed montages retain their sequences and blend settings during a rebake.
            for asset in ((sequence,) if rebake else (sequence, montage)):
                unreal.EditorAssetLibrary.set_metadata_tag(asset, "Rogue10m.Source", "; ".join(sources))
                unreal.EditorAssetLibrary.set_metadata_tag(asset, "Rogue10m.Usage", "Knuckle boxing; fixed capsule and aligned contacts")
                if asset == sequence:
                    unreal.EditorAssetLibrary.set_metadata_tag(asset, MOTION_REVISION_TAG, target_revision)
                dirty_assets.append(asset)
        result.append({"montage": montage, "sequence": sequence, "contact_times": contacts,
                       "hands": [f"hand_{hand[0]}" for hand in hands], "hit_interval": interval,
                       "sources": sources, "metrics": metrics, "duration": frames / RATE,
                       "source_contact_seconds": SOURCE_CONTACT, "motion_revision": target_revision})
    for asset in dirty_assets:
        if not unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False):
            raise RuntimeError(f"Could not save {asset.get_path_name()}")
    return result

"""Author in-place Knuckle montages from the project's established boxing clips."""

import math

import unreal


BOXING = "/Game/Rogue10m/Animation/Combat/Boxing"
OUTPUT = f"{BOXING}/KnuckleReview"
MESH = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
SOURCE = {side: f"{BOXING}/A_Boxing{side.capitalize()}Jab_Appearance" for side in ("left", "right")}
NAMES = ("Jab", "BodyStraight", "Flurry")
RATE = 120
CONTACT_FRAME = 40
SOURCE_CONTACT = CONTACT_FRAME / RATE
FLURRY_REVISION_TAG = "Rogue10m.KnuckleBoxingMotionRevision"
FLURRY_REVISION = "2"
FLURRY_RETURN_FRACTION = 0.62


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

    def evaluate(self, clip, time):
        return unreal.AnimPoseExtensions.get_anim_pose_at_time(clip, min(time, clip.get_play_length()), self.options)

    def local(self, pose):
        return {bone: unreal.AnimPoseExtensions.get_bone_pose(pose, bone, unreal.AnimPoseSpaces.LOCAL)
                for bone in self.bones}

    def source_pose(self, side, time):
        return self.local(self.evaluate(self.sources[side], time))

    def sample(self, time, contacts, hands, duration):
        if time <= contacts[0]:
            # Keep the source's naturally eased takeoff and cover the existing first hit clock.
            source_time = SOURCE_CONTACT * time / contacts[0]
            sample = self.source_pose(hands[0], source_time)
        elif time >= contacts[-1]:
            recovery_span = duration - contacts[-1]
            if len(contacts) > 1:
                # Settle before montage blend-out so tiny late hand movements cannot emit a new trail.
                recovery_span *= FLURRY_RETURN_FRACTION
            recovery = min(1.0, (time - contacts[-1]) / recovery_span)
            source_time = SOURCE_CONTACT + (self.sources[hands[-1]].get_play_length() - SOURCE_CONTACT) * recovery
            sample = self.source_pose(hands[-1], source_time)
            sample = blend_pose(sample, self.guard, smoothstep((recovery - 0.65) / 0.35))
        else:
            index = next(i for i in range(len(contacts) - 1) if time < contacts[i + 1])
            progress = (time - contacts[index]) / (contacts[index + 1] - contacts[index])
            # Recover the striking hand while the other hand comes through. Both source clips
            # share the same lower-body stance and the blend lands on each full contact pose.
            outgoing = self.source_pose(hands[index], SOURCE_CONTACT + 0.24 * progress)
            incoming = self.source_pose(hands[index + 1], SOURCE_CONTACT - 0.22 * (1.0 - progress))
            sample = blend_pose(outgoing, incoming, smoothstep(progress))
        # Capsule travel belongs to combat. Preserve the source stance and hips relative to a fixed root.
        sample["root"] = self.guard["root"]
        return sample


def build_sequence(name, poses, contacts, hands, frames, existing=None):
    output = f"{OUTPUT}/A_KnuckleBoxing_{name}"
    asset = existing or unreal.EditorAssetLibrary.duplicate_asset(SOURCE[hands[0]], output)
    if not isinstance(asset, unreal.AnimSequence):
        raise RuntimeError(f"Could not duplicate source into {output}")
    keys = {bone: ([], [], []) for bone in poses.bones}
    for frame in range(frames + 1):
        sample = poses.sample(frame / RATE, contacts, hands, frames / RATE)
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
    unreal.EditorAssetLibrary.make_directory(OUTPUT)
    for name, previous, contacts, hands, frames, interval in jobs:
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
            if name == "Flurry" and unreal.EditorAssetLibrary.get_metadata_tag(sequence, FLURRY_REVISION_TAG) != FLURRY_REVISION:
                source_tag = "; ".join(sources)
                if any(unreal.EditorAssetLibrary.get_metadata_tag(asset, "Rogue10m.Source") != source_tag
                       for asset in (sequence, montage)):
                    raise RuntimeError("Cannot rebake a flurry pair without the expected boxing provenance")
                sequence = build_sequence(name, poses, contacts, hands, frames, existing=sequence)
                rebake = True
        else:
            sequence = build_sequence(name, poses, contacts, hands, frames)
            montage = build_montage(name, sequence, blend_in, blend_out)
        metrics = montage_metrics(montage, sequence, poses, contacts, hands, frames / RATE)
        if not sequence_exists or rebake:
            # The recovery rebake only changes the sequence. The installed montage still references it.
            assets = (sequence,) if rebake else (sequence, montage)
            for asset in assets:
                unreal.EditorAssetLibrary.set_metadata_tag(asset, "Rogue10m.Source", "; ".join(sources))
                unreal.EditorAssetLibrary.set_metadata_tag(asset, "Rogue10m.Usage", "Knuckle boxing; fixed capsule and aligned contacts")
                if name == "Flurry" and asset == sequence:
                    unreal.EditorAssetLibrary.set_metadata_tag(asset, FLURRY_REVISION_TAG, FLURRY_REVISION)
                if not unreal.EditorAssetLibrary.save_loaded_asset(asset, only_if_is_dirty=False):
                    raise RuntimeError(f"Could not save {asset.get_path_name()}")
        result.append({"montage": montage, "sequence": sequence, "contact_times": contacts,
                       "hands": [f"hand_{hand[0]}" for hand in hands], "hit_interval": interval,
                       "sources": sources, "metrics": metrics, "duration": frames / RATE,
                       "source_contact_seconds": SOURCE_CONTACT})
    return result

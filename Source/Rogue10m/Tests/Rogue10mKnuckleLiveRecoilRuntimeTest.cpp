#if WITH_EDITOR && !UE_BUILD_SHIPPING
#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/BoxComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/HitResult.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PhysicsEngine/PhysicsAsset.h"
#include "Rogue10m.h"
#include "Rogue10mAttackSkillData.h"
#include "Rogue10mAttributeSet.h"
#include "Rogue10mBasicMonster.h"
#include "Rogue10mCharacter.h"
#include "Rogue10mCharacterProfileSubsystem.h"
#include "Rogue10mCombatComponent.h"
#include "Rogue10mCombatTestComponent.h"
#include "Rogue10mGameState.h"
#include "Rogue10mInventoryComponent.h"
#include "Rogue10mItemDataAsset.h"
#include "Rogue10mMonsterAttackPatternComponent.h"
#include "Rogue10mMonsterDataAsset.h"
#include "Rogue10mMonsterRecoilComponent.h"
#include "Rogue10mPlayerController.h"
#include "Rogue10mPlayerState.h"
#include "Rogue10mProgressionSubsystem.h"
#include "Rogue10mSkillTreeProgressionComponent.h"
#include "UnrealClient.h"

namespace Rogue10mKnuckleLiveRecoilQA
{
static const FName ComboSkills[] = {
	TEXT("DA_Attack_Knuckle_Primary01"), TEXT("DA_Attack_Knuckle_Primary02"), TEXT("DA_Attack_Knuckle_Primary03")
};
static constexpr int32 ExpectedComboHits[] = {1, 1, 6};
static const FName FinisherFallClip(TEXT("A_HumanBoss_KnuckleFinisherFall"));
static constexpr int32 JabDeathCase = 2;
static constexpr int32 BlockedFallCase = 3;
static constexpr int32 FallCaseCount = 4;

class FRun : public TSharedFromThis<FRun>
{
public:
	void Start(UWorld& InWorld)
	{
		FString Label, Slot, Prefix, SkillSlot;
		const TCHAR* Cmd = FCommandLine::Get();
		FParse::Value(Cmd, TEXT("RogueKnuckleRecoilLabel="), Label);
		FParse::Value(Cmd, TEXT("RogueProfileSaveSlot="), Slot);
		FParse::Value(Cmd, TEXT("RogueProgressionSavePrefix="), Prefix);
		FParse::Value(Cmd, TEXT("RogueSkillKeySaveSlot="), SkillSlot);
		FParse::Value(Cmd, TEXT("RogueKnuckleRecoilOutput="), Output);
		if (Label.IsEmpty() || Label.Len() > 24 || !FPaths::ValidatePath(Label)
			|| Label.Contains(TEXT("/")) || Label.Contains(TEXT("\\")) || Label.Contains(TEXT("."))
			|| Slot != TEXT("Rogue10m_Town_QA_LiveRecoil_") + Label
			|| Prefix != TEXT("Rogue10m_Progression_QA_LiveRecoil_") + Label
			|| SkillSlot != TEXT("Rogue10m_Fighter_QA_LiveRecoil_") + Label || InWorld.GetNetMode() != NM_Standalone)
		{
			UE_LOG(LogRogue10m, Error, TEXT("Live recoil QA requires dedicated save slots and a fresh output label"));
			FPlatformMisc::RequestExitWithStatus(false, 2);
			return;
		}
		FPaths::NormalizeDirectoryName(Output);
		if (Output.IsEmpty() || FPaths::IsRelative(Output) || !FPaths::ValidatePath(Output)
			|| FPaths::GetCleanFilename(Output) != Label || !IFileManager::Get().DirectoryExists(*Output)
			|| IFileManager::Get().FileExists(*(Output / TEXT("results.txt")))
			|| IFileManager::Get().FileExists(*(Output / TEXT("frames.csv"))))
		{
			UE_LOG(LogRogue10m, Error, TEXT("Live recoil QA requires a fresh absolute output directory matching label. Output=%s"), *Output);
			FPlatformMisc::RequestExitWithStatus(false, 2);
			return;
		}
		World = &InWorld;
		bLogicOnly = FParse::Param(Cmd, TEXT("RogueKnuckleRecoilLogicOnly"));
		bFinisherFall = FParse::Param(Cmd, TEXT("RogueKnuckleFinisherFallQA"));
		if (bFinisherFall)
		{
			ComboRows = TEXT("case,combo_frame,skill,confirmed_pulse,damage,new_recoil,total_recoils,degrees\n");
		}
		UE_LOG(LogRogue10m, Display, TEXT("KNUCKLE_LIVE_RECOIL_START map=%s output=%s logic_only=%d"),
			*InWorld.GetMapName(), *Output, bLogicOnly);
		Results += FString::Printf(TEXT("output=%s\n"), *Output);
		TickHandle = FWorldDelegates::OnWorldPostActorTick.AddLambda([Self = AsShared()](UWorld* TickWorld, ELevelTick, float Delta)
		{
			if (TickWorld == Self->World.Get()) Self->Tick(Delta);
		});
	}

private:
	bool Check(bool bOk, const TCHAR* Name)
	{
		Results += FString::Printf(TEXT("%s %s\n"), bOk ? TEXT("PASS") : TEXT("FAIL"), Name);
		UE_LOG(LogRogue10m, Display, TEXT("KNUCKLE_LIVE_RECOIL_CHECK %s frame=%d stage=%d %s"),
			bOk ? TEXT("PASS") : TEXT("FAIL"), Frame, Stage, Name);
		if (!bOk) ++Failures;
		return bOk;
	}

	void SetUp()
	{
		Controller = Cast<ARogue10mPlayerController>(World->GetFirstPlayerController());
		auto* Instance = World->GetGameInstance();
		auto* Profiles = Instance ? Instance->GetSubsystem<URogue10mCharacterProfileSubsystem>() : nullptr;
		if (!Check(Controller.IsValid() && Controller->IsLocalPlayerController(), TEXT("start_hub_local_gameplay_controller_available"))
			|| !Check(Profiles != nullptr, TEXT("profile_subsystem_available"))
			|| !Check(Profiles->GetProfileCount() == 0, TEXT("fresh_profile_slot_is_empty"))) return;
		FRogue10mCharacterProfile Profile;
		if (!Check(Profiles->CreateProfile(TEXT("RecoilQA"), FRogue10mCharacterAppearance(), Profile), TEXT("isolated_profile_created"))
			|| !Check(Profiles->SelectProfile(Profile.ProfileId), TEXT("isolated_profile_selected")))
		{
			UE_LOG(LogRogue10m, Display, TEXT("KNUCKLE_LIVE_RECOIL_PROFILE_ERROR %s"), *Profiles->GetLastError().ToString());
			return;
		}
		Controller->EnterSelectedCharacter();
		Controller->CloseAllBlockingPanels();
		Player = Cast<ARogue10mCharacter>(Controller->GetPawn());
		if (!Check(Player.IsValid(), TEXT("selected_character_possessed"))
			|| !Check(Player->IsThirdPersonGameplayActive(), TEXT("production_third_person_gameplay_active"))) return;
		auto* Saves = Instance->GetSubsystem<URogue10mProgressionSubsystem>();
		if (!Check(Saves && Saves->IsAttachedTo(*Player), TEXT("isolated_progression_attached"))) return;
		Player->SetCanBeDamaged(true);
		Player->GetRogueAttributeSet()->SetMaxHealth(100000.f);
		Player->GetRogueAttributeSet()->RestoreVitals();
	}

	void EquipKnuckle()
	{
		auto* Inventory = Player->GetInventoryComponent();
		const auto* Starter = LoadObject<URogue10mItemDataAsset>(nullptr, TEXT("/Game/DataAsset/Item/Starter/DA_Item_StarterKnuckle"));
		int32 Grid = INDEX_NONE;
		FGuid ItemId;
		if (!Check(Inventory && Starter, TEXT("production_knuckle_item_and_inventory_available"))
			|| !Check(Inventory->TryAddGridItem(Starter, 1, Grid, ItemId), TEXT("starter_knuckle_added_to_live_inventory"))
			|| !Check(Inventory->TryEquipGridItem(Grid, ItemId), TEXT("starter_knuckle_equipped_from_live_inventory"))
			|| !Check(Player->GetEquippedWeaponType() == ERogue10mWeaponType::Knuckle, TEXT("production_knuckle_weapon_active"))) return;
		World->GetGameInstance()->GetSubsystem<URogue10mProgressionSubsystem>()->DetachCharacter(*Player, false);
	}

	bool PlaceFixture()
	{
		// A transient level surface avoids town geometry or slope changing either attack lock.
		const FVector Origin = Player->GetActorLocation();
		Surface = FVector(Origin.X, Origin.Y, Origin.Z + 1800.0);
		auto* Floor = World->SpawnActor<AActor>();
		auto* Tile = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
		if (!Floor || !Tile) return false;
		auto* Shape = NewObject<UBoxComponent>(Floor, NAME_None, RF_Transient);
		Floor->AddInstanceComponent(Shape);
		Floor->SetRootComponent(Shape);
		Shape->SetBoxExtent(FVector(2600, 2600, 20));
		Shape->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Shape->SetCollisionObjectType(ECC_WorldStatic);
		Shape->SetCollisionResponseToAllChannels(ECR_Block);
		Shape->SetGenerateOverlapEvents(false);
		Shape->SetCanEverAffectNavigation(false);
		Shape->RegisterComponent();
		auto* TileMesh = NewObject<UStaticMeshComponent>(Floor, NAME_None, RF_Transient);
		Floor->AddInstanceComponent(TileMesh);
		TileMesh->SetupAttachment(Shape);
		TileMesh->SetStaticMesh(Tile);
		TileMesh->SetRelativeScale3D(FVector(52, 52, .4));
		TileMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		TileMesh->RegisterComponent();
		Floor->SetActorLocation(Surface - FVector(0, 0, 20));

		Player->GetCharacterMovement()->StopMovementImmediately();
		PlayerAnchor = Surface + FVector(0, 0, Player->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() + 2.0);
		Player->SetActorLocation(PlayerAnchor, false, nullptr, ETeleportType::TeleportPhysics);
		Controller->SetControlRotation(FRotator::ZeroRotator);
		return SpawnAzathor(FVector::ForwardVector, 180.0);
	}

	bool SpawnAzathor(const FVector& Direction, double BossYaw)
	{
		auto* Tools = Controller->GetCombatTestComponent();
		if (!Tools) return false;
		Tools->SelectCreature(5);
		if (!Tools->ExecuteAction(ERogue10mCombatTestAction::Spawn)) return false;
		Monster = Tools->GetTestTarget();
		if (!Monster.IsValid()) return false;
		auto* Source = Monster->GetMesh();
		auto* Capsule = Monster->GetCapsuleComponent();
		const auto* Data = Monster->GetMonsterData();
		const auto* Pattern = Monster->GetAttackPatternComponent();
		const bool bRealAzathor = Data && Data->GetFName() == TEXT("DA_OW_AbyssOverlordAzathor") && Pattern && Pattern->GetProfile()
			&& Pattern->GetProfile() == Data->AttackPatternProfile && Source->GetSkeletalMeshAsset() == Data->SkeletalMesh.Get();
		if (!bRealAzathor) return false;
		const double Distance = Player->GetCapsuleComponent()->GetScaledCapsuleRadius() + Capsule->GetScaledCapsuleRadius() + 14.0;
		Monster->SetActorLocation(Surface + Direction * Distance + FVector(0, 0, Capsule->GetScaledCapsuleHalfHeight() + 2.0),
			false, nullptr, ETeleportType::TeleportPhysics);
		Monster->SetActorRotation(FRotator(0, BossYaw, 0));
		Source->bEnableUpdateRateOptimizations = false;
		Source->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		if (Source->GetBoneIndex(LeftToe) == INDEX_NONE) LeftToe = FName(TEXT("foot_l"));
		if (Source->GetBoneIndex(RightToe) == INDEX_NONE) RightToe = FName(TEXT("foot_r"));
		for (FName Bone : {Chest, NeckEnd, Pelvis, LeftToe, RightToe})
		{
			if (Source->GetBoneIndex(Bone) == INDEX_NONE) return false;
		}
		if (!bLogicOnly)
		{
			if (!Camera.IsValid()) Camera = World->SpawnActor<ACameraActor>();
			if (!Camera.IsValid()) return false;
			const FVector Aim = Surface + Direction * (Distance * .63 + (bFinisherFall ? 34.0 : 0.0)) + FVector(0, 0, 140);
			const FVector Eye = Aim + Direction.Rotation().RotateVector(FVector(-285, -465, 130));
			Camera->SetActorLocationAndRotation(Eye, (Aim - Eye).Rotation());
			Camera->GetCameraComponent()->SetFieldOfView(53.f);
			Controller->SetViewTarget(Camera.Get());
		}
		Results += FString::Printf(TEXT("monster=%s\nprofile=%s\nmesh=%s\nspacing_cm=%.3f\n"), *Data->GetPathName(),
			*GetPathNameSafe(Pattern->GetProfile()), *GetPathNameSafe(Source->GetSkeletalMeshAsset()), Distance);
		return true;
	}

	bool BeginAttack(bool bHit)
	{
		Player->GetCharacterMovement()->StopMovementImmediately();
		Player->SetActorLocation(PlayerAnchor, false, nullptr, ETeleportType::TeleportPhysics);
		Player->GetRogueAttributeSet()->RestoreVitals();
		const FRotator Facing(0, bHit ? 0 : 180, 0);
		Player->SetActorRotation(Facing);
		Controller->SetControlRotation(Facing);
		auto* Pattern = Monster->GetAttackPatternComponent();
		EnemyHitsBefore = Pattern->GetSuccessfulHitCount();
		PlayerHealthBefore = Player->GetRogueAttributeSet()->GetHealth();
		MonsterHealthBefore = Monster->GetRogueAttributeSet()->GetHealth();
		AttackFrame = 0;
		EnemyDamageFrame = 0;
		AttackMontageId = INDEX_NONE;
		PreviousMontage = -1.f;
		bMontageContinuous = true;
		const bool bStarted = Pattern->TryStartCombatTestAttack(Player.Get(), ERogue10mMonsterAttackType::Basic);
		AttackCount = Pattern->GetStartedAttackCount();
		LockedOrigin = Pattern->GetLockedAttackLocation();
		LockedDirection = Pattern->GetLockedAttackForward();
		const auto* Source = Monster->GetMesh();
		const auto* Capsule = Monster->GetCapsuleComponent();
		CapsuleTransform = Capsule->GetComponentTransform();
		SourceRelativeTransform = Source->GetRelativeTransform();
		SourceCollision = Source->GetCollisionEnabled();
		SourceResponses = Source->GetCollisionResponseToChannels();
		CapsuleCollision = Capsule->GetCollisionEnabled();
		CapsuleResponses = Capsule->GetCollisionResponseToChannels();
		SourceBody = Source->GetPhysicsAsset();
		return bStarted;
	}

	void SampleAttack(bool bHit)
	{
		++AttackFrame;
		auto* Pattern = Monster->GetAttackPatternComponent();
		auto* Combat = Player->GetCombatComponent();
		const auto* Source = Monster->GetMesh();
		const auto* Capsule = Monster->GetCapsuleComponent();
		const auto* Recoil = Monster->FindComponentByClass<URogue10mMonsterRecoilComponent>();
		const float CurrentRecoil = Recoil ? Recoil->GetCurrentRecoilDegrees() : 0.0f;
		const auto* Anim = Source->GetAnimInstance();
		const auto* Montage = Anim ? Anim->GetCurrentActiveMontage() : nullptr;
		const auto* Instance = Montage ? Anim->GetActiveInstanceForMontage(Montage) : nullptr;
		const float Position = Instance ? Instance->GetPosition() : -1.f;
		if (Pattern->IsWindingAgainst(*Player) && Instance)
		{
			if (AttackMontageId == INDEX_NONE) AttackMontageId = Instance->GetInstanceID();
			bMontageContinuous &= AttackMontageId == Instance->GetInstanceID() && Position > PreviousMontage;
			PreviousMontage = Position;
		}
		if (AttackFrame == 12)
		{
			const auto* State = Player->GetPlayerState<ARogue10mPlayerState>();
			const FName Jab(TEXT("DA_Attack_Knuckle_Primary01"));
			const int32 PreviousUses = State ? State->GetSkillUseCount(Jab) : 0;
			Combat->HandleEquippedSkillPressed(ERogue10mAttackInputSlot::Primary);
			const auto* Skill = Combat->GetLastAcceptedAttackSkill();
			Check(Skill && Skill->GetFName() == Jab && State && State->GetSkillUseCount(Jab) == PreviousUses + 1,
				bHit ? TEXT("production_jab_accepted_at_live_target") : TEXT("production_jab_accepted_facing_away"));
		}
		const float PlayerHealth = Player->GetRogueAttributeSet()->GetHealth();
		const float MonsterHealth = Monster->GetRogueAttributeSet()->GetHealth();
		if (!EnemyDamageFrame && Pattern->GetSuccessfulHitCount() > EnemyHitsBefore && PlayerHealth < PlayerHealthBefore)
		{
			EnemyDamageFrame = AttackFrame;
		}
		if (bHit && MonsterHealth < MonsterHealthBefore && !HitFrame)
		{
			HitFrame = AttackFrame;
			Check(Pattern->IsWindingAgainst(*Player) && Recoil && Recoil->GetRecoilCount() == 1
				&& FMath::Abs(World->GetTimeSeconds() - Recoil->GetLastRecoilTime()) <= (1.0 / 60.0 + .001),
				TEXT("accepted_damage_starts_one_recoil_during_authored_windup"));
		}
		const auto* Visual = Recoil ? Recoil->GetPresentationMesh() : nullptr;
		double ChestDelta = 0, HeadDelta = 0, FeetDelta = 0, PelvisDelta = 0;
		if (bHit && Visual && Visual->IsVisible() && !Visual->bHiddenInGame && FMath::Abs(CurrentRecoil) > .1f)
		{
			++RecoilFrames;
			const auto Delta = [Source, Visual](FName Bone)
			{
				return FVector::Distance(Source->GetBoneTransform(Bone).GetLocation(), Visual->GetBoneTransform(Bone).GetLocation());
			};
			ChestDelta = Delta(Chest);
			HeadDelta = Delta(NeckEnd);
			FeetDelta = FMath::Max(Delta(LeftToe), Delta(RightToe));
			PelvisDelta = Delta(Pelvis);
			PeakChest = FMath::Max(PeakChest, ChestDelta);
			PeakHead = FMath::Max(PeakHead, HeadDelta);
			PeakFeet = FMath::Max(PeakFeet, FeetDelta);
			PeakPelvis = FMath::Max(PeakPelvis, PelvisDelta);
			bRecoilInvariant &= Capsule->GetComponentTransform().Equals(CapsuleTransform, .05)
				&& Source->GetRelativeTransform().Equals(SourceRelativeTransform, .001)
				&& Source->GetCollisionEnabled() == SourceCollision && Source->GetCollisionResponseToChannels() == SourceResponses
				&& Source->GetPhysicsAsset() == SourceBody.Get() && Capsule->GetCollisionEnabled() == CapsuleCollision
				&& Capsule->GetCollisionResponseToChannels() == CapsuleResponses
				&& Visual->GetCollisionEnabled() == ECollisionEnabled::NoCollision && !Visual->GetGenerateOverlapEvents()
				&& !Visual->bReceivesDecals
				&& (!Source->IsVisible() || Source->bHiddenInGame) && Pattern->GetStartedAttackCount() == AttackCount
				&& Pattern->GetLockedAttackForward().Equals(LockedDirection, .001)
				&& Pattern->GetLockedAttackLocation().Equals(LockedOrigin, .001)
				&& Pattern->IsWindingAgainst(*Player) && Instance;
			if (!bLogicOnly && CaptureFrame == 0 && HeadDelta > 2.0 && ChestDelta > 1.0)
			{
				CaptureFrame = AttackFrame;
				FScreenshotRequest::RequestScreenshot(Output / TEXT("azathor-torso-recoil.png"), false, false);
			}
		}
		Rows += FString::Printf(TEXT("%s,%d,%.4f,%d,%d,%d,%.4f,%.4f,%u,%.4f,%.4f,%.4f,%.4f,%.4f\n"),
			bHit ? TEXT("hit") : TEXT("miss"), AttackFrame, World->GetTimeSeconds(), static_cast<int32>(Pattern->GetPatternState()),
			Instance ? Instance->GetInstanceID() : INDEX_NONE, AttackCount, Position,
			MonsterHealthBefore - MonsterHealth, Recoil ? static_cast<uint32>(Recoil->GetRecoilCount()) : 0u,
			CurrentRecoil, ChestDelta, HeadDelta, PelvisDelta, FeetDelta);
		if (Pattern->IsAttackActive() || AttackFrame < 60) return;
		Check(EnemyDamageFrame > 0 && Pattern->GetSuccessfulHitCount() == EnemyHitsBefore + 1,
			bHit ? TEXT("live_enemy_attack_deals_one_hit_after_recoil") : TEXT("control_enemy_attack_deals_one_hit"));
		Check(AttackMontageId != INDEX_NONE && bMontageContinuous,
			bHit ? TEXT("same_enemy_montage_advances_through_recoil") : TEXT("control_enemy_montage_advances"));
		if (!bHit)
		{
			ControlDamageFrame = EnemyDamageFrame;
			ControlEndFrame = AttackFrame;
			Check(FMath::IsNearlyEqual(MonsterHealthBefore, MonsterHealth) && (!Recoil || Recoil->GetRecoilCount() == 0),
				TEXT("facing_away_miss_applies_no_damage_and_no_recoil"));
			Stage = 5;
			ResumeFrame = Frame + 60;
			return;
		}
		Check(HitFrame > 12 && HitFrame < EnemyDamageFrame && Recoil && Recoil->GetRecoilCount() == 1,
			TEXT("one_jab_damage_and_one_recoil_before_enemy_damage"));
		Check(RecoilFrames >= 2 && PeakChest > 1.0 && PeakHead > 2.0 && PeakPelvis <= .1 && PeakFeet <= .1,
			TEXT("same_frame_chest_and_head_move_while_pelvis_and_toes_match_source"));
		Check(bRecoilInvariant, TEXT("visible_recoil_preserves_capsule_mesh_collision_attack_lock_and_windup"));
		Check(EnemyDamageFrame == ControlDamageFrame && AttackFrame == ControlEndFrame,
			TEXT("enemy_damage_and_recovery_frames_match_control"));
		Check(FMath::IsNearlyZero(CurrentRecoil, .01f) && Source->IsVisible() && !Source->bHiddenInGame
			&& (!Visual || !Visual->IsVisible() || Visual->bHiddenInGame), TEXT("recoil_settles_to_original_render_mesh"));
		Results += FString::Printf(TEXT("player_hit_frame=%d\nenemy_damage_control=%d\nenemy_damage_after_hit=%d\nenemy_end_control=%d\nenemy_end_after_hit=%d\nrecoil_frames=%d\npeak_chest_cm=%.4f\npeak_head_cm=%.4f\npeak_pelvis_cm=%.4f\npeak_feet_cm=%.4f\ncapture_request_frame=%d\n"),
			HitFrame, ControlDamageFrame, EnemyDamageFrame, ControlEndFrame, AttackFrame, RecoilFrames,
			PeakChest, PeakHead, PeakPelvis, PeakFeet, CaptureFrame);
		Check(bLogicOnly || (CaptureFrame > 0 && IFileManager::Get().FileSize(*(Output / TEXT("azathor-torso-recoil.png"))) > 0),
			TEXT("representative_deferred_render_saved"));
		if (Failures)
		{
			Finish();
			return;
		}
		Player->GetCharacterMovement()->StopMovementImmediately();
		Player->SetActorLocation(PlayerAnchor, false, nullptr, ETeleportType::TeleportPhysics);
		Stage = 7;
		ResumeFrame = Frame + 30;
	}

	void SendComboPrimary()
	{
		auto* Combat = Player->GetCombatComponent();
		const auto* State = Player->GetPlayerState<ARogue10mPlayerState>();
		const FName Expected = ComboSkills[ComboStep];
		const int32 PreviousUses = State ? State->GetSkillUseCount(Expected) : 0;
		Combat->HandleEquippedSkillPressed(ERogue10mAttackInputSlot::Primary);
		const auto* Skill = Combat->GetLastAcceptedAttackSkill();
		const FString CheckName = TEXT("production_primary_chain_accepted_") + Expected.ToString();
		Check(Skill && Skill->GetFName() == Expected && State && State->GetSkillUseCount(Expected) == PreviousUses + 1, *CheckName);
	}

	void BeginCombo()
	{
		const auto* State = Player->GetPlayerState<ARogue10mPlayerState>();
		auto* Tree = State ? State->GetSkillTreeProgressionComponent() : nullptr;
		FRogue10mSkillTreeSnapshot Snapshot;
		auto& Mastery = Snapshot.Masteries.AddDefaulted_GetRef();
		Mastery.Track = ERogue10mSkillTreeTrack::Brawler;
		Mastery.TotalExperience = 450;
		auto* Combat = Player->GetCombatComponent();
		const auto* Jab = Combat->GetEquippedSkill(ERogue10mAttackInputSlot::Primary);
		const auto* Cross = Jab ? Jab->NextComboSkill.Get() : nullptr;
		const auto* Flurry = Cross ? Cross->NextComboSkill.Get() : nullptr;
		if (!Check(Tree && Tree->Restore(Snapshot) && Jab && Cross && Flurry && Tree->IsSkillGranted(Jab)
			&& Tree->IsSkillGranted(Cross) && Tree->IsSkillGranted(Flurry), TEXT("valid_m13_brawler_catalog_grants_all_three_primary_skills")))
		{
			Finish();
			return;
		}
		const auto* Recoil = Monster->FindComponentByClass<URogue10mMonsterRecoilComponent>();
		ComboPreviousRecoil = Recoil ? Recoil->GetRecoilCount() : 0;
		ComboPreviousHealth = Monster->GetRogueAttributeSet()->GetHealth();
		ComboStartFrame = Frame;
		Check(ComboPreviousRecoil == (bFinisherFall ? 0 : 1) && !Monster->GetAttackPatternComponent()->IsAttackActive(),
			TEXT("same_live_azathor_at_combo_baseline"));
		if (bFinisherFall)
		{
			FallPlayerExperience = State->GetCurrentExperience();
			FallPlayerGold = Player->GetInventoryComponent()->GetGold();
			const auto* Run = World->GetGameState<ARogue10mGameState>();
			FallRunPhase = Run ? static_cast<int32>(Run->GetRunPhase()) : INDEX_NONE;
			FallSourceMesh = Monster->GetMesh();
			RecordLivingFallPose();
			if (FallCase == JabDeathCase) SeedLethalHealth();
		}
		SendComboPrimary();
		Stage = 8;
	}

	void SampleCombo()
	{
		const auto* Recoil = Monster->FindComponentByClass<URogue10mMonsterRecoilComponent>();
		const int32 RecoilCount = Recoil ? Recoil->GetRecoilCount() : 0;
		const float Degrees = Recoil ? Recoil->GetCurrentRecoilDegrees() : 0.f;
		const float Health = Monster->GetRogueAttributeSet()->GetHealth();
		const float Damage = ComboPreviousHealth - Health;
		const int32 NewRecoil = RecoilCount - ComboPreviousRecoil;
		if (bFinisherFall && Monster->IsDead())
		{
			BeginCorpseObservation(Damage, NewRecoil);
			return;
		}
		if (Damage > .001f || NewRecoil != 0)
		{
			const FString PulseCheck = FString::Printf(TEXT("confirmed_damage_recoil_pair_%s_pulse_%d"),
				*ComboSkills[ComboStep].ToString(), ComboDamagePulses[ComboStep] + 1);
			Check(Damage > .001f && NewRecoil == 1 && Recoil
				&& FMath::Abs(World->GetTimeSeconds() - Recoil->GetLastRecoilTime()) <= (1.0 / 60.0 + .001), *PulseCheck);
			if (Damage > .001f) ++ComboDamagePulses[ComboStep];
			ComboRecoilPulses[ComboStep] += NewRecoil;
		}
		ComboPreviousHealth = Health;
		ComboPreviousRecoil = RecoilCount;
		if (bFinisherFall)
		{
			RecordLivingFallPose();
			if (ComboStep == 2 && ComboDamagePulses[2] == 5 && !bFallHealthSeeded) SeedLethalHealth();
		}

		const int32 Pulse = ComboDamagePulses[ComboStep];
		if (Pulse > 0)
		{
			float& Peak = ComboPeakDegrees[ComboStep];
			Peak = FMath::Max(Peak, Degrees);
			if (ComboStep == 2 && Pulse <= ExpectedComboHits[2])
			{
				float& PulsePeak = FlurryPulsePeaks[Pulse - 1];
				PulsePeak = FMath::Max(PulsePeak, Degrees);
			}
		}
		if (bFinisherFall) ComboRows += FString::Printf(TEXT("%d,"), FallCase);
		ComboRows += FString::Printf(TEXT("%d,%s,%d,%.4f,%d,%d,%.4f\n"), Frame - ComboStartFrame,
			*ComboSkills[ComboStep].ToString(), Pulse, Damage, NewRecoil, RecoilCount, Degrees);
		if (ComboStep < 2 && Pulse == ExpectedComboHits[ComboStep])
		{
			const auto* Next = Player->GetCombatComponent()->ResolveComboAttackSkill(true, false);
			if (Next && Next->GetFName() == ComboSkills[ComboStep + 1])
			{
				if (!ComboFollowupReadyFrame) ComboFollowupReadyFrame = Frame + 3;
				if (Frame >= ComboFollowupReadyFrame)
				{
					ComboFollowupReadyFrame = 0;
					++ComboStep;
					SendComboPrimary();
				}
			}
		}

		if (ComboStep == 2 && Pulse == ExpectedComboHits[2] && Degrees >= 22.f && !bLogicOnly && !FlurryCaptureFrame)
		{
			FlurryCaptureFrame = Frame - ComboStartFrame;
			FScreenshotRequest::RequestScreenshot(Output / TEXT("azathor-flurry-final-recoil.png"), false, false);
		}
		const bool bSettled = ComboStep == 2 && Pulse >= ExpectedComboHits[2] && Recoil
			&& World->GetTimeSeconds() - Recoil->GetLastRecoilTime() > .3 && FMath::IsNearlyZero(Degrees, .01f);
		if (bFinisherFall)
		{
			if (Failures || Frame - ComboStartFrame > 240)
			{
				Check(false, TEXT("live_finisher_combo_did_not_reach_expected_lethal_contact"));
				Finish();
			}
		}
		else if (Failures || bSettled || Frame - ComboStartFrame > 240) FinishCombo(RecoilCount);
	}

	void FinishCombo(int32 RecoilCount)
	{
		for (int32 Step = 0; Step < UE_ARRAY_COUNT(ComboSkills); ++Step)
		{
			const FString Label = ComboSkills[Step].ToString();
			const FString CheckName = TEXT("actual_combo_damage_and_recoil_pulses_") + Label;
			Check(ComboDamagePulses[Step] == ExpectedComboHits[Step] && ComboRecoilPulses[Step] == ExpectedComboHits[Step], *CheckName);
			Results += FString::Printf(TEXT("%s_confirmed=%d recoils=%d peak_deg=%.4f\n"), *Label,
				ComboDamagePulses[Step], ComboRecoilPulses[Step], ComboPeakDegrees[Step]);
		}
		Check(RecoilCount == 9, TEXT("one_pilot_and_eight_production_chain_recoils"));
		float EarlyFlurryPeak = 0.f;
		for (int32 Pulse = 0; Pulse < UE_ARRAY_COUNT(FlurryPulsePeaks); ++Pulse)
		{
			Results += FString::Printf(TEXT("flurry_pulse_%d_peak_deg=%.4f\n"), Pulse + 1, FlurryPulsePeaks[Pulse]);
			if (Pulse < UE_ARRAY_COUNT(FlurryPulsePeaks) - 1) EarlyFlurryPeak = FMath::Max(EarlyFlurryPeak, FlurryPulsePeaks[Pulse]);
		}
		Check(ComboPeakDegrees[1] > ComboPeakDegrees[0] + 2.f && FlurryPulsePeaks[5] > EarlyFlurryPeak + 5.f
			&& FlurryPulsePeaks[5] > ComboPeakDegrees[1] + 2.f, TEXT("cross_exceeds_jab_and_final_flurry_exceeds_early_pulses_and_cross"));
		if (!bLogicOnly)
		{
			Check(FlurryCaptureFrame > 0 && IFileManager::Get().FileSize(*(Output / TEXT("azathor-flurry-final-recoil.png"))) > 0,
				TEXT("final_flurry_deferred_render_saved"));
		}
		const FString Path = Output / TEXT("combo-frames.csv");
		Check(FFileHelper::SaveStringToFile(ComboRows, *Path) && IFileManager::Get().FileSize(*Path) > 0,
			TEXT("real_combo_frame_evidence_written"));
		Finish();
	}

	void RecordLivingFallPose()
	{
		const auto* Source = Monster->GetMesh();
		FallHeadBefore = Source->GetBoneTransform(NeckEnd).GetLocation();
		FallActorBefore = Monster->GetActorTransform();
		FallCapsuleBefore = Monster->GetCapsuleComponent()->GetComponentTransform();
	}

	void SeedLethalHealth()
	{
		const float PreviousLife = Monster->GetRogueAttributeSet()->GetHealth();
		if (!Check(!Monster->IsDead() && PreviousLife > 1.f, TEXT("lethal_fixture_reduces_only_living_target_health"))) return;
		Monster->GetRogueAttributeSet()->SetHealth(1.f);
		ComboPreviousHealth = Monster->GetRogueAttributeSet()->GetHealth();
		FallSeedFrame = Frame;
		bFallHealthSeeded = Check(!Monster->IsDead() && FMath::IsNearlyEqual(ComboPreviousHealth, 1.f),
			TEXT("health_seed_is_alive_and_not_counted_as_a_damage_pulse"));
	}

	FString FallCapturePath() const
	{
		return Output / (FallCase == 0 ? TEXT("azathor-finisher-frontal.png") : TEXT("azathor-finisher-orthogonal.png"));
	}

	void BeginCorpseObservation(float Damage, int32 NewRecoil)
	{
		const bool bExpectedRoute = FallCase != JabDeathCase
			? ComboStep == 2 && ComboDamagePulses[0] == 1 && ComboDamagePulses[1] == 1 && ComboDamagePulses[2] == 5
			: ComboStep == 0 && ComboDamagePulses[0] == 0;
		Check(bExpectedRoute && bFallHealthSeeded && Frame > FallSeedFrame && Damage > .001f && NewRecoil == 0
			&& Monster->GetRogueAttributeSet()->GetHealth() <= 0.f && Monster->IsCombatTestInstance(),
			TEXT("actual_primary_damage_is_the_only_lethal_contact"));
		++ComboDamagePulses[ComboStep];
		ComboRows += FString::Printf(TEXT("%d,%d,%s,%d,%.4f,%d,%d,0\n"), FallCase, Frame - ComboStartFrame,
			*ComboSkills[ComboStep].ToString(), ComboDamagePulses[ComboStep], Damage, NewRecoil, ComboPreviousRecoil + NewRecoil);
		Results += FString::Printf(TEXT("fall_case=%d combo_accepted_pulses=%d,%d,%d health_seed_frame=%d lethal_frame=%d attack_direction=%s defender_forward=%s\n"),
			FallCase, ComboDamagePulses[0], ComboDamagePulses[1], ComboDamagePulses[2], FallSeedFrame, Frame,
			*FallDirection.ToCompactString(), *Monster->GetActorForwardVector().ToCompactString());
		if (FallCase == 1)
		{
			Check(FMath::Abs(FVector::DotProduct(FallDirection, Monster->GetActorForwardVector())) < .1,
				TEXT("second_target_yaw_is_orthogonal_to_the_accepted_attack"));
		}
		const auto* State = Player->GetPlayerState<ARogue10mPlayerState>();
		const auto* Run = World->GetGameState<ARogue10mGameState>();
		Check(State && State->GetCurrentExperience() == FallPlayerExperience && Player->GetInventoryComponent()->GetGold() == FallPlayerGold
			&& (Run ? static_cast<int32>(Run->GetRunPhase()) : INDEX_NONE) == FallRunPhase && !Controller->IsRunResultVisible(),
			TEXT("combat_test_adapter_keeps_original_reward_and_run_phase_gates"));
		FallDeathFrame = Frame;
		FallLifeSpan = Monster->GetLifeSpan();
		Check(FallLifeSpan > 0.45f, TEXT("normal_corpse_lifespan_keeps_death_clip_visible"));
		Stage = 9;
		SampleCorpse();
	}

	void SampleCorpse()
	{
		const double Age = (Frame - FallDeathFrame) / 60.0;
		const bool bOpenFinisherLanding = FallCase < JabDeathCase;
		if (!Monster.IsValid())
		{
			Check(FMath::Abs(Age - FallLifeSpan) <= .065, TEXT("corpse_expires_at_normal_lifespan"));
			if (bOpenFinisherLanding)
			{
				Check(bCorpseInvariant && bSawFinisherClip && bLanded, TEXT("authored_live_finisher_clip_lands_and_stays_noncolliding"));
				Check(bObservedSettledPose && bSettledPoseMaintained,
					TEXT("settled_finisher_keeps_both_toes_and_torso_low_through_expiry"));
			}
			else
			{
				Check(bCorpseInvariant && bSawStockDeathClip && !bSawFinisherClip,
					FallCase == BlockedFallCase ? TEXT("blocked_lethal_flurry_uses_stock_azathor_death") : TEXT("ordinary_lethal_jab_uses_stock_azathor_death"));
			}
			if (bOpenFinisherLanding && !bLogicOnly)
			{
				Check(bFallCaptureRequested && IFileManager::Get().FileSize(*FallCapturePath()) > 0,
					TEXT("azathor_landed_finisher_720p_capture_saved"));
			}
			Results += FString::Printf(TEXT("fall_case=%d lifespan=%.4f observed_expiry=%.4f landed=%d\n"),
				FallCase, FallLifeSpan, Age, bLanded);
			if (Failures || ++FallCase == FallCaseCount)
			{
				Finish();
				return;
			}
			PrepareNextFallCase();
			return;
		}
		const auto* Source = Monster->GetMesh();
		const auto* Pattern = Monster->GetAttackPatternComponent();
		const auto* Anim = Source->GetAnimInstance();
		const auto* Montage = Anim ? Anim->GetCurrentActiveMontage() : nullptr;
		const auto* Clip = Montage ? Montage->GetFirstAnimReference() : nullptr;
		const auto* Recoil = Monster->FindComponentByClass<URogue10mMonsterRecoilComponent>();
		bSawFinisherClip |= Clip && Clip->GetFName() == FinisherFallClip;
		bSawStockDeathClip |= Clip && Clip == Pattern->GetProfile()->DeathAnimation.Get();
		bCorpseInvariant &= Monster->IsDead() && !Monster->GetActorEnableCollision()
			&& Monster->GetCharacterMovement()->MovementMode == MOVE_None && !Pattern->IsAttackActive()
			&& Monster->GetActorTransform().Equals(FallActorBefore, .05)
			&& Monster->GetCapsuleComponent()->GetComponentTransform().Equals(FallCapsuleBefore, .05)
			&& Source == FallSourceMesh.Get() && Source->IsVisible() && !Source->bHiddenInGame
			&& (!Recoil || FMath::IsNearlyZero(Recoil->GetCurrentRecoilDegrees(), .01f));
		const FVector Head = Source->GetBoneTransform(NeckEnd).GetLocation();
		const FVector Hip = Source->GetBoneTransform(Pelvis).GetLocation();
		const FVector ChestPosition = Source->GetBoneTransform(Chest).GetLocation();
		const FVector LeftFoot = Source->GetBoneTransform(LeftToe).GetLocation();
		const FVector RightFoot = Source->GetBoneTransform(RightToe).GetLocation();
		const FVector HeadDelta = Head - FallHeadBefore;
		const double Away = FVector::DotProduct(HeadDelta, FallDirection);
		if (bOpenFinisherLanding && Frame == FallDeathFrame)
		{
			const double HeadJump = HeadDelta.Size();
			Results += FString::Printf(TEXT("fall_case=%d lethal_frame_head_jump_cm=%.4f along_hit_cm=%.4f world_delta_cm=%.4f,%.4f,%.4f\n"),
				FallCase, HeadJump, Away, HeadDelta.X, HeadDelta.Y, HeadDelta.Z);
			Check(HeadJump <= 4.0, TEXT("lethal_frame_preserves_head_world_position_across_mesh_heading_change"));
		}
		const double BehindHip = FVector::DotProduct(Head - Hip, FallDirection);
		const double HeadDrop = FallHeadBefore.Z - Head.Z;
		const double MinimumClearance = FMath::Min(FMath::Min(Head.Z, ChestPosition.Z), FMath::Min3(Hip.Z, LeftFoot.Z, RightFoot.Z)) - Surface.Z;
		const double Vertical = FMath::Abs(Head.Z - Hip.Z);
		const double HeadAboveFloor = Head.Z - Surface.Z;
		const double HipAboveFloor = Hip.Z - Surface.Z;
		const double LeftToeAboveFloor = LeftFoot.Z - Surface.Z;
		const double RightToeAboveFloor = RightFoot.Z - Surface.Z;
		const bool bGroundedPose = bOpenFinisherLanding && Age >= .4 && Away >= 24.0 && BehindHip >= 20.0
			&& HeadDrop >= 30.0 && Vertical <= 38.0 && MinimumClearance >= -12.0 && HipAboveFloor <= 72.0;
		if (!bLanded && bGroundedPose)
		{
			bLanded = true;
			Results += FString::Printf(TEXT("fall_case=%d landed_s=%.4f head_drop_cm=%.3f head_away_cm=%.3f head_behind_hip_cm=%.3f floor_clearance_cm=%.3f\n"),
				FallCase, Age, HeadDrop, Away, BehindHip, MinimumClearance);
		}
		if (bOpenFinisherLanding && Age >= .70)
		{
			const bool bSettledGrounded = bGroundedPose && FMath::Max(HeadAboveFloor, HipAboveFloor) <= 55.0
				&& FMath::Max(LeftToeAboveFloor, RightToeAboveFloor) <= 44.0;
			if (!bObservedSettledPose)
			{
				Results += FString::Printf(TEXT("fall_case=%d settled_s=%.4f head_cm=%.3f hip_cm=%.3f left_toe_cm=%.3f right_toe_cm=%.3f\n"),
					FallCase, Age, HeadAboveFloor, HipAboveFloor, LeftToeAboveFloor, RightToeAboveFloor);
			}
			bObservedSettledPose = true;
			bSettledPoseMaintained &= bSettledGrounded;
			if (!bLogicOnly && !bFallCaptureRequested && bSettledPoseMaintained)
			{
				bFallCaptureRequested = true;
				FScreenshotRequest::RequestScreenshot(FallCapturePath(), false, false);
			}
		}
		FallRows += FString::Printf(TEXT("%d,%d,%.4f,%s,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%d\n"),
			FallCase, Frame, Age, *GetPathNameSafe(Clip), HeadDrop, Away, BehindHip, Vertical, MinimumClearance,
			HeadAboveFloor, HipAboveFloor, LeftToeAboveFloor, RightToeAboveFloor, bCorpseInvariant ? 1 : 0);
	}

	bool AddFallObstruction()
	{
		FActorSpawnParameters Params;
		Params.ObjectFlags = RF_Transient;
		auto* Wall = World->SpawnActor<AActor>(Params);
		if (!Wall) return false;
		auto* Shape = NewObject<UBoxComponent>(Wall, NAME_None, RF_Transient);
		Wall->AddInstanceComponent(Shape);
		Wall->SetRootComponent(Shape);
		Shape->SetBoxExtent(FVector(10.0, 130.0, 85.0));
		Shape->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
		Shape->SetCollisionObjectType(ECC_WorldStatic);
		Shape->SetCollisionResponseToAllChannels(ECR_Block);
		Shape->SetGenerateOverlapEvents(false);
		Shape->SetCanEverAffectNavigation(false);
		Shape->RegisterComponent();
		const FVector Center = Monster->GetActorLocation();
		FVector WallPosition = Center + FallDirection * 96.0;
		WallPosition.Z = Surface.Z + 85.0;
		Wall->SetActorLocationAndRotation(WallPosition, FallDirection.Rotation());
		FHitResult Obstruction, AttackPath;
		const FCollisionObjectQueryParams WorldStatic(ECC_WorldStatic);
		const FCollisionQueryParams Query(SCENE_QUERY_STAT(KnuckleFallFixtureObstruction), false);
		const bool bBlocksLanding = World->LineTraceSingleByObjectType(Obstruction, Center, Center + FallDirection * 130.0, WorldStatic, Query)
			&& Obstruction.GetComponent() == Shape;
		const bool bClearPunch = !World->LineTraceSingleByObjectType(AttackPath, Player->GetActorLocation(), Center, WorldStatic, Query);
		Results += FString::Printf(TEXT("blocked_case_wall_center_behind_cm=96.0 wall_first_contact_behind_cm=%.3f attack_path_clear=%d\n"),
			Obstruction.Distance, bClearPunch);
		return bBlocksLanding && bClearPunch && Obstruction.Distance >= 80.0 && Obstruction.Distance <= 110.0;
	}

	void PrepareNextFallCase()
	{
		Player->GetCharacterMovement()->StopMovementImmediately();
		Player->SetActorLocation(PlayerAnchor, false, nullptr, ETeleportType::TeleportPhysics);
		Player->GetRogueAttributeSet()->RestoreVitals();
		FallDirection = FallCase == 1 ? FVector::RightVector : FVector::ForwardVector;
		Player->SetActorRotation(FallDirection.Rotation());
		Controller->SetControlRotation(FallDirection.Rotation());
		Controller->GetCombatTestComponent()->ExecuteAction(ERogue10mCombatTestAction::Clear);
		if (!Check(SpawnAzathor(FallDirection, FallCase == 1 ? 0.0 : 180.0), TEXT("fresh_actual_azathor_for_next_death_case")))
		{
			Finish();
			return;
		}
		if (FallCase == BlockedFallCase && !Check(AddFallObstruction(), TEXT("worldstatic_wall_blocks_landing_but_keeps_attack_path_clear")))
		{
			Finish();
			return;
		}
		ComboStep = 0;
		ComboFollowupReadyFrame = 0;
		for (int32 Index = 0; Index < UE_ARRAY_COUNT(ComboSkills); ++Index)
		{
			ComboDamagePulses[Index] = 0;
			ComboRecoilPulses[Index] = 0;
			ComboPeakDegrees[Index] = 0.0f;
		}
		bFallHealthSeeded = bFallCaptureRequested = bSawFinisherClip = bSawStockDeathClip = bLanded = false;
		bCorpseInvariant = true;
		bObservedSettledPose = false;
		bSettledPoseMaintained = true;
		ResumeFrame = Frame + 18;
		Stage = 7;
	}

	void Tick(float Delta)
	{
		++Frame;
		const bool bObserveFallDeath = bFinisherFall && Stage >= 8;
		const int32 MaxFrames = bFinisherFall ? 1200 : 900;
		if (Frame > MaxFrames || (Stage >= 2 && (!Player.IsValid()
			|| ((!Monster.IsValid() || Monster->IsDead()) && !bObserveFallDeath)
			|| (!Monster.IsValid() && Stage == 8))))
		{
			Check(false, TEXT("live_test_timed_out_or_lost_actor"));
			Finish();
			return;
		}
		if (Stage == 0 && Frame >= 30)
		{
			Check(FMath::IsNearlyEqual(Delta, 1.f / 60.f, .0001f), TEXT("fixed_60hz"));
			if (!Failures) SetUp();
			++Stage;
		}
		else if (Stage == 1 && Frame >= 65)
		{
			Check(PlaceFixture(), TEXT("combat_test_spawned_deployed_azathor_mesh_and_profile"));
			++Stage;
		}
		else if (Stage == 2 && (Player->CanChangeWeapon() || Frame >= 185))
		{
			if (Check(Player->CanChangeWeapon(), TEXT("grounded_player_can_change_weapon"))) EquipKnuckle();
			++Stage;
		}
		else if (Stage == 3 && Player->GetCombatComponent()->GetAttackCooldownRemaining() <= 0.f)
		{
			if (bFinisherFall)
			{
				Player->SetActorRotation(FallDirection.Rotation());
				Controller->SetControlRotation(FallDirection.Rotation());
				ResumeFrame = Frame + 12;
				Stage = 7;
			}
			else
			{
				Check(BeginAttack(false), TEXT("authored_control_basic_windup_started"));
				++Stage;
			}
		}
		else if (Stage == 4) SampleAttack(false);
		else if (Stage == 5 && Frame >= ResumeFrame)
		{
			Check(BeginAttack(true), TEXT("authored_hit_basic_windup_started"));
			++Stage;
		}
		else if (Stage == 6) SampleAttack(true);
		else if (Stage == 7 && Frame >= ResumeFrame && Player->GetCharacterMovement()->IsMovingOnGround()
			&& Player->GetCombatComponent()->GetAttackCooldownRemaining() <= 0.f
			&& !Player->GetCombatComponent()->IsComboSequenceActive(World->GetTimeSeconds())) BeginCombo();
		else if (Stage == 8) SampleCombo();
		else if (Stage == 9) SampleCorpse();
		if (Failures && Stage <= 4 && AttackFrame == 0) Finish();
	}

	void Finish()
	{
		if (bFinished) return;
		// The post-tick delegate owns the run. Keep it alive through evidence writes and exit reporting.
		const TSharedRef<FRun> KeepAlive = AsShared();
		bFinished = true;
		FWorldDelegates::OnWorldPostActorTick.Remove(TickHandle);
		const FString FramePath = Output / TEXT("frames.csv");
		const FString ResultPath = Output / TEXT("results.txt");
		Check(FFileHelper::SaveStringToFile(Rows, *FramePath) && IFileManager::Get().FileSize(*FramePath) > 0,
			TEXT("frame_evidence_written"));
		if (bFinisherFall)
		{
			const FString FallPath = Output / TEXT("fall-frames.csv");
			const FString ComboPath = Output / TEXT("combo-frames.csv");
			Check(FFileHelper::SaveStringToFile(FallRows, *FallPath) && IFileManager::Get().FileSize(*FallPath) > 0
				&& FFileHelper::SaveStringToFile(ComboRows, *ComboPath) && IFileManager::Get().FileSize(*ComboPath) > 0,
				TEXT("per_case_fall_and_real_combo_evidence_written"));
		}
		Check(FFileHelper::SaveStringToFile(Results, *ResultPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM)
			&& IFileManager::Get().FileSize(*ResultPath) > 0, TEXT("results_evidence_written"));
		UE_LOG(LogRogue10m, Display, TEXT("KNUCKLE_LIVE_RECOIL_EVIDENCE frames=%s bytes=%lld results=%s bytes=%lld"),
			*IFileManager::Get().GetFilenameOnDisk(*FramePath), IFileManager::Get().FileSize(*FramePath),
			*IFileManager::Get().GetFilenameOnDisk(*ResultPath), IFileManager::Get().FileSize(*ResultPath));
		UE_LOG(LogRogue10m, Display, TEXT("RESULT=KNUCKLE_LIVE_%s_%s failures=%d"),
			bFinisherFall ? TEXT("FINISHER_FALL") : TEXT("RECOIL"), Failures ? TEXT("FAILED") : TEXT("PASSED"), Failures);
		FPlatformMisc::RequestExitWithStatus(false, Failures ? 1 : 0);
	}

	TWeakObjectPtr<UWorld> World;
	TWeakObjectPtr<ARogue10mPlayerController> Controller;
	TWeakObjectPtr<ARogue10mCharacter> Player;
	TWeakObjectPtr<ARogue10mBasicMonster> Monster;
	TWeakObjectPtr<UPhysicsAsset> SourceBody;
	TWeakObjectPtr<ACameraActor> Camera;
	TWeakObjectPtr<USkeletalMeshComponent> FallSourceMesh;
	FDelegateHandle TickHandle;
	FString Output, Results;
	FString Rows = TEXT("case,attack_frame,world_s,pattern_state,montage_id,attack_count,montage_s,monster_damage,recoil_count,recoil_deg,chest_cm,head_cm,pelvis_cm,feet_cm\n");
	FString ComboRows = TEXT("combo_frame,skill,confirmed_pulse,damage,new_recoil,total_recoils,degrees\n");
	FString FallRows = TEXT("case,frame,fall_age_s,clip,head_drop_cm,away_cm,behind_hip_cm,vertical_split_cm,min_clearance_cm,head_from_floor_cm,hip_from_floor_cm,left_toe_from_floor_cm,right_toe_from_floor_cm,invariant\n");
	FVector Surface = FVector::ZeroVector, PlayerAnchor = FVector::ZeroVector;
	FVector LockedOrigin = FVector::ZeroVector, LockedDirection = FVector::ZeroVector;
	FVector FallDirection = FVector::ForwardVector, FallHeadBefore = FVector::ZeroVector;
	FTransform CapsuleTransform, SourceRelativeTransform, FallCapsuleBefore, FallActorBefore;
	FCollisionResponseContainer CapsuleResponses, SourceResponses;
	ECollisionEnabled::Type CapsuleCollision = ECollisionEnabled::NoCollision, SourceCollision = ECollisionEnabled::NoCollision;
	const FName Chest = TEXT("spine_04"), NeckEnd = TEXT("head"), Pelvis = TEXT("pelvis");
	FName LeftToe = TEXT("ball_l"), RightToe = TEXT("ball_r");
	double PeakChest = 0, PeakHead = 0, PeakPelvis = 0, PeakFeet = 0;
	float PlayerHealthBefore = 0, MonsterHealthBefore = 0, PreviousMontage = -1.f;
	int32 Frame = 0, Stage = 0, ResumeFrame = 0, AttackFrame = 0, Failures = 0;
	int32 AttackMontageId = INDEX_NONE, EnemyHitsBefore = 0, AttackCount = 0, EnemyDamageFrame = 0;
	int32 ControlDamageFrame = 0, ControlEndFrame = 0, HitFrame = 0, RecoilFrames = 0, CaptureFrame = 0;
	int32 ComboStep = 0, ComboStartFrame = 0, ComboPreviousRecoil = 0, ComboFollowupReadyFrame = 0, FlurryCaptureFrame = 0;
	int32 ComboDamagePulses[UE_ARRAY_COUNT(ComboSkills)] = {}, ComboRecoilPulses[UE_ARRAY_COUNT(ComboSkills)] = {};
	float ComboPreviousHealth = 0.f, ComboPeakDegrees[UE_ARRAY_COUNT(ComboSkills)] = {}, FlurryPulsePeaks[ExpectedComboHits[2]] = {};
	int32 FallCase = 0, FallSeedFrame = 0, FallDeathFrame = 0, FallPlayerGold = 0, FallRunPhase = INDEX_NONE;
	float FallLifeSpan = 0.f, FallPlayerExperience = 0.f;
	bool bFinished = false, bLogicOnly = false, bRecoilInvariant = true, bMontageContinuous = true, bFinisherFall = false;
	bool bFallHealthSeeded = false, bFallCaptureRequested = false, bSawFinisherClip = false, bSawStockDeathClip = false;
	bool bLanded = false, bCorpseInvariant = true;
	bool bObservedSettledPose = false, bSettledPoseMaintained = true;
};

static FAutoConsoleCommand Command(TEXT("Rogue10m.TestKnuckleLiveRecoil"), TEXT("Verify live Azathor knuckle hit recoil in an isolated standalone StartHub"),
	FConsoleCommandDelegate::CreateLambda([]
	{
		if (!GEngine || GIsEditor) return;
		for (const FWorldContext& Context : GEngine->GetWorldContexts())
		{
			if (Context.World() && Context.World()->WorldType == EWorldType::Game && Context.World()->GetMapName().EndsWith(TEXT("StartHub")))
			{
				MakeShared<FRun>()->Start(*Context.World());
				break;
			}
		}
	}));
}
#endif

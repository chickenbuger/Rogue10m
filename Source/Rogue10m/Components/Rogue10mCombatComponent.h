// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Misc/Optional.h"
#include "Rogue10mAttackSkillData.h"
#include "Rogue10mWeaponTypes.h"
#include "Rogue10mSkillTreeCombatComponent.h"
#include "Rogue10mAuthoredContactTimeline.h"
#include "Rogue10mCombatComponent.generated.h"

class ARogue10mCharacter;
class ARogue10mPlayerState;
class UNiagaraComponent;
class UNiagaraSystem;
class URogue10mAttributeSet;
class URogue10mBasicBrawlerComponent;
class URogue10mCombatTestComponent;
class URogue10mCharacterDataAsset;
class URogue10mDodgeSkillDataAsset;
class URogue10mWeaponSkillProfileDataAsset;
class URogue10mTechniqueMotionComponent;
class URogue10mMeleeVfxComponent;
class UAnimInstance;
class USkeletalMeshComponent;
struct FRogue10mCombatSnapshot;
namespace Rogue10m::MeleeVfx { struct FImpactPoint; }

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FRogue10mSkillTreeChanged);

struct FRogue10mActiveAttackExecution
{
	uint32 ExecutionId = 0;
	float TraitDodgeBonus = 0.0f;
	bool bTraitHitRegistered = false;
	bool bMasteryAwarded = false;
	ERogue10mSkillTreeTrack MasteryTrack = ERogue10mSkillTreeTrack::None;
	FRogue10mSkillTreeAttackEffect IdentityEffect;
	TWeakObjectPtr<const URogue10mAttackSkillData> SkillData;
	TMap<TWeakObjectPtr<AActor>, int32> TargetHitCounts;
	TArray<TWeakObjectPtr<AActor>> LockedTargets;
	FTimerHandle TimerHandle;
	float FinalHitInterval = 0.0f;
	float ProjectileTravelDistance = 0.0f;
	int32 CompletedPulses = 0;
	bool bConfirmedCameraFeedbackSent = false;
	bool bConfirmedKnuckleCameraSent = false;
	bool bConfirmedKnuckleWakeSent = false;
	bool bConfirmedKnuckleDebrisSent = false;
	bool bBrawlerPresentation = false;
	int32 MeleeVfxTier = INDEX_NONE;
	bool bAdvanceEndpointContact = false;
	bool bGroundedComboStepContact = false;
	bool bAuthoredContactSequence = false;
	ERogue10mAttackHitMode AcceptedHitMode = ERogue10mAttackHitMode::Single;
	ERogue10mWeaponType AcceptedWeaponType = ERogue10mWeaponType::Unarmed;
	FRogue10mAuthoredContactTimeline AuthoredTimeline;
	float AcceptedMontagePlayRate = 1.0f;
	float AcceptedMontageRateScale = 1.0f;
	double AuthoredOwnedActionEndTime = 0.0;
	double AuthoredPreviousActionEndTime = 0.0;
	uint64 AdvanceEpoch = 0;
	FQuat AcceptedCombatRotation = FQuat::Identity;
	TWeakObjectPtr<UAnimInstance> AdvanceAnimInstance;
	TWeakObjectPtr<UAnimMontage> AdvanceMontage;
	int32 AdvanceMontageInstanceId = INDEX_NONE;
};

USTRUCT()
struct FRogue10mRuntimeWeaponSkillPreset
{
	GENERATED_BODY()
	UPROPERTY(Transient) TMap<ERogue10mAttackInputSlot, TObjectPtr<URogue10mAttackSkillData>> Slots;
};

UCLASS(ClassGroup=(Rogue10m), meta=(BlueprintSpawnableComponent))
class ROGUE10M_API URogue10mCombatComponent : public UActorComponent
{
	GENERATED_BODY()

public:
	URogue10mCombatComponent();
	FRogue10mCombatSnapshot CaptureCombat() const;
	bool RestoreCombat(const FRogue10mCombatSnapshot& Snapshot);
	void ResetCombatProgression();

	void InitializeAbilitySystem();
	void InitializeSpawnedLoadout();
	UFUNCTION(BlueprintCallable, Category="Rogue10m|Combat|Identity") bool TryActivateWeaponIdentity();
	friend struct FRogue10mSkillLoadoutTestAccess;
	friend struct FRogue10mCatalogConsumptionTestAccess;
	friend struct FRogue10mTechniqueInterruptionTestAccess;
	friend struct FRogue10mHitInterruptionTestAccess;
	friend struct FRogue10mAuthoredContactSequenceTestAccess;
	friend struct FRogue10mWeaponIdentityTestAccess;
	friend struct FRogue10mMouseCombatTestAccess;
	void HandleAttackPressed(bool bPrimaryAttack);

	/** Actual input charge ownership, independent of the fighter-only guard state. */
	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Charge")
	bool IsAttackChargeHeld() const;
	/** Action ownership, independent of the shared reuse cooldown and menu focus. */
	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Weapon Change")
	bool IsWeaponChangeBlocked() const;
	void HandleAttackReleased(bool bPrimaryAttack);
	/** Drops pending button/charge/buffer input without cancelling an already accepted hit. */
	void CancelHeldAttackInput();
	/** Called only after Character confirms finite positive applied damage; no immunity is granted. */
	void InterruptAttacksOnHit();
	bool IsAnyAttackInputHeld() const;
	void CancelCombatVisuals(bool bStopBasicMontage = true);
	bool ExecutePendingAttackSkillFromAbility();

	UFUNCTION(BlueprintCallable, Category="Rogue10m|Combat")
	bool ActivateQuickSlot(int32 SlotNumber);

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Skill Tree")
	bool CanUnlockActiveTreeForTesting() const;

	UFUNCTION(BlueprintCallable, Category="Rogue10m|Combat|Skill Tree")
	int32 UnlockAllActiveTreeForTesting();

	UFUNCTION(BlueprintCallable, Category="Rogue10m|Combat|Skill Tree")
	bool ActivateTreeSkill(URogue10mAttackSkillData* SkillData);

	void HandleBoundSkillPressed(URogue10mAttackSkillData* SkillData);
	void HandleEquippedSkillPressed(ERogue10mAttackInputSlot Slot);
	void HandleEquippedSkillReleased(ERogue10mAttackInputSlot Slot);
	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Loadout")
	int32 GetEquippedLoadoutSkillCount() const;
	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Loadout")
	bool CanEquipSkillInSlot(const URogue10mAttackSkillData* Skill, ERogue10mAttackInputSlot Slot) const;
	bool IsTechniqueMovementActive() const;
	/** Selectable candidates only; full progression/basic/passive queries remain independent. */
	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Loadout")
	TArray<URogue10mAttackSkillData*> GetSelectableActiveTechniques() const;
	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Loadout")
	bool IsSelectableActiveTechnique(const URogue10mAttackSkillData* Skill) const;
	void HandleBoundSkillReleased(URogue10mAttackSkillData* SkillData);
	void CancelBoundSkillInput();

	UFUNCTION(BlueprintCallable, Category="Rogue10m|Combat|Skill Tree")
	void UnlockAttackSkill(URogue10mAttackSkillData* SkillData);

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Skill Tree")
	bool IsAttackSkillUnlocked(const URogue10mAttackSkillData* SkillData) const;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Skill Tree")
	bool IsSkillInActiveTree(const URogue10mAttackSkillData* SkillData) const;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat")
	TArray<URogue10mAttackSkillData*> GetUnlockedWeaponSkills() const;

	UFUNCTION(BlueprintCallable, Category="Rogue10m|Combat|Loadout")
	bool AssignSkillToInputSlot(URogue10mAttackSkillData* SkillData, ERogue10mAttackInputSlot InputSlot);

	UFUNCTION(BlueprintCallable, Category="Rogue10m|Combat|Loadout")
	bool UnassignSkillFromInputSlot(ERogue10mAttackInputSlot InputSlot);

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Loadout")
	URogue10mAttackSkillData* GetEquippedSkill(ERogue10mAttackInputSlot InputSlot) const;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Skill Tree")
	TArray<URogue10mAttackSkillData*> GetActiveSkillTreeSkills() const;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Skill Tree")
	ERogue10mWeaponType GetActiveSkillTreeWeaponType() const;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Skill Tree")
	FText GetActiveSkillTreeDisplayName() const;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Skill Tree")
	bool IsSkillAvailableToUnlock(const URogue10mAttackSkillData* SkillData) const;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Skill Tree")
	float GetSkillUnlockProgress(const URogue10mAttackSkillData* SkillData) const;

	int32 GetSkillUnlockConditionCurrent(const FRogue10mSkillUnlockCondition& Condition) const;
	bool IsSkillUnlockConditionComplete(const FRogue10mSkillUnlockCondition& Condition) const;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Skill Tree")
	float GetUnlockedPassiveDamageReduction() const;

	UFUNCTION(BlueprintCallable, Category="Rogue10m|Combat|Skill Tree")
	void EvaluateActiveSkillUnlocks();

	UPROPERTY(BlueprintAssignable, Category="Rogue10m|Combat|Skill Tree")
	FRogue10mSkillTreeChanged OnSkillTreeChanged;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Dodge")
	const URogue10mDodgeSkillDataAsset* GetActiveDodgeSkill() const;

	UFUNCTION(BlueprintPure, Category="Rogue10m|Combat|Character Data")
	const URogue10mCharacterDataAsset* GetCharacterData() const { return CharacterData; }

	/** Initialization/restoration refreshes do not introduce a gameplay swap cooldown. */
	void HandleEquippedWeaponChanged(bool bApplySwapCooldown = false);
	const URogue10mAttackSkillData* ResolveAttackSkill(bool bPrimaryAttack, bool bChargedAttack, bool bJumpAttack) const;
	const URogue10mAttackSkillData* ResolveChargedAttackSkill(bool bPrimaryAttack, bool bJumpAttack) const;
	const URogue10mAttackSkillData* ResolveComboAttackSkill(bool bPrimaryAttack, bool bJumpAttack) const;
	ERogue10mAttackInputSlot GetAttackInputSlot(bool bPrimaryAttack, bool bChargedAttack, bool bJumpAttack) const;

	bool IsAttackOnCooldown(float CurrentTime) const;
	bool IsComboSequenceActive(float CurrentTime) const;
	float GetAttackCooldownRemaining() const;
	float GetAttackCooldownDuration() const { return AttackCooldownDuration; }
	const URogue10mAttackSkillData* GetDisplayedAttackSkill() const;
	/** Exact accepted presentation skill; HUD combo previews and cooldown roots can name a different skill. */
	const URogue10mAttackSkillData* GetLastAcceptedAttackSkill() const { return LastAcceptedAttackSkill.Get(); }
	TOptional<float> GetGreatSwordCapstoneHoldSeconds() const;
	TOptional<float> GetGreatSwordEarthSplitterHoldSeconds() const;

#if !UE_BUILD_SHIPPING
	uint32 GetContactLaunchEffectSpawnCount() const { return ContactLaunchEffectSpawnCount; }
#endif

protected:
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
#if WITH_EDITOR
    friend struct FRogue10mSpatialDebugTestAccess;
#endif
	friend class URogue10mBasicBrawlerComponent;
	friend struct FRogue10mHybridCombatTestAccess;
	friend struct FRogue10mAttackCostTestAccess;
	friend struct FRogue10mRequirementTestAccess;
	friend struct FRogue10mWeaponCooldownTestAccess;
	friend struct FRogue10mWeaponSwitchTestAccess;
	bool bAcceptingAttack = false;
	double AttackActionEndTime = 0.0;
	ARogue10mCharacter* GetOwnerCharacter() const;
    URogue10mCombatTestComponent* GetSpatialDebugTools() const;
	URogue10mAttributeSet* GetOwnerAttributes() const;
	float GetAttackSpeedMultiplier() const;
	bool CanUseCombatInput() const;
	bool CanUseBoundSkill(const URogue10mAttackSkillData* SkillData) const;
	TOptional<float> GetGreatSwordRightChargeHoldSeconds(const FSoftObjectPath& SkillPath) const;
	void MonitorBoundSkillInput();
	void ExecuteCombatAttack(bool bPrimaryAttack, bool bChargedAttack);
	bool ExecuteAttackSkill(const URogue10mAttackSkillData& SkillData, bool bComboAttack);
	bool TryActivateAttackAbility(const URogue10mAttackSkillData& SkillData, bool bComboAttack);
	void StartAttackHitSequence(const URogue10mAttackSkillData& SkillData, float AcceptedAnimationRate = 0.0f,
		UAnimInstance* AcceptedAdvanceAnim = nullptr, int32 AcceptedMontageId = INDEX_NONE,
		const TArray<float>* AcceptedContactTimes = nullptr, double AcceptedMontageStartedAt = -1.0,
		float AcceptedRecoveryEndTime = -1.0f, const TOptional<FQuat>& GroundedComboStepRotation = {});
	void HandleAuthoredContactTimer(uint32 ExecutionId, uint64 ArmGeneration, int32 ExpectedContact);
	void ReleaseAuthoredRecoveryAction(const FRogue10mActiveAttackExecution& Execution);
	bool HasActiveAuthoredContacts() const;
	bool HasAttackOwningInput() const;
	bool CanContinueAuthoredContacts(const FRogue10mActiveAttackExecution& Execution) const;
	void ScheduleNextAuthoredContact(uint32 ExecutionId);
	void MonitorAuthoredContacts();
	void HandleTechniqueAdvanceFinished(uint32 ExecutionId, bool bCommitContact);
	void ExecuteAttackHitPulse(uint32 ExecutionId);
	void GatherAttackTargets(const URogue10mAttackSkillData& SkillData, FRogue10mActiveAttackExecution& Execution,
		const FVector& Origin, const FVector& Forward, const FQuat& Rotation, TArray<AActor*>& OutTargets) const;
	bool ApplyAttackDamage(const URogue10mAttackSkillData& SkillData, FRogue10mActiveAttackExecution& Execution,
		AActor& TargetActor, const FVector& DamageDirection, int32 PulseIndex);
	void FinishAttackHitSequence(uint32 ExecutionId);
	void CancelPendingAttackHits(const URogue10mAttackSkillData* SkillData = nullptr);
	bool TryPayResourceCosts(const URogue10mAttackSkillData& SkillData, bool bComboAttack = false);
	bool CanPayResourceCosts(const URogue10mAttackSkillData& SkillData, bool bComboAttack = false) const;
	void StartSharedAttackCooldown(const URogue10mAttackSkillData& SkillData, bool bComboAttack, bool bPreserveLongerCooldown = false);
	void OpenComboWindow(const URogue10mAttackSkillData& SkillData);
	void ResetComboWindow();
	void AddCombatLog(const FString& Message, const FLinearColor& Color = FLinearColor::White) const;
	FString GetAttackInputText(bool bPrimaryAttack, bool bJumpAttack) const;
	const URogue10mWeaponSkillProfileDataAsset* FindActiveWeaponProfile() const;
	void ApplyCharacterData();
	void ApplyActiveWeaponProfile();
	void RememberActiveWeaponPreset();
	TMap<ERogue10mAttackInputSlot, TObjectPtr<URogue10mAttackSkillData>> BuildDurableSkillBindings() const;
	UPROPERTY(Transient) TMap<ERogue10mWeaponType, FRogue10mRuntimeWeaponSkillPreset> WeaponSkillPresets;
	bool bWeaponPresetApplied = false;
	void BindProgressionState();

	UFUNCTION()
	void HandleMartialArtsProgressChanged();

	UFUNCTION()
	void HandleHybridSkillTreeChanged();

	void CancelWeaponTransitionState();
	void StartChargeEffect(const URogue10mAttackSkillData& SkillData);
	void StopChargeEffect();
	void SpawnCastEffect(const URogue10mAttackSkillData& SkillData) const;
	void SpawnContactLaunchEffect(const URogue10mAttackSkillData& SkillData, const FVector& Forward, int32 PulseIndex,
		int32 PulseCount);
	void SpawnImpactEffect(const URogue10mAttackSkillData& SkillData, UNiagaraSystem* ImpactSystem,
		const AActor& TargetActor, bool bBrawlerPresentation, const Rogue10m::MeleeVfx::FImpactPoint* MeleeImpact) const;
	void ConfigureTransientEffect(
		UNiagaraComponent* EffectComponent, float UniformScale,
		float EmissionDuration, float TimeDilation) const;
	USkeletalMeshComponent* GetEffectAttachMesh(bool& bOutFirstPerson) const;

#if !UE_BUILD_SHIPPING
	uint32 ContactLaunchEffectSpawnCount = 0;
#endif

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Skill Data", meta=(AllowPrivateAccess="true"))
	TObjectPtr<URogue10mAttackSkillData> PrimaryAttackSkill;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Skill Data", meta=(AllowPrivateAccess="true"))
	TObjectPtr<URogue10mAttackSkillData> SpecialAttackSkill;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Skill Data", meta=(AllowPrivateAccess="true"))
	TObjectPtr<URogue10mAttackSkillData> JumpPrimaryAttackSkill;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Skill Data", meta=(AllowPrivateAccess="true"))
	TObjectPtr<URogue10mAttackSkillData> JumpSpecialAttackSkill;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Skill Data", meta=(AllowPrivateAccess="true"))
	TObjectPtr<URogue10mAttackSkillData> ChargedPrimaryAttackSkill;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Skill Data", meta=(AllowPrivateAccess="true"))
	TObjectPtr<URogue10mAttackSkillData> ChargedSpecialAttackSkill;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Combo", meta=(AllowPrivateAccess="true"))
	bool bAllowAttackCombo = true;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Debug", meta=(AllowPrivateAccess="true"))
	bool bDrawAttackDebug = true;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Charge", meta=(AllowPrivateAccess="true", ClampMin="0.05"))
	float DefaultChargeThreshold = 0.65f;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|GAS", meta=(AllowPrivateAccess="true"))
	TSubclassOf<UGameplayAbility> DefaultAttackAbilityClass;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Skill Tree", meta=(AllowPrivateAccess="true"))
	TSet<FName> UnlockedAttackSkillNames;
	/** Development preview grants never enter the durable combat snapshot. */
	TSet<FName> TestUnlockedAttackSkillNames;
	UPROPERTY(Transient)
	TArray<TObjectPtr<URogue10mAttackSkillData>> UnlockedSkillAssets;

	/** 캐릭터의 기본 전투 프로필을 묶는 GDD Character Data Asset입니다. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Character Data", meta=(AllowPrivateAccess="true"))
	TObjectPtr<URogue10mCharacterDataAsset> CharacterData;

	/** CharacterData가 비어 있을 때 사용할 수 있는 직접 지정 fallback입니다. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Combat|Skill Loadout", meta=(AllowPrivateAccess="true"))
	TArray<TObjectPtr<URogue10mWeaponSkillProfileDataAsset>> WeaponSkillProfiles;

	UPROPERTY(Transient)
	TMap<ERogue10mAttackInputSlot, TObjectPtr<URogue10mAttackSkillData>> EquippedSkillBindings;
	/** Last real choices for the active profile; temporary test equipment never replaces them in saves. */
	UPROPERTY(Transient)
	TMap<ERogue10mAttackInputSlot, TObjectPtr<URogue10mAttackSkillData>> DurableSkillBindings;
	bool IsSkillDurablyUnlocked(const URogue10mAttackSkillData* SkillData) const;

	UPROPERTY(Transient)
	TObjectPtr<UNiagaraComponent> ActiveChargeEffectComponent;

	UPROPERTY(Transient)
	TObjectPtr<UNiagaraComponent> ActiveOffHandChargeEffectComponent;

	ERogue10mWeaponType AppliedProfileWeaponType = ERogue10mWeaponType::Unarmed;
	float LeftAttackPressedTime = -1.0f;
	float RightAttackPressedTime = -1.0f;
	TWeakObjectPtr<const URogue10mAttackSkillData> ActiveComboSourceSkill;
	TWeakObjectPtr<const URogue10mAttackSkillData> ActiveComboRootSkill;
	TWeakObjectPtr<const URogue10mAttackSkillData> AttackCooldownSourceSkill;
	TWeakObjectPtr<const URogue10mAttackSkillData> LastAcceptedAttackSkill;
	TWeakObjectPtr<UAnimInstance> LastAcceptedAnimInstance;
	TWeakObjectPtr<UAnimMontage> LastAcceptedMontage;
	int32 LastAcceptedMontageId = INDEX_NONE;
	TWeakObjectPtr<const URogue10mAttackSkillData> PendingAbilityAttackSkill;
	TWeakObjectPtr<ARogue10mPlayerState> BoundProgressionState;
	float ActiveComboWindowOpenTime = -1.0f;
	float ActiveComboWindowCloseTime = -1.0f;
	float AttackCooldownStartTime = -1.0f;
	float AttackCooldownEndTime = -1.0f;
	float AttackCooldownDuration = 0.0f;
	bool bPendingAbilityComboAttack = false;
	bool bExecutingAttackFromAbility = false;
	bool bLastAbilityAttackExecuted = false;
	bool bBoundChargeReady = false;
	TWeakObjectPtr<URogue10mAttackSkillData> HeldBoundSkill;
	float BoundSkillPressedTime = -1.0f;
	FTimerHandle BoundSkillMonitorTimer;
	FTimerHandle AuthoredContactMonitorTimer;
	uint32 NextAttackExecutionId = 1;
	TMap<uint32, FRogue10mActiveAttackExecution> ActiveAttackExecutions;
	UPROPERTY(Transient)
	TObjectPtr<URogue10mTechniqueMotionComponent> TechniqueMotion;
	UPROPERTY(Transient)
	TObjectPtr<URogue10mMeleeVfxComponent> MeleeVfx;
	FQuat AcceptedAdvanceRotation = FQuat::Identity;
	uint64 AdvanceCancellationEpoch = 0;
	uint64 DamageInterruptionEpoch = 0;
	bool bInterruptingAttacks = false;
	uint32 ResolvingAttackExecutionId = 0;
	FRogue10mSkillTreeAttackEffect AcceptedIdentityEffect;
};

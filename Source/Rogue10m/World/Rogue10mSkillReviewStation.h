#pragma once

#include "Animation/AnimSingleNodeInstance.h"
#include "CoreMinimal.h"
#include "Rogue10mVFXReviewStation.h"
#include "Rogue10mSkillReviewStation.generated.h"

class UNiagaraComponent;
class UNiagaraSystem;
class URogue10mAttackSkillData;
class URogue10mMeleeVfxComponent;
class UWidgetComponent;

/** A single-node instance with the engine's additive preview evaluation enabled in the editor. */
UCLASS(Transient)
class ROGUE10M_API URogue10mSkillReviewAnimInstance : public UAnimSingleNodeInstance
{
	GENERATED_BODY()

protected:
	virtual FAnimInstanceProxy* CreateAnimInstanceProxy() override;
};

USTRUCT(BlueprintType)
struct ROGUE10M_API FRogue10mSkillReviewCue
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FName Phase;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	TObjectPtr<UNiagaraSystem> System;

	/** Seconds relative to animation start. A negative value plays during the lead-in. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review", meta=(Units="s"))
	float Delay = 0.0f;

	/** Optional emission window. Zero leaves the system's own duration in effect. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review", meta=(ClampMin="0.0", Units="s"))
	float Duration = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review", meta=(ClampMin="0.1"))
	float TimeDilation = 1.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FName Socket;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FVector Offset = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FRotator Rotation = FRotator::ZeroRotator;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FVector Scale = FVector::OneVector;
};

UCLASS(NotBlueprintable)
class ROGUE10M_API ARogue10mSkillReviewStation : public ARogue10mVFXReviewStation
{
	GENERATED_BODY()

public:
	ARogue10mSkillReviewStation();

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void StartCycle() override;
	virtual void PlayPreviewAnimation() override;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FText SkillName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FText SkillSubtitle;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	TArray<FRogue10mSkillReviewCue> PhaseCues;

	/** Base melee footprint displayed while playing the review map. */
	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	TObjectPtr<URogue10mAttackSkillData> RangeAttackData;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Skill Review")
	TObjectPtr<UWidgetComponent> Nameplate;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review")
	TArray<TObjectPtr<UNiagaraComponent>> PhaseComponents;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review")
	int32 CueActivationCount = 0;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review")
	TArray<int32> CueActivationCounts;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review")
	TArray<float> LastCueActivationTimes;

private:
	void RefreshNameplate();
	void BuildPhaseComponents();
	void PrepareAdditivePlayback();
	void BeginMotion();
	const FRogue10mSkillReviewCue* FindRangeLaunch() const;
	void ShowAttackRange();
	void PlayCue(int32 CueIndex);
	void EndCue(int32 CueIndex);

	TArray<FTimerHandle> CueStartTimers;
	TArray<FTimerHandle> CueEndTimers;
	FTimerHandle MotionStartTimer;
	float ChargeLeadIn = 0.0f;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequenceBase> AdditivePlaybackAsset;

	UPROPERTY(Transient)
	TObjectPtr<URogue10mMeleeVfxComponent> RangeVfx;
};

#pragma once

#include "Animation/AnimSingleNodeInstance.h"
#include "CoreMinimal.h"
#include "Rogue10mVFXReviewStation.h"
#include "Rogue10mSkillReviewStation.generated.h"

class UNiagaraComponent;
class UNiagaraSystem;
class UAnimSequence;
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

struct FRogue10mReviewTempoChange
{
	double MotionSeconds;
	float RateMultiplier;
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

	bool StartLinkedBeat(const ARogue10mSkillReviewStation& Source, bool bStartOfSequence, UAnimSequence* OpeningAnimation,
		TArrayView<const FRogue10mReviewTempoChange> TempoChanges);
	void StopLinkedBeats();
	void ToggleReviewRange();
	double GetLinkedBeatDuration(double ContactHold) const;
	double GetReviewTime(double MotionSeconds) const;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FText SkillName;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FText SkillSubtitle;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	TArray<FRogue10mSkillReviewCue> PhaseCues;

	/** Base attack footprint and contact timing displayed in the review map. */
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

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review")
	int32 RangePulseCount = 0;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review")
	double LastRangePulseTime = -1.0;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review|Defender")
	TObjectPtr<USkeletalMesh> PreviewDefenderMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review|Defender")
	TObjectPtr<UAnimSequence> PreviewDefenderIdle;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review|Defender")
	TObjectPtr<UAnimSequence> PreviewDefenderHit;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review|Defender")
	TObjectPtr<UAnimSequence> PreviewDefenderFinisher;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review|Defender", meta=(Units="cm"))
	FVector PreviewDefenderOffset = FVector::ZeroVector;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review|Defender")
	TObjectPtr<USkeletalMeshComponent> DefenderMeshComponent;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review|Defender")
	int32 DefenderReactionCount = 0;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review|Defender")
	double LastDefenderReactionTime = -1.0;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review|Defender")
	TObjectPtr<UAnimSequence> LastDefenderReactionAsset;

private:
	void RefreshNameplate();
	void PrepareReviewBeat();
	void StartReviewBeat(bool bResetDefenderPose, float DefenderBlendOutSeconds);
	void ClearLinkedBeat(bool bPreserveParticles);
	void BuildPhaseComponents();
	void PrepareAdditivePlayback();
	void BeginMotion();
	void SetReviewTempo(float RateMultiplier);
	void ClearReviewTempoTimers();
	void UpdatePreviewStep();
	const FRogue10mSkillReviewCue* FindRangeLaunch() const;
	void BuildAttackRange();
	TArray<FVector> MakeAttackFootprint(int32 PulseIndex) const;
	void ScheduleRangePulse(int32 PulseIndex);
	void ShowRangePulse(int32 PulseIndex);
	void EndRangePulse();
	void PlayCue(int32 CueIndex);
	void EndCue(int32 CueIndex);
	void CreateDefender();
	void ResetDefender(bool bStopPresentation, float BlendOutSeconds);
	void PlayDefenderReaction();

	TArray<FTimerHandle> CueStartTimers;
	TArray<FTimerHandle> CueEndTimers;
	TArray<FTimerHandle> ReviewTempoTimers;
	TArray<FRogue10mReviewTempoChange> ReviewTempoChanges;
	FTimerHandle MotionStartTimer;
	FTimerHandle PreviewStepTimer;
	FTimerHandle RangePulseTimer;
	FTimerHandle RangePulseEndTimer;
	TArray<double> RangePulseDelays;
	TArray<FVector> RangeFootprint;
	FVector StageMeshOrigin = FVector::ZeroVector;
	FVector PreviewStartLocation = FVector::ZeroVector;
	FVector PreviewStepOffset = FVector::ZeroVector;
	double PreviewStepDuration = 0.0;
	float ChargeLeadIn = 0.0f;
	int32 DefenderCyclePulse = 0;
	bool bReviewRangeVisible = true;

	UPROPERTY(Transient)
	TObjectPtr<UAnimSequenceBase> AdditivePlaybackAsset;

	UPROPERTY(Transient)
	TObjectPtr<URogue10mMeleeVfxComponent> RangeVfx;

	UPROPERTY(Transient)
	TArray<TObjectPtr<UNiagaraComponent>> PreviousBeatEffects;
};

#pragma once

#include "CoreMinimal.h"
#include "Engine/TimerHandle.h"
#include "GameFramework/Actor.h"
#include "Rogue10mVFXReviewStation.generated.h"

class UAnimSequenceBase;
class UNiagaraComponent;
class UNiagaraSystem;
class USkeletalMesh;
class USkeletalMeshComponent;

UCLASS(NotBlueprintable)
class ROGUE10M_API ARogue10mVFXReviewStation : public AActor
{
	GENERATED_BODY()

public:
	ARogue10mVFXReviewStation();

protected:
	virtual void OnConstruction(const FTransform& Transform) override;
	virtual void BeginPlay() override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void StartCycle();
	virtual void PlayPreviewAnimation();
	virtual bool ShouldLoopAutomatically() const { return true; }

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="VFX Review")
	TObjectPtr<UNiagaraComponent> EffectComponent;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="VFX Review")
	TObjectPtr<USkeletalMeshComponent> PreviewMeshComponent;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review")
	TObjectPtr<UNiagaraSystem> EffectSystem;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review")
	TObjectPtr<USkeletalMesh> PreviewMesh;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review")
	TObjectPtr<UAnimSequenceBase> PreviewAnimation;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review")
	FName EffectSocket = NAME_None;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review")
	FVector EffectOffset = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review")
	FRotator EffectRotation = FRotator::ZeroRotator;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review")
	FVector EffectScale = FVector::OneVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review", meta=(ClampMin="0.0", Units="s"))
	float EffectDelay = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review", meta=(ClampMin="0.1", Units="s"))
	float CycleInterval = 4.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review", meta=(ClampMin="0.0", Units="s"))
	float InitialDelay = 0.0f;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="VFX Review", meta=(ClampMin="0.01"))
	float AnimationPlayRate = 1.0f;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="VFX Review")
	int32 ActivationCount = 0;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="VFX Review")
	float LastCycleStartTime = 0.0f;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="VFX Review")
	float LastActivationTime = 0.0f;

private:
	bool HasCompatibleAnimation() const;
	void PlayEffect();

	FTimerHandle CycleTimer;
	FTimerHandle EffectTimer;
};

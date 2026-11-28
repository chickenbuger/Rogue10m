#pragma once

#include "Rogue10mSkillReviewStation.h"
#include "Rogue10mKnuckleComboReviewStation.generated.h"

class APlayerController;
class UCameraComponent;

USTRUCT(BlueprintType)
struct ROGUE10M_API FRogue10mKnuckleReviewShot
{
	GENERATED_BODY()

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FVector Eye = FVector::ZeroVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review")
	FVector Aim = FVector::ForwardVector;

	UPROPERTY(EditAnywhere, BlueprintReadOnly, Category="Skill Review", meta=(ClampMin="20.0", ClampMax="100.0"))
	float FieldOfView = 49.0f;
};

UCLASS(NotBlueprintable)
class ROGUE10M_API ARogue10mKnuckleComboReviewStation final : public ARogue10mSkillReviewStation
{
	GENERATED_BODY()

public:
	ARogue10mKnuckleComboReviewStation();
	virtual void EnableInput(APlayerController* PlayerController) override;
	virtual void CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult) override;
	virtual void BecomeViewTarget(APlayerController* PC) override;
	virtual void EndViewTarget(APlayerController* PC) override;

	UFUNCTION(BlueprintCallable, Category="Skill Review")
	void ToggleKnuckleReviewCamera();

	/** The camera-local Flurry treatment, with grade in X and lens in Y. */
	UFUNCTION(BlueprintPure, Category="Skill Review|Combo")
	FVector2D GetFlurryCameraWeights() const;

protected:
	virtual bool ShouldLoopAutomatically() const override { return false; }
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

	UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category="Skill Review|Combo")
	TArray<TObjectPtr<ARogue10mSkillReviewStation>> ComboSources;

	UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category="Skill Review|Combo")
	TArray<FRogue10mKnuckleReviewShot> ShotViews;

	UPROPERTY(EditInstanceOnly, BlueprintReadOnly, Category="Skill Review|Combo")
	TObjectPtr<UAnimSequence> OpeningGatherAnimation;

	UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category="Skill Review|Combo")
	TObjectPtr<UCameraComponent> ReviewCamera;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review|Combo")
	int32 ActiveBeatIndex = INDEX_NONE;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review|Combo")
	int32 ComboStartCount = 0;

	UPROPERTY(Transient, VisibleInstanceOnly, BlueprintReadOnly, Category="Skill Review|Combo")
	double BeatStartTime = -1.0;

	/** Entries this review added to its local viewer's actor mask. */
	UPROPERTY(Transient, VisibleInstanceOnly, Category="Skill Review|Combo")
	TArray<TWeakObjectPtr<AActor>> FocusHiddenActors;

private:
	void OnReviewKeyPressed();
	void OnReviewKeyReleased();
	void OnRangeKeyPressed();
	void OnRangeKeyReleased();
	void BeginBeat(int32 Index);
	void AdvanceBeat();
	void LeaveReviewCamera();
	bool TryGetFlurryCameraTiming(double& SinceFifthImpact, double& SinceFinalImpact) const;
	void RestoreReviewNameplate();
	void RestoreReviewBackdrop(APlayerController* PC);

	TWeakObjectPtr<APlayerController> Viewer;
	TWeakObjectPtr<AActor> PreviousViewTarget;
	TOptional<FVector> ReviewNameplateRestLocation;
	FTimerHandle NextBeatTimer;
	double FifthImpactDelay = -1.0;
	double FinalImpactDelay = -1.0;
	bool bCameraInputBound = false;
	bool bReviewKeyHeld = false;
	bool bRangeKeyHeld = false;
};

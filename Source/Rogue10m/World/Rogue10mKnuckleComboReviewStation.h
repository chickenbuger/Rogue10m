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

	UFUNCTION(BlueprintCallable, Category="Skill Review")
	void ToggleKnuckleReviewCamera();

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

private:
	void OnReviewKeyPressed();
	void OnReviewKeyReleased();
	void OnRangeKeyPressed();
	void OnRangeKeyReleased();
	void BeginBeat(int32 Index);
	void AdvanceBeat();
	void LeaveReviewCamera();

	TWeakObjectPtr<APlayerController> Viewer;
	TWeakObjectPtr<AActor> PreviousViewTarget;
	FTimerHandle NextBeatTimer;
	bool bCameraInputBound = false;
	bool bReviewKeyHeld = false;
	bool bRangeKeyHeld = false;
};

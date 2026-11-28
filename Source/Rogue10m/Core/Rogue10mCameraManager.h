// Copyright Epic Games, Inc. All Rights Reserved.

#pragma once

#include "CoreMinimal.h"
#include "Camera/PlayerCameraManager.h"
#include "Rogue10mCameraManager.generated.h"

class ARogue10mCharacter;
class URogue10mFirstPersonPresentationComponent;

/** View limits and cosmetic motion applied after the base camera calculation. */
UCLASS()
class ARogue10mCameraManager : public APlayerCameraManager
{
	GENERATED_BODY()

public:
	ARogue10mCameraManager();
	void PlayKnuckleImpact(ARogue10mCharacter* ExpectedPawn, float PeakFov, float PeakRoll);
	virtual void UpdateCamera(float DeltaTime) override;

#if !UE_BUILD_SHIPPING
	bool GetKnuckleAuditBaseView(FMinimalViewInfo& Out) const;
#endif

	/** Full body can be inspected by looking almost straight down. */
	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|First Person", meta=(ClampMin="-89", ClampMax="-70", Units="deg"))
	float FullBodyViewPitchMin = -85.0f;

protected:
	virtual void LimitViewPitch(FRotator& ViewRotation, float InViewPitchMin, float InViewPitchMax) override;
	virtual void ApplyCameraModifiers(float DeltaTime, FMinimalViewInfo& InOutPOV) override;

private:
	bool CanPlayKnuckleImpact(const ARogue10mCharacter& Character) const;
	void ApplyKnuckleImpact(FMinimalViewInfo& InOutPOV);

	TWeakObjectPtr<URogue10mFirstPersonPresentationComponent> LastFistPresentation;
	TWeakObjectPtr<ARogue10mCharacter> KnuckleImpactPawn;
	double KnuckleImpactStartedAt = 0.0;
	float KnuckleImpactFov = 0.0f;
	float KnuckleImpactRoll = 0.0f;

#if !UE_BUILD_SHIPPING
	FMinimalViewInfo KnuckleAuditBaseView;
	TWeakObjectPtr<ARogue10mCharacter> KnuckleAuditPawn;
	double KnuckleAuditWorldTime = -1.0;
	uint64 KnuckleAuditFrame = 0;
#endif
};

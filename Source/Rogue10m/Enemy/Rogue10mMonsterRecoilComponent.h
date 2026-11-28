#pragma once

#include "Components/ActorComponent.h"
#include "Rogue10mMonsterRecoilComponent.generated.h"

class UPoseableMeshComponent;
class USkeletalMeshComponent;
struct FPoseSnapshot;

/** Short torso recoil on a render-only copy of the live monster pose. */
UCLASS(Transient)
class ROGUE10M_API URogue10mMonsterRecoilComponent final : public UActorComponent
{
	GENERATED_BODY()

public:
	static constexpr float MaxPeakDegrees = 32.0f;
	URogue10mMonsterRecoilComponent();
	bool PlayRecoil(const FVector& DamageDirection, float PeakDegrees);
	bool CaptureVisiblePose(FPoseSnapshot& Pose) const;
	void StopRecoil();

#if !UE_BUILD_SHIPPING
	UPoseableMeshComponent* GetPresentationMesh() const { return PresentationMesh; }
	float GetCurrentRecoilDegrees() const { return CurrentRecoilDegrees; }
	int32 GetRecoilCount() const { return RecoilCount; }
	double GetLastRecoilTime() const { return LastRecoilTime; }
#endif

protected:
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;

private:
	bool PreparePresentation(USkeletalMeshComponent& Source);
	bool ApplyPresentationPose(USkeletalMeshComponent& Source, const FVector& Impulse);
	FVector EvaluateImpulse(double Now) const;

	UPROPERTY(Transient)
	TObjectPtr<UPoseableMeshComponent> PresentationMesh;

	TWeakObjectPtr<USkeletalMeshComponent> SourceMesh;
	FVector InitialImpulse = FVector::ZeroVector;
	FVector PeakImpulse = FVector::ZeroVector;
	double LastRecoilTime = -1.0;
	int32 LowerSpineIndex = INDEX_NONE;
	int32 UpperSpineIndex = INDEX_NONE;
	uint8 PreviousAnimationTickMode = 0;
	bool bPresenting = false;
#if !UE_BUILD_SHIPPING
	float CurrentRecoilDegrees = 0.0f;
	int32 RecoilCount = 0;
#endif
};

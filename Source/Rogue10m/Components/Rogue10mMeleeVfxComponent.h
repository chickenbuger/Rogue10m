#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Rogue10mMeleeVfxComponent.generated.h"

class UAnimInstance;
class UAnimMontage;
class UInstancedStaticMeshComponent;
class UMaterialInterface;
class UNiagaraComponent;
class UNiagaraSystem;
class UPointLightComponent;
class UProceduralMeshComponent;
class URogue10mAttackSkillData;
class USkeletalMeshComponent;
class UStaticMesh;
class UStaticMeshComponent;

enum class ERogue10mHandGatherStyle : uint8
{
	Standard,
	Opening,
	Finisher
};
enum class ERogue10mGroundDebrisStyle : uint8;

/** Short, world-space presentation of melee motion, query range and confirmed impact. */
UCLASS(ClassGroup=(Rogue10m))
class ROGUE10M_API URogue10mMeleeVfxComponent final : public UActorComponent
{
	GENERATED_BODY()

public:
	URogue10mMeleeVfxComponent();

	void BeginTrail(uint32 ExecutionId, UAnimInstance* AnimInstance, UAnimMontage* Montage, int32 MontageInstanceId,
		USkeletalMeshComponent* BodyMesh, UStaticMeshComponent* BladeMesh, FName PrimarySocket, FName SecondarySocket,
		int32 Tier, bool bSword, float SecondsToFirstContact, bool bReducedOverlay);
	/** Stop sampling the execution (or all executions when ID is zero), retaining the short fade. */
	void EndTrail(uint32 ExecutionId);
	void ShowRange(const TArray<FVector>& WorldPolyline, int32 Tier, bool bSword,
		bool bEmphasized = false, float DurationOverride = 0.0f, uint32 ExecutionId = 0);
	/** Draw the fixed footprint of a review station without starting the cue tick. */
	void SetReviewRange(const TArray<FVector>& WorldPolyline, bool bProjectile, const FVector& Direction);
	void SetReviewRangeVisible(bool bVisible);
	void ShowReviewRangePulse(const TArray<FVector>& WorldPolyline);
	void HideReviewRangePulse();
	void ShowImpact(const FVector& WorldPoint, const FVector& SurfaceNormal, int32 Tier, bool bSword, bool bReducedOverlay);
	void ShowGroundWake(const FVector& Origin, const FVector& Forward, double FeetZ, double AttackReachCm);
	void ShowGroundDebris(const FVector& Contact, const FVector& AttackForward, double FallbackFeetZ, ERogue10mGroundDebrisStyle Style);
	static ERogue10mHandGatherStyle GetFinalHandGatherStyle(const URogue10mAttackSkillData& Skill);
	void ShowHandGather(USkeletalMeshComponent* Mesh, double SecondsToContact, uint32 ExecutionId = 0,
		ERogue10mHandGatherStyle Style = ERogue10mHandGatherStyle::Standard, double TimeScale = 1.0);
	void EndHandGather(uint32 ExecutionId);
	void ShowFinisherReleaseLight(const FVector& Origin, const FVector& Forward);
	void ClearFinisherLight();

	UFUNCTION(BlueprintPure, Category="Rogue10m|Visual")
	int32 GetActiveGroundHazeCount() const;

#if !UE_BUILD_SHIPPING
	int32 GetActiveImpactCount() const;
	int32 GetActiveRangeCount() const;
	int32 GetTrailSampleCount() const;
	TOptional<FVector> GetLastImpactPoint(double EarliestTime = -1.0) const;
	const TArray<FVector>* GetLastRangeOutline(double EarliestTime = -1.0) const;
	int32 GetLastPresentationTier() const;
	int32 GetActiveGroundDebrisCount() const { return GroundFragments.Num(); }
	int32 GetGroundDebrisSpawnCount() const { return GroundDebrisSpawnCount; }
	double GetLastGroundDebrisSpawnTime() const { return LastGroundDebrisSpawnTime; }
	TArray<FVector> GetGroundHazeAnchorPoints() const;
	TArray<TArray<FVector>> GetGroundWakeFilamentPaths() const;
#endif

protected:
	virtual void TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction) override;
	virtual void EndPlay(const EEndPlayReason::Type EndPlayReason) override;

private:
	struct FTrailSample
	{
		FVector Base = FVector::ZeroVector;
		FVector Tip = FVector::ZeroVector;
		double Time = 0.0;
		bool bConnect = false;
	};

	struct FTrailTrack
	{
		TArray<FTrailSample> Samples;
		TOptional<FTrailSample> Previous;
	};

	struct FTrail
	{
		TWeakObjectPtr<UAnimInstance> Animation;
		TWeakObjectPtr<UAnimMontage> Montage;
		TWeakObjectPtr<USkeletalMeshComponent> Body;
		TWeakObjectPtr<UStaticMeshComponent> Blade;
		FName PrimarySocket;
		FName SecondarySocket;
		FTrailTrack Primary;
		FTrailTrack Secondary;
		double CaptureAfter = 0.0;
		uint32 ExecutionId = 0;
		int32 MontageInstanceId = INDEX_NONE;
		int32 Tier = 0;
		bool bSword = false;
		bool bTracking = true;
		bool bReducedOverlay = false;
	};

	struct FRangeCue
	{
		TArray<FVector> Outline;
		double Time = 0.0;
		double Duration = 0.0;
		int32 Tier = 0;
		bool bSword = false;
		bool bEmphasized = false;
		uint32 ExecutionId = 0;
	};

	struct FImpactCue
	{
		FVector Point = FVector::ZeroVector;
		FVector Normal = FVector::ZeroVector;
		double Time = 0.0;
		int32 Tier = 0;
		bool bSword = false;
		bool bReducedOverlay = false;
	};

	struct FGroundWakeBranch
	{
		TArray<FVector, TInlineAllocator<9>> Path;
		int32 RootIndex = 0;
		float Strength = 0.0f;
		bool bMajor = false;
	};

	struct FGroundScorchEdges
	{
		FVector Left;
		FVector Right;
	};

	struct FGroundWakeFilament
	{
		TArray<FVector, TInlineAllocator<5>> Path;
		double StartAge = 0.0;
		double EndAge = 0.0;
		float Strength = 0.0f;
	};

	struct FGroundHazeAnchor
	{
		FVector Position;
		FVector Scale;
		double Delay = 0.0;
		TWeakObjectPtr<UNiagaraComponent> Component;
		bool bStarted = false;
	};

	struct FGroundWake
	{
		TArray<FVector> Path;
		TArray<FGroundWakeBranch> Branches;
		TArray<FGroundWakeFilament> Filaments;
		TArray<FGroundScorchEdges> ScorchEdges;
		TArray<FGroundHazeAnchor, TInlineAllocator<5>> HazeAnchors;
		FVector Direction = FVector::ZeroVector;
		double Time = 0.0;
	};

	struct FGroundFragment
	{
		FVector Start = FVector::ZeroVector;
		FVector Landing = FVector::ZeroVector;
		FVector SpinAxis = FVector::UpVector;
		FQuat StartRotation = FQuat::Identity;
		double SpawnTime = 0.0;
		double FlightTime = 0.0;
		double Apex = 0.0;
		double Spin = 0.0;
		double Scale = 1.0;
	};

	struct FFinisherReleaseLight
	{
		FVector Origin;
		FVector Direction;
		double StartTime;
	};

	bool EnsureMesh();
	bool EnsureGroundDebrisMesh();
	bool EnsureFinisherLight();
	void SetFinisherLight(const FVector& Location, const FLinearColor& Color, float Intensity, float Radius);
	void HideFinisherLight();
	void UpdateFinisherLight(double Now);
	void SampleTrails(double Now);
	static void AddTrailSample(FTrailTrack& Track, FTrailSample Sample, double MinimumSpeed);
	void DrawCues(double Now);
	void DrawGroundWakes(double Now, const FVector& Origin);
	static void PlanGroundHaze(FGroundWake& Wake, const FVector& Origin, const FVector& Side, double Spread, double ForwardLimit);
	void StartGroundHaze(FGroundWake& Wake, double Age);
	static void StopGroundHaze(const FGroundWake& Wake);
	void DrawGroundDebris(double Now);

	UPROPERTY(EditDefaultsOnly, Category="Rogue10m|Visual")
	TObjectPtr<UMaterialInterface> CueMaterial;

	UPROPERTY(EditDefaultsOnly, Category="Rogue10m|Visual")
	TObjectPtr<UMaterialInterface> GroundScorchMaterial;

	UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category="Rogue10m|Visual", meta=(AllowPrivateAccess="true"))
	TObjectPtr<UNiagaraSystem> GroundHazeSystem;

	UPROPERTY(EditDefaultsOnly, Category="Rogue10m|Visual")
	TObjectPtr<UStaticMesh> GroundDebrisMesh;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> CueMesh;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> ReviewRangeMesh;

	UPROPERTY(Transient)
	TObjectPtr<UProceduralMeshComponent> GroundScorchMesh;

	UPROPERTY(Transient)
	TObjectPtr<UInstancedStaticMeshComponent> GroundDebrisInstances;

	UPROPERTY(Transient)
	TObjectPtr<UPointLightComponent> FinisherLight;

	TArray<FTrail> Trails;
	TArray<FRangeCue> Ranges;
	TArray<FImpactCue> Impacts;
	TArray<FGroundWake> GroundWakes;
	TArray<FGroundFragment> GroundFragments;
	TArray<FTransform> GroundDebrisTransforms;
	TWeakObjectPtr<USkeletalMeshComponent> GatheringHands;
	double GatherStart = 0.0;
	double GatherEnd = 0.0;
	double GatherTimeScale = 1.0;
	ERogue10mHandGatherStyle GatherStyle = ERogue10mHandGatherStyle::Standard;
	uint32 GatheringExecutionId = 0;
	TOptional<FFinisherReleaseLight> FinisherReleaseLight;
	bool bFinisherChargeLightArmed = false;
#if !UE_BUILD_SHIPPING
	int32 GroundDebrisSpawnCount = 0;
	double LastGroundDebrisSpawnTime = -1.0;
#endif
};

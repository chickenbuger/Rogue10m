#include "Rogue10mMonsterRecoilComponent.h"

#include "Animation/PoseSnapshot.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "ReferenceSkeleton.h"
#include "Rogue10mBasicMonster.h"

namespace
{
constexpr double PeakAge = 0.045;
constexpr double RecoveryAge = 0.225;

void RotateSpine(TArray<FTransform>& LocalPose, const FReferenceSkeleton& Skeleton, int32 Index,
	const FVector& AxisInMeshSpace, double Degrees)
{
	FQuat ParentRotation = FQuat::Identity;
	for (int32 Parent = Skeleton.GetParentIndex(Index); Parent != INDEX_NONE; Parent = Skeleton.GetParentIndex(Parent))
	{
		ParentRotation = LocalPose[Parent].GetRotation() * ParentRotation;
	}
	const FVector AxisInParentSpace = ParentRotation.UnrotateVector(AxisInMeshSpace);
	const FQuat Delta(AxisInParentSpace, FMath::DegreesToRadians(Degrees));
	FTransform& Bone = LocalPose[Index];
	Bone.SetRotation((Delta * Bone.GetRotation()).GetNormalized());
}
}

URogue10mMonsterRecoilComponent::URogue10mMonsterRecoilComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;
}

bool URogue10mMonsterRecoilComponent::PreparePresentation(USkeletalMeshComponent& Source)
{
	USkeletalMesh* Asset = Source.GetSkeletalMeshAsset();
	if (!Asset || Source.GetBoneSpaceTransformsView().Num() != Asset->GetRefSkeleton().GetNum())
	{
		return false;
	}
	if (PresentationMesh && PresentationMesh->IsRegistered()
		&& SourceMesh.Get() == &Source && PresentationMesh->GetSkinnedAsset() == Asset)
	{
		return true;
	}

	StopRecoil();
	const FReferenceSkeleton& Skeleton = Asset->GetRefSkeleton();
	const int32 LowerIndex = Skeleton.FindBoneIndex(TEXT("spine_02"));
	const int32 ChestIndex = Skeleton.FindBoneIndex(TEXT("spine_04"));
	const int32 UpperIndex = ChestIndex != INDEX_NONE ? ChestIndex : Skeleton.FindBoneIndex(TEXT("spine_03"));
	if (LowerIndex == INDEX_NONE || UpperIndex == INDEX_NONE)
	{
		return false;
	}
	int32 Parent = Skeleton.GetParentIndex(UpperIndex);
	while (Parent != INDEX_NONE && Parent != LowerIndex)
	{
		Parent = Skeleton.GetParentIndex(Parent);
	}
	if (Parent != LowerIndex)
	{
		return false;
	}

	if (!PresentationMesh)
	{
		PresentationMesh = NewObject<UPoseableMeshComponent>(GetOwner(), NAME_None, RF_Transient);
		PresentationMesh->PrimaryComponentTick.bStartWithTickEnabled = false;
		PresentationMesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		PresentationMesh->SetGenerateOverlapEvents(false);
		PresentationMesh->SetCanEverAffectNavigation(false);
		PresentationMesh->SetVisibility(false);
	}
	PresentationMesh->AttachToComponent(&Source, FAttachmentTransformRules::SnapToTargetIncludingScale);
	PresentationMesh->SetSkinnedAssetAndUpdate(Asset);
	if (!PresentationMesh->IsRegistered())
	{
		PresentationMesh->RegisterComponent();
	}
	LowerSpineIndex = LowerIndex;
	UpperSpineIndex = UpperIndex;
	SourceMesh = &Source;
	return PresentationMesh->IsRegistered();
}

bool URogue10mMonsterRecoilComponent::PlayRecoil(const FVector& DamageDirection, float PeakDegrees)
{
	ARogue10mBasicMonster* Monster = Cast<ARogue10mBasicMonster>(GetOwner());
	UWorld* World = GetWorld();
	USkeletalMeshComponent* Source = Monster ? Monster->GetMesh() : nullptr;
	const FVector Direction = DamageDirection.GetSafeNormal2D();
	if (!World || World->GetNetMode() == NM_DedicatedServer || !Monster || Monster->IsDead()
		|| !Source || !Source->IsRegistered() || Source->bHiddenInGame || (!bPresenting && !Source->IsVisible())
		|| Direction.ContainsNaN() || Direction.IsNearlyZero() || !FMath::IsFinite(PeakDegrees) || PeakDegrees <= 0.0f
		|| !PreparePresentation(*Source) || (!bPresenting && !Source->IsVisible()))
	{
		return false;
	}

	const double Now = World->GetTimeSeconds();
	const FVector NewImpulse = Direction * FMath::Min(PeakDegrees, MaxPeakDegrees);
	InitialImpulse = bPresenting ? EvaluateImpulse(Now) : NewImpulse * 0.35;
	PeakImpulse = NewImpulse;
	LastRecoilTime = Now;
	if (!bPresenting)
	{
		// Copy live material overrides at activation. The original component remains the collision and animation source.
		for (int32 Index = 0; Index < Source->GetNumMaterials(); ++Index)
		{
			PresentationMesh->SetMaterial(Index, Source->GetMaterial(Index));
		}
		PresentationMesh->SetCastShadow(Source->CastShadow);
		PresentationMesh->SetReceivesDecals(Source->bReceivesDecals);
		PresentationMesh->SetRenderCustomDepth(Source->bRenderCustomDepth);
		PresentationMesh->SetCustomDepthStencilValue(Source->CustomDepthStencilValue);
		if (!ApplyPresentationPose(*Source, InitialImpulse))
		{
			return false;
		}
		PreviousAnimationTickMode = static_cast<uint8>(Source->VisibilityBasedAnimTickOption);
		Source->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
		Source->SetVisibility(false, false);
		PresentationMesh->SetVisibility(true, false);
		PresentationMesh->SetComponentTickEnabled(true);
		bPresenting = true;
		SetComponentTickEnabled(true);
	}
#if !UE_BUILD_SHIPPING
	++RecoilCount;
#endif
	return true;
}

bool URogue10mMonsterRecoilComponent::CaptureVisiblePose(FPoseSnapshot& Pose) const
{
	const USkeletalMeshComponent* Source = SourceMesh.Get();
	const USkeletalMesh* Asset = Source ? Source->GetSkeletalMeshAsset() : nullptr;
	if (!bPresenting || !PresentationMesh || !PresentationMesh->IsRegistered() || !PresentationMesh->IsVisible()
		|| !Asset || PresentationMesh->GetSkinnedAsset() != Asset)
	{
		return false;
	}
	const FReferenceSkeleton& Skeleton = Asset->GetRefSkeleton();
	if (Skeleton.GetNum() <= 0 || PresentationMesh->BoneSpaceTransforms.Num() != Skeleton.GetNum())
	{
		return false;
	}
	Pose.SkeletalMeshName = Asset->GetFName();
	Pose.LocalTransforms = PresentationMesh->BoneSpaceTransforms;
	Pose.BoneNames.Reset(Skeleton.GetNum());
	for (int32 Bone = 0; Bone < Skeleton.GetNum(); ++Bone)
	{
		Pose.BoneNames.Add(Skeleton.GetBoneName(Bone));
	}
	Pose.bIsValid = true;
	return true;
}

FVector URogue10mMonsterRecoilComponent::EvaluateImpulse(double Now) const
{
	const double Age = Now - LastRecoilTime;
	const double Rise = FMath::SmoothStep(0.0, PeakAge, Age);
	const double Fall = 1.0 - FMath::SmoothStep(PeakAge, RecoveryAge, Age);
	return FMath::Lerp(InitialImpulse, PeakImpulse, Rise) * Fall;
}

bool URogue10mMonsterRecoilComponent::ApplyPresentationPose(USkeletalMeshComponent& Source, const FVector& Impulse)
{
	const USkeletalMesh* Asset = Source.GetSkeletalMeshAsset();
	if (!PresentationMesh || !PresentationMesh->IsRegistered() || !Asset || Asset != PresentationMesh->GetSkinnedAsset())
	{
		return false;
	}
	const FReferenceSkeleton& Skeleton = Asset->GetRefSkeleton();
	const TArrayView<const FTransform> SourcePose = Source.GetBoneSpaceTransformsView();
	if (SourcePose.Num() != Skeleton.GetNum())
	{
		return false;
	}
	TArray<FTransform>& LocalPose = PresentationMesh->BoneSpaceTransforms;
	LocalPose.Reset(SourcePose.Num());
	LocalPose.Append(SourcePose.GetData(), SourcePose.Num());

	const FVector WorldAxis = FVector::CrossProduct(FVector::UpVector, Impulse.GetSafeNormal());
	const FVector MeshAxis = Source.GetComponentTransform().InverseTransformVectorNoScale(WorldAxis).GetSafeNormal();
	const double Degrees = Impulse.Size();
	if (!MeshAxis.IsNearlyZero() && Degrees > UE_SMALL_NUMBER)
	{
		RotateSpine(LocalPose, Skeleton, LowerSpineIndex, MeshAxis, Degrees * 0.66);
		RotateSpine(LocalPose, Skeleton, UpperSpineIndex, MeshAxis, Degrees * 0.34);
	}
	PresentationMesh->RefreshBoneTransforms();
#if !UE_BUILD_SHIPPING
	CurrentRecoilDegrees = static_cast<float>(Degrees);
#endif
	return true;
}

void URogue10mMonsterRecoilComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	const auto* Monster = Cast<ARogue10mBasicMonster>(GetOwner());
	const UWorld* World = GetWorld();
	USkeletalMeshComponent* Source = SourceMesh.Get();
	if (!bPresenting || !World || !Monster || Monster->IsDead() || !Source || !Source->IsRegistered()
		|| Source->bHiddenInGame || Source->IsVisible() || Monster->GetMesh() != Source
		|| World->GetTimeSeconds() - LastRecoilTime >= RecoveryAge
		|| !ApplyPresentationPose(*Source, EvaluateImpulse(World->GetTimeSeconds())))
	{
		StopRecoil();
	}
}

void URogue10mMonsterRecoilComponent::StopRecoil()
{
	if (bPresenting)
	{
		if (PresentationMesh)
		{
			PresentationMesh->SetVisibility(false, false);
			PresentationMesh->SetComponentTickEnabled(false);
		}
		if (USkeletalMeshComponent* Source = SourceMesh.Get())
		{
			Source->VisibilityBasedAnimTickOption = static_cast<EVisibilityBasedAnimTickOption>(PreviousAnimationTickMode);
			Source->SetVisibility(true, false);
		}
		bPresenting = false;
	}
#if !UE_BUILD_SHIPPING
	CurrentRecoilDegrees = 0.0f;
#endif
	SetComponentTickEnabled(false);
}

void URogue10mMonsterRecoilComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	StopRecoil();
	if (PresentationMesh)
	{
		PresentationMesh->DestroyComponent();
		PresentationMesh = nullptr;
	}
	Super::EndPlay(EndPlayReason);
}

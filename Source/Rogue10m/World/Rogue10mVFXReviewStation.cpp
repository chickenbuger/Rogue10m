#include "Rogue10mVFXReviewStation.h"

#include "Animation/AnimSequenceBase.h"
#include "Animation/AnimSingleNodeInstance.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Rogue10m.h"
#include "TimerManager.h"

ARogue10mVFXReviewStation::ARogue10mVFXReviewStation()
{
	PrimaryActorTick.bCanEverTick = false;
	SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("SceneRoot")));

	PreviewMeshComponent = CreateDefaultSubobject<USkeletalMeshComponent>(TEXT("PreviewMesh"));
	PreviewMeshComponent->SetupAttachment(GetRootComponent());
	PreviewMeshComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	PreviewMeshComponent->SetGenerateOverlapEvents(false);

	EffectComponent = CreateDefaultSubobject<UNiagaraComponent>(TEXT("Effect"));
	EffectComponent->SetupAttachment(GetRootComponent());
	EffectComponent->SetAutoActivate(false);
	EffectComponent->SetAutoDestroy(false);
}

void ARogue10mVFXReviewStation::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	PreviewMeshComponent->SetSkeletalMeshAsset(PreviewMesh);
}

void ARogue10mVFXReviewStation::BeginPlay()
{
	Super::BeginPlay();
	PreviewMeshComponent->SetSkeletalMeshAsset(PreviewMesh);
	if (PreviewAnimation && !HasCompatibleAnimation())
	{
		UE_LOG(LogRogue10m, Warning, TEXT("%s: preview animation requires a mesh on the same skeleton."), *GetName());
	}
	if (!EffectSocket.IsNone() && PreviewMeshComponent->DoesSocketExist(EffectSocket))
	{
		EffectComponent->AttachToComponent(PreviewMeshComponent, FAttachmentTransformRules::SnapToTargetNotIncludingScale,
			EffectSocket);
	}
	else if (!EffectSocket.IsNone())
	{
		UE_LOG(LogRogue10m, Warning, TEXT("%s: preview effect socket %s is missing."), *GetName(), *EffectSocket.ToString());
	}
	EffectComponent->SetRelativeLocationAndRotation(EffectOffset, EffectRotation);
	EffectComponent->SetRelativeScale3D(EffectScale);
	EffectComponent->SetAsset(EffectSystem);

	if (!ShouldLoopAutomatically())
	{
		return;
	}
	const float Interval = FMath::Max3(0.1f, CycleInterval, EffectDelay + 0.1f);
	const float FirstDelay = InitialDelay > 0.0f ? InitialDelay : Interval;
	GetWorldTimerManager().SetTimer(CycleTimer, this, &ThisClass::StartCycle, Interval, true, FirstDelay);
	if (InitialDelay <= 0.0f)
	{
		StartCycle();
	}
}

void ARogue10mVFXReviewStation::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	GetWorldTimerManager().ClearTimer(CycleTimer);
	GetWorldTimerManager().ClearTimer(EffectTimer);
	Super::EndPlay(EndPlayReason);
}

bool ARogue10mVFXReviewStation::HasCompatibleAnimation() const
{
	return PreviewMesh && PreviewAnimation && PreviewMesh->GetSkeleton()
		&& PreviewMesh->GetSkeleton() == PreviewAnimation->GetSkeleton();
}

void ARogue10mVFXReviewStation::StartCycle()
{
	LastCycleStartTime = GetWorld()->GetTimeSeconds();
	if (HasCompatibleAnimation())
	{
		PlayPreviewAnimation();
	}
	if (EffectDelay > 0.0f)
	{
		GetWorldTimerManager().SetTimer(EffectTimer, this, &ThisClass::PlayEffect, EffectDelay, false);
	}
	else
	{
		PlayEffect();
	}
}

void ARogue10mVFXReviewStation::PlayPreviewAnimation()
{
	PreviewMeshComponent->PlayAnimation(PreviewAnimation, false);
	if (UAnimSingleNodeInstance* Instance = PreviewMeshComponent->GetSingleNodeInstance())
	{
		Instance->SetPlayRate(FMath::Max(0.01f, AnimationPlayRate));
	}
}

void ARogue10mVFXReviewStation::PlayEffect()
{
	if (EffectSystem)
	{
		EffectComponent->Activate(true);
		++ActivationCount;
		LastActivationTime = GetWorld()->GetTimeSeconds();
	}
}

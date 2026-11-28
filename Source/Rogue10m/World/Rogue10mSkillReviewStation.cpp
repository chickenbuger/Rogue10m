#include "Rogue10mSkillReviewStation.h"

#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstanceProxy.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Rogue10m.h"
#include "Rogue10mAttackSkillData.h"
#include "Rogue10mMeleeVfxComponent.h"
#include "Rogue10mMeleeVfxGeometry.h"
#include "Styling/CoreStyle.h"
#include "TimerManager.h"
#include "UObject/UObjectGlobals.h"
#include "Widgets/Layout/SBorder.h"
#include "Widgets/SBoxPanel.h"
#include "Widgets/Text/STextBlock.h"

namespace
{
// The preview mesh origin sits just above its platform, so a common plane keeps long outlines continuous.
constexpr double ReviewRangeLift = 0.5;

FText MakeReviewRangeLabel(const URogue10mAttackSkillData* Attack)
{
	if (!Attack || Attack->AttackRange <= 0.0f)
	{
		return FText::GetEmpty();
	}

	const FText Range = FText::AsNumber(Attack->AttackRange);
	switch (Attack->AttackShape)
	{
	case ERogue10mAttackShape::LinearBox:
		return FText::Format(NSLOCTEXT("SkillReview", "BaseBoxRange", "기본 판정 {0} × {1} cm"),
			Range, FText::AsNumber(2.0f * Attack->BoxHalfWidth));
	case ERogue10mAttackShape::Arc:
		return FText::Format(NSLOCTEXT("SkillReview", "BaseArcRange", "기본 판정 반경 {0} cm · {1}°"),
			Range, FText::AsNumber(FMath::Clamp(Attack->ArcAngleDegrees, 1.0f, 180.0f)));
	case ERogue10mAttackShape::Circle:
		return FText::Format(NSLOCTEXT("SkillReview", "BaseCircleRange", "기본 판정 반경 {0} cm · 중심 {1} cm"),
			Range, FText::AsNumber(Attack->CircleForwardOffset));
	default:
		return FText::GetEmpty();
	}
}

#if WITH_EDITOR
class FSkillReviewSingleNodeProxy final : public FAnimSingleNodeInstanceProxy
{
public:
	explicit FSkillReviewSingleNodeProxy(UAnimInstance* Instance)
		: FAnimSingleNodeInstanceProxy(Instance)
	{
		bCanProcessAdditiveAnimations = true;
	}
};

UAnimSequence* LoadReviewBasePose(const UAnimMontage& Montage)
{
	const TCHAR* Paths[] = {
		TEXT("/Game/Rogue10m/Animation/Combat/FighterStance/A_Fighter_CombatIdle.A_Fighter_CombatIdle"),
		TEXT("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle.MM_Idle"),
	};
	for (const TCHAR* Path : Paths)
	{
		UAnimSequence* Sequence = LoadObject<UAnimSequence>(nullptr, Path, nullptr, LOAD_NoWarn);
		if (Sequence && Sequence->GetSkeleton() == Montage.GetSkeleton() && !Sequence->IsValidAdditive())
		{
			return Sequence;
		}
	}
	return nullptr;
}
#endif
}

FAnimInstanceProxy* URogue10mSkillReviewAnimInstance::CreateAnimInstanceProxy()
{
#if WITH_EDITOR
	return new FSkillReviewSingleNodeProxy(this);
#else
	return Super::CreateAnimInstanceProxy();
#endif
}

ARogue10mSkillReviewStation::ARogue10mSkillReviewStation()
{
	PreviewMeshComponent->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPose;
	Nameplate = CreateDefaultSubobject<UWidgetComponent>(TEXT("SkillNameplate"));
	Nameplate->SetupAttachment(GetRootComponent());
	Nameplate->SetRelativeLocation(FVector(-184.0, 0.0, 56.0));
	Nameplate->SetRelativeRotation(FRotator(0.0, 180.0, 0.0));
	Nameplate->SetRelativeScale3D(FVector(0.5));
	Nameplate->SetDrawSize(FVector2D(480.0, 116.0));
	Nameplate->SetWidgetSpace(EWidgetSpace::World);
	Nameplate->SetBlendMode(EWidgetBlendMode::Transparent);
	Nameplate->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Nameplate->SetGenerateOverlapEvents(false);
	Nameplate->SetWindowFocusable(false);
	Nameplate->SetManuallyRedraw(true);
}

void ARogue10mSkillReviewStation::OnConstruction(const FTransform& Transform)
{
	Super::OnConstruction(Transform);
	RefreshNameplate();
}

void ARogue10mSkillReviewStation::BeginPlay()
{
	BuildPhaseComponents();
	PrepareAdditivePlayback();
	if (RangeAttackData && GetNetMode() != NM_DedicatedServer)
	{
		RangeVfx = NewObject<URogue10mMeleeVfxComponent>(this, NAME_None, RF_Transient);
		RangeVfx->RegisterComponent();
	}
	Super::BeginPlay();
	ShowAttackRange();
	RefreshNameplate();
}

void ARogue10mSkillReviewStation::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	FTimerManager& Timers = GetWorldTimerManager();
	Timers.ClearTimer(MotionStartTimer);
	for (FTimerHandle& Timer : CueStartTimers)
	{
		Timers.ClearTimer(Timer);
	}
	for (FTimerHandle& Timer : CueEndTimers)
	{
		Timers.ClearTimer(Timer);
	}
	Super::EndPlay(EndPlayReason);
}

void ARogue10mSkillReviewStation::RefreshNameplate()
{
	if (!FSlateApplication::IsInitialized() || SkillName.IsEmpty())
	{
		return;
	}

	const FText RangeText = MakeReviewRangeLabel(RangeAttackData);
	const bool bShowRange = !RangeText.IsEmpty();
	// Keep the card beside the footprint so the entire edge remains visible from the aisle.
	Nameplate->SetRelativeLocation(FVector(-184.0, bShowRange ? 154.0 : 0.0, 56.0));
	Nameplate->SetRelativeScale3D(FVector(bShowRange ? 0.45 : 0.5));
	Nameplate->SetDrawSize(FVector2D(480.0, bShowRange ? 140.0 : 116.0));

	Nameplate->SetSlateWidget(
		SNew(SBorder)
		.BorderImage(FCoreStyle::Get().GetBrush("WhiteBrush"))
		.BorderBackgroundColor(FLinearColor(0.012f, 0.023f, 0.036f, 0.94f))
		.Padding(FMargin(12.0f, 8.0f))
		.HAlign(HAlign_Center)
		.VAlign(VAlign_Center)
		[
			SNew(SVerticalBox)
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(STextBlock)
				.Text(SkillName)
				.Font(FCoreStyle::GetDefaultFontStyle(TEXT("Bold"), 38))
				.ColorAndOpacity(FLinearColor::White)
				.Justification(ETextJustify::Center)
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center).Padding(0.0f, 4.0f)
			[
				SNew(STextBlock)
				.Text(SkillSubtitle)
				.Font(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), 18))
				.ColorAndOpacity(FLinearColor(0.54f, 0.82f, 0.94f))
				.Justification(ETextJustify::Center)
			]
			+ SVerticalBox::Slot().AutoHeight().HAlign(HAlign_Center)
			[
				SNew(STextBlock)
				.Text(RangeText)
				.Font(FCoreStyle::GetDefaultFontStyle(TEXT("Regular"), 20))
				.ColorAndOpacity(FLinearColor(0.33f, 0.99f, 0.70f))
				.Visibility(bShowRange ? EVisibility::Visible : EVisibility::Collapsed)
			]
		]);
	Nameplate->RequestRedraw();
}

void ARogue10mSkillReviewStation::BuildPhaseComponents()
{
	PhaseComponents.SetNum(PhaseCues.Num());
	CueStartTimers.SetNum(PhaseCues.Num());
	CueEndTimers.SetNum(PhaseCues.Num());
	CueActivationCounts.SetNumZeroed(PhaseCues.Num());
	LastCueActivationTimes.Init(-1.0f, PhaseCues.Num());
	if (PreviewMeshComponent->GetSkeletalMeshAsset() != PreviewMesh)
	{
		PreviewMeshComponent->SetSkeletalMeshAsset(PreviewMesh);
	}
	for (int32 Index = 0; Index < PhaseCues.Num(); ++Index)
	{
		const FRogue10mSkillReviewCue& Cue = PhaseCues[Index];
		if (!Cue.System || !FMath::IsFinite(Cue.Delay))
		{
			continue;
		}
		ChargeLeadIn = FMath::Max(ChargeLeadIn, -Cue.Delay);
		UNiagaraComponent* PhaseComponent = NewObject<UNiagaraComponent>(this, NAME_None, RF_Transient);
		PhaseComponent->SetAutoActivate(false);
		PhaseComponent->SetAutoDestroy(false);
		if (!Cue.Socket.IsNone() && PreviewMeshComponent->DoesSocketExist(Cue.Socket))
		{
			PhaseComponent->SetupAttachment(PreviewMeshComponent, Cue.Socket);
		}
		else
		{
			PhaseComponent->SetupAttachment(GetRootComponent());
		}
		PhaseComponent->SetRelativeLocationAndRotation(Cue.Offset, Cue.Rotation);
		PhaseComponent->SetRelativeScale3D(Cue.Scale);
		PhaseComponent->SetAsset(Cue.System);
		PhaseComponent->SetCustomTimeDilation(FMath::Max(0.1f, Cue.TimeDilation));
		PhaseComponent->RegisterComponent();
		PhaseComponents[Index] = PhaseComponent;
	}
}

void ARogue10mSkillReviewStation::StartCycle()
{
	FTimerManager& Timers = GetWorldTimerManager();
	if (ChargeLeadIn > 0.0f)
	{
		Timers.SetTimer(MotionStartTimer, this, &ThisClass::BeginMotion, ChargeLeadIn, false);
	}
	else
	{
		BeginMotion();
	}

	for (int32 Index = 0; Index < PhaseComponents.Num(); ++Index)
	{
		if (!PhaseComponents[Index])
		{
			continue;
		}
		Timers.ClearTimer(CueStartTimers[Index]);
		Timers.ClearTimer(CueEndTimers[Index]);
		const float CueTime = ChargeLeadIn + PhaseCues[Index].Delay;
		if (CueTime > 0.0f)
		{
			Timers.SetTimer(CueStartTimers[Index],
				FTimerDelegate::CreateUObject(this, &ThisClass::PlayCue, Index), CueTime, false);
		}
		else
		{
			PlayCue(Index);
		}
	}
}

void ARogue10mSkillReviewStation::BeginMotion()
{
	if (RangeVfx && RangeAttackData && RangeAttackData->SkillTreeTier > 1)
	{
		if (const FRogue10mSkillReviewCue* Launch = FindRangeLaunch())
		{
			RangeVfx->ShowHandGather(PreviewMeshComponent, Launch->Delay);
		}
	}
	Super::StartCycle();
}

const FRogue10mSkillReviewCue* ARogue10mSkillReviewStation::FindRangeLaunch() const
{
	if (!RangeAttackData || !RangeAttackData->bEnableMeleeReadabilityVfx)
	{
		return nullptr;
	}
	return PhaseCues.FindByPredicate([this](const FRogue10mSkillReviewCue& Cue)
	{
		return Cue.Phase == TEXT("Launch") && Cue.System && Cue.System == RangeAttackData->ContactLaunchEffect
			&& FMath::IsFinite(Cue.Delay);
	});
}

void ARogue10mSkillReviewStation::ShowAttackRange()
{
	if (!RangeVfx || !RangeAttackData)
	{
		return;
	}

	// The review mannequin faces station-local -X independently of any Niagara cue.
	const FVector Feet = PreviewMeshComponent->GetComponentLocation() + FVector(0.0, 0.0, ReviewRangeLift);
	const FVector Forward = -GetActorForwardVector().GetSafeNormal2D();
	const auto Query = Rogue10m::MeleeVfx::ResolveMeleeQuery(*RangeAttackData, Feet, Forward,
		Forward.ToOrientationQuat(), 1.0f);
	if (!Query.IsSet())
	{
		return;
	}
	const auto Outline = Rogue10m::MeleeVfx::MakeRangeFootprint(RangeAttackData->AttackShape,
		Query->Center, Query->Rotation, Query->Shape.GetExtent(), Forward, RangeAttackData->ArcAngleDegrees);
	RangeVfx->SetReviewRange(Outline);
}

void ARogue10mSkillReviewStation::PrepareAdditivePlayback()
{
#if WITH_EDITOR
	if (!PreviewAnimation || !PreviewAnimation->IsValidAdditive())
	{
		return;
	}

	AdditivePlaybackAsset = PreviewAnimation;
	if (UAnimMontage* Montage = Cast<UAnimMontage>(PreviewAnimation))
	{
		UAnimSequence* Base = Montage->PreviewBasePose;
		if (!Base)
		{
			Base = LoadReviewBasePose(*Montage);
			if (Base)
			{
				UAnimMontage* PreviewCopy = DuplicateObject(Montage, this);
				PreviewCopy->SetFlags(RF_Transient);
				PreviewCopy->PreviewBasePose = Base;
				AdditivePlaybackAsset = PreviewCopy;
			}
		}
		if (Base)
		{
			UE_LOG(LogRogue10m, Display, TEXT("SkillReview additive %s uses base pose %s (%s)."),
				*Montage->GetName(), *Base->GetName(), AdditivePlaybackAsset == Montage ? TEXT("authored") : TEXT("preview fallback"));
		}
		else
		{
			UE_LOG(LogRogue10m, Warning, TEXT("SkillReview additive %s has no compatible preview base pose."), *Montage->GetName());
		}
	}
#endif
}

void ARogue10mSkillReviewStation::PlayPreviewAnimation()
{
#if WITH_EDITOR
	if (AdditivePlaybackAsset)
	{
		PreviewMeshComponent->SetAnimInstanceClass(URogue10mSkillReviewAnimInstance::StaticClass());
		if (UAnimSingleNodeInstance* Instance = PreviewMeshComponent->GetSingleNodeInstance())
		{
			Instance->SetAnimationAsset(AdditivePlaybackAsset, false, FMath::Max(0.01f, AnimationPlayRate));
			Instance->SetLooping(false);
			Instance->SetPlaying(true);
			return;
		}
	}
#endif
	Super::PlayPreviewAnimation();
}

void ARogue10mSkillReviewStation::PlayCue(int32 CueIndex)
{
	UNiagaraComponent* Effect = PhaseComponents[CueIndex];
	const FRogue10mSkillReviewCue& Cue = PhaseCues[CueIndex];
	Effect->Activate(true);
	const bool bShowFlurryAccents = RangeVfx && FindRangeLaunch()
		&& RangeAttackData->HitMode != ERogue10mAttackHitMode::Single && RangeAttackData->HitCount > 1;
	if (bShowFlurryAccents
		&& Cue.System == RangeAttackData->ContactLaunchEffect && CueIndex + 3 == PhaseCues.Num() - 1
		&& PhaseCues[CueIndex + 2].System == RangeAttackData->ContactLaunchEffect)
	{
		RangeVfx->ShowHandGather(PreviewMeshComponent, PhaseCues[CueIndex + 2].Delay - Cue.Delay);
	}
	if (bShowFlurryAccents
		&& CueIndex == PhaseCues.Num() - 1
		&& Cue.System == RangeAttackData->ImpactEffect)
	{
		const FVector Feet = PreviewMeshComponent->GetComponentLocation();
		RangeVfx->ShowGroundWake(Feet, Effect->GetForwardVector(), Feet.Z, RangeAttackData->AttackRange);
	}
	++CueActivationCount;
	++CueActivationCounts[CueIndex];
	LastCueActivationTimes[CueIndex] = GetWorld()->GetTimeSeconds();
	if (const float Duration = Cue.Duration; Duration > 0.0f)
	{
		GetWorldTimerManager().SetTimer(CueEndTimers[CueIndex],
			FTimerDelegate::CreateUObject(this, &ThisClass::EndCue, CueIndex), Duration, false);
	}
}

void ARogue10mSkillReviewStation::EndCue(int32 CueIndex)
{
	PhaseComponents[CueIndex]->Deactivate();
}

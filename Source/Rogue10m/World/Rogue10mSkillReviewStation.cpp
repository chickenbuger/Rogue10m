#include "Rogue10mSkillReviewStation.h"

#include "Animation/AnimMontage.h"
#include "Animation/AnimSequence.h"
#include "Animation/AnimSingleNodeInstanceProxy.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/World.h"
#include "Framework/Application/SlateApplication.h"
#include "NiagaraComponent.h"
#include "NiagaraSystem.h"
#include "Rogue10m.h"
#include "Rogue10mAdvanceTimeline.h"
#include "Rogue10mAttackSkillData.h"
#include "Rogue10mHumanoidAnimInstance.h"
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
constexpr float ReviewRangePulseHold = 0.16f;

double GetReviewStepDistance(const URogue10mAttackSkillData* Attack)
{
	if (Attack && Attack->AttackShape == ERogue10mAttackShape::LinearBox && Attack->HasGroundedComboStepParameters())
	{
		return Attack->GroundedComboStepDistance;
	}
	return 0.0;
}

double GetReviewAdvanceDistance(const URogue10mAttackSkillData& Attack)
{
	if (Attack.bAdvanceBeforeHit && Attack.AuthoredContactTimes.IsEmpty())
	{
		return Attack.AdvanceDistance;
	}
	return GetReviewStepDistance(&Attack);
}

int32 GetAttackPulseCount(const URogue10mAttackSkillData& Attack)
{
	return Attack.HitMode == ERogue10mAttackHitMode::Single ? 1 : FMath::Clamp(Attack.HitCount, 1, 64);
}

FText MakeReviewRangeLabel(const URogue10mAttackSkillData* Attack, double StepDistance)
{
	if (!Attack || Attack->AttackRange <= 0.0f)
	{
		return FText::GetEmpty();
	}

	const FText Range = FText::AsNumber(Attack->AttackRange);
	switch (Attack->AttackShape)
	{
	case ERogue10mAttackShape::LinearBox:
	{
		const FText Width = FText::AsNumber(2.0f * Attack->BoxHalfWidth);
		return StepDistance > 0.0 ? FText::Format(NSLOCTEXT("SkillReview", "SteppingBoxRange", "기본 판정 {0} × {1} cm · 전진 {2} cm"),
			Range, Width, FText::AsNumber(StepDistance))
			: FText::Format(NSLOCTEXT("SkillReview", "BaseBoxRange", "기본 판정 {0} × {1} cm"), Range, Width);
	}
	case ERogue10mAttackShape::Arc:
		return FText::Format(NSLOCTEXT("SkillReview", "BaseArcRange", "기본 판정 반경 {0} cm · {1}°"),
			Range, FText::AsNumber(FMath::Clamp(Attack->ArcAngleDegrees, 1.0f, 180.0f)));
	case ERogue10mAttackShape::Circle:
		return FText::Format(NSLOCTEXT("SkillReview", "BaseCircleRange", "기본 판정 반경 {0} cm · 중심 {1} cm"),
			Range, FText::AsNumber(Attack->CircleForwardOffset));
	case ERogue10mAttackShape::Projectile:
		return FText::Format(NSLOCTEXT("SkillReview", "BaseProjectileRange", "투사체 경로 {0} × {1} cm"),
			Range, FText::AsNumber(2.0f * Attack->AttackTraceRadius));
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
	StageMeshOrigin = PreviewMeshComponent->GetRelativeLocation();
	PreviewStartLocation = StageMeshOrigin;
	if (ShouldLoopAutomatically())
	{
		PrepareReviewBeat();
	}
	Super::BeginPlay();
	RefreshNameplate();
}

void ARogue10mSkillReviewStation::PrepareReviewBeat()
{
	PreviewStepDuration = 0.0;
	PreviewStepOffset = FVector::ZeroVector;
	ChargeLeadIn = 0.0f;
	AdditivePlaybackAsset = nullptr;
	RangePulseDelays.Reset();
	RangeFootprint.Reset();
	const double StepDistance = GetReviewStepDistance(RangeAttackData);
	if (StepDistance > 0.0 && PreviewAnimation && PreviewMesh && PreviewAnimation->GetSkeleton() == PreviewMesh->GetSkeleton()
		&& FMath::IsFinite(AnimationPlayRate) && AnimationPlayRate > 0.0f)
	{
		PreviewStepDuration = RangeAttackData->HitStartDelaySeconds * RangeAttackData->GroundedComboStepDurationFraction
			/ FMath::Max(0.01f, AnimationPlayRate);
		const FVector StepWorld = -GetActorForwardVector().GetSafeNormal2D() * StepDistance;
		PreviewStepOffset = GetActorTransform().InverseTransformVector(StepWorld);
	}
	BuildPhaseComponents();
	PrepareAdditivePlayback();
	if (!DefenderMeshComponent)
	{
		CreateDefender();
	}
	if (RangeAttackData && GetNetMode() != NM_DedicatedServer)
	{
		if (!RangeVfx)
		{
			RangeVfx = NewObject<URogue10mMeleeVfxComponent>(this, NAME_None, RF_Transient);
			RangeVfx->RegisterComponent();
		}
		BuildAttackRange();
	}
}

bool ARogue10mSkillReviewStation::StartLinkedBeat(const ARogue10mSkillReviewStation& Source, bool bStartOfSequence,
	UAnimSequence* OpeningAnimation, TArrayView<const FRogue10mReviewTempoChange> TempoChanges)
{
	if (!Source.PreviewAnimation || !Source.RangeAttackData || !Source.PreviewDefenderMesh
		|| !PreviewMesh || Source.PreviewMesh != PreviewMesh || Source.PreviewAnimation->GetSkeleton() != PreviewMesh->GetSkeleton()
		|| (DefenderMeshComponent && Source.PreviewDefenderMesh != PreviewDefenderMesh))
	{
		return false;
	}
	double PreviousChange = 0.0;
	for (const FRogue10mReviewTempoChange& Change : TempoChanges)
	{
		if (!FMath::IsFinite(Change.MotionSeconds) || Change.MotionSeconds <= PreviousChange
			|| !FMath::IsFinite(Change.RateMultiplier) || Change.RateMultiplier <= 0.0f)
		{
			return false;
		}
		PreviousChange = Change.MotionSeconds;
	}
	const FRogue10mSkillReviewCue* OpeningLaunch = nullptr;
	float OpeningSeconds = 0.0f;
	if (OpeningAnimation)
	{
		OpeningLaunch = Source.FindRangeLaunch();
		if (!OpeningLaunch || OpeningAnimation->GetSkeleton() != PreviewMesh->GetSkeleton()
			|| OpeningAnimation->IsValidAdditive() || OpeningAnimation->HasRootMotion()
			|| !FMath::IsFinite(OpeningAnimation->RateScale) || OpeningAnimation->RateScale <= 0.0f)
		{
			return false;
		}
		OpeningSeconds = OpeningAnimation->GetPlayLength() / OpeningAnimation->RateScale;
		if (!FMath::IsFinite(OpeningSeconds) || OpeningSeconds <= 0.0f)
		{
			return false;
		}
	}
	ClearLinkedBeat(!bStartOfSequence);
	if (bStartOfSequence)
	{
		PreviewMeshComponent->SetRelativeLocation(StageMeshOrigin);
	}
	PreviewStartLocation = PreviewMeshComponent->GetRelativeLocation();
	PreviewAnimation = Source.PreviewAnimation;
	AnimationPlayRate = Source.AnimationPlayRate;
	PhaseCues = Source.PhaseCues;
	RangeAttackData = Source.RangeAttackData;
	PreviewDefenderMesh = Source.PreviewDefenderMesh;
	PreviewDefenderIdle = Source.PreviewDefenderIdle;
	PreviewDefenderHit = Source.PreviewDefenderHit;
	PreviewDefenderFinisher = Source.PreviewDefenderFinisher;
	SkillName = Source.SkillName;
	PrepareReviewBeat();
	ReviewTempoChanges = TempoChanges;
	if (OpeningAnimation)
	{
		// Keep the authored attack's motion clock and contact offsets together after the introduction.
		LastCycleStartTime = -1.0;
		PreviewMeshComponent->PlayAnimation(OpeningAnimation, false);
		ChargeLeadIn += OpeningSeconds;
		if (RangeVfx)
		{
			RangeVfx->ShowHandGather(PreviewMeshComponent, ChargeLeadIn + GetReviewTime(OpeningLaunch->Delay), 0,
				ERogue10mHandGatherStyle::Opening);
		}
	}
	StartReviewBeat(bStartOfSequence, 0.0f);
	RefreshNameplate();
	return true;
}

double ARogue10mSkillReviewStation::GetLinkedBeatDuration(double ContactHold) const
{
	const float Rate = FMath::Max(0.01f, AnimationPlayRate);
	const double MotionDuration = PreviewAnimation
		? PreviewAnimation->GetPlayLength() / (Rate * FMath::Max(0.01f, PreviewAnimation->RateScale)) : 0.0;
	double LastCue = 0.0;
	for (const FRogue10mSkillReviewCue& Cue : PhaseCues)
	{
		if (Cue.System && FMath::IsFinite(Cue.Delay))
		{
			LastCue = FMath::Max(LastCue, static_cast<double>(Cue.Delay));
		}
	}
	return ChargeLeadIn + FMath::Max(GetReviewTime(MotionDuration), GetReviewTime(LastCue) + ContactHold);
}

double ARogue10mSkillReviewStation::GetReviewTime(double MotionSeconds) const
{
	// Integrate each section at its playback rate. Use the result for both animation and contact events.
	double SectionStart = 0.0;
	double ReviewSeconds = 0.0;
	float RateMultiplier = 1.0f;
	for (const FRogue10mReviewTempoChange& Change : ReviewTempoChanges)
	{
		if (MotionSeconds <= Change.MotionSeconds)
		{
			break;
		}
		ReviewSeconds += (Change.MotionSeconds - SectionStart) / RateMultiplier;
		SectionStart = Change.MotionSeconds;
		RateMultiplier = Change.RateMultiplier;
	}
	return ReviewSeconds + (MotionSeconds - SectionStart) / RateMultiplier;
}

void ARogue10mSkillReviewStation::SetReviewTempo(float RateMultiplier)
{
	if (UAnimSingleNodeInstance* Instance = PreviewMeshComponent->GetSingleNodeInstance())
	{
		Instance->SetPlayRate(FMath::Max(0.01f, AnimationPlayRate) * RateMultiplier);
	}
}

void ARogue10mSkillReviewStation::ClearReviewTempoTimers()
{
	for (FTimerHandle& Timer : ReviewTempoTimers)
	{
		GetWorldTimerManager().ClearTimer(Timer);
	}
	ReviewTempoTimers.Reset();
}

void ARogue10mSkillReviewStation::ClearLinkedBeat(bool bPreserveParticles)
{
	FTimerManager& Timers = GetWorldTimerManager();
	Timers.ClearTimer(MotionStartTimer);
	Timers.ClearTimer(PreviewStepTimer);
	Timers.ClearTimer(RangePulseTimer);
	Timers.ClearTimer(RangePulseEndTimer);
	ClearReviewTempoTimers();
	ReviewTempoChanges.Reset();
	EndRangePulse();
	if (RangeVfx)
	{
		RangeVfx->EndHandGather(0);
		RangeVfx->ClearFinisherLight();
	}
	for (FTimerHandle& Timer : CueStartTimers)
	{
		Timers.ClearTimer(Timer);
	}
	for (FTimerHandle& Timer : CueEndTimers)
	{
		Timers.ClearTimer(Timer);
	}
	for (UNiagaraComponent* Effect : PhaseComponents)
	{
		if (!Effect)
		{
			continue;
		}
		if (bPreserveParticles && Effect->IsActive())
		{
			Effect->DetachFromComponent(FDetachmentTransformRules::KeepWorldTransform);
			Effect->Deactivate();
			PreviousBeatEffects.Add(Effect);
		}
		else
		{
			Effect->DestroyComponent();
		}
	}
	if (!bPreserveParticles)
	{
		for (UNiagaraComponent* Effect : PreviousBeatEffects)
		{
			Effect->DestroyComponent();
		}
		PreviousBeatEffects.Reset();
		if (RangeVfx)
		{
			RangeVfx->DestroyComponent();
			RangeVfx = nullptr;
		}
	}
	PhaseComponents.Reset();
	CueStartTimers.Reset();
	CueEndTimers.Reset();
}

void ARogue10mSkillReviewStation::StopLinkedBeats()
{
	ClearLinkedBeat(false);
	ResetDefender(true, 0.0f);
	PreviewMeshComponent->SetRelativeLocation(StageMeshOrigin);
	if (UAnimSingleNodeInstance* Instance = PreviewMeshComponent->GetSingleNodeInstance())
	{
		if (LastCycleStartTime < 0.0)
		{
			Instance->SetPosition(0.0f, false);
		}
		Instance->SetPlaying(false);
	}
}

void ARogue10mSkillReviewStation::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	FTimerManager& Timers = GetWorldTimerManager();
	Timers.ClearTimer(MotionStartTimer);
	Timers.ClearTimer(PreviewStepTimer);
	Timers.ClearTimer(RangePulseTimer);
	Timers.ClearTimer(RangePulseEndTimer);
	ClearReviewTempoTimers();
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

	const FText RangeText = MakeReviewRangeLabel(RangeAttackData, RangeAttackData ? GetReviewAdvanceDistance(*RangeAttackData) : 0.0);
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
	CueActivationCounts.Init(0, PhaseCues.Num());
	LastCueActivationTimes.Init(-1.0f, PhaseCues.Num());
	if (PreviewMeshComponent->GetSkeletalMeshAsset() != PreviewMesh)
	{
		PreviewMeshComponent->SetSkeletalMeshAsset(PreviewMesh);
	}
	UNiagaraSystem* FinalImpact = nullptr;
	int32 FinalImpactCueIndex = INDEX_NONE;
	if (RangeAttackData && RangeAttackData->bEnableAttackEffects && RangeAttackData->FinalImpactEffect)
	{
		const int32 PulseCount = RangeAttackData->AuthoredContactTimes.IsEmpty()
			? GetAttackPulseCount(*RangeAttackData) : RangeAttackData->AuthoredContactTimes.Num();
		FinalImpact = RangeAttackData->ResolveImpactEffect(PulseCount, PulseCount);
		if (FinalImpact && FinalImpact != RangeAttackData->ImpactEffect.Get())
		{
			const FName FinalImpactPhase(*FString::Printf(TEXT("Impact%02d"), PulseCount));
			FinalImpactCueIndex = PhaseCues.IndexOfByPredicate([this, FinalImpactPhase](const FRogue10mSkillReviewCue& Cue)
			{
				return Cue.Phase == FinalImpactPhase && Cue.System == RangeAttackData->ImpactEffect;
			});
		}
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
		const FVector BeatOriginOffset = PhaseComponent->GetAttachParent() == GetRootComponent()
			? PreviewStartLocation - StageMeshOrigin : FVector::ZeroVector;
		PhaseComponent->SetRelativeLocationAndRotation(Cue.Offset + BeatOriginOffset, Cue.Rotation);
		PhaseComponent->SetRelativeScale3D(Cue.Scale);
		// Keep the authored cue identity for defender reactions and confirmed impact accents.
		PhaseComponent->SetAsset(Index == FinalImpactCueIndex ? FinalImpact : Cue.System.Get());
		PhaseComponent->SetCustomTimeDilation(FMath::Max(0.1f, Cue.TimeDilation));
		PhaseComponent->RegisterComponent();
		PhaseComponents[Index] = PhaseComponent;
	}
}

void ARogue10mSkillReviewStation::StartCycle()
{
	StartReviewBeat(true, 0.1f);
}

void ARogue10mSkillReviewStation::StartReviewBeat(bool bResetDefenderPose, float DefenderBlendOutSeconds)
{
	FTimerManager& Timers = GetWorldTimerManager();
	Timers.ClearTimer(RangePulseTimer);
	Timers.ClearTimer(RangePulseEndTimer);
	EndRangePulse();
	ResetDefender(bResetDefenderPose, DefenderBlendOutSeconds);
	if (PreviewStepDuration > 0.0)
	{
		Timers.ClearTimer(PreviewStepTimer);
		PreviewMeshComponent->SetRelativeLocation(PreviewStartLocation);
	}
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
		const float CueTime = ChargeLeadIn + GetReviewTime(PhaseCues[Index].Delay);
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
			RangeVfx->ShowHandGather(PreviewMeshComponent, GetReviewTime(Launch->Delay));
		}
	}
	Super::StartCycle();
	ReviewTempoTimers.SetNum(ReviewTempoChanges.Num());
	for (int32 Index = 0; Index < ReviewTempoChanges.Num(); ++Index)
	{
		const FRogue10mReviewTempoChange& Change = ReviewTempoChanges[Index];
		GetWorldTimerManager().SetTimer(ReviewTempoTimers[Index],
			FTimerDelegate::CreateUObject(this, &ThisClass::SetReviewTempo, Change.RateMultiplier),
			static_cast<float>(GetReviewTime(Change.MotionSeconds)), false);
	}
	ScheduleRangePulse(0);
	if (PreviewStepDuration > 0.0)
	{
		GetWorldTimerManager().SetTimer(PreviewStepTimer, this, &ThisClass::UpdatePreviewStep, 0.01f, true);
	}
}

void ARogue10mSkillReviewStation::UpdatePreviewStep()
{
	const double Fraction = (GetWorld()->GetTimeSeconds() - LastCycleStartTime) / PreviewStepDuration;
	const double Progress = FRogue10mAdvanceTimeline::GetTravelProgress(Fraction, true);
	PreviewMeshComponent->SetRelativeLocation(PreviewStartLocation + PreviewStepOffset * Progress);
	if (Progress >= 1.0)
	{
		GetWorldTimerManager().ClearTimer(PreviewStepTimer);
	}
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

TArray<FVector> ARogue10mSkillReviewStation::MakeAttackFootprint(int32 PulseIndex) const
{
	// Project the neutral attack onto the flat preview floor. Advancing attacks resolve at their endpoint.
	const FVector Forward = -GetActorForwardVector().GetSafeNormal2D();
	const FVector Feet = GetActorTransform().TransformPosition(PreviewStartLocation)
		+ Forward * GetReviewAdvanceDistance(*RangeAttackData) + FVector(0.0, 0.0, ReviewRangeLift);
	if (RangeAttackData->AttackShape == ERogue10mAttackShape::Projectile)
	{
		const double Reach = PulseIndex == INDEX_NONE ? RangeAttackData->AttackRange
			: RangeAttackData->AttackRange / GetAttackPulseCount(*RangeAttackData);
		const double Distance = Reach * (PulseIndex == INDEX_NONE ? 0.5 : PulseIndex + 0.5);
		const double Radius = RangeAttackData->AttackTraceRadius;
		return Rogue10m::MeleeVfx::MakeRangeFootprint(ERogue10mAttackShape::LinearBox,
			Feet + Forward * Distance, Forward.ToOrientationQuat(), FVector(Reach * 0.5, Radius, Radius), Forward, 0.0f);
	}
	const auto Query = Rogue10m::MeleeVfx::ResolveMeleeQuery(*RangeAttackData, Feet, Forward,
		Forward.ToOrientationQuat(), 1.0f);
	return Query ? Rogue10m::MeleeVfx::MakeRangeFootprint(RangeAttackData->AttackShape,
		Query->Center, Query->Rotation, Query->Shape.GetExtent(), Forward, RangeAttackData->ArcAngleDegrees)
		: TArray<FVector>{};
}

void ARogue10mSkillReviewStation::BuildAttackRange()
{
	RangeFootprint = MakeAttackFootprint(INDEX_NONE);
	if (RangeFootprint.IsEmpty())
	{
		return;
	}
	const URogue10mAttackSkillData& Attack = *RangeAttackData;
	const bool bProjectile = Attack.AttackShape == ERogue10mAttackShape::Projectile;
	const bool bDirectional = bProjectile || Attack.AttackShape == ERogue10mAttackShape::LinearBox;
	RangeVfx->SetReviewRange(RangeFootprint, bProjectile,
		bDirectional ? -GetActorForwardVector().GetSafeNormal2D() : FVector::ZeroVector);
	RangeVfx->SetReviewRangeVisible(bReviewRangeVisible);

	// Locked-target continuations deal damage again without evaluating a new spatial query.
	const int32 QueryCount = Attack.HitMode == ERogue10mAttackHitMode::MultiHit ? 1 : GetAttackPulseCount(Attack);
	const float Rate = FMath::Max(0.01f, AnimationPlayRate);
	if (!Attack.AuthoredContactTimes.IsEmpty() && Attack.AttackMontage)
	{
		const float ContactRate = Rate * FMath::Max(0.01f, Attack.AttackMontage->RateScale);
		for (int32 Index = 0; Index < FMath::Min(QueryCount, Attack.AuthoredContactTimes.Num()); ++Index)
		{
			RangePulseDelays.Add(Attack.AuthoredContactTimes[Index] / ContactRate);
		}
		return;
	}

	const float Interval = FMath::Max(0.01f, Attack.HitInterval);
	RangePulseDelays.Add(FMath::Max(0.0f, Attack.HitStartDelaySeconds) / Rate);
	for (int32 Index = 1; Index < QueryCount; ++Index)
	{
		const bool bUsesFinalInterval = Index + 1 == QueryCount && Attack.AttackMontage
			&& Attack.AttackShape != ERogue10mAttackShape::Projectile && Attack.FinalHitInterval > 0.0f;
		RangePulseDelays.Add(RangePulseDelays.Last() + (bUsesFinalInterval ? FMath::Max(0.01f, Attack.FinalHitInterval) : Interval));
	}
}

void ARogue10mSkillReviewStation::ToggleReviewRange()
{
	bReviewRangeVisible = !bReviewRangeVisible;
	if (RangeVfx)
	{
		RangeVfx->SetReviewRangeVisible(bReviewRangeVisible);
	}
}

void ARogue10mSkillReviewStation::ScheduleRangePulse(int32 PulseIndex)
{
	if (!RangePulseDelays.IsValidIndex(PulseIndex))
	{
		return;
	}
	const double Remaining = LastCycleStartTime + GetReviewTime(RangePulseDelays[PulseIndex]) - GetWorld()->GetTimeSeconds();
	if (PulseIndex == 0 && Remaining <= 0.0)
	{
		ShowRangePulse(PulseIndex);
		return;
	}
	GetWorldTimerManager().SetTimer(RangePulseTimer, FTimerDelegate::CreateUObject(this, &ThisClass::ShowRangePulse, PulseIndex),
		static_cast<float>(FMath::Max(0.001, Remaining)), false);
}

void ARogue10mSkillReviewStation::ShowRangePulse(int32 PulseIndex)
{
	if (RangeAttackData->AttackShape == ERogue10mAttackShape::Projectile && GetAttackPulseCount(*RangeAttackData) > 1)
	{
		RangeVfx->ShowReviewRangePulse(MakeAttackFootprint(PulseIndex));
	}
	else
	{
		RangeVfx->ShowReviewRangePulse(RangeFootprint);
	}
	LastRangePulseTime = GetWorld()->GetTimeSeconds();
	++RangePulseCount;
	const int32 NextPulse = PulseIndex + 1;
	float Hold = ReviewRangePulseHold;
	if (RangePulseDelays.IsValidIndex(NextPulse))
	{
		// Leave visible space between consecutive queries, even on the fast flurry hits.
		const double Gap = GetReviewTime(RangePulseDelays[NextPulse]) - GetReviewTime(RangePulseDelays[PulseIndex]);
		Hold = FMath::Clamp(static_cast<float>(Gap * 0.55), 0.001f, ReviewRangePulseHold);
	}
	GetWorldTimerManager().SetTimer(RangePulseEndTimer, this, &ThisClass::EndRangePulse, Hold, false);
	ScheduleRangePulse(NextPulse);
}

void ARogue10mSkillReviewStation::EndRangePulse()
{
	if (RangeVfx)
	{
		RangeVfx->HideReviewRangePulse();
	}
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
	if (PreviewStepDuration > 0.0 && Cue.Delay >= 0.0f && (Cue.Phase == TEXT("Launch") || Cue.Phase == TEXT("Impact")))
	{
		UpdatePreviewStep();
		if (Effect->GetAttachParent() == GetRootComponent())
		{
			// Capture the live shift at contact and keep the detached effect there until the next cue.
			Effect->SetRelativeLocation(Cue.Offset + PreviewMeshComponent->GetRelativeLocation() - StageMeshOrigin);
		}
	}
	Effect->Activate(true);
	const bool bHasContactPresentation = RangeVfx && FindRangeLaunch();
	if (bHasContactPresentation && DefenderMeshComponent && Cue.System == RangeAttackData->ImpactEffect)
	{
		PlayDefenderReaction();
	}
	const bool bShowFlurryAccents = bHasContactPresentation
		&& RangeAttackData->HitMode != ERogue10mAttackHitMode::Single && RangeAttackData->HitCount > 1;
	const ERogue10mHandGatherStyle GatherStyle = bShowFlurryAccents
		? URogue10mMeleeVfxComponent::GetFinalHandGatherStyle(*RangeAttackData) : ERogue10mHandGatherStyle::Standard;
	if (GatherStyle == ERogue10mHandGatherStyle::Finisher && Cue.System == RangeAttackData->FinalContactLaunchEffect)
	{
		RangeVfx->ShowFinisherReleaseLight(Effect->GetComponentLocation(), Effect->GetForwardVector());
	}
	if (bShowFlurryAccents
		&& Cue.System == RangeAttackData->ContactLaunchEffect && CueIndex + 3 == PhaseCues.Num() - 1)
	{
		const int32 PulseCount = RangeAttackData->AuthoredContactTimes.IsEmpty()
			? GetAttackPulseCount(*RangeAttackData) : RangeAttackData->AuthoredContactTimes.Num();
		const FRogue10mSkillReviewCue& FinalLaunch = PhaseCues[CueIndex + 2];
		const double AuthoredCharge = FinalLaunch.Delay - Cue.Delay;
		if (AuthoredCharge > 0.0 && FinalLaunch.System == RangeAttackData->ResolveContactLaunchEffect(PulseCount, PulseCount))
		{
			const double ReviewCharge = GetReviewTime(FinalLaunch.Delay) - GetReviewTime(Cue.Delay);
			RangeVfx->ShowHandGather(PreviewMeshComponent, ReviewCharge, 0, GatherStyle,
				FMath::Max(1.0, ReviewCharge / AuthoredCharge));
		}
	}
	if (bShowFlurryAccents
		&& CueIndex == PhaseCues.Num() - 1
		&& Cue.System == RangeAttackData->ImpactEffect)
	{
		const FVector Feet = PreviewMeshComponent->GetComponentLocation();
		RangeVfx->ShowGroundWake(Feet, Effect->GetForwardVector(), Feet.Z, RangeAttackData->AttackRange);
	}
	if (bHasContactPresentation && RangeAttackData->bEnableAttackEffects
		&& RangeAttackData->InputSlot == ERogue10mAttackInputSlot::Primary
		&& RangeAttackData->GroundDebrisStyle != ERogue10mGroundDebrisStyle::None
		&& Cue.System == RangeAttackData->ImpactEffect)
	{
		const int32 Pulse = RangeAttackData->GroundDebrisStyle != ERogue10mGroundDebrisStyle::Finisher ? 1
			: RangeAttackData->AuthoredContactTimes.IsEmpty() ? GetAttackPulseCount(*RangeAttackData)
			: RangeAttackData->AuthoredContactTimes.Num();
		// Generated contact cues have a bare first phase and numbered follow-ups. FName ignores case.
		const FName Phase = Pulse == 1 ? FName(TEXT("Impact")) : FName(*FString::Printf(TEXT("Impact%02d"), Pulse));
		if (Cue.Phase == Phase && PhaseCues.IndexOfByPredicate([&Cue](const FRogue10mSkillReviewCue& Other)
			{ return Other.Phase == Cue.Phase && Other.System == Cue.System; }) == CueIndex)
		{
			const FVector Feet = PreviewMeshComponent->GetComponentLocation();
			RangeVfx->ShowGroundDebris(Effect->GetComponentLocation(), Effect->GetForwardVector(), Feet.Z,
				RangeAttackData->GroundDebrisStyle);
		}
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

void ARogue10mSkillReviewStation::CreateDefender()
{
	if (!RangeAttackData || !PreviewDefenderMesh || GetNetMode() == NM_DedicatedServer)
	{
		return;
	}
	const USkeleton* Skeleton = PreviewDefenderMesh->GetSkeleton();
	const auto IsCompatible = [Skeleton](const UAnimSequence* Sequence)
	{
		return Skeleton && Sequence && Sequence->GetSkeleton() == Skeleton && !Sequence->IsValidAdditive();
	};
	if (!IsCompatible(PreviewDefenderIdle) || !IsCompatible(PreviewDefenderHit)
		|| (PreviewDefenderFinisher && !IsCompatible(PreviewDefenderFinisher)) || PreviewDefenderOffset.ContainsNaN())
	{
		UE_LOG(LogRogue10m, Warning, TEXT("%s has incompatible SkillReview defender assets."), *GetName());
		return;
	}

	DefenderMeshComponent = NewObject<USkeletalMeshComponent>(this, TEXT("SkillReviewDefender"), RF_Transient);
	DefenderMeshComponent->SetupAttachment(GetRootComponent());
	DefenderMeshComponent->SetRelativeLocation(PreviewStartLocation + PreviewDefenderOffset);
	const FQuat Facing = FQuat(FVector::UpVector, UE_PI) * PreviewMeshComponent->GetRelativeRotation().Quaternion();
	DefenderMeshComponent->SetRelativeRotation(Facing);
	DefenderMeshComponent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	DefenderMeshComponent->SetGenerateOverlapEvents(false);
	DefenderMeshComponent->SetCanEverAffectNavigation(false);
	DefenderMeshComponent->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
	DefenderMeshComponent->SetSkeletalMeshAsset(PreviewDefenderMesh);
	DefenderMeshComponent->SetAnimInstanceClass(URogue10mHumanoidAnimInstance::StaticClass());
	DefenderMeshComponent->RegisterComponent();
	if (auto* Animation = Cast<URogue10mHumanoidAnimInstance>(DefenderMeshComponent->GetAnimInstance()))
	{
		Animation->ConfigurePreviewIdle(PreviewDefenderIdle);
	}
}

void ARogue10mSkillReviewStation::ResetDefender(bool bStopPresentation, float BlendOutSeconds)
{
	DefenderCyclePulse = 0;
	if (bStopPresentation && DefenderMeshComponent)
	{
		if (auto* Animation = Cast<URogue10mHumanoidAnimInstance>(DefenderMeshComponent->GetAnimInstance()))
		{
			Animation->StopPresentation(BlendOutSeconds);
		}
	}
}

void ARogue10mSkillReviewStation::PlayDefenderReaction()
{
	auto* Animation = Cast<URogue10mHumanoidAnimInstance>(DefenderMeshComponent->GetAnimInstance());
	if (!Animation)
	{
		return;
	}
	const int32 LastPulse = RangeAttackData->AuthoredContactTimes.IsEmpty()
		? GetAttackPulseCount(*RangeAttackData) : RangeAttackData->AuthoredContactTimes.Num();
	const bool bFinisher = PreviewDefenderFinisher && ++DefenderCyclePulse == LastPulse;
	UAnimSequence* Reaction = bFinisher ? PreviewDefenderFinisher.Get() : PreviewDefenderHit.Get();
	if (Animation->PlayPresentation(nullptr, Reaction, 0.0f, 0.0f, bFinisher, 0.025f) > 0.0f)
	{
		++DefenderReactionCount;
		LastDefenderReactionTime = GetWorld()->GetTimeSeconds();
		LastDefenderReactionAsset = Reaction;
	}
}

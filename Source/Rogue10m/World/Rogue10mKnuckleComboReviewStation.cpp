#include "Rogue10mKnuckleComboReviewStation.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Camera/CameraTypes.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InputComponent.h"
#include "Components/WidgetComponent.h"
#include "Engine/Scene.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "TimerManager.h"

namespace
{
constexpr double ContactHolds[] = { 1.10, 0.73, 1.20 };
constexpr int32 FlurryBeat = 2;
constexpr float FlurryFOVReduction = 5.0f;
const FVector FlurryChargeEyeOffset(142.0, 130.0, -142.0);
const FVector FlurryChargeAimOffset(-8.0, 0.0, -7.0);
const FVector FlurryReleaseEyeOffset(82.0, 54.0, -105.0);
const FVector FlurryReleaseAimOffset(-54.0, 0.0, -23.0);
const FVector FlurryNameplateLocation(120.0, 180.0, 146.0);
const FName ReviewBackgroundDisplayTag(TEXT("SkillReviewBackgroundDisplay"));
// Times are relative to the authored attack motion, before any review-only change in pace.
constexpr FRogue10mReviewTempoChange JabTempo[] = { { 0.125, 0.55f } };
constexpr FRogue10mReviewTempoChange FlurryTempo[] = { { 0.150, 0.35f }, { 0.605, 0.55f }, { 1.350, 1.0f } };
const TArrayView<const FRogue10mReviewTempoChange> BeatTempos[] = { MakeArrayView(JabTempo), {}, MakeArrayView(FlurryTempo) };
static_assert(UE_ARRAY_COUNT(BeatTempos) == UE_ARRAY_COUNT(ContactHolds));

FVector2D FlurryCameraWeights(double Ramp, double SinceFinalImpact)
{
	const double ChargeGrade = Ramp * (1.0 - FMath::SmoothStep(-0.035, 0.18, SinceFinalImpact));
	const double AfterglowGrade = 0.62 * Ramp * (1.0 - FMath::SmoothStep(0.30, 0.62, SinceFinalImpact));
	return FVector2D(FMath::Lerp(AfterglowGrade, 1.0, ChargeGrade),
		Ramp * (1.0 - FMath::SmoothStep(-0.11, 0.07, SinceFinalImpact)));
}
}

ARogue10mKnuckleComboReviewStation::ARogue10mKnuckleComboReviewStation()
{
	AutoReceiveInput = EAutoReceiveInput::Player0;
	ReviewCamera = CreateDefaultSubobject<UCameraComponent>(TEXT("ComboReviewCamera"));
	ReviewCamera->SetupAttachment(GetRootComponent());
}

void ARogue10mKnuckleComboReviewStation::EnableInput(APlayerController* PlayerController)
{
	Super::EnableInput(PlayerController);
	if (InputComponent && !bCameraInputBound)
	{
		InputComponent->BindKey(EKeys::K, IE_Pressed, this, &ThisClass::OnReviewKeyPressed);
		InputComponent->BindKey(EKeys::K, IE_Released, this, &ThisClass::OnReviewKeyReleased);
		InputComponent->BindKey(EKeys::G, IE_Pressed, this, &ThisClass::OnRangeKeyPressed).bConsumeInput = false;
		InputComponent->BindKey(EKeys::G, IE_Released, this, &ThisClass::OnRangeKeyReleased).bConsumeInput = false;
		bCameraInputBound = true;
	}
}

bool ARogue10mKnuckleComboReviewStation::TryGetFlurryCameraTiming(double& SinceFifthImpact, double& SinceFinalImpact) const
{
	const APlayerController* Controller = Viewer.Get();
	const UWorld* World = GetWorld();
	if (ActiveBeatIndex != FlurryBeat || !Controller || Controller->GetViewTarget() != this || !World
		|| LastCycleStartTime < static_cast<float>(BeatStartTime)
		|| FifthImpactDelay < 0.0 || FinalImpactDelay <= FifthImpactDelay || !ShotViews.IsValidIndex(FlurryBeat))
	{
		return false;
	}

	const double MotionTime = World->GetTimeSeconds() - LastCycleStartTime;
	SinceFifthImpact = MotionTime - FifthImpactDelay;
	SinceFinalImpact = MotionTime - FinalImpactDelay;
	return true;
}

FVector2D ARogue10mKnuckleComboReviewStation::GetFlurryCameraWeights() const
{
	double SinceFifthImpact;
	double SinceFinalImpact;
	return TryGetFlurryCameraTiming(SinceFifthImpact, SinceFinalImpact)
		? FlurryCameraWeights(FMath::SmoothStep(0.20, 0.55, SinceFifthImpact), SinceFinalImpact)
		: FVector2D::ZeroVector;
}

void ARogue10mKnuckleComboReviewStation::CalcCamera(float DeltaTime, FMinimalViewInfo& OutResult)
{
	Super::CalcCamera(DeltaTime, OutResult);
	double SinceFifthImpact;
	double SinceFinalImpact;
	if (!TryGetFlurryCameraTiming(SinceFifthImpact, SinceFinalImpact))
	{
		return;
	}

	const double Ramp = FMath::SmoothStep(0.20, 0.55, SinceFifthImpact);
	const double FramingWeight = Ramp * (1.0 - FMath::SmoothStep(0.13, 0.33, SinceFinalImpact));
	if (FramingWeight > 0.0)
	{
		// Look along the final punch as the camera glides out of the closer charge pose.
		const double ReleaseWeight = FMath::SmoothStep(-0.17, 0.05, SinceFinalImpact);
		const FVector EyeOffset = FMath::Lerp(FlurryChargeEyeOffset, FlurryReleaseEyeOffset, ReleaseWeight) * FramingWeight;
		const FVector AimOffset = FMath::Lerp(FlurryChargeAimOffset, FlurryReleaseAimOffset, ReleaseWeight) * FramingWeight;
		const FRogue10mKnuckleReviewShot& Shot = ShotViews[FlurryBeat];
		const FTransform Stage = GetActorTransform();
		OutResult.Location = Stage.TransformPosition(Shot.Eye + EyeOffset);
		OutResult.Rotation = (Stage.TransformPosition(Shot.Aim + AimOffset) - OutResult.Location).Rotation();
	}

	const FVector2D Weights = FlurryCameraWeights(Ramp, SinceFinalImpact);
	if (Weights.Y > 0.0)
	{
		OutResult.FOV = FMath::Max(20.0f, OutResult.FOV - FlurryFOVReduction * static_cast<float>(Weights.Y));
		OutResult.DesiredFOV = OutResult.FOV;
	}
	if (Weights.X > 0.0)
	{
		// Blend the charge and its afterglow into this camera's view of the level.
		FPostProcessSettings& Grade = OutResult.PostProcessSettings;
		Grade.bOverride_ColorGainShadows = true;
		Grade.ColorGainShadows = FVector4(0.54, 0.65, 0.78, 1.0);
		Grade.bOverride_ColorGammaShadows = true;
		Grade.ColorGammaShadows = FVector4(0.91, 0.95, 0.99, 1.0);
		Grade.bOverride_ColorGainMidtones = true;
		Grade.ColorGainMidtones = FVector4(0.56, 0.66, 0.80, 1.0);
		Grade.bOverride_ColorGammaMidtones = true;
		Grade.ColorGammaMidtones = FVector4(0.83, 0.89, 0.95, 1.0);
		Grade.bOverride_ColorCorrectionShadowsMax = true;
		Grade.ColorCorrectionShadowsMax = 0.15f;
		Grade.bOverride_ColorCorrectionHighlightsMin = true;
		Grade.ColorCorrectionHighlightsMin = 0.33f;
		Grade.bOverride_ColorCorrectionHighlightsMax = true;
		Grade.ColorCorrectionHighlightsMax = 0.66f;
		Grade.bOverride_VignetteIntensity = true;
		Grade.VignetteIntensity = 0.46f;
		OutResult.PostProcessBlendWeight = static_cast<float>(Weights.X);
	}
}

void ARogue10mKnuckleComboReviewStation::BecomeViewTarget(APlayerController* PC)
{
	Super::BecomeViewTarget(PC);
	if (!PC || PC != Viewer.Get() || !PC->IsLocalController())
	{
		return;
	}

	const auto ExcludeDisplay = [this, PC](AActor* Actor)
	{
		if (IsValid(Actor) && Actor != this && !PC->HiddenActors.Contains(Actor))
		{
			PC->HiddenActors.Add(Actor);
			FocusHiddenActors.Add(Actor);
		}
	};
	TArray<AActor*> Attachments;
	for (TActorIterator<AActor> It(GetWorld()); It; ++It)
	{
		AActor* Actor = *It;
		if (Actor == this || (!Actor->IsA<ARogue10mSkillReviewStation>() && !Actor->ActorHasTag(ReviewBackgroundDisplayTag)))
		{
			continue;
		}
		ExcludeDisplay(Actor);
		Actor->GetAttachedActors(Attachments, true, true);
		for (AActor* Attachment : Attachments)
		{
			ExcludeDisplay(Attachment);
		}
	}
}

void ARogue10mKnuckleComboReviewStation::EndViewTarget(APlayerController* PC)
{
	if (PC && PC == Viewer.Get())
	{
		RestoreReviewBackdrop(PC);
	}
	Super::EndViewTarget(PC);
}

void ARogue10mKnuckleComboReviewStation::OnReviewKeyPressed()
{
	if (!bReviewKeyHeld)
	{
		bReviewKeyHeld = true;
		ToggleKnuckleReviewCamera();
	}
}

void ARogue10mKnuckleComboReviewStation::OnReviewKeyReleased()
{
	bReviewKeyHeld = false;
}

void ARogue10mKnuckleComboReviewStation::OnRangeKeyPressed()
{
	const APlayerController* Controller = Viewer.Get();
	bRangeKeyHeld = Controller && Controller->GetViewTarget() == this;
}

void ARogue10mKnuckleComboReviewStation::OnRangeKeyReleased()
{
	const APlayerController* Controller = Viewer.Get();
	if (bRangeKeyHeld && Controller && Controller->GetViewTarget() == this)
	{
		ToggleReviewRange();
	}
	bRangeKeyHeld = false;
}

void ARogue10mKnuckleComboReviewStation::ToggleKnuckleReviewCamera()
{
	UWorld* World = GetWorld();
	APlayerController* Controller = World ? World->GetFirstPlayerController() : nullptr;
	if (!Controller || !Controller->IsLocalController() || !HasActorBegunPlay()
		|| ComboSources.Num() != UE_ARRAY_COUNT(ContactHolds) || ShotViews.Num() != ComboSources.Num())
	{
		return;
	}
	if (Controller->GetViewTarget() == this)
	{
		LeaveReviewCamera();
		return;
	}
	Viewer = Controller;
	PreviousViewTarget = Controller->GetViewTarget();
	BeginBeat(0);
	if (ActiveBeatIndex == 0)
	{
		Controller->SetViewTarget(this);
	}
}

void ARogue10mKnuckleComboReviewStation::BeginBeat(int32 Index)
{
	RestoreReviewNameplate();
	APlayerController* Controller = Viewer.Get();
	const FRogue10mKnuckleReviewShot& Shot = ShotViews[Index];
	const FVector Eye = GetActorTransform().TransformPosition(Shot.Eye);
	const FVector Aim = GetActorTransform().TransformPosition(Shot.Aim);
	UAnimSequence* OpeningAnimation = Index == 0 ? OpeningGatherAnimation.Get() : nullptr;
	if (!Controller || !IsValid(ComboSources[Index]) || ComboSources[Index] == this
		|| Eye.ContainsNaN() || Aim.ContainsNaN() || Eye.Equals(Aim) || !FMath::IsFinite(Shot.FieldOfView)
		|| !StartLinkedBeat(*ComboSources[Index], Index == 0, OpeningAnimation, BeatTempos[Index]))
	{
		LeaveReviewCamera();
		return;
	}
	ActiveBeatIndex = Index;
	BeatStartTime = GetWorld()->GetTimeSeconds();
	FifthImpactDelay = -1.0;
	FinalImpactDelay = -1.0;
	if (Index == FlurryBeat)
	{
		if (Nameplate)
		{
			ReviewNameplateRestLocation = Nameplate->GetRelativeLocation();
			Nameplate->SetRelativeLocation(FlurryNameplateLocation);
		}
		static const FName FifthImpact(TEXT("Impact05"));
		static const FName FinalImpact(TEXT("Impact06"));
		for (const FRogue10mSkillReviewCue& Cue : PhaseCues)
		{
			if (!Cue.System || !FMath::IsFinite(Cue.Delay) || Cue.Delay < 0.0f)
			{
				continue;
			}
			if (Cue.Phase == FifthImpact)
			{
				FifthImpactDelay = GetReviewTime(Cue.Delay);
			}
			else if (Cue.Phase == FinalImpact)
			{
				FinalImpactDelay = GetReviewTime(Cue.Delay);
			}
		}
	}
	ComboStartCount += Index == 0 ? 1 : 0;
	ReviewCamera->SetWorldLocationAndRotation(Eye, (Aim - Eye).Rotation());
	ReviewCamera->SetFieldOfView(FMath::Clamp(Shot.FieldOfView, 20.0f, 100.0f));
	if (Controller->PlayerCameraManager)
	{
		Controller->PlayerCameraManager->SetGameCameraCutThisFrame();
	}
	GetWorldTimerManager().SetTimer(NextBeatTimer, this, &ThisClass::AdvanceBeat,
		static_cast<float>(GetLinkedBeatDuration(ContactHolds[Index])), false);
}

void ARogue10mKnuckleComboReviewStation::AdvanceBeat()
{
	const APlayerController* Controller = Viewer.Get();
	if (!Controller || Controller->GetViewTarget() != this)
	{
		LeaveReviewCamera();
		return;
	}
	BeginBeat((ActiveBeatIndex + 1) % ComboSources.Num());
}

void ARogue10mKnuckleComboReviewStation::LeaveReviewCamera()
{
	GetWorldTimerManager().ClearTimer(NextBeatTimer);
	RestoreReviewNameplate();
	RestoreReviewBackdrop(Viewer.Get());
	if (APlayerController* Controller = Viewer.Get(); Controller && Controller->GetViewTarget() == this)
	{
		AActor* ReturnTarget = PreviousViewTarget.Get();
		Controller->SetViewTarget(ReturnTarget ? ReturnTarget : Controller->GetPawnOrSpectator());
	}
	Viewer.Reset();
	PreviousViewTarget.Reset();
	bRangeKeyHeld = false;
	ActiveBeatIndex = INDEX_NONE;
	BeatStartTime = -1.0;
	StopLinkedBeats();
}

void ARogue10mKnuckleComboReviewStation::RestoreReviewBackdrop(APlayerController* PC)
{
	if (PC)
	{
		for (const TWeakObjectPtr<AActor>& Hidden : FocusHiddenActors)
		{
			if (AActor* Actor = Hidden.Get())
			{
				PC->HiddenActors.RemoveSingle(Actor);
			}
		}
	}
	FocusHiddenActors.Reset();
}

void ARogue10mKnuckleComboReviewStation::RestoreReviewNameplate()
{
	if (ReviewNameplateRestLocation.IsSet())
	{
		if (Nameplate)
		{
			Nameplate->SetRelativeLocation(ReviewNameplateRestLocation.GetValue());
		}
		ReviewNameplateRestLocation.Reset();
	}
}

void ARogue10mKnuckleComboReviewStation::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	LeaveReviewCamera();
	Super::EndPlay(EndPlayReason);
}

#include "Rogue10mKnuckleComboReviewStation.h"

#include "Animation/AnimSequence.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/InputComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "TimerManager.h"

namespace
{
constexpr double ContactHolds[] = { 1.10, 0.73, 1.20 };
// Times are relative to the authored attack motion, before any review-only change in pace.
constexpr FRogue10mReviewTempoChange JabTempo[] = { { 0.125, 0.55f } };
constexpr FRogue10mReviewTempoChange FlurryTempo[] = { { 0.150, 0.35f }, { 0.605, 0.55f }, { 1.350, 1.0f } };
const TArrayView<const FRogue10mReviewTempoChange> BeatTempos[] = { MakeArrayView(JabTempo), {}, MakeArrayView(FlurryTempo) };
static_assert(UE_ARRAY_COUNT(BeatTempos) == UE_ARRAY_COUNT(ContactHolds));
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

void ARogue10mKnuckleComboReviewStation::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	LeaveReviewCamera();
	Super::EndPlay(EndPlayReason);
}

// Copyright Epic Games, Inc. All Rights Reserved.

#include "Rogue10mCameraManager.h"

#include "Camera/CameraComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Rogue10mCharacter.h"
#include "Rogue10mAppearanceCameraComponent.h"
#include "Rogue10mFirstPersonPresentationComponent.h"

#if !UE_BUILD_SHIPPING
#include "CoreGlobals.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#endif

ARogue10mCameraManager::ARogue10mCameraManager()
{
	ViewPitchMin = -70.0f;
	ViewPitchMax = 80.0f;
}

bool ARogue10mCameraManager::CanPlayKnuckleImpact(const ARogue10mCharacter& Character) const
{
	static const FName DefaultStyle(TEXT("Default"));
	const UCameraComponent* Camera = Character.GetGameplayCameraComponent();
	return PCOwner && PCOwner->IsLocalPlayerController() && PCOwner->GetPawn() == &Character
		&& Character.IsThirdPersonGameplayActive() && !Character.IsDead()
		&& ViewTarget.Target == &Character && !PendingViewTarget.Target
		&& (CameraStyle.IsNone() || CameraStyle == DefaultStyle)
		&& Camera && Camera->IsActive() && Camera->ProjectionMode == ECameraProjectionMode::Perspective;
}

void ARogue10mCameraManager::PlayKnuckleImpact(ARogue10mCharacter* ExpectedPawn, float PeakFov, float PeakRoll)
{
	const UWorld* World = GetWorld();
	if (!World || World->IsPaused() || !IsValid(ExpectedPawn) || !CanPlayKnuckleImpact(*ExpectedPawn)
		|| !FMath::IsFinite(PeakFov) || !FMath::IsFinite(PeakRoll))
	{
		return;
	}

	const float Fov = FMath::Clamp(PeakFov, 0.0f, 6.0f);
	const float Roll = FMath::Clamp(PeakRoll, -2.0f, 2.0f);
	if (FMath::IsNearlyZero(Fov) && FMath::IsNearlyZero(Roll))
	{
		return;
	}

	KnuckleImpactPawn = ExpectedPawn;
	KnuckleImpactStartedAt = World->GetTimeSeconds();
	KnuckleImpactFov = Fov;
	KnuckleImpactRoll = Roll;
}

void ARogue10mCameraManager::UpdateCamera(float DeltaTime)
{
	// Debug view styles can bypass modifiers, so cancel before they evaluate the view.
	if (const ARogue10mCharacter* Character = KnuckleImpactPawn.Get(); Character && !CanPlayKnuckleImpact(*Character))
	{
		KnuckleImpactPawn.Reset();
	}
	Super::UpdateCamera(DeltaTime);
}

void ARogue10mCameraManager::ApplyKnuckleImpact(FMinimalViewInfo& InOutPOV)
{
	const ARogue10mCharacter* Character = KnuckleImpactPawn.Get();
	if (!Character)
	{
		return;
	}

	const UWorld* World = GetWorld();
	constexpr double PeakAge = 0.03;
	constexpr double Duration = 0.18;
	const double Age = World ? World->GetTimeSeconds() - KnuckleImpactStartedAt : -1.0;
	if (!World || World->IsPaused() || !FMath::IsFinite(Age) || Age < 0.0 || Age >= Duration || !CanPlayKnuckleImpact(*Character)
		|| InOutPOV.ProjectionMode != ECameraProjectionMode::Perspective
		|| !FMath::IsFinite(InOutPOV.FOV) || InOutPOV.Rotation.ContainsNaN())
	{
		KnuckleImpactPawn.Reset();
		return;
	}

	// Age is absolute, so multiple evaluations of the same frame produce the same result.
	const double Rise = FMath::Lerp(0.8, 1.0, FMath::Min(1.0, Age / PeakAge));
	const float Weight = static_cast<float>(Rise * (1.0 - FMath::SmoothStep(PeakAge, Duration, Age)));
	// Widen the view along the same center ray. Roll is around that ray.
	InOutPOV.FOV += FMath::Min(KnuckleImpactFov * Weight, FMath::Max(0.0f, 175.0f - InOutPOV.FOV));
	InOutPOV.Rotation.Roll = FRotator::NormalizeAxis(InOutPOV.Rotation.Roll + KnuckleImpactRoll * Weight);
}

#if !UE_BUILD_SHIPPING
bool ARogue10mCameraManager::GetKnuckleAuditBaseView(FMinimalViewInfo& Out) const
{
	const ARogue10mCharacter* Character = KnuckleAuditPawn.Get();
	const UWorld* World = GetWorld();
	if (KnuckleAuditFrame != GFrameCounter || !Character || !World || World->IsPaused()
		|| KnuckleAuditWorldTime != World->GetTimeSeconds() || !CanPlayKnuckleImpact(*Character))
	{
		return false;
	}
	Out = KnuckleAuditBaseView;
	return true;
}
#endif

void ARogue10mCameraManager::ApplyCameraModifiers(float DeltaTime, FMinimalViewInfo& InOutPOV)
{
	Super::ApplyCameraModifiers(DeltaTime, InOutPOV);
	ARogue10mCharacter* Character = PCOwner ? Cast<ARogue10mCharacter>(PCOwner->GetPawn()) : nullptr;
#if !UE_BUILD_SHIPPING
	// Compare against the exact draw POV. The spring arm can update again later in the frame.
	static const bool bKnuckleAudit = FParse::Param(FCommandLine::Get(), TEXT("RogueKnuckleComboStepQA"));
	const UWorld* AuditWorld = bKnuckleAudit ? GetWorld() : nullptr;
	if (AuditWorld && !AuditWorld->IsPaused() && Character && CanPlayKnuckleImpact(*Character)
		&& InOutPOV.ProjectionMode == ECameraProjectionMode::Perspective)
	{
		KnuckleAuditBaseView = InOutPOV;
		KnuckleAuditPawn = Character;
		KnuckleAuditWorldTime = AuditWorld->GetTimeSeconds();
		KnuckleAuditFrame = GFrameCounter;
	}
#endif
	ApplyKnuckleImpact(InOutPOV);

	if (Character && Character->GetAppearanceCameraComponent())
 { Character->GetAppearanceCameraComponent()->RefreshAppearanceCamera(); }
	URogue10mFirstPersonPresentationComponent* Presentation = Character
		? Character->GetFirstPersonPresentationComponent() : nullptr;
	if (LastFistPresentation.Get() != Presentation)
	{
		if (LastFistPresentation.IsValid()) { LastFistPresentation->ResetCameraMotion(); }
		LastFistPresentation = Presentation;
	}
	if (!Presentation || (Character && Character->IsThirdPersonGameplayActive()) || (Character && Character->GetAppearanceCameraComponent()
  && Character->GetAppearanceCameraComponent()->IsAppearanceCameraActive()))
	{
		return;
	}

	// A transition evaluates two view targets. Do not filter twice or affect a cutscene/debug view.
	static const FName DefaultStyle(TEXT("Default"));
	static const FName FirstPersonStyle(TEXT("FirstPerson"));
	const bool bFirstPersonStyle = CameraStyle.IsNone() || CameraStyle == DefaultStyle || CameraStyle == FirstPersonStyle;
	if (ViewTarget.Target != Character || PendingViewTarget.Target || !bFirstPersonStyle)
	{
		Presentation->ResetCameraMotion();
		return;
	}
	Presentation->ApplyBodyMotionToView(DeltaTime, InOutPOV);
}

void ARogue10mCameraManager::LimitViewPitch(FRotator& ViewRotation, float InViewPitchMin, float InViewPitchMax)
{
	const ARogue10mCharacter* Character = PCOwner ? Cast<ARogue10mCharacter>(PCOwner->GetPawn()) : nullptr;
	const URogue10mFirstPersonPresentationComponent* Presentation = Character
		? Character->GetFirstPersonPresentationComponent() : nullptr;
	static const FName DefaultStyle(TEXT("Default"));
	static const FName FirstPersonStyle(TEXT("FirstPerson"));
	const bool bFirstPersonStyle = CameraStyle.IsNone() || CameraStyle == DefaultStyle || CameraStyle == FirstPersonStyle;
	if (Character && Character->IsLocallyControlled() && ((Presentation && Presentation->IsFullBodyPresentationActive())
   || (Character->GetAppearanceCameraComponent() && Character->GetAppearanceCameraComponent()->IsAppearanceCameraActive()))
		&& ViewTarget.Target == Character && !PendingViewTarget.Target && bFirstPersonStyle && FMath::IsFinite(FullBodyViewPitchMin))
	{
		InViewPitchMin = FMath::Min(InViewPitchMin, FMath::Clamp(FullBodyViewPitchMin, -89.0f, -70.0f));
	}
	Super::LimitViewPitch(ViewRotation, InViewPitchMin, InViewPitchMax);
}

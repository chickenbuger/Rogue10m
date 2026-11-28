#include "Rogue10mMeleeVfxComponent.h"

#include "Animation/AnimInstance.h"
#include "Animation/AnimMontage.h"
#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Engine/HitResult.h"
#include "Engine/Scene.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialInterface.h"
#include "Math/RandomStream.h"
#include "NiagaraComponent.h"
#include "NiagaraFunctionLibrary.h"
#include "NiagaraSystem.h"
#include "ProceduralMeshComponent.h"
#include "Rogue10mAttackSkillData.h"
#include "Rogue10mMeleeVfxGeometry.h"
#include "UObject/ConstructorHelpers.h"

namespace
{
constexpr TCHAR MaterialPath[] = TEXT("/Game/Rogue10m/VFX/Character/Combat/Melee20261121/M_MeleeReadability.M_MeleeReadability");
constexpr TCHAR GroundScorchMaterialPath[] = TEXT("/Game/Rogue10m/VFX/Character/Combat/Melee20261121/M_KnuckleGroundScorch.M_KnuckleGroundScorch");
constexpr TCHAR GroundHazeSystemPath[] = TEXT("/Game/Rogue10m/VFX/Character/Combat/Knuckle/NS_KnuckleEnergy_FlurryGroundHaze.NS_KnuckleEnergy_FlurryGroundHaze");
constexpr TCHAR GroundDebrisMeshPath[] = TEXT("/Game/StarterContent/Props/SM_Rock.SM_Rock");
constexpr int32 MaxTrails = 4;
constexpr int32 MaxSamplesPerTrack = 24;
constexpr int32 MaxRanges = 4;
constexpr int32 MaxRangePoints = 96;
constexpr int32 MaxImpacts = 24;
constexpr int32 TrailSection = 0;
constexpr int32 RangeSection = 1;
constexpr int32 ImpactSection = 2;
constexpr int32 GroundWakeSection = 3;
constexpr int32 HandGatherSection = 4;
constexpr int32 FinisherGatherSection = 5;
constexpr int32 GroundWakeFilamentSection = 6;
constexpr double FinisherGatherLead = 0.590;
constexpr double FinisherGatherCollapseLead = 0.215;
constexpr double FinisherGatherEndLead = 0.018;
constexpr double FinisherChargeLightLead = 0.55;
constexpr double FinisherReleaseLightDuration = 0.185;
constexpr double FinisherReleaseLightDistance = 215.0;
constexpr float FinisherChargeLightRadius = 222.0f;
constexpr float FinisherReleaseLightRadius = 168.0f;
constexpr float FinisherReleaseTravelLumens = 560.0f;
constexpr int32 GroundScorchSection = 0;
constexpr double GroundWakeLiftCm = 3.8;
constexpr double GroundScorchLiftCm = 1.8;
constexpr double GroundWakeDuration = 0.46;
constexpr double GroundWakeFilamentDuration = 0.68;
constexpr double GroundScorchDuration = 0.82;
constexpr double GroundWakeDelay = 0.018;
constexpr double GroundSurfaceDeviationCm = 5.0;
constexpr double GroundWakeSampleSpacingCm = 22.0;
constexpr int32 GroundWakeMaxBranchSteps = 8;
constexpr int32 GroundWakeMaxSurfaceQueries = 320;
constexpr int32 MaxGroundWakeFilaments = 14;
constexpr int32 MaxGroundWakeFilamentQueries = 96;
constexpr double GroundHazeLiftCm = 17.0;
constexpr double GroundHazeDuration = 0.76;
constexpr double GroundHazeMaxStartLateness = 0.14;
constexpr double EmphasizedRangeDuration = 0.60;
constexpr int32 MaxGroundFragments = 48;
constexpr double GroundFragmentSettleSeconds = 0.060;
constexpr double GroundFragmentMaxStepCm = 24.0;

struct FGroundDebrisProfile
{
	int32 Count = 0;
	int32 Waves = 1;
	FVector2D Diameter;
	FVector2D Apex;
	FVector2D Distance;
	FVector2D FlightTime;
	float FanHalfAngle = 0.0f;
};

FGroundDebrisProfile GetGroundDebrisProfile(ERogue10mGroundDebrisStyle Style)
{
	switch (Style)
	{
	case ERogue10mGroundDebrisStyle::Low:
		return {7, 1, {10.0, 17.0}, {12.0, 28.0}, {45.0, 105.0}, {0.215, 0.290}, 78.0f};
	case ERogue10mGroundDebrisStyle::Burst:
		return {11, 1, {11.0, 20.0}, {24.0, 56.0}, {65.0, 145.0}, {0.255, 0.345}, 112.0f};
	case ERogue10mGroundDebrisStyle::Finisher:
		return {18, 3, {12.0, 23.0}, {27.0, 68.0}, {55.0, 155.0}, {0.265, 0.385}, 155.0f};
	default:
		return {};
	}
}

struct FGroundWakeSurfacePoint
{
	FVector Position;
	FVector Normal;
};

bool IsContinuousGround(const FGroundWakeSurfacePoint& A, const FGroundWakeSurfacePoint& B)
{
	const FVector Offset = B.Position - A.Position;
	// The tangent planes reject a ledge without limiting the rise of a continuous ramp.
	return FMath::Abs(FVector::DotProduct(Offset, A.Normal)) <= GroundSurfaceDeviationCm * A.Normal.Z
		&& FMath::Abs(FVector::DotProduct(Offset, B.Normal)) <= GroundSurfaceDeviationCm * B.Normal.Z;
}

double TrailDuration(int32 Tier) { return 0.15 + 0.03 * Tier; }
double RangeDuration(int32 Tier) { return 0.24 + 0.03 * Tier; }
double ImpactDuration(int32 Tier) { return 0.18 + 0.025 * Tier; }

float Fade(double Age, double Duration)
{
	return 1.0f - static_cast<float>(FMath::Clamp(Age / Duration, 0.0, 1.0));
}

FLinearColor Tint(bool bSword)
{
	return bSword ? FLinearColor(0.035f, 0.69f, 1.0f) : FLinearColor(1.0f, 0.38f, 0.055f);
}

FLinearColor Opacity(FLinearColor Color, float Alpha)
{
	Color.A = Alpha;
	return Color;
}

// A single depth-tested material reads interpolated vertex color and opacity.
// Every section is short-lived and can only submit geometry within the bounded event queues.
struct FCueGeometry
{
	explicit FCueGeometry(const FVector& InOrigin) : Origin(InOrigin) {}

	int32 AddVertex(const FVector& Point, const FLinearColor& Color)
	{
		Colors.Add(Color);
		return Vertices.Add(Point - Origin);
	}

	void Quad(const FVector& A, const FVector& B, const FVector& C, const FVector& D,
		const FLinearColor& CA, const FLinearColor& CB, const FLinearColor& CC, const FLinearColor& CD)
	{
		const int32 Start = AddVertex(A, CA);
		AddVertex(B, CB);
		AddVertex(C, CC);
		AddVertex(D, CD);
		Indices.Append({Start, Start + 1, Start + 2, Start + 1, Start + 3, Start + 2});
	}

	void Streak(const FVector& A, const FVector& B, const FVector& Side,
		const FLinearColor& Color, float AlphaA, float AlphaB)
	{
		const FLinearColor Clear = Opacity(Color, 0.0f);
		const FLinearColor CA = Opacity(Color, AlphaA);
		const FLinearColor CB = Opacity(Color, AlphaB);
		Quad(A - Side, A, B - Side, B, Clear, CA, Clear, CB);
		Quad(A, A + Side, B, B + Side, CA, Clear, CB, Clear);
	}

	void TexturedQuad(const FVector& A, const FVector& B, const FVector& C, const FVector& D,
		const FLinearColor& CA, const FLinearColor& CB, const FLinearColor& CC, const FLinearColor& CD,
		const FVector2D& UVMin, const FVector2D& UVMax)
	{
		Quad(A, B, C, D, CA, CB, CC, CD);
		UV0.Append({UVMin, FVector2D(UVMin.X, UVMax.Y), FVector2D(UVMax.X, UVMin.Y), UVMax});
	}

	void Submit(UProceduralMeshComponent& Mesh, int32 Section)
	{
		const FProcMeshSection* Existing = Mesh.GetProcMeshSection(Section);
		if (Vertices.IsEmpty())
		{
			if (Existing && !Existing->ProcVertexBuffer.IsEmpty())
			{
				Mesh.ClearMeshSection(Section);
			}
			return;
		}
		// Quad topology is shared by each cue. Reserving a small bucket avoids rebuilding
		// the scene proxy and empty collision setup whenever one ribbon sample arrives.
		const int32 Bucket = static_cast<int32>(FMath::RoundUpToPowerOfTwo(Vertices.Num()));
		const bool bReuseTopology = Existing && Existing->ProcVertexBuffer.Num() == Bucket;
		const FVector PaddingPosition = Vertices.Last() + Origin;
		while (Vertices.Num() < Bucket)
		{
			const int32 VertexIndex = Vertices.Num();
			AddVertex(PaddingPosition, FLinearColor::Transparent);
			AddVertex(PaddingPosition, FLinearColor::Transparent);
			AddVertex(PaddingPosition, FLinearColor::Transparent);
			AddVertex(PaddingPosition, FLinearColor::Transparent);
			if (!bReuseTopology)
			{
				Indices.Append({VertexIndex, VertexIndex + 1, VertexIndex + 2,
					VertexIndex + 1, VertexIndex + 3, VertexIndex + 2});
			}
		}
		if (!UV0.IsEmpty())
		{
			UV0.SetNumZeroed(Bucket);
		}
		if (bReuseTopology)
		{
			Mesh.UpdateMeshSection_LinearColor(Section, Vertices, TArray<FVector>(), UV0,
				Colors, TArray<FProcMeshTangent>(), false);
			return;
		}
		Mesh.CreateMeshSection_LinearColor(Section, Vertices, Indices,
			TArray<FVector>(), UV0, Colors, TArray<FProcMeshTangent>(), false);
	}

	FVector Origin;
	TArray<FVector> Vertices;
	TArray<int32> Indices;
	TArray<FLinearColor> Colors;
	TArray<FVector2D> UV0;
};

UProceduralMeshComponent* NewCueMesh(AActor& Owner, FName Name, int32 SortPriority)
{
	UProceduralMeshComponent* Mesh = NewObject<UProceduralMeshComponent>(&Owner, Name, RF_Transient);
	Mesh->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	Mesh->SetGenerateOverlapEvents(false);
	Mesh->SetCanEverAffectNavigation(false);
	Mesh->SetCastShadow(false);
	Mesh->SetReceivesDecals(false);
	Mesh->SetTranslucentSortPriority(SortPriority);
	Mesh->SetWorldLocation(Owner.GetActorLocation());
	return Mesh;
}

void DrawEmphasizedRange(FCueGeometry& Geometry, const TArray<FVector>& Outline, float Alpha)
{
	const FLinearColor Border(0.12f, 0.96f, 0.63f);
	const FLinearColor Band(0.01f, 0.66f, 0.39f);
	const FLinearColor OuterColor = Opacity(Border, 0.82f * Alpha);
	const FLinearColor InnerColor = Opacity(Band, 0.28f * Alpha);
	const FLinearColor Clear = Opacity(Band, 0.0f);
	FVector Center = FVector::ZeroVector;
	for (const FVector& Point : Outline)
	{
		Center += Point;
	}
	Center /= Outline.Num();

	// Keep the visible edge on the query boundary. The short band fades inward, using the
	// projected height of each endpoint so it follows the outline on uneven ground.
	const auto Inset = [&Center](const FVector& Point, double Fraction)
	{
		FVector Inner = FMath::Lerp(Point, Center, Fraction);
		Inner.Z = Point.Z;
		return Inner;
	};
	for (int32 Index = 0; Index < Outline.Num(); ++Index)
	{
		const FVector& A = Outline[Index];
		const FVector& B = Outline[(Index + 1) % Outline.Num()];
		const FVector EdgeA = Inset(A, 0.075);
		const FVector EdgeB = Inset(B, 0.075);
		Geometry.Quad(A, EdgeA, B, EdgeB, OuterColor, InnerColor, OuterColor, InnerColor);
		Geometry.Quad(EdgeA, Inset(A, 0.23), EdgeB, Inset(B, 0.23), InnerColor, Clear, InnerColor, Clear);
	}
}

bool IsValidRangeOutline(const TArray<FVector>& Outline)
{
	return Outline.Num() >= 3 && Outline.Num() <= MaxRangePoints
		&& !Outline.ContainsByPredicate([](const FVector& Point) { return Point.ContainsNaN(); });
}

void DrawReviewRange(FCueGeometry& Geometry, const TArray<FVector>& Outline, const FLinearColor& Tint,
	float EdgeAlpha, float FillAlpha, double EdgeWidth, double Lift)
{
	FVector Center = FVector::ZeroVector;
	for (const FVector& Point : Outline)
	{
		Center += Point;
	}
	Center = Center / Outline.Num() + FVector::UpVector * Lift;
	const FVector Offset = FVector::UpVector * Lift;
	const FLinearColor Fill = Opacity(Tint, FillAlpha);
	const FLinearColor Edge = Opacity(Tint, EdgeAlpha);

	// The projected boxes, circles and sectors are convex. Keep the brighter band inside the query.
	for (int32 Index = 0; Index < Outline.Num(); ++Index)
	{
		const FVector A = Outline[Index] + Offset;
		const FVector B = Outline[(Index + 1) % Outline.Num()] + Offset;
		const double InsetA = FMath::Min(0.16, EdgeWidth / FMath::Max(1.0, FVector::Distance(A, Center)));
		const double InsetB = FMath::Min(0.16, EdgeWidth / FMath::Max(1.0, FVector::Distance(B, Center)));
		const FVector InnerA = FMath::Lerp(A, Center, InsetA);
		const FVector InnerB = FMath::Lerp(B, Center, InsetB);
		Geometry.Quad(A, InnerA, B, InnerB, Edge, Fill, Edge, Fill);
		Geometry.Quad(InnerA, Center, InnerB, Center, Fill, Fill, Fill, Fill);
	}
}

void DrawReviewDirection(FCueGeometry& Geometry, const TArray<FVector>& Outline, const FVector& Direction,
	const FLinearColor& Tint)
{
	if (Outline.Num() != 4 || Direction.IsNearlyZero())
	{
		return;
	}
	// The review uses a flat, unpitched box for directional attacks and projectile paths.
	const FVector Center = (Outline[0] + Outline[2]) * 0.5;
	const FVector Side = FVector::CrossProduct(FVector::UpVector, Direction);
	const FVector Corner = Outline[0] - Center;
	const double HalfLength = FMath::Abs(FVector::DotProduct(Corner, Direction));
	const double HalfWidth = FMath::Abs(FVector::DotProduct(Corner, Side));
	const double Arm = FMath::Min3(14.0, HalfLength * 0.18, HalfWidth * 0.32);
	if (Arm < 1.0)
	{
		return;
	}
	const double LineWidth = FMath::Min(2.5, Arm * 0.25);
	for (const double Placement : {-0.20, 0.38})
	{
		const FVector Tip = Center + Direction * (HalfLength * Placement);
		for (const double Sign : {-1.0, 1.0})
		{
			const FVector Tail = Tip - Direction * Arm + Side * (Sign * Arm * 0.7);
			const FVector CrossLine = FVector::CrossProduct(FVector::UpVector, (Tip - Tail).GetSafeNormal());
			Geometry.Streak(Tail, Tip, CrossLine * LineWidth, Tint, 0.62f, 0.78f);
		}
	}
}

void DrawOpeningPalmGlow(FCueGeometry& Geometry, const FVector& Palm, const FVector& Forward,
	const FVector& Side, double Radius, double Phase, float Alpha)
{
	const FLinearColor Core = Opacity(FLinearColor(0.80f, 0.92f, 1.0f), 0.37f * Alpha);
	const FLinearColor Aura = Opacity(FLinearColor(0.16f, 0.43f, 1.0f), 0.13f * Alpha);
	const FLinearColor Clear = Opacity(Aura, 0.0f);
	// Intersect soft layers around the wrist so the glow has visible depth around the core.
	for (int32 Layer = 0; Layer < 3; ++Layer)
	{
		const double Turn = Phase + Layer * (UE_DOUBLE_PI / 3.0);
		const FVector Axis = Forward * FMath::Cos(Turn) + Side * FMath::Sin(Turn);
		const FVector Lift = (FVector::UpVector * 0.88 + FVector::CrossProduct(FVector::UpVector, Axis) * 0.34)
			.GetSafeNormal();
		const FVector Center = Palm + Axis * ((Layer - 1) * 4.0);
		const auto Point = [&](int32 Index)
		{
			const double Angle = Index * (UE_DOUBLE_PI / 6.0);
			const double Envelope = Radius * (0.93 + 0.065 * FMath::Sin(3.0 * Angle + Turn));
			return Center + (Axis * FMath::Cos(Angle) + Lift * (0.82 * FMath::Sin(Angle))) * Envelope;
		};
		for (int32 Segment = 0; Segment < 12; ++Segment)
		{
			const FVector OuterA = Point(Segment);
			const FVector OuterB = Point(Segment + 1);
			const FVector InnerA = FMath::Lerp(Center, OuterA, 0.38);
			const FVector InnerB = FMath::Lerp(Center, OuterB, 0.38);
			Geometry.Quad(Center, InnerA, Center, InnerB, Core, Aura, Core, Aura);
			Geometry.Quad(InnerA, OuterA, InnerB, OuterB, Aura, Clear, Aura, Clear);
		}
	}
}

void DrawFinisherGather(FCueGeometry& Geometry, const USkeletalMeshComponent& Mesh, double SecondsToContact,
	double Lead, double CollapseLead)
{
	if (SecondsToContact >= Lead || SecondsToContact <= FinisherGatherEndLead)
	{
		return;
	}
	static const FName PelvisBone(TEXT("pelvis"));
	static const FName UpperSpineBone(TEXT("spine_05"));
	static const FName SpineBone(TEXT("spine_03"));
	static const FName RightHandBone(TEXT("hand_r"));
	const FVector Up = FVector::UpVector;
	const FVector Palm = Mesh.GetSocketLocation(RightHandBone);
	const FVector Pelvis = Mesh.DoesSocketExist(PelvisBone) ? Mesh.GetSocketLocation(PelvisBone) : Palm - Up * 48.0;
	const FVector Chest = Mesh.DoesSocketExist(UpperSpineBone) ? Mesh.GetSocketLocation(UpperSpineBone)
		: Mesh.DoesSocketExist(SpineBone) ? Mesh.GetSocketLocation(SpineBone) : Pelvis + Up * 45.0;
	const FVector Torso = FMath::Lerp(Pelvis, Chest, 0.63);
	const FVector Radial = (Palm - Torso).GetSafeNormal2D(SMALL_NUMBER, FVector::ForwardVector);
	const FVector Across = FVector::CrossProduct(Up, Radial);

	const double Progress = (Lead - SecondsToContact) / (Lead - FinisherGatherEndLead);
	// Opening the torso arcs earlier leaves the hand convergence timed against release.
	const double CollapseProgress = FMath::Clamp((CollapseLead - SecondsToContact)
		/ (CollapseLead - FinisherGatherEndLead), 0.0, 1.0);
	const double Converge = FMath::SmoothStep(0.0, 0.96, CollapseProgress);
	const double Expand = FMath::Lerp(0.74, 1.0, FMath::SmoothStep(0.0, 0.24, Progress));
	const double Scale = Expand * FMath::Lerp(1.0, 0.09, Converge);
	const FVector Center = FMath::Lerp(Torso, Palm, Converge);
	const float Alpha = static_cast<float>(FMath::SmoothStep(0.0, 0.16, Progress)
		* (1.0 - FMath::SmoothStep(0.73, 1.0, CollapseProgress)));
	const FLinearColor Amber(1.0f, 0.42f, 0.045f);
	const FLinearColor Gold(1.0f, 0.72f, 0.24f);
	const FLinearColor Core(1.0f, 0.92f, 0.67f);

	const auto DrawArc = [&](double OrbitRadius, double Turn, double Sweep, double Rise, double Drop,
		int32 SegmentCount, float Strength)
	{
		const auto Point = [&](int32 Index)
		{
			const double T = static_cast<double>(Index) / SegmentCount;
			const double Angle = Turn + (T - 0.5) * Sweep;
			const double Wave = FMath::Sin(Angle);
			const double Radius = OrbitRadius * (1.0 + 0.07 * FMath::Sin(4.0 * Angle + Turn)
				+ 0.025 * FMath::Sin(11.0 * Angle));
			const FVector Offset = Radius * (Radial * FMath::Cos(Angle) + Across * (0.76 * Wave))
				+ Across * (22.0 * (T - 0.5) + 6.0 * FMath::Sin(2.0 * Angle))
				+ Up * (Drop + Rise * Wave + 29.0 * (T - 0.5) + 6.0 * FMath::Sin(3.0 * Angle));
			return FMath::Lerp(Center + Offset * Scale, Palm, Converge * FMath::SmoothStep(0.77, 1.0, T));
		};
		const auto OpacityAt = [&](int32 Index)
		{
			const double T = static_cast<double>(Index) / SegmentCount;
			const double Taper = FMath::SmoothStep(0.0, 0.16, T) * (1.0 - FMath::SmoothStep(0.85, 1.0, T));
			return Alpha * Strength * static_cast<float>(Taper * (0.74 + 0.26 * FMath::Sin(T * 15.0 + Turn)));
		};
		FVector A = Point(0);
		float StartAlpha = OpacityAt(0);
		for (int32 Segment = 0; Segment < SegmentCount; ++Segment)
		{
			const FVector B = Point(Segment + 1);
			const FVector Axis = (B - A).GetSafeNormal();
			const FVector Side = FVector::CrossProduct(Axis, Up).GetSafeNormal(SMALL_NUMBER, Across);
			const FVector Depth = FVector::CrossProduct(Axis, Side).GetSafeNormal();
			const double Width = FMath::Lerp(1.0, 0.55, Converge) * (0.86 + 0.14 * FMath::Cos(Turn + Segment * 1.9));
			const float EndAlpha = OpacityAt(Segment + 1);
			// Crossed, world-space strokes preserve the sweep from the front and side.
			Geometry.Streak(A, B, Side * (9.2 * Width), Amber, StartAlpha * 0.54f, EndAlpha * 0.54f);
			Geometry.Streak(A, B, Side * (2.9 * Width), Core, StartAlpha, EndAlpha);
			Geometry.Streak(A, B, Depth * (2.9 * Width), Gold, StartAlpha, EndAlpha);
			if (Segment % 7 == 3)
			{
				const FVector Out = (B - Center).GetSafeNormal();
				const FVector TurnPoint = B + (Out * 10.0 + Axis * 3.0) * Scale;
				const FVector Tip = TurnPoint + (Out * 4.0 + Axis * 12.0) * Scale;
				const FVector SparkWidth = Depth * (1.4 * Width);
				Geometry.Streak(B, TurnPoint, SparkWidth, Gold, EndAlpha, EndAlpha * 0.72f);
				Geometry.Streak(TurnPoint, Tip, SparkWidth, Gold, EndAlpha * 0.72f, 0.0f);
			}
			A = B;
			StartAlpha = EndAlpha;
		}
	};
	DrawArc(82.0, 0.68 + Progress * 6.1, 5.42, 55.0, 0.0, 24, 1.0f);
	DrawArc(70.0, 1.95 + Progress * 4.6, 4.32, 13.0, -35.0, 14, 0.60f);
}
}

URogue10mMeleeVfxComponent::URogue10mMeleeVfxComponent()
{
	PrimaryComponentTick.bCanEverTick = true;
	PrimaryComponentTick.bStartWithTickEnabled = false;
	// Rendered mesh bone finalization and weapon grip updates precede presentation sampling.
	PrimaryComponentTick.TickGroup = TG_PostUpdateWork;

	static ConstructorHelpers::FObjectFinderOptional<UMaterialInterface> Material(MaterialPath, LOAD_NoWarn);
	static ConstructorHelpers::FObjectFinderOptional<UMaterialInterface> ScorchMaterial(GroundScorchMaterialPath, LOAD_NoWarn);
	static ConstructorHelpers::FObjectFinderOptional<UNiagaraSystem> HazeSystem(GroundHazeSystemPath, LOAD_NoWarn);
	static ConstructorHelpers::FObjectFinderOptional<UStaticMesh> DebrisMesh(GroundDebrisMeshPath, LOAD_NoWarn);
	CueMaterial = Material.Get();
	GroundScorchMaterial = ScorchMaterial.Get();
	GroundHazeSystem = HazeSystem.Get();
	GroundDebrisMesh = DebrisMesh.Get();
}

bool URogue10mMeleeVfxComponent::EnsureMesh()
{
	if (CueMesh)
	{
		return true;
	}
	AActor* Owner = GetOwner();
	if (!Owner || !GetWorld() || GetWorld()->GetNetMode() == NM_DedicatedServer)
	{
		return false;
	}
	if (!CueMaterial)
	{
		CueMaterial = LoadObject<UMaterialInterface>(nullptr, MaterialPath, nullptr, LOAD_NoWarn);
		if (!CueMaterial)
		{
			return false;
		}
	}

	CueMesh = NewCueMesh(*Owner, TEXT("MeleeVfxMesh"), 1);
	CueMesh->ComponentTags.Add(TEXT("Rogue10m.MeleeVfx"));
	CueMesh->SetMaterial(TrailSection, CueMaterial);
	CueMesh->SetMaterial(RangeSection, CueMaterial);
	CueMesh->SetMaterial(ImpactSection, CueMaterial);
	CueMesh->SetMaterial(GroundWakeSection, CueMaterial);
	CueMesh->SetMaterial(GroundWakeFilamentSection, CueMaterial);
	CueMesh->SetMaterial(HandGatherSection, CueMaterial);
	CueMesh->SetMaterial(FinisherGatherSection, CueMaterial);
	CueMesh->RegisterComponent();
	return true;
}

void URogue10mMeleeVfxComponent::BeginTrail(uint32 ExecutionId, UAnimInstance* AnimInstance, UAnimMontage* Montage,
	int32 MontageInstanceId, USkeletalMeshComponent* BodyMesh, UStaticMeshComponent* BladeMesh,
	FName PrimarySocket, FName SecondarySocket, int32 Tier, bool bSword, float SecondsToFirstContact, bool bReducedOverlay)
{
	if (!AnimInstance || !Montage || MontageInstanceId == INDEX_NONE || !BodyMesh
		|| (bSword ? !BladeMesh : !BodyMesh->DoesSocketExist(PrimarySocket)) || !EnsureMesh())
	{
		return;
	}
	EndTrail(ExecutionId);
	if (Trails.Num() == MaxTrails)
	{
		Trails.RemoveAt(0, EAllowShrinking::No);
	}
	FTrail& Trail = Trails.AddDefaulted_GetRef();
	Trail.ExecutionId = ExecutionId;
	Trail.Animation = AnimInstance;
	Trail.Montage = Montage;
	Trail.MontageInstanceId = MontageInstanceId;
	Trail.Body = BodyMesh;
	Trail.Blade = BladeMesh;
	Trail.PrimarySocket = PrimarySocket;
	Trail.SecondarySocket = SecondarySocket;
	Trail.Tier = FMath::Clamp(Tier, 0, 3);
	Trail.bSword = bSword;
	Trail.bReducedOverlay = bReducedOverlay;
	const float Windup = FMath::IsFinite(SecondsToFirstContact) ? SecondsToFirstContact : 0.0f;
	Trail.CaptureAfter = GetWorld()->GetTimeSeconds() + FMath::Max(0.f, Windup - (bSword ? 0.145f : 0.105f));
	SetComponentTickEnabled(true);
}

void URogue10mMeleeVfxComponent::EndTrail(uint32 ExecutionId)
{
	EndHandGather(ExecutionId);
	for (FTrail& Trail : Trails)
	{
		if (ExecutionId == 0 || Trail.ExecutionId == ExecutionId)
		{
			Trail.bTracking = false;
		}
	}
}

void URogue10mMeleeVfxComponent::ShowRange(const TArray<FVector>& WorldPolyline, int32 Tier, bool bSword,
	bool bEmphasized, float DurationOverride, uint32 ExecutionId)
{
	if (!IsValidRangeOutline(WorldPolyline) || !EnsureMesh())
	{
		return;
	}
	const int32 ClampedTier = FMath::Clamp(Tier, 0, 3);
	const double DefaultDuration = bEmphasized ? EmphasizedRangeDuration : RangeDuration(ClampedTier);
	const double Duration = FMath::IsFinite(DurationOverride) && DurationOverride > 0.0f
		? DurationOverride : DefaultDuration;
	FRangeCue Cue{WorldPolyline, GetWorld()->GetTimeSeconds(), Duration, ClampedTier, bSword, bEmphasized, ExecutionId};
	const int32 Existing = ExecutionId == 0 ? INDEX_NONE : Ranges.IndexOfByPredicate(
		[ExecutionId](const FRangeCue& Range) { return Range.ExecutionId == ExecutionId; });
	if (Existing != INDEX_NONE)
	{
		Ranges.RemoveAt(Existing, EAllowShrinking::No);
	}
	else if (Ranges.Num() == MaxRanges)
	{
		Ranges.RemoveAt(0, EAllowShrinking::No);
	}
	Ranges.Add(MoveTemp(Cue));
	SetComponentTickEnabled(true);
}

void URogue10mMeleeVfxComponent::SetReviewRange(const TArray<FVector>& WorldPolyline, bool bProjectile,
	const FVector& Direction)
{
	AActor* Owner = GetOwner();
	if (!Owner || !CueMaterial || !IsValidRangeOutline(WorldPolyline))
	{
		return;
	}
	if (!ReviewRangeMesh)
	{
		ReviewRangeMesh = NewCueMesh(*Owner, TEXT("SkillReviewAttackRange"), 1);
		ReviewRangeMesh->SetMaterial(0, CueMaterial);
		ReviewRangeMesh->RegisterComponent();
	}
	else if (ReviewRangeMesh->GetNumSections() > 1)
	{
		// A hidden section still contributes to bounds until its previous footprint is cleared.
		ReviewRangeMesh->ClearMeshSection(1);
		ReviewRangeMesh->SetMeshSectionVisible(1, false);
	}
	FCueGeometry Geometry(ReviewRangeMesh->GetComponentLocation());
	const FLinearColor Tint = bProjectile ? FLinearColor(0.14f, 0.60f, 0.82f) : FLinearColor(0.035f, 0.76f, 0.47f);
	DrawReviewRange(Geometry, WorldPolyline, Tint, 0.83f, 0.025f, 7.0, 0.0);
	DrawReviewDirection(Geometry, WorldPolyline, Direction, Tint);
	Geometry.Submit(*ReviewRangeMesh, 0);
}

void URogue10mMeleeVfxComponent::SetReviewRangeVisible(bool bVisible)
{
	if (ReviewRangeMesh)
	{
		ReviewRangeMesh->SetVisibility(bVisible);
	}
}

void URogue10mMeleeVfxComponent::ShowReviewRangePulse(const TArray<FVector>& WorldPolyline)
{
	if (!ReviewRangeMesh || !IsValidRangeOutline(WorldPolyline))
	{
		return;
	}
	ReviewRangeMesh->SetMaterial(1, CueMaterial);
	FCueGeometry Geometry(ReviewRangeMesh->GetComponentLocation());
	DrawReviewRange(Geometry, WorldPolyline, FLinearColor(0.07f, 0.31f, 0.98f), 0.96f, 0.10f, 9.0, 0.15);
	Geometry.Submit(*ReviewRangeMesh, 1);
	ReviewRangeMesh->SetMeshSectionVisible(1, true);
}

void URogue10mMeleeVfxComponent::HideReviewRangePulse()
{
	if (ReviewRangeMesh)
	{
		ReviewRangeMesh->SetMeshSectionVisible(1, false);
	}
}

void URogue10mMeleeVfxComponent::ShowImpact(const FVector& WorldPoint, const FVector& SurfaceNormal,
	int32 Tier, bool bSword, bool bReducedOverlay)
{
	if (WorldPoint.ContainsNaN() || SurfaceNormal.ContainsNaN() || !EnsureMesh())
	{
		return;
	}
	if (Impacts.Num() == MaxImpacts)
	{
		Impacts.RemoveAt(0, EAllowShrinking::No);
	}
	Impacts.Add({WorldPoint, SurfaceNormal.GetSafeNormal(), GetWorld()->GetTimeSeconds(),
		FMath::Clamp(Tier, 0, 3), bSword, bReducedOverlay});
	SetComponentTickEnabled(true);
}

void URogue10mMeleeVfxComponent::AddTrailSample(FTrailTrack& Track, FTrailSample Sample, double MinimumSpeed)
{
	if (Sample.Base.ContainsNaN() || Sample.Tip.ContainsNaN())
	{
		Track.Previous.Reset();
		return;
	}
	if (Track.Previous)
	{
		const FTrailSample& Previous = Track.Previous.GetValue();
		const double Delta = Sample.Time - Previous.Time;
		const double Travel = FMath::Max(FVector::Distance(Previous.Base, Sample.Base), FVector::Distance(Previous.Tip, Sample.Tip));
		// A quiet pose, hitch or teleport starts a separate strip on the next real motion.
		if (Delta > 0.0 && Delta <= 0.085 && Travel <= 120.0 && Travel >= FMath::Max(0.6, MinimumSpeed * Delta))
		{
			if (Track.Samples.IsEmpty() || Track.Samples.Last().Time != Previous.Time)
			{
				Track.Samples.Add(Previous);
			}
			FTrailSample Connected = Sample;
			Connected.bConnect = true;
			Track.Samples.Add(Connected);
			if (Track.Samples.Num() > MaxSamplesPerTrack)
			{
				Track.Samples.RemoveAt(0, Track.Samples.Num() - MaxSamplesPerTrack, EAllowShrinking::No);
			}
		}
	}
	Track.Previous = Sample;
}

void URogue10mMeleeVfxComponent::SampleTrails(double Now)
{
	for (FTrail& Trail : Trails)
	{
		const double Oldest = Now - TrailDuration(Trail.Tier);
		const auto Expired = [Oldest](const FTrailSample& Sample) { return Sample.Time <= Oldest; };
		Trail.Primary.Samples.RemoveAll(Expired);
		Trail.Secondary.Samples.RemoveAll(Expired);
		if (!Trail.bTracking)
		{
			continue;
		}

		UAnimInstance* Animation = Trail.Animation.Get();
		const UAnimMontage* Montage = Trail.Montage.Get();
		USkeletalMeshComponent* Body = Trail.Body.Get();
		const FAnimMontageInstance* Instance = Animation && Montage
			? Animation->GetActiveInstanceForMontage(Montage) : nullptr;
		if (!Body || !Instance || Instance->GetInstanceID() != Trail.MontageInstanceId || !Instance->IsPlaying())
		{
			Trail.bTracking = false;
			continue;
		}
		if (Now < Trail.CaptureAfter)
		{
			continue;
		}
		if (Trail.bSword)
		{
			UStaticMeshComponent* Blade = Trail.Blade.Get();
			FTrailSample Sample;
			Sample.Time = Now;
			if (Blade && Blade->IsVisible() && Rogue10m::MeleeVfx::GetBladeSegment(*Blade, Sample.Base, Sample.Tip))
			{
				AddTrailSample(Trail.Primary, Sample, 125.0);
			}
			else
			{
				Trail.bTracking = false;
			}
			continue;
		}

		const auto SampleHand = [Body, Now](FName Socket, FTrailTrack& Track)
		{
			if (!Socket.IsNone() && Body->DoesSocketExist(Socket))
			{
				const FVector Center = Body->GetSocketLocation(Socket);
				AddTrailSample(Track, {Center, Center, Now}, 105.0);
			}
		};
		SampleHand(Trail.PrimarySocket, Trail.Primary);
		if (Trail.SecondarySocket != Trail.PrimarySocket)
		{
			SampleHand(Trail.SecondarySocket, Trail.Secondary);
		}
	}
	Trails.RemoveAll([](const FTrail& Trail)
	{
		return !Trail.bTracking && Trail.Primary.Samples.IsEmpty() && Trail.Secondary.Samples.IsEmpty();
	});
}

void URogue10mMeleeVfxComponent::DrawCues(double Now)
{
	const FVector Origin = GetOwner()->GetActorLocation();
	const APlayerCameraManager* Camera = UGameplayStatics::GetPlayerCameraManager(this, 0);
	const FVector CameraPoint = Camera ? Camera->GetCameraLocation() : Origin + FVector(-260.0, 0.0, 160.0);
	CueMesh->SetWorldLocation(Origin);

	FCueGeometry TrailGeometry(Origin);
	for (const FTrail& Trail : Trails)
	{
		const FLinearColor Color = Tint(Trail.bSword);
		const auto BlendSample = [](const FTrailSample& A, const FTrailSample& B, double T)
		{
			return FTrailSample{FMath::Lerp(A.Base, B.Base, T), FMath::Lerp(A.Tip, B.Tip, T), FMath::Lerp(A.Time, B.Time, T)};
		};
		const auto SampleOpacity = [Now, &Trail](const FTrailSample& Sample)
		{
			return FMath::SmoothStep(0.f, 1.f, Fade(Now - Sample.Time, TrailDuration(Trail.Tier)));
		};
		const auto DrawSpan = [&](const FTrailSample& A, const FTrailSample& B, float FadeA, float FadeB)
		{
			if (Trail.bSword)
			{
				// Both layers lie in the local blade span. A feathered boundary keeps the blade tip sharp.
				const double InnerEdge = 0.75 - 0.13 * Trail.Tier;
				const FVector RootA = FMath::Lerp(A.Base, A.Tip, InnerEdge);
				const FVector RootB = FMath::Lerp(B.Base, B.Tip, InnerEdge);
				const FVector EdgeA = FMath::Lerp(A.Base, A.Tip, 0.95);
				const FVector EdgeB = FMath::Lerp(B.Base, B.Tip, 0.95);
				const float Fill = 0.17f + 0.045f * Trail.Tier;
				const FLinearColor EdgeColor = FMath::Lerp(Color, FLinearColor::White, 0.16f);
				TrailGeometry.Quad(RootA, EdgeA, RootB, EdgeB, Opacity(Color, 0.0f), Opacity(Color, Fill * FadeA),
					Opacity(Color, 0.0f), Opacity(Color, Fill * FadeB));
				TrailGeometry.Quad(EdgeA, A.Tip, EdgeB, B.Tip, Opacity(Color, Fill * FadeA), Opacity(Color, 0.0f),
					Opacity(Color, Fill * FadeB), Opacity(Color, 0.0f));
				const FVector CoreA = FMath::Lerp(A.Base, A.Tip, 0.94);
				const FVector CoreB = FMath::Lerp(B.Base, B.Tip, 0.94);
				const FVector Side = ((A.Tip - A.Base) + (B.Tip - B.Base)).GetSafeNormal() * 2.0;
				TrailGeometry.Streak(CoreA, CoreB, Side, EdgeColor, 0.57f * FadeA, 0.57f * FadeB);
				if (Trail.Tier >= 2)
				{
					const FVector InnerA = FMath::Lerp(A.Base, A.Tip, 0.74);
					const FVector InnerB = FMath::Lerp(B.Base, B.Tip, 0.74);
					TrailGeometry.Streak(InnerA, InnerB, Side * 0.7, Color, 0.28f * FadeA, 0.28f * FadeB);
				}
				return;
			}

			const FVector Center = (A.Base + B.Base) * 0.5;
			const FVector Side = FVector::CrossProduct(B.Base - A.Base, CameraPoint - Center).GetSafeNormal();
			const double Width = (4.5 + 1.5 * Trail.Tier) * (Trail.bReducedOverlay ? 0.65 : 1.0);
			const float OpacityScale = Trail.bReducedOverlay ? 0.35f : 1.0f;
			TrailGeometry.Streak(A.Base, B.Base, Side * Width,
				Color, 0.70f * OpacityScale * FadeA, 0.70f * OpacityScale * FadeB);
			if (Trail.Tier >= 1)
			{
				const FLinearColor WarmCore = FMath::Lerp(Color, FLinearColor::White, 0.40f);
				TrailGeometry.Streak(A.Base, B.Base, Side * 1.7, WarmCore,
					0.28f * OpacityScale * FadeA, 0.28f * OpacityScale * FadeB);
			}
			if (!Trail.bReducedOverlay && Trail.Tier >= 2)
			{
				const FVector Accent = Side * (7.0 + Trail.Tier);
				TrailGeometry.Streak(A.Base + Accent, B.Base + Accent, Side * 1.7, Color,
					0.37f * FadeA, 0.37f * FadeB);
			}
			if (!Trail.bReducedOverlay && Trail.Tier >= 3)
			{
				const FVector Accent = Side * -8.0;
				TrailGeometry.Streak(A.Base + Accent, B.Base + Accent, Side * 1.2, Color,
					0.30f * FadeA, 0.30f * FadeB);
			}
		};
		const auto DrawTrack = [&](const FTrailTrack& Track)
		{
			for (int32 Index = 1; Index < Track.Samples.Num(); ++Index)
			{
				const FTrailSample& A = Track.Samples[Index - 1];
				const FTrailSample& B = Track.Samples[Index];
				if (!B.bConnect)
				{
					continue;
				}
				const bool bStart = Index == 1 || !A.bConnect;
				const bool bEnd = Index + 1 == Track.Samples.Num() || !Track.Samples[Index + 1].bConnect;
				const FTrailSample Left = bStart ? A : BlendSample(A, B, 0.26);
				const FTrailSample Right = bEnd ? B : BlendSample(A, B, 0.74);
				if (bStart || bEnd)
				{
					const FTrailSample Middle = BlendSample(A, B, 0.5);
					DrawSpan(Left, Middle, bStart ? 0.f : SampleOpacity(Left), SampleOpacity(Middle));
					DrawSpan(Middle, Right, SampleOpacity(Middle), bEnd ? 0.f : SampleOpacity(Right));
				}
				else
				{
					DrawSpan(Left, Right, SampleOpacity(Left), SampleOpacity(Right));
				}
				if (!bEnd)
				{
					// Cut each corner within the sampled triangle, avoiding extrapolation beyond the blade.
					const FTrailSample Join = BlendSample(B, Track.Samples[Index + 1], 0.26);
					const FTrailSample Middle = BlendSample(BlendSample(Right, B, 0.5), BlendSample(B, Join, 0.5), 0.5);
					DrawSpan(Right, Middle, SampleOpacity(Right), SampleOpacity(Middle));
					DrawSpan(Middle, Join, SampleOpacity(Middle), SampleOpacity(Join));
				}
			}
		};
		DrawTrack(Trail.Primary);
		DrawTrack(Trail.Secondary);
	}
	TrailGeometry.Submit(*CueMesh, TrailSection);

	FCueGeometry RangeGeometry(Origin);
	for (const FRangeCue& Range : Ranges)
	{
		const double Age = Now - Range.Time;
		if (Range.bEmphasized)
		{
			const float Progress = static_cast<float>(Age / Range.Duration);
			const float Alpha = 1.0f - FMath::SmoothStep(0.52f, 1.0f, Progress);
			DrawEmphasizedRange(RangeGeometry, Range.Outline, Alpha);
			continue;
		}

		const float Alpha = Fade(Age, Range.Duration) * (0.31f + 0.04f * Range.Tier);
		const FLinearColor Color = Tint(Range.bSword);
		double Perimeter = 0.0;
		for (int32 Index = 0; Index < Range.Outline.Num(); ++Index)
		{
			Perimeter += FVector::Distance(Range.Outline[Index], Range.Outline[(Index + 1) % Range.Outline.Num()]);
		}
		if (Perimeter < 1.0)
		{
			continue;
		}
		const int32 Accents = FMath::Clamp(FMath::RoundToInt(Perimeter / 70.0), 3, 9);
		const double Wavelength = Perimeter / Accents;
		const auto EdgeOpacity = [Alpha, Wavelength](double Distance)
		{
			const double Crest = 0.5 + 0.5 * FMath::Cos(2.0 * UE_PI * Distance / Wavelength);
			return Alpha * static_cast<float>(0.42 + 0.58 * Crest * Crest);
		};
		double Distance = 0.0;
		for (int32 Index = 0; Index < Range.Outline.Num(); ++Index)
		{
			const FVector& A = Range.Outline[Index];
			const FVector& B = Range.Outline[(Index + 1) % Range.Outline.Num()];
			const FVector Side = FVector::CrossProduct(FVector::UpVector, B - A).GetSafeNormal();
			const double Length = FVector::Distance(A, B);
			const int32 Steps = FMath::Max(1, FMath::CeilToInt(Length * 4.0 / Wavelength));
			for (int32 Step = 0; Step < Steps; ++Step)
			{
				const double Left = static_cast<double>(Step) / Steps;
				const double Right = static_cast<double>(Step + 1) / Steps;
				RangeGeometry.Streak(FMath::Lerp(A, B, Left), FMath::Lerp(A, B, Right),
					Side * (1.75 + 0.31 * Range.Tier), Color,
					EdgeOpacity(Distance + Left * Length), EdgeOpacity(Distance + Right * Length));
			}
			Distance += Length;
		}
	}
	RangeGeometry.Submit(*CueMesh, RangeSection);

	FCueGeometry ImpactGeometry(Origin);
	for (const FImpactCue& Impact : Impacts)
	{
		const double Age = Now - Impact.Time;
		const float Alpha = Fade(Age, ImpactDuration(Impact.Tier)) * (Impact.bReducedOverlay ? 0.35f : 1.0f);
		const FLinearColor Color = Tint(Impact.bSword);
		const FVector Point = Impact.Point + Impact.Normal * 1.5;
		const FVector View = (CameraPoint - Point).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		const FVector Right = FVector::CrossProduct(View, FVector::UpVector).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
		const FVector Up = FVector::CrossProduct(Right, View).GetSafeNormal();
		// Small, high-contrast center followed by thin colored ejecta. The center does not expand to range size.
		const float Core = Alpha * Alpha;
		const double CoreExtent = 8.5 + Impact.Tier * 0.85;
		for (const FVector& Axis : {Right, -Right, Up, -Up})
		{
			const FVector Side = FVector::CrossProduct(Axis, View) * (2.15 + Impact.Tier * 0.19);
			ImpactGeometry.Streak(Point, Point + Axis * CoreExtent, Side, FLinearColor::White, Core, 0.0f);
		}

		const int32 SparkCount = Impact.bReducedOverlay ? 4 : 4 + Impact.Tier * 2;
		for (int32 Index = 0; Index < SparkCount; ++Index)
		{
			const double Angle = 0.42 + Index * 2.399963;
			const FVector Axis = Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle);
			const FVector Side = FVector::CrossProduct(Axis, View) * (1.15 + 0.16 * Impact.Tier);
			const double Spread = 6.8 + Age * (68.0 + 10.0 * (Index % 3));
			const double Length = 6.3 + Impact.Tier * 1.55 + 2.0 * (Index % 2);
			ImpactGeometry.Streak(Point + Axis * Spread, Point + Axis * (Spread + Length),
				Side, Color, Alpha * (0.82f + 0.05f * Impact.Tier), 0.0f);
		}
	}
	ImpactGeometry.Submit(*CueMesh, ImpactSection);

	DrawGroundWakes(Now, Origin);

	FCueGeometry GatherGeometry(Origin);
	FCueGeometry FinisherGeometry(Origin);
	const FLinearColor CoreGold(1.0f, 0.84f, 0.30f);
	if (const USkeletalMeshComponent* Mesh = GatheringHands.Get(); Mesh && Now >= GatherStart && Now < GatherEnd)
	{
		const double Duration = GatherEnd - GatherStart;
		const float Progress = static_cast<float>((Now - GatherStart) / Duration);
		const bool bSustained = Duration > 0.24;
		const bool bOpening = GatherStyle == ERogue10mHandGatherStyle::Opening;
		const bool bFinisher = GatherStyle == ERogue10mHandGatherStyle::Finisher;
		const double SecondsToContact = GatherEnd - Now;
		const double OrbitLead = FinisherGatherLead * GatherTimeScale;
		if (bFinisher)
		{
			DrawFinisherGather(FinisherGeometry, *Mesh, SecondsToContact, OrbitLead,
				FinisherGatherCollapseLead * GatherTimeScale);
		}
		const double SizeScale = bOpening ? 1.35 : 1.0;
		const float HandEmphasis = bFinisher ? static_cast<float>(FMath::Lerp(0.66, 1.0,
			FMath::SmoothStep(0.18, OrbitLead, SecondsToContact))) : 1.0f;
		const float Alpha = FMath::SmoothStep(0.0f, bSustained ? 0.21f : 0.50f, Progress)
			* (1.0f - FMath::SmoothStep(bSustained ? 0.91f : 0.78f, 1.0f, Progress)) * HandEmphasis;
		const double Radius = SizeScale * FMath::Lerp(bSustained ? 29.0 : 24.0, bSustained ? 13.0 : 9.0,
			static_cast<double>(Progress));
		const FLinearColor Blue(0.16f, 0.44f, 1.0f);
		const FName Hands[] = {TEXT("hand_l"), TEXT("hand_r")};
		for (int32 Hand = 0; Hand < UE_ARRAY_COUNT(Hands); ++Hand)
		{
			const FVector Center = Mesh->GetSocketLocation(Hands[Hand]);
			const double SideSign = Hand == 0 ? 1.0 : -1.0;
			const double Sweep = SideSign * (Progress * (bSustained ? 17.0 : 4.6) + 0.4);
			const FVector Axis = Mesh->GetForwardVector() * SideSign;
			if (bOpening)
			{
				DrawOpeningPalmGlow(GatherGeometry, Center, Axis, Mesh->GetRightVector(), Radius * 1.06,
					Sweep * 0.37, Alpha);
			}
			const auto OnSpiral = [&](double Angle)
			{
				return Center + Radius * (Axis * FMath::Cos(Angle) + FVector::UpVector * FMath::Sin(Angle))
					+ Mesh->GetRightVector() * (Angle - Sweep) * (1.9 * SizeScale);
			};
			for (int32 Segment = 0; Segment < 8; ++Segment)
			{
				const FVector A = OnSpiral(Sweep + Segment * 0.28);
				const FVector B = OnSpiral(Sweep + (Segment + 1) * 0.28);
				const FVector Side = FVector::CrossProduct(B - A, CameraPoint - A).GetSafeNormal();
				const float Along = (Segment + 1) / 8.0f;
				const float ArcAlpha = Alpha * Along * (bOpening ? 0.67f : 1.0f);
				GatherGeometry.Streak(A, B, Side * (3.2 * SizeScale), Blue, ArcAlpha * 0.29f, ArcAlpha * 0.37f);
				GatherGeometry.Streak(A, B, Side * (0.94 * SizeScale), FLinearColor(0.55f, 0.77f, 1.0f),
					ArcAlpha * 0.75f, ArcAlpha * 0.83f);
				if (Segment >= 5)
				{
					GatherGeometry.Streak(A, B, Side * 0.85, CoreGold, Alpha * 0.58f, Alpha * 0.58f);
				}
				if (Segment == 4 || Segment == 6)
				{
					const FVector Tip = A + (A - Center) * 0.52 + Mesh->GetRightVector() * (4.0 * SideSign);
					GatherGeometry.Streak(A, Tip, Side * 0.55, CoreGold, ArcAlpha * 0.82f, 0.0f);
				}
			}
			if (bSustained)
			{
				const float Glow = Alpha * (0.57f + 0.43f * FMath::SmoothStep(0.25f, 0.88f, Progress));
				const double FlareReach = SizeScale * FMath::Lerp(10.0, 24.0, static_cast<double>(Glow));
				const FVector PalmForward = Mesh->GetRightVector();
				for (int32 Ray = 0; Ray < 5; ++Ray)
				{
					const double Angle = Sweep + Ray * (2.0 * UE_PI / 5.0);
					const FVector Direction = Axis * FMath::Cos(Angle) + FVector::UpVector * FMath::Sin(Angle)
						+ PalmForward * (0.36 + 0.12 * FMath::Sin(2.0 * Angle));
					const FVector Tip = Center + Direction * (FlareReach * (Ray % 2 == 0 ? 1.00 : 0.67));
					const FVector Side = FVector::CrossProduct(Tip - Center, CameraPoint - Center).GetSafeNormal();
					GatherGeometry.Streak(Center, Tip, Side * 3.1, Ray % 2 == 0 ? Blue : CoreGold, Glow * 0.55f, 0.0f);
					GatherGeometry.Streak(Center, FMath::Lerp(Center, Tip, 0.68), Side * 1.15,
						FLinearColor(1.0f, 0.91f, 0.66f), Glow * 0.85f, 0.0f);
				}
			}
		}
	}
	GatherGeometry.Submit(*CueMesh, HandGatherSection);
	FinisherGeometry.Submit(*CueMesh, FinisherGatherSection);
}

void URogue10mMeleeVfxComponent::DrawGroundWakes(double Now, const FVector& Origin)
{
	FCueGeometry WakeGeometry(Origin);
	FCueGeometry FilamentGeometry(Origin);
	FCueGeometry ScorchGeometry(Origin);
	const FLinearColor Ember(1.0f, 0.34f, 0.046f);
	const FLinearColor HotGold(1.0f, 0.76f, 0.29f);
	const FVector LowerScorch(0.0, 0.0, GroundWakeLiftCm - GroundScorchLiftCm);
	for (const FGroundWake& Wake : GroundWakes)
	{
		const double Age = Now - Wake.Time - GroundWakeDelay;
		if (Age <= 0.0)
		{
			continue;
		}
		const int32 LastIndex = Wake.Path.Num() - 1;
		const float Alpha = 1.0f - static_cast<float>(FMath::SmoothStep(0.08, GroundWakeDuration, Age));
		const double LightningDrawn = Alpha > 0.0f ? LastIndex * FMath::SmoothStep(0.0, 0.079, Age) : 0.0;
		const double ScorchDrawn = Wake.ScorchEdges.IsEmpty() ? 0.0 : LastIndex * FMath::SmoothStep(0.012, 0.108, Age);
		const float ScorchAlpha = 0.99f * (1.0f - static_cast<float>(FMath::SmoothStep(0.36, GroundScorchDuration, Age)));
		const auto AtOrBeforeTip = [&Wake](const FVector& Point)
		{
			const double Overshoot = FVector::DotProduct(Point - Wake.Path.Last(), Wake.Direction);
			return Point - FMath::Max(0.0, Overshoot) * Wake.Direction;
		};
		const auto GroundStreak = [&AtOrBeforeTip](FCueGeometry& Geometry, const FVector& Start, const FVector& Tip,
			double Width, const FLinearColor& Color, float StartAlpha, float TipAlpha)
		{
			const FVector Side = FVector::CrossProduct(FVector::UpVector, Tip - Start).GetSafeNormal() * Width;
			const FLinearColor A = Opacity(Color, StartAlpha);
			const FLinearColor B = Opacity(Color, TipAlpha);
			const FLinearColor Clear = Opacity(Color, 0.0f);
			Geometry.Quad(AtOrBeforeTip(Start - Side), Start, AtOrBeforeTip(Tip - Side), Tip, Clear, A, Clear, B);
			Geometry.Quad(Start, AtOrBeforeTip(Start + Side), Tip, AtOrBeforeTip(Tip + Side), A, Clear, B, Clear);
		};
		const auto FilamentAlpha = [Age, Alpha](int32 Index)
		{
			return Alpha * static_cast<float>(0.73 + 0.27 * FMath::Sin(142.0 * Age + 2.38 * Index));
		};
		const auto ScorchShade = [ScorchAlpha](double Progress)
		{
			const double Taper = FMath::SmoothStep(0.0, 0.15, Progress) * (1.0 - FMath::SmoothStep(0.87, 1.0, Progress));
			return Opacity(FLinearColor::White, ScorchAlpha * static_cast<float>(Taper));
		};
		const double VisibleSegments = FMath::Max(LightningDrawn, ScorchDrawn);
		for (int32 Index = 0; Index < LastIndex && Index < VisibleSegments; ++Index)
		{
			const FVector& Start = Wake.Path[Index];
			const FVector& End = Wake.Path[Index + 1];
			if (Index < LightningDrawn)
			{
				const double Fraction = FMath::Min(LightningDrawn - Index, 1.0);
				const FVector Tip = FMath::Lerp(Start, End, Fraction);
				const float StartAlpha = FilamentAlpha(Index);
				const float TipAlpha = Index + 1 < LastIndex && Fraction >= 1.0 ? FilamentAlpha(Index + 1) : 0.0f;
				// A short crest moves with the tip, then settles into the existing gold center.
				const double Crest = (1.0 - FMath::SmoothStep(0.5, 3.3, LightningDrawn - Index))
					* (1.0 - FMath::SmoothStep(0.075, 0.120, Age));
				const FLinearColor Core = FMath::Lerp(HotGold, FLinearColor(1.0f, 0.91f, 0.64f),
					static_cast<float>(Crest));
				GroundStreak(WakeGeometry, Start, Tip, 5.2, Ember, 0.54f * StartAlpha, 0.54f * TipAlpha);
				GroundStreak(WakeGeometry, Start, Tip, 1.65 + 0.55 * Crest, Core, StartAlpha, TipAlpha);
			}

			if (Index < ScorchDrawn)
			{
				const double Fraction = FMath::Min(ScorchDrawn - Index, 1.0);
				const auto& EdgeA = Wake.ScorchEdges[Index];
				const auto& EdgeB = Wake.ScorchEdges[Index + 1];
				const FVector CenterA = Start - LowerScorch;
				const FVector CenterB = FMath::Lerp(Start, End, Fraction) - LowerScorch;
				const FVector LeftB = FMath::Lerp(EdgeA.Left, EdgeB.Left, Fraction);
				const FVector RightB = FMath::Lerp(EdgeA.Right, EdgeB.Right, Fraction);
				// Preserve a dark middle on both sides of the traced center and feather the last third of each edge.
				constexpr double Feather = 0.31;
				const FVector RowA[] = {EdgeA.Left, FMath::Lerp(EdgeA.Left, CenterA, Feather), CenterA,
					FMath::Lerp(EdgeA.Right, CenterA, Feather), EdgeA.Right};
				const FVector RowB[] = {LeftB, FMath::Lerp(LeftB, CenterB, Feather), CenterB,
					FMath::Lerp(RightB, CenterB, Feather), RightB};
				const double U0 = static_cast<double>(Index) / LastIndex;
				const double U1 = (Index + Fraction) / LastIndex;
				const FLinearColor ShadeA = ScorchShade(U0);
				const FLinearColor ShadeB = Fraction >= 1.0 ? ScorchShade(U1) : FLinearColor::Transparent;
				const FLinearColor Clear = FLinearColor::Transparent;
				const FLinearColor ShadesA[] = {Clear, ShadeA, ShadeA, ShadeA, Clear};
				const FLinearColor ShadesB[] = {Clear, ShadeB, ShadeB, ShadeB, Clear};
				constexpr double Across[] = {0.0, 0.5 * Feather, 0.5, 1.0 - 0.5 * Feather, 1.0};
				constexpr double TextureRepeats = 2.1;
				for (int32 Strip = 0; Strip < UE_ARRAY_COUNT(Across) - 1; ++Strip)
				{
					ScorchGeometry.TexturedQuad(RowA[Strip], RowA[Strip + 1], RowB[Strip], RowB[Strip + 1],
						ShadesA[Strip], ShadesA[Strip + 1], ShadesB[Strip], ShadesB[Strip + 1],
						FVector2D(TextureRepeats * U0, Across[Strip]), FVector2D(TextureRepeats * U1, Across[Strip + 1]));
				}
			}
		}

		for (int32 FilamentIndex = 0; FilamentIndex < Wake.Filaments.Num(); ++FilamentIndex)
		{
			const FGroundWakeFilament& Filament = Wake.Filaments[FilamentIndex];
			if (Age < Filament.StartAge || Age >= Filament.EndAge)
			{
				continue;
			}
			const int32 LastSegment = Filament.Path.Num() - 1;
			const double Drawn = LastSegment * FMath::SmoothStep(Filament.StartAge, Filament.StartAge + 0.045, Age);
			const double Width = Filament.StartAge >= 0.085 ? 0.88 : 0.75;
			for (int32 Segment = 0; Segment < LastSegment && Segment < Drawn; ++Segment)
			{
				// The thin sections go dark at different times, leaving isolated short arcs.
				const double SegmentEnd = Filament.EndAge - 0.026 * ((2 * Segment + FilamentIndex) % 4);
				const double Fade = 1.0 - FMath::SmoothStep(SegmentEnd - 0.116, SegmentEnd, Age);
				if (Fade <= 0.0)
				{
					continue;
				}
				const double Fraction = FMath::Min(1.0, Drawn - Segment);
				const float Spark = Filament.Strength * static_cast<float>(Fade
					* (0.78 + 0.22 * FMath::Sin(96.0 * Age + 1.83 * Segment + 2.70 * FilamentIndex)));
				const float Taper = 1.0f - 0.57f * static_cast<float>(Segment) / LastSegment;
				const FVector& Start = Filament.Path[Segment];
				const FVector Tip = FMath::Lerp(Start, Filament.Path[Segment + 1], Fraction);
				const bool bInteriorTip = Fraction >= 1.0 && Segment + 1 < LastSegment;
				GroundStreak(FilamentGeometry, Start, Tip, Width * Taper,
					FLinearColor(1.0f, 0.80f, 0.29f), Spark * Taper, bInteriorTip ? 0.78f * Spark * Taper : 0.0f);
			}
		}

		if (Alpha <= 0.0f)
		{
			continue;
		}
		for (const FGroundWakeBranch& Branch : Wake.Branches)
		{
			const double EndAge = (Branch.bMajor ? 0.378 : 0.277) + 0.023 * (Branch.RootIndex % 4);
			const float BranchFade = 1.0f - static_cast<float>(FMath::SmoothStep(EndAge - 0.14, EndAge, Age));
			if (BranchFade <= 0.0f)
			{
				continue;
			}
			const double StartTime = (Branch.bMajor ? 0.010 : 0.021)
				+ (Branch.bMajor ? 0.043 : 0.061) * Branch.RootIndex / LastIndex;
			const int32 LastBranchIndex = Branch.Path.Num() - 1;
			const double BranchDrawn = LastBranchIndex * FMath::SmoothStep(StartTime, StartTime + 0.058, Age);
			const float Spark = Branch.Strength * FilamentAlpha(Branch.RootIndex) * BranchFade;
			for (int32 Index = 0; Index < LastBranchIndex && Index < BranchDrawn; ++Index)
			{
				const FVector& Start = Branch.Path[Index];
				const FVector& End = Branch.Path[Index + 1];
				const double Fraction = FMath::Min(BranchDrawn - Index, 1.0);
				const FVector Tip = FMath::Lerp(Start, End, Fraction);
				const float Progress = static_cast<float>(Index) / LastBranchIndex;
				const float FromAlpha = Spark * (1.0f - Progress * (Branch.bMajor ? 0.70f : 1.0f));
				const float ToAlpha = Fraction >= 1.0 && Index + 1 < LastBranchIndex
					? Spark * (1.0f - static_cast<float>(Index + 1) / LastBranchIndex * (Branch.bMajor ? 0.70f : 1.0f)) : 0.0f;
				const FLinearColor Color = FMath::Lerp(HotGold, Ember, Progress * 0.56f);
				if (Branch.bMajor)
				{
					GroundStreak(WakeGeometry, Start, Tip, FMath::Lerp(3.65, 1.50, static_cast<double>(Progress)), Ember,
						0.45f * FromAlpha, 0.45f * ToAlpha);
				}
				const double Width = Branch.bMajor ? FMath::Lerp(1.38, 0.53, static_cast<double>(Progress))
					: 0.40 + 0.52 * Branch.Strength;
				GroundStreak(WakeGeometry, Start, Tip, Width, Color, FromAlpha, ToAlpha);
			}
		}
	}
	WakeGeometry.Submit(*CueMesh, GroundWakeSection);
	FilamentGeometry.Submit(*CueMesh, GroundWakeFilamentSection);
	if (GroundScorchMesh)
	{
		GroundScorchMesh->SetWorldLocation(Origin);
		ScorchGeometry.Submit(*GroundScorchMesh, GroundScorchSection);
	}
}

ERogue10mHandGatherStyle URogue10mMeleeVfxComponent::GetFinalHandGatherStyle(const URogue10mAttackSkillData& Skill)
{
	return Skill.bEnableAttackEffects && Skill.InputSlot == ERogue10mAttackInputSlot::Primary
		&& Skill.GroundDebrisStyle == ERogue10mGroundDebrisStyle::Finisher
		&& Skill.ContactLaunchEffect && Skill.FinalContactLaunchEffect
		&& Skill.FinalContactLaunchEffect != Skill.ContactLaunchEffect
		? ERogue10mHandGatherStyle::Finisher : ERogue10mHandGatherStyle::Standard;
}

void URogue10mMeleeVfxComponent::ShowHandGather(USkeletalMeshComponent* Mesh, double SecondsToContact,
	uint32 ExecutionId, ERogue10mHandGatherStyle Style, double TimeScale)
{
	if (!Mesh || !FMath::IsFinite(SecondsToContact) || SecondsToContact < 0.035
		|| !FMath::IsFinite(TimeScale) || TimeScale < 1.0
		|| !Mesh->DoesSocketExist(TEXT("hand_l")) || !Mesh->DoesSocketExist(TEXT("hand_r")) || !EnsureMesh())
	{
		return;
	}
	GatheringHands = Mesh;
	GatheringExecutionId = ExecutionId;
	GatherStyle = Style;
	bFinisherChargeLightArmed = Style == ERogue10mHandGatherStyle::Finisher;
	GatherTimeScale = TimeScale;
	GatherEnd = GetWorld()->GetTimeSeconds() + SecondsToContact;
	const double LeadWindow = (SecondsToContact > 0.24 ? 0.94 : 0.18) * TimeScale;
	GatherStart = GatherEnd - FMath::Min(SecondsToContact, LeadWindow);
	SetComponentTickEnabled(true);
}

void URogue10mMeleeVfxComponent::EndHandGather(uint32 ExecutionId)
{
	if (ExecutionId == 0 || GatheringExecutionId == ExecutionId)
	{
		if (GatherStyle == ERogue10mHandGatherStyle::Finisher && CueMesh)
		{
			CueMesh->ClearMeshSection(FinisherGatherSection);
		}
		if (bFinisherChargeLightArmed)
		{
			bFinisherChargeLightArmed = false;
			if (!FinisherReleaseLight.IsSet())
			{
				HideFinisherLight();
			}
		}
		GatheringHands.Reset();
		GatheringExecutionId = 0;
		GatherStyle = ERogue10mHandGatherStyle::Standard;
	}
}

bool URogue10mMeleeVfxComponent::EnsureFinisherLight()
{
	if (IsValid(FinisherLight))
	{
		return true;
	}
	AActor* Owner = GetOwner();
	const UWorld* World = GetWorld();
	if (!Owner || !World || World->GetNetMode() == NM_DedicatedServer)
	{
		return false;
	}

	// An unattached point follows the sampled hands, then stays on the detached launch path.
	FinisherLight = NewObject<UPointLightComponent>(Owner, NAME_None, RF_Transient);
	FinisherLight->ComponentTags.Add(TEXT("Rogue10m.FinisherLight"));
	FinisherLight->SetMobility(EComponentMobility::Movable);
	FinisherLight->SetUseInverseSquaredFalloff(true);
	FinisherLight->SetIntensityUnits(ELightUnits::Lumens);
	FinisherLight->SetAttenuationRadius(FinisherChargeLightRadius);
	FinisherLight->SetCastShadows(false);
	FinisherLight->SetSpecularScale(0.22f);
	FinisherLight->bAffectTranslucentLighting = false;
	FinisherLight->bAffectReflection = false;
	FinisherLight->bAffectGlobalIllumination = false;
	FinisherLight->bCastVolumetricShadow = false;
	FinisherLight->SetIndirectLightingIntensity(0.0f);
	FinisherLight->SetVolumetricScatteringIntensity(0.0f);
	FinisherLight->SetIntensity(0.0f);
	FinisherLight->SetVisibility(false);
	FinisherLight->RegisterComponent();
	return true;
}

void URogue10mMeleeVfxComponent::SetFinisherLight(const FVector& Location, const FLinearColor& Color, float Intensity, float Radius)
{
	if (EnsureFinisherLight())
	{
		FinisherLight->SetWorldLocation(Location);
		FinisherLight->SetLightColor(Color);
		FinisherLight->SetIntensity(Intensity);
		FinisherLight->SetAttenuationRadius(Radius);
		FinisherLight->SetVisibility(true);
	}
}

void URogue10mMeleeVfxComponent::HideFinisherLight()
{
	if (IsValid(FinisherLight) && FinisherLight->IsVisible())
	{
		FinisherLight->SetIntensity(0.0f);
		FinisherLight->SetVisibility(false);
	}
}

void URogue10mMeleeVfxComponent::ShowFinisherReleaseLight(const FVector& Origin, const FVector& Forward)
{
	const UWorld* World = GetWorld();
	if (!World || World->GetNetMode() == NM_DedicatedServer || Origin.ContainsNaN() || Forward.ContainsNaN())
	{
		return;
	}
	const FVector Direction = Forward.GetSafeNormal();
	if (Direction.IsNearlyZero())
	{
		return;
	}
	const double Now = World->GetTimeSeconds();
	bFinisherChargeLightArmed = false;
	FinisherReleaseLight.Emplace(FFinisherReleaseLight{Origin, Direction, Now});
	UpdateFinisherLight(Now);
	SetComponentTickEnabled(true);
}

void URogue10mMeleeVfxComponent::ClearFinisherLight()
{
	bFinisherChargeLightArmed = false;
	FinisherReleaseLight.Reset();
	HideFinisherLight();
}

void URogue10mMeleeVfxComponent::UpdateFinisherLight(double Now)
{
	if (FinisherReleaseLight.IsSet())
	{
		const FFinisherReleaseLight& Release = FinisherReleaseLight.GetValue();
		const double Progress = FMath::Clamp((Now - Release.StartTime) / FinisherReleaseLightDuration, 0.0, 1.0);
		if (Progress < 1.0)
		{
			const double Fade = FMath::Square(1.0 - Progress);
			const FVector Center = Release.Origin + Release.Direction * (FinisherReleaseLightDistance * (1.0 - Fade));
			const FLinearColor Color = FMath::Lerp(FLinearColor(1.0f, 0.72f, 0.44f),
				FLinearColor(1.0f, 0.44f, 0.17f), static_cast<float>(Progress));
			// Contain the initial spill while the light passes through the target near the punch.
			const double NearScale = FMath::Lerp(0.50, 1.0, FMath::SmoothStep(0.05, 0.60, Progress));
			const float Intensity = FinisherReleaseTravelLumens * static_cast<float>(Fade * NearScale);
			SetFinisherLight(Center, Color, Intensity, FinisherReleaseLightRadius);
			return;
		}
		FinisherReleaseLight.Reset();
	}

	if (const USkeletalMeshComponent* Mesh = GatheringHands.Get(); bFinisherChargeLightArmed && Mesh && Now >= GatherStart)
	{
		const double Lead = FinisherChargeLightLead * GatherTimeScale;
		const double Progress = 1.0 - (GatherEnd - Now) / Lead;
		if (Progress > 0.0 && Progress < 1.0)
		{
			const FVector Left = Mesh->GetSocketLocation(TEXT("hand_l"));
			const FVector Right = Mesh->GetSocketLocation(TEXT("hand_r"));
			if (!Left.ContainsNaN() && !Right.ContainsNaN())
			{
				const FVector Center = FMath::Lerp((Left + Right) * 0.5, Right, FMath::SmoothStep(0.54, 0.94, Progress));
				const float Brightness = FMath::Lerp(65.0f, 235.0f, static_cast<float>(FMath::SmoothStep(0.10, 0.70, Progress)))
					* static_cast<float>(FMath::SmoothStep(0.0, 0.14, Progress));
				SetFinisherLight(Center, FLinearColor(1.0f, 0.45f, 0.18f), Brightness, FinisherChargeLightRadius);
				return;
			}
		}
	}
	HideFinisherLight();
}

void URogue10mMeleeVfxComponent::ShowGroundWake(const FVector& Origin, const FVector& Forward, double FeetZ, double AttackReachCm)
{
	const FVector Direction = Forward.GetSafeNormal2D();
	const UWorld* World = GetWorld();
	if (!World || Origin.ContainsNaN() || Direction.ContainsNaN() || Direction.IsNearlyZero()
		|| !FMath::IsFinite(FeetZ) || !FMath::IsFinite(AttackReachCm) || AttackReachCm < 20.0)
	{
		return;
	}

	const FCollisionQueryParams Query(SCENE_QUERY_STAT(Rogue10mKnuckleGroundWake), false, GetOwner());
	const FCollisionObjectQueryParams StaticObjects(ECC_WorldStatic);
	int32 SurfaceQueries = 0;
	const auto Project = [World, &Query, &StaticObjects, &SurfaceQueries](const FVector& Point, double SurfaceZ)
		-> TOptional<FGroundWakeSurfacePoint>
	{
		if (SurfaceQueries == GroundWakeMaxSurfaceQueries)
		{
			return {};
		}
		++SurfaceQueries;
		const FVector Start(Point.X, Point.Y, SurfaceZ + 48.0);
		const FVector End(Point.X, Point.Y, SurfaceZ - 55.0);
		FHitResult Hit;
		if (World->LineTraceSingleByObjectType(Hit, Start, End, StaticObjects, Query) && Hit.ImpactNormal.Z >= 0.55)
		{
			return FGroundWakeSurfacePoint{Hit.ImpactPoint + FVector(0.0, 0.0, GroundWakeLiftCm), Hit.ImpactNormal};
		}
		return {};
	};

	const auto ProjectNeighbor = [&Project](const FGroundWakeSurfacePoint& From, const FVector& Point)
	{
		const FVector Offset(Point.X - From.Position.X, Point.Y - From.Position.Y, 0.0);
		const double SurfaceZ = From.Position.Z - GroundWakeLiftCm - FVector::DotProduct(Offset, From.Normal) / From.Normal.Z;
		const auto Neighbor = Project(Point, SurfaceZ);
		return Neighbor && IsContinuousGround(From, *Neighbor) ? Neighbor : TOptional<FGroundWakeSurfacePoint>();
	};
	const auto StartSurface = Project(Origin, FeetZ);
	if (!StartSurface)
	{
		return;
	}
	const FVector Side = FVector::CrossProduct(FVector::UpVector, Direction);
	constexpr int32 PointCount = 18;
	// Residual energy can travel past the hit boundary while following the same surface.
	const double Span = FMath::Min(AttackReachCm * 1.85, 360.0);
	const double Spread = FMath::Clamp(Span * 0.224, 14.0, 72.0);
	FRandomStream Pattern(static_cast<int32>(HashCombine(GetTypeHash(Origin), GetTypeHash(Direction))));
	FGroundWake Wake;
	Wake.Direction = Direction;
	Wake.Path.Reserve(PointCount);
	TArray<FGroundWakeSurfacePoint, TInlineAllocator<PointCount>> SurfacePath;
	FGroundWakeSurfacePoint Previous = *StartSurface;
	for (int32 Index = 0; Index < PointCount; ++Index)
	{
		const double Progress = static_cast<double>(Index) / (PointCount - 1);
		const double Distance = FMath::Lerp(20.0, Span, Progress);
		const double Taper = FMath::Sin(Progress * UE_PI);
		const double Lateral = Taper * Spread * (0.20 * Pattern.FRandRange(-1.0f, 1.0f) + 0.11 * FMath::Sin(Progress * 19.0));
		const auto Ground = ProjectNeighbor(Previous, Origin + Direction * Distance + Side * Lateral);
		if (!Ground)
		{
			break;
		}
		Previous = *Ground;
		SurfacePath.Add(Previous);
		Wake.Path.Add(Previous.Position);
	}
	if (Wake.Path.Num() < 2 || !EnsureMesh())
	{
		return;
	}

	// Cap the fan at the reachable center tip, including when terrain has shortened the path.
	const double ForwardLimit = FVector::DotProduct(Wake.Path.Last() - Origin, Direction);
	Wake.Branches.Reserve(2 * FMath::Max(0, Wake.Path.Num() - 3));
	const auto AddBranch = [&](int32 RootIndex, double SideSign, float Strength, bool bMajor)
	{
		const FVector& Root = Wake.Path[RootIndex];
		const double RootForward = FVector::DotProduct(Root - Origin, Direction);
		const double ForwardScale = bMajor ? Pattern.FRandRange(1.38f, 1.83f) : Pattern.FRandRange(0.37f, 0.90f);
		const double ForwardTravel = FMath::Min(ForwardLimit - RootForward, Spread * ForwardScale);
		const double SideTravel = bMajor
			? SideSign * Spread * Pattern.FRandRange(1.02f, 1.17f) - FVector::DotProduct(Root - Origin, Side)
			: SideSign * Spread * Strength * Pattern.FRandRange(0.63f, 1.14f);
		const int32 Steps = FMath::Clamp(FMath::CeilToInt(FVector2D(ForwardTravel, SideTravel).Size()
			/ GroundWakeSampleSpacingCm), 1, GroundWakeMaxBranchSteps);
		FGroundWakeBranch Branch;
		Branch.Path.Add(Root);
		Branch.RootIndex = RootIndex;
		Branch.Strength = Strength;
		Branch.bMajor = bMajor;
		FGroundWakeSurfacePoint Last = SurfacePath[RootIndex];
		for (int32 Step = 1; Step <= Steps; ++Step)
		{
			const double Progress = static_cast<double>(Step) / Steps;
			const double Bend = Step < Steps ? ForwardTravel * Pattern.FRandRange(-0.21f, 0.21f) / Steps : 0.0;
			const double LateralBend = Step < Steps ? Pattern.FRandRange(-3.1f, 3.1f) : 0.0;
			const auto Ground = ProjectNeighbor(Last, Root + Direction * (ForwardTravel * Progress + Bend)
				+ Side * (SideTravel * Progress + LateralBend));
			if (!Ground)
			{
				break;
			}
			Last = *Ground;
			Branch.Path.Add(Last.Position);
		}
		if (Branch.Path.Num() > 1)
		{
			Wake.Branches.Add(MoveTemp(Branch));
		}
	};
	for (int32 Index = 1; Index < Wake.Path.Num() - 1; ++Index)
	{
		const double SideSign = (Index / 2) % 2 == 0 ? 1.0 : -1.0;
		if (Index <= 12 && Index % 2 == 0)
		{
			AddBranch(Index, SideSign, Pattern.FRandRange(0.89f, 1.0f), true);
		}
		AddBranch(Index, -SideSign, Pattern.FRandRange(0.46f, 0.78f), false);
	}

	if (GroundHazeSystem)
	{
		PlanGroundHaze(Wake, Origin, Side, Spread, ForwardLimit);
	}

	if (!GroundScorchMaterial)
	{
		GroundScorchMaterial = LoadObject<UMaterialInterface>(nullptr, GroundScorchMaterialPath, nullptr, LOAD_NoWarn);
	}
	if (GroundScorchMaterial && !GroundScorchMesh)
	{
		GroundScorchMesh = NewCueMesh(*GetOwner(), TEXT("KnuckleGroundScorch"), 0);
		GroundScorchMesh->SetMaterial(GroundScorchSection, GroundScorchMaterial);
		GroundScorchMesh->RegisterComponent();
	}
	if (GroundScorchMesh)
	{
		const FVector LowerScorch(0.0, 0.0, GroundWakeLiftCm - GroundScorchLiftCm);
		const double Length = FVector::DotProduct(Wake.Path.Last() - Wake.Path[0], Direction);
		const double HalfWidth = FMath::Clamp(0.28 * Length, 10.0, 86.0);
		Wake.ScorchEdges.Reserve(Wake.Path.Num());
		for (int32 Index = 0; Index < Wake.Path.Num(); ++Index)
		{
			const FGroundWakeSurfacePoint& Surface = SurfacePath[Index];
			const double Progress = static_cast<double>(Index) / (Wake.Path.Num() - 1);
			const double BodyWidth = FMath::Lerp(0.44, 1.0, FMath::SmoothStep(0.0, 0.43, Progress));
			const double TipWidth = FMath::Lerp(1.0, 0.50, FMath::SmoothStep(0.70, 1.0, Progress));
			const double Width = HalfWidth * BodyWidth * TipWidth;
			const auto ProjectEdge = [&](double WidthScale)
			{
				const double Offset = Width * WidthScale;
				const int32 Steps = FMath::Max(1, FMath::CeilToInt(FMath::Abs(Offset) / GroundWakeSampleSpacingCm));
				FGroundWakeSurfacePoint Last = Surface;
				for (int32 Step = 1; Step <= Steps; ++Step)
				{
					const auto Edge = ProjectNeighbor(Last, Surface.Position + Side * (Offset * Step / Steps));
					if (!Edge)
					{
						break;
					}
					Last = *Edge;
				}
				return Last.Position - LowerScorch;
			};
			const double LeftWidth = Pattern.FRandRange(0.74f, 1.17f) * (0.94 + 0.12 * FMath::Sin(Progress * 29.0));
			const double RightWidth = Pattern.FRandRange(0.74f, 1.17f) * (0.94 + 0.12 * FMath::Sin(Progress * 33.0 + 1.4));
			Wake.ScorchEdges.Add({ProjectEdge(-LeftWidth), ProjectEdge(RightWidth)});
		}
	}

	// Trace fine detail last so it cannot change the established wake, haze, or scorch.
	const int32 DetailQueryEnd = FMath::Min(GroundWakeMaxSurfaceQueries, SurfaceQueries + MaxGroundWakeFilamentQueries);
	FRandomStream DetailPattern(static_cast<int32>(HashCombine(GetTypeHash(Origin), GetTypeHash(Direction)) ^ 0x52b79ad1u));
	const auto AddFilament = [&](const FGroundWakeSurfacePoint& Root, const FVector& Heading,
		double StartAge, double EndAge, float Strength)
	{
		if (Wake.Filaments.Num() >= MaxGroundWakeFilaments || SurfaceQueries + 2 > DetailQueryEnd)
		{
			return;
		}
		FGroundWakeFilament Filament;
		Filament.StartAge = StartAge;
		Filament.EndAge = EndAge;
		Filament.Strength = Strength;
		Filament.Path.Add(Root.Position);
		const FVector Across = FVector::CrossProduct(FVector::UpVector, Heading);
		const int32 Segments = DetailPattern.RandRange(3, 4);
		const double StepCm = DetailPattern.FRandRange(6.9f, 10.0f);
		FGroundWakeSurfacePoint Last = Root;
		for (int32 Segment = 1; Segment <= Segments && SurfaceQueries + 2 <= DetailQueryEnd; ++Segment)
		{
			const double Bend = (Segment % 2 ? 1.0 : -1.0) * DetailPattern.FRandRange(2.2f, 4.2f);
			const FVector Point = Root.Position + Heading * (StepCm * Segment) + Across * Bend;
			if (FVector::DotProduct(Point - Origin, Direction) > ForwardLimit)
			{
				break;
			}
			const auto Mid = ProjectNeighbor(Last, (Last.Position + Point) * 0.5);
			const auto Tip = Mid ? ProjectNeighbor(*Mid, Point) : TOptional<FGroundWakeSurfacePoint>();
			if (!Tip)
			{
				break;
			}
			Last = *Tip;
			Filament.Path.Add(Last.Position);
		}
		if (Filament.Path.Num() > 1)
		{
			Wake.Filaments.Add(MoveTemp(Filament));
		}
	};
	const int32 LastIndex = SurfacePath.Num() - 1;
	const int32 DistantResidueRoot = (2 * LastIndex / 3) | 1;
	for (int32 Index = 1; Index < LastIndex && SurfaceQueries + 2 <= DetailQueryEnd; Index += 2)
	{
		const double Sign = (Index / 2) % 2 ? -1.0 : 1.0;
		const FVector Heading = (Direction + Side * Sign * DetailPattern.FRandRange(0.48f, 1.12f)).GetSafeNormal();
		const double Progress = static_cast<double>(Index) / LastIndex;
		const double TypicalEnd = Index <= 3 ? GroundWakeFilamentDuration - 0.007 * Index : DetailPattern.FRandRange(0.38f, 0.59f);
		const double End = Index == DistantResidueRoot ? 0.65 : TypicalEnd;
		AddFilament(SurfacePath[Index], Heading, 0.045 + 0.076 * Progress, End, 0.84f);
	}
	for (const FGroundWakeBranch& Branch : Wake.Branches)
	{
		if (!Branch.bMajor || Branch.Path.Num() < 3 || SurfaceQueries + 3 > DetailQueryEnd
			|| Wake.Filaments.Num() >= MaxGroundWakeFilaments)
		{
			continue;
		}
		const int32 Attach = FMath::Min(2, Branch.Path.Num() - 2);
		const FVector& Position = Branch.Path[Attach];
		const auto Root = Project(Position, Position.Z - GroundWakeLiftCm);
		if (!Root || !FMath::IsNearlyEqual(Root->Position.Z, Position.Z, 0.05))
		{
			continue;
		}
		const double Sign = FVector::DotProduct(Branch.Path.Last() - Branch.Path[0], Side) >= 0.0 ? 1.0 : -1.0;
		const FVector Heading = (Direction + Side * Sign * DetailPattern.FRandRange(0.57f, 1.65f)).GetSafeNormal();
		const double Progress = static_cast<double>(Branch.RootIndex) / LastIndex;
		AddFilament(*Root, Heading, 0.093 + 0.065 * Progress, DetailPattern.FRandRange(0.30f, 0.47f), 0.71f);
	}

	Wake.Time = World->GetTimeSeconds();
	if (GroundWakes.Num() == MaxRanges)
	{
		StopGroundHaze(GroundWakes[0]);
		GroundWakes.RemoveAt(0, EAllowShrinking::No);
	}
	GroundWakes.Add(MoveTemp(Wake));
	SetComponentTickEnabled(true);
}

void URogue10mMeleeVfxComponent::PlanGroundHaze(FGroundWake& Wake, const FVector& Origin,
	const FVector& Side, double Spread, double ForwardLimit)
{
	struct FHazeSite
	{
		double Along;
		double Side;
		double Scale;
		double Delay;
	};
	constexpr FHazeSite Sites[] = {
		{0.27, -0.70, 1.11, 0.070}, {0.39, 0.64, 0.87, 0.092},
		{0.52, -0.94, 1.03, 0.100}, {0.65, 0.85, 1.17, 0.120},
		{0.78, -0.52, 0.82, 0.138}
	};
	const double FirstForward = FVector::DotProduct(Wake.Path[0] - Origin, Wake.Direction);
	for (const FHazeSite& Site : Sites)
	{
		const double TargetForward = FMath::Lerp(FirstForward, ForwardLimit, Site.Along);
		const double TargetSide = Spread * Site.Side;
		const FVector* Best = nullptr;
		double BestScore = TNumericLimits<double>::Max();
		for (const FGroundWakeBranch& Branch : Wake.Branches)
		{
			for (int32 Index = 1; Index < Branch.Path.Num(); ++Index)
			{
				const FVector& Point = Branch.Path[Index];
				const double Lateral = FVector::DotProduct(Point - Origin, Side);
				const double Along = FVector::DotProduct(Point - Origin, Wake.Direction);
				if (Lateral * FMath::Sign(Site.Side) < 12.0 || ForwardLimit - Along < 25.0)
				{
					continue;
				}
				const double Score = FMath::Square(Along - TargetForward) + FMath::Square(Lateral - TargetSide);
				if (Score < BestScore)
				{
					Best = &Point;
					BestScore = Score;
				}
			}
		}
		if (Best && !Wake.HazeAnchors.ContainsByPredicate([Best](const FGroundHazeAnchor& Anchor)
			{ return FVector::DistSquared2D(Anchor.Position, *Best) < FMath::Square(28.0); }))
		{
			const double Clearance = ForwardLimit - FVector::DotProduct(*Best - Origin, Wake.Direction);
			const FVector Scale(FMath::Min(Site.Scale, Clearance / 52.0), Site.Scale, Site.Scale);
			Wake.HazeAnchors.Add({*Best - FVector::UpVector * GroundWakeLiftCm, Scale, Site.Delay, {}, false});
		}
	}
}

void URogue10mMeleeVfxComponent::StartGroundHaze(FGroundWake& Wake, double Age)
{
	for (FGroundHazeAnchor& Anchor : Wake.HazeAnchors)
	{
		if (Anchor.bStarted || Age < Anchor.Delay)
		{
			continue;
		}
		Anchor.bStarted = true;
		if (Age - Anchor.Delay <= GroundHazeMaxStartLateness)
		{
			const FVector Center = Anchor.Position + FVector::UpVector * GroundHazeLiftCm;
			Anchor.Component = UNiagaraFunctionLibrary::SpawnSystemAtLocation(
				this, GroundHazeSystem, Center, Wake.Direction.Rotation(), Anchor.Scale);
		}
	}
}

void URogue10mMeleeVfxComponent::StopGroundHaze(const FGroundWake& Wake)
{
	for (const FGroundHazeAnchor& Anchor : Wake.HazeAnchors)
	{
		if (UNiagaraComponent* Component = Anchor.Component.Get())
		{
			Component->DestroyComponent();
		}
	}
}

int32 URogue10mMeleeVfxComponent::GetActiveGroundHazeCount() const
{
	int32 Count = 0;
	for (const FGroundWake& Wake : GroundWakes)
	{
		for (const FGroundHazeAnchor& Anchor : Wake.HazeAnchors)
		{
			const UNiagaraComponent* Component = Anchor.Component.Get();
			Count += Component && Component->IsActive();
		}
	}
	return Count;
}

bool URogue10mMeleeVfxComponent::EnsureGroundDebrisMesh()
{
	if (GroundDebrisInstances)
	{
		return true;
	}
	if (!GroundDebrisMesh || !GetOwner())
	{
		return false;
	}

	GroundDebrisInstances = NewObject<UInstancedStaticMeshComponent>(GetOwner(), TEXT("KnuckleGroundDebris"), RF_Transient);
	GroundDebrisInstances->SetMobility(EComponentMobility::Movable);
	GroundDebrisInstances->SetStaticMesh(GroundDebrisMesh);
	GroundDebrisInstances->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	GroundDebrisInstances->SetGenerateOverlapEvents(false);
	GroundDebrisInstances->SetCanEverAffectNavigation(false);
	GroundDebrisInstances->SetCastShadow(false);
	GroundDebrisInstances->SetReceivesDecals(false);
	GroundDebrisInstances->SetWorldLocation(GetOwner()->GetActorLocation());
	GroundDebrisInstances->SetVisibility(false);
	GroundDebrisTransforms.Init(FTransform(FQuat::Identity, FVector::ZeroVector, FVector::ZeroVector), MaxGroundFragments);
	GroundDebrisInstances->AddInstances(GroundDebrisTransforms, false, false, false);
	GroundDebrisInstances->RegisterComponent();
	return true;
}

void URogue10mMeleeVfxComponent::ShowGroundDebris(const FVector& Contact, const FVector& AttackForward,
	double FallbackFeetZ, ERogue10mGroundDebrisStyle Style)
{
	const UWorld* World = GetWorld();
	const FVector Direction = AttackForward.GetSafeNormal2D();
	const FGroundDebrisProfile Profile = GetGroundDebrisProfile(Style);
	if (Profile.Count == 0 || !World || World->GetNetMode() == NM_DedicatedServer || !GroundDebrisMesh
		|| Contact.ContainsNaN() || Direction.ContainsNaN() || Direction.IsNearlyZero() || !FMath::IsFinite(FallbackFeetZ))
	{
		return;
	}

	const FBox Bounds = GroundDebrisMesh->GetBoundingBox();
	const double MeshDiameter = Bounds.GetSize().GetMax();
	if (!FMath::IsFinite(MeshDiameter) || MeshDiameter < UE_SMALL_NUMBER)
	{
		return;
	}
	const FCollisionQueryParams Query(SCENE_QUERY_STAT(Rogue10mKnuckleGroundDebris), false, GetOwner());
	const FCollisionObjectQueryParams StaticObjects(ECC_WorldStatic);
	const auto GroundAt = [World, &Query, &StaticObjects](const FVector& Point, double SurfaceZ) -> TOptional<FVector>
	{
		const FVector Center(Point.X, Point.Y, SurfaceZ);
		FHitResult Hit;
		if (World->LineTraceSingleByObjectType(Hit, Center + FVector::UpVector * 46.0,
			Center - FVector::UpVector * 56.0, StaticObjects, Query) && Hit.ImpactNormal.Z >= 0.55)
		{
			return Hit.ImpactPoint;
		}
		return {};
	};
	const auto FloorUnderContact = GroundAt(Contact, FallbackFeetZ);
	if (!FloorUnderContact)
	{
		return;
	}

	const double Now = World->GetTimeSeconds();
	FRandomStream Random(static_cast<int32>(HashCombine(GetTypeHash(Contact), GetTypeHash(Direction))));
	const auto InRange = [&Random](const FVector2D& Range) { return FMath::Lerp(Range.X, Range.Y, Random.GetFraction()); };
	TArray<FGroundFragment, TInlineAllocator<18>> Burst;
	const int32 FragmentsPerWave = FMath::DivideAndRoundUp(Profile.Count, Profile.Waves);
	for (int32 Wave = 0; Wave < Profile.Waves; ++Wave)
	{
		// Release the finisher in separate groups along the existing ground wake.
		const auto EmitterFloor = GroundAt(*FloorUnderContact + Direction * (90.0 * Wave), FloorUnderContact->Z);
		if (!EmitterFloor || FMath::Abs(EmitterFloor->Z - FloorUnderContact->Z) > GroundFragmentMaxStepCm)
		{
			break;
		}
		for (int32 Index = 0; Index < FragmentsPerWave; ++Index)
		{
			const float Fraction = (Index + Random.FRandRange(0.15f, 0.85f)) / FragmentsPerWave;
			const float Yaw = FMath::Lerp(-Profile.FanHalfAngle, Profile.FanHalfAngle, Fraction);
			const FVector Outward = Direction.RotateAngleAxis(Yaw, FVector::UpVector);
			const auto Start = GroundAt(*EmitterFloor + Outward * Random.FRandRange(9.0f, 23.0f), EmitterFloor->Z);
			if (!Start || FMath::Abs(Start->Z - EmitterFloor->Z) > GroundFragmentMaxStepCm)
			{
				continue;
			}
			const auto Landing = GroundAt(*Start + Outward * InRange(Profile.Distance), Start->Z);
			if (!Landing || FMath::Abs(Landing->Z - Start->Z) > GroundFragmentMaxStepCm
				|| World->LineTraceTestByObjectType(*Start + FVector::UpVector * 18.0,
					*Landing + FVector::UpVector * 18.0, StaticObjects, Query))
			{
				continue;
			}
			const double Diameter = InRange(Profile.Diameter);
			const FVector CenterLift = FVector::UpVector * (0.30 * Diameter);
			const double BeginAt = Now + 0.004 + Wave * 0.021 + Random.FRandRange(0.0f, 0.006f);
			const FQuat StartRotation = FRotator(Random.FRandRange(-45.0f, 45.0f), Random.FRandRange(-180.0f, 180.0f),
				Random.FRandRange(-45.0f, 45.0f)).Quaternion();
			Burst.Add({*Start + CenterLift, *Landing + CenterLift, Random.VRand(), StartRotation, BeginAt,
				InRange(Profile.FlightTime), InRange(Profile.Apex), Random.FRandRange(9.0f, 22.0f), Diameter / MeshDiameter});
		}
	}
	if (Burst.IsEmpty() || !EnsureGroundDebrisMesh())
	{
		return;
	}
	const int32 Excess = GroundFragments.Num() + Burst.Num() - MaxGroundFragments;
	if (Excess > 0)
	{
		GroundFragments.RemoveAt(0, Excess, EAllowShrinking::No);
	}
	GroundFragments.Append(MoveTemp(Burst));
#if !UE_BUILD_SHIPPING
	++GroundDebrisSpawnCount;
	LastGroundDebrisSpawnTime = Now;
#endif
	SetComponentTickEnabled(true);
}

void URogue10mMeleeVfxComponent::DrawGroundDebris(double Now)
{
	if (!GroundDebrisInstances || (GroundFragments.IsEmpty() && !GroundDebrisInstances->IsVisible()))
	{
		return;
	}
	GroundFragments.RemoveAll([Now](const FGroundFragment& Fragment)
	{
		return Now >= Fragment.SpawnTime + Fragment.FlightTime + GroundFragmentSettleSeconds;
	});

	const FTransform Hidden(FQuat::Identity, GroundDebrisInstances->GetComponentLocation(), FVector::ZeroVector);
	GroundDebrisTransforms.Init(Hidden, MaxGroundFragments);
	const FVector PivotOffset = GroundDebrisMesh->GetBoundingBox().GetCenter();
	for (int32 Index = 0; Index < GroundFragments.Num(); ++Index)
	{
		const FGroundFragment& Fragment = GroundFragments[Index];
		const double Age = Now - Fragment.SpawnTime;
		if (Age < 0.0)
		{
			continue;
		}
		const double Flight = FMath::Min(1.0, Age / Fragment.FlightTime);
		const double Settle = FMath::Clamp((Age - Fragment.FlightTime) / GroundFragmentSettleSeconds, 0.0, 1.0);
		const double Height = Fragment.Apex * (4.0 * Flight * (1.0 - Flight) + 0.4 * Settle * (1.0 - Settle));
		const FVector Position = FMath::Lerp(Fragment.Start, Fragment.Landing, Flight) + FVector::UpVector * Height;
		const double Scale = Fragment.Scale * (1.0 - Settle * Settle);
		const double SpinTime = Fragment.FlightTime * Flight + Settle * GroundFragmentSettleSeconds * 0.25;
		const FQuat Rotation = FQuat(Fragment.SpinAxis, Fragment.Spin * SpinTime) * Fragment.StartRotation;
		GroundDebrisTransforms[Index] = FTransform(Rotation, Position - Rotation.RotateVector(PivotOffset * Scale), FVector(Scale));
	}
	GroundDebrisInstances->BatchUpdateInstancesTransforms(0, GroundDebrisTransforms, true, true, false);
	GroundDebrisInstances->SetVisibility(!GroundFragments.IsEmpty());
}

void URogue10mMeleeVfxComponent::TickComponent(float DeltaTime, ELevelTick TickType, FActorComponentTickFunction* ThisTickFunction)
{
	Super::TickComponent(DeltaTime, TickType, ThisTickFunction);
	if ((!CueMesh && !GroundDebrisInstances && !FinisherReleaseLight.IsSet()) || !GetOwner() || !GetWorld())
	{
		SetComponentTickEnabled(false);
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	SampleTrails(Now);
	Ranges.RemoveAll([Now](const FRangeCue& Range) { return Now - Range.Time >= Range.Duration; });
	Impacts.RemoveAll([Now](const FImpactCue& Impact) { return Now - Impact.Time >= ImpactDuration(Impact.Tier); });
	for (FGroundWake& Wake : GroundWakes)
	{
		const double Age = Now - Wake.Time;
		if (Age < GroundHazeDuration)
		{
			StartGroundHaze(Wake, Age);
		}
	}
	GroundWakes.RemoveAll([Now](const FGroundWake& Wake)
	{
		const double LightningDuration = Wake.Filaments.IsEmpty() ? GroundWakeDuration : GroundWakeFilamentDuration;
		const double GroundDuration = GroundWakeDelay + (Wake.ScorchEdges.IsEmpty() ? LightningDuration : GroundScorchDuration);
		const double Duration = Wake.HazeAnchors.IsEmpty() ? GroundDuration : FMath::Max(GroundDuration, GroundHazeDuration);
		if (Now - Wake.Time < Duration)
		{
			return false;
		}
		StopGroundHaze(Wake);
		return true;
	});
	if (Now >= GatherEnd)
	{
		EndHandGather(0);
	}
	if (bFinisherChargeLightArmed || FinisherReleaseLight.IsSet() || (IsValid(FinisherLight) && FinisherLight->IsVisible()))
	{
		UpdateFinisherLight(Now);
	}
	if (CueMesh)
	{
		DrawCues(Now);
	}
	DrawGroundDebris(Now);
	if (Trails.IsEmpty() && Ranges.IsEmpty() && Impacts.IsEmpty() && GroundWakes.IsEmpty()
		&& GroundFragments.IsEmpty() && !GatheringHands.IsValid() && !FinisherReleaseLight.IsSet())
	{
		SetComponentTickEnabled(false);
	}
}

void URogue10mMeleeVfxComponent::EndPlay(const EEndPlayReason::Type EndPlayReason)
{
	SetComponentTickEnabled(false);
	ClearFinisherLight();
	if (IsValid(FinisherLight))
	{
		FinisherLight->DestroyComponent();
		FinisherLight = nullptr;
	}
	for (const FGroundWake& Wake : GroundWakes)
	{
		StopGroundHaze(Wake);
	}
	if (CueMesh)
	{
		CueMesh->DestroyComponent();
		CueMesh = nullptr;
	}
	if (ReviewRangeMesh)
	{
		ReviewRangeMesh->DestroyComponent();
		ReviewRangeMesh = nullptr;
	}
	if (GroundScorchMesh)
	{
		GroundScorchMesh->DestroyComponent();
		GroundScorchMesh = nullptr;
	}
	if (GroundDebrisInstances)
	{
		GroundDebrisInstances->DestroyComponent();
		GroundDebrisInstances = nullptr;
	}
	Super::EndPlay(EndPlayReason);
}

#if !UE_BUILD_SHIPPING
TArray<TArray<FVector>> URogue10mMeleeVfxComponent::GetGroundWakeFilamentPaths() const
{
	TArray<TArray<FVector>> Paths;
	for (const FGroundWake& Wake : GroundWakes)
	{
		for (const FGroundWakeFilament& Filament : Wake.Filaments)
		{
			Paths.Emplace(Filament.Path.GetData(), Filament.Path.Num());
		}
	}
	return Paths;
}

TArray<FVector> URogue10mMeleeVfxComponent::GetGroundHazeAnchorPoints() const
{
	TArray<FVector> Points;
	for (const FGroundWake& Wake : GroundWakes)
	{
		for (const FGroundHazeAnchor& Anchor : Wake.HazeAnchors)
		{
			Points.Add(Anchor.Position);
		}
	}
	return Points;
}

int32 URogue10mMeleeVfxComponent::GetActiveImpactCount() const { return Impacts.Num(); }
int32 URogue10mMeleeVfxComponent::GetActiveRangeCount() const { return Ranges.Num(); }

int32 URogue10mMeleeVfxComponent::GetTrailSampleCount() const
{
	int32 Count = 0;
	for (const FTrail& Trail : Trails)
	{
		Count += Trail.Primary.Samples.Num() + Trail.Secondary.Samples.Num();
	}
	return Count;
}

TOptional<FVector> URogue10mMeleeVfxComponent::GetLastImpactPoint(double EarliestTime) const
{
	return Impacts.IsEmpty() || Impacts.Last().Time < EarliestTime
		? TOptional<FVector>() : TOptional<FVector>(Impacts.Last().Point);
}

const TArray<FVector>* URogue10mMeleeVfxComponent::GetLastRangeOutline(double EarliestTime) const
{
	return Ranges.IsEmpty() || Ranges.Last().Time < EarliestTime ? nullptr : &Ranges.Last().Outline;
}

int32 URogue10mMeleeVfxComponent::GetLastPresentationTier() const
{
	if (Ranges.IsEmpty())
	{
		return Impacts.IsEmpty() ? INDEX_NONE : Impacts.Last().Tier;
	}
	return Impacts.IsEmpty() || Ranges.Last().Time >= Impacts.Last().Time ? Ranges.Last().Tier : Impacts.Last().Tier;
}
#endif

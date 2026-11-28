#if WITH_DEV_AUTOMATION_TESTS

#include "CollisionQueryParams.h"
#include "Components/ActorComponent.h"
#include "Components/BoxComponent.h"
#include "Components/SceneComponent.h"
#include "Engine/Engine.h"
#include "Engine/GameInstance.h"
#include "Engine/HitResult.h"
#include "Engine/World.h"
#include "GameFramework/Actor.h"
#include "GameFramework/GameModeBase.h"
#include "GameFramework/WorldSettings.h"
#include "Misc/AutomationTest.h"
#include "Misc/ScopeExit.h"
#include "Physics/Experimental/PhysScene_Chaos.h"
#include "ProceduralMeshComponent.h"
#include "Rogue10mAttackSkillData.h"
#include "Rogue10mMeleeVfxComponent.h"
#include "Rogue10mMeleeVfxGeometry.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRogue10mMeleeVfxRangeTest,
	"Rogue10m.Combat.MeleeVfx.RangeProjection",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FRogue10mMeleeVfxRangeTest::RunTest(const FString& Parameters)
{
	using Rogue10m::MeleeVfx::MakeRangeFootprint;
	using EShape = ERogue10mAttackShape;
	const FVector Center(120.0, -40.0, 150.0);
	const FVector BoxExtent(130.0, 42.0, 70.0);
	const FQuat BoxRotation = FRotator(-32.0, 22.0, 5.0).Quaternion();
	URogue10mAttackSkillData* Data = NewObject<URogue10mAttackSkillData>();
	Data->AttackShape = EShape::LinearBox;
	Data->AttackRange = 130.0f;
	Data->BoxHalfWidth = 28.0f;
	Data->BoxHalfHeight = 70.0f;
	const FVector QueryForward = BoxRotation.GetForwardVector();
	const auto Query = Rogue10m::MeleeVfx::ResolveMeleeQuery(*Data, Center, QueryForward, BoxRotation, 1.5f);
	TestTrue(TEXT("Shared query applies range bonuses to reach and width and retains the resolved aim"),
		Query && Query->Shape.GetExtent().Equals(FVector(97.5, 42.0, 70.0)) &&
		Query->Center.Equals(Center + QueryForward * 97.5) && Query->Rotation.Equals(BoxRotation));

	const auto Box = MakeRangeFootprint(EShape::LinearBox, Center, BoxRotation, BoxExtent, FVector::ForwardVector, 0.0f);
	if (!TestTrue(TEXT("Projected box is a bounded convex outline"), Box.Num() >= 4 && Box.Num() <= 6))
	{
		return false;
	}
	const FBox BoxBounds = FBox(Box);
	const FVector AlongX = BoxRotation.GetAxisX().GetAbs() * BoxExtent.X;
	const FVector AlongY = BoxRotation.GetAxisY().GetAbs() * BoxExtent.Y;
	const FVector AlongZ = BoxRotation.GetAxisZ().GetAbs() * BoxExtent.Z;
	const FVector Extent = AlongX + AlongY + AlongZ;
	TestTrue(TEXT("Box projection includes the direction, width and height of the actual tilted volume"),
		BoxBounds.GetExtent().Equals(FVector(Extent.X, Extent.Y, 0.0), 1.e-5));
	TestTrue(TEXT("Box projection keeps the query center"), BoxBounds.GetCenter().Equals(Center, 1.e-5));

	const double Radius = 180.0;
	const FVector SphereExtent(Radius);
	const auto Circle = MakeRangeFootprint(EShape::Circle, Center, FQuat::Identity, SphereExtent, FVector::ForwardVector, 0.0f);
	TestTrue(TEXT("Circle remains centered on the query's resolved world center"),
		Circle.Num() >= 16 && Circle[0].Equals(Center + FVector(Radius, 0, 0)) &&
		FBox(Circle).GetCenter().Equals(Center));
	for (const FVector& Point : Circle)
	{
		TestTrue(TEXT("Circle vertices remain on the true horizontal radius"),
			FMath::IsNearlyEqual(FVector::Dist2D(Point, Center), Radius, 1.e-5) && Point.Z == Center.Z);
	}

	const auto LevelArc = MakeRangeFootprint(EShape::Arc, Center, FQuat::Identity, SphereExtent, FVector::RightVector, 90.0f);
	if (TestTrue(TEXT("Level arc has an apex and two limits"), LevelArc.Num() >= 3))
	{
		const FVector FirstEdge = LevelArc[1] - Center;
		const FVector LastEdge = LevelArc.Last() - Center;
		const double Limit = FMath::Cos(UE_DOUBLE_PI / 4.0) * Radius;
		TestTrue(TEXT("Level arc edges respect the 90 degree width around query yaw"),
			LevelArc[0].Equals(Center) && FirstEdge.Equals(FVector(Limit, Limit, 0.0), 1.e-5) &&
			LastEdge.Equals(FVector(-Limit, Limit, 0.0), 1.e-5));
	}
	const FVector PitchedForward = FRotator(-35.0, 70.0, 0.0).Vector();
	const double DotThreshold = FMath::Cos(FMath::DegreesToRadians(40.0));
	const auto PitchedArc = MakeRangeFootprint(EShape::Arc, Center, FQuat::Identity, SphereExtent, PitchedForward, 80.0f);
	TestTrue(TEXT("Pitched arc has an outline"), PitchedArc.Num() >= 3);
	for (const FVector& Point : PitchedArc)
	{
		const FVector ProjectedDirection = (Point - Center) / Radius;
		if (!ProjectedDirection.IsNearlyZero())
		{
			const double Vertical = FMath::Sqrt(FMath::Max(0.0, 1.0 - ProjectedDirection.SizeSquared()));
			const FVector BoundaryDirection = ProjectedDirection + FVector(0.0, 0.0, -Vertical);
			TestTrue(TEXT("Pitched outline remains inside the attack's radius and forward-dot cone"),
				ProjectedDirection.SizeSquared() <= 1.0 + 1.e-5 &&
				FVector::DotProduct(BoundaryDirection, PitchedForward) >= DotThreshold - 1.e-5);
		}
	}
	TestTrue(TEXT("Non-melee queries do not render a footprint"),
		MakeRangeFootprint(EShape::Projectile, Center, FQuat::Identity, BoxExtent, FVector::ForwardVector, 90.0f).IsEmpty());
	TestTrue(TEXT("Degenerate arc direction does not render a footprint"),
		MakeRangeFootprint(EShape::Arc, Center, FQuat::Identity, SphereExtent, FVector::ZeroVector, 90.0f).IsEmpty());
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRogue10mMeleeVfxContactTest,
	"Rogue10m.Combat.MeleeVfx.ImpactPlacement",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FRogue10mMeleeVfxContactTest::RunTest(const FString& Parameters)
{
	using Rogue10m::MeleeVfx::FindCapsuleImpact;
	const FVector Center(200.0, 400.0, 500.0);
	const FVector Hand = Center + FVector(-50.0, 0.0, 33.0);
	const auto Punch = FindCapsuleImpact(Center, FVector::UpVector, 30.0, 90.0, Hand, Hand, Center - FVector(200.0, 0.0, 0.0));
	TestTrue(TEXT("Hand cue preserves the striking hand's height on the near capsule side"),
		Punch.Location.Equals(Center + FVector(-30.0, 0.0, 33.0)) && Punch.Normal.Equals(-FVector::ForwardVector));

	const FVector BladeStart = Center + FVector(-55.0, -70.0, 25.0);
	const FVector BladeEnd = Center + FVector(-55.0, 70.0, 25.0);
	const auto Blade = FindCapsuleImpact(Center, FVector::UpVector, 30.0, 90.0, BladeStart, BladeEnd, BladeStart);
	TestTrue(TEXT("Cue uses nearest point along a blade, including contact height"),
		Blade.Location.Equals(Center + FVector(-30.0, 0.0, 25.0)) && Blade.Normal.Equals(-FVector::ForwardVector));

	const FVector SideHand = Center + FVector(0.0, 25.0, 52.0);
	const auto Rotated = FindCapsuleImpact(Center, FVector::RightVector, 30.0, 90.0, SideHand, SideHand, SideHand);
	TestTrue(TEXT("Cue uses the actual up axis on tilted capsules"),
		Rotated.Location.Equals(Center + FVector(0.0, 25.0, 30.0)) && Rotated.Normal.Equals(FVector::UpVector));

	const FVector Above = Center + FVector(0.0, 0.0, 150.0);
	const auto Cap = FindCapsuleImpact(Center, FVector::UpVector, 30.0, 90.0, Above, Above, Above);
	TestTrue(TEXT("Overhead hits can point at the actual upper cap"),
		Cap.Location.Equals(Center + FVector(0.0, 0.0, 90.0)) && Cap.Normal.Equals(FVector::UpVector));

	const auto Degenerate = FindCapsuleImpact(Center, FVector::UpVector, 30.0, 90.0, Center, Center, Center);
	TestTrue(TEXT("A point exactly on the axis falls back to a valid radial point"),
		!Degenerate.Location.ContainsNaN() && FMath::IsNearlyEqual(FVector::Dist2D(Degenerate.Location, Center), 30.0, 1.e-5) &&
		FMath::IsNearlyEqual(Degenerate.Location.Z, Center.Z, 1.e-5));
	return !HasAnyErrors();
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FRogue10mFinisherGroundWakeTest,
	"Rogue10m.Combat.MeleeVfx.FinisherGroundWake",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FRogue10mFinisherGroundWakeTest::RunTest(const FString& Parameters)
{
	constexpr int32 GroundWakeSection = 3;
	constexpr int32 GroundFilamentSection = 6;
	constexpr int32 MaxFilamentPaths = 14;
	constexpr int32 MaxFilamentPoints = 5;
	constexpr int32 MaxFilamentTriangles = MaxFilamentPaths * (MaxFilamentPoints - 1) * 4;
	constexpr int32 MaxFilamentBufferTriangles = 256; // Power-of-two bucket, including degenerate padding.
	constexpr double FilamentLiftCm = 3.8;
	constexpr double MaxFilamentStepCm = 14.0;
	constexpr double AttackReach = 165.0;
	constexpr double VisualReach = 305.25;
	constexpr double LedgeHalfWidth = 45.0;
	constexpr double GapNearEdge = 165.0;
	const FVector FlatOrigin = FVector::ZeroVector;
	const FVector LedgeOrigin(0.0, 1200.0, 0.0);
	const FVector GapOrigin(0.0, 2400.0, 0.0);
	if (!TestNotNull(TEXT("The engine is initialized for the physics fixture"), GEngine))
	{
		return false;
	}

	const auto Init = UWorld::InitializationValues().CreatePhysicsScene(true).CreateNavigation(false)
		.CreateAISystem(false).ShouldSimulatePhysics(false);
	UWorld* World = UWorld::CreateWorld(EWorldType::Game, false, NAME_None, nullptr, true, ERHIFeatureLevel::Num, &Init);
	if (!TestNotNull(TEXT("An isolated physics world exists"), World))
	{
		return false;
	}
	GEngine->CreateNewWorldContext(EWorldType::Game).SetCurrentWorld(World);
	ON_SCOPE_EXIT
	{
		World->BeginTearingDown();
		if (World->HasBegunPlay())
		{
			World->EndPlay(EEndPlayReason::Quit);
		}
		World->DestroyWorld(false);
		GEngine->DestroyWorldContext(World);
	};
	World->SetGameInstance(NewObject<UGameInstance>(GEngine));
	World->GetWorldSettings()->DefaultGameMode = AGameModeBase::StaticClass();
	FURL URL;
	URL.AddOption(TEXT("game=/Script/Engine.GameModeBase"));
	if (!TestTrue(TEXT("The isolated world uses only the engine base game mode"), World->SetGameMode(URL)))
	{
		return false;
	}
	World->InitializeActorsForPlay(URL);

	const auto AddFloor = [World](const FVector& Center, const FVector& Extent)
	{
		AActor* FloorActor = World->SpawnActor<AActor>();
		if (!FloorActor)
		{
			return false;
		}
		auto* Floor = NewObject<UBoxComponent>(FloorActor);
		Floor->SetMobility(EComponentMobility::Static);
		Floor->SetBoxExtent(Extent);
		Floor->SetCollisionEnabled(ECollisionEnabled::QueryOnly);
		Floor->SetCollisionObjectType(ECC_WorldStatic);
		Floor->SetCollisionResponseToAllChannels(ECR_Block);
		FloorActor->SetRootComponent(Floor);
		FloorActor->AddInstanceComponent(Floor);
		FloorActor->SetActorLocation(Center);
		Floor->RegisterComponent();
		return Floor->IsRegistered();
	};
	const bool bFloorsReady = AddFloor(FlatOrigin + FVector(180.0, 0.0, -10.0), FVector(380.0, 260.0, 10.0))
		&& AddFloor(LedgeOrigin + FVector(180.0, 0.0, -10.0), FVector(380.0, LedgeHalfWidth, 10.0))
		&& AddFloor(LedgeOrigin + FVector(180.0, 0.0, -28.0), FVector(380.0, 260.0, 10.0))
		&& AddFloor(GapOrigin + FVector(GapNearEdge - 160.0, 0.0, -10.0), FVector(160.0, 260.0, 10.0))
		&& AddFloor(GapOrigin + FVector(GapNearEdge + 44.0 + 160.0, 0.0, -10.0), FVector(160.0, 260.0, 10.0));
	if (!TestTrue(TEXT("Flat, 18 cm ledge, and 44 cm gap fixtures use world-static collision"), bFloorsReady))
	{
		return false;
	}

	const auto AddWakeOwner = [World](const FVector& Origin) -> URogue10mMeleeVfxComponent*
	{
		AActor* Owner = World->SpawnActor<AActor>();
		if (!Owner)
		{
			return nullptr;
		}
		auto* Root = NewObject<USceneComponent>(Owner);
		Owner->SetRootComponent(Root);
		Owner->AddInstanceComponent(Root);
		Root->RegisterComponent();
		Owner->SetActorLocation(Origin);
		auto* Vfx = NewObject<URogue10mMeleeVfxComponent>(Owner);
		Owner->AddInstanceComponent(Vfx);
		Vfx->RegisterComponent();
		return Vfx;
	};
	auto* Flat = AddWakeOwner(FlatOrigin);
	auto* FlatRepeat = AddWakeOwner(FlatOrigin);
	auto* Ledge = AddWakeOwner(LedgeOrigin);
	auto* Gap = AddWakeOwner(GapOrigin);
	if (!TestTrue(TEXT("All owners have production melee VFX components"), Flat && FlatRepeat && Ledge && Gap))
	{
		return false;
	}
	World->BeginPlay();
	if (!TestTrue(TEXT("The world starts the production component tick"), World->HasBegunPlay()))
	{
		return false;
	}
	auto* Scene = World->GetPhysicsScene();
	if (!TestNotNull(TEXT("The world supplies a native trace scene"), Scene))
	{
		return false;
	}
	Scene->ProcessAsyncPhysicsStateJobs(true);
	Scene->ProcessDeferredCreatePhysicsState();
	Scene->Flush();

	const auto TraceFloor = [World](const FVector& Point) -> TOptional<double>
	{
		FHitResult Hit;
		const FCollisionObjectQueryParams StaticObjects(ECC_WorldStatic);
		const FVector HalfTrace(0.0, 0.0, 75.0);
		if (!World->LineTraceSingleByObjectType(Hit, Point + HalfTrace, Point - HalfTrace, StaticObjects))
		{
			return {};
		}
		return Hit.ImpactPoint.Z;
	};
	const auto HasFloorAt = [&TraceFloor](const FVector& Point, double Height)
	{
		const auto HitHeight = TraceFloor(Point);
		return HitHeight && FMath::IsNearlyEqual(*HitHeight, Height, 0.05);
	};
	if (!TestTrue(TEXT("Native traces see both lips, a dropped side, and the unsupported gap"),
		HasFloorAt(FlatOrigin, 0.0) && HasFloorAt(LedgeOrigin, 0.0)
		&& HasFloorAt(LedgeOrigin + FVector(100.0, LedgeHalfWidth + 10.0, 0.0), -18.0)
		&& HasFloorAt(GapOrigin + FVector(GapNearEdge - 10.0, 0.0, 0.0), 0.0)
		&& !TraceFloor(GapOrigin + FVector(GapNearEdge + 22.0, 0.0, 0.0))
		&& HasFloorAt(GapOrigin + FVector(GapNearEdge + 54.0, 0.0, 0.0), 0.0)))
	{
		return false;
	}

	const double WakeStart = World->GetTimeSeconds();
	URogue10mMeleeVfxComponent* Components[] = {Flat, FlatRepeat, Ledge, Gap};
	for (auto* Vfx : Components)
	{
		const FVector Origin = Vfx->GetOwner()->GetActorLocation();
		Vfx->ShowGroundWake(Origin, FVector::ForwardVector, Origin.Z, AttackReach);
		if (!TestTrue(TEXT("Production ground wake enables the registered component tick"),
			Vfx->IsRegistered() && Vfx->IsComponentTickEnabled()))
		{
			return false;
		}
	}
	const auto AdvanceWake = [World, &Components](int32 FrameCount)
	{
		constexpr float Step = 1.0f / 60.0f;
		for (int32 Frame = 0; Frame < FrameCount; ++Frame)
		{
			World->Tick(LEVELTICK_TimeOnly, Step);
		}
		// The editor automation world only advances its clock here. Dispatch the same
		// virtual component tick used by the scheduler to sample production geometry.
		for (auto* Vfx : Components)
		{
			static_cast<UActorComponent*>(Vfx)->TickComponent(Step, LEVELTICK_All, &Vfx->PrimaryComponentTick);
		}
	};
	AdvanceWake(9);
	if (!TestTrue(TEXT("The isolated world advances the wake to 150ms"),
		FMath::IsNearlyEqual(World->GetTimeSeconds() - WakeStart, 0.15, 0.002)))
	{
		return false;
	}

	struct FGroundGeometry
	{
		FBox Bounds = FBox(ForceInit);
		TArray<FVector> TriangleVertices;
		int32 BufferTriangleCount = 0;
	};
	const auto FindCueMesh = [](const URogue10mMeleeVfxComponent& Vfx) -> UProceduralMeshComponent*
	{
		TInlineComponentArray<UProceduralMeshComponent*> Meshes(Vfx.GetOwner());
		for (auto* Mesh : Meshes)
		{
			if (Mesh->ComponentHasTag(TEXT("Rogue10m.MeleeVfx")))
			{
				return Mesh;
			}
		}
		return nullptr;
	};
	const auto SampleGround = [this, &FindCueMesh](const URogue10mMeleeVfxComponent& Vfx, int32 SectionIndex, const TCHAR* Label)
	{
		FGroundGeometry Result;
		auto* Mesh = FindCueMesh(Vfx);
		if (!TestNotNull(FString::Printf(TEXT("%s has the production cue mesh"), Label), Mesh))
		{
			return Result;
		}
		const auto* Section = Mesh->GetProcMeshSection(SectionIndex);
		if (!TestTrue(FString::Printf(TEXT("%s has a visible indexed ground section"), Label),
			Section && Section->bSectionVisible && !Section->ProcIndexBuffer.IsEmpty()
			&& Section->ProcIndexBuffer.Num() % 3 == 0))
		{
			return Result;
		}
		TestTrue(FString::Printf(TEXT("%s has no collision, attack outline, or impact cue"), Label),
			Mesh->GetCollisionEnabled() == ECollisionEnabled::NoCollision && !Section->bEnableCollision
			&& Vfx.GetActiveRangeCount() == 0 && Vfx.GetActiveImpactCount() == 0);
		Result.BufferTriangleCount = Section->ProcIndexBuffer.Num() / 3;
		const FVector Origin = Vfx.GetOwner()->GetActorLocation();
		for (int32 Index = 0; Index < Section->ProcIndexBuffer.Num(); Index += 3)
		{
			const uint32 A = Section->ProcIndexBuffer[Index];
			const uint32 B = Section->ProcIndexBuffer[Index + 1];
			const uint32 C = Section->ProcIndexBuffer[Index + 2];
			const auto& Vertices = Section->ProcVertexBuffer;
			if (A >= static_cast<uint32>(Vertices.Num()) || B >= static_cast<uint32>(Vertices.Num())
				|| C >= static_cast<uint32>(Vertices.Num()))
			{
				AddError(FString::Printf(TEXT("%s contains an out-of-range index"), Label));
				return Result;
			}
			const FVector P0 = Mesh->GetComponentTransform().TransformPosition(Vertices[A].Position) - Origin;
			const FVector P1 = Mesh->GetComponentTransform().TransformPosition(Vertices[B].Position) - Origin;
			const FVector P2 = Mesh->GetComponentTransform().TransformPosition(Vertices[C].Position) - Origin;
			if (P0.ContainsNaN() || P1.ContainsNaN() || P2.ContainsNaN())
			{
				AddError(FString::Printf(TEXT("%s contains nonfinite mesh vertices"), Label));
				return Result;
			}
			// Ignore the procedural topology bucket's collapsed padding triangles.
			if (FVector::CrossProduct(P1 - P0, P2 - P0).SizeSquared() > UE_SMALL_NUMBER)
			{
				Result.Bounds += P0;
				Result.Bounds += P1;
				Result.Bounds += P2;
				Result.TriangleVertices.Append({P0, P1, P2});
			}
		}
		return Result;
	};
	const FGroundGeometry Open = SampleGround(*Flat, GroundWakeSection, TEXT("Flat floor"));
	const FGroundGeometry Repeat = SampleGround(*FlatRepeat, GroundWakeSection, TEXT("Repeated flat floor"));
	const FGroundGeometry Side = SampleGround(*Ledge, GroundWakeSection, TEXT("Side ledge"));
	const FGroundGeometry Break = SampleGround(*Gap, GroundWakeSection, TEXT("Forward gap"));
	if (!TestTrue(TEXT("All floor cases draw nondegenerate gold triangles"),
		Open.Bounds.IsValid && Repeat.Bounds.IsValid && Side.Bounds.IsValid && Break.Bounds.IsValid))
	{
		return false;
	}
	TestTrue(TEXT("The same trace and origin produce the same gold topology and vertices"),
		Open.TriangleVertices == Repeat.TriangleVertices);
	TestTrue(TEXT("The flat gold fan extends to both sides and spans at least 120 cm"),
		Open.Bounds.GetSize().Y >= 120.0 && Open.Bounds.Min.Y <= -35.0 && Open.Bounds.Max.Y >= 35.0);
	TestTrue(TEXT("The 165 cm query yields approximately 305.25 cm of visual reach on flat ground"),
		FMath::IsNearlyEqual(Open.Bounds.Max.X, VisualReach, 4.0) && Open.Bounds.Min.X >= 16.0
		&& Open.TriangleVertices.Num() >= 120 * 3);
	TestTrue(TEXT("A side ledge keeps the wider forked geometry on the upper surface"),
		Side.Bounds.Min.Y >= -LedgeHalfWidth - 4.0 && Side.Bounds.Max.Y <= LedgeHalfWidth + 4.0
		&& Side.Bounds.Max.X >= VisualReach - 4.0 && Side.Bounds.Min.Z > 1.0);
	TestTrue(TEXT("The gold path stops before an open gap even with a coplanar floor beyond it"),
		Break.Bounds.Max.X > 90.0 && Break.Bounds.Max.X <= GapNearEdge + 4.0 && Break.Bounds.Min.Z > 1.0);
	AddInfo(FString::Printf(TEXT("KNUCKLE_GROUND_WAKE_QA flat_reach_cm=%.2f flat_width_cm=%.2f flat_triangles=%d ")
		TEXT("ledge_width_cm=%.2f gap_reach_cm=%.2f"),
		Open.Bounds.Max.X, Open.Bounds.GetSize().Y, Open.TriangleVertices.Num() / 3,
		Side.Bounds.GetSize().Y, Break.Bounds.Max.X));

	const auto SupportsFilament = [&HasFloorAt](const FVector& Point)
	{
		return !Point.ContainsNaN() && FMath::IsNearlyEqual(Point.Z, FilamentLiftCm, 0.05)
			&& HasFloorAt(Point, Point.Z - FilamentLiftCm);
	};
	const auto CheckFilamentPaths = [this, &SupportsFilament](const TArray<TArray<FVector>>& Paths, const TCHAR* Label)
	{
		TestTrue(FString::Printf(TEXT("%s has a bounded and nonempty set of ground filaments"), Label),
			Paths.Num() >= 1 && Paths.Num() <= MaxFilamentPaths);
		int32 TurningPaths = 0;
		for (const TArray<FVector>& Path : Paths)
		{
			TestTrue(FString::Printf(TEXT("%s filament has two to five centerline vertices"), Label),
				Path.Num() >= 2 && Path.Num() <= MaxFilamentPoints);
			bool bSupported = true;
			bool bLocalSteps = true;
			bool bTurns = false;
			for (int32 Index = 0; Index < Path.Num(); ++Index)
			{
				const FVector& Point = Path[Index];
				bSupported &= SupportsFilament(Point);
				if (Index > 0)
				{
					const FVector& Previous = Path[Index - 1];
					const double Distance = FVector::Dist2D(Previous, Point);
					bLocalSteps &= Distance > UE_KINDA_SMALL_NUMBER && Distance <= MaxFilamentStepCm + 0.01;
					bSupported &= SupportsFilament((Previous + Point) * 0.5);
					if (Index > 1)
					{
						const FVector Into = (Previous - Path[Index - 2]).GetSafeNormal2D();
						const FVector Out = (Point - Previous).GetSafeNormal2D();
						bTurns |= FMath::Abs(FVector::CrossProduct(Into, Out).Z) >= 0.087;
					}
				}
			}
			TestTrue(FString::Printf(TEXT("%s filament centerline vertices and midpoints trace to the upper floor"), Label),
				bSupported);
			TestTrue(FString::Printf(TEXT("%s filament steps are nonzero and at most fourteen centimeters"), Label),
				bLocalSteps);
			TurningPaths += bTurns ? 1 : 0;
		}
		return TurningPaths;
	};
	const auto CheckFilamentMesh = [this, &SampleGround](const URogue10mMeleeVfxComponent& Vfx, const TCHAR* Label)
	{
		FGroundGeometry Geometry = SampleGround(Vfx, GroundFilamentSection, Label);
		TestTrue(FString::Printf(TEXT("%s filament mesh has real triangles and fits the triangle budget"), Label),
			Geometry.Bounds.IsValid && Geometry.TriangleVertices.Num() <= 3 * MaxFilamentTriangles
			&& Geometry.BufferTriangleCount <= MaxFilamentBufferTriangles);
		return Geometry;
	};
	const auto FlatPaths = Flat->GetGroundWakeFilamentPaths();
	const auto RepeatPaths = FlatRepeat->GetGroundWakeFilamentPaths();
	const auto LedgePaths = Ledge->GetGroundWakeFilamentPaths();
	const auto GapPaths = Gap->GetGroundWakeFilamentPaths();
	const int32 FlatTurns = CheckFilamentPaths(FlatPaths, TEXT("Flat floor"));
	CheckFilamentPaths(LedgePaths, TEXT("Side ledge"));
	CheckFilamentPaths(GapPaths, TEXT("Forward gap"));
	TestTrue(TEXT("Several flat filaments turn along their centerlines"), FlatTurns >= 2);
	TestTrue(TEXT("The same trace and origin produce the same ordered filament paths"), FlatPaths == RepeatPaths);
	const FGroundGeometry FlatFilaments = CheckFilamentMesh(*Flat, TEXT("Flat floor"));
	const FGroundGeometry RepeatFilaments = CheckFilamentMesh(*FlatRepeat, TEXT("Repeated flat floor"));
	const FGroundGeometry LedgeFilaments = CheckFilamentMesh(*Ledge, TEXT("Side ledge"));
	const FGroundGeometry GapFilaments = CheckFilamentMesh(*Gap, TEXT("Forward gap"));
	TestTrue(TEXT("The same trace and origin produce the same rendered filament vertices"),
		FlatFilaments.TriangleVertices == RepeatFilaments.TriangleVertices);
	TestTrue(TEXT("The short filament mesh stays near the upper side ledge"),
		LedgeFilaments.Bounds.Min.Y >= -LedgeHalfWidth - 4.0 && LedgeFilaments.Bounds.Max.Y <= LedgeHalfWidth + 4.0);
	TestTrue(TEXT("The short filament mesh does not cross to the coplanar far side of the gap"),
		GapFilaments.Bounds.Max.X <= GapNearEdge + 4.0);
	AddInfo(FString::Printf(TEXT("KNUCKLE_GROUND_FILAMENT_QA flat_paths=%d flat_turning_paths=%d flat_triangles=%d ")
		TEXT("ledge_paths=%d gap_paths=%d"), FlatPaths.Num(), FlatTurns,
		FlatFilaments.TriangleVertices.Num() / 3, LedgePaths.Num(), GapPaths.Num()));

	const auto SampleHaze = [this, &HasFloorAt](const URogue10mMeleeVfxComponent& Vfx, const TCHAR* Label)
	{
		const TArray<FVector> Anchors = Vfx.GetGroundHazeAnchorPoints();
		TestTrue(FString::Printf(TEXT("%s has between one and five ground haze anchors"), Label),
			Anchors.Num() >= 1 && Anchors.Num() <= 5);
		for (const FVector& Anchor : Anchors)
		{
			TestTrue(FString::Printf(TEXT("%s haze anchor is finite and on traced ground"), Label),
				!Anchor.ContainsNaN() && HasFloorAt(Anchor, Anchor.Z));
		}
		return Anchors;
	};
	const TArray<FVector> FlatHaze = SampleHaze(*Flat, TEXT("Flat floor"));
	const TArray<FVector> RepeatHaze = SampleHaze(*FlatRepeat, TEXT("Repeated flat floor"));
	const TArray<FVector> LedgeHaze = SampleHaze(*Ledge, TEXT("Side ledge"));
	const TArray<FVector> GapHaze = SampleHaze(*Gap, TEXT("Forward gap"));
	TestTrue(TEXT("The same origin and trace produce the same ground haze anchors"), FlatHaze == RepeatHaze);
	TestTrue(TEXT("Flat ground supports haze on both flanks"),
		FlatHaze.ContainsByPredicate([](const FVector& Anchor) { return Anchor.Y > 1.0; })
		&& FlatHaze.ContainsByPredicate([](const FVector& Anchor) { return Anchor.Y < -1.0; }));
	for (const FVector& Anchor : LedgeHaze)
	{
		TestTrue(TEXT("The haze stays on the same upper surface beside an 18 cm ledge"),
			FMath::Abs(Anchor.Y - LedgeOrigin.Y) <= LedgeHalfWidth + 0.05 && FMath::IsNearlyZero(Anchor.Z, 0.05));
	}
	for (const FVector& Anchor : GapHaze)
	{
		TestTrue(TEXT("The haze does not skip over the open gap to the far floor"),
			Anchor.X - GapOrigin.X <= GapNearEdge + 0.05);
	}
	AddInfo(FString::Printf(TEXT("KNUCKLE_GROUND_HAZE_QA flat_anchors=%d ledge_anchors=%d gap_anchors=%d"),
		FlatHaze.Num(), LedgeHaze.Num(), GapHaze.Num()));

	TestTrue(TEXT("The repeated wake owner moves after releasing ground haze"),
		FlatRepeat->GetOwner()->SetActorLocation(FlatOrigin + FVector(55.0, 100.0, 20.0)));
	AdvanceWake(12);
	TestTrue(TEXT("Ground haze keeps its original world anchors at 350ms after its owner moves"),
		FlatRepeat->GetGroundHazeAnchorPoints() == RepeatHaze);
	TestTrue(TEXT("Ground filaments keep their original world paths at 350ms after their owner moves"),
		FlatRepeat->GetGroundWakeFilamentPaths() == RepeatPaths);
	AdvanceWake(10);
	auto* FlatMesh = FindCueMesh(*Flat);
	const auto* ExpiredGold = FlatMesh ? FlatMesh->GetProcMeshSection(GroundWakeSection) : nullptr;
	TestTrue(TEXT("The main gold wake has ended near 519ms"), !ExpiredGold || ExpiredGold->ProcIndexBuffer.IsEmpty());
	const FGroundGeometry Residual = CheckFilamentMesh(*Flat, TEXT("Flat floor near 519ms"));
	AddInfo(FString::Printf(TEXT("KNUCKLE_GROUND_FILAMENT_QA remaining_triangles_519ms=%d"),
		Residual.TriangleVertices.Num() / 3));
	AdvanceWake(32);
	for (const auto* Vfx : Components)
	{
		auto* Mesh = FindCueMesh(*Vfx);
		const auto* Section = Mesh ? Mesh->GetProcMeshSection(GroundWakeSection) : nullptr;
		TestTrue(TEXT("The gold wake clears and stops ticking after its lifetime"),
			(!Section || Section->ProcIndexBuffer.IsEmpty()) && !Vfx->IsComponentTickEnabled());
		const auto* Filaments = Mesh ? Mesh->GetProcMeshSection(GroundFilamentSection) : nullptr;
		TestTrue(TEXT("Ground filaments clear their paths and mesh buffers after their lifetime"),
			Vfx->GetGroundWakeFilamentPaths().IsEmpty() && (!Filaments || Filaments->ProcIndexBuffer.IsEmpty()));
		TestTrue(TEXT("Ground haze clears its anchors and active components after its lifetime"),
			Vfx->GetGroundHazeAnchorPoints().IsEmpty() && Vfx->GetActiveGroundHazeCount() == 0);
	}
	return !HasAnyErrors();
}

#endif

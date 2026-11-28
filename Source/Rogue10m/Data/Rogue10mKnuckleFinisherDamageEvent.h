#pragma once

#include "Engine/DamageEvents.h"
#include "GameFramework/DamageType.h"
#include "Math/Vector.h"

/** Generic damage carrying a world-space direction for this contact's optional lethal presentation. */
struct FRogue10mKnuckleFinisherDamageEvent final : FDamageEvent
{
	static constexpr int32 ClassID = 0x52313046; // R10F

	explicit FRogue10mKnuckleFinisherDamageEvent(const FVector& InDirection)
		: FDamageEvent(UDamageType::StaticClass())
		, Direction(InDirection.GetSafeNormal2D())
	{
	}

	int32 GetTypeID() const override { return ClassID; }
	bool IsOfType(int32 InID) const override { return InID == ClassID || FDamageEvent::IsOfType(InID); }

	const FVector Direction;
};

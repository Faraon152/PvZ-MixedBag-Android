#pragma once

// Mixed Bag reverse-engineering constants.
// Values below are provisional until recovered from the original GOTY executable.
// Keep every unverified gameplay value centralized here; do not treat TODO(RE)
// values as confirmed Mixed Bag balance data.

namespace MixedBag::Brickhead
{
// Temporary deterministic device-only test. Remove after M4.1 validation.
inline constexpr bool ENABLE_PHONE_TEST_SPAWN = false; // disabled until original spawn rules are recovered
// TODO(RE): recover exact brick helmet health from Mixed Bag 1.0.4.
inline constexpr int HELM_HEALTH = 2200;

// TODO(RE): recover exact Brickhead body health from Mixed Bag 1.0.4.
inline constexpr int BODY_HEALTH = 270;

// Damage-stage boundaries are expressed as remaining-health fractions.
// TODO(RE): verify the original thresholds and rounding behavior.
inline constexpr float STAGE_1_REMAINING_FRACTION = 2.0f / 3.0f;
inline constexpr float STAGE_2_REMAINING_FRACTION = 1.0f / 3.0f;

// TODO(RE): recover wave availability, weight, and unlock level from the
// original zombie definition / spawn-selection code.
inline constexpr int STARTING_LEVEL = 6;
inline constexpr int FIRST_ALLOWED_WAVE = 10;
inline constexpr int PICK_WEIGHT = 1500;
inline constexpr int ZOMBIE_VALUE = 7;
} // namespace MixedBag::Brickhead

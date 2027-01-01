#pragma once

// Auto-verified from PlantsVsZombies(1).exe (Mixed Bag 1.0.4)
// Source SHA-256: 3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9
// All values match engine/mixedbag/data/mixedbag_defs.json (validate_mixedbag_all_tables.py).

#include <array>
#include <cstdint>

namespace mixedbag::systems {

enum class ModifierType : int32_t {
    PORTALS = 0,
    LITTLE_ZOMBIES = 1,
    CONVEYOR = 2,
    ADVENTURE_PLUS = 3,
    GRAVE_DANGER = 4,
    FOGGY = 5,
    AMBUSH = 6,
    RAINING_SEEDS = 7,
    CLOUDY_DAY = 8,
    INVISIGHOUL = 9,
    BLOOD_MOON = 10,
    HORDE = 11,
    QUICK = 12,
    SCARY_POTTER = 13,
    GIGA_ZOMBIES = 14,
    HEAL_MOON = 15,
    BOOGIE_MOON = 16,
    GIGA_MOON = 17,
    NUM_MODIFIERS = 18
};

enum class DeckType : int32_t {
    DEFAULT_DECK = 0,
    MUSHROOM_DECK = 1,
    STALLER_DECK = 2,
    ZOMBIE_DECK = 3,
    DEBUG_DECK = 4,
    NUM_ACTIVE_DECKS = 5
};

enum class GadgetType : int32_t {
    SHOVEL = 0,
    BUTTER = 1,
    LADDER = 2,
    GLOVE = 3,
    BOWLINGNUT = 4,
    SPRAY = 5,
    CHOCOLATE = 6,
    MALLET = 7,
    NUM_ACTIVE_GADGETS = 8
};

enum class PerkType : int32_t {
    MORE_STARTING_SUN = 0,
    RAKE = 1,
    MOWERPAK = 2,
    MORE_SEED_SLOTS = 3,
    MORE_REWARDS = 4,
    SMALL_NIGHT_SUNS = 5,
    DOUBLE_SKY_SUN = 6,
    SLOW_START = 7,
    LONGER_EFFECT = 8,
    TRIAL_SEED = 9,
    STARTING_SEED = 10,
    EXTRA_SPACE = 11,
    HYPNO_ZOMBIES = 12,
    SWEET_TOOTH = 13,
    NUM_ACTIVE_PERKS = 14
};

struct GadgetCostSpec {
    GadgetType type;
    int32_t cost;
    int32_t field_0x0c;
    int32_t field_0x10;
};

inline constexpr std::array<GadgetCostSpec, 8> kActiveGadgets = {{
    {GadgetType::SHOVEL,     0,    -7, -3},
    {GadgetType::BUTTER,     500,   5, 10},
    {GadgetType::LADDER,     2000, 20,  4},
    {GadgetType::GLOVE,      1000, -6, -5},
    {GadgetType::BOWLINGNUT, 1500,  9,  8},
    {GadgetType::SPRAY,      1500, 11,  5},
    {GadgetType::CHOCOLATE,  2000,  5,  4},
    {GadgetType::MALLET,     3000, 10,  2},
}};

inline constexpr int32_t kTotalDefinitionCallers = 88;
inline constexpr int32_t kModifierCallers = 9;
inline constexpr int32_t kDeckCallers = 4;
inline constexpr int32_t kGadgetCallers = 10;
inline constexpr int32_t kPerkCallers = 9;
inline constexpr int32_t kPlantCallers = 23;
inline constexpr int32_t kZombieCallers = 33;

} // namespace mixedbag::systems

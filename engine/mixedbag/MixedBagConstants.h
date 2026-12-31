// Auto-generated from PlantsVsZombies(1).exe (Mixed Bag 1.0.4)
// Source SHA-256: 3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9
#pragma once

#include <array>
#include <cstdint>

namespace mixedbag {

struct PlantDefEntry {
    int32_t mSeedType;
    int32_t mReanimationType;
    int32_t mPacketIndex;
    int32_t mSeedCost;
    int32_t mRefreshTime;
    int32_t mSubClass;
    int32_t mLaunchRate;
    const char* mPlantName;
};

struct ZombieDefEntry {
    int32_t mZombieType;
    int32_t mReanimationType;
    int32_t mZombieValue;
    int32_t mStartingLevel;
    int32_t mFirstAllowedWave;
    int32_t mPickWeight;
    int32_t mField0x18;
    const char* mZombieName;
    int32_t mDisplayOrder;
};

struct ModifierDefEntry {
    int32_t mModifierType;
    int32_t mMinLevel;
    int32_t mDifficulty;
    const char* mModifierName;
};

struct DeckDefEntry {
    int32_t mDeckType;
    int32_t mIconOrOrder;
    int32_t mField0x28;
    const char* mDeckName;
};

struct GadgetDefEntry {
    int32_t mGadgetType;
    int32_t mCost;
    const char* mGadgetName;
};

struct PerkDefEntry {
    int32_t mPerkType;
    int32_t mField0x04;
    int32_t mField0x08;
    int32_t mField0x14;
    const char* mPerkName;
};

// Verified armor/shield constants from Zombie::ZombieInitialize
constexpr int32_t kHelmTypeCone = 1;
constexpr int32_t kHelmHealthCone = 370;
constexpr int32_t kHelmTypeBucket = 2;
constexpr int32_t kHelmHealthBucket = 1100;
constexpr int32_t kHelmTypeFootball = 3;
constexpr int32_t kHelmHealthFootball = 1400;
constexpr int32_t kHelmTypeDigger = 4;
constexpr int32_t kHelmHealthDigger = 100;
constexpr int32_t kHelmTypeWallnut = 8;
constexpr int32_t kHelmHealthWallnut = 1100;
constexpr int32_t kHelmTypeTallnut = 9;
constexpr int32_t kHelmHealthTallnut = 2200;
constexpr int32_t kHelmTypeBlackFootball = 10;
constexpr int32_t kHelmHealthBlackFootball = 1200;
constexpr int32_t kHelmTypeBrick = 11;
constexpr int32_t kHelmHealthBrick = 2200;
constexpr int32_t kHelmTypeIceblock = 12;
constexpr int32_t kHelmHealthIceblock = 1100;
constexpr int32_t kShieldTypeScreenDoor = 1;
constexpr int32_t kShieldHealthScreenDoor = 1100;
constexpr int32_t kShieldTypeTrashCan = 2;
constexpr int32_t kShieldHealthTrashCan = 1600;
constexpr int32_t kShieldTypeNewspaper = 3;
constexpr int32_t kShieldHealthNewspaper = 150;
constexpr int32_t kShieldTypeLadder = 4;
constexpr int32_t kShieldHealthLadder = 500;

inline constexpr std::array<PlantDefEntry, 92> kPlantDefs = {{
    {0, 7, 1, 50, 750, 0, 2500, "SUNFLOWER"},
    {1, 15, 7, 25, 750, 0, 2500, "SUN_SHROOM"},
    {2, 90, 1, 125, 750, 0, 2500, "TWIN_SUNFLOWER"},
    {3, 4, 0, 75, 750, 1, 150, "PEASHOOTER"},
    {4, 47, 32, 125, 750, 1, 150, "SPLIT_PEA"},
    {5, 14, 5, 200, 750, 1, 150, "REPEATER"},
    {6, 27, 12, 325, 750, 1, 150, "THREEPEATER"},
    {7, 161, 0, 125, 750, 1, 150, "SWEETPEA"},
    {8, 81, 5, 400, 750, 1, 150, "GATLING_PEA"},
    {9, 43, 33, 25, 750, 1, 150, "SCAREDY_SHROOM"},
    {10, 169, 39, 225, 750, 1, 1800, "BUBBLESHROOM"},
    {11, 76, 13, 100, 750, 1, 300, "CABBAGE_PULT"},
    {12, 164, 13, 225, 750, 1, 300, "TOMATO_PULT"},
    {13, 78, 14, 300, 750, 1, 300, "MELON_PULT"},
    {14, 51, 15, 125, 750, 1, 150, "CACTUS"},
    {15, 54, 30, 150, 750, 1, 150, "STARFRUIT"},
    {16, 182, 30, 75, 750, 1, 600, "MORTARSHROOM"},
    {17, 82, 27, 225, 5000, 1, 150, "CATTAIL"},
    {18, 19, 6, 0, 750, 1, 150, "PUFF_SHROOM"},
    {19, 48, 39, 0, 1500, 1, 150, "SEA_SHROOM"},
    {20, 21, 31, 150, 750, 0, 0, "CHOMPER"},
    {21, 173, 22, 225, 750, 0, 0, "BEET"},
    {22, 25, 22, 100, 750, 0, 0, "SPIKEWEED"},
    {23, 17, 9, 75, 750, 1, 200, "FUME_SHROOM"},
    {24, 26, 27, 175, 3000, 0, 0, "SPIKEROCK"},
    {25, 18, 9, 125, 3000, 1, 150, "MIST_SHROOM"},
    {26, 83, 27, 250, 5000, 1, 200, "GLOOM_SHROOM"},
    {27, 180, 4, 75, 3000, 1, 300, "FANILLA"},
    {28, 13, 4, 175, 750, 1, 150, "SNOW_PEA"},
    {29, 77, 13, 100, 750, 1, 300, "KERNEL_PULT"},
    {30, 186, 4, 100, 750, 1, 300, "SNOWSHROOM"},
    {31, 89, 27, 400, 5000, 1, 300, "WINTER_MELON"},
    {32, 5, 2, 50, 3000, 0, 0, "WALL_NUT"},
    {33, 16, 28, 125, 3000, 0, 0, "TALL_NUT"},
    {34, 44, 25, 125, 3000, 0, 0, "PUMPKIN"},
    {35, 183, 37, 25, 3000, 0, 0, "SPRINGBEAN"},
    {36, 87, 8, 50, 750, 0, 0, "GARLIC"},
    {37, 172, 37, 75, 1500, 0, 0, "BUTTERCUP"},
    {38, 166, 2, 175, 5000, 0, 0, "EXPLODE_O_NUT"},
    {39, 45, 38, 25, 3000, 0, 2100, "PLANTERN"},
    {40, 184, 37, 25, 3000, 1, 600, "VAMPORCINI"},
    {41, 80, 23, 100, 750, 0, 0, "UMBRELLA_LEAF"},
    {42, 46, 29, 175, 750, 0, 0, "TORCHWOOD"},
    {43, 74, 35, 100, 750, 0, 0, "MAGNET_SHROOM"},
    {44, 72, 40, 25, 750, 0, 0, "GRAVE_BUSTER"},
    {45, 79, 33, 75, 750, 0, 0, "COFFEE_BEAN"},
    {46, 163, 3, 100, 5000, 0, 0, "LEMONAID"},
    {47, 49, 18, 100, 750, 0, 0, "BLOVER"},
    {48, 88, 27, 300, 5000, 0, 0, "GOLD_MAGNET"},
    {49, 185, 37, 0, 750, 0, 0, "POPCORN"},
    {50, 168, 37, 0, 3000, 0, 0, "ICEBERG_LETTUCE"},
    {51, 24, 37, 25, 3000, 0, 0, "POTATO_MINE"},
    {52, 11, 21, 50, 3000, 0, 0, "SQUASH"},
    {53, 53, 17, 25, 3000, 0, 0, "TANGLE_KELP"},
    {54, 20, 10, 75, 3000, 0, 0, "HYPNO_SHROOM"},
    {55, 29, 36, 75, 5000, 0, 0, "ICE_SHROOM"},
    {56, 10, 3, 150, 5000, 0, 0, "CHERRY_BOMB"},
    {57, 34, 11, 125, 5000, 0, 0, "JALAPENO"},
    {58, 12, 20, 125, 5000, 0, 0, "DOOM_SHROOM"},
    {59, 167, 11, 100, 3000, 0, 0, "CHILLY_PEPPER"},
    {60, 86, 16, 700, 5000, 0, 600, "COB_CANNON"},
    {61, 6, 19, 25, 750, 0, 0, "LILY_PAD"},
    {62, 50, 33, 25, 750, 0, 0, "FLOWER_POT"},
    {63, 177, 33, 0, 1500, 0, 0, "STOOL_SHROOM"},
    {64, 94, 33, 0, 750, 0, 0, "IMITATER"},
    {65, 153, 1, 50, 3000, 0, 2500, "SUN_GRAVE"},
    {66, 22, 16, 50, 750, 0, 600, "ZOMBIE"},
    {67, 22, 16, 300, 5000, 0, 600, "FLAG_ZOMBIE"},
    {68, 58, 16, 0, 750, 0, 600, "IMP"},
    {69, 22, 16, 75, 750, 0, 600, "CONEHEAD_ZOMBIE"},
    {70, 22, 16, 125, 750, 0, 600, "BUCKETHEAD_ZOMBIE"},
    {71, 22, 16, 225, 750, 0, 600, "BRICKHEAD_ZOMBIE"},
    {72, 151, 16, 100, 750, 0, 600, "ICEBLOCK_ZOMBIE"},
    {73, 30, 16, 175, 750, 0, 600, "FOOTBALL_ZOMBIE"},
    {74, 22, 16, 75, 750, 0, 600, "TRASHCAN_ZOMBIE"},
    {75, 56, 16, 25, 750, 0, 600, "BALLOON_ZOMBIE"},
    {76, 52, 16, 350, 3000, 0, 600, "DANCING_ZOMBIE"},
    {77, 65, 16, 300, 3000, 0, 600, "JACK_IN_THE_BOX_ZOMBIE"},
    {78, 174, 16, 250, 5000, 0, 600, "BARREL_ROLLER_ZOMBIE"},
    {79, 150, 16, 250, 1500, 0, 600, "BLACKFOOTBALL_ZOMBIE"},
    {80, 57, 16, 300, 5000, 0, 600, "GARGANTUAR"},
    {81, 5, 2, 0, 3000, 0, 0, "GIANT_WALLNUT"},
    {82, 107, 33, 0, 3000, 0, 0, "SPROUT"},
    {83, 14, 5, 200, 750, 1, 150, "REPEATER"},
    {84, 5, 2, 0, 3000, 0, 0, "BOWLING_NUT"},
    {85, 178, 2, 0, 3000, 0, 0, "FIREWORKS"},
    {86, 28, 24, 50, 3000, 0, 2500, "MARIGOLD"},
    {87, 67, 16, 125, 0, 0, 600, "BUNGEE_ZOMBIE"},
    {88, 62, 16, 200, 0, 0, 600, "POGO_ZOMBIE"},
    {89, 22, 16, 100, 0, 0, 600, "SCREEN_DOOR_ZOMBIE"},
    {90, 69, 16, 50, 0, 0, 600, "LADDER_ZOMBIE"},
    {91, 58, 16, 50, 750, 0, 600, "SCOUT"},
}};

inline constexpr std::array<ZombieDefEntry, 44> kZombieDefs = {{
    {0, 22, 1, 0, 1, 4000, 0, "ZOMBIE", 0},
    {1, 22, 1, 0, 1, 0, 0, "FLAG_ZOMBIE", 1},
    {2, 22, 2, 0, 1, 4000, 0, "CONEHEAD_ZOMBIE", 2},
    {3, 22, 4, 0, 1, 3000, 0, "BUCKETHEAD_ZOMBIE", 3},
    {4, 22, 7, 6, 10, 1500, 0, "BRICKHEAD_ZOMBIE", 4},
    {5, 22, 4, 12, 1, 3000, 0, "WALLNUT_ZOMBIE", 5},
    {6, 22, 4, 18, 10, 2000, 0, "TALLNUT_ZOMBIE", 6},
    {7, 58, 1, 0, 4, 4000, 0, "IMP", 7},
    {8, 30, 6, 4, 5, 1500, 2, "FOOTBALL_ZOMBIE", 9},
    {9, 176, 4, 6, 7, 4000, 2, "VIMPIRE", 10},
    {10, 151, 4, 3, 1, 2500, 3, "ICEBLOCK_ZOMBIE", 11},
    {11, 22, 4, 0, 5, 2500, 0, "SCREEN_DOOR_ZOMBIE", 12},
    {12, 22, 6, 3, 5, 1500, 0, "TRASHCAN_ZOMBIE", 13},
    {13, 31, 3, 0, 1, 2500, 0, "NEWSPAPER_ZOMBIE", 14},
    {14, 69, 5, 6, 10, 1000, 0, "LADDER_ZOMBIE", 15},
    {15, 55, 2, 0, 5, 2000, 1, "POLE_VAULTING_ZOMBIE", 16},
    {16, 61, 3, 3, 10, 2000, 0, "DOLPHIN_RIDER_ZOMBIE", 17},
    {17, 62, 4, 6, 10, 1000, 0, "POGO_ZOMBIE", 18},
    {18, 66, 3, 4, 10, 2000, 0, "SNORKEL_ZOMBIE", 19},
    {19, 59, 4, 0, 10, 1000, 0, "DIGGER_ZOMBIE", 20},
    {20, 56, 2, 0, 10, 2500, 0, "BALLOON_ZOMBIE", 21},
    {21, 52, 5, 4, 5, 1500, 0, "DANCING_ZOMBIE", 22},
    {22, 63, 1, 0, 1, 0, 0, "BACKUP_DANCER", 23},
    {23, 32, 7, 6, 10, 1500, 3, "ZOMBONI", 24},
    {24, 64, 2, 0, 10, 3000, 3, "ZOMBIE_BOBSLED_TEAM", 25},
    {25, 174, 6, 12, 10, 1500, 1, "BARREL_ROLLER_ZOMBIE", 26},
    {26, 65, 3, 3, 10, 1500, 0, "JACK_IN_THE_BOX_ZOMBIE", 27},
    {27, 67, 3, 0, 10, 1000, 0, "BUNGEE_ZOMBIE", 28},
    {28, 68, 5, 0, 10, 2000, 0, "CATAPULT_ZOMBIE", 29},
    {29, 22, 1, 12, 5, 2500, 0, "PEASHOOTER_ZOMBIE", 30},
    {30, 22, 3, 18, 10, 1000, 0, "GATLING_ZOMBIE", 31},
    {31, 150, 10, 6, 15, 3000, 2, "BLACKFOOTBALL_ZOMBIE", 32},
    {32, 57, 8, 12, 15, 2000, 0, "GARGANTUAR", 33},
    {33, 22, 3, 12, 10, 2000, 0, "SQUASH_ZOMBIE", 35},
    {34, 22, 3, 18, 10, 1000, 0, "JALAPENO_ZOMBIE", 36},
    {35, 95, 4, 0, 1, 1, 3, "ZOMBIE_YETI", 37},
    {36, 75, 10, 0, 1, 0, 0, "BOSS", 38},
    {37, 84, 99, 99, 99, 99, 0, "ICEBALL", 39},
    {38, 85, 99, 99, 99, 99, 0, "FIREBALL", 40},
    {39, 22, 1, 0, 5, 0, 0, "DUCKY_TUBE_ZOMBIE", 41},
    {40, 22, 1, 0, 5, 0, 0, "GRIDITEM", 42},
    {41, 175, 7, 0, 10, 1500, 0, "BARREL", 43},
    {42, 170, 3, 0, 8, 2000, 1, "SCOUT", 44},
    {43, 57, 99, 99, 99, 1500, 0, "REDEYED_GARGANTUAR", 34},
}};

inline constexpr std::array<ModifierDefEntry, 18> kModifierDefs = {{
    {0, 2, 4, "MODIFIER_PORTALS"},
    {1, 0, 2, "MODIFIER_LITTLE_ZOMBIES"},
    {2, 3, 3, "MODIFIER_CONVEYOR"},
    {3, 2, 3, "MODIFIER_ADVENTURE_PLUS"},
    {4, 4, 5, "MODIFIER_GRAVE_DANGER"},
    {5, 1, 2, "MODIFIER_FOGGY"},
    {6, 2, 3, "MODIFIER_AMBUSH"},
    {7, 2, 1, "MODIFIER_RAINING_SEEDS"},
    {8, 2, 4, "MODIFIER_CLOUDY_DAY"},
    {9, 2, 4, "MODIFIER_INVISIGHOUL"},
    {10, 1, 3, "MODIFIER_BLOOD_MOON"},
    {11, 10, 5, "MODIFIER_HORDE"},
    {12, 2, 2, "MODIFIER_QUICK"},
    {13, 2, 3, "MODIFIER_SCARY_POTTER"},
    {14, 12, 7, "MODIFIER_GIGA_ZOMBIES"},
    {15, 1, 3, "MODIFIER_HEAL_MOON"},
    {16, 1, 3, "MODIFIER_BOOGIE_MOON"},
    {17, 1, 3, "MODIFIER_GIGA_MOON"},
}};

inline constexpr std::array<DeckDefEntry, 5> kDeckDefs = {{
    {0, 0, 0, "DEFAULT_DECK"},
    {1, 1, 6, "MUSHROOM_DECK"},
    {2, 2, 1, "STALLER_DECK"},
    {3, 3, 4, "ZOMBIE_DECK"},
    {4, 4, 0, "DEBUG_DECK"},
}};

inline constexpr std::array<GadgetDefEntry, 8> kGadgetDefs = {{
    {0, 0, "SHOVEL"},
    {1, 500, "BUTTER"},
    {2, 2000, "LADDER"},
    {3, 1000, "GLOVE"},
    {4, 1500, "BOWLINGNUT"},
    {5, 1500, "SPRAY"},
    {6, 2000, "CHOCOLATE"},
    {7, 3000, "MALLET"},
}};

inline constexpr std::array<PerkDefEntry, 14> kPerkDefs = {{
    {0, 4, 0, 0, "MORE_STARTING_SUN"},
    {1, 1, 0, 1, "RAKE"},
    {2, 1, 0, 2, "MOWERPAK"},
    {3, 4, 0, 3, "MORE_SEED_SLOTS"},
    {4, 2, 0, 4, "MORE_REWARDS"},
    {5, 1, 1, 5, "SMALL_NIGHT_SUNS"},
    {6, 3, 0, 7, "DOUBLE_SKY_SUN"},
    {7, 3, 0, 8, "SLOW_START"},
    {8, 2, 0, 9, "LONGER_EFFECT"},
    {9, 1, 0, 10, "TRIAL_SEED"},
    {10, 2, 0, 11, "STARTING_SEED"},
    {11, 2, 0, 12, "EXTRA_SPACE"},
    {12, 3, 0, 13, "HYPNO_ZOMBIES"},
    {13, 1, 1, 16, "SWEET_TOOTH"},
}};

} // namespace mixedbag

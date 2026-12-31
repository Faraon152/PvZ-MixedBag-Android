#pragma once

// Verified from PlantsVsZombies(1).exe (Mixed Bag 1.0.4)
// Source SHA-256: 3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9
// Jump table: Zombie::ZombieInitialize @ 0x0056B6F0 (44/44 entries)

#include <cstdint>

namespace mixedbag::zombie_specs {

struct RectI {
    int32_t x;
    int32_t y;
    int32_t w;
    int32_t h;
};

// [4] BRICKHEAD_ZOMBIE (case 0x00568C96, helm @ 0x00568CC2 / 0x00568CCF)
inline constexpr int32_t BRICKHEAD_TYPE = 4;
inline constexpr int32_t BRICKHEAD_HELM_TYPE = 11;
inline constexpr int32_t BRICKHEAD_HELM_HEALTH = 2200; // 0x898
inline constexpr int32_t BRICKHEAD_REANIM_ID = 22;
inline constexpr int32_t BRICKHEAD_VALUE = 7;
inline constexpr int32_t BRICKHEAD_STARTING_LEVEL = 6;
inline constexpr int32_t BRICKHEAD_FIRST_ALLOWED_WAVE = 10;
inline constexpr int32_t BRICKHEAD_PICK_WEIGHT = 1500;

// [10] ICEBLOCK_ZOMBIE (case 0x00568CDE..0x00568D60)
inline constexpr int32_t ICEBLOCK_TYPE = 10;
inline constexpr int32_t ICEBLOCK_HELM_TYPE = 12;
inline constexpr int32_t ICEBLOCK_HELM_HEALTH = 1100; // 0x44C
inline constexpr int32_t ICEBLOCK_REANIM_ID = 151;
inline constexpr int32_t ICEBLOCK_VALUE = 4;
inline constexpr int32_t ICEBLOCK_STARTING_LEVEL = 3;
inline constexpr int32_t ICEBLOCK_FIRST_ALLOWED_WAVE = 1;
inline constexpr int32_t ICEBLOCK_PICK_WEIGHT = 2500;
inline constexpr int32_t ICEBLOCK_SPAWN_PHASE = 100; // 0x64
inline constexpr RectI ICEBLOCK_ATTACK_RECT = {10, 0, 50, 115}; // +0xA0

// [12] TRASHCAN_ZOMBIE (case 0x00568DB4, block 0x00568DA0..0x00568DF8)
inline constexpr int32_t TRASHCAN_TYPE = 12;
inline constexpr int32_t TRASHCAN_SHIELD_TYPE = 2;
inline constexpr int32_t TRASHCAN_SHIELD_HEALTH = 1600; // 0x640
inline constexpr int32_t TRASHCAN_REANIM_ID = 22;
inline constexpr int32_t TRASHCAN_VALUE = 6;
inline constexpr int32_t TRASHCAN_STARTING_LEVEL = 3;
inline constexpr int32_t TRASHCAN_FIRST_ALLOWED_WAVE = 5;
inline constexpr int32_t TRASHCAN_PICK_WEIGHT = 1500;
inline constexpr int32_t TRASHCAN_SPAWN_PHASE = 102; // 0x66

// [31] BLACKFOOTBALL_ZOMBIE (case 0x005696F8..0x005697C1)
inline constexpr int32_t BLACKFOOTBALL_TYPE = 31;
inline constexpr int32_t BLACKFOOTBALL_HELM_TYPE = 10;
inline constexpr int32_t BLACKFOOTBALL_HELM_HEALTH = 1200; // 0x4B0
inline constexpr int32_t BLACKFOOTBALL_REANIM_ID = 150;
inline constexpr int32_t BLACKFOOTBALL_VALUE = 10;
inline constexpr int32_t BLACKFOOTBALL_STARTING_LEVEL = 6;
inline constexpr int32_t BLACKFOOTBALL_FIRST_ALLOWED_WAVE = 15;
inline constexpr int32_t BLACKFOOTBALL_PICK_WEIGHT = 3000;
inline constexpr int32_t BLACKFOOTBALL_SPAWN_PHASE = 96; // 0x60
inline constexpr int32_t BLACKFOOTBALL_FIELD_0X44 = 6;
inline constexpr RectI BLACKFOOTBALL_BODY_RECT = {50, 0, 57, 115}; // +0x90

// [9] VIMPIRE (case 0x0056A63F..0x0056A66E)
inline constexpr int32_t VIMPIRE_TYPE = 9;
inline constexpr int32_t VIMPIRE_BODY_HEALTH = 620; // 0x26C
inline constexpr int32_t VIMPIRE_REANIM_ID = 176;
inline constexpr int32_t VIMPIRE_VALUE = 4;
inline constexpr int32_t VIMPIRE_STARTING_LEVEL = 6;
inline constexpr int32_t VIMPIRE_FIRST_ALLOWED_WAVE = 7;
inline constexpr int32_t VIMPIRE_PICK_WEIGHT = 4000;

// [42] SCOUT (case 0x0056A558..0x0056A63A)
inline constexpr int32_t SCOUT_TYPE = 42;
inline constexpr int32_t SCOUT_BODY_HEALTH_DEFAULT = 230; // 0xE6
inline constexpr int32_t SCOUT_BODY_HEALTH_ALT = 70; // 0x46 when call 0x40D521() is true
inline constexpr int32_t SCOUT_REANIM_ID = 170;
inline constexpr int32_t SCOUT_FIRE_REANIM_ID = 171; // 0xAB attached to FIRE_ATTACH
inline constexpr float SCOUT_FIRE_FPS = 15.0f;
inline constexpr float SCOUT_FIRE_OFFSET_X = 5.0f;
inline constexpr float SCOUT_FIRE_OFFSET_Y = 65.0f;
inline constexpr int32_t SCOUT_VALUE = 3;
inline constexpr int32_t SCOUT_STARTING_LEVEL = 0;
inline constexpr int32_t SCOUT_FIRST_ALLOWED_WAVE = 8;
inline constexpr int32_t SCOUT_PICK_WEIGHT = 2000;

// [25] BARREL_ROLLER_ZOMBIE (case 0x0056B143..0x0056B1EF)
inline constexpr int32_t BARREL_ROLLER_TYPE = 25;
inline constexpr int32_t BARREL_ROLLER_REANIM_ID = 174;
inline constexpr int32_t BARREL_ROLLER_VALUE = 6;
inline constexpr int32_t BARREL_ROLLER_STARTING_LEVEL = 12;
inline constexpr int32_t BARREL_ROLLER_FIRST_ALLOWED_WAVE = 10;
inline constexpr int32_t BARREL_ROLLER_PICK_WEIGHT = 1500;

// [41] BARREL (case 0x0056B1F4..0x0056B2D8)
inline constexpr int32_t BARREL_TYPE = 41;
inline constexpr int32_t BARREL_BODY_HEALTH = 1300; // 0x514
inline constexpr int32_t BARREL_REANIM_ID = 175;
inline constexpr float BARREL_ROLL_FPS = 10.0f;
inline constexpr int32_t BARREL_VALUE = 7;
inline constexpr int32_t BARREL_STARTING_LEVEL = 0;
inline constexpr int32_t BARREL_FIRST_ALLOWED_WAVE = 10;
inline constexpr int32_t BARREL_PICK_WEIGHT = 1500;
inline constexpr RectI BARREL_BODY_RECT = {-20, 60, 50, 50};   // +0x90
inline constexpr RectI BARREL_ATTACK_RECT = {-20, 60, 50, 50}; // +0xA0
inline constexpr RectI BARREL_ALT_RECT = {50, 50, 10, 60};     // +0xB0

} // namespace mixedbag::zombie_specs

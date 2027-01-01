#pragma once

#include <cstdint>

namespace mixedbag::assets {

struct ParticleEntry {
    int32_t id;
    const char* path;
};

struct ReanimEntry {
    int32_t id;
    const char* path;
    uint32_t flags;
};

constexpr uintptr_t kParticleParamArrayVA = 0x00BF4E00;
constexpr int32_t kParticleParamCount = 121;

constexpr uintptr_t kReanimationParamArrayVA = 0x00BF27B8;
constexpr int32_t kReanimationParamCount = 189;

constexpr ParticleEntry kCustomParticles[] = {
    { 11, "particles\\ZombieBrick.xml"},
    {109, "particles\\ZombieBlackHelmet.xml"},
    {110, "particles\\ZombieTrashcan.xml"},
    {111, "particles\\ZombieWinterHat.xml"},
    {112, "particles\\ZombieIceHat.xml"},
    {113, "particles\\ScoutHat.xml"},
    {114, "particles\\ZombieHeal.xml"},
    {115, "particles\\BarrelExplode.xml"},
    {116, "particles\\PopcornPop.xml"},
    {117, "particles\\TomatoSplat.xml"},
    {118, "particles\\LemonSplat.xml"},
    {119, "particles\\BludSplat.xml"},
    {120, "particles\\BludTrail.xml"},
};

constexpr ReanimEntry kCustomReanims[] = {
    {150, "reanim\\Zombie_blackfootball.reanim", 0},
    {151, "reanim\\Zombie_ice.reanim", 0},
    {152, "reanim\\Zombie_tombstone.reanim", 0},
    {153, "reanim\\Sunflower_tombstone.reanim", 0},
    {154, "reanim\\Zombie_winter.reanim", 0},
    {158, "reanim\\SunFlower_DS.reanim", 0},
    {159, "reanim\\BunnyChillyPepper.reanim", 0},
    {160, "reanim\\Zombie_Jackson.reanim", 0},
    {161, "reanim\\SweetPea.reanim", 0},
    {162, "reanim\\PlaceholderReanim.reanim", 0},
    {163, "reanim\\Lemonaid.reanim", 0},
    {164, "reanim\\TomatoPult.reanim", 0},
    {165, "reanim\\Dizzy.reanim", 0},
    {166, "reanim\\Explode_o_nut.reanim", 0},
    {167, "reanim\\Chilly_Pepper.reanim", 0},
    {168, "reanim\\Iceburg.reanim", 0},
    {169, "reanim\\BubbleShroom.reanim", 0},
    {170, "reanim\\Zombie_scout.reanim", 0},
    {171, "reanim\\Zombie_scout_fire.reanim", 0},
    {172, "reanim\\Buttercup.reanim", 0},
    {173, "reanim\\Beet.reanim", 0},
    {174, "reanim\\Zombie_trucker.reanim", 0},
    {175, "reanim\\Zombie_trucker_barrel.reanim", 0},
    {176, "reanim\\Zombie_vimpire.reanim", 0},
    {177, "reanim\\StoolShroom.reanim", 0},
    {178, "reanim\\Fireworks.reanim", 0},
    {179, "reanim\\CandyPea.reanim", 0},
    {180, "reanim\\Fanilla.reanim", 0},
    {181, "reanim\\icespikes.reanim", 0},
    {182, "reanim\\Mortarshroom.reanim", 0},
    {183, "reanim\\Springbean.reanim", 0},
    {184, "reanim\\VampShroom.reanim", 0},
    {185, "reanim\\Popcorn.reanim", 0},
    {186, "reanim\\Snowshroom.reanim", 0},
    {187, "reanim\\HealParticles.reanim", 0},
    {188, "reanim\\CandyPea.reanim", 0},
};

constexpr const char* kCustomSoundSymbols[] = {
    "SOUND_BRICKHIT",
    "SOUND_BRICKHIT2",
    "SOUND_ICEHIT",
    "SOUND_ICEHIT2",
};

}  // namespace mixedbag::assets

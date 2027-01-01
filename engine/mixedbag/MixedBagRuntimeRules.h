#pragma once

#include <cstdint>

#include "MixedBagProjectileDefs.h"
#include "MixedBagSystemsSpecs.h"

namespace mixedbag::runtime {

// Verified from PlantsVsZombies_patched.exe (Mixed Bag 1.0.4)
// Source SHA-256: 3f0f6f3d9989ca3a8b4645ab8b4107ab350f1ea1eccd49aa0a5e7db3af9267d9

enum class HelmDamageStage : int32_t {
    Intact = 0,
    Damaged = 1,
    Broken = 2,
};

constexpr HelmDamageStage ComputeHelmDamageStage(int32_t helm_health, int32_t helm_max_health) {
    if (helm_max_health <= 0) {
        return HelmDamageStage::Intact;
    }
    if (helm_health * 3 <= helm_max_health) {
        return HelmDamageStage::Broken;
    }
    if (helm_health * 3 <= helm_max_health * 2) {
        return HelmDamageStage::Damaged;
    }
    return HelmDamageStage::Intact;
}

// Zombie::ZombieInitialize @ 0x0056B6F0 verified spawn phases & links
struct BarrelLinkSpec {
    static constexpr int32_t kRollerPhase = 103;
    static constexpr int32_t kBarrelPhase = 104;
    static constexpr int32_t kBarrelRenderOrder = 400000;
    static constexpr int32_t kBarrelFoleyExplode = 23;
    static constexpr int32_t kBarrelExplodeParticleId = 115;
    static constexpr float kBarrelRollFps = 10.0f;
};

struct ScoutFireSpec {
    static constexpr int32_t kFireReanimId = 171;
    static constexpr float kAttachOffsetX = 5.0f;
    static constexpr float kAttachOffsetY = 65.0f;
    static constexpr float kFireIdleFps = 15.0f;
    static constexpr int32_t kDefaultBodyHealth = 230;
    static constexpr int32_t kAltBodyHealth = 70;
};

struct IceblockSpawnSpec {
    static constexpr int32_t kSpawnPhase = 100;
    static constexpr int32_t kHelmType = 12;
    static constexpr int32_t kHelmHealth = 1100;
};

struct TrashcanSpawnSpec {
    static constexpr int32_t kSpawnPhase = 102;
    static constexpr int32_t kShieldType = 2;
    static constexpr int32_t kShieldHealth = 1600;
};

struct BlackfootballSpawnSpec {
    static constexpr int32_t kSpawnPhase = 96;
    static constexpr int32_t kHelmType = 10;
    static constexpr int32_t kHelmHealth = 1200;
    static constexpr int32_t kField0x44 = 6;
};

constexpr int32_t GetProjectileDamage(int32_t projectile_type) {
    if (projectile_type < 0 || projectile_type >= projectiles::kProjectileDefsCount) {
        return 0;
    }
    return projectiles::kProjectileDefs[projectile_type].damage;
}

constexpr int32_t GetGadgetCost(systems::GadgetType gadget_type) {
    const int32_t idx = static_cast<int32_t>(gadget_type);
    if (idx < 0 || idx >= static_cast<int32_t>(systems::GadgetType::NUM_ACTIVE_GADGETS)) {
        return -1;
    }
    return systems::kActiveGadgets[static_cast<std::size_t>(idx)].cost;
}

}  // namespace mixedbag::runtime

#include <cassert>
#include <iostream>

#include "MixedBagProjectileDefs.h"
#include "MixedBagRuntimeRules.h"
#include "MixedBagCombatLogic.h"
#include "MixedBagStage5Assets.h"
#include "MixedBagSystemsSpecs.h"
#include "MixedBagZombieSpecs.h"

int main() {
    using namespace mixedbag;

    // 1. Helm damage stage thresholds
    static_assert(runtime::ComputeHelmDamageStage(2200, 2200) == runtime::HelmDamageStage::Intact);
    static_assert(runtime::ComputeHelmDamageStage(1466, 2200) == runtime::HelmDamageStage::Damaged);
    static_assert(runtime::ComputeHelmDamageStage(733, 2200) == runtime::HelmDamageStage::Broken);
    static_assert(runtime::ComputeHelmDamageStage(0, 0) == runtime::HelmDamageStage::Intact);

    // 2. Spawn specs match EXE constants
    assert(runtime::IceblockSpawnSpec::kHelmHealth == zombie_specs::ICEBLOCK_HELM_HEALTH);
    assert(runtime::TrashcanSpawnSpec::kShieldHealth == zombie_specs::TRASHCAN_SHIELD_HEALTH);
    assert(runtime::BlackfootballSpawnSpec::kHelmHealth == zombie_specs::BLACKFOOTBALL_HELM_HEALTH);
    assert(runtime::ScoutFireSpec::kDefaultBodyHealth == zombie_specs::SCOUT_BODY_HEALTH_DEFAULT);

    // 3. Projectile & gadget lookups
    assert(runtime::GetProjectileDamage(0) == 20);
    assert(runtime::GetProjectileDamage(5) == 80);
    assert(runtime::GetProjectileDamage(11) == 300);
    assert(runtime::GetProjectileDamage(18) == 120);
    assert(runtime::GetProjectileDamage(20) == 5);
    assert(runtime::GetProjectileDamage(-1) == 0);
    assert(runtime::GetProjectileDamage(99) == 0);

    assert(runtime::GetGadgetCost(systems::GadgetType::SHOVEL) == 0);
    assert(runtime::GetGadgetCost(systems::GadgetType::BUTTER) == 500);
    assert(runtime::GetGadgetCost(systems::GadgetType::MALLET) == 3000);
    assert(runtime::GetGadgetCost(systems::GadgetType::NUM_ACTIVE_GADGETS) == -1);

    // 4. Stage 5 asset tables
    static_assert(assets::kParticleParamCount == 121);
    static_assert(assets::kReanimationParamCount == 189);
    assert(assets::kCustomParticles[0].id == 11);
    assert(assets::kCustomReanims[0].id == 150);
    // 5. Combat state helpers
    constexpr auto h1 = combat::ApplyHelmDamage(1100, 1100, 400);
    static_assert(h1.remaining_helm == 700 && h1.overflow_damage == 0 && !h1.dropped && h1.stage_after == runtime::HelmDamageStage::Damaged);
    constexpr auto h2 = combat::ApplyHelmDamage(100, 1100, 250);
    static_assert(h2.remaining_helm == 0 && h2.overflow_damage == 150 && h2.dropped);
    constexpr auto s1 = combat::ApplyShieldDamage(1600, 1700);
    static_assert(s1.remaining_shield == 0 && s1.overflow_damage == 100 && s1.broken);
    constexpr auto b0 = combat::CreateLinkedBarrel(10, 11, 1300);
    constexpr auto b1 = combat::ApplyBarrelDamage(b0, 1300);
    static_assert(b1.exploding && b1.explode_foley == 23 && b1.explode_particle == 115);
    static_assert(combat::CanAffordGadget(500, systems::GadgetType::BUTTER));
    static_assert(!combat::CanAffordGadget(499, systems::GadgetType::BUTTER));

    std::cout << "PASS: MixedBag C++17 contract tests (specs, rules, stage5, projectiles, gadgets)\n";
    return 0;
}

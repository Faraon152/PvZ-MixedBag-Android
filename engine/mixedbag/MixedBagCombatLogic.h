#pragma once

#include <cstdint>

#include "MixedBagRuntimeRules.h"
#include "MixedBagSystemsSpecs.h"

namespace mixedbag::combat {

struct ShieldHitResult {
    int32_t remaining_shield;
    int32_t overflow_damage;
    bool broken;
};

struct HelmHitResult {
    int32_t remaining_helm;
    int32_t overflow_damage;
    runtime::HelmDamageStage stage_after;
    bool dropped;
};

struct BarrelState {
    int32_t roller_id;
    int32_t barrel_id;
    int32_t barrel_health;
    bool exploding;
    int32_t explode_foley;
    int32_t explode_particle;
};

// Pure state-transition helpers verified against Mixed Bag 1.0.4 EXE constants.
constexpr HelmHitResult ApplyHelmDamage(int32_t helm_health, int32_t helm_max_health, int32_t damage) {
    if (damage <= 0 || helm_health <= 0) {
        return {helm_health, 0, runtime::ComputeHelmDamageStage(helm_health, helm_max_health), false};
    }
    const int32_t after = helm_health - damage;
    if (after <= 0) {
        return {0, -after, runtime::HelmDamageStage::Broken, true};
    }
    return {after, 0, runtime::ComputeHelmDamageStage(after, helm_max_health), false};
}

constexpr ShieldHitResult ApplyShieldDamage(int32_t shield_health, int32_t damage) {
    if (damage <= 0 || shield_health <= 0) {
        return {shield_health, 0, false};
    }
    const int32_t after = shield_health - damage;
    if (after <= 0) {
        return {0, -after, true};
    }
    return {after, 0, false};
}

constexpr BarrelState CreateLinkedBarrel(int32_t roller_id, int32_t barrel_id, int32_t barrel_health) {
    return {
        roller_id,
        barrel_id,
        barrel_health,
        false,
        runtime::BarrelLinkSpec::kBarrelFoleyExplode,
        runtime::BarrelLinkSpec::kBarrelExplodeParticleId,
    };
}

constexpr BarrelState ApplyBarrelDamage(BarrelState state, int32_t damage) {
    if (damage <= 0 || state.exploding) {
        return state;
    }
    state.barrel_health -= damage;
    if (state.barrel_health <= 0) {
        state.barrel_health = 0;
        state.exploding = true;
    }
    return state;
}

constexpr bool CanAffordGadget(int32_t coins, systems::GadgetType gadget_type) {
    const int32_t cost = runtime::GetGadgetCost(gadget_type);
    return cost >= 0 && coins >= cost;
}

}  // namespace mixedbag::combat

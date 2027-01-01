#pragma once

#include <cstdint>

namespace mixedbag::projectiles {

struct ProjectileDefSpec {
    int32_t type;
    int32_t image_row;
    int32_t damage;
};

constexpr uintptr_t kProjectileDefsVA = 0x00BEB440;
constexpr uintptr_t kGetProjectileDefXrefVA = 0x004B8BF5;
constexpr int32_t kProjectileDefsCount = 25;

constexpr ProjectileDefSpec kProjectileDefs[kProjectileDefsCount] = {
    { 0, 0,  20},
    { 1, 0,  20},
    { 2, 0,  40},
    { 3, 0,  80},
    { 4, 0,  20},
    { 5, 0,  80},
    { 6, 0,  40},
    { 7, 0,  20},
    { 8, 0,  30},
    { 9, 0,  75},
    {10, 0,  20},
    {11, 0, 300},
    {12, 0,  40},
    {13, 0,  20},
    {14, 0,  30},
    {15, 0,  15},
    {16, 0,  20},
    {17, 0,  40},
    {18, 0, 120},
    {19, 0,  10},
    {20, 0,   5},
    {21, 0,  30},
    {22, 0,  60},
    {23, 0,  30},
    {24, 0,  15},
};

}  // namespace mixedbag::projectiles

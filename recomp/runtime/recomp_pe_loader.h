#pragma once
/* Portable PE32 loader and bootstrap API for PvZ: Mixed Bag 1.0.4 (x86->C AOT).
 * Shared between Linux host harness and Android JNI/SDL2 entry point.
 */

#include "recomp_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct RecompPeInfo {
    uint32_t image_base;
    uint32_t entry_va;
    uint32_t size_of_image;
    uint16_t num_sections;
} RecompPeInfo;

int recomp_load_pe32_memory(RecompCtx* ctx, const uint8_t* data, size_t size, RecompPeInfo* out_info);
int recomp_load_pe32_file(RecompCtx* ctx, const char* path, RecompPeInfo* out_info);

#ifdef __cplusplus
}
#endif

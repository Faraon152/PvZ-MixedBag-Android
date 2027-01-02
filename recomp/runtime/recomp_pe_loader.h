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
    uint32_t reloc_rva;
    uint32_t reloc_size;
    uint32_t reloc_count;
} RecompPeInfo;

int recomp_load_pe32_memory(RecompCtx* ctx, const uint8_t* data, size_t size, RecompPeInfo* out_info);
int recomp_load_pe32_file(RecompCtx* ctx, const char* path, RecompPeInfo* out_info);

/* Count IMAGE_REL_BASED_HIGHLOW entries inside the mapped .reloc directory. */
uint32_t recomp_count_relocs(const RecompCtx* ctx, uint32_t reloc_rva, uint32_t reloc_size);

/* Apply IMAGE_REL_BASED_HIGHLOW delta to mapped image if relocating away from ImageBase. */
int recomp_apply_relocs(RecompCtx* ctx, uint32_t reloc_rva, uint32_t reloc_size, int32_t delta);

#ifdef __cplusplus
}
#endif

#pragma once
/* Portable C11 runtime for static x86->C AOT recompilation of PvZ: Mixed Bag 1.0.4.
 * Guest address space maps PlantsVsZombies_patched.exe at ImageBase 0x00400000.
 */

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define RECOMP_IMAGE_BASE   0x00400000u
#define RECOMP_ENTRY_VA     0x00401389u
#define RECOMP_DEFAULT_MEM  (64u * 1024u * 1024u) /* 64 MiB flat guest arena */

typedef struct RecompCtx {
    uint32_t eax, ecx, edx, ebx;
    uint32_t esp, ebp, esi, edi;
    uint32_t eip;
    uint8_t  cf, zf, sf, of;
    uint8_t* mem;
    uint32_t mem_base;
    uint32_t mem_size;
} RecompCtx;

typedef void (*RecompFn)(RecompCtx* ctx);
typedef uint32_t (*RecompImportFn)(RecompCtx* ctx);

int  recomp_ctx_init(RecompCtx* ctx, uint32_t mem_size);
void recomp_ctx_free(RecompCtx* ctx);

uint8_t  recomp_r8(const RecompCtx* ctx, uint32_t va);
uint16_t recomp_r16(const RecompCtx* ctx, uint32_t va);
uint32_t recomp_r32(const RecompCtx* ctx, uint32_t va);
void     recomp_w8(RecompCtx* ctx, uint32_t va, uint8_t v);
void     recomp_w16(RecompCtx* ctx, uint32_t va, uint16_t v);
void     recomp_w32(RecompCtx* ctx, uint32_t va, uint32_t v);

void     recomp_push32(RecompCtx* ctx, uint32_t v);
uint32_t recomp_pop32(RecompCtx* ctx);

int      recomp_register_import(uint32_t iat_va, const char* dll, const char* sym, RecompImportFn fn);
uint32_t recomp_call_import(RecompCtx* ctx, uint32_t iat_va);

int recomp_map_buffer(RecompCtx* ctx, uint32_t va, const void* src, size_t len);

#ifdef __cplusplus
}
#endif

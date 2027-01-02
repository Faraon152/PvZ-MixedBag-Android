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
    uint8_t  cf, zf, sf, of, df;
    /* Software x87 FPU stack (st[0]..st[7]) */
    double   fpu_st[8];
    int      fpu_top;
    uint16_t fpu_sw;
    /* Flat guest address space */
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
uint64_t recomp_r64(const RecompCtx* ctx, uint32_t va);
float    recomp_r32_f32(const RecompCtx* ctx, uint32_t va);
double   recomp_r64_f64(const RecompCtx* ctx, uint32_t va);

void recomp_w8(RecompCtx* ctx, uint32_t va, uint8_t v);
void recomp_w16(RecompCtx* ctx, uint32_t va, uint16_t v);
void recomp_w32(RecompCtx* ctx, uint32_t va, uint32_t v);
void recomp_w64(RecompCtx* ctx, uint32_t va, uint64_t v);
void recomp_w32_f32(RecompCtx* ctx, uint32_t va, float v);
void recomp_w64_f64(RecompCtx* ctx, uint32_t va, double v);

void     recomp_push32(RecompCtx* ctx, uint32_t v);
uint32_t recomp_pop32(RecompCtx* ctx);

/* x87 FPU stack helpers */
void   recomp_fpu_push(RecompCtx* ctx, double v);
double recomp_fpu_pop(RecompCtx* ctx);
double recomp_fpu_get(const RecompCtx* ctx, int idx);
void   recomp_fpu_set(RecompCtx* ctx, int idx, double v);
void   recomp_fpu_cmp(RecompCtx* ctx, double a, double b);

/* Static IAT import dispatch */
int      recomp_register_import(uint32_t iat_va, const char* dll, const char* sym, RecompImportFn fn);
uint32_t recomp_call_import(RecompCtx* ctx, uint32_t iat_va);

/* Indirect function / vtable dispatch */
int  recomp_register_fn(uint32_t va, RecompFn fn);
void recomp_call_indirect(RecompCtx* ctx, uint32_t target_va);
void recomp_clear_fns(void);

int recomp_map_buffer(RecompCtx* ctx, uint32_t va, const void* src, size_t len);

#ifdef __cplusplus
}
#endif

#include "recomp_runtime.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RECOMP_MAX_IMPORTS 512
#define RECOMP_FN_BUCKETS  65536u /* power of two for fast O(1) hash lookup */

typedef struct ImportSlot {
    uint32_t       iat_va;
    const char*    dll;
    const char*    sym;
    RecompImportFn fn;
} ImportSlot;

typedef struct FnSlot {
    uint32_t va;
    RecompFn fn;
    uint8_t  used;
} FnSlot;

static ImportSlot g_imports[RECOMP_MAX_IMPORTS];
static size_t     g_import_count = 0;

static FnSlot     g_fn_table[RECOMP_FN_BUCKETS];

static uint32_t hash_va(uint32_t va) {
    va ^= va >> 16;
    va *= 0x7feb352du;
    va ^= va >> 15;
    va *= 0x846ca68bu;
    va ^= va >> 16;
    return va;
}

static uint32_t guest_offset(const RecompCtx* ctx, uint32_t va, size_t width) {
    if (va < ctx->mem_base) {
        fprintf(stderr, "[recomp] OOB low guest access va=0x%08x\n", va);
        abort();
    }
    uint32_t off = va - ctx->mem_base;
    if ((size_t)off + width > (size_t)ctx->mem_size) {
        fprintf(stderr, "[recomp] OOB high guest access va=0x%08x (off=0x%x, size=0x%x)\n",
                va, off, ctx->mem_size);
        abort();
    }
    return off;
}

int recomp_ctx_init(RecompCtx* ctx, uint32_t mem_size) {
    memset(ctx, 0, sizeof(*ctx));
    if (mem_size == 0) mem_size = RECOMP_DEFAULT_MEM;
    ctx->mem = (uint8_t*)calloc(1, mem_size);
    if (!ctx->mem) return -1;
    ctx->mem_base = RECOMP_IMAGE_BASE;
    ctx->mem_size = mem_size;
    ctx->esp = RECOMP_IMAGE_BASE + mem_size - 0x1000u;
    ctx->ebp = ctx->esp;
    ctx->eip = RECOMP_ENTRY_VA;
    return 0;
}

void recomp_ctx_free(RecompCtx* ctx) {
    free(ctx->mem);
    memset(ctx, 0, sizeof(*ctx));
}

uint8_t recomp_r8(const RecompCtx* ctx, uint32_t va) {
    return ctx->mem[guest_offset(ctx, va, 1)];
}

uint16_t recomp_r16(const RecompCtx* ctx, uint32_t va) {
    uint16_t v;
    memcpy(&v, ctx->mem + guest_offset(ctx, va, 2), 2);
    return v;
}

uint32_t recomp_r32(const RecompCtx* ctx, uint32_t va) {
    uint32_t v;
    memcpy(&v, ctx->mem + guest_offset(ctx, va, 4), 4);
    return v;
}

uint64_t recomp_r64(const RecompCtx* ctx, uint32_t va) {
    uint64_t v;
    memcpy(&v, ctx->mem + guest_offset(ctx, va, 8), 8);
    return v;
}

float recomp_r32_f32(const RecompCtx* ctx, uint32_t va) {
    float v;
    memcpy(&v, ctx->mem + guest_offset(ctx, va, 4), 4);
    return v;
}

double recomp_r64_f64(const RecompCtx* ctx, uint32_t va) {
    double v;
    memcpy(&v, ctx->mem + guest_offset(ctx, va, 8), 8);
    return v;
}

void recomp_w8(RecompCtx* ctx, uint32_t va, uint8_t v) {
    ctx->mem[guest_offset(ctx, va, 1)] = v;
}

void recomp_w16(RecompCtx* ctx, uint32_t va, uint16_t v) {
    memcpy(ctx->mem + guest_offset(ctx, va, 2), &v, 2);
}

void recomp_w32(RecompCtx* ctx, uint32_t va, uint32_t v) {
    memcpy(ctx->mem + guest_offset(ctx, va, 4), &v, 4);
}

void recomp_w64(RecompCtx* ctx, uint32_t va, uint64_t v) {
    memcpy(ctx->mem + guest_offset(ctx, va, 8), &v, 8);
}

void recomp_w32_f32(RecompCtx* ctx, uint32_t va, float v) {
    memcpy(ctx->mem + guest_offset(ctx, va, 4), &v, 4);
}

void recomp_w64_f64(RecompCtx* ctx, uint32_t va, double v) {
    memcpy(ctx->mem + guest_offset(ctx, va, 8), &v, 8);
}

void recomp_push32(RecompCtx* ctx, uint32_t v) {
    ctx->esp -= 4u;
    recomp_w32(ctx, ctx->esp, v);
}

uint32_t recomp_pop32(RecompCtx* ctx) {
    uint32_t v = recomp_r32(ctx, ctx->esp);
    ctx->esp += 4u;
    return v;
}

void recomp_fpu_push(RecompCtx* ctx, double v) {
    ctx->fpu_top = (ctx->fpu_top - 1) & 7;
    ctx->fpu_st[ctx->fpu_top] = v;
    ctx->fpu_sw = (uint16_t)((ctx->fpu_sw & ~0x3800u) | ((uint16_t)ctx->fpu_top << 11));
}

double recomp_fpu_pop(RecompCtx* ctx) {
    double v = ctx->fpu_st[ctx->fpu_top];
    ctx->fpu_top = (ctx->fpu_top + 1) & 7;
    ctx->fpu_sw = (uint16_t)((ctx->fpu_sw & ~0x3800u) | ((uint16_t)ctx->fpu_top << 11));
    return v;
}

double recomp_fpu_get(const RecompCtx* ctx, int idx) {
    return ctx->fpu_st[(ctx->fpu_top + idx) & 7];
}

void recomp_fpu_set(RecompCtx* ctx, int idx, double v) {
    ctx->fpu_st[(ctx->fpu_top + idx) & 7] = v;
}

void recomp_fpu_cmp(RecompCtx* ctx, double a, double b) {
    /* Clear C0 (0x0100), C2 (0x0400), C3 (0x4000) */
    uint16_t sw = (uint16_t)(ctx->fpu_sw & ~0x4500u);
    if (isnan(a) || isnan(b)) {
        sw |= 0x4500u; /* unordered: C3=1, C2=1, C0=1 */
    } else if (a > b) {
        /* C3=0, C2=0, C0=0 */
    } else if (a < b) {
        sw |= 0x0100u; /* C0=1 */
    } else {
        sw |= 0x4000u; /* C3=1 */
    }
    ctx->fpu_sw = sw;
}

int recomp_register_import(uint32_t iat_va, const char* dll, const char* sym, RecompImportFn fn) {
    if (g_import_count >= RECOMP_MAX_IMPORTS) return -1;
    g_imports[g_import_count++] = (ImportSlot){ iat_va, dll, sym, fn };
    return 0;
}

uint32_t recomp_call_import(RecompCtx* ctx, uint32_t iat_va) {
    for (size_t i = 0; i < g_import_count; ++i) {
        if (g_imports[i].iat_va == iat_va) {
            if (g_imports[i].fn) return g_imports[i].fn(ctx);
            fprintf(stderr, "[recomp] STUB import %s!%s (iat=0x%08x)\n",
                    g_imports[i].dll ? g_imports[i].dll : "?",
                    g_imports[i].sym ? g_imports[i].sym : "?",
                    iat_va);
            return 0;
        }
    }
    fprintf(stderr, "[recomp] UNRESOLVED import iat=0x%08x\n", iat_va);
    return 0;
}

void recomp_clear_fns(void) {
    memset(g_fn_table, 0, sizeof(g_fn_table));
}

int recomp_register_fn(uint32_t va, RecompFn fn) {
    if (!fn) return -1;
    uint32_t mask = RECOMP_FN_BUCKETS - 1u;
    uint32_t idx = hash_va(va) & mask;
    for (uint32_t i = 0; i < RECOMP_FN_BUCKETS; ++i) {
        FnSlot* s = &g_fn_table[(idx + i) & mask];
        if (!s->used || s->va == va) {
            s->va = va;
            s->fn = fn;
            s->used = 1u;
            return 0;
        }
    }
    return -2;
}

void recomp_call_indirect(RecompCtx* ctx, uint32_t target_va) {
    uint32_t mask = RECOMP_FN_BUCKETS - 1u;
    uint32_t idx = hash_va(target_va) & mask;
    for (uint32_t i = 0; i < RECOMP_FN_BUCKETS; ++i) {
        const FnSlot* s = &g_fn_table[(idx + i) & mask];
        if (!s->used) break;
        if (s->va == target_va) {
            s->fn(ctx);
            return;
        }
    }
    fprintf(stderr, "[recomp] UNRESOLVED indirect call target=0x%08x\n", target_va);
}

int recomp_map_buffer(RecompCtx* ctx, uint32_t va, const void* src, size_t len) {
    if (len == 0) return 0;
    uint32_t off = guest_offset(ctx, va, len);
    memcpy(ctx->mem + off, src, len);
    return 0;
}

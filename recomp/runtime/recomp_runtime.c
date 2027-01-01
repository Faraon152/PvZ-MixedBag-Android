#include "recomp_runtime.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define RECOMP_MAX_IMPORTS 512

typedef struct ImportSlot {
    uint32_t       iat_va;
    const char*    dll;
    const char*    sym;
    RecompImportFn fn;
} ImportSlot;

static ImportSlot g_imports[RECOMP_MAX_IMPORTS];
static size_t     g_import_count = 0;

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

void recomp_w8(RecompCtx* ctx, uint32_t va, uint8_t v) {
    ctx->mem[guest_offset(ctx, va, 1)] = v;
}

void recomp_w16(RecompCtx* ctx, uint32_t va, uint16_t v) {
    memcpy(ctx->mem + guest_offset(ctx, va, 2), &v, 2);
}

void recomp_w32(RecompCtx* ctx, uint32_t va, uint32_t v) {
    memcpy(ctx->mem + guest_offset(ctx, va, 4), &v, 4);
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

int recomp_map_buffer(RecompCtx* ctx, uint32_t va, const void* src, size_t len) {
    if (len == 0) return 0;
    uint32_t off = guest_offset(ctx, va, len);
    memcpy(ctx->mem + off, src, len);
    return 0;
}

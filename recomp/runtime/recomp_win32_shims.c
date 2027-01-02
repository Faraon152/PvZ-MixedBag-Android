#define _POSIX_C_SOURCE 200809L
#include "recomp_win32_shims.h"

#include <string.h>
#include <time.h>

static RecompShimState g_shim = {
    .heap_cursor = RECOMP_HEAP_BASE,
    .last_error = 0u,
    .fake_module_handle = RECOMP_IMAGE_BASE,
    .fake_heap_handle = 0x00F00001u,
};

static uint64_t monotonic_ms(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000ull + (uint64_t)(ts.tv_nsec / 1000000l);
}

void recomp_shims_init(RecompShimState* s) {
    g_shim.heap_cursor = RECOMP_HEAP_BASE;
    g_shim.last_error = 0u;
    g_shim.fake_module_handle = RECOMP_IMAGE_BASE;
    g_shim.fake_heap_handle = 0x00F00001u;
    if (s) *s = g_shim;
}

uint32_t shim_GetTickCount(RecompCtx* ctx) {
    uint32_t t = (uint32_t)(monotonic_ms() & 0xFFFFFFFFull);
    ctx->eax = t;
    return t;
}

uint32_t shim_timeGetTime(RecompCtx* ctx) {
    return shim_GetTickCount(ctx);
}

uint32_t shim_GetLastError(RecompCtx* ctx) {
    ctx->eax = g_shim.last_error;
    return g_shim.last_error;
}

uint32_t shim_SetLastError(RecompCtx* ctx) {
    g_shim.last_error = recomp_pop32(ctx);
    ctx->eax = 0u;
    return 0u;
}

uint32_t shim_GetModuleHandleA(RecompCtx* ctx) {
    (void)recomp_pop32(ctx); /* lpModuleName */
    ctx->eax = g_shim.fake_module_handle;
    return ctx->eax;
}

uint32_t shim_GetProcessHeap(RecompCtx* ctx) {
    ctx->eax = g_shim.fake_heap_handle;
    return ctx->eax;
}

uint32_t shim_HeapAlloc(RecompCtx* ctx) {
    uint32_t heap = recomp_pop32(ctx);
    uint32_t flags = recomp_pop32(ctx);
    uint32_t size = recomp_pop32(ctx);
    (void)heap;
    /* 16-byte aligned bump allocation inside flat guest arena */
    uint32_t aligned = (size + 15u) & ~15u;
    uint32_t end_va = ctx->mem_base + ctx->mem_size - 0x00100000u; /* reserve 1 MiB stack */
    if (aligned == 0u) aligned = 16u;
    if (g_shim.heap_cursor + aligned > end_va) {
        g_shim.last_error = 8u; /* ERROR_NOT_ENOUGH_MEMORY */
        ctx->eax = 0u;
        return 0u;
    }
    uint32_t ptr = g_shim.heap_cursor;
    g_shim.heap_cursor += aligned;
    if (flags & 0x00000008u) { /* HEAP_ZERO_MEMORY */
        memset(ctx->mem + (ptr - ctx->mem_base), 0, aligned);
    }
    ctx->eax = ptr;
    return ptr;
}

uint32_t shim_HeapFree(RecompCtx* ctx) {
    (void)recomp_pop32(ctx); /* hHeap */
    (void)recomp_pop32(ctx); /* dwFlags */
    (void)recomp_pop32(ctx); /* lpMem */
    ctx->eax = 1u;
    return 1u;
}

uint32_t shim_Sleep(RecompCtx* ctx) {
    uint32_t ms = recomp_pop32(ctx);
    struct timespec req = { (time_t)(ms / 1000u), (long)((ms % 1000u) * 1000000u) };
    nanosleep(&req, NULL);
    ctx->eax = 0u;
    return 0u;
}

uint32_t shim_NoopZero(RecompCtx* ctx) {
    ctx->eax = 0u;
    return 0u;
}

int recomp_bind_core_shim(uint32_t iat_va, const char* dll, const char* sym) {
    if (!sym) return -1;
    RecompImportFn fn = NULL;
    if (strcmp(sym, "GetTickCount") == 0) fn = shim_GetTickCount;
    else if (strcmp(sym, "timeGetTime") == 0) fn = shim_timeGetTime;
    else if (strcmp(sym, "GetLastError") == 0) fn = shim_GetLastError;
    else if (strcmp(sym, "SetLastError") == 0) fn = shim_SetLastError;
    else if (strcmp(sym, "GetModuleHandleA") == 0) fn = shim_GetModuleHandleA;
    else if (strcmp(sym, "GetProcessHeap") == 0) fn = shim_GetProcessHeap;
    else if (strcmp(sym, "HeapAlloc") == 0) fn = shim_HeapAlloc;
    else if (strcmp(sym, "HeapFree") == 0) fn = shim_HeapFree;
    else if (strcmp(sym, "Sleep") == 0) fn = shim_Sleep;
    else if (strcmp(sym, "InitializeCriticalSection") == 0 ||
             strcmp(sym, "EnterCriticalSection") == 0 ||
             strcmp(sym, "LeaveCriticalSection") == 0 ||
             strcmp(sym, "DeleteCriticalSection") == 0 ||
             strcmp(sym, "timeBeginPeriod") == 0 ||
             strcmp(sym, "timeEndPeriod") == 0) fn = shim_NoopZero;
    return recomp_register_import(iat_va, dll, sym, fn);
}

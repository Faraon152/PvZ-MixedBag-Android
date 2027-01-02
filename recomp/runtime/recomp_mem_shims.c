#define _POSIX_C_SOURCE 200809L
#include "recomp_mem_shims.h"

#include <string.h>
#include <time.h>

static uint32_t g_vmem_cursor = RECOMP_VMEM_BASE;

static uint32_t align_page(uint32_t v) {
    return (v + 0xFFFu) & ~0xFFFu;
}

void recomp_mem_sys_init(void) {
    g_vmem_cursor = RECOMP_VMEM_BASE;
}

/* LPVOID VirtualAlloc(lpAddress, dwSize, flAllocationType, flProtect) -> 4 args */
uint32_t shim_VirtualAlloc(RecompCtx* ctx) {
    uint32_t req_addr = recomp_r32(ctx, ctx->esp + 4u);
    uint32_t req_size = recomp_r32(ctx, ctx->esp + 8u);
    ctx->esp += 16u;

    if (req_size == 0u) return 0u;
    uint32_t aligned = align_page(req_size);
    uint32_t limit = ctx->mem_base + ctx->mem_size - 0x00100000u; /* reserve 1 MiB for stack */

    /* If caller requests an already-allocated address (MEM_COMMIT on reserved), return it. */
    if (req_addr >= RECOMP_VMEM_BASE && req_addr + aligned <= limit) {
        return req_addr;
    }

    uint32_t base = align_page(g_vmem_cursor);
    if (base + aligned > limit) return 0u;
    g_vmem_cursor = base + aligned;
    memset(ctx->mem + (base - ctx->mem_base), 0, aligned);
    return base;
}

/* BOOL VirtualFree(lpAddress, dwSize, dwFreeType) -> 3 args */
uint32_t shim_VirtualFree(RecompCtx* ctx) {
    ctx->esp += 12u;
    return 1u;
}

/* DWORD GetCurrentThreadId(void) -> 0 args */
uint32_t shim_GetCurrentThreadId(RecompCtx* ctx) {
    (void)ctx;
    return 1001u;
}

/* DWORD GetCurrentProcessId(void) -> 0 args */
uint32_t shim_GetCurrentProcessId(RecompCtx* ctx) {
    (void)ctx;
    return 1000u;
}

/* VOID GetSystemInfo(LPSYSTEM_INFO lpSystemInfo) -> 1 arg */
uint32_t shim_GetSystemInfo(RecompCtx* ctx) {
    uint32_t info_va = recomp_r32(ctx, ctx->esp + 4u);
    ctx->esp += 4u;
    if (info_va) {
        /* Zero 36-byte Win32 SYSTEM_INFO, then fill page size & CPU count */
        for (uint32_t i = 0; i < 36u; ++i) recomp_w8(ctx, info_va + i, 0u);
        recomp_w32(ctx, info_va + 4u, 4096u);           /* dwPageSize */
        recomp_w32(ctx, info_va + 8u, 0x00010000u);     /* lpMinimumApplicationAddress */
        recomp_w32(ctx, info_va + 12u, 0x7FFEFFFFu);    /* lpMaximumApplicationAddress */
        recomp_w32(ctx, info_va + 16u, 1u);             /* dwActiveProcessorMask */
        recomp_w32(ctx, info_va + 20u, 1u);             /* dwNumberOfProcessors */
        recomp_w32(ctx, info_va + 24u, 586u);           /* dwProcessorType (Pentium) */
        recomp_w32(ctx, info_va + 28u, 65536u);         /* dwAllocationGranularity */
    }
    return 0u;
}

/* BOOL QueryPerformanceCounter(LARGE_INTEGER* lpCount) -> 1 arg */
uint32_t shim_QueryPerformanceCounter(RecompCtx* ctx) {
    uint32_t out_va = recomp_r32(ctx, ctx->esp + 4u);
    ctx->esp += 4u;
    if (!out_va) return 0u;
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    uint64_t ticks = (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
    recomp_w64(ctx, out_va, ticks);
    return 1u;
}

/* BOOL QueryPerformanceFrequency(LARGE_INTEGER* lpFreq) -> 1 arg */
uint32_t shim_QueryPerformanceFrequency(RecompCtx* ctx) {
    uint32_t out_va = recomp_r32(ctx, ctx->esp + 4u);
    ctx->esp += 4u;
    if (!out_va) return 0u;
    recomp_w64(ctx, out_va, 1000000000ULL);
    return 1u;
}

/* BOOL GetVersionExA(LPOSVERSIONINFOA lpVer) -> 1 arg */
uint32_t shim_GetVersionExA(RecompCtx* ctx) {
    uint32_t ver_va = recomp_r32(ctx, ctx->esp + 4u);
    ctx->esp += 4u;
    if (!ver_va) return 0u;
    /* Pretend Windows XP SP3 (5.1, build 2600, VER_PLATFORM_WIN32_NT = 2) */
    recomp_w32(ctx, ver_va + 4u, 5u);
    recomp_w32(ctx, ver_va + 8u, 1u);
    recomp_w32(ctx, ver_va + 12u, 2600u);
    recomp_w32(ctx, ver_va + 16u, 2u);
    return 1u;
}

/* BOOL IsProcessorFeaturePresent(DWORD feature) -> 1 arg */
uint32_t shim_IsProcessorFeaturePresent(RecompCtx* ctx) {
    uint32_t feat = recomp_r32(ctx, ctx->esp + 4u);
    ctx->esp += 4u;
    /* PF_FLOATING_POINT_PRECISION_ERRATA(0)=0, MMX(3)=1, XMMI/SSE(6)=1, XMMI64/SSE2(10)=1 */
    if (feat == 3u || feat == 6u || feat == 10u) return 1u;
    return 0u;
}

/* int MultiByteToWideChar(cp, flags, src, src_len, dst, dst_len) -> 6 args */
uint32_t shim_MultiByteToWideChar(RecompCtx* ctx) {
    uint32_t src_va  = recomp_r32(ctx, ctx->esp + 12u);
    int32_t  src_len = (int32_t)recomp_r32(ctx, ctx->esp + 16u);
    uint32_t dst_va  = recomp_r32(ctx, ctx->esp + 20u);
    int32_t  dst_len = (int32_t)recomp_r32(ctx, ctx->esp + 24u);
    ctx->esp += 24u;

    if (!src_va) return 0u;
    int32_t n = 0;
    if (src_len < 0) {
        while (recomp_r8(ctx, src_va + (uint32_t)n) != 0u) n++;
        n++; /* include NUL */
    } else {
        n = src_len;
    }
    if (!dst_va || dst_len == 0) return (uint32_t)n;
    int32_t count = n < dst_len ? n : dst_len;
    for (int32_t i = 0; i < count; ++i) {
        recomp_w16(ctx, dst_va + (uint32_t)i * 2u, (uint16_t)recomp_r8(ctx, src_va + (uint32_t)i));
    }
    return (uint32_t)count;
}

/* int WideCharToMultiByte(cp, flags, src, src_len, dst, dst_len, def, used) -> 8 args */
uint32_t shim_WideCharToMultiByte(RecompCtx* ctx) {
    uint32_t src_va  = recomp_r32(ctx, ctx->esp + 12u);
    int32_t  src_len = (int32_t)recomp_r32(ctx, ctx->esp + 16u);
    uint32_t dst_va  = recomp_r32(ctx, ctx->esp + 20u);
    int32_t  dst_len = (int32_t)recomp_r32(ctx, ctx->esp + 24u);
    ctx->esp += 32u;

    if (!src_va) return 0u;
    int32_t n = 0;
    if (src_len < 0) {
        while (recomp_r16(ctx, src_va + (uint32_t)n * 2u) != 0u) n++;
        n++;
    } else {
        n = src_len;
    }
    if (!dst_va || dst_len == 0) return (uint32_t)n;
    int32_t count = n < dst_len ? n : dst_len;
    for (int32_t i = 0; i < count; ++i) {
        uint16_t wc = recomp_r16(ctx, src_va + (uint32_t)i * 2u);
        recomp_w8(ctx, dst_va + (uint32_t)i, wc < 0x80u ? (uint8_t)wc : (uint8_t)'?');
    }
    return (uint32_t)count;
}

int recomp_bind_mem_sys_shim(uint32_t iat_va, const char* dll, const char* sym) {
    if (!sym) return -1;
    if (strcmp(sym, "VirtualAlloc") == 0)              return recomp_register_import(iat_va, dll, sym, shim_VirtualAlloc);
    if (strcmp(sym, "VirtualFree") == 0)               return recomp_register_import(iat_va, dll, sym, shim_VirtualFree);
    if (strcmp(sym, "GetCurrentThreadId") == 0)        return recomp_register_import(iat_va, dll, sym, shim_GetCurrentThreadId);
    if (strcmp(sym, "GetCurrentProcessId") == 0)       return recomp_register_import(iat_va, dll, sym, shim_GetCurrentProcessId);
    if (strcmp(sym, "GetSystemInfo") == 0)             return recomp_register_import(iat_va, dll, sym, shim_GetSystemInfo);
    if (strcmp(sym, "QueryPerformanceCounter") == 0)   return recomp_register_import(iat_va, dll, sym, shim_QueryPerformanceCounter);
    if (strcmp(sym, "QueryPerformanceFrequency") == 0) return recomp_register_import(iat_va, dll, sym, shim_QueryPerformanceFrequency);
    if (strcmp(sym, "GetVersionExA") == 0)             return recomp_register_import(iat_va, dll, sym, shim_GetVersionExA);
    if (strcmp(sym, "IsProcessorFeaturePresent") == 0) return recomp_register_import(iat_va, dll, sym, shim_IsProcessorFeaturePresent);
    if (strcmp(sym, "MultiByteToWideChar") == 0)       return recomp_register_import(iat_va, dll, sym, shim_MultiByteToWideChar);
    if (strcmp(sym, "WideCharToMultiByte") == 0)       return recomp_register_import(iat_va, dll, sym, shim_WideCharToMultiByte);
    return -1;
}

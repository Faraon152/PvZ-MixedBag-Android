#pragma once
/* Portable C11 Win32 shim layer for PvZ: Mixed Bag 1.0.4 (x86->C AOT).
 * Maps core KERNEL32 / WINMM / ADVAPI32 / WS2_32 calls onto standard C/POSIX.
 */

#include "recomp_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

#define RECOMP_HEAP_BASE 0x01000000u

typedef struct RecompShimState {
    uint32_t heap_cursor;
    uint32_t last_error;
    uint32_t fake_module_handle;
    uint32_t fake_heap_handle;
} RecompShimState;

void recomp_shims_init(RecompShimState* s);

/* Guest-callable Win32 shims (stdcall args popped from guest stack) */
uint32_t shim_GetTickCount(RecompCtx* ctx);
uint32_t shim_timeGetTime(RecompCtx* ctx);
uint32_t shim_GetLastError(RecompCtx* ctx);
uint32_t shim_SetLastError(RecompCtx* ctx);
uint32_t shim_GetModuleHandleA(RecompCtx* ctx);
uint32_t shim_GetProcessHeap(RecompCtx* ctx);
uint32_t shim_HeapAlloc(RecompCtx* ctx);
uint32_t shim_HeapFree(RecompCtx* ctx);
uint32_t shim_Sleep(RecompCtx* ctx);
uint32_t shim_NoopZero(RecompCtx* ctx);

/* Host helper to register core shims by name once IAT map is loaded */
int recomp_bind_core_shim(uint32_t iat_va, const char* dll, const char* sym);

#ifdef __cplusplus
}
#endif

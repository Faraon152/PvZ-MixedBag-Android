#pragma once
/* Portable C11 Win32 memory/system/CRT bootstrap shim layer
 * for static x86->C AOT recompilation of PvZ: Mixed Bag 1.0.4.
 * Covers VirtualAlloc/VirtualFree, QPC, GetSystemInfo, GetVersionExA,
 * MultiByteToWideChar/WideCharToMultiByte, and process/thread IDs.
 */

#include "recomp_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

#define RECOMP_VMEM_BASE 0x02000000u

void recomp_mem_sys_init(void);

uint32_t shim_VirtualAlloc(RecompCtx* ctx);
uint32_t shim_VirtualFree(RecompCtx* ctx);
uint32_t shim_GetCurrentThreadId(RecompCtx* ctx);
uint32_t shim_GetCurrentProcessId(RecompCtx* ctx);
uint32_t shim_GetSystemInfo(RecompCtx* ctx);
uint32_t shim_QueryPerformanceCounter(RecompCtx* ctx);
uint32_t shim_QueryPerformanceFrequency(RecompCtx* ctx);
uint32_t shim_GetVersionExA(RecompCtx* ctx);
uint32_t shim_IsProcessorFeaturePresent(RecompCtx* ctx);
uint32_t shim_MultiByteToWideChar(RecompCtx* ctx);
uint32_t shim_WideCharToMultiByte(RecompCtx* ctx);

/* Bind memory/system shim by DLL + symbol name. Returns 0 if bound, -1 otherwise. */
int recomp_bind_mem_sys_shim(uint32_t iat_va, const char* dll, const char* sym);

#ifdef __cplusplus
}
#endif

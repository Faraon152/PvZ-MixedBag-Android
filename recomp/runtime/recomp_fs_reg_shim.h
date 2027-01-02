#pragma once
/* Portable C11 File I/O (KERNEL32) + Registry-to-INI (ADVAPI32) shim layer
 * for static x86->C AOT recompilation of PvZ: Mixed Bag 1.0.4.
 */

#include "recomp_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

#define RECOMP_INVALID_HANDLE 0xFFFFFFFFu
#define RECOMP_INVALID_ATTRS  0xFFFFFFFFu

void recomp_fs_reg_init(void);
void recomp_fs_reg_shutdown(void);
int  recomp_fs_set_root(const char* root_dir);

/* Guest-callable KERNEL32 file I/O shims (stdcall args popped from guest stack) */
uint32_t shim_CreateFileA(RecompCtx* ctx);
uint32_t shim_ReadFile(RecompCtx* ctx);
uint32_t shim_WriteFile(RecompCtx* ctx);
uint32_t shim_SetFilePointer(RecompCtx* ctx);
uint32_t shim_GetFileSize(RecompCtx* ctx);
uint32_t shim_CloseHandle(RecompCtx* ctx);
uint32_t shim_GetFileAttributesA(RecompCtx* ctx);

/* Portable INI-backed Registry persistence */
int recomp_reg_load(const char* ini_path);
int recomp_reg_save(const char* ini_path);

/* Guest-callable ADVAPI32 registry shims (stdcall args popped from guest stack) */
uint32_t shim_RegOpenKeyExA(RecompCtx* ctx);
uint32_t shim_RegCreateKeyExA(RecompCtx* ctx);
uint32_t shim_RegQueryValueExA(RecompCtx* ctx);
uint32_t shim_RegSetValueExA(RecompCtx* ctx);
uint32_t shim_RegCloseKey(RecompCtx* ctx);

/* Bind FS/Registry shim by DLL + symbol name. Returns 0 if bound, -1 otherwise. */
int recomp_bind_fs_reg_shim(uint32_t iat_va, const char* dll, const char* sym);

#ifdef __cplusplus
}
#endif

#pragma once
/* Unified Win32 IAT import dispatcher for PvZ: Mixed Bag 1.0.4 (x86->C AOT).
 * Chains core, FS/Registry, and memory/system/CRT shim binders in one call.
 */

#include "recomp_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct RecompBindStats {
    uint32_t total;
    uint32_t bound_real;
    uint32_t bound_stub;
} RecompBindStats;

void recomp_dispatch_reset_stats(void);
void recomp_dispatch_get_stats(RecompBindStats* out);

/* Bind a single IAT slot to the first matching shim binder, or register a NULL stub
 * so calls log cleanly as STUB instead of UNRESOLVED.
 */
int recomp_bind_any_shim(uint32_t iat_va, const char* dll, const char* sym);

#ifdef __cplusplus
}
#endif

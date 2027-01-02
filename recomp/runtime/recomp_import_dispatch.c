#include "recomp_import_dispatch.h"

#include "recomp_fs_reg_shim.h"
#include "recomp_mem_shims.h"
#include "recomp_win32_shims.h"

#include <string.h>

static RecompBindStats g_stats;

void recomp_dispatch_reset_stats(void) {
    memset(&g_stats, 0, sizeof(g_stats));
}

void recomp_dispatch_get_stats(RecompBindStats* out) {
    if (out) *out = g_stats;
}

int recomp_bind_any_shim(uint32_t iat_va, const char* dll, const char* sym) {
    g_stats.total++;
    /* Specific binders MUST run before recomp_bind_core_shim because core
     * installs shim_NoopZero as a catch-all fallback for unmatched symbols.
     */
    if (recomp_bind_fs_reg_shim(iat_va, dll, sym) == 0 ||
        recomp_bind_mem_sys_shim(iat_va, dll, sym) == 0) {
        g_stats.bound_real++;
        return 0;
    }
    /* Core handles remaining runtime primitives (GetTickCount, HeapAlloc, etc.)
     * plus safe NoopZero fallback for unimplemented imports.
     */
    if (recomp_bind_core_shim(iat_va, dll, sym) == 0) {
        g_stats.bound_stub++;
        return 0;
    }
    g_stats.bound_stub++;
    return recomp_register_import(iat_va, dll, sym, NULL);
}

#pragma once
/* Graphics & window shim interface for PvZ: Mixed Bag 1.0.4 (x86->C AOT).
 * Maps USER32 window/message loop, GDI32 minimal blits, and dynamic
 * ddraw.dll / d3d8.dll surfaces onto SDL2 + OpenGL ES 2/3 on Android.
 */

#include "recomp_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

#define RECOMP_GAME_WIDTH  800u
#define RECOMP_GAME_HEIGHT 600u

typedef struct RecompGfxState {
    uint32_t width;
    uint32_t height;
    uint32_t fake_hwnd;
    uint32_t fake_hdc;
    uint8_t  quit_requested;
    uint32_t frame_count;
} RecompGfxState;

void recomp_gfx_init(RecompGfxState* state);
int  recomp_gfx_present_rgba32(RecompGfxState* state, const uint32_t* pixels, uint32_t w, uint32_t h);

/* Core USER32 / GDI32 guest-callable shims */
uint32_t shim_GetSystemMetrics(RecompCtx* ctx);
uint32_t shim_GetDC(RecompCtx* ctx);
uint32_t shim_ReleaseDC(RecompCtx* ctx);

#ifdef __cplusplus
}
#endif

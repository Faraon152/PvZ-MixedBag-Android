#include "recomp_gfx_shim.h"

#include <stdio.h>
#include <string.h>

static RecompGfxState g_gfx = {
    .width = RECOMP_GAME_WIDTH,
    .height = RECOMP_GAME_HEIGHT,
    .fake_hwnd = 0x00010001u,
    .fake_hdc = 0x00020001u,
    .quit_requested = 0u,
    .frame_count = 0u,
};

void recomp_gfx_init(RecompGfxState* state) {
    g_gfx.width = RECOMP_GAME_WIDTH;
    g_gfx.height = RECOMP_GAME_HEIGHT;
    g_gfx.fake_hwnd = 0x00010001u;
    g_gfx.fake_hdc = 0x00020001u;
    g_gfx.quit_requested = 0u;
    g_gfx.frame_count = 0u;
    if (state) *state = g_gfx;
}

int recomp_gfx_present_rgba32(RecompGfxState* state, const uint32_t* pixels, uint32_t w, uint32_t h) {
    if (!pixels || w == 0u || h == 0u) return -1;
    g_gfx.width = w;
    g_gfx.height = h;
    g_gfx.frame_count += 1u;
    if (state) *state = g_gfx;
    return 0;
}

uint32_t shim_GetSystemMetrics(RecompCtx* ctx) {
    uint32_t idx = recomp_pop32(ctx);
    uint32_t val = 0u;
    if (idx == 0u) val = g_gfx.width;       /* SM_CXSCREEN */
    else if (idx == 1u) val = g_gfx.height; /* SM_CYSCREEN */
    ctx->eax = val;
    return val;
}

uint32_t shim_GetDC(RecompCtx* ctx) {
    (void)recomp_pop32(ctx); /* hWnd */
    ctx->eax = g_gfx.fake_hdc;
    return ctx->eax;
}

uint32_t shim_ReleaseDC(RecompCtx* ctx) {
    (void)recomp_pop32(ctx); /* hWnd */
    (void)recomp_pop32(ctx); /* hDC */
    ctx->eax = 1u;
    return 1u;
}

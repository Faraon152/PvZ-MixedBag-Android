#include "recomp_platform_android.h"

#include <string.h>

static void recompute_viewport(RecompPlatformState* st) {
    if (st->screen_w <= 0 || st->screen_h <= 0) {
        st->view_x = 0;
        st->view_y = 0;
        st->view_w = RECOMP_GAME_WIDTH;
        st->view_h = RECOMP_GAME_HEIGHT;
        return;
    }
    /* Preserve 4:3 (800x600) aspect ratio inside screen_w x screen_h */
    int64_t scaled_w = (int64_t)st->screen_h * RECOMP_GAME_WIDTH / RECOMP_GAME_HEIGHT;
    if (scaled_w <= st->screen_w) {
        st->view_h = st->screen_h;
        st->view_w = (int32_t)scaled_w;
        st->view_x = (st->screen_w - st->view_w) / 2;
        st->view_y = 0;
    } else {
        int64_t scaled_h = (int64_t)st->screen_w * RECOMP_GAME_HEIGHT / RECOMP_GAME_WIDTH;
        st->view_w = st->screen_w;
        st->view_h = (int32_t)scaled_h;
        st->view_x = 0;
        st->view_y = (st->screen_h - st->view_h) / 2;
    }
}

void recomp_plat_init(RecompPlatformState* st, int32_t screen_w, int32_t screen_h, int32_t sample_rate) {
    if (!st) return;
    memset(st, 0, sizeof(*st));
    st->screen_w = screen_w > 0 ? screen_w : RECOMP_GAME_WIDTH;
    st->screen_h = screen_h > 0 ? screen_h : RECOMP_GAME_HEIGHT;
    st->sample_rate = sample_rate > 0 ? sample_rate : 44100;
    recompute_viewport(st);
}

void recomp_plat_resize(RecompPlatformState* st, int32_t screen_w, int32_t screen_h) {
    if (!st) return;
    st->screen_w = screen_w > 0 ? screen_w : RECOMP_GAME_WIDTH;
    st->screen_h = screen_h > 0 ? screen_h : RECOMP_GAME_HEIGHT;
    recompute_viewport(st);
}

int recomp_plat_map_touch(const RecompPlatformState* st, float sx, float sy, int32_t* out_gx, int32_t* out_gy) {
    if (!st || !out_gx || !out_gy || st->view_w <= 0 || st->view_h <= 0) return 0;
    int inside = (sx >= (float)st->view_x && sx < (float)(st->view_x + st->view_w) &&
                  sy >= (float)st->view_y && sy < (float)(st->view_y + st->view_h));
    float nx = (sx - (float)st->view_x) / (float)st->view_w;
    float ny = (sy - (float)st->view_y) / (float)st->view_h;
    if (nx < 0.0f) nx = 0.0f;
    if (nx > 1.0f) nx = 1.0f;
    if (ny < 0.0f) ny = 0.0f;
    if (ny > 1.0f) ny = 1.0f;
    int32_t gx = (int32_t)(nx * (float)RECOMP_GAME_WIDTH + 0.5f);
    int32_t gy = (int32_t)(ny * (float)RECOMP_GAME_HEIGHT + 0.5f);
    if (gx >= RECOMP_GAME_WIDTH) gx = RECOMP_GAME_WIDTH - 1;
    if (gy >= RECOMP_GAME_HEIGHT) gy = RECOMP_GAME_HEIGHT - 1;
    *out_gx = gx;
    *out_gy = gy;
    return inside ? 1 : 0;
}

int recomp_plat_push_touch(RecompPlatformState* st, RecompInputKind kind, float sx, float sy, int32_t pointer_id) {
    if (!st || kind == RECOMP_INPUT_NONE) return -1;
    uint32_t next = (st->input_head + 1u) % RECOMP_INPUT_Q_CAP;
    if (next == st->input_tail) return -2; /* queue full */
    int32_t gx = 0, gy = 0;
    (void)recomp_plat_map_touch(st, sx, sy, &gx, &gy);
    st->input_q[st->input_head] = (RecompInputEvent){ kind, gx, gy, pointer_id };
    st->input_head = next;
    return 0;
}

int recomp_plat_pop_input(RecompPlatformState* st, RecompInputEvent* out_ev) {
    if (!st || !out_ev) return 0;
    if (st->input_head == st->input_tail) return 0;
    *out_ev = st->input_q[st->input_tail];
    st->input_tail = (st->input_tail + 1u) % RECOMP_INPUT_Q_CAP;
    return 1;
}

int recomp_plat_present_rgba(RecompPlatformState* st, const uint8_t* rgba, int32_t width, int32_t height) {
    if (!st || !rgba || width <= 0 || height <= 0) return -1;
#ifdef RECOMP_USE_SDL2
    /* Hook point for SDL_UpdateTexture + SDL_RenderCopy into st->view_{x,y,w,h}. */
#endif
    st->frames_presented++;
    return 0;
}

uint32_t recomp_plat_audio_available(const RecompPlatformState* st) {
    if (!st) return 0u;
    if (st->audio_head >= st->audio_tail) {
        return st->audio_head - st->audio_tail;
    }
    return RECOMP_AUDIO_SAMPLES - (st->audio_tail - st->audio_head);
}

uint32_t recomp_plat_audio_push(RecompPlatformState* st, const int16_t* stereo_frames, uint32_t frame_count) {
    if (!st || !stereo_frames || frame_count == 0u) return 0u;
    uint32_t written = 0u;
    while (written < frame_count) {
        uint32_t next = (st->audio_head + 1u) % RECOMP_AUDIO_SAMPLES;
        if (next == st->audio_tail) break; /* ring full */
        st->audio_ring[st->audio_head * 2u]      = stereo_frames[written * 2u];
        st->audio_ring[st->audio_head * 2u + 1u] = stereo_frames[written * 2u + 1u];
        st->audio_head = next;
        written++;
    }
    return written;
}

uint32_t recomp_plat_audio_pull(RecompPlatformState* st, int16_t* out_stereo_frames, uint32_t frame_count) {
    if (!st || !out_stereo_frames || frame_count == 0u) return 0u;
    uint32_t read = 0u;
    while (read < frame_count && st->audio_tail != st->audio_head) {
        out_stereo_frames[read * 2u]      = st->audio_ring[st->audio_tail * 2u];
        out_stereo_frames[read * 2u + 1u] = st->audio_ring[st->audio_tail * 2u + 1u];
        st->audio_tail = (st->audio_tail + 1u) % RECOMP_AUDIO_SAMPLES;
        read++;
    }
    return read;
}

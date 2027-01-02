#pragma once
/* Portable platform abstraction layer for PvZ: Mixed Bag 1.0.4 (x86->C AOT).
 * Provides:
 *   - Logical 800x600 framebuffer presentation hook (SDL2 / GLES3 ready)
 *   - Aspect-preserving touch -> mouse coordinate mapping + event ring queue
 *   - Thread-safe-ready PCM S16LE audio ring buffer (SDL2_audio / libopenmpt ready)
 * Compiles with zero external dependencies by default; enable RECOMP_USE_SDL2 when linked.
 */

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#ifndef RECOMP_GAME_WIDTH
#define RECOMP_GAME_WIDTH    800u
#endif
#ifndef RECOMP_GAME_HEIGHT
#define RECOMP_GAME_HEIGHT   600u
#endif
#define RECOMP_INPUT_Q_CAP   64
#define RECOMP_AUDIO_SAMPLES 16384 /* stereo frames ring capacity */

typedef enum RecompInputKind {
    RECOMP_INPUT_NONE = 0,
    RECOMP_INPUT_DOWN = 1,
    RECOMP_INPUT_UP   = 2,
    RECOMP_INPUT_MOVE = 3
} RecompInputKind;

typedef struct RecompInputEvent {
    RecompInputKind kind;
    int32_t         game_x;
    int32_t         game_y;
    int32_t         pointer_id;
} RecompInputEvent;

typedef struct RecompPlatformState {
    int32_t screen_w;
    int32_t screen_h;
    int32_t view_x;
    int32_t view_y;
    int32_t view_w;
    int32_t view_h;
    uint32_t frames_presented;
    /* Input queue */
    RecompInputEvent input_q[RECOMP_INPUT_Q_CAP];
    uint32_t         input_head;
    uint32_t         input_tail;
    /* Audio ring buffer (interleaved stereo S16) */
    int32_t  sample_rate;
    int16_t  audio_ring[RECOMP_AUDIO_SAMPLES * 2u];
    uint32_t audio_head;
    uint32_t audio_tail;
} RecompPlatformState;

void recomp_plat_init(RecompPlatformState* st, int32_t screen_w, int32_t screen_h, int32_t sample_rate);
void recomp_plat_resize(RecompPlatformState* st, int32_t screen_w, int32_t screen_h);

/* Map physical screen/touch pixel to logical 800x600 game space.
 * Returns 1 if inside active letterboxed viewport, 0 if in black bars (clamped).
 */
int recomp_plat_map_touch(const RecompPlatformState* st, float sx, float sy, int32_t* out_gx, int32_t* out_gy);

int recomp_plat_push_touch(RecompPlatformState* st, RecompInputKind kind, float sx, float sy, int32_t pointer_id);
int recomp_plat_pop_input(RecompPlatformState* st, RecompInputEvent* out_ev);

int recomp_plat_present_rgba(RecompPlatformState* st, const uint8_t* rgba, int32_t width, int32_t height);

/* Push / read interleaved stereo S16 PCM frames */
uint32_t recomp_plat_audio_push(RecompPlatformState* st, const int16_t* stereo_frames, uint32_t frame_count);
uint32_t recomp_plat_audio_pull(RecompPlatformState* st, int16_t* out_stereo_frames, uint32_t frame_count);
uint32_t recomp_plat_audio_available(const RecompPlatformState* st);

#ifdef __cplusplus
}
#endif

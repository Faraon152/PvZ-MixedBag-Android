#pragma once
/* Portable C11 audio shim interface for PvZ: Mixed Bag 1.0.4 (x86->C AOT).
 * Maps WINMM (PlaySoundA) and dynamic dsound.dll / bass.dll music & SFX calls
 * onto SDL2_audio + libopenmpt on Android.
 */

#include "recomp_runtime.h"

#ifdef __cplusplus
extern "C" {
#endif

#define RECOMP_AUDIO_SAMPLE_RATE 44100u
#define RECOMP_AUDIO_CHANNELS    2u

typedef struct RecompAudioState {
    uint32_t sample_rate;
    uint32_t channels;
    float    master_volume;
    uint8_t  muted;
    uint32_t play_events;
} RecompAudioState;

void recomp_audio_init(RecompAudioState* state);
void recomp_audio_set_volume(RecompAudioState* state, float volume);
void recomp_audio_set_muted(RecompAudioState* state, uint8_t muted);

/* Guest-callable audio shims */
uint32_t shim_PlaySoundA(RecompCtx* ctx);
uint32_t shim_mixerNoop(RecompCtx* ctx);

#ifdef __cplusplus
}
#endif

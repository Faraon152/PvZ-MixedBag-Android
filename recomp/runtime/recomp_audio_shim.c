#include "recomp_audio_shim.h"

static RecompAudioState g_audio = {
    .sample_rate = RECOMP_AUDIO_SAMPLE_RATE,
    .channels = RECOMP_AUDIO_CHANNELS,
    .master_volume = 1.0f,
    .muted = 0u,
    .play_events = 0u,
};

void recomp_audio_init(RecompAudioState* state) {
    g_audio.sample_rate = RECOMP_AUDIO_SAMPLE_RATE;
    g_audio.channels = RECOMP_AUDIO_CHANNELS;
    g_audio.master_volume = 1.0f;
    g_audio.muted = 0u;
    g_audio.play_events = 0u;
    if (state) *state = g_audio;
}

void recomp_audio_set_volume(RecompAudioState* state, float volume) {
    if (volume < 0.0f) volume = 0.0f;
    if (volume > 1.0f) volume = 1.0f;
    g_audio.master_volume = volume;
    if (state) *state = g_audio;
}

void recomp_audio_set_muted(RecompAudioState* state, uint8_t muted) {
    g_audio.muted = muted ? 1u : 0u;
    if (state) *state = g_audio;
}

uint32_t shim_PlaySoundA(RecompCtx* ctx) {
    (void)recomp_pop32(ctx); /* pszSound */
    (void)recomp_pop32(ctx); /* hmod */
    (void)recomp_pop32(ctx); /* fdwSound */
    g_audio.play_events += 1u;
    ctx->eax = 1u;
    return 1u;
}

uint32_t shim_mixerNoop(RecompCtx* ctx) {
    ctx->eax = 0u; /* MMSYSERR_NOERROR */
    return 0u;
}

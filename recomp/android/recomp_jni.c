#include "recomp_pe_loader.h"
#include "recomp_win32_shims.h"
#include "recomp_gfx_shim.h"
#include "recomp_audio_shim.h"

#ifdef __ANDROID__
#include <jni.h>
#include <android/log.h>
#define RECOMP_LOGI(...) __android_log_print(ANDROID_LOG_INFO, "PvZRecomp", __VA_ARGS__)

JNIEXPORT jint JNICALL
Java_com_mixedbag_recomp_RecompBridge_nativeLoadExe(JNIEnv* env, jclass clazz, jstring jpath) {
    (void)clazz;
    if (!jpath) return -1;
    const char* path = (*env)->GetStringUTFChars(env, jpath, NULL);
    if (!path) return -2;

    RecompCtx ctx;
    RecompPeInfo info;
    int rc = recomp_ctx_init(&ctx, RECOMP_DEFAULT_MEM);
    if (rc == 0) {
        recomp_shims_init(NULL);
        recomp_gfx_init(NULL);
        recomp_audio_init(NULL);
        rc = recomp_load_pe32_file(&ctx, path, &info);
        if (rc == 0) {
            RECOMP_LOGI("Loaded PE32: base=0x%08x entry=0x%08x image=0x%x sections=%u",
                        info.image_base, info.entry_va, info.size_of_image, info.num_sections);
        }
        recomp_ctx_free(&ctx);
    }
    (*env)->ReleaseStringUTFChars(env, jpath, path);
    return rc;
}
#endif

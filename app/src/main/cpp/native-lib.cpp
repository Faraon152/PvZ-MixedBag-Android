#include <android/log.h>
#include <android/native_window.h>
#include <android_native_app_glue.h>
#include <EGL/egl.h>
#include <GLES2/gl2.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <string>

#include "AndroidPakArchive.h"
#include "AndroidResourceManifest.h"
#include "AndroidResourceCatalog.h"
#include "AndroidTextureCache.h"
#include "GlesSpriteRenderer.h"

#define LOGI(...) __android_log_print(ANDROID_LOG_INFO, "PvZNative", __VA_ARGS__)
#define LOGE(...) __android_log_print(ANDROID_LOG_ERROR, "PvZNative", __VA_ARGS__)

namespace {
constexpr float kLogicalWidth = 800.0f;
constexpr float kLogicalHeight = 600.0f;

struct RenderState {
    EGLDisplay display = EGL_NO_DISPLAY;
    EGLSurface surface = EGL_NO_SURFACE;
    EGLContext context = EGL_NO_CONTEXT;
    int32_t width = 0;
    int32_t height = 0;
    bool focused = true;
    bool needsRedraw = false;
    bool pakChecked = false;
    float touchX = 0.0f;
    float touchY = 0.0f;
    bool touchDown = false;
    AndroidPakArchive pak;
    AndroidResourceCatalog catalog;
    GlesSpriteRenderer renderer;
    AndroidTextureCache textureCache;
    const AndroidTexture* background = nullptr;
    const AndroidTexture* logo = nullptr;
};

void destroyEgl(RenderState& s);

bool initEgl(ANativeWindow* window, RenderState& s) {
    if (!window) return false;
    if (s.display != EGL_NO_DISPLAY) destroyEgl(s);

    s.display = eglGetDisplay(EGL_DEFAULT_DISPLAY);
    if (s.display == EGL_NO_DISPLAY || !eglInitialize(s.display, nullptr, nullptr)) {
        LOGE("eglInitialize failed: 0x%x", eglGetError());
        s.display = EGL_NO_DISPLAY;
        return false;
    }
    const EGLint attrs[] = {
        EGL_RENDERABLE_TYPE, EGL_OPENGL_ES2_BIT,
        EGL_SURFACE_TYPE, EGL_WINDOW_BIT,
        EGL_RED_SIZE, 8, EGL_GREEN_SIZE, 8, EGL_BLUE_SIZE, 8, EGL_ALPHA_SIZE, 8,
        EGL_NONE
    };
    EGLConfig config{};
    EGLint count = 0;
    if (!eglChooseConfig(s.display, attrs, &config, 1, &count) || count == 0) {
        LOGE("eglChooseConfig failed: 0x%x", eglGetError());
        destroyEgl(s);
        return false;
    }
    EGLint format = 0;
    if (eglGetConfigAttrib(s.display, config, EGL_NATIVE_VISUAL_ID, &format)) {
        if (ANativeWindow_setBuffersGeometry(window, 0, 0, format) != 0) {
            LOGE("ANativeWindow_setBuffersGeometry failed");
        }
    } else {
        LOGE("eglGetConfigAttrib(EGL_NATIVE_VISUAL_ID) failed: 0x%x", eglGetError());
    }

    const EGLint ctxAttrs[] = { EGL_CONTEXT_CLIENT_VERSION, 2, EGL_NONE };
    s.context = eglCreateContext(s.display, config, EGL_NO_CONTEXT, ctxAttrs);
    s.surface = eglCreateWindowSurface(s.display, config, window, nullptr);
    if (s.context == EGL_NO_CONTEXT || s.surface == EGL_NO_SURFACE ||
        !eglMakeCurrent(s.display, s.surface, s.surface, s.context)) {
        LOGE("EGL context/surface creation failed: 0x%x", eglGetError());
        destroyEgl(s);
        return false;
    }
    eglQuerySurface(s.display, s.surface, EGL_WIDTH, &s.width);
    eglQuerySurface(s.display, s.surface, EGL_HEIGHT, &s.height);
    glViewport(0, 0, s.width, s.height);
    glDisable(GL_DEPTH_TEST);
    LOGI("OpenGL ES renderer: %s", glGetString(GL_RENDERER));
    return true;
}

void destroyEgl(RenderState& s) {
    if (s.display != EGL_NO_DISPLAY) {
        eglMakeCurrent(s.display, EGL_NO_SURFACE, EGL_NO_SURFACE, EGL_NO_CONTEXT);
        if (s.context != EGL_NO_CONTEXT) eglDestroyContext(s.display, s.context);
        if (s.surface != EGL_NO_SURFACE) eglDestroySurface(s.display, s.surface);
        eglTerminate(s.display);
    }
    s.display = EGL_NO_DISPLAY;
    s.surface = EGL_NO_SURFACE;
    s.context = EGL_NO_CONTEXT;
    s.width = s.height = 0;
}

void checkPak(android_app* app, RenderState& s) {
    if (s.pakChecked || !app->activity || !app->activity->assetManager) return;
    s.pakChecked = true;
    std::string error;
    if (!s.pak.open(app->activity->assetManager, "main.pak", &error)) {
        LOGE("Mixed Bag PAK not ready: %s", error.c_str());
        return;
    }
    LOGI("Mixed Bag PAK opened: %zu entries", s.pak.entryCount());
    // Small smoke-read verifies directory offsets and XOR decoding without loading all assets.
    if (s.catalog.load(s.pak, &error)) {
        const auto& manifest = s.catalog.manifest();
        LOGI("Resource catalog ready: %zu images, %zu sounds, %zu fonts",
             manifest.count(AndroidResourceType::Image),
             manifest.count(AndroidResourceType::Sound),
             manifest.count(AndroidResourceType::Font));
    } else {
        LOGE("Resource catalog load failed: %s", error.c_str());
    }
}

void initializeGraphics(RenderState& s) {
    if (!s.pak.isOpen()) return;
    std::string error;
    if (!s.renderer.initialize(&error)) {
        LOGE("Sprite renderer initialization failed: %s", error.c_str());
        return;
    }
    // Resolve resources by their IDs from the actual Mixed Bag manifest.
    s.background = s.textureCache.loadImage(s.catalog, s.pak, s.renderer,
                                             "IMAGE_QUICKPLAY_BACKGROUND", &error);
    if (!s.background) LOGE("Background load failed: %s", error.c_str());
    error.clear();
    s.logo = s.textureCache.loadImage(s.catalog, s.pak, s.renderer,
                                      "IMAGE_PVZ_LOGO", &error);
    if (!s.logo) LOGE("Logo load failed: %s", error.c_str());
}

void releaseGraphics(RenderState& s) {
    s.textureCache.release();
    s.background = nullptr;
    s.logo = nullptr;
    s.renderer.shutdown();
}

void onAppCmd(android_app* app, int32_t cmd) {
    auto* s = static_cast<RenderState*>(app->userData);
    if (!s) return;
    switch (cmd) {
        case APP_CMD_INIT_WINDOW:
            if (app->window) {
                if (initEgl(app->window, *s)) {
                    checkPak(app, *s);
                    initializeGraphics(*s);
                    s->needsRedraw = true;
                }
            }
            break;
        case APP_CMD_TERM_WINDOW:
            releaseGraphics(*s);
            destroyEgl(*s);
            break;
        case APP_CMD_GAINED_FOCUS:
            s->focused = true;
            break;
        case APP_CMD_LOST_FOCUS:
            s->focused = false;
            break;
        case APP_CMD_WINDOW_RESIZED:
            if (s->display != EGL_NO_DISPLAY && s->surface != EGL_NO_SURFACE) {
                eglQuerySurface(s->display, s->surface, EGL_WIDTH, &s->width);
                eglQuerySurface(s->display, s->surface, EGL_HEIGHT, &s->height);
                glViewport(0, 0, s->width, s->height);
            }
            s->needsRedraw = true;
            break;
        default:
            break;
    }
}

void mapTouch(RenderState& s, float px, float py) {
    if (s.width <= 0 || s.height <= 0) return;
    const float scale = std::min(s.width / kLogicalWidth, s.height / kLogicalHeight);
    const float viewW = kLogicalWidth * scale;
    const float viewH = kLogicalHeight * scale;
    const float left = (s.width - viewW) * 0.5f;
    const float top = (s.height - viewH) * 0.5f;
    s.touchX = std::clamp((px - left) / scale, 0.0f, kLogicalWidth);
    s.touchY = std::clamp((py - top) / scale, 0.0f, kLogicalHeight);
}

int32_t onInput(android_app* app, AInputEvent* event) {
    auto* s = static_cast<RenderState*>(app->userData);
    if (!s || AInputEvent_getType(event) != AINPUT_EVENT_TYPE_MOTION) return 0;
    const int32_t action = AMotionEvent_getAction(event) & AMOTION_EVENT_ACTION_MASK;
    const size_t index = std::min<size_t>(((AMotionEvent_getAction(event) >> 8) & 0xff),
                                          AMotionEvent_getPointerCount(event) ? AMotionEvent_getPointerCount(event) - 1 : 0);
    if (AMotionEvent_getPointerCount(event) == 0) return 1;
    mapTouch(*s, AMotionEvent_getX(event, index), AMotionEvent_getY(event, index));
    if (action == AMOTION_EVENT_ACTION_DOWN || action == AMOTION_EVENT_ACTION_POINTER_DOWN) s->touchDown = true;
    if (action == AMOTION_EVENT_ACTION_UP || action == AMOTION_EVENT_ACTION_POINTER_UP ||
        action == AMOTION_EVENT_ACTION_CANCEL) s->touchDown = false;
    return 1;
}

void renderFrame(RenderState& s) {
    if (s.display == EGL_NO_DISPLAY || s.surface == EGL_NO_SURFACE ||
        (!s.focused && !s.needsRedraw)) return;
    s.needsRedraw = false;
    s.renderer.beginFrame(s.width, s.height);
    if (s.background && s.background->width && s.background->height) {
        const float aspect = static_cast<float>(s.background->width) / s.background->height;
        const float drawHeight = 800.0f / aspect;
        s.renderer.draw(s.background->handle, 0.0f, (600.0f - drawHeight) * 0.5f,
                        800.0f, drawHeight);
    }
    if (s.logo && s.logo->width && s.logo->height) {
        const float scale = std::min(380.0f / s.logo->width, 170.0f / s.logo->height);
        const float drawWidth = s.logo->width * scale;
        const float drawHeight = s.logo->height * scale;
        s.renderer.draw(s.logo->handle, (800.0f - drawWidth) * 0.5f, 24.0f,
                        drawWidth, drawHeight);
    }
    s.renderer.endFrame();
    eglSwapBuffers(s.display, s.surface);
}
} // namespace

void android_main(android_app* app) {
    app_dummy();
    RenderState state;
    app->userData = &state;
    app->onAppCmd = onAppCmd;
    app->onInputEvent = onInput;
    LOGI("PvZ Android image pipeline host started. Game simulation is not connected yet.");

    while (true) {
        int events = 0;
        android_poll_source* source = nullptr;

        // Wait for input/lifecycle events while the surface is unavailable or
        // the app is backgrounded. While active, cap rendering to ~60 FPS
        // instead of spinning at full CPU speed.
        const int timeoutMs = state.display == EGL_NO_DISPLAY
            ? -1
            : (!state.focused && !state.needsRedraw ? -1 : (state.focused ? 16 : 0));
        const int pollResult = ALooper_pollOnce(
            timeoutMs, nullptr, &events, reinterpret_cast<void**>(&source));
        if (pollResult >= 0 && source) source->process(app, source);

        if (app->destroyRequested) {
            releaseGraphics(state);
            state.pak.close();
            destroyEgl(state);
            return;
        }

        renderFrame(state);
    }
}

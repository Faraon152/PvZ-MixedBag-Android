cmake_minimum_required(VERSION 3.22.1)
project(pvz_native LANGUAGES C CXX)

set(ANDROID_NATIVE_APP_GLUE ${ANDROID_NDK}/sources/android/native_app_glue)
add_library(native_app_glue STATIC ${ANDROID_NATIVE_APP_GLUE}/android_native_app_glue.c)
target_include_directories(native_app_glue PUBLIC ${ANDROID_NATIVE_APP_GLUE})

add_library(pvz_native SHARED
    native-lib.cpp
    AndroidPakArchive.cpp
    AndroidPakFile.cpp
    AndroidPngImage.cpp
    AndroidResourceManifest.cpp
    AndroidResourceCatalog.cpp
    AndroidTextureCache.cpp
    GlesSpriteRenderer.cpp
)
target_compile_features(pvz_native PRIVATE cxx_std_17)
target_compile_options(pvz_native PRIVATE -Wall -Wextra -Wpedantic)
target_link_libraries(pvz_native PRIVATE native_app_glue android log EGL GLESv2 jnigraphics)

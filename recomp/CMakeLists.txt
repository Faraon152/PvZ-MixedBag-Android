cmake_minimum_required(VERSION 3.16)
project(pvz_mixedbag_recomp LANGUAGES C)

set(CMAKE_C_STANDARD 11)
set(CMAKE_C_STANDARD_REQUIRED ON)

add_library(recomp_core STATIC
    runtime/recomp_runtime.c
    runtime/recomp_win32_shims.c
    runtime/recomp_gfx_shim.c
    runtime/recomp_audio_shim.c
    runtime/recomp_pe_loader.c
    runtime/recomp_fs_reg_shim.c
    runtime/recomp_platform_android.c
    runtime/recomp_mem_shims.c
    runtime/recomp_import_dispatch.c
)

target_include_directories(recomp_core PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/runtime
)

target_compile_options(recomp_core PRIVATE -Wall -Wextra -Werror)

if(ANDROID)
    add_library(recomp_jni SHARED
        android/recomp_jni.c
    )
    target_link_libraries(recomp_jni PRIVATE recomp_core log)
    target_compile_options(recomp_jni PRIVATE -Wall -Wextra -Werror)
endif()

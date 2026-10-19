cmake_minimum_required(VERSION 3.20)
project(SRW3_UI_Native_Prototype LANGUAGES C CXX)
set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../../upstream/psxrecomp-53a057f548cd1f93f1b4d8300caaeded72f4160d" CACHE PATH "Pinned framework")
# Use the approved Debian decoder, without fetching another source revision.
add_library(psx_texture_image_decode STATIC "${PSXRECOMP_ROOT}/runtime/src/texture_image_decode.cpp")
target_include_directories(psx_texture_image_decode PUBLIC "${PSXRECOMP_ROOT}/runtime/include")
target_compile_features(psx_texture_image_decode PUBLIC cxx_std_17)
target_link_libraries(psx_texture_image_decode PUBLIC webpdecoder)
set_property(TARGET psx_texture_image_decode PROPERTY PSX_WEBP_INCLUDE_DIR "$ENV{PSX_SYSROOT}/usr/include")
include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")
psxrecomp_add_game_runtime(SRW3_UI_Native_Prototype
 PRELOADED_MODS_DIR "NONE"
 WINDOW_TITLE "SRW3 UI private recovery"
 DEFAULT_GAME_CONFIG_PATH "game.toml"
 MAX_PLAYERS 1
 GEN_MARKER "generated/SLPS_025.30_dispatch.c"
 GEN_FULL_GLOB "generated/SLPS_025.30_full_*.c")
target_link_libraries(SRW3_UI_Native_Prototype PRIVATE webp)

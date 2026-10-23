cmake_minimum_required(VERSION 3.20)
project(SRW3_UI_Native_Prototype LANGUAGES C CXX)
get_filename_component(SRW_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/../.." ABSOLUTE)
set(PSXRECOMP_ROOT "${SRW_ROOT}/private/psxrecomp-software" CACHE PATH "Verified software-only framework")
if(NOT CMAKE_SYSTEM_PROCESSOR MATCHES "^(x86_64|AMD64)$")
 message(FATAL_ERROR "This isolated target requires x86-64")
endif()
add_library(psx_texture_image_decode STATIC "${PSXRECOMP_ROOT}/runtime/src/texture_image_decode.cpp")
target_include_directories(psx_texture_image_decode PUBLIC "${PSXRECOMP_ROOT}/runtime/include")
target_compile_features(psx_texture_image_decode PUBLIC cxx_std_17)
target_link_libraries(psx_texture_image_decode PUBLIC webpdecoder)
set_property(TARGET psx_texture_image_decode PROPERTY PSX_WEBP_INCLUDE_DIR "$ENV{PSX_SYSROOT}/usr/include")
include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")
psxrecomp_add_game_runtime(SRW3_UI_Native_Prototype
 PRELOADED_MODS_DIR "NONE" WINDOW_TITLE "SRW3 x86 v4 recovered private candidate"
 DEFAULT_GAME_CONFIG_PATH "game.toml" MAX_PLAYERS 1
 GEN_MARKER "generated/SLPS_025.30_dispatch.c"
 GEN_FULL_GLOB "generated/SLPS_025.30_full_*.c")
target_link_libraries(SRW3_UI_Native_Prototype PRIVATE webp)
include("${CMAKE_CURRENT_SOURCE_DIR}/native-target.cmake")


set_target_properties(SRW3_UI_Native_Prototype PROPERTIES OUTPUT_NAME SRW3_UI_x86_v4_recovered_candidate)

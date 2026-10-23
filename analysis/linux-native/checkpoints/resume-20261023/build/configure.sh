#!/usr/bin/env bash
# Separate target; configure only after source graph review.
set -euo pipefail
cd "$(dirname "$0")/../.."
root="$PWD"
sysroot="$root/private/recovered-host-tools/sysroot"
export PSX_SYSROOT="$sysroot"
export PATH="$sysroot/usr/bin:$PATH"
export LD_LIBRARY_PATH="$sysroot/usr/lib/x86_64-linux-gnu"
export LIBRARY_PATH="$sysroot/usr/lib/x86_64-linux-gnu"
export CPATH="$sysroot/usr/include:$sysroot/usr/include/x86_64-linux-gnu"
export PKG_CONFIG_PATH="$sysroot/usr/lib/x86_64-linux-gnu/pkgconfig:$sysroot/usr/share/pkgconfig"
export PKG_CONFIG_SYSROOT_DIR="$sysroot"
export CMAKE_PREFIX_PATH="$sysroot/usr"
test ! -e build/runtime-v4-fresh
cmake -S private/project-x86-v4 -B build/runtime-v4-fresh -G Ninja \
 -DCMAKE_BUILD_TYPE=Release -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
 -DCMAKE_C_FLAGS_RELEASE="-O2 -DNDEBUG" -DCMAKE_CXX_FLAGS_RELEASE="-O2 -DNDEBUG" \
 -DPSX_SDL_BACKEND=SDL2 -DPSX_ENABLE_OPENGL=OFF -DPSX_RECOMP_UI=OFF \
 -DPSX_OPENXR=OFF -DPSX_ENABLE_VULKAN=OFF -DPSX_NETPLAY=OFF -DPSX_REWIND=OFF \
 -DPSX_DEBUG_TOOLS=ON -DPSX_EXECUTION_PROFILE=ENHANCED \
 -DCMAKE_INTERPROCEDURAL_OPTIMIZATION=OFF -DPSXRECOMP_BIOS_STEMS=OpenBIOS \
 -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
 -DFETCHCONTENT_SOURCE_DIR_PSX_LIBCHDR="$root/private/recovered-runtime-deps/libchdr-6cde5348eb118da3baf94f75a69577a005a484fd"

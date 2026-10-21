#!/bin/sh
set -eu
BASE=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
SRW_BUILD_ROOT=$BASE
. "$BASE/public/arm-abi-build/build-env.sh"
cmake -S "$BASE/private/project-bullseye" -B "$BASE/private/project-bullseye/build" -G Ninja \
 -DCMAKE_TOOLCHAIN_FILE="$BASE/public/arm-abi-build/aarch64-bullseye-toolchain.cmake" \
 -DPSXRECOMP_ROOT="$BASE/private/psxrecomp-bullseye" -DPSX_DEPS_OFFLINE=ON \
 -DPSX_RECOMP_UI=OFF -DPSX_NETPLAY=OFF -DPSX_REWIND=OFF -DPSX_OPENXR=OFF \
 -DPSX_ENABLE_OPENGL=OFF -DPSX_ENABLE_VULKAN=OFF \
 -DCMAKE_DISABLE_FIND_PACKAGE_OpenSSL=TRUE \
 -DPSX_SDL_BACKEND=SDL2 -DCMAKE_BUILD_TYPE=Debug -DCMAKE_EXPORT_COMPILE_COMMANDS=ON


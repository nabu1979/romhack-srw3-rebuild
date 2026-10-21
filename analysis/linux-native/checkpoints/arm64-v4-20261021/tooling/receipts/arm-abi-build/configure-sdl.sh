#!/bin/sh
set -eu
BASE=$(CDPATH= cd -- "$(dirname -- "$0")/../.." && pwd)
SRW_BUILD_ROOT=$BASE
. "$BASE/public/arm-abi-build/build-env.sh"
cmake -S "$BASE/private/bullseye-sdl-src" -B "$BASE/private/bullseye-sdl-build" -G Ninja \
 -DCMAKE_TOOLCHAIN_FILE="$BASE/public/arm-abi-build/aarch64-bullseye-toolchain.cmake" \
 -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_INSTALL_LIBDIR=lib/aarch64-linux-gnu \
 -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
 -DSDL_SHARED=ON -DSDL_STATIC=OFF -DSDL_TEST=OFF -DSDL_TESTS=OFF \
 -DSDL_KMSDRM=ON -DSDL_KMSDRM_SHARED=ON -DSDL_OPENGLES=ON \
 -DSDL_ALSA=ON -DSDL_ALSA_SHARED=ON -DSDL_PULSEAUDIO=ON -DSDL_X11=ON \
 -DSDL_WAYLAND=OFF -DSDL_PIPEWIRE=OFF


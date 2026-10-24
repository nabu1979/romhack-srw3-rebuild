#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
[ -f RESTORED.json ]
source env-current.sh
[ ! -e sdl-src ]
dpkg-source --no-check -x downloads/sdl/libsdl2_2.32.4+dfsg-1.dsc sdl-src
cmake -S sdl-src -B sdl-build -G Ninja -DCMAKE_TOOLCHAIN_FILE="$ARM_ROOT/toolchain.cmake" -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_INSTALL_LIBDIR=lib/aarch64-linux-gnu -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DSDL_SHARED=ON -DSDL_STATIC=OFF -DSDL_TEST=OFF -DSDL_TESTS=OFF -DSDL_KMSDRM=ON -DSDL_KMSDRM_SHARED=ON -DSDL_OPENGLES=ON -DSDL_ALSA=ON -DSDL_ALSA_SHARED=ON -DSDL_PULSEAUDIO=ON -DSDL_X11=ON -DSDL_WAYLAND=OFF -DSDL_PIPEWIRE=OFF
cmake --build sdl-build --parallel 2
DESTDIR="$ARM_ROOT/sdl-install" cmake --install sdl-build

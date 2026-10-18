#!/bin/sh
# Debian-only cross-link experiment, not a PortMaster release build.
set -eu
BASE=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export PATH="$BASE/sysroot/usr/bin:$PATH"
export LD_LIBRARY_PATH="$BASE/private/aarch64-toolchain-root/usr/lib/x86_64-linux-gnu:$BASE/sysroot/usr/lib/x86_64-linux-gnu"
export PKG_CONFIG_LIBDIR="$BASE/private/aarch64-runtime-root/usr/lib/aarch64-linux-gnu/pkgconfig:$BASE/private/aarch64-runtime-root/usr/share/pkgconfig"
export PKG_CONFIG_SYSROOT_DIR="$BASE/private/aarch64-runtime-root"
cmake -S "$BASE/private/project-aarch64" -B "$BASE/private/project-aarch64/build" -G Ninja \
  -DCMAKE_TOOLCHAIN_FILE="$BASE/public/aarch64-debian-toolchain.cmake" \
  -DCMAKE_EXE_LINKER_FLAGS="-L$BASE/private/aarch64-runtime-root/usr/lib/aarch64-linux-gnu -Wl,-rpath-link,$BASE/private/aarch64-runtime-root/usr/lib/aarch64-linux-gnu" \
  -DPSXRECOMP_ROOT="$BASE/psxrecomp" -DPSX_DEPS_OFFLINE=ON \
  -DPSX_RECOMP_UI=OFF -DPSX_NETPLAY=OFF -DPSX_REWIND=OFF -DPSX_OPENXR=OFF \
  -DPSX_ENABLE_OPENGL=OFF -DPSX_ENABLE_VULKAN=OFF \
  -DPSX_SDL_BACKEND=SDL2 -DCMAKE_BUILD_TYPE=Debug -DCMAKE_EXPORT_COMPILE_COMMANDS=ON

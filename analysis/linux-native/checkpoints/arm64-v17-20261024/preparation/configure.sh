#!/bin/bash
set -euo pipefail
R="$(cd -- "$(dirname -- "$0")/../.." && pwd)"
. "$R/private/arm64-v4-tooling/env-current.sh"
P="$R/private/project-arm64-v17"
B="$R/build/arm64-v17"
[[ -f "$P/PREPARATION.json" && ! -e "$B" ]] || { echo 'Prepared project and fresh build directory required' >&2; exit 1; }
cmake -S "$P" -B "$B" -G Ninja \
 -DCMAKE_TOOLCHAIN_FILE="$R/private/arm64-v4-tooling/toolchain.cmake" \
 -DCMAKE_BUILD_TYPE=Release -DCMAKE_EXPORT_COMPILE_COMMANDS=ON \
 -DCMAKE_C_FLAGS_RELEASE='-O2 -DNDEBUG' -DCMAKE_CXX_FLAGS_RELEASE='-O2 -DNDEBUG' \
 -DCMAKE_DISABLE_FIND_PACKAGE_OpenSSL=TRUE \
 -DPSX_SDL_BACKEND=SDL2 -DPSX_EXECUTION_PROFILE=ENHANCED \
 -DPSX_ENABLE_OPENGL=OFF -DPSX_ENABLE_VULKAN=OFF -DPSX_OPENXR=OFF \
 -DPSX_RECOMP_UI=OFF -DPSX_NETPLAY=OFF -DPSX_REWIND=OFF \
 -DPSX_DEBUG_TOOLS=ON -DPSX_RUNTIME_IPO=OFF -DPSX_PGXP_VARIANT=OFF \
 -DPSXRECOMP_BIOS_STEMS=OpenBIOS -DPSX_DEPS_OFFLINE=ON \
 -DFETCHCONTENT_FULLY_DISCONNECTED=ON \
 -DFETCHCONTENT_SOURCE_DIR_PSX_LIBCHDR="$R/private/recovered-runtime-deps/libchdr-6cde5348eb118da3baf94f75a69577a005a484fd"
python "$R/private/arm64-v17-preparation/audit_compile.py"

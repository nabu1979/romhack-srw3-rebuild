#!/bin/bash
set -euo pipefail
R=${SRW_ROOT:?verified recovered workspace root}
NDK=${ANDROID_NDK_ROOT:?explicit approved Android NDK root}
: "${ANDROID_PLATFORM:?explicit agreed Android API level}"
: "${SRW_WEBP_SOURCE:?verified pinned libwebp source}"
[[ -f "$NDK/build/cmake/android.toolchain.cmake" && -f "$R/private/android-baseline/PREPARATION.json" ]]
[[ ! -e "$R/build/android-baseline" ]] || { echo 'Fresh Android build directory required' >&2; exit 1; }
unset PSX_SYSROOT PKG_CONFIG_PATH PKG_CONFIG_LIBDIR PKG_CONFIG_SYSROOT_DIR CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH LIBRARY_PATH
cmake -S "$R/public/android-baseline/native" -B "$R/build/android-baseline" -G Ninja \
 -DCMAKE_TOOLCHAIN_FILE="$NDK/build/cmake/android.toolchain.cmake" \
 -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM="$ANDROID_PLATFORM" -DANDROID_STL=c++_shared \
 -DCMAKE_BUILD_TYPE=Release -DCMAKE_C_FLAGS_RELEASE='-O2 -DNDEBUG' -DCMAKE_CXX_FLAGS_RELEASE='-O2 -DNDEBUG' \
 -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DCMAKE_DISABLE_FIND_PACKAGE_OpenSSL=TRUE \
 -DSRW_ROOT="$R" -DSRW_ANDROID_PRIVATE="$R/private/android-baseline" \
 -DSRW_SDL_SOURCE="$R/private/arm64-v4-tooling/sdl-src" -DSRW_WEBP_SOURCE="$SRW_WEBP_SOURCE" \
 -DSRW_CHDR_SOURCE="$R/private/recovered-runtime-deps/libchdr-6cde5348eb118da3baf94f75a69577a005a484fd"

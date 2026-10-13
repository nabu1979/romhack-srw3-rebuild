#!/bin/bash
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "$0")" && pwd)
export PKG_CONFIG_SYSROOT_DIR="$ROOT/dependencies/sysroot"
export PKG_CONFIG_PATH="$PKG_CONFIG_SYSROOT_DIR/usr/lib/x86_64-linux-gnu/pkgconfig:$PKG_CONFIG_SYSROOT_DIR/usr/share/pkgconfig"
export SOURCE_DATE_EPOCH=1791706499
export LC_ALL=C
if [[ $# -eq 0 ]]; then set -- control getter; fi
for FLAVOR in "$@"; do
    if [[ $FLAVOR == control ]]; then SRC="$ROOT/upstream"; else SRC="$ROOT/getter-source"; fi
    map="-ffile-prefix-map=$SRC=/pcsx-redux -fdebug-prefix-map=$SRC=/pcsx-redux"
    extra=()
    suffix=""
    if [[ ${MODE:-build} == plan ]]; then extra=(-n); suffix="-dry-run"; fi
    make -C "$SRC" "${extra[@]}" -j2 all CC=gcc CXX=g++ BUILD=Release \
        CFLAGS="$map" CXXFLAGS="-std=c++2b $map" LUAJIT_CFLAGS="-ffile-prefix-map=$SRC=/pcsx-redux" \
        LDFLAGS_Release="-Wl,-rpath,$PKG_CONFIG_SYSROOT_DIR/usr/lib/x86_64-linux-gnu" \
        > "$ROOT/logs/build-$FLAVOR$suffix.log" 2>&1
    if [[ ${MODE:-build} == plan ]]; then continue; fi
    mkdir -p "$ROOT/binaries"
    cp "$SRC/pcsx-redux" "$ROOT/binaries/pcsx-redux-$FLAVOR"
    sha256sum "$ROOT/binaries/pcsx-redux-$FLAVOR" | tee "$ROOT/logs/sha256-$FLAVOR.txt"
done

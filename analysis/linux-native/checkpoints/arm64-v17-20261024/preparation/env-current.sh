#!/bin/bash
ARM_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd -- "$ARM_ROOT/../.." && pwd)"
export PATH="$PROJECT_ROOT/private/recovered-host-tools/sysroot/usr/bin:$ARM_ROOT/toolchain/usr/bin:$PATH"
export LD_LIBRARY_PATH="$ARM_ROOT/host-libs:$PROJECT_ROOT/private/recovered-host-tools/sysroot/usr/lib/x86_64-linux-gnu"
export PKG_CONFIG_LIBDIR="$ARM_ROOT/target/usr/lib/aarch64-linux-gnu/pkgconfig:$ARM_ROOT/target/usr/share/pkgconfig"
export PKG_CONFIG_SYSROOT_DIR="$ARM_ROOT/target"
export PSX_SYSROOT="$ARM_ROOT/target"
unset PKG_CONFIG_PATH CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH LIBRARY_PATH

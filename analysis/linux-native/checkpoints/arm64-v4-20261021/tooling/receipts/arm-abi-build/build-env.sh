#!/bin/sh
# Source this file from the experiment's root directory, or set SRW_BUILD_ROOT.
SRW_BUILD_ROOT=${SRW_BUILD_ROOT:-$(pwd)}
export PATH="$SRW_BUILD_ROOT/sysroot/usr/bin:$SRW_BUILD_ROOT/private/bullseye-toolchain-root/usr/bin:$PATH"
# Host cmake dependencies only. Never put old or target glibc on the host path.
export LD_LIBRARY_PATH="$SRW_BUILD_ROOT/private/bullseye-host-libs:$SRW_BUILD_ROOT/sysroot/usr/lib/x86_64-linux-gnu"
export PKG_CONFIG_LIBDIR="$SRW_BUILD_ROOT/private/bullseye-target-root/usr/lib/aarch64-linux-gnu/pkgconfig:$SRW_BUILD_ROOT/private/bullseye-target-root/usr/share/pkgconfig"
export PKG_CONFIG_SYSROOT_DIR="$SRW_BUILD_ROOT/private/bullseye-target-root"
unset PKG_CONFIG_PATH CPATH C_INCLUDE_PATH CPLUS_INCLUDE_PATH LIBRARY_PATH


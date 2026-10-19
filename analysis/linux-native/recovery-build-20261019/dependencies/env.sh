# Project-local Debian 13 development tools; source this file from bash.
# The host compiler and baseline C library remain in use.
export PSX_DEPENDENCIES_ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
export PSX_SYSROOT="$PSX_DEPENDENCIES_ROOT/sysroot"
export PATH="$PSX_SYSROOT/usr/bin:$PSX_SYSROOT/usr/games:$PATH"
export LD_LIBRARY_PATH="$PSX_SYSROOT/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export LIBRARY_PATH="$PSX_SYSROOT/usr/lib/x86_64-linux-gnu${LIBRARY_PATH:+:$LIBRARY_PATH}"
export CPATH="$PSX_SYSROOT/usr/include:$PSX_SYSROOT/usr/include/x86_64-linux-gnu${CPATH:+:$CPATH}"
export PKG_CONFIG_PATH="$PSX_SYSROOT/usr/lib/x86_64-linux-gnu/pkgconfig:$PSX_SYSROOT/usr/share/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
export PKG_CONFIG_SYSROOT_DIR="$PSX_SYSROOT"
export CMAKE_PREFIX_PATH="$PSX_SYSROOT/usr${CMAKE_PREFIX_PATH:+:$CMAKE_PREFIX_PATH}"

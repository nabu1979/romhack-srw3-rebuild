# Project-local official Debian 13 build dependencies

This directory provides extracted Debian packages for the approved psxrecomp
53a057f build. No system installation, root configuration, package maintainer
scripts, or system package database changes were used.

## Use

From the project workspace, in bash:

```sh
source dependencies/env.sh
cmake --version
ninja --version
chdman help
```

The environment prepends the local executables and library/header paths and
sets `PKG_CONFIG_SYSROOT_DIR` and `CMAKE_PREFIX_PATH` for the local sysroot.
It intentionally does not set `CMAKE_SYSROOT`: the host Debian 13 compiler,
standard headers, libc, and already-installed baseline dependencies are used.
For the psxrecomp runtime select the explicit supported SDL2 backend with
`-DPSX_SDL_BACKEND=SDL2`.

## Provenance and integrity

Downloaded only from `https://deb.debian.org/debian/` on 2026-10-19.

- `downloads/InRelease` was verified by the host `/usr/bin/sqv` using the
  host `/usr/share/keyrings/debian-archive-keyring.pgp`.
- Authenticated content is retained at `downloads/Release.verified`.
- `downloads/Packages.xz` SHA256 was checked against the signed Release:
  `7778d3e3f303b7ddb8ce0fe7c8d57473a076c6bf2e8f241f75421d2396352498`.
- Every downloaded `.deb` was checked for byte length and SHA256 against that
  authenticated package index before `dpkg-deb -x` extracted it.
- Exact versions, Debian pool paths, byte lengths, and hashes for all 25
  packages are recorded in `package-manifest.json`.
- `fetch_debian_packages.py` can extract additional explicitly selected
  packages from that same authenticated index if required.

## Verified tools and headers

- CMake 3.31.6
- Ninja 1.12.1
- chdman 0.276 from `mame-tools`
- SDL2 2.32.4
- GL / GLX / EGL / OpenGL development files 1.7.0
- WebP development files 1.5.0
- CMake runtime dependencies librhash and libuv
- Additional matching runtime libraries needed by the selected development
  files and chdman are provided locally; remaining standard dependencies
  resolve from the host Debian 13 environment.

## Checks completed

- `cmake --version`, `ninja --version`, `chdman help` succeeded.
- `ldd` reported no unresolved dependencies for CMake or chdman.
- `test_headers.c` compiled, linked SDL2/GL/WebP, and ran successfully.
- `cmake-smoke` configured with Ninja, found SDL2, WebP, OpenGL and host ZLIB,
  compiled and linked its test executable, and ran successfully.

This is a minimal development overlay, not a complete standalone Debian
root filesystem. The smoke checks do not establish that all optional
psxrecomp backends or optional tools have their dependencies available.

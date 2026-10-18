# Compile/link experiment with Debian official target packages.
# Not a qualified PortMaster distribution sysroot.
get_filename_component(SRW_BUILD_ROOT "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)
set(CMAKE_C_COMPILER "${SRW_BUILD_ROOT}/private/aarch64-toolchain-root/usr/bin/aarch64-linux-gnu-gcc-14")
set(CMAKE_CXX_COMPILER "${SRW_BUILD_ROOT}/private/aarch64-toolchain-root/usr/bin/aarch64-linux-gnu-g++-14")
set(CMAKE_SYSROOT "${SRW_BUILD_ROOT}/private/aarch64-runtime-root")
set(CMAKE_FIND_ROOT_PATH "${SRW_BUILD_ROOT}/private/aarch64-runtime-root" "${SRW_BUILD_ROOT}/private/aarch64-toolchain-root")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
set(CMAKE_EXE_LINKER_FLAGS_INIT "-Wl,-rpath-link,${SRW_BUILD_ROOT}/private/aarch64-runtime-root/usr/lib/aarch64-linux-gnu")

# Private ABI experiment. Not a qualified PortMaster sysroot or OS distribution.
get_filename_component(SRW_BUILD_ROOT "${CMAKE_CURRENT_LIST_DIR}/../.." ABSOLUTE)
set(CMAKE_SYSTEM_NAME Linux)
set(CMAKE_SYSTEM_PROCESSOR aarch64)
set(_tc "${SRW_BUILD_ROOT}/private/bullseye-toolchain-root")
set(_target "${SRW_BUILD_ROOT}/private/bullseye-target-root")
set(CMAKE_C_COMPILER "${_tc}/usr/bin/aarch64-linux-gnu-gcc-10")
set(CMAKE_CXX_COMPILER "${_tc}/usr/bin/aarch64-linux-gnu-g++-10")
set(CMAKE_SYSROOT "${_target}")
set(CMAKE_FIND_ROOT_PATH "${_target}")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
# Prefer the native target libc headers/startup/runtime while retaining GCC10's
# matching builtins and C++ headers. Explicit paths prevent host header leakage.
set(_c_headers "-nostdinc -isystem ${_tc}/usr/lib/gcc-cross/aarch64-linux-gnu/10/include -isystem ${_target}/usr/include/aarch64-linux-gnu -isystem ${_target}/usr/include")
set(_cxx_headers "-nostdinc++ -isystem ${_tc}/usr/aarch64-linux-gnu/include/c++/10 -isystem ${_tc}/usr/aarch64-linux-gnu/include/c++/10/aarch64-linux-gnu -isystem ${_tc}/usr/aarch64-linux-gnu/include/c++/10/backward")
set(CMAKE_C_FLAGS_INIT "-B${_target}/usr/lib/aarch64-linux-gnu/ ${_c_headers}")
set(CMAKE_CXX_FLAGS_INIT "-B${_target}/usr/lib/aarch64-linux-gnu/ ${_cxx_headers} ${_c_headers}")
set(_link_flags "-L${_target}/usr/lib/aarch64-linux-gnu -L${_target}/lib/aarch64-linux-gnu -Wl,-rpath-link,${_target}/usr/lib/aarch64-linux-gnu -Wl,-rpath-link,${_target}/lib/aarch64-linux-gnu")
set(CMAKE_EXE_LINKER_FLAGS_INIT "${_link_flags}")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "${_link_flags}")


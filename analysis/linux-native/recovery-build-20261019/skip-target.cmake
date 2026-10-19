# Append after constructing the baseline target, only after baseline acceptance.
# New authored private recipe. No additional third-party license grant.
set(SRW_RECOVERED "${CMAKE_CURRENT_SOURCE_DIR}/../skip-recovery-v1")
if(NOT EXISTS "${SRW_RECOVERED}/manifest.json")
  message(FATAL_ERROR "Prepare and verify recovery-v1 first")
endif()
get_target_property(_srw_sources SRW3_UI_Native_Prototype SOURCES)
list(FILTER _srw_sources EXCLUDE REGEX "/runtime/src/(main\\.cpp|debug_server\\.c)$")
list(FILTER _srw_sources EXCLUDE REGEX "/generated/SLPS_025\\.30_full_(115|122|123|137|158)\\.c$")
set_property(TARGET SRW3_UI_Native_Prototype PROPERTY SOURCES "${_srw_sources}")
set(_srw_additions
 "${SRW_RECOVERED}/runtime/main.cpp"
 "${SRW_RECOVERED}/runtime/debug_server.c"
 "${SRW_RECOVERED}/runtime/srw_visual_skip_scope.cpp"
 "${SRW_RECOVERED}/game/srw_visual_title_decoder.cpp"
 "${SRW_RECOVERED}/game/srw_visual_runtime_bridge.cpp")
foreach(_shard 115 122 123 137 158)
 list(APPEND _srw_additions "${SRW_RECOVERED}/game/SLPS_025.30_full_${_shard}.c")
endforeach()
set_source_files_properties(${_srw_additions} PROPERTIES
 INCLUDE_DIRECTORIES "${SRW_RECOVERED}/runtime;${SRW_RECOVERED}/game;${PSXRECOMP_ROOT}/runtime/src;${CMAKE_CURRENT_SOURCE_DIR}/generated")
# The retained software portability main supports both branches. This baseline
# currently links GL, but runs the software renderer and advertises only actual
# active host capabilities. This does not enable unsupported rendering paths.
set_source_files_properties("${SRW_RECOVERED}/runtime/main.cpp" PROPERTIES
 COMPILE_DEFINITIONS "PSX_ENABLE_OPENGL=1")
target_sources(SRW3_UI_Native_Prototype PRIVATE ${_srw_additions})

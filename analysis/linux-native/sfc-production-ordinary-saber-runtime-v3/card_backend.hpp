#pragma once
// Private prototype additions; no new license grant.
struct CPUState;
namespace srw3::production_card_native {
enum class BackendError {none,cpu,mode,snapshot,overlay,forced_interpreter,native_ranges,memory};
const char* error_name(BackendError) noexcept;
// Read-only platform checks. Caller owns the one serialized host callback;
// card core then checks exact BOOT source before any card lease/effects.
BackendError validate_backend(const CPUState*) noexcept;
BackendError validate_battle_backend(const CPUState*) noexcept;
BackendError validate_selection_backend(const CPUState*) noexcept;
unsigned char* memory_bytes() noexcept;
unsigned memory_size() noexcept;
}

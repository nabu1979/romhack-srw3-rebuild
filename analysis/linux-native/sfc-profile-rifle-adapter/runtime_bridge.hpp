#pragma once
#include "../sfc-profile-session/profile_session.hpp"
// Internal integration API; serialized emulator thread only. Lifetime is
// borrowed, never moved or reconstructed by the card bridge.
extern "C" void srw_sfc_profile_test_bootstrap(void) noexcept;
extern "C" srw3::profile_session::Lifetime* srw_sfc_profile_lifetime(void) noexcept;
// Only under the current card lease; one idempotent acknowledgement per serial.
// Clears progress-derived rifle state/receipt, preserving Session and sources.
extern "C" int srw_sfc_profile_invalidate_progress(void) noexcept;

struct CPUState;
// Shared existing backend proof; card-specific source/lineage remains separate.
extern "C" int srw_sfc_profile_validate_backend(CPUState*) noexcept;

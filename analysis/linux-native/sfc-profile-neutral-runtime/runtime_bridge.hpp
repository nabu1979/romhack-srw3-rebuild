#pragma once
#include "host_contract.hpp"
// Sole neutral v2 owner. Borrowing never initializes/replaces/resets the ring.
extern "C" void srw_sfc_profile_test_bootstrap(void) noexcept;
extern "C" srw3::profile_session::Lifetime* srw_sfc_profile_lifetime(void) noexcept;
struct CPUState;
extern "C" int srw_sfc_profile_validate_backend(CPUState*) noexcept;
extern "C" int srw_sfc_profile_invalidate_progress(void) noexcept;
// Card and battle callbacks share CallbackScope. Internal exports borrow only
// the same thread's scope. Neither export authorizes a new top-level callback.

#pragma once
// Private prototype additions; no new license grant.
#include <cstddef>
struct CPUState;
extern "C" {
int srw_sfc_card_before(CPUState*) noexcept;
int srw_sfc_card_after(CPUState*) noexcept;
void srw_sfc_production_prepare_and_start(void) noexcept;
void srw_sfc_production_before_guest_reset(void) noexcept;
void srw_sfc_profile_test_bootstrap(void) noexcept;
void srw_sfc_rifle_restore_request(void) noexcept;
void srw_sfc_rifle_restore_buffer_begin(void) noexcept;
void srw_sfc_rifle_restore_buffer_applied(const unsigned char*,std::size_t,CPUState*) noexcept;
void srw_sfc_rifle_restore_commit(CPUState*) noexcept;
void srw_sfc_rifle_restore_abort(void) noexcept;
void srw_sfc_rifle_reset(void) noexcept;
int srw_sfc_rifle_admit(CPUState*) noexcept;
int srw_sfc_rifle_evasion(CPUState*) noexcept;
int srw_sfc_rifle_barrier(CPUState*) noexcept;
int srw_sfc_rifle_publish(CPUState*) noexcept;
int srw_sfc_rifle_producer_finish(CPUState*,unsigned) noexcept;
int srw_sfc_rifle_commit_enter(CPUState*) noexcept;
int srw_sfc_rifle_commit_finish(CPUState*,unsigned) noexcept;
int srw_sfc_rifle_original_decision(CPUState*,unsigned) noexcept;
int srw_sfc_rifle_cleanup_scan_enter(CPUState*) noexcept;
int srw_sfc_rifle_cleanup_scan_finish(CPUState*,unsigned) noexcept;
int srw_sfc_rifle_cleanup_pop_enter(CPUState*) noexcept;
int srw_sfc_rifle_cleanup_pop_finish(CPUState*,unsigned) noexcept;
int srw_sfc_rifle_vm_decode_finish(CPUState*) noexcept;
#ifdef SRW_SFC_CARD_RUNTIME_TEST
void srw_sfc_card_test_failure(int) noexcept;
#endif
}

#ifndef SRW_VISUAL_ADMISSION_COUNTS_H
#define SRW_VISUAL_ADMISSION_COUNTS_H
#include <array>
#include <cstdint>
#include <limits>
namespace srw3::visual_game {
enum class AdmissionDecision : unsigned {
    input_begin, input_owner_reject, input_sequence_reject, publish_valid, publish_invalid,
    native_reject, vm_owner_reject, vm_reentrant_reject, vm_return_reject, confirm_entry_reject, prompt_return_exit, root_reset, prompt_open, prompt_departure,
    confirm_hook, confirm_stage_wait, confirm_owner_reject, packet_floor_wait,
    sample_wait, sample_invalid, sample_stale, request_created, route_transition_reject,
    animation_hook, animation_stage_reject, animation_route_reject,
    animation_policy_reject, host_begin_refused, count
};
constexpr std::array<const char*,static_cast<unsigned>(AdmissionDecision::count)> admission_labels{{
    "input_begin","input_owner_reject","input_sequence_reject","publish_valid","publish_invalid",
    "native_reject","vm_owner_reject","vm_reentrant_reject","vm_return_reject","confirm_entry_reject","prompt_return_exit","root_reset","prompt_open","prompt_departure",
    "confirm_hook","confirm_stage_wait","confirm_owner_reject","packet_floor_wait",
    "sample_wait","sample_invalid","sample_stale","request_created","route_transition_reject",
    "animation_hook","animation_stage_reject","animation_route_reject",
    "animation_policy_reject","host_begin_refused"
}};
struct AdmissionCounters {
    std::array<std::uint64_t,admission_labels.size()> values{};
    void add(AdmissionDecision decision) noexcept {
        const auto i=static_cast<unsigned>(decision);
        if(i<values.size()&&values[i]<std::numeric_limits<std::uint64_t>::max())++values[i];
    }
    std::uint64_t get(AdmissionDecision decision) const noexcept {
        const auto i=static_cast<unsigned>(decision);return i<values.size()?values[i]:0;
    }
};
}
#endif

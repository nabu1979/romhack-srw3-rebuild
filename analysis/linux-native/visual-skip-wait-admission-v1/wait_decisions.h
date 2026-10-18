#ifndef SRW_VISUAL_WAIT_DECISIONS_H
#define SRW_VISUAL_WAIT_DECISIONS_H
namespace srw3::visual_wait {
enum class Decision {
    invalid_observation, anchor_armed, waiting_anchor, bad_inner, inner_seen,
    inner_missing, wait_changed, cpu_unstable, quantum_invalid,
    learning, deadline_short, arithmetic_reject, ready, count
};
}
#endif

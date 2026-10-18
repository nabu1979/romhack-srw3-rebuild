#pragma once

#include <cstddef>
#include <cstdint>

namespace srw_tasks_v1 {

// Caller supplies one consistent, current, source-pinned entry view under its
// exclusive owner. The read function must be bounded, nonmutating and must not
// execute guest code, trigger callbacks, reenter, or throw. This guard cannot
// establish those properties merely by inspecting bytes.
struct Reader {
    const void* context = nullptr;
    bool (*read)(const void*, std::uint32_t, std::uint8_t*, std::size_t) = nullptr;
};

enum class Reject {
    none, unreadable, allocation_mode, task_array, private_signal,
    secondary_stream, relation, unknown_task, pending_count, pending_task,
    pending_duplicate, pending_replacement, setup_buffers, pool_identity, pool_total,
    pool_absent_count, pool_interval, pool_overlap_or_gap, palette_extent
};

struct Result {
    Reject reason = Reject::none;
    explicit operator bool() const noexcept { return reason == Reject::none; }
};

// Establishes only the fixed current task/pending/pool shape. It does NOT prove
// future writer/callback closure, arbitrary graphical resource validity, source
// contents, physical mapping/stack aliases, or full semantic-skip eligibility.
// No allocation, writes, logging, runtime dispatch or mutable static state.
Result qualify_entry(const Reader&) noexcept;

} // namespace srw_tasks_v1

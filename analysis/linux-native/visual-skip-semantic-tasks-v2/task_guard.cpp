#include "task_guard.hpp"

#include <array>

namespace srw_tasks_v1 {
namespace {
constexpr std::uint32_t kManager = 0x80153350;
constexpr std::uint32_t kAllocationMode = 0x80155800;
constexpr std::uint32_t kRecords = 0x8018201C;
constexpr std::uint32_t kCommon = 0x8015E6AC;
constexpr std::uint32_t kPool14 = 0x8017E81C;
constexpr std::uint32_t kPool2 = 0x801666AC;
constexpr std::size_t kRecordSize = 40;
constexpr std::size_t kRecordCount = 64;
constexpr std::size_t kPendingOffset = 520;
constexpr std::size_t kPendingStride = 16;
constexpr std::size_t kPendingCount = 32;

std::uint16_t u16(const std::uint8_t* p) noexcept {
    return static_cast<std::uint16_t>(static_cast<std::uint16_t>(p[0]) |
                                      (static_cast<std::uint16_t>(p[1]) << 8));
}

std::uint32_t u32(const std::uint8_t* p) noexcept {
    return static_cast<std::uint32_t>(p[0]) | (static_cast<std::uint32_t>(p[1]) << 8) |
           (static_cast<std::uint32_t>(p[2]) << 16) | (static_cast<std::uint32_t>(p[3]) << 24);
}

bool known_primary(std::size_t id, std::uint32_t primary) noexcept {
    if (primary == 0) return true;
    if (id == 5) {
        for (const auto offset : {0x509u, 0x50Du, 0x50Eu, 0x511u, 0x512u})
            if (primary == kCommon + offset) return true;
    }
    if (id == 6 || id == 7) {
        for (const auto offset : {0x272u, 0x274u, 0x276u, 0x277u})
            if (primary == kCommon + offset) return true;
    }
    return false;
}

struct Interval { std::uint32_t begin{}; std::uint32_t count{}; };

Reject pool_shape(const std::uint8_t* manager, std::size_t offset_table,
                  std::size_t count_table, std::uint32_t total,
                  std::uint32_t capacity, std::uint32_t reserved) noexcept {
    if (total < reserved || total > capacity) return Reject::pool_total;
    std::array<Interval, 32> intervals{};
    std::size_t used = 0;
    for (std::size_t id = 0; id != intervals.size(); ++id) {
        const auto begin = static_cast<std::uint32_t>(u16(manager + offset_table + 2 * id));
        const auto count = static_cast<std::uint32_t>(u16(manager + count_table + 2 * id));
        if (begin == 0xFFFF) {
            if (count != 0) return Reject::pool_absent_count;
            continue;
        }
        // Reject present zero-length slots rather than inventing a position
        // invariant for them across the original pool compactor's repair loop.
        if (count == 0 || begin < reserved || begin > total || count > total - begin)
            return Reject::pool_interval;
        intervals[used++] = {begin, count};
    }
    // Bounded insertion sort; no dynamic storage. Exact coverage implies both
    // disjointness and no unowned gap in the non-reserved used prefix.
    for (std::size_t i = 1; i < used; ++i) {
        const auto value = intervals[i];
        auto j = i;
        while (j > 0 && intervals[j - 1].begin > value.begin) {
            intervals[j] = intervals[j - 1];
            --j;
        }
        intervals[j] = value;
    }
    std::uint32_t cursor = reserved;
    for (std::size_t i = 0; i < used; ++i) {
        if (intervals[i].begin != cursor) return Reject::pool_overlap_or_gap;
        cursor += intervals[i].count;
    }
    return cursor == total ? Reject::none : Reject::pool_overlap_or_gap;
}

} // namespace

Result qualify_entry(const Reader& reader) noexcept {
    if (!reader.read) return {Reject::unreadable};
    std::array<std::uint8_t, 4> mode_bytes{};
    std::array<std::uint8_t, 1033> manager{};
    std::array<std::uint8_t, kRecordSize * kRecordCount> records{};
    if (!reader.read(reader.context, kAllocationMode, mode_bytes.data(), mode_bytes.size()) ||
        !reader.read(reader.context, kManager, manager.data(), manager.size())) return {Reject::unreadable};
    const auto mode = u32(mode_bytes.data());
    if ((mode & 0x4) == 0 || (mode & 0x20) != 0) return {Reject::allocation_mode};
    if (u16(manager.data() + 2) != kRecordCount || u32(manager.data() + 16) != kRecords)
        return {Reject::task_array};
    if (u16(manager.data() + 4) != 96 || u32(manager.data() + 20) != 0x8017373C ||
        u32(manager.data() + 24) != 0x8017283C) return {Reject::setup_buffers};
    if ((u32(manager.data() + 516) & 0x80000000u) != 0) return {Reject::private_signal};
    if (!reader.read(reader.context, kRecords, records.data(), records.size())) return {Reject::unreadable};

    std::array<bool, kRecordCount> occupied{};
    for (std::size_t id = 0; id != kRecordCount; ++id) {
        const auto* record = records.data() + id * kRecordSize;
        const auto flags = u32(record);
        const auto primary = u32(record + 16);
        const bool active = (flags & 1) != 0;
        if (u32(record + 20) != 0) return {Reject::secondary_stream};
        const bool live = active || primary != 0;
        const bool setup_task = id == 5 || id == 6 || id == 7;
        // 76/05 and 76/06 add input flag0x40 and install parents1/4.
        // F008 may toggle record flag8; its direct FA/43 read still requires
        // the exact parent even while that flag is clear. Roots1/4 cannot
        // carry flag8 here, so every admitted chain is at most one hop.
        if ((flags & 8) != 0 && !(setup_task && live)) return {Reject::relation};
        if (live && (setup_task ? record[26] != (id == 7 ? 4 : 1)
                                : record[26] >= kRecordCount)) return {Reject::relation};
        if (id == 5 || id == 6 || id == 7) {
            if (!known_primary(id, primary)) return {Reject::unknown_task};
        } else if (id == 1 || id == 4) {
            // Original 70/0B flags80/83 directly select A+40 / A+160.
            if (primary != 0) return {Reject::unknown_task};
        } else if (active || primary != 0) {
            return {Reject::unknown_task};
        }
        occupied[id] = active || primary != 0;
    }

    std::array<bool, kRecordCount> pending{};
    std::size_t queued = 0;
    for (std::size_t slot = 0; slot != kPendingCount; ++slot) {
        const auto* item = manager.data() + kPendingOffset + slot * kPendingStride;
        const auto id = item[1];
        if (id == 0xFF) continue; // The other fields are stale, not live work.
        ++queued;
        if (id != 5 && id != 6 && id != 7) return {Reject::pending_task};
        if (pending[id]) return {Reject::pending_duplicate};
        pending[id] = true;
        if (occupied[id]) return {Reject::pending_replacement};
        const auto root = kCommon + (id == 5 ? 0x509u : 0x272u);
        const auto flags = id == 5 ? 0xA053u : 0xAE51u;
        const auto relation = id == 7 ? 4 : 1;
        if (item[0] != 0 || item[2] != 0 || item[3] != relation ||
            u32(item + 4) != root ||
            (u16(item + 12) != flags && u16(item + 12) != (flags ^ 0x100u))) return {Reject::pending_task};
    }
    if (queued != manager[1032]) return {Reject::pending_count};

    if (u32(manager.data() + 28) != kPool14 || u16(manager.data() + 6) != 1024 ||
        u32(manager.data() + 32) != kPool2 || u16(manager.data() + 8) != 4096)
        return {Reject::pool_identity};
    const auto total14 = u16(manager.data() + 56);
    const auto total2 = u16(manager.data() + 58);
    auto reason = pool_shape(manager.data(), 90, 154, total14, 1024, 0);
    if (reason != Reject::none) return {reason};
    // 5B188 reserves six 16-halfword default palettes without assigning them
    // to any of the 32 resource metadata slots. Preserve this 96-word prefix.
    reason = pool_shape(manager.data(), 218, 282, total2, 4096, 96);
    if (reason != Reject::none) return {reason};
    for (std::size_t id = 8; id != 12; ++id) {
        const auto begin = u16(manager.data() + 218 + 2 * id);
        if (begin == 0xFFFF) continue; // Original resolver returns null/no write.
        if (u16(manager.data() + 282 + 2 * id) < 16) return {Reject::palette_extent};
    }
    return {};
}

} // namespace srw_tasks_v1

#pragma once
#include <cstddef>
#include <cstdint>

namespace srw_voice_v1 {

// The owner supplies one current, consistent read view. The library does not
// allocate, write guest state, log, or execute guest code.
struct Reader {
    const void* context = nullptr;
    bool (*read)(const void*, std::uint32_t, std::uint8_t*, std::size_t) = nullptr;
};

// Compare the named live byte range with the pinned original source. This must
// refer to the same read view as Reader, not just validate an address/range.
// Only actual voice records require this callback; timer-only records do not.
struct Reference {
    const void* context = nullptr;
    bool (*matches)(const void*, std::uint32_t, std::size_t) = nullptr;
};

enum class Reject {
    none, unreadable, text_stream, missing_reference, source_identity,
    voice_count, voice_id, voice_bounds, voice_selector, voice_duration,
    voice_endpoint, sdk_identity
};

struct Result {
    Reject reason = Reject::none;
    bool has_voice = false;
    explicit operator bool() const noexcept { return reason == Reject::none; }
};

// Bounded four-stream metadata qualification only. A successful result is not
// permission to install or run anything. The caller still owns the original
// entry/owner/producer/capacity/termination/callback/stack/device proofs and
// preservation of the authenticated bytes through both original lookups.
// With no future voice, no voice metadata or added SDK fields are inspected.
Result qualify(const Reader&, const Reference&) noexcept;

} // namespace srw_voice_v1

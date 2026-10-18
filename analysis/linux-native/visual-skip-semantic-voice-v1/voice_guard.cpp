#include "voice_guard.hpp"

namespace srw_voice_v1 {
namespace {
constexpr std::uint32_t Text = 0x80182A1C;
constexpr std::uint32_t Index = 0x8010C304;
constexpr std::uint32_t Rows = 0x8010C610;
constexpr std::uint32_t RowCount = 9828;

class View {
public:
    explicit View(const Reader& reader) noexcept : reader_(reader) {}
    bool good = true;
    bool bytes(std::uint32_t address, std::uint8_t* out, std::size_t size) noexcept {
        if (!good || !reader_.read || size == 0 || size > UINT32_MAX ||
            address > UINT32_MAX - static_cast<std::uint32_t>(size - 1) ||
            !reader_.read(reader_.context, address, out, size)) {
            good = false;
            return false;
        }
        return true;
    }
    std::uint32_t get(std::uint32_t address, std::size_t size) noexcept {
        std::uint8_t data[4]{};
        if (size > sizeof(data) || !bytes(address, data, size)) return 0;
        std::uint32_t value = 0;
        for (std::size_t i = 0; i < size; ++i)
            value |= std::uint32_t(data[i]) << (8 * i);
        return value;
    }
    std::uint32_t u8(std::uint32_t address) noexcept { return get(address, 1); }
    std::uint32_t u16(std::uint32_t address) noexcept { return get(address, 2); }
    std::uint32_t u32(std::uint32_t address) noexcept { return get(address, 4); }
private:
    const Reader& reader_;
};

bool ram(std::uint32_t address, std::uint32_t size) noexcept {
    return address >= 0x80000000 && address <= 0x80200000 &&
           size <= 0x80200000 - address;
}

Reject voice(View& view, const Reference& reference, std::uint32_t encoded) noexcept {
    if (!reference.matches) return Reject::missing_reference;
    if (!reference.matches(reference.context, Index, 2)) return Reject::source_identity;
    const auto count = view.u16(Index);
    if (!view.good) return Reject::unreadable;
    if (count != 387) return Reject::voice_count;
    const auto id = encoded >> 7, selector = encoded & 0x7F;
    if (id == 0 || id > count) return Reject::voice_id;

    // ID is bounded before address arithmetic. Authenticate both boundaries
    // independently and the entire group, including rows after the first match.
    const auto first_address = Index + 2 * id;
    const auto last_address = Index + 2 * (id + 1);
    if (!reference.matches(reference.context, first_address, 2) ||
        !reference.matches(reference.context, last_address, 2))
        return Reject::source_identity;
    const auto first = view.u16(first_address), last = view.u16(last_address);
    if (!view.good) return Reject::unreadable;
    if (first >= last || last > RowCount) return Reject::voice_bounds;
    const auto group_address = Rows + 5 * first;
    const auto group_size = 5 * (last - first);
    if (!reference.matches(reference.context, group_address, group_size))
        return Reject::source_identity;

    for (auto row = first; row < last; ++row) {
        std::uint8_t data[5]{};
        if (!view.bytes(Rows + 5 * row, data, sizeof(data))) return Reject::unreadable;
        if ((data[0] & 0x7F) != selector) continue;
        const std::uint32_t duration = (data[4] >> 2) +
            ((std::uint32_t(data[1]) & 0xE0) << 1) +
            ((std::uint32_t(data[0]) & 0x80) << 2);
        if (duration < 1 || duration > 512) return Reject::voice_duration;
        const std::uint32_t relative = std::uint32_t(data[2]) +
            (std::uint32_t(data[3]) << 8) + ((std::uint32_t(data[4]) & 3) << 16);
        // Source maximum endpoint is 155977, inside the 156032-sector file.
        // Both terms are bounded before addition; multiplication cannot wrap.
        if (relative > 155977 || 32 * duration > 155977 - relative)
            return Reject::voice_endpoint;
        return Reject::none; // The original consumer chooses the first match.
    }
    return Reject::voice_selector;
}

struct Word { std::uint32_t address, value; };
constexpr Word Bindings[] = {
    {0x8012590C, 0x1F801800}, {0x80125910, 0x1F801801},
    {0x80125914, 0x1F801802}, {0x80125918, 0x1F801803},
    {0x80123988, 0x1F801C00},
    {0x801255C8, 0}, {0x801255F4, 0}, {0x801255F8, 0}
};
struct Command { std::uint32_t command, ack, ready, status, parameters; };
constexpr Command Commands[] = {
    {0x01, 0, 0, 1, 0}, {0x02, 0, 0, 1, 3},
    {0x09, 1, 0, 1, 0}, {0x0B, 0, 0, 1, 0},
    {0x0C, 0, 0, 1, 0}, {0x0D, 0, 0, 1, 2},
    {0x0E, 0, 0, 1, 1}, {0x10, 0, 0, 0, 0},
    {0x15, 1, 1, 1, 0}, {0x1B, 0, 1, 1, 0}
};

Reject sdk(View& view) noexcept {
    for (const auto& binding : Bindings) {
        const auto actual = view.u32(binding.address);
        if (!view.good) return Reject::unreadable;
        if (actual != binding.value) return Reject::sdk_identity;
    }
    for (const auto& command : Commands) {
        const Word words[] = {
            {0x8012570C + 4 * command.command, command.ack},
            {0x8012578C + 4 * command.command, command.ready},
            {0x8012580C + 4 * command.command, command.status},
            {0x8012588C + 4 * command.command, command.parameters}
        };
        for (const auto& word : words) {
            const auto actual = view.u32(word.address);
            if (!view.good) return Reject::unreadable;
            if (actual != word.value) return Reject::sdk_identity;
        }
    }
    return Reject::none;
}
} // namespace

Result qualify(const Reader& reader, const Reference& reference) noexcept {
    View view(reader);
    bool has_voice = false;
    const auto fail = [&view, &has_voice](Reject reason) noexcept {
        return Result{view.good ? reason : Reject::unreadable, has_voice};
    };
    const auto config = view.u32(0x8013BD3C);
    if (!view.good || !ram(config, 163) || (config & 3)) return fail(Reject::text_stream);
    const auto config20 = view.u32(config + 20), config162 = view.u8(config + 162);
    if (!view.good) return fail(Reject::text_stream);
    for (std::uint32_t stream = 0; stream < 4; ++stream) {
        const auto base = Text + 128 * stream;
        bool terminated = false;
        for (std::uint32_t offset = 0; offset < 128;) {
            if (offset + 2 > 128) return fail(Reject::text_stream);
            const auto at = base + offset, command = view.u16(at);
            if (!view.good) return fail(Reject::text_stream);
            if (command == 0xFFFF) { terminated = true; break; }
            if (command == 0x000F) {
                if (offset + 4 > 128) return fail(Reject::text_stream);
                (void)view.u16(at + 2);
                offset += 4;
            } else if (command == 0x0010 || command == 0x0011) {
                if (offset + 10 > 128) return fail(Reject::text_stream);
                const auto speaker = view.u16(at + 2) >> 6;
                const auto encoded = view.u16(at + 4);
                (void)view.u32(at + 6);
                if (!view.good) return fail(Reject::text_stream);
                if (!(config162 & 2) && !(speaker == 303 && !(config20 & 0x80))) {
                    has_voice = true;
                    const auto reason = voice(view, reference, encoded);
                    if (reason != Reject::none) return fail(reason);
                }
                offset += 10;
            } else {
                return fail(Reject::text_stream);
            }
            if (!view.good) return fail(Reject::text_stream);
        }
        if (!terminated) return fail(Reject::text_stream);
    }
    if (has_voice) return fail(sdk(view));
    return {Reject::none, false};
}
} // namespace srw_voice_v1

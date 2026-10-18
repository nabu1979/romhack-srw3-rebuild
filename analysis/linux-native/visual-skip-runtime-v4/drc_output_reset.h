#ifndef SRW3_DRC_OUTPUT_RESET_H
#define SRW3_DRC_OUTPUT_RESET_H
#include <cmath>
#include <cstdint>
#include <cstddef>
#include <cstring>
#include <limits>

namespace srw3::visual_skip {
// Host-only bridge state. Caller holds the SDL callback lock. This does not
// call rab_free/init, allocate, change the filter/config, or touch the SPU.
template<class Bridge> bool drc_reset_valid(const Bridge& b) noexcept {
    return b.ring && b.coeffs && b.cap > 0 && b.half >= 1 &&
        (b.cfg.channels == 1 || b.cfg.channels == 2) &&
        std::isfinite(b.cfg.source_rate) && std::isfinite(b.cfg.host_rate) &&
        b.cfg.source_rate > 0.0 && b.cfg.host_rate > 0.0 &&
        static_cast<std::uint64_t>(b.cap) <=
            std::numeric_limits<std::size_t>::max() / sizeof(*b.ring) /
            static_cast<unsigned>(b.cfg.channels);
}
template<class Bridge> bool reset_drc_output(Bridge& b) noexcept {
    if (!drc_reset_valid(b)) return false;
    std::memset(b.ring, 0, static_cast<std::size_t>(b.cap) *
                static_cast<unsigned>(b.cfg.channels) * sizeof(*b.ring));
    b.in_count = 0;
    b.out_pos = static_cast<double>(b.half - 1);
    b.cur_step = b.cfg.source_rate / b.cfg.host_rate;
    b.err_lp = b.corr = b.corr_i = b.gain = 0.0;
    b.primed = 0;
    b.last_out[0] = b.last_out[1] = 0.0f;
    b.stats.last_fill_ms = b.stats.last_correction = 0.0;
    return true;
}
} // namespace srw3::visual_skip
#endif

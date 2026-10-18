// SPDX-License-Identifier: MIT
#include "reset_seed.hpp"
namespace srw3::sfc_seed {
Error initialize_reset(const Input& in, Result& out) noexcept {
    if(in.profile!=Profile::verified_hardware_reset_path) return Error::unknown_profile;
    if(in.seed_word>65535u) return Error::outside_word_domain;
    for(const auto& table:in.tables)for(auto word:table)
        if(word>65535u) return Error::outside_word_domain;
    Result next{};
    for(std::size_t row=0;row<64;++row) {
        auto value=in.seed_word;
        std::uint32_t carry=row==0?1u:0u;
        for(const auto& table:in.tables) {
            const auto sum=value+table[row]+carry;
            value=sum&65535u;carry=sum>65535u?1u:0u;
        }
        next.prepared_words[row]=static_cast<std::uint16_t>(value);
    }
    next.ring_after_warmup.words=next.prepared_words;
    next.ring_after_warmup.byte_pointer=next.prepared_words.back()&126u;
    for(unsigned i=0;i<256;++i) {
        sfc_resolution::RngDraw draw{};
        // The just-created pointer is valid and step_rng preserves that domain.
        (void)sfc_resolution::step_rng(next.ring_after_warmup,draw);
        next.seed_word_after_warmup=draw.raw_word;
    }
    next.warmup_draws=256;
    out=next;
    return Error::none;
}
}

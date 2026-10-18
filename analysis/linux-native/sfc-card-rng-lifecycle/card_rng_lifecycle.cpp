#include "card_rng_lifecycle.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <algorithm>
#include <limits>

namespace srw3::card_rng {
namespace {
constexpr std::array<std::uint8_t,8> magic{{'S','R','W','B','O','O','T','1'}};
constexpr std::array<std::uint8_t,32> source_digest{{
  0x1e,0xdf,0xef,0x0c,0x41,0x6d,0x3b,0x9a,0x10,0x4b,0xef,0x28,0xa9,0xdd,0x68,0x44,
  0x84,0x01,0x80,0x8e,0x93,0x35,0x42,0xb4,0x63,0x4e,0x7c,0x89,0x46,0xc6,0x9b,0x34}};
constexpr const char* source_hex="1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34";
void put(RecordBytes& b,std::size_t p,std::uint64_t v,unsigned n) noexcept {
    for(unsigned i=0;i<n;++i)b[p+i]=static_cast<std::uint8_t>(v>>(8*i));
}
std::uint64_t get(const std::uint8_t* b,std::size_t p,unsigned n) noexcept {
    std::uint64_t v=0;for(unsigned i=0;i<n;++i)v|=std::uint64_t(b[p+i])<<(8*i);return v;
}
std::uint32_t crc(const std::uint8_t* b,std::size_t n) noexcept {
    std::uint32_t v=0xffffffffu;
    for(std::size_t i=0;i<n;++i){v^=b[i];for(unsigned j=0;j<8;++j)v=(v>>1)^((v&1u)?0xedb88320u:0u);}
    return v^0xffffffffu;
}
Error validate(const BootRecord& r) noexcept {
    if(r.policy!=Policy::reserve_warmup_plus_one_v1)return Error::policy;
    if(!r.generation)return Error::generation;
    if(r.next_seed>65535u)return Error::seed_width;
    return Error::none;
}
}
Error authenticate_source(const std::vector<std::uint8_t>& bytes,Source& out) noexcept {
    try {
        if(bytes.size()!=1572864u||fixed_exchange::sha256(bytes)!=source_hex)return Error::source;
        Source next{};
        for(unsigned j=0;j<3;++j)for(unsigned i=0;i<64;++i){
            const std::size_t p=0x10000u+0x100u*j+2u*i;
            next.tables_[j][i]=std::uint32_t(bytes[p])|(std::uint32_t(bytes[p+1])<<8);
        }
        next.verified_=true;out=next;return Error::none;
    }catch(...){return Error::memory;}
}
Error encode_record(const BootRecord& r,RecordBytes& out) noexcept {
    const auto e=validate(r);if(e!=Error::none)return e;
    RecordBytes b{};std::copy(magic.begin(),magic.end(),b.begin());
    put(b,8,1,2);put(b,10,record_size,2);put(b,12,static_cast<std::uint32_t>(r.policy),4);
    std::copy(source_digest.begin(),source_digest.end(),b.begin()+16);
    put(b,48,r.generation,8);put(b,56,r.next_seed,2);put(b,60,crc(b.data(),60),4);
    out=b;return Error::none;
}
Error decode_record(const std::uint8_t* b,std::size_t n,BootRecord& out) noexcept {
    if(!b)return Error::null_data;
    if(n!=record_size)return Error::record_size;
    if(!std::equal(magic.begin(),magic.end(),b)||get(b,8,2)!=1||get(b,10,2)!=record_size)return Error::header;
    if(!std::equal(source_digest.begin(),source_digest.end(),b+16))return Error::source;
    if(b[58]||b[59])return Error::reserved;
    if(get(b,60,4)!=crc(b,60))return Error::checksum;
    BootRecord next{};next.policy=static_cast<Policy>(get(b,12,4));next.generation=get(b,48,8);
    next.next_seed=static_cast<std::uint32_t>(get(b,56,2));
    const auto e=validate(next);if(e!=Error::none)return e;out=next;return Error::none;
}
Error prepare_boot(const Source& source,const BootRecord* existing,std::uint32_t first_seed,PreparedBoot& out) noexcept {
    if(!source.verified_)return Error::unverified_source;
    std::uint32_t seed=first_seed;std::uint64_t generation=1;
    if(existing){
        const auto e=validate(*existing);if(e!=Error::none)return e;
        if(existing->generation==std::numeric_limits<std::uint64_t>::max())return Error::generation;
        seed=existing->next_seed;generation=existing->generation+1;
    }else if(seed>65535u)return Error::seed_width;
    sfc_seed::Input in{};in.profile=sfc_seed::Profile::verified_hardware_reset_path;
    in.seed_word=seed;in.tables=source.tables_;sfc_seed::Result result{};
    if(sfc_seed::initialize_reset(in,result)!=sfc_seed::Error::none)return Error::source;
    PreparedBoot next{};next.reservation.generation=generation;
    next.reservation.next_seed=(std::uint32_t(result.seed_word_after_warmup)+1u)&65535u;
    next.rng=result.ring_after_warmup;next.warmup_draws=result.warmup_draws;
    out=next;return Error::none;
}
Error permit_card_operation(const Session& session,CardOperation operation,bool owner_idle) noexcept {
    switch(operation){
        case CardOperation::save:case CardOperation::load:case CardOperation::cancel:
        case CardOperation::import:case CardOperation::rebind:case CardOperation::new_campaign:break;
        default:return Error::unknown_card_operation;
    }
    if(!session.started())return Error::not_started;
    if(session.rng().byte_pointer>126u||(session.rng().byte_pointer&1u))return Error::invalid_rng;
    if(!owner_idle)return Error::owner_busy;
    return Error::none;
}
} // namespace srw3::card_rng

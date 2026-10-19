#include "saber_endpoint.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <cstring>
#include <utility>

namespace srw3::ordinary_saber_endpoint_v2 {
namespace {
// Byte-for-byte ranges retained from the frozen dedicated saber bridge.
constexpr unsigned static_spans[]={
    0x21458,0x664,0x27e6c,0x644,0x2bd58,0x14d0,
    0x253dc,58,0x2b3b9,31,0x308e0,17,0x25096,62,0x29fe7,49,0x30616,17,
    0x11de2c,4,0x122770,12,0x11e4f,2,0x11ee9,0x68,
    0x11e85,0x10,0x121f4,0x44,0x173b1,1,
};
constexpr const char* mapping=
    "ordinary-manual-writer-Start-scene1-event11-three-original-nonmatch-comparisons-first-yield-slot62-row22-224-322-825-slot1-to-slot7-row9-211-170-783-slot1;SFC51-slots0/1;HP800/900;morale100;receipted-EN<=100/80-and-current-coordinates;distance1-space;unmanaged-ammo;PS1-weapon-context1/1;SFC-role0100/0;no-carrier2;nonlethal-once";
constexpr const char* cleanup_trace=
    "BOOT2c8fb04e:11E87>11EE9;95DA4>11EF0>8C2D8/8C3C8>11F50/69F18/69F48>11E8B>11E94/69F18/69F48>69D38:173B2;nonlethal-once";
model::Digest text_digest(const char* text){
    const auto hex=fixed_exchange::sha256(std::vector<std::uint8_t>(text,text+std::strlen(text)));
    const auto nib=[](char c){return unsigned(c>='a'?c-'a'+10:c-'0');};
    model::Digest value{};
    for(unsigned i=0;i<value.size();++i)
        value[i]=static_cast<std::uint8_t>((nib(hex[2*i])<<4)|nib(hex[2*i+1]));
    return value;
}
Status wrap(adapter::Status result) noexcept {
    return result?Status{}:Status{Error::adapter,result};
}

}
Status Endpoint::prepare_source(const std::vector<std::uint8_t>& rom,
                                const std::vector<std::uint8_t>& boot) noexcept {
    if(source_ready_||lifetime_.started()||gate_||consumed())return {Error::state};
    try{
        // The exact frozen verifier authenticates BOTH full inputs, their sizes,
        // table/mount/name/source metadata and arithmetic BEFORE accepting them.
        const auto source=saber_source::verify(rom,boot);
        const model::Binding binding{source.verified_source,
            text_digest(saber_source::profile_domain),text_digest(mapping),text_digest(cleanup_trace)};
        ordinary_saber_producer_v2::Source receipt_source;
        if(ordinary_saber_producer_v2::authenticate(boot,receipt_source)!=ordinary_saber_producer_v2::Error::none)return {Error::source};
        auto gate=std::make_unique<ordinary_saber_producer_v2::Gate>(lifetime_,receipt_source);
        auto retained_boot=boot;
        source_=source;binding_=binding;boot_=std::move(retained_boot);gate_=std::move(gate);source_ready_=true;
        return {};
    }catch(...){return {Error::source};}
}
Status Endpoint::verify_static(Memory memory) const noexcept {
    if(!source_ready_)return {Error::state};
    if(!memory.bytes||memory.size!=0x200000u)return {Error::memory};
    for(unsigned i=0;i<sizeof(static_spans)/sizeof(static_spans[0]);i+=2){
        const unsigned address=static_spans[i],size=static_spans[i+1];
        const std::size_t file=address-0x10000u+0x800u;
        if(address>memory.size||size>memory.size-address||file>boot_.size()||size>boot_.size()-file)
            return {Error::memory};
        if(std::memcmp(memory.bytes+address,boot_.data()+file,size)!=0)return {Error::static_source};
    }
    // Exact original copied title-scope code. This remains the documented
    // interpreter interval; mutable title-cache metadata is not pinned as code.
    constexpr unsigned copied_address=0x15dd00,copied_file=0x12cbcc,copied_size=0xf4;
    if(copied_file>boot_.size()||copied_size>boot_.size()-copied_file)return {Error::memory};
    if(std::memcmp(memory.bytes+copied_address,boot_.data()+copied_file,copied_size)!=0)
        return {Error::static_source};
    return {};
}
Status Endpoint::ready_memory(Memory memory) const noexcept {return verify_static(memory);}
ordinary_saber_producer_v2::Error Endpoint::before(Memory memory,const unsigned* g,unsigned pc,ordinary_saber_producer_v2::Notice& out) noexcept {
    if(!source_ready_||!gate_||active())return ordinary_saber_producer_v2::Error::sequence;
    return gate_->before({memory.bytes,memory.size},g,pc,out);
}
ordinary_saber_producer_v2::Error Endpoint::after(Memory memory,const unsigned* g,unsigned pc,ordinary_saber_producer_v2::Notice& out) noexcept {
    if(!source_ready_||!gate_||active())return ordinary_saber_producer_v2::Error::sequence;
    return gate_->after({memory.bytes,memory.size},g,pc,out);
}
Status Endpoint::admit(Memory memory,const unsigned* g) noexcept {
    if(!gate_||consumed())return {Error::capability};
    auto result=ready_memory(memory);if(!result)return result;
    ordinary_saber_producer_v2::ProducerReceipt receipt;
    if(gate_->prepare_producer(receipt)!=ordinary_saber_producer_v2::Error::none)return {Error::capability};
    result=wrap(adapter_.admit(memory,g,source_,binding_,*gate_,receipt));if(!result)return result;
    ordinary_saber_producer_v2::Notice ignored;gate_->invalidate(ignored);return {};
}
Status Endpoint::invalidate_progress() noexcept {
    if(!gate_)return {Error::state};
    const auto result=wrap(adapter_.invalidate_progress());if(!result)return result;
    ordinary_saber_producer_v2::Notice ignored;gate_->invalidate(ignored);return {};
}
#define SRW_SABER_TRANSITION(method) \
Status Endpoint::method(Memory memory,const unsigned* g) noexcept { \
    const auto result=ready_memory(memory);if(!result)return result; \
    return wrap(adapter_.method(memory,g)); \
}
SRW_SABER_TRANSITION(evasion)
SRW_SABER_TRANSITION(barrier)
SRW_SABER_TRANSITION(commit_enter)
SRW_SABER_TRANSITION(scan_enter)
SRW_SABER_TRANSITION(pop_enter)
SRW_SABER_TRANSITION(vm_decoded)
#undef SRW_SABER_TRANSITION
#define SRW_SABER_RETURN(method) \
Status Endpoint::method(Memory memory,const unsigned* g,unsigned ret) noexcept { \
    const auto result=ready_memory(memory);if(!result)return result; \
    return wrap(adapter_.method(memory,g,ret)); \
}
SRW_SABER_RETURN(commit_finish)
SRW_SABER_RETURN(scan_finish)
SRW_SABER_RETURN(pop_finish)
#undef SRW_SABER_RETURN
Status Endpoint::prepare_publication(Memory memory,const unsigned* g,PendingPublication& output) const noexcept {
    const auto result=ready_memory(memory);if(!result)return result;
    return wrap(adapter_.prepare_publication(memory,g,output));
}
Status Endpoint::check_pending(const PendingPublication& pending) const noexcept {
    return wrap(adapter_.check_pending(pending));
}
Status Endpoint::accept_publication(const PendingPublication& pending) noexcept {
    return wrap(adapter_.accept_publication(pending));
}
const char* error_name(Error error) noexcept {
    switch(error){
    case Error::none:return "none";
    case Error::state:return "state";
    case Error::source:return "source";
    case Error::memory:return "memory";
    case Error::static_source:return "static-source";
    case Error::capability:return "ordinary-producer-receipt";
    case Error::adapter:return "adapter";
    }
    return "unknown";
}
}

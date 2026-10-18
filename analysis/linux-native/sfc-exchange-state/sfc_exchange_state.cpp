// SPDX-License-Identifier: MIT
#include "sfc_exchange_state.hpp"
#include "../sfc-rng-wire/sfc_rng_wire.hpp"
#include <algorithm>
#include <limits>
#include <optional>

namespace srw3::sfc_exchange_state {
namespace {
bool rng_equal(const sfc_resolution::RngState& a,const sfc_resolution::RngState& b) noexcept {
    return a.words==b.words && a.byte_pointer==b.byte_pointer;
}
bool binding_equal(const Binding& a,const Binding& b) noexcept {
    return a.source==b.source && a.rules==b.rules && a.mapping==b.mapping;
}
bool nonzero(const Digest& d) noexcept { for(auto b:d)if(b)return true;return false; }
bool valid_binding(const Binding& b) noexcept { return nonzero(b.source)&&nonzero(b.rules)&&nonzero(b.mapping); }
bool pointer_ok(const sfc_resolution::RngState& r) noexcept { return r.byte_pointer<=126u && !(r.byte_pointer&1u); }
bool input_equal(const sfc_resolution::Input& a,const sfc_resolution::Input& b) noexcept {
    return a.profile==b.profile && a.neutral_evidence==b.neutral_evidence && a.status_encoding==b.status_encoding &&
      a.adjusted_hit==b.adjusted_hit && a.attacker_reaction==b.attacker_reaction && a.attacker_limit==b.attacker_limit &&
      a.defender_reaction==b.defender_reaction && a.defender_limit==b.defender_limit &&
      a.attacker_status_word==b.attacker_status_word && a.defender_status_word==b.defender_status_word &&
      a.attacker_raw_flags==b.attacker_raw_flags && a.defender_raw_flags==b.defender_raw_flags &&
      a.unsupported_effects==b.unsupported_effects;
}
bool result_equal(const sfc_resolution::Result& a,const sfc_resolution::Result& b) noexcept {
    return a.resolution_origin==b.resolution_origin && a.critical_origin==b.critical_origin &&
      a.hit==b.hit && a.natural_critical==b.natural_critical && a.heat==b.heat && a.heat_applied==b.heat_applied && a.doubled==b.doubled &&
      a.draw_count==b.draw_count && a.pointer_before==b.pointer_before && a.pointer_after==b.pointer_after &&
      a.hit_raw_word==b.hit_raw_word && a.hit_remainder==b.hit_remainder && a.delta_before_half==b.delta_before_half &&
      a.effective_delta==b.effective_delta && a.critical_threshold==b.critical_threshold &&
      a.critical_raw_word==b.critical_raw_word && a.critical_low_byte==b.critical_low_byte;
}
bool transaction_equal(const Transaction& a,const Transaction& b) noexcept {
    return equal(a.identity,b.identity)&&rng_equal(a.before,b.before)&&rng_equal(a.after,b.after)&&
      equal(a.packets[0],b.packets[0])&&equal(a.packets[1],b.packets[1]);
}
bool identity_valid(const Identity& id) noexcept {
    return id.ticket!=0u && id.entry_sp!=0u && !(id.entry_sp&3u) &&
      id.caller_ra!=0u && !(id.caller_ra&3u) && nonzero(id.raw_snapshot);
}
Error replay(const std::array<Packet,2>& packets,sfc_resolution::RngState& rng) noexcept {
    auto next=rng;
    for(const auto& packet:packets) {
        if(packet.kind==PacketKind::resolved_ordinary) {
            sfc_resolution::Result expected{};
            if(sfc_resolution::resolve_ordinary(packet.input,next,expected)!=sfc_resolution::Error::none)return Error::kernel_rejected;
            if(!result_equal(packet.result,expected))return Error::result_mismatch;
        } else return Error::invalid_packet;
    }
    rng=next;return Error::none;
}

struct Writer {
    Bytes& b;std::size_t p=0;
    void u8(std::uint8_t v) noexcept { b[p++]=v; }
    void u16(std::uint32_t v) noexcept { u8(static_cast<std::uint8_t>(v));u8(static_cast<std::uint8_t>(v>>8u)); }
    void u32(std::uint32_t v) noexcept {u16(v);u16(v>>16u);}
    void u64(std::uint64_t v) noexcept {u32(static_cast<std::uint32_t>(v));u32(static_cast<std::uint32_t>(v>>32u));}
    template<std::size_t N>void bytes(const std::array<std::uint8_t,N>& a) noexcept {for(auto v:a)u8(v);}
    void rng(const sfc_resolution::RngState& r) noexcept {sfc_rng_wire::Bytes out{};(void)sfc_rng_wire::encode(r,out);bytes(out);}
};
struct Reader {
    const std::uint8_t* b;std::size_t p=0;
    std::uint8_t u8() noexcept {return b[p++];}
    std::uint32_t u16() noexcept {auto lo=static_cast<std::uint32_t>(u8());return lo|(static_cast<std::uint32_t>(u8())<<8u);}
    std::uint32_t u32() noexcept {auto lo=u16();return lo|(u16()<<16u);}
    std::uint64_t u64() noexcept {auto lo=static_cast<std::uint64_t>(u32());return lo|(static_cast<std::uint64_t>(u32())<<32u);}
    template<std::size_t N>void bytes(std::array<std::uint8_t,N>& a) noexcept {for(auto& v:a)v=u8();}
    bool rng(sfc_resolution::RngState& out) noexcept {auto e=sfc_rng_wire::decode(b+p,sfc_rng_wire::wire_size,out);p+=sfc_rng_wire::wire_size;return e==sfc_rng_wire::Error::none;}
};
void write_input(Writer& w,const sfc_resolution::Input& v) noexcept {
    w.u32(static_cast<std::uint32_t>(v.profile));w.u32(static_cast<std::uint32_t>(v.neutral_evidence));w.u32(static_cast<std::uint32_t>(v.status_encoding));
    w.u32(v.adjusted_hit);w.u32(v.attacker_reaction);w.u32(v.attacker_limit);w.u32(v.defender_reaction);w.u32(v.defender_limit);
    w.u32(v.attacker_status_word);w.u32(v.defender_status_word);w.u32(v.attacker_raw_flags);w.u32(v.defender_raw_flags);w.u32(v.unsupported_effects);
}
void read_input(Reader& r,sfc_resolution::Input& v) noexcept {
    v.profile=static_cast<sfc_resolution::Profile>(r.u32());v.neutral_evidence=static_cast<sfc_resolution::NeutralEvidence>(r.u32());v.status_encoding=static_cast<sfc_resolution::StatusEncoding>(r.u32());
    v.adjusted_hit=r.u32();v.attacker_reaction=r.u32();v.attacker_limit=r.u32();v.defender_reaction=r.u32();v.defender_limit=r.u32();
    v.attacker_status_word=r.u32();v.defender_status_word=r.u32();v.attacker_raw_flags=r.u32();v.defender_raw_flags=r.u32();v.unsupported_effects=r.u32();
}
void write_result(Writer& w,const sfc_resolution::Result& v) noexcept {
    w.u32(static_cast<std::uint32_t>(v.resolution_origin));w.u32(static_cast<std::uint32_t>(v.critical_origin));
    w.u32((v.hit?1u:0u)|(v.natural_critical?2u:0u)|(v.heat?4u:0u)|(v.heat_applied?8u:0u)|(v.doubled?16u:0u));
    w.u32(v.draw_count);w.u32(v.pointer_before);w.u32(v.pointer_after);w.u32(v.hit_raw_word);w.u32(v.hit_remainder);
    const std::array<std::optional<std::uint32_t>,5> values{{v.delta_before_half,v.effective_delta,v.critical_threshold,
      v.critical_raw_word?std::optional<std::uint32_t>(*v.critical_raw_word):std::nullopt,v.critical_low_byte}};
    std::uint32_t mask=0;for(std::size_t i=0;i<values.size();++i)if(values[i])mask|=1u<<i;
    w.u32(mask);for(const auto& x:values)w.u32(x.value_or(0u));
}
bool read_result(Reader& r,sfc_resolution::Result& v) noexcept {
    v.resolution_origin=static_cast<sfc_resolution::ResolutionOrigin>(r.u32());v.critical_origin=static_cast<sfc_resolution::CriticalOrigin>(r.u32());
    const auto flags=r.u32();if(flags&~31u)return false;
    v.hit=(flags&1u)!=0;v.natural_critical=(flags&2u)!=0;v.heat=(flags&4u)!=0;v.heat_applied=(flags&8u)!=0;v.doubled=(flags&16u)!=0;
    v.draw_count=r.u32();v.pointer_before=r.u32();v.pointer_after=r.u32();const auto hit_word=r.u32();if(hit_word>65535u)return false;
    v.hit_raw_word=static_cast<std::uint16_t>(hit_word);v.hit_remainder=r.u32();const auto mask=r.u32();if(mask&~31u)return false;
    std::array<std::optional<std::uint32_t>,5> values{};
    for(std::size_t i=0;i<values.size();++i){const auto x=r.u32();if(mask&(1u<<i))values[i]=x;else if(x)return false;}
    if(values[3]&&*values[3]>65535u)return false;
    v.delta_before_half=values[0];v.effective_delta=values[1];v.critical_threshold=values[2];
    if(values[3]) v.critical_raw_word=static_cast<std::uint16_t>(*values[3]);
    v.critical_low_byte=values[4];return true;
}
constexpr std::array<std::uint8_t,8> magic{{'S','R','W','3','E','X','C',0}};
} // namespace

bool equal(const Identity& a,const Identity& b) noexcept {
    return a.ticket==b.ticket&&a.entry_sp==b.entry_sp&&a.caller_ra==b.caller_ra&&a.action_keys==b.action_keys&&a.raw_snapshot==b.raw_snapshot;
}
bool equal(const Packet& a,const Packet& b) noexcept {
    return a.kind==b.kind&&input_equal(a.input,b.input)&&result_equal(a.result,b.result);
}
bool equal(const State& a,const State& b) noexcept {
    return a.profile==b.profile&&a.initialization==b.initialization&&a.phase==b.phase&&a.last_ticket==b.last_ticket&&
      binding_equal(a.binding,b.binding)&&rng_equal(a.rng,b.rng)&&transaction_equal(a.transaction,b.transaction);
}
Error validate(const State& s) noexcept {
    if(s.initialization==Initialization::absent)return equal(s,State{})?Error::none:Error::invalid_state;
    if(s.initialization!=Initialization::ready)return Error::invalid_state;
    if(s.profile!=Profile::external_prepared_two_normal_nonlethal_v1)return Error::unknown_profile;
    if(!valid_binding(s.binding))return Error::missing_identity;
    if(!pointer_ok(s.rng))return Error::invalid_rng;
    if(s.phase==Phase::idle)return transaction_equal(s.transaction,{})?Error::none:Error::invalid_state;
    if(s.phase!=Phase::admitted&&s.phase!=Phase::published_0&&s.phase!=Phase::published_1)return Error::wrong_phase;
    if(!identity_valid(s.transaction.identity)||s.transaction.identity.ticket!=s.last_ticket)return Error::wrong_ticket;
    if(!pointer_ok(s.transaction.before)||!pointer_ok(s.transaction.after))return Error::invalid_rng;
    auto replayed=s.transaction.before;const auto error=replay(s.transaction.packets,replayed);if(error!=Error::none)return error;
    if(!rng_equal(replayed,s.transaction.after))return Error::result_mismatch;
    const auto& expected=s.phase==Phase::admitted?s.transaction.before:s.transaction.after;
    return rng_equal(s.rng,expected)?Error::none:Error::result_mismatch;
}
Error initialize(State& s,Profile profile,const Binding& binding,const sfc_resolution::RngState& rng) noexcept {
    if(validate(s)!=Error::none)return Error::invalid_state;
    if(s.initialization!=Initialization::absent)return Error::already_initialized;
    if(profile!=Profile::external_prepared_two_normal_nonlethal_v1)return Error::unknown_profile;
    if(!valid_binding(binding))return Error::missing_identity;
    if(!pointer_ok(rng))return Error::invalid_rng;
    State next{};next.profile=profile;next.initialization=Initialization::ready;next.binding=binding;next.rng=rng;s=next;return Error::none;
}
Error admit(State& s,const Identity& id,const std::array<Packet,2>& packets) noexcept {
    if(validate(s)!=Error::none)return Error::invalid_state;
    if(s.initialization!=Initialization::ready)return Error::not_initialized;
    if(s.phase!=Phase::idle)return Error::wrong_phase;
    if(s.last_ticket==std::numeric_limits<std::uint64_t>::max())return Error::ticket_exhausted;
    if(!identity_valid(id)||id.ticket!=s.last_ticket+1u)return Error::wrong_ticket;
    auto after=s.rng;const auto error=replay(packets,after);if(error!=Error::none)return error;
    auto next=s;next.phase=Phase::admitted;next.last_ticket=id.ticket;next.transaction.identity=id;
    next.transaction.before=s.rng;next.transaction.after=after;next.transaction.packets=packets;s=next;return Error::none;
}
Error publish(State& s,const Identity& id,std::uint32_t direction,Packet& out) noexcept {
    const auto base=reinterpret_cast<std::uintptr_t>(&s);
    const auto destination=reinterpret_cast<std::uintptr_t>(&out);
    if(destination>=base && destination-base<sizeof(State))return Error::aliased_output;
    if(validate(s)!=Error::none)return Error::invalid_state;
    if(s.initialization!=Initialization::ready)return Error::not_initialized;
    if(s.phase!=Phase::admitted&&s.phase!=Phase::published_0)return Error::wrong_phase;
    if(!equal(id,s.transaction.identity))return Error::wrong_exchange;
    if(direction>1u||direction!=(s.phase==Phase::admitted?0u:1u))return Error::wrong_direction;
    auto next=s;const auto packet=s.transaction.packets[direction];
    next.rng=next.transaction.after;next.phase=direction==0u?Phase::published_0:Phase::published_1;
    s=next;out=packet;return Error::none;
}
Error finish(State& s,const Identity& id) noexcept {
    if(validate(s)!=Error::none)return Error::invalid_state;
    if(s.phase!=Phase::published_1)return Error::wrong_phase;
    if(!equal(id,s.transaction.identity))return Error::wrong_exchange;
    auto next=s;next.phase=Phase::idle;next.transaction={};s=next;return Error::none;
}
Error abort(State& s,const Identity& id) noexcept {
    if(validate(s)!=Error::none)return Error::invalid_state;
    if(s.phase==Phase::published_0||s.phase==Phase::published_1)return Error::abort_after_publication;
    if(s.phase!=Phase::admitted)return Error::wrong_phase;
    if(!equal(id,s.transaction.identity))return Error::wrong_exchange;
    auto next=s;next.phase=Phase::idle;next.transaction={};s=next;return Error::none;
}
bool snapshot_safe(const State& s,const Boundary& b) noexcept {
    return validate(s)==Error::none&&b.guest_state_materialized&&!b.native_host_context_active&&
      !b.external_publish_in_flight&&(s.phase==Phase::idle||b.active_continuation_verified);
}
Error encode(const State& s,Bytes& out) noexcept {
    const auto error=validate(s);if(error!=Error::none)return error;
    Bytes next{};Writer w{next};w.bytes(magic);w.u16(1);w.u16(32);w.u32(static_cast<std::uint32_t>(wire_size));
    w.u32(static_cast<std::uint32_t>(s.profile));w.u32(static_cast<std::uint32_t>(s.initialization));w.u32(static_cast<std::uint32_t>(s.phase));w.u32(0);
    w.u64(s.last_ticket);w.bytes(s.binding.source);w.bytes(s.binding.rules);w.bytes(s.binding.mapping);w.rng(s.rng);
    const auto& t=s.transaction;w.u64(t.identity.ticket);w.u32(t.identity.entry_sp);w.u32(t.identity.caller_ra);
    for(auto a:t.identity.action_keys) w.u32(a);
    w.bytes(t.identity.raw_snapshot);w.rng(t.before);w.rng(t.after);
    for(const auto& p:t.packets){w.u32(static_cast<std::uint32_t>(p.kind));write_input(w,p.input);write_result(w,p.result);}
    if(w.p!=wire_size)return Error::wrong_size;
    out=next;return Error::none;
}
Error decode(const std::uint8_t* data,std::size_t size,State& out) noexcept {
    if(!data)return Error::null_data;
    if(size!=wire_size)return Error::wrong_size;
    Reader r{data};std::array<std::uint8_t,8> got{};r.bytes(got);
    if(got!=magic||r.u16()!=1u||r.u16()!=32u||r.u32()!=wire_size)return Error::bad_header;
    State next{};next.profile=static_cast<Profile>(r.u32());next.initialization=static_cast<Initialization>(r.u32());next.phase=static_cast<Phase>(r.u32());
    if(r.u32()!=0u)return Error::nonzero_reserved;
    next.last_ticket=r.u64();r.bytes(next.binding.source);r.bytes(next.binding.rules);r.bytes(next.binding.mapping);
    if(!r.rng(next.rng))return Error::invalid_rng;
    auto& t=next.transaction;t.identity.ticket=r.u64();t.identity.entry_sp=r.u32();t.identity.caller_ra=r.u32();
    for(auto& a:t.identity.action_keys) a=r.u32();
    r.bytes(t.identity.raw_snapshot);
    if(!r.rng(t.before)||!r.rng(t.after))return Error::invalid_rng;
    for(auto& p:t.packets){p.kind=static_cast<PacketKind>(r.u32());read_input(r,p.input);if(!read_result(r,p.result))return Error::invalid_packet;}
    if(r.p!=wire_size)return Error::wrong_size;
    const auto error=validate(next);if(error!=Error::none)return error;out=next;return Error::none;
}
Error decode_compatible(const std::uint8_t* data,std::size_t size,const Binding& binding,State& out) noexcept {
    if(!valid_binding(binding))return Error::missing_identity;
    State next{};const auto error=decode(data,size,next);if(error!=Error::none)return error;
    if(next.initialization!=Initialization::ready||!binding_equal(next.binding,binding))return Error::incompatible_binding;
    if(next.phase!=Phase::idle)return Error::active_restore_unsupported;
    out=next;return Error::none;
}
} // namespace srw3::sfc_exchange_state

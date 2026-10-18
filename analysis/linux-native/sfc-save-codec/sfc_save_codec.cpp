#include "sfc_save_codec.hpp"
#include "../sfc-rng-wire/sfc_rng_wire.hpp"
#include <algorithm>

namespace srw3::sfc_save_codec {
namespace {
constexpr std::array<std::uint8_t,8> magic{{'S','R','W','3','S','A','V',0}};
constexpr std::array<std::size_t,4> lengths{{160,160,48,160}};
constexpr std::uint32_t title=3, schema=1, ready=1;
static_assert(32+4*16+160+160+48+160==wire_size,"Wire section sizes must agree");
// These are explicitly encoded values, not native enum object bytes. A model
// renumbering must force a reviewed compatibility change rather than reinterpret
// old terminal semantics silently.
static_assert(static_cast<std::uint32_t>(native::Terminal::none)==0&&
              static_cast<std::uint32_t>(native::Terminal::two_owned_complete)==1&&
              static_cast<std::uint32_t>(native::Terminal::owned_death)==2&&
              static_cast<std::uint32_t>(native::Terminal::fixed_actor_lost_in_reference)==3,
              "Review native terminal mappings before changing the codec");
static_assert(static_cast<std::uint32_t>(native::Route::none)==0&&
              static_cast<std::uint32_t>(native::Route::owned)==1&&
              static_cast<std::uint32_t>(native::Route::reference)==2,
              "Review native route mappings before changing the codec");
bool nonzero(const Digest& d) noexcept { for(auto v:d)if(v)return true;return false; }
template<class T,std::size_t N>bool zero(const std::array<T,N>& a) noexcept {
    for(auto v:a)if(v!=T{})return false;
    return true;
}
bool same(const Rng& a,const Rng& b) noexcept {return a.words==b.words&&a.byte_pointer==b.byte_pointer;}
bool same(const Identity& a,const Identity& b) noexcept {
    return a.source==b.source&&a.rules==b.rules&&a.mapping==b.mapping&&
        a.cleanup_trace==b.cleanup_trace&&a.implementation==b.implementation;
}
bool native_profile(Profile p) noexcept {
    return p==Profile::native_fixed_mixed_v1||p==Profile::native_fixed_post_enemy_once_v1;
}
Error expected_valid(const Expected& x) noexcept {
    if(x.profile!=Profile::external_prepared_idle_v1&&!native_profile(x.profile))return Error::unknown_profile;
    if(!nonzero(x.identity.source)||!nonzero(x.identity.rules)||!nonzero(x.identity.mapping)||
       !nonzero(x.identity.implementation))return Error::missing_identity;
    if(native_profile(x.profile))return nonzero(x.identity.cleanup_trace)?Error::none:Error::missing_identity;
    return zero(x.identity.cleanup_trace)?Error::none:Error::invalid_state;
}
bool same(const Receipt& a,const Receipt& b) noexcept {
    return a.present==b.present&&native::equal(a.token,b.token)&&a.roots==b.roots&&
        a.unit==b.unit&&a.robot==b.robot&&a.pilot==b.pilot;
}
bool range(std::uint32_t address,std::uint32_t size,std::uint32_t alignment) noexcept {
    return address>=0x80000000u&&address<=0x80200000u-size&&address%alignment==0;
}
Error check_receipt(const State& s) noexcept {
    const auto& r=s.retired;
    const bool required=s.profile==Profile::native_fixed_post_enemy_once_v1&&s.owned_enemy_retired;
    if(!required)return same(r,Receipt{})?Error::none:Error::invalid_receipt;
    if(!r.present||r.token.route!=native::Route::owned||r.token.post_death_reference||
       r.token.owned_ticket!=s.last_owned_ticket||!nonzero(r.token.admitted_snapshot)||
       r.token.epoch==0||r.token.epoch>s.last_epoch||
       s.last_epoch-r.token.epoch!=(s.post_death_reference_completed?1u:0u))return Error::invalid_receipt;
    native::Route route=native::Route::none;
    if(native::classify(r.token.battle,route)!=native::Error::none||route!=native::Route::owned||
       !range(r.token.battle.entry_sp,0x1cu,4))return Error::invalid_receipt;
    for(auto root:r.roots)if(!range(root,0x1000u,4))return Error::invalid_receipt;
    const auto& actor=native::fixed_actors[0];
    if(r.unit!=r.roots[0]+16u*actor.slot||r.robot!=r.roots[1]+30u*actor.row||
       r.pilot!=r.roots[2]+12u*actor.row||!range(r.unit,16,4)||
       !range(r.robot,30,2)||!range(r.pilot,12,4))return Error::invalid_receipt;
    return Error::none;
}
bool boundary_ok(const Boundary& b) noexcept {
    return b.guest_state_materialized&&!b.native_host_context_active&&!b.external_publish_in_flight&&
        !b.cleanup_in_flight&&!b.restore_in_flight;
}
Error compatible(const State& s,const Expected& x) noexcept {
    auto e=expected_valid(x);if(e!=Error::none)return e;
    e=validate(s);if(e!=Error::none)return e;
    return s.profile==x.profile&&same(s.identity,x.identity)?Error::none:Error::incompatible_identity;
}
bool clean_native(const native::State& s) noexcept {
    const auto& v=s.live;
    native::lethal::Contract only_input{};only_input.input=s.admitted_input;
    return native::equal(s.active,native::Token{})&&v.capture_epoch==0&&zero(v.hp)&&zero(v.maximum_hp)&&
        zero(v.morale)&&zero(v.en)&&zero(v.map_flags)&&zero(v.linked_target)&&v.gm_ammo==0&&
        !v.fixed_fields_verified&&zero(v.raw_snapshot)&&native::lethal::equal(only_input,{})&&
        same(s.admission_rng,Rng{})&&native::lethal::equal(s.contract,{})&&
        zero(s.commit_records.flags)&&zero(s.commit_records.damage)&&zero(s.commit_entry_hp)&&
        zero(s.commit_finished_hp)&&!s.death_path;
}
bool clean_absent_receipt(const cleanup::RetiredEnemy& r) noexcept {
    return !r.present&&native::equal(r.token,{})&&zero(r.binding.source)&&zero(r.binding.rules)&&
        zero(r.binding.mapping)&&zero(r.binding.cleanup_trace)&&same(r.after_rng,Rng{})&&
        zero(r.roots)&&r.unit==0&&r.robot==0&&r.pilot==0;
}
struct Writer {
    std::uint8_t* data;std::size_t p=0;
    void u16(std::uint32_t v) noexcept {data[p++]=static_cast<std::uint8_t>(v);data[p++]=static_cast<std::uint8_t>(v>>8u);}
    void u32(std::uint32_t v) noexcept {u16(v);u16(v>>16u);}
    void u64(std::uint64_t v) noexcept {u32(static_cast<std::uint32_t>(v));u32(static_cast<std::uint32_t>(v>>32u));}
    template<std::size_t N>void bytes(const std::array<std::uint8_t,N>& a) noexcept {for(auto v:a)data[p++]=v;}
};
struct Reader {
    const std::uint8_t* data;std::size_t p=0;
    std::uint32_t u16() noexcept {const auto a=static_cast<std::uint32_t>(data[p++]);return a|(static_cast<std::uint32_t>(data[p++])<<8u);}
    std::uint32_t u32() noexcept {const auto a=u16();return a|(u16()<<16u);}
    std::uint64_t u64() noexcept {const auto a=static_cast<std::uint64_t>(u32());return a|(static_cast<std::uint64_t>(u32())<<32u);}
    template<std::size_t N>void bytes(std::array<std::uint8_t,N>& a) noexcept {for(auto& v:a)v=data[p++];}
};
void identity(Writer& w,const Identity& i) noexcept {w.bytes(i.source);w.bytes(i.rules);w.bytes(i.mapping);w.bytes(i.cleanup_trace);w.bytes(i.implementation);}
void identity(Reader& r,Identity& i) noexcept {r.bytes(i.source);r.bytes(i.rules);r.bytes(i.mapping);r.bytes(i.cleanup_trace);r.bytes(i.implementation);}
void receipt(Writer& w,const Receipt& r) noexcept {
    w.u32(r.present?1u:0u);const auto& t=r.token;const auto& b=t.battle;
    w.u32((b.occupied_rows_verified?1u:0u)|(b.ordinary_dispatch_verified?2u:0u));
    w.u64(t.epoch);w.u64(t.owned_ticket);w.u32(static_cast<std::uint32_t>(t.route));w.u32(t.post_death_reference?1u:0u);
    for(const auto& a:b.actors){w.u32(a.slot);w.u32(a.row);w.u32(a.robot);w.u32(a.pilot);}
    w.u32(b.entry_sp);w.u32(b.caller_ra);w.bytes(b.raw_identity);w.bytes(t.admitted_snapshot);
    for(auto root:r.roots)w.u32(root);
    w.u32(r.unit);w.u32(r.robot);w.u32(r.pilot);
}
Error receipt(Reader& r,Receipt& out) noexcept {
    const auto present=r.u32(),flags=r.u32();if(present>1||flags>3)return Error::invalid_receipt;
    out.present=present==1;auto& t=out.token;auto& b=t.battle;
    b.occupied_rows_verified=(flags&1u)!=0;b.ordinary_dispatch_verified=(flags&2u)!=0;
    t.epoch=r.u64();t.owned_ticket=r.u64();t.route=static_cast<native::Route>(r.u32());
    const auto post=r.u32();if(post>1)return Error::invalid_receipt;t.post_death_reference=post==1;
    for(auto& a:b.actors){a.slot=r.u32();a.row=r.u32();a.robot=r.u32();a.pilot=r.u32();}
    b.entry_sp=r.u32();b.caller_ra=r.u32();r.bytes(b.raw_identity);r.bytes(t.admitted_snapshot);
    for(auto& root:out.roots)root=r.u32();
    out.unit=r.u32();out.robot=r.u32();out.pilot=r.u32();return Error::none;
}
} // namespace

bool equal(const State& a,const State& b) noexcept {
    return a.profile==b.profile&&same(a.identity,b.identity)&&same(a.rng,b.rng)&&a.phase==b.phase&&
        a.terminal==b.terminal&&a.external_ticket==b.external_ticket&&a.last_epoch==b.last_epoch&&
        a.last_owned_ticket==b.last_owned_ticket&&a.owned_completed==b.owned_completed&&
        a.any_reference_seen==b.any_reference_seen&&a.reference_touched_fixed_actor==b.reference_touched_fixed_actor&&
        a.post_death_reference_completed==b.post_death_reference_completed&&a.owned_enemy_retired==b.owned_enemy_retired&&same(a.retired,b.retired);
}
Error validate(const State& s) noexcept {
    auto e=expected_valid({s.profile,s.identity});if(e!=Error::none)return e;
    if(s.rng.byte_pointer>126u||(s.rng.byte_pointer&1u))return Error::invalid_rng;
    if(s.phase!=Phase::idle&&s.phase!=Phase::terminal)return Error::unsupported_phase;
    if(s.profile==Profile::external_prepared_idle_v1){
        if(s.phase!=Phase::idle||s.terminal!=Terminal::none||s.last_epoch||s.last_owned_ticket||s.owned_completed||
           s.any_reference_seen||s.reference_touched_fixed_actor||s.post_death_reference_completed||s.owned_enemy_retired)
            return Error::invalid_state;
        return check_receipt(s);
    }
    // Every successful owned admission must complete before a safe boundary;
    // there is no owned abort/retry edge in this native model.
    if(s.external_ticket||s.owned_completed>2u||s.last_owned_ticket!=s.owned_completed||
       s.last_epoch<s.last_owned_ticket||s.any_reference_seen!=(s.last_epoch>s.last_owned_ticket)||
       (s.reference_touched_fixed_actor&&!s.any_reference_seen))return Error::invalid_state;
    if(s.phase==Phase::idle){
        if(s.terminal!=Terminal::none||s.owned_completed>=2u||s.post_death_reference_completed||s.owned_enemy_retired)
            return Error::invalid_state;
    }else{
        switch(s.terminal){
        case Terminal::two_owned_complete:
            if(s.owned_completed!=2u||s.owned_enemy_retired||s.post_death_reference_completed)return Error::invalid_state;
            break;
        case Terminal::owned_death:
            // prepare_owned enforces a nonlethal upper bound on encounter 1.
            if(s.owned_completed!=2u)return Error::invalid_state;
            break;
        case Terminal::fixed_actor_lost_in_reference:
            if(!s.any_reference_seen||s.owned_completed>=2u||s.owned_enemy_retired||s.post_death_reference_completed)
                return Error::invalid_state;
            break;
        default:return Error::invalid_state;
        }
    }
    if(s.post_death_reference_completed&&
       (s.profile!=Profile::native_fixed_post_enemy_once_v1||s.terminal!=Terminal::owned_death||
        !s.owned_enemy_retired||!s.any_reference_seen))return Error::invalid_state;
    if(s.owned_enemy_retired&&s.terminal!=Terminal::owned_death)return Error::invalid_state;
    return check_receipt(s);
}
Error encode(const State& s,Bytes& out) noexcept {
    const auto e=validate(s);if(e!=Error::none)return e;
    Bytes bytes{};Writer w{bytes.data()};w.bytes(magic);w.u16(schema);w.u16(32);w.u32(static_cast<std::uint32_t>(wire_size));
    w.u32(title);w.u32(static_cast<std::uint32_t>(s.profile));w.u16(4);w.u16(ready);w.u32(0);
    for(std::uint32_t tag=1;tag<=4;++tag){
        w.u32(tag);w.u16(1);w.u16(16);w.u32(static_cast<std::uint32_t>(lengths[tag-1]));w.u32(0);
        if(tag==1)identity(w,s.identity);
        else if(tag==2){sfc_rng_wire::Bytes rng{};if(sfc_rng_wire::encode(s.rng,rng)!=sfc_rng_wire::Error::none)return Error::invalid_rng;w.bytes(rng);}
        else if(tag==3){
            w.u32(static_cast<std::uint32_t>(s.phase));w.u32(static_cast<std::uint32_t>(s.terminal));
            w.u64(s.external_ticket);w.u64(s.last_epoch);w.u64(s.last_owned_ticket);w.u32(s.owned_completed);
            w.u32((s.any_reference_seen?1u:0u)|(s.reference_touched_fixed_actor?2u:0u)|
                (s.post_death_reference_completed?4u:0u)|(s.owned_enemy_retired?8u:0u));w.u64(0);
        }else receipt(w,s.retired);
    }
    if(w.p!=wire_size)return Error::wrong_size;
    out=bytes;return Error::none;
}
Error decode(const std::uint8_t* data,std::size_t size,const Expected& expected,State& out) noexcept {
    if(!data)return Error::null_data;
    if(size!=wire_size)return Error::wrong_size;
    auto e=expected_valid(expected);if(e!=Error::none)return e;
    Reader h{data};std::array<std::uint8_t,8> got{};h.bytes(got);
    if(got!=magic)return Error::bad_magic;
    if(h.u16()!=schema)return Error::unsupported_schema;
    if(h.u16()!=32u||h.u32()!=wire_size||h.u32()!=title)return Error::bad_header;
    State next{};next.profile=static_cast<Profile>(h.u32());
    const auto count=h.u16();if(count!=4u)return Error::missing_section;
    if(h.u16()!=ready)return Error::bad_initialization;
    if(h.u32())return Error::nonzero_reserved;
    std::array<const std::uint8_t*,4> sections{};std::size_t p=h.p;std::uint32_t previous=0;
    for(std::uint32_t index=0;index<count;++index){
        if(p>size||size-p<16u)return Error::section_length;
        Reader r{data+p};const auto tag=r.u32();
        if(tag<1||tag>4)return Error::unknown_section;
        if(sections[tag-1])return Error::duplicate_section;
        if(tag<previous)return Error::section_order;
        if(r.u16()!=1u||r.u16()!=16u)return Error::section_schema;
        const auto length=r.u32();if(r.u32())return Error::nonzero_reserved;
        p+=16u;if(length!=lengths[tag-1]||length>size-p)return Error::section_length;
        sections[tag-1]=data+p;p+=length;previous=tag;
    }
    if(p!=size)return Error::section_length;
    for(auto section:sections)if(!section)return Error::missing_section;
    Reader i{sections[0]};identity(i,next.identity);
    if(sfc_rng_wire::decode(sections[1],lengths[1],next.rng)!=sfc_rng_wire::Error::none)return Error::invalid_rng;
    Reader o{sections[2]};next.phase=static_cast<Phase>(o.u32());next.terminal=static_cast<Terminal>(o.u32());
    next.external_ticket=o.u64();next.last_epoch=o.u64();next.last_owned_ticket=o.u64();next.owned_completed=o.u32();
    const auto flags=o.u32();if(flags&~15u)return Error::nonzero_reserved;
    next.any_reference_seen=(flags&1u)!=0;next.reference_touched_fixed_actor=(flags&2u)!=0;
    next.post_death_reference_completed=(flags&4u)!=0;next.owned_enemy_retired=(flags&8u)!=0;
    if(o.u64())return Error::nonzero_reserved;
    Reader r{sections[3]};e=receipt(r,next.retired);if(e!=Error::none)return e;
    e=compatible(next,expected);if(e!=Error::none)return e;
    out=next;return Error::none;
}
Error capture_external(const exchange::State& s,const Digest& implementation,const Boundary& boundary,State& out) noexcept {
    if(!boundary_ok(boundary))return Error::unsafe_boundary;
    if(s.initialization!=exchange::Initialization::ready||s.phase!=exchange::Phase::idle)return Error::unsupported_phase;
    if(exchange::validate(s)!=exchange::Error::none)return Error::invalid_state;
    State next{};next.profile=Profile::external_prepared_idle_v1;next.phase=Phase::idle;
    next.identity={s.binding.source,s.binding.rules,s.binding.mapping,{},implementation};next.rng=s.rng;next.external_ticket=s.last_ticket;
    const auto e=validate(next);if(e!=Error::none)return e;out=next;return Error::none;
}
Error capture_native(const native::State& s,const cleanup::RetiredEnemy& retired,const Digest& implementation,const Boundary& boundary,State& out) noexcept {
    if(!boundary_ok(boundary))return Error::unsafe_boundary;
    if(s.phase!=native::Phase::idle&&s.phase!=native::Phase::terminal)return Error::unsupported_phase;
    if(!clean_native(s))return Error::stale_transaction;
    State next{};
    if(s.policy==native::Policy::explicit_experimental_mixed_reference)next.profile=Profile::native_fixed_mixed_v1;
    else if(s.policy==native::Policy::explicit_experimental_post_enemy_reference_once)next.profile=Profile::native_fixed_post_enemy_once_v1;
    else return Error::unknown_profile;
    next.phase=s.phase==native::Phase::idle?Phase::idle:Phase::terminal;
    next.terminal=static_cast<Terminal>(s.terminal);
    next.identity={s.binding.source,s.binding.rules,s.binding.mapping,s.binding.cleanup_trace,implementation};next.rng=s.rng;
    next.last_epoch=s.last_epoch;next.last_owned_ticket=s.last_owned_ticket;next.owned_completed=s.owned_completed;
    next.any_reference_seen=s.any_reference_seen;next.reference_touched_fixed_actor=s.reference_touched_fixed_actor;
    next.post_death_reference_completed=s.post_death_reference_completed;next.owned_enemy_retired=s.owned_enemy_retired;
    if(retired.present){
        if(retired.binding.source!=s.binding.source||retired.binding.rules!=s.binding.rules||retired.binding.mapping!=s.binding.mapping||
           retired.binding.cleanup_trace!=s.binding.cleanup_trace||!same(retired.after_rng,s.rng))return Error::invalid_receipt;
        next.retired={true,retired.token,retired.roots,retired.unit,retired.robot,retired.pilot};
    }else if(!clean_absent_receipt(retired))return Error::invalid_receipt;
    const auto e=validate(next);if(e!=Error::none)return e;out=next;return Error::none;
}
Error stage_external(const State& s,const Expected& expected,exchange::State& out) noexcept {
    const auto e=compatible(s,expected);if(e!=Error::none)return e;
    if(s.profile!=Profile::external_prepared_idle_v1)return Error::unknown_profile;
    exchange::State next{};next.profile=exchange::Profile::external_prepared_two_normal_nonlethal_v1;
    next.initialization=exchange::Initialization::ready;next.phase=exchange::Phase::idle;
    next.binding={s.identity.source,s.identity.rules,s.identity.mapping};next.rng=s.rng;next.last_ticket=s.external_ticket;
    if(exchange::validate(next)!=exchange::Error::none)return Error::invalid_state;
    out=next;return Error::none;
}
Error stage_native(const State& s,const Expected& expected,NativeStage& out) noexcept {
    const auto e=compatible(s,expected);if(e!=Error::none)return e;
    if(!native_profile(s.profile))return Error::unknown_profile;
    NativeStage next{};auto& m=next.model;
    m.policy=s.profile==Profile::native_fixed_mixed_v1?native::Policy::explicit_experimental_mixed_reference:
        native::Policy::explicit_experimental_post_enemy_reference_once;
    m.phase=s.phase==Phase::idle?native::Phase::idle:native::Phase::terminal;m.terminal=static_cast<native::Terminal>(s.terminal);
    m.binding={s.identity.source,s.identity.rules,s.identity.mapping,s.identity.cleanup_trace};m.rng=s.rng;
    m.last_epoch=s.last_epoch;m.last_owned_ticket=s.last_owned_ticket;m.owned_completed=s.owned_completed;
    m.any_reference_seen=s.any_reference_seen;m.reference_touched_fixed_actor=s.reference_touched_fixed_actor;
    m.post_death_reference_completed=s.post_death_reference_completed;m.owned_enemy_retired=s.owned_enemy_retired;
    if(s.retired.present){auto& r=next.retired;r.present=true;r.token=s.retired.token;r.binding=m.binding;r.after_rng=s.rng;
        r.roots=s.retired.roots;r.unit=s.retired.unit;r.robot=s.retired.robot;r.pilot=s.retired.pilot;}
    out=next;return Error::none;
}
const char* error_name(Error e) noexcept {
    switch(e){
#define NAME(x) case Error::x:return #x
    NAME(none);NAME(null_data);NAME(wrong_size);NAME(bad_magic);NAME(unsupported_schema);
    NAME(bad_header);NAME(unknown_profile);NAME(bad_initialization);NAME(missing_identity);
    NAME(incompatible_identity);NAME(nonzero_reserved);NAME(unknown_section);NAME(duplicate_section);
    NAME(missing_section);NAME(section_order);NAME(section_schema);NAME(section_length);NAME(invalid_rng);
    NAME(unsupported_phase);NAME(invalid_state);NAME(invalid_receipt);NAME(unsafe_boundary);NAME(stale_transaction);
#undef NAME
    }return "unknown_error";
}
} // namespace srw3::sfc_save_codec

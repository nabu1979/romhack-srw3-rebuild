// SPDX-License-Identifier: MIT
#include "sfc_exchange_state.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <type_traits>
#include <vector>
namespace ex=srw3::sfc_exchange_state;
namespace kr=srw3::sfc_resolution;
static std::uint64_t checks=0;
static std::uint64_t wire_fingerprint=14695981039346656037ull;
static void check(bool ok,const char* what) {
    ++checks;if(!ok){std::fprintf(stderr,"FAIL: %s at check %llu\n",what,static_cast<unsigned long long>(checks));std::exit(1);}
}
template<class T>static auto object_bytes(const T& v) {
    static_assert(std::is_trivially_copyable<T>::value,"fixture byte capture requires trivial copy");
    std::array<unsigned char,sizeof(T)> bytes{};std::memcpy(bytes.data(),&v,sizeof(v));return bytes;
}
static ex::Binding binding() {
    ex::Binding b{};for(std::size_t i=0;i<32;++i){b.source[i]=static_cast<std::uint8_t>(i+1u);b.rules[i]=static_cast<std::uint8_t>(i+33u);b.mapping[i]=static_cast<std::uint8_t>(i+65u);}return b;
}
static kr::RngState rng(std::uint32_t pointer=0) {
    kr::RngState r{};r.byte_pointer=pointer;for(std::size_t i=0;i<64;++i)r.words[i]=static_cast<std::uint16_t>((i*911u+0x1234u)&65535u);return r;
}
static ex::State ready(std::uint32_t pointer=0) {
    ex::State s{};check(ex::initialize(s,ex::Profile::external_prepared_two_normal_nonlethal_v1,binding(),rng(pointer))==ex::Error::none,"initialize");return s;
}
static ex::Identity identity(std::uint64_t ticket=1) {
    ex::Identity id{};id.ticket=ticket;id.entry_sp=0x801ff000u;id.caller_ra=0x80094500u;id.action_keys={{0,1}};id.raw_snapshot[0]=0xA5;id.raw_snapshot[31]=0x5A;return id;
}
static kr::Input input(std::uint32_t hit=75) {
    kr::Input in{};in.profile=kr::Profile::sfc_ordinary_explicit_state_v1;in.neutral_evidence=kr::NeutralEvidence::declared_neutral_fixture;in.status_encoding=kr::StatusEncoding::sfc_raw_status_and_flag_words;
    in.adjusted_hit=hit;in.attacker_reaction=180;in.attacker_limit=200;in.defender_reaction=120;in.defender_limit=200;return in;
}
static std::array<ex::Packet,2> packets(const kr::RngState& before,unsigned variant=0) {
    auto next=before;std::array<ex::Packet,2> p{};
    for(std::size_t i=0;i<2;++i){p[i].kind=ex::PacketKind::resolved_ordinary;p[i].input=input();
        switch(variant%5u){case 0:p[i].input.adjusted_hit=0;break;case 1:p[i].input.adjusted_hit=255;break;case 2:p[i].input.adjusted_hit=255;p[i].input.attacker_status_word=0x4000;break;case 3:p[i].input.adjusted_hit=255;p[i].input.attacker_reaction=255;p[i].input.attacker_limit=255;p[i].input.defender_reaction=0;break;default:p[i].input.attacker_raw_flags=0x100;break;}
        check(kr::resolve_ordinary(p[i].input,next,p[i].result)==kr::Error::none,"external packet preparation");}
    return p;
}
static ex::Bytes encoded(const ex::State& s) {ex::Bytes b{};check(ex::encode(s,b)==ex::Error::none,"encode");for(auto value:b)wire_fingerprint=(wire_fingerprint^value)*1099511628211ull;return b;}
static void roundtrip(const ex::State& s) {
    const auto b=encoded(s);auto out=ready(126);check(ex::decode(b.data(),b.size(),out)==ex::Error::none,"decode all phase");check(ex::equal(s,out),"roundtrip all fields");check(encoded(out)==b,"canonical reencode");
}
template<class F>static void reject_state(ex::State& state,F f,const char* label) {
    const auto before=object_bytes(state);check(f()!=ex::Error::none,label);check(object_bytes(state)==before,"rejection state bytes unchanged");
}
static void reject_wire(const ex::Bytes& wire) {
    auto out=ready(22);const auto before=object_bytes(out);check(ex::decode(wire.data(),wire.size(),out)!=ex::Error::none,"malformed wire rejected");check(object_bytes(out)==before,"malformed decode destination bytes unchanged");
}
static void put32(ex::Bytes& b,std::size_t pos,std::uint32_t value){for(unsigned i=0;i<4;++i)b[pos+i]=static_cast<std::uint8_t>(value>>(8u*i));}
static void lifecycle_tests() {
    ex::State absent{};check(ex::validate(absent)==ex::Error::none,"canonical absent state");roundtrip(absent);
    auto id=identity();auto p=packets(rng());reject_state(absent,[&]{return ex::admit(absent,id,p);},"absent cannot admit");
    reject_state(absent,[&]{return ex::initialize(absent,ex::Profile::unknown,binding(),rng());},"unknown profile");
    ex::Binding empty{};reject_state(absent,[&]{return ex::initialize(absent,ex::Profile::external_prepared_two_normal_nonlethal_v1,empty,rng());},"missing binding");
    reject_state(absent,[&]{return ex::initialize(absent,ex::Profile::external_prepared_two_normal_nonlethal_v1,binding(),rng(127));},"invalid init pointer");
    auto zero=kr::RngState{};check(ex::initialize(absent,ex::Profile::external_prepared_two_normal_nonlethal_v1,binding(),zero)==ex::Error::none,"explicit zero ring permitted");roundtrip(absent);
    reject_state(absent,[&]{return ex::initialize(absent,ex::Profile::external_prepared_two_normal_nonlethal_v1,binding(),rng());},"double init");
    for(std::uint32_t ptr=0;ptr<=126;ptr+=2)for(unsigned variant=0;variant<5;++variant){
        auto s=ready(ptr);const auto before=s.rng;p=packets(before,variant);const auto first=p[0],second=p[1];
        check(ex::admit(s,id,p)==ex::Error::none,"admit valid pair");check(s.rng.words==before.words&&s.rng.byte_pointer==before.byte_pointer,"admit leaves official RNG");roundtrip(s);
        reject_state(s,[&]{return ex::admit(s,id,p);},"no active reentry");
        ex::Packet out{};const auto out_before=object_bytes(out);
        reject_state(s,[&]{return ex::publish(s,id,1,out);},"cannot publish direction 1 first");check(object_bytes(out)==out_before,"rejected publish output unchanged");
        reject_state(s,[&]{return ex::publish(s,id,2,out);},"unknown direction");
        auto stale=id;stale.raw_snapshot[0]^=1u;reject_state(s,[&]{return ex::publish(s,stale,0,out);},"stale snapshot identity");
        stale=id;stale.caller_ra+=4;reject_state(s,[&]{return ex::publish(s,stale,0,out);},"wrong caller");
        stale=id;stale.action_keys[0]+=1;reject_state(s,[&]{return ex::publish(s,stale,0,out);},"wrong action key");
        reject_state(s,[&]{return ex::publish(s,id,0,s.transaction.packets[1]);},"aliased output refused");
        check(ex::publish(s,id,0,out)==ex::Error::none&&ex::equal(out,first),"ordered first packet");
        check(s.phase==ex::Phase::published_0,"first publication phase");check(s.rng.words==s.transaction.after.words&&s.rng.byte_pointer==s.transaction.after.byte_pointer,"first publish commits complete after RNG");roundtrip(s);
        const auto after_first=s.rng;reject_state(s,[&]{return ex::abort(s,id);},"abort after publish rejected");reject_state(s,[&]{return ex::finish(s,id);},"early finish rejected");
        reject_state(s,[&]{return ex::publish(s,id,0,out);},"duplicate first publish rejected");
        check(ex::publish(s,id,1,out)==ex::Error::none&&ex::equal(out,second),"ordered second packet");check(s.rng.words==after_first.words&&s.rng.byte_pointer==after_first.byte_pointer,"second publish draws nothing");roundtrip(s);
        reject_state(s,[&]{return ex::publish(s,id,1,out);},"duplicate second publish rejected");
        check(ex::finish(s,id)==ex::Error::none&&s.phase==ex::Phase::idle,"finish");roundtrip(s);
        check(s.transaction.identity.ticket==0&&s.last_ticket==id.ticket,"clear transaction retain ticket");
        p=packets(s.rng,variant);reject_state(s,[&]{return ex::admit(s,id,p);},"finished ticket reuse rejected");
        auto next_id=identity(2);const auto before_abort=s.rng;check(ex::admit(s,next_id,p)==ex::Error::none,"next admission");check(ex::abort(s,next_id)==ex::Error::none,"abort before publication");
        check(s.phase==ex::Phase::idle&&s.last_ticket==2&&s.rng.words==before_abort.words&&s.rng.byte_pointer==before_abort.byte_pointer,"abort keeps RNG consumes ticket");roundtrip(s);
        reject_state(s,[&]{return ex::admit(s,next_id,p);},"aborted ticket reuse rejected");
    }
    auto s=ready();s.last_ticket=std::numeric_limits<std::uint64_t>::max();p=packets(s.rng);reject_state(s,[&]{return ex::admit(s,id,p);},"ticket exhaustion");
    s=ready();for(unsigned field=0;field<8;++field){auto bad=id;switch(field){case 0:bad.ticket=0;break;case 1:bad.ticket=2;break;case 2:bad.entry_sp=0;break;case 3:bad.entry_sp|=1;break;case 4:bad.caller_ra=0;break;case 5:bad.caller_ra|=2;break;case 6:bad.raw_snapshot={};break;default:bad.ticket=std::numeric_limits<std::uint64_t>::max();break;}reject_state(s,[&]{return ex::admit(s,bad,p);},"bad admission identity");}
    for(unsigned field=0;field<8;++field){auto bad=p;switch(field){case 0:bad[0].kind=ex::PacketKind::absent;break;case 1:bad[1].kind=static_cast<ex::PacketKind>(2);break;case 2:bad[0].input.profile=kr::Profile::unknown;break;case 3:bad[1].input.unsupported_effects=1;break;case 4:bad[0].result.hit=!bad[0].result.hit;break;case 5:bad[1].result.pointer_after=0xffffffffu;break;case 6:bad[0].result.critical_raw_word=0;break;default:bad[0].input.adjusted_hit=256;break;}reject_state(s,[&]{return ex::admit(s,id,bad);},"invalid packet pair");}
}
static void codec_tests() {
    auto s=ready(126);const auto id=identity();const auto p=packets(s.rng,1);check(ex::admit(s,id,p)==ex::Error::none,"codec fixture admission");
    const auto good=encoded(s);check(ex::wire_size==896&&good[0]=='S'&&good[7]==0&&good[8]==1&&good[10]==32&&good[12]==0x80&&good[13]==3,"golden header endian");
    check(good[40]==1&&good[71]==32&&good[136]=='S'&&good[156]==126,"binding and nested ring offsets");
    check(good[296]==1&&good[304]==0&&good[305]==0xf0&&good[306]==0x1f&&good[307]==0x80,"ticket/SP endian");
    check(good[352]=='S'&&good[512]=='S'&&good[672]==1&&good[784]==1,"nested rings and packet offsets");
    for(std::size_t i=0;i<32;++i){auto b=good;if(i>=16&&i<28)continue;for(unsigned bit=0;bit<8;++bit){b=good;b[i]^=static_cast<std::uint8_t>(1u<<bit);reject_wire(b);}}
    for(const auto offset:{16u,20u,24u,28u}){auto b=good;put32(b,offset,0xffffffffu);reject_wire(b);}
    for(const auto offset:{156u,372u,532u})for(std::uint32_t v=127;v<160;++v){auto b=good;put32(b,offset,v);reject_wire(b);}
    for(const auto offset:{160u,376u,536u}){auto b=good;b[offset]=1;reject_wire(b);}
    for(const auto offset:{672u,784u}){auto b=good;put32(b,offset,2);reject_wire(b);}
    for(const auto offset:{728u,732u,736u,740u,744u,748u,752u,756u,760u,764u,768u,772u,776u,780u}){auto b=good;put32(b,offset,0xffffffffu);reject_wire(b);}
    for(std::size_t n=0;n<good.size();++n){std::vector<std::uint8_t> tiny(n==0?1:n,0);if(n)std::memcpy(tiny.data(),good.data(),n);auto out=ready();const auto before=object_bytes(out);check(ex::decode(tiny.data(),n,out)==ex::Error::wrong_size,"short wire size gate");check(object_bytes(out)==before,"short wire unchanged");}
    auto out=ready();const auto old=object_bytes(out);check(ex::decode(nullptr,good.size(),out)==ex::Error::null_data,"null wire");check(object_bytes(out)==old,"null unchanged");
    std::uint8_t one=0;check(ex::decode(&one,good.size()+1,out)==ex::Error::wrong_size,"overlong one-byte source rejected before read");
    std::array<std::uint8_t,ex::wire_size+1> unaligned{};std::copy(good.begin(),good.end(),unaligned.begin()+1);check(ex::decode(unaligned.data()+1,good.size(),out)==ex::Error::none&&ex::equal(out,s),"unaligned decode");
    for(std::size_t pos=0;pos<good.size();++pos)for(unsigned bit=0;bit<8;++bit){auto b=good;b[pos]^=static_cast<std::uint8_t>(1u<<bit);auto target=ready();const auto previous=object_bytes(target);const auto result=ex::decode(b.data(),b.size(),target);if(result==ex::Error::none){check(ex::validate(target)==ex::Error::none,"accepted mutation remains semantic valid");check(encoded(target)==b,"accepted mutation canonical");}else check(object_bytes(target)==previous,"all rejected bit mutations leave destination bytes");}
    auto invalid=s;invalid.transaction.after.words[0]^=1u;ex::Bytes destination{};destination.fill(0xA5);const auto destination_before=destination;check(ex::encode(invalid,destination)!=ex::Error::none&&destination==destination_before,"invalid encode atomic");
    invalid=s;invalid.rng.words[0]^=1u;check(ex::validate(invalid)!=ex::Error::none,"live prestate mismatch");
    ex::Packet delivered{};check(ex::publish(s,id,0,delivered)==ex::Error::none,"publish for mismatched active validation");invalid=s;invalid.rng.words[0]^=1u;check(ex::validate(invalid)!=ex::Error::none,"live after mismatch");
    invalid=ready();invalid.transaction.identity.ticket=1;check(ex::validate(invalid)!=ex::Error::none,"idle transaction must be empty");invalid=ex::State{};invalid.rng.words[0]=1;check(ex::validate(invalid)!=ex::Error::none,"absent bytes canonical");
}
static void boundary_tests() {
    auto s=ready();const auto id=identity();const auto p=packets(s.rng,2);ex::Boundary boundary{};
    check(!ex::snapshot_safe(s,boundary),"no materialized guest state");boundary.guest_state_materialized=true;check(ex::snapshot_safe(s,boundary),"idle materialized safe");
    for(unsigned phase=0;phase<4;++phase){
        if(phase==1)check(ex::admit(s,id,p)==ex::Error::none,"boundary admit");
        if(phase>=2){ex::Packet out{};check(ex::publish(s,id,phase-2,out)==ex::Error::none,"boundary publish");}
        boundary.active_continuation_verified=false;check(ex::snapshot_safe(s,boundary)==(phase==0),"active snapshot requires external verified continuation");
        boundary.active_continuation_verified=true;check(ex::snapshot_safe(s,boundary),"caller attested phase safe");boundary.native_host_context_active=true;check(!ex::snapshot_safe(s,boundary),"host scope exclusion");boundary.native_host_context_active=false;
        boundary.external_publish_in_flight=true;check(!ex::snapshot_safe(s,boundary),"external guest commit exclusion");boundary.external_publish_in_flight=false;
        const auto bytes=encoded(s);auto target=ready();const auto before=object_bytes(target);const auto result=ex::decode_compatible(bytes.data(),bytes.size(),binding(),target);
        check(result==(phase==0?ex::Error::none:ex::Error::active_restore_unsupported),"live restore defaults to idle only");if(phase)check(object_bytes(target)==before,"active restore rejection atomic");
    }
    check(ex::finish(s,id)==ex::Error::none,"boundary finish");const auto bytes=encoded(s);auto target=ready();auto b=binding();b.rules[0]^=1u;
    reject_state(target,[&]{return ex::decode_compatible(bytes.data(),bytes.size(),b,target);},"wrong runtime binding");
    const auto absent=encoded(ex::State{});reject_state(target,[&]{return ex::decode_compatible(absent.data(),absent.size(),binding(),target);},"uninitialized live restore rejected");
    check(ex::decode_compatible(bytes.data(),bytes.size(),binding(),target)==ex::Error::none&&ex::equal(s,target),"idle compatible restore");
}
int main(){lifecycle_tests();codec_tests();boundary_tests();std::printf("PASS %llu checks; pure two-normal-packet transaction and portable wire; fingerprint=%016llx\n",static_cast<unsigned long long>(checks),static_cast<unsigned long long>(wire_fingerprint));}

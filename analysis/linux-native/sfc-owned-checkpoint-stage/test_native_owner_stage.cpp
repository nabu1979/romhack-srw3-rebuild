// Synthetic title values only; no ROM, save, guest memory or game execution.
#include "native_owner_stage.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
namespace s=srw3::sfc_owned_checkpoint_stage;
namespace c=s::codec;
namespace n=c::native;
namespace r=srw3::sfc_resolution;
static unsigned long long checks;
#define CHECK(x) do {++checks;if(!(x)){std::fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);std::exit(1);}}while(0)
template<class T>static auto bytes(const T& x){std::array<unsigned char,sizeof(T)> a{};std::memcpy(a.data(),&x,sizeof x);return a;}
static c::Digest digest(unsigned k){c::Digest d{};for(unsigned i=0;i<32;++i)d[i]=static_cast<std::uint8_t>(k+17u*i);return d;}
static c::State title(unsigned pointer=0){c::State v{};v.profile=c::Profile::native_fixed_mixed_v1;v.phase=c::Phase::idle;
    v.identity={digest(1),digest(2),digest(3),digest(4),digest(5)};v.rng.byte_pointer=pointer;
    for(unsigned i=0;i<64;++i)v.rng.words[i]=static_cast<std::uint16_t>(0x9876u+193u*i);
    return v;}
static c::State retired(bool after){auto v=title(28);v.profile=c::Profile::native_fixed_post_enemy_once_v1;
    v.phase=c::Phase::terminal;v.terminal=c::Terminal::owned_death;v.owned_completed=2;v.last_owned_ticket=2;
    v.last_epoch=after?4u:3u;v.any_reference_seen=true;v.reference_touched_fixed_actor=true;
    v.owned_enemy_retired=true;v.post_death_reference_completed=after;
    auto& a=v.retired;a.present=true;a.token.epoch=3;a.token.owned_ticket=2;a.token.route=n::Route::owned;
    a.token.battle.actors=n::fixed_actors;a.token.battle.occupied_rows_verified=true;a.token.battle.ordinary_dispatch_verified=true;
    a.token.battle.entry_sp=0x801abc00u;a.token.battle.caller_ra=0x80093528u;a.token.battle.raw_identity=digest(7);a.token.admitted_snapshot=digest(8);
    a.roots={0x80100000u,0x80110000u,0x80120000u};a.unit=a.roots[0]+16u*62;a.robot=a.roots[1]+30u*22;a.pilot=a.roots[2]+12u*22;return v;}
static s::Boundary boundary(){return {{true,false,false,false,false},false,true};}
static s::runtime::State staged(const c::State& v){c::NativeStage a{};CHECK(c::stage_native(v,{v.profile,v.identity},a)==c::Error::none);
    s::runtime::State t{};t.model=a.model;t.retired_enemy=a.retired;return t;}
static void positive(const c::State& v){
    auto live=staged(v); // These are inactive admission caches intentionally retained by cleanup.
    live.raw.count=123;live.raw.fields[0]={0x80123400u,55,4};live.raw_seal=digest(19);live.selected_ws={123,456};
    live.commit.entry_sp=0x801abc00u;live.commit.roots[0]=0x80100000u;
    c::Bytes wire{};CHECK(s::capture_native(live,v.identity.implementation,boundary(),wire)==s::Error::none);
    auto out=live;CHECK(s::prepare_native(wire.data(),wire.size(),{v.profile,v.identity},out)==s::Error::none);
    CHECK(out.raw.count==0&&out.raw.fields[0].address==0&&out.raw.fields[0].value==0&&out.raw.fields[0].width==0);
    CHECK(out.raw_seal==c::Digest{});CHECK(out.selected_ws==decltype(out.selected_ws){});
    CHECK(!out.commit.active&&out.commit.entry_sp==0&&out.commit.roots==decltype(out.commit.roots){});
    CHECK(out.cleanup.phase==n::cleanup::Phase::absent);CHECK(n::equal(out.cleanup.token,{}));
    c::Bytes again{};CHECK(s::capture_native(out,v.identity.implementation,boundary(),again)==s::Error::none);CHECK(again==wire);
    auto uninterrupted=v.rng,restored=out.model.rng;
    for(unsigned i=0;i<1024;++i){r::RngDraw a{},b{};CHECK(r::step_rng(uninterrupted,a)==r::Error::none);
        CHECK(r::step_rng(restored,b)==r::Error::none);CHECK(a.raw_word==b.raw_word&&a.pointer_before==b.pointer_before&&a.pointer_after==b.pointer_after);
        CHECK(uninterrupted.words==restored.words&&uninterrupted.byte_pointer==restored.byte_pointer);}
}
static void capture_bad(const s::runtime::State& live,s::Boundary b){c::Bytes out{};out.fill(0xa5);auto old=out;
    CHECK(s::capture_native(live,digest(5),b,out)!=s::Error::none);CHECK(out==old);}
static void negative(){
    auto v=title();auto live=staged(v);auto b=boundary();
    b.visual_scope_active=true;capture_bad(live,b);b=boundary();b.exact_checkpoint_verified=false;capture_bad(live,b);
    for(unsigned k=0;k<5;++k){b=boundary();switch(k){case 0:b.machine.guest_state_materialized=false;break;
        case 1:b.machine.native_host_context_active=true;break;case 2:b.machine.external_publish_in_flight=true;break;
        case 3:b.machine.cleanup_in_flight=true;break;default:b.machine.restore_in_flight=true;break;}capture_bad(live,b);}
    live.commit.active=true;capture_bad(live,boundary());live=staged(v);
    for(unsigned phase=1;phase<=10;++phase){live.cleanup.phase=static_cast<n::cleanup::Phase>(phase);capture_bad(live,boundary());}
    live=staged(v);for(unsigned phase=2;phase<=10;++phase){live.model.phase=static_cast<n::Phase>(phase);capture_bad(live,boundary());}
    live=staged(v);live.model.active.epoch=1;capture_bad(live,boundary());
    c::Bytes good{};CHECK(c::encode(v,good)==c::Error::none);
    s::runtime::State out=staged(retired(true));out.raw.count=99;const auto before=bytes(out);
    for(std::size_t size=0;size<good.size();++size){CHECK(s::prepare_native(good.data(),size,{v.profile,v.identity},out)!=s::Error::none);CHECK(bytes(out)==before);}
    for(std::size_t i=0;i<good.size();++i){auto bad=good;bad[i]^=0x80;auto e=s::prepare_native(bad.data(),bad.size(),{v.profile,v.identity},out);
        if(e!=s::Error::none)CHECK(bytes(out)==before);
        out=staged(retired(true));out.raw.count=99;}
    auto wrong=c::Expected{v.profile,v.identity};wrong.identity.implementation=digest(99);
    CHECK(s::prepare_native(good.data(),good.size(),wrong,out)!=s::Error::none);CHECK(bytes(out)==before);
    for(auto term:{c::Terminal::owned_death,c::Terminal::fixed_actor_lost_in_reference}){
        auto bad=title();bad.phase=c::Phase::terminal;bad.terminal=term;bad.owned_completed=term==c::Terminal::owned_death?2u:1u;
        bad.last_owned_ticket=bad.owned_completed;bad.last_epoch=3;bad.any_reference_seen=true;
        c::Bytes w{};CHECK(c::encode(bad,w)==c::Error::none);
        CHECK(s::prepare_native(w.data(),w.size(),{bad.profile,bad.identity},out)==s::Error::unsupported_terminal);CHECK(bytes(out)==before);
        capture_bad(staged(bad),boundary());}
    auto ext=title();ext.profile=c::Profile::external_prepared_idle_v1;ext.identity.cleanup_trace={};
    CHECK(c::encode(ext,good)==c::Error::none);CHECK(s::prepare_native(good.data(),good.size(),{ext.profile,ext.identity},out)==s::Error::unsupported_terminal);CHECK(bytes(out)==before);
}
int main(){CHECK(!s::runtime_connection_ready);
    for(unsigned pointer=0;pointer<128;pointer+=2){auto v=title(pointer);positive(v);v.owned_completed=1;v.last_owned_ticket=1;v.last_epoch=1;positive(v);}
    auto v=title();v.phase=c::Phase::terminal;v.terminal=c::Terminal::two_owned_complete;v.owned_completed=2;v.last_owned_ticket=2;v.last_epoch=2;positive(v);
    positive(retired(false));positive(retired(true));negative();
    std::printf("Native detached owner stage: %llu checks passed; RNG continuation exact; runtime unconnected\n",checks);
}

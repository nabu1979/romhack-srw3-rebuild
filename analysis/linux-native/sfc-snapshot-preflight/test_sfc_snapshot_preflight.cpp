// Synthetic bytes only. No runtime linkage, game execution or existing saves.
#include "sfc_snapshot_preflight.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <vector>
namespace p=srw3::sfc_snapshot_preflight;
namespace c=p::codec;
using Bytes=std::vector<std::uint8_t>;
static std::uint64_t checks=0;
#define CHECK(x) do {++checks;if(!(x)){std::fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);std::exit(1);}}while(0)
template<class T>static auto object_bytes(const T& x){std::array<unsigned char,sizeof(T)> b{};std::memcpy(b.data(),&x,sizeof(T));return b;}
static void put(Bytes& b,std::size_t at,std::uint64_t v,unsigned n=4){for(unsigned k=0;k<n;++k)b.at(at+k)=static_cast<std::uint8_t>(v>>(8u*k));}
static std::uint32_t get(const Bytes& b,std::size_t at){return std::uint32_t(b.at(at))|(std::uint32_t(b.at(at+1))<<8u)|(std::uint32_t(b.at(at+2))<<16u)|(std::uint32_t(b.at(at+3))<<24u);}
struct Writer {
    Bytes b;bool virtual_big_endian=false;
    explicit Writer(bool be=false):virtual_big_endian(be){}
    void scalar(std::uint64_t value,unsigned width=4){
        // Model scalar native storage on a big-endian machine independently of
        // production byte readers. No change to production's endian path.
        if(virtual_big_endian){std::array<std::uint8_t,8> host{};for(unsigned n=0;n<width;++n)host[width-1u-n]=static_cast<std::uint8_t>(value>>(8u*n));value=0;for(unsigned n=0;n<width;++n)value=(value<<8u)|host[n];}
        for(unsigned n=0;n<width;++n)b.push_back(static_cast<std::uint8_t>(value>>(8u*n)));
    }
    void zero(std::size_t n){b.insert(b.end(),n,0);}
    void repeat(std::size_t n,std::uint8_t v){b.insert(b.end(),n,v);}
};
static c::Digest digest(unsigned seed){c::Digest d{};for(unsigned i=0;i<32;++i)d[i]=static_cast<std::uint8_t>(seed+13u*i);return d;}
static c::State title(bool death=false,bool after=false){
    c::State s{};s.profile=death?c::Profile::native_fixed_post_enemy_once_v1:c::Profile::native_fixed_mixed_v1;
    s.identity={digest(1),digest(2),digest(3),digest(4),digest(5)};
    s.phase=c::Phase::idle;s.last_epoch=1;s.last_owned_ticket=1;s.owned_completed=1;
    s.rng.byte_pointer=18;for(unsigned i=0;i<64;++i)s.rng.words[i]=static_cast<std::uint16_t>(0x1234u+257u*i);
    if(death){
        s.phase=c::Phase::terminal;s.terminal=c::Terminal::owned_death;
        s.owned_completed=2;s.last_owned_ticket=2;s.last_epoch=after?3u:2u;
        s.any_reference_seen=after;s.reference_touched_fixed_actor=after;s.owned_enemy_retired=true;s.post_death_reference_completed=after;
        auto& r=s.retired;r.present=true;r.token.epoch=2;r.token.owned_ticket=2;r.token.route=c::native::Route::owned;
        r.token.battle.actors=c::native::fixed_actors;r.token.battle.occupied_rows_verified=r.token.battle.ordinary_dispatch_verified=true;
        r.token.battle.entry_sp=0x801abc00u;r.token.battle.caller_ra=0x80093528u;
        r.token.battle.raw_identity=digest(7);r.token.admitted_snapshot=digest(8);
        r.roots={0x80100000u,0x80110000u,0x80120000u};r.unit=r.roots[0]+16u*62u;r.robot=r.roots[1]+30u*22u;r.pilot=r.roots[2]+12u*22u;
    }
    CHECK(c::validate(s)==c::Error::none);return s;
}
static p::Expected expected(const c::State& s){
    p::Expected x{};x.domain=p::Domain::reset_devices_ntsc_2m_v1;
    x.build={0x12345678u,0x80010000u,0x13579bdfu,0x2468ace0u,0x87654321u,0x11223344u};
    x.title={s.profile,s.identity};x.checkpoint_code={0x24020082u,0x8c430000u,0x10200003u,0,0x0801a6b5u,0,0,0};return x;
}
static Bytes gpu(bool be){
    Writer w(be);
    for(unsigned i=0;i<36;++i){std::uint32_t v=0;if(i==24)v=1;if(i==30)v=0x200;if(i==31)v=0xc00;if(i==32)v=0x10;if(i==33)v=0x100;w.scalar(v);}
    w.zero(16u*4u);w.scalar(0);w.scalar(0);w.scalar(0xffffffffu);w.scalar(0xffffffffu);
    w.scalar(0,2);w.scalar(0);w.scalar(0);w.scalar(0,2);w.scalar(0);w.scalar(0);
    for(unsigned i=0;i<6;++i)w.scalar(0,2);
    w.scalar(0);w.scalar(0);
    for(unsigned i=0;i<6;++i)w.scalar(0,2);
    w.scalar(0);w.scalar(0x200);w.scalar(0);
    CHECK(w.b.size()==288);return w.b;
}
static Bytes dma(bool be){Writer w(be);for(unsigned i=0;i<21;++i)w.scalar(0);w.scalar(0x07654321);w.scalar(0);w.zero(3u*18u+44u+7u*9u);CHECK(w.b.size()==253);return w.b;}
static Bytes mdec(bool be){Writer w(be);w.scalar(2);w.zero(14u*4u);w.scalar(0,1);w.scalar(0,1);w.scalar(3,1);w.scalar(4,1);w.zero(4);w.repeat(128,1);w.zero(128);w.scalar(0);w.scalar(0);w.scalar(UINT64_MAX,8);CHECK(w.b.size()==340);return w.b;}
static Bytes cdrom(bool be){
    Writer w(be);w.scalar(0,1);w.scalar(2,1);w.scalar(0,1);w.scalar(31,1);w.scalar(0,1);
    w.zero(4u*4u);w.zero(16);w.scalar(0);w.zero(16);w.scalar(0);w.scalar(0);
    w.zero(2340);w.scalar(0);w.scalar(0);w.scalar(0);w.zero(2340);w.scalar(0xffffffffu);w.scalar(0);
    w.zero(12);w.scalar(0);w.scalar(0);w.zero(7);w.zero(3);w.scalar(0xffffffffu);w.scalar(0);
    w.scalar(0);w.scalar(0);w.scalar(0);w.scalar(0);w.scalar(0,1);w.scalar(0,1);w.scalar(0);w.zero(3);
    w.scalar(0);w.scalar(0);w.scalar(0);w.scalar(0);w.scalar(0);w.scalar(0);w.scalar(0,8);
    w.zero(16);w.repeat(3,255);w.scalar(0);w.scalar(1);w.scalar(1);w.scalar(32);
    w.scalar(0,1);w.scalar(0);w.scalar(0);w.scalar(0);w.scalar(0,1);w.zero(16);w.scalar(0);w.scalar(0);w.zero(2);
    CHECK(w.b.size()==4935);w.scalar(0x32464443u);w.zero(4u*4u);
    for(unsigned i=0;i<8;++i){w.zero(2340);w.scalar(0);w.scalar(0);}
    w.scalar(0x33464443u);w.scalar(0,1);CHECK(w.b.size()==23744);return w.b;
}
static void mcslot(Writer& w){w.scalar(0);w.scalar(0,1);w.scalar(0,2);w.zero(2);w.zero(128);w.scalar(0);w.scalar(0,1);w.scalar(8,1);}
static Bytes sio(bool be){
    Writer w(be);w.scalar(0,1);w.scalar(255,1);w.scalar(5,2);w.zero(6);
    w.zero(2);w.scalar(0,1);w.scalar(0);w.scalar(0);w.zero(8);w.zero(3);w.zero(2);w.scalar(65535,2);w.scalar(65535,2);
    CHECK(w.b.size()==38);w.scalar(0);w.scalar(0);w.scalar(0,1);w.scalar(0,2);w.zero(2);w.zero(128);w.scalar(0);w.scalar(0,1);w.scalar(8,1);
    mcslot(w);mcslot(w);w.scalar(0);CHECK(w.b.size()==475);
    w.scalar(0);w.scalar(0);w.scalar(0,1);w.scalar(0);w.scalar(0);w.scalar(0,1);w.zero(7u*4u);
    w.zero(3u*4u);w.zero(8);CHECK(w.b.size()==541);w.repeat(12,255);w.zero(4);w.zero(4);w.zero(2);w.scalar(1,1);w.scalar(1,1);
    CHECK(w.b.size()==565);return w.b;
}
struct Fixture {Bytes b; p::Expected x;std::array<std::size_t,p::section_count> offsets{};};
static std::size_t ix(p::Tag tag){for(std::size_t i=0;i<p::order.size();++i)if(p::order[i]==tag)return i;std::abort();}
static std::size_t at(const Fixture& f,p::Tag tag){return f.offsets[ix(tag)];}
static Fixture fixture(c::State s=title(),bool be=false){
    Fixture f{};f.x=expected(s);Writer w(be);
    for(auto v:{p::magic,p::version,f.x.build.bios_checksum,f.x.build.entry_pc,f.x.build.codegen_hash,f.x.build.abi_tag,f.x.build.implementation_key,20u,f.x.build.layout_cookie})w.scalar(v);
    for(std::size_t i=0;i<p::order.size();++i){const auto tag=p::order[i];Bytes b;
        switch(tag){
        case p::Tag::cpu:
            b.resize(524);put(b,8,0x800173b2u);put(b,12,0x82);put(b,112,0x8013bcf0u);put(b,116,0x801abc18u);put(b,124,0x80069af4u);put(b,128,p::checkpoint_pc);break;
        case p::Tag::ram:{
            b.resize(0x200000);auto rput=[&](std::uint32_t addr,std::uint32_t v,unsigned n=4){put(b,addr-0x80000000u,v,n);};
            for(std::size_t n=0;n<f.x.checkpoint_code.size();++n)put(b,p::checkpoint_pc-0x80000000u+4u*n,f.x.checkpoint_code[n]);
            rput(0x8013bf98u,5);rput(0x8013bf78u,0x800173b2u);rput(0x8013bf7cu,0x82);rput(0x800173b1u,0x82,1);
            for(unsigned n=0;n<5;++n)rput(0x80150d08u+4u*n,0x80017000u+n);
            const std::array<std::uint32_t,3> roots{{0x80100000u,0x80110000u,0x80120000u}};
            rput(0x8013bd28u,roots[0]);rput(0x8013bd34u,roots[1]);rput(0x8013bd38u,roots[2]);
            for(unsigned slot=0;slot<74;++slot)rput(roots[0]+16u*slot,255,1);
            for(std::size_t n=0;n<2;++n){const auto& k=c::native::fixed_actors[n];const bool removed=n==0&&s.owned_enemy_retired;
                const auto unit=roots[0]+16u*k.slot,robot=roots[1]+30u*k.row,pilot=roots[2]+12u*k.row;
                rput(unit,removed?255u:0u,1);rput(unit+2,k.row,1);rput(unit+8,255,1);
                rput(robot,removed?0u:k.robot,2);rput(robot+16,k.row,1);rput(robot+22,removed?0u:1234u,2);
                rput(pilot,removed?0u:k.pilot,2);rput(pilot+8,255,1);
            }break;}
        case p::Tag::spad:b.resize(1024);break;case p::Tag::irq:b.resize(12);break;case p::Tag::timer:b.resize(48);break;
        case p::Tag::clock:b.resize(8);put(b,0,0x0123456789abcdefull,8);break;
        case p::Tag::gpu:b=gpu(be);break;case p::Tag::vram:b.resize(0x100000);b[1]=0xab;break;
        case p::Tag::spu:b.resize(3316);break;case p::Tag::spuram:b.resize(0x80000);b[3]=0x12;break;
        case p::Tag::cdrom:b=cdrom(be);break;case p::Tag::dma:b=dma(be);break;case p::Tag::sio:b=sio(be);break;
        case p::Tag::mdec:b=mdec(be);break;case p::Tag::icache:for(unsigned n=0;n<1024;++n){Writer q(be);q.scalar(1);b.insert(b.end(),q.b.begin(),q.b.end());}break;
        case p::Tag::dirty:b.resize(64);break;case p::Tag::game_start:b.resize(4);put(b,0,1);break;
        case p::Tag::spucd:b.resize(4);break;
        case p::Tag::cputim:b.resize(48);put(b,0,0x12345678u);put(b,4,0x1020304u);b[41]=31;b[42]=32;b[43]=32;put(b,44,255);break;
        case p::Tag::title:{c::Bytes z{};CHECK(c::encode(s,z)==c::Error::none);b.assign(z.begin(),z.end());break;}
        }
        w.scalar(static_cast<std::uint32_t>(tag));w.scalar(0);w.scalar(b.size(),8);f.offsets[i]=w.b.size();w.b.insert(w.b.end(),b.begin(),b.end());
    }
    f.b=std::move(w.b);return f;
}
static void bad_frame(const Fixture& f,p::Error want,std::size_t size=0){
    p::Framing out{};out.bytes=123;out.sections[0].offset=456;const auto before=object_bytes(out);p::Diagnostic d{};
    const auto e=p::inspect_framing(f.b.data(),size?size:f.b.size(),f.x,out,&d);
    if(e!=want)std::fprintf(stderr,"framing wanted %s got %s\n",p::error_name(want),p::error_name(e));
    CHECK(e==want);CHECK(d.error==e);CHECK(object_bytes(out)==before);
}
static void bad_candidate(const Fixture& f,p::Error want){
    p::Candidate out{};out.clock=0x123456789abcdefull;out.title=title(true,true);const auto before=object_bytes(out);p::Diagnostic d{};
    const auto e=p::inspect_candidate(f.b.data(),f.b.size(),f.x,out,&d);
    if(e!=want)std::fprintf(stderr,"candidate wanted %s got %s at tag%u\n",p::error_name(want),p::error_name(e),d.tag);
    CHECK(e==want);CHECK(d.error==e);CHECK(object_bytes(out)==before);
}
static std::uint64_t hash(const Bytes& b){std::uint64_t h=14695981039346656037ull;for(auto v:b){h^=v;h*=1099511628211ull;}return h;}
static void positives(){
    CHECK(!p::runtime_connection_ready&&!p::atomic_restore_implemented);
    for(auto s:{title(),title(true),title(true,true)}){const auto f=fixture(s);const auto be=fixture(s,true);CHECK(f.b==be.b);
        p::Candidate out{};p::Diagnostic d{};CHECK(p::inspect_candidate(f.b.data(),f.b.size(),f.x,out,&d)==p::Error::none);
        CHECK(c::equal(out.title,s));CHECK(out.clock==0x0123456789abcdefull);CHECK(out.framing.bytes==f.b.size());
        for(std::size_t i=0;i<p::section_count;++i)CHECK(out.framing.sections[i].offset==f.offsets[i]);
        Bytes unaligned(1,0xa5);unaligned.insert(unaligned.end(),f.b.begin(),f.b.end());CHECK(p::inspect_candidate(unaligned.data()+1,f.b.size(),f.x,out)==p::Error::none);
    }
    auto s=title();s.phase=c::Phase::terminal;s.terminal=c::Terminal::two_owned_complete;s.owned_completed=2;s.last_owned_ticket=2;s.last_epoch=2;
    auto f=fixture(s);p::Candidate out{};CHECK(p::inspect_candidate(f.b.data(),f.b.size(),f.x,out)==p::Error::none);
    std::printf("synthetic bundle bytes=%zu fingerprint=%016llx\n",f.b.size(),static_cast<unsigned long long>(hash(f.b)));
}
static void headers(){
    auto f=fixture();const auto original=f.b;
    for(std::size_t offset:{0u,4u,8u,12u,16u,20u,24u,28u,32u}){
        f.b=original;f.b[offset]^=1;const auto want=offset==0?p::Error::bad_magic:offset==4?p::Error::unsupported_version:offset==28?p::Error::wrong_section_count:p::Error::incompatible_build;
        for(std::size_t cap=0;cap<=32;++cap){std::array<char,34> reason{};reason.fill('x');CHECK(p::check_header(f.b.data(),f.b.size(),f.x,reason.data(),cap)==want);CHECK(reason[cap]=='x');CHECK(p::check_header(f.b.data(),f.b.size(),f.x,nullptr,cap)==want);}
        bad_frame(f,want);
    }
    f.b=original;for(std::uint32_t ver:{0u,7u,8u,9u,11u,UINT32_MAX}){put(f.b,4,ver);bad_frame(f,p::Error::unsupported_version);}f.b=original;
    p::Framing out{};const auto before=object_bytes(out);
    CHECK(p::inspect_framing(nullptr,original.size(),f.x,out)==p::Error::null_data);CHECK(object_bytes(out)==before);
    CHECK(p::inspect_framing(original.data(),p::max_bundle_bytes+1,f.x,out)==p::Error::too_large);CHECK(object_bytes(out)==before);
    for(std::size_t n=0;n<36;++n){CHECK(p::inspect_framing(original.data(),n,f.x,out)==p::Error::truncated);CHECK(object_bytes(out)==before);}
    auto x=f.x;x.domain=p::Domain::unknown;CHECK(p::check_header(original.data(),original.size(),x)==p::Error::invalid_expected);
    x=f.x;x.title.profile=c::Profile::external_prepared_idle_v1;CHECK(p::check_header(original.data(),original.size(),x)==p::Error::invalid_expected);
    x=f.x;x.title.identity.source={};CHECK(p::check_header(original.data(),original.size(),x)==p::Error::invalid_expected);
    x=f.x;x.checkpoint_code={};CHECK(p::check_header(original.data(),original.size(),x)==p::Error::invalid_expected);
}
static void framing(){
    auto f=fixture();const auto good=f.b;
    for(std::size_t i=0;i<p::section_count;++i){const auto header=f.offsets[i]-16;
        for(auto tag:{0u,17u,19u,23u,0x80000016u,UINT32_MAX}){f.b=good;put(f.b,header,tag);bad_frame(f,p::Error::unknown_section);}
        if(i){f.b=good;put(f.b,header,static_cast<std::uint32_t>(p::order[0]));bad_frame(f,p::Error::duplicate_section);}
        if(i+1<p::section_count){f.b=good;put(f.b,header,static_cast<std::uint32_t>(p::order[i+1]));bad_frame(f,p::Error::section_order);}
        for(auto flags:{1u,2u,3u,0x80000000u,UINT32_MAX}){f.b=good;put(f.b,header+4,flags);bad_frame(f,p::Error::unsupported_flags);}
        const auto len=get(good,header+8);for(auto n:{std::uint64_t(0),std::uint64_t(len-1),std::uint64_t(len+1),UINT64_MAX}){f.b=good;put(f.b,header+8,n,8);bad_frame(f,p::Error::section_length);}
        f.b=good;for(std::size_t n=header;n<f.offsets[i];++n)bad_frame(f,p::Error::truncated,n);
        bad_frame(f,p::Error::truncated,f.offsets[i]);bad_frame(f,p::Error::truncated,f.offsets[i]+len-1);
    }
    f.b=good;f.b.push_back(0);bad_frame(f,p::Error::trailing_bytes);
    f.b=good;put(f.b,28,19);bad_frame(f,p::Error::wrong_section_count);
    // Flip every bit of every structural byte; no canonical header/section
    // record has free bits in this strict domain.
    f.b=good;std::vector<std::size_t> structural;for(std::size_t n=0;n<36;++n)structural.push_back(n);
    for(auto pos:f.offsets)for(std::size_t n=pos-16;n<pos;++n)structural.push_back(n);
    p::Framing out{};out.bytes=987;const auto before=object_bytes(out);
    for(auto n:structural)for(unsigned bit=0;bit<8;++bit){f.b[n]^=static_cast<std::uint8_t>(1u<<bit);CHECK(p::inspect_framing(f.b.data(),f.b.size(),f.x,out)!=p::Error::none);CHECK(object_bytes(out)==before);f.b[n]^=static_cast<std::uint8_t>(1u<<bit);}
}
static void payloads(){
    auto f=fixture();
    // Every byte in every reset-shaped device template is checked, including
    // FIFO/reserved/padding-like bytes which legacy validators ignored.
    for(auto tag:{p::Tag::irq,p::Tag::timer,p::Tag::gpu,p::Tag::spu,p::Tag::dma,p::Tag::mdec,p::Tag::icache,p::Tag::spucd,p::Tag::cdrom,p::Tag::sio}){
        const auto i=ix(tag),begin=f.offsets[i],end=(i+1<p::section_count?f.offsets[i+1]-16:f.b.size());
        p::Candidate out{};out.clock=11;const auto before=object_bytes(out);
        for(std::size_t n=begin;n<end;++n){f.b[n]^=1;p::Diagnostic d{};CHECK(p::inspect_candidate(f.b.data(),f.b.size(),f.x,out,&d)==p::Error::unsupported_payload);CHECK(d.tag==static_cast<std::uint32_t>(tag));CHECK(object_bytes(out)==before);f.b[n]^=1;}
    }
    const auto base=f.b;for(auto n:{0u,20u,32u,224u,400u,448u,623u}){f.b=base;f.b[at(f,p::Tag::title)+n]^=0x80;bad_candidate(f,p::Error::title_invalid);}
    f.b=base;put(f.b,at(f,p::Tag::game_start),0);bad_candidate(f,p::Error::unsupported_payload);
    f.b=base;const auto timing=at(f,p::Tag::cputim);
    for(std::size_t n:{41u,42u,43u}){f.b=base;f.b[timing+n]=255;bad_candidate(f,p::Error::invalid_cpu_timing);}
    f.b=base;put(f.b,timing+44,256);bad_candidate(f,p::Error::invalid_cpu_timing);
    f.b=base;put(f.b,at(f,p::Tag::clock),UINT64_MAX,8);bad_candidate(f,p::Error::invalid_cpu_timing);
    auto s=title();s.last_epoch=s.last_owned_ticket=s.owned_completed=0;f=fixture(s);bad_candidate(f,p::Error::unsupported_title_state);
    s=title();s.phase=c::Phase::terminal;s.terminal=c::Terminal::fixed_actor_lost_in_reference;s.any_reference_seen=true;s.last_epoch=2;f=fixture(s);bad_candidate(f,p::Error::unsupported_title_state);
}
static void checkpoints(){
    auto f=fixture();const auto original=f.b;const auto cpu=at(f,p::Tag::cpu),ram=at(f,p::Tag::ram);
    for(auto n:{0u,8u,12u,112u,116u,124u,128u}){f.b=original;f.b[cpu+n]^=1;bad_candidate(f,p::Error::invalid_checkpoint);}
    for(auto addr:{0x80069ad4u,0x800173b1u,0x8013bf98u,0x8013bf78u,0x8013bf7cu,0x8013bd28u,0x8013bd34u,0x8013bd38u}){f.b=original;f.b[ram+addr-0x80000000u]^=1;bad_candidate(f,p::Error::invalid_checkpoint);}
    for(auto root:{0u,0x7ffffffcu,0x801ffffcu,UINT32_MAX}){f.b=original;put(f.b,ram+0x13bd28u,root);bad_candidate(f,p::Error::invalid_checkpoint);}
    f.b=original;put(f.b,ram+0x13bd34u,0x80100000u);bad_candidate(f,p::Error::invalid_checkpoint);
    f.b=original;put(f.b,ram+0x150d08u,0);bad_candidate(f,p::Error::invalid_checkpoint);
    f.b=original;f.b[at(f,p::Tag::dirty)+13]^=2;bad_candidate(f,p::Error::invalid_checkpoint); // PC page0x69 -> bitmap bit105.
    f.b=original;put(f.b,ram+0x110000u+30u*22u+22u,0,2);bad_candidate(f,p::Error::invalid_checkpoint);
    auto death=fixture(title(true));put(death.b,at(death,p::Tag::ram)+0x100000u+16u*62u,0,1);bad_candidate(death,p::Error::invalid_checkpoint);
    death=fixture(title(true));put(death.b,at(death,p::Tag::ram)+0x110000u+30u*22u+22u,1,2);bad_candidate(death,p::Error::invalid_checkpoint);
}
static void fuzz(){
    auto f=fixture();std::uint32_t seed=0x5d24e719u;auto random=[&](){seed^=seed<<13u;seed^=seed>>17u;seed^=seed<<5u;return seed;};
    for(unsigned trial=0;trial<5000;++trial){const auto n=static_cast<std::size_t>(random())%f.b.size();const auto saved=f.b[n];f.b[n]^=static_cast<std::uint8_t>((random()%255u)+1u);
        p::Candidate out{};out.clock=17;const auto before=object_bytes(out);const auto e=p::inspect_candidate(f.b.data(),f.b.size(),f.x,out);
        if(e!=p::Error::none)CHECK(object_bytes(out)==before);else {CHECK(out.framing.bytes==f.b.size());CHECK(c::validate(out.title)==c::Error::none);}
        f.b[n]=saved;
    }
}
int main(){positives();headers();framing();payloads();checkpoints();fuzz();std::printf("PASS %llu checks (framing + reset-template candidate only; no restore)\n",static_cast<unsigned long long>(checks));}

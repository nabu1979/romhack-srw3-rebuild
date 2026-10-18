// Entirely synthetic fixtures. No ROM, personal save, guest execution or files.
#include "sfc_save_codec.hpp"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <limits>
#include <vector>
namespace c=srw3::sfc_save_codec;
namespace m=c::native;
namespace e=c::exchange;
namespace r=srw3::sfc_resolution;
namespace l=srw3::sfc_lethal_contract;
namespace p=srw3::sfc_owned_packet;
static std::uint64_t checks=0, fingerprint=14695981039346656037ull;
#define CHECK(x) do { ++checks; if(!(x)){std::fprintf(stderr,"FAIL %d: %s\n",__LINE__,#x);std::exit(1);} } while(0)
template<class T>static auto object_bytes(const T& x){
    // Test rejection atomicity only. Never used as wire serialization.
    std::array<unsigned char,sizeof(T)> bytes{};std::memcpy(bytes.data(),&x,sizeof(T));return bytes;
}
static c::Digest digest(unsigned seed){c::Digest d{};for(unsigned i=0;i<32;++i)d[i]=static_cast<std::uint8_t>((seed+17u*i)&255u);return d;}
static c::Boundary safe(){return {true,false,false,false,false};}
static c::Expected expected(const c::State& s){return {s.profile,s.identity};}
static r::RngState rng(unsigned pointer=0){r::RngState v{};v.byte_pointer=pointer;for(unsigned i=0;i<64;++i)v.words[i]=static_cast<std::uint16_t>(0x1234u+257u*i);return v;}
static m::Binding binding(){return {digest(1),digest(2),digest(3),digest(4)};}
static c::State base(c::Profile profile=c::Profile::native_fixed_mixed_v1,unsigned pointer=0){
    c::State s{};s.profile=profile;s.identity={digest(1),digest(2),digest(3),digest(4),digest(5)};
    if(profile==c::Profile::external_prepared_idle_v1)s.identity.cleanup_trace={};
    s.phase=c::Phase::idle;s.rng=rng(pointer);CHECK(c::validate(s)==c::Error::none);return s;
}
static c::State terminal(bool after=false){
    auto s=base(c::Profile::native_fixed_post_enemy_once_v1,18);s.phase=c::Phase::terminal;s.terminal=c::Terminal::owned_death;
    s.owned_completed=2;s.last_owned_ticket=2;s.last_epoch=after?4u:3u;
    s.any_reference_seen=true;s.reference_touched_fixed_actor=true;s.owned_enemy_retired=true;s.post_death_reference_completed=after;
    auto& a=s.retired;a.present=true;a.token.epoch=3;a.token.owned_ticket=2;a.token.route=m::Route::owned;
    a.token.battle.actors=m::fixed_actors;a.token.battle.occupied_rows_verified=a.token.battle.ordinary_dispatch_verified=true;
    a.token.battle.entry_sp=0x801abc00u;a.token.battle.caller_ra=0x80093528u;
    a.token.battle.raw_identity=digest(7);a.token.admitted_snapshot=digest(8);
    a.roots={0x80100000u,0x80110000u,0x80120000u};a.unit=a.roots[0]+16u*62;a.robot=a.roots[1]+30u*22;a.pilot=a.roots[2]+12u*22;
    CHECK(c::validate(s)==c::Error::none);return s;
}
static void hash(const c::Bytes& b){for(auto v:b){fingerprint^=v;fingerprint*=1099511628211ull;}}
static c::Bytes encoded(const c::State& s){c::Bytes b{};CHECK(c::encode(s,b)==c::Error::none);return b;}
static void roundtrip(const c::State& s){
    auto b=encoded(s);hash(b);c::State out=terminal();CHECK(c::decode(b.data(),b.size(),expected(s),out)==c::Error::none);
    CHECK(c::equal(s,out));CHECK(encoded(out)==b);
    if(s.profile==c::Profile::external_prepared_idle_v1){
        e::State stage{};CHECK(c::stage_external(out,expected(s),stage)==c::Error::none);
        c::State copy{};CHECK(c::capture_external(stage,s.identity.implementation,safe(),copy)==c::Error::none);CHECK(c::equal(copy,s));
    }else{
        c::NativeStage stage{};CHECK(c::stage_native(out,expected(s),stage)==c::Error::none);
        c::State copy{};CHECK(c::capture_native(stage.model,stage.retired,s.identity.implementation,safe(),copy)==c::Error::none);CHECK(c::equal(copy,s));
        CHECK(m::equal(stage.model.active,{}));CHECK(stage.model.phase==m::Phase::idle||stage.model.phase==m::Phase::terminal);
    }
}
static void put16(c::Bytes& b,std::size_t pos,std::uint32_t x){for(unsigned k=0;k<2;++k)b[pos+k]=static_cast<std::uint8_t>(x>>(8u*k));}
static void put32(c::Bytes& b,std::size_t pos,std::uint32_t x){for(unsigned k=0;k<4;++k)b[pos+k]=static_cast<std::uint8_t>(x>>(8u*k));}
static void put64(c::Bytes& b,std::size_t pos,std::uint64_t x){for(unsigned k=0;k<8;++k)b[pos+k]=static_cast<std::uint8_t>(x>>(8u*k));}
static void badwire(const c::Bytes& b,const c::Expected& x,c::Error want){
    auto out=terminal(true);const auto before=object_bytes(out);const auto got=c::decode(b.data(),b.size(),x,out);
    if(got!=want)std::fprintf(stderr,"expected %s, got %s\n",c::error_name(want),c::error_name(got));
    CHECK(got==want);CHECK(object_bytes(out)==before);
}
static void badstate(const c::State& s){c::Bytes b{};b.fill(0xa5);const auto before=b;CHECK(c::encode(s,b)!=c::Error::none);CHECK(b==before);}
static void positives(){
    for(unsigned pointer=0;pointer<128;pointer+=2){
        for(auto profile:{c::Profile::external_prepared_idle_v1,c::Profile::native_fixed_mixed_v1,c::Profile::native_fixed_post_enemy_once_v1}){
            auto s=base(profile,pointer);roundtrip(s);s.rng.words={};roundtrip(s);
            if(profile==c::Profile::external_prepared_idle_v1){s.external_ticket=std::numeric_limits<std::uint64_t>::max();roundtrip(s);continue;}
            s.owned_completed=1;s.last_owned_ticket=1;s.last_epoch=1;roundtrip(s);
            s.any_reference_seen=true;s.reference_touched_fixed_actor=true;s.last_epoch=0x123456789abcdef0ull;roundtrip(s);
            s.last_epoch=std::numeric_limits<std::uint64_t>::max();roundtrip(s);
            s.phase=c::Phase::terminal;s.terminal=c::Terminal::two_owned_complete;s.owned_completed=2;s.last_owned_ticket=2;roundtrip(s);
            s.terminal=c::Terminal::fixed_actor_lost_in_reference;s.owned_completed=1;s.last_owned_ticket=1;roundtrip(s);
            s.terminal=c::Terminal::owned_death;s.owned_completed=2;s.last_owned_ticket=2;roundtrip(s); // Model-side allied death terminal; live adapter still rejects that path.
        }
    }
    roundtrip(terminal());roundtrip(terminal(true));
}
static void wire_negatives(){
    const auto s=terminal();const auto x=expected(s);const auto valid=encoded(s);
    auto b=valid;b[0]^=1;badwire(b,x,c::Error::bad_magic);
    b=valid;put16(b,8,2);badwire(b,x,c::Error::unsupported_schema);
    for(std::size_t at:{10u,12u,16u}){b=valid;b[at]^=1;badwire(b,x,c::Error::bad_header);}
    b=valid;put32(b,20,0);badwire(b,x,c::Error::unknown_profile);
    b=valid;put32(b,20,99);badwire(b,x,c::Error::unknown_profile);
    b=valid;put16(b,24,3);badwire(b,x,c::Error::missing_section);
    b=valid;put16(b,24,5);badwire(b,x,c::Error::missing_section);
    b=valid;put16(b,26,0);badwire(b,x,c::Error::bad_initialization);
    b=valid;put16(b,26,2);badwire(b,x,c::Error::bad_initialization);
    for(std::size_t at:{28u,29u,30u,31u}){b=valid;b[at]=1;badwire(b,x,c::Error::nonzero_reserved);}
    for(std::size_t at:{32u,208u,384u,448u}){
        b=valid;put32(b,at,0);badwire(b,x,c::Error::unknown_section);
        b=valid;put32(b,at,5);badwire(b,x,c::Error::unknown_section);
        for(std::size_t off:{4u,6u}){b=valid;b[at+off]^=1;badwire(b,x,c::Error::section_schema);}
        for(auto length:{0u,159u,161u,0xffffffffu}){b=valid;put32(b,at+8,length);badwire(b,x,c::Error::section_length);}
        for(std::size_t off:{12u,13u,14u,15u}){b=valid;b[at+off]=1;badwire(b,x,c::Error::nonzero_reserved);}
    }
    b=valid;put32(b,208,1);badwire(b,x,c::Error::duplicate_section);
    b=valid;put32(b,384,2);badwire(b,x,c::Error::duplicate_section);
    b=valid;put32(b,448,3);badwire(b,x,c::Error::duplicate_section);
    // Reorder same-sized identity and RNG records: exact lengths still hold.
    b=valid;std::swap_ranges(b.begin()+32,b.begin()+208,b.begin()+208);badwire(b,x,c::Error::section_order);
    for(std::size_t at:{48u,80u,112u,144u,176u}){
        b=valid;b[at]^=0x80;badwire(b,x,c::Error::incompatible_identity);
        b=valid;std::fill(b.begin()+static_cast<std::ptrdiff_t>(at),b.begin()+static_cast<std::ptrdiff_t>(at+32),0);badwire(b,x,c::Error::missing_identity);
    }
    for(std::size_t at:{224u,232u,234u,236u,240u,248u}){b=valid;b[at]^=1;badwire(b,x,c::Error::invalid_rng);}
    for(auto ptr:{1u,127u,128u,0x10000u,0xffffffffu}){b=valid;put32(b,244,ptr);badwire(b,x,c::Error::invalid_rng);}
    for(auto phase:{0u,3u,4u,5u,6u,7u,8u,9u,10u,11u,0xffffffffu}){b=valid;put32(b,400,phase);badwire(b,x,c::Error::unsupported_phase);}
    b=valid;put32(b,404,99);badwire(b,x,c::Error::invalid_state);
    b=valid;put64(b,408,1);badwire(b,x,c::Error::invalid_state);
    b=valid;put64(b,416,1);badwire(b,x,c::Error::invalid_state);
    b=valid;put64(b,424,3);badwire(b,x,c::Error::invalid_state);
    b=valid;put32(b,432,3);badwire(b,x,c::Error::invalid_state);
    b=valid;put64(b,424,1);put32(b,432,1);put64(b,480,1);badwire(b,x,c::Error::invalid_state);
    b=valid;put32(b,436,16);badwire(b,x,c::Error::nonzero_reserved);
    for(std::size_t at=440;at<448;++at){b=valid;b[at]=1;badwire(b,x,c::Error::nonzero_reserved);}
    b=valid;put32(b,464,2);badwire(b,x,c::Error::invalid_receipt);
    b=valid;put32(b,468,4);badwire(b,x,c::Error::invalid_receipt);
    for(auto off:{8u,16u,24u,28u,32u,36u,40u,44u,48u,52u,56u,60u,64u,68u,136u,140u,144u,148u,152u,156u}){
        b=valid;put32(b,464u+off,0xffffffffu);badwire(b,x,c::Error::invalid_receipt);
    }
    b=valid;std::fill(b.begin()+536,b.begin()+568,0);badwire(b,x,c::Error::invalid_receipt);
    b=valid;std::fill(b.begin()+568,b.begin()+600,0);badwire(b,x,c::Error::invalid_receipt);
    auto wrong=x;wrong.profile=c::Profile::native_fixed_mixed_v1;badwire(valid,wrong,c::Error::incompatible_identity);
    wrong=x;wrong.identity.implementation={};badwire(valid,wrong,c::Error::missing_identity);
    wrong=x;wrong.profile=static_cast<c::Profile>(0xffffffffu);badwire(valid,wrong,c::Error::unknown_profile);
    const auto empty=base();b=encoded(empty);b[465]=1;badwire(b,expected(empty),c::Error::invalid_receipt);
}
static void bounds_and_mutations(){
    const auto s=terminal(true);const auto x=expected(s);const auto b=encoded(s);
    for(std::size_t size=0;size<c::wire_size;++size){
        // A genuinely short allocation catches accidental reads before size checks.
        std::vector<std::uint8_t> short_data(size?size:1,0);auto out=base();const auto before=object_bytes(out);
        CHECK(c::decode(short_data.data(),size,x,out)==c::Error::wrong_size);CHECK(object_bytes(out)==before);
    }
    for(std::size_t size:{c::wire_size+1,std::numeric_limits<std::size_t>::max()}){
        auto out=base();const auto before=object_bytes(out);std::uint8_t one=0;
        CHECK(c::decode(&one,size,x,out)==c::Error::wrong_size);CHECK(object_bytes(out)==before);
    }
    auto out=base();const auto before=object_bytes(out);CHECK(c::decode(nullptr,b.size(),x,out)==c::Error::null_data);CHECK(object_bytes(out)==before);
    std::array<std::uint8_t,c::wire_size+1> unaligned{};std::copy(b.begin(),b.end(),unaligned.begin()+1);
    CHECK(c::decode(unaligned.data()+1,b.size(),x,out)==c::Error::none);CHECK(c::equal(out,s));
    for(std::size_t byte=0;byte<b.size();++byte)for(unsigned bit=0;bit<8;++bit){
        auto changed=b;changed[byte]^=static_cast<std::uint8_t>(1u<<bit);out=base();const auto prior=object_bytes(out);
        const auto error=c::decode(changed.data(),changed.size(),x,out);
        if(error==c::Error::none){CHECK(c::validate(out)==c::Error::none);CHECK(encoded(out)==changed);}
        else CHECK(object_bytes(out)==prior);
    }
    // Deterministic bounded random mutations, never game RNG or entropy.
    std::uint32_t stream=0x13579bdfu;
    for(unsigned n=0;n<10000;++n){
        auto changed=b;
        for(unsigned k=0;k<1u+n%7u;++k){stream=1664525u*stream+1013904223u;const auto at=stream%c::wire_size;stream=1664525u*stream+1013904223u;changed[at]^=static_cast<std::uint8_t>(stream>>24u);}
        out=base();const auto prior=object_bytes(out);const auto error=c::decode(changed.data(),changed.size(),x,out);
        if(error==c::Error::none){CHECK(c::validate(out)==c::Error::none);CHECK(encoded(out)==changed);}
        else CHECK(object_bytes(out)==prior);
    }
}
static void state_negatives(){
    auto s=base();s.profile=c::Profile::unknown;badstate(s);
    s=base();s.phase=c::Phase::unknown;badstate(s);
    s=base();s.rng.byte_pointer=65536;badstate(s);
    s=base();s.identity.mapping={};badstate(s);
    s=base();s.identity.cleanup_trace={};badstate(s);
    s=base(c::Profile::external_prepared_idle_v1);s.identity.cleanup_trace=digest(1);badstate(s);
    s=base(c::Profile::external_prepared_idle_v1);s.last_epoch=1;badstate(s);
    s=base();s.terminal=c::Terminal::owned_death;badstate(s);
    s=base();s.any_reference_seen=true;badstate(s);
    s=base();s.reference_touched_fixed_actor=true;badstate(s);
    s=base();s.owned_completed=1;badstate(s);
    s=base();s.last_owned_ticket=1;badstate(s);
    s=base();s.owned_completed=2;s.last_owned_ticket=2;s.last_epoch=2;badstate(s);
    s=base();s.phase=c::Phase::terminal;badstate(s);
    s=base();s.phase=c::Phase::terminal;s.terminal=c::Terminal::two_owned_complete;badstate(s);
    s=base();s.phase=c::Phase::terminal;s.terminal=c::Terminal::owned_death;badstate(s);
    s=base();s.phase=c::Phase::terminal;s.terminal=c::Terminal::fixed_actor_lost_in_reference;badstate(s);
    s=terminal();s.owned_completed=1;s.last_owned_ticket=1;s.retired.token.owned_ticket=1;badstate(s);
    s=terminal();s.retired={};badstate(s);
    s=terminal();s.retired.token.epoch=2;badstate(s);
    s=terminal(true);s.retired.token.epoch=4;badstate(s);
    s=terminal();s.retired.roots[0]=0xfffffff0u;badstate(s);
    s=terminal();s.owned_enemy_retired=false;badstate(s);
    s=terminal();s.profile=c::Profile::native_fixed_mixed_v1;badstate(s);
    s=terminal(true);s.profile=c::Profile::native_fixed_mixed_v1;s.retired={};badstate(s);
    s=base();s.retired.token.epoch=1;badstate(s);
}
static void captures_and_stages(){
    auto s=base();c::NativeStage native{};CHECK(c::stage_native(s,expected(s),native)==c::Error::none);
    c::State out=terminal();const auto before=object_bytes(out);
    for(unsigned f=0;f<5;++f){auto b=safe();
        if(f==0)b.guest_state_materialized=false;
        if(f==1)b.native_host_context_active=true;
        if(f==2)b.external_publish_in_flight=true;
        if(f==3)b.cleanup_in_flight=true;
        if(f==4)b.restore_in_flight=true;
        CHECK(c::capture_native(native.model,native.retired,s.identity.implementation,b,out)==c::Error::unsafe_boundary);CHECK(object_bytes(out)==before);
    }
    CHECK(c::capture_native(native.model,native.retired,s.identity.implementation,{},out)==c::Error::unsafe_boundary);CHECK(object_bytes(out)==before);
    for(auto phase:{m::Phase::absent,m::Phase::admitted,m::Phase::evasion0,m::Phase::barrier0,m::Phase::published0,
        m::Phase::evasion1,m::Phase::barrier1,m::Phase::published1,m::Phase::committing,m::Phase::awaiting_cleanup,static_cast<m::Phase>(99)}){
        auto copy=native;copy.model.phase=phase;CHECK(c::capture_native(copy.model,copy.retired,s.identity.implementation,safe(),out)==c::Error::unsupported_phase);CHECK(object_bytes(out)==before);
    }
    for(unsigned field=0;field<15;++field){
        auto copy=native;auto& m=copy.model;
        if(field==0)m.active.epoch=1;
        if(field==1)m.live.hp[0]=1;
        if(field==2)m.live.fixed_fields_verified=true;
        if(field==3)m.admitted_input.current_hp[0]=1;
        if(field==4)m.admission_rng.words[0]=1;
        if(field==5)m.contract.final_hp[0]=1;
        if(field==6)m.commit_records.flags[0]=1;
        if(field==7)m.commit_entry_hp[0]=1;
        if(field==8)m.commit_finished_hp[0]=1;
        if(field==9)m.death_path=true;
        if(field==10)m.live.capture_epoch=1;
        if(field==11)m.live.gm_ammo=1;
        if(field==12)m.live.raw_snapshot=digest(8);
        if(field==13)m.commit_records.damage[0]=1;
        if(field==14)m.admitted_input.attacks[1].resolution.attacker_limit=1;
        CHECK(c::capture_native(m,copy.retired,s.identity.implementation,safe(),out)==c::Error::stale_transaction);CHECK(object_bytes(out)==before);
    }
    auto copy=native;copy.retired.token.epoch=1;CHECK(c::capture_native(copy.model,copy.retired,s.identity.implementation,safe(),out)==c::Error::invalid_receipt);CHECK(object_bytes(out)==before);
    s=terminal();CHECK(c::stage_native(s,expected(s),native)==c::Error::none);
    copy=native;copy.retired.binding.rules[0]^=1;CHECK(c::capture_native(copy.model,copy.retired,s.identity.implementation,safe(),out)==c::Error::invalid_receipt);CHECK(object_bytes(out)==before);
    copy=native;copy.retired.after_rng.words[0]^=1;CHECK(c::capture_native(copy.model,copy.retired,s.identity.implementation,safe(),out)==c::Error::invalid_receipt);CHECK(object_bytes(out)==before);
    auto wrong=expected(s);wrong.identity.implementation[0]^=1;const auto nb=object_bytes(native);
    CHECK(c::stage_native(s,wrong,native)==c::Error::incompatible_identity);CHECK(object_bytes(native)==nb);
    auto ext=base(c::Profile::external_prepared_idle_v1);e::State external{};CHECK(c::stage_external(ext,expected(ext),external)==c::Error::none);
    for(auto phase:{e::Phase::admitted,e::Phase::published_0,e::Phase::published_1}){
        auto x=external;x.phase=phase;CHECK(c::capture_external(x,ext.identity.implementation,safe(),out)==c::Error::unsupported_phase);CHECK(object_bytes(out)==before);
    }
    auto bad=external;bad.transaction.identity.ticket=1;CHECK(c::capture_external(bad,ext.identity.implementation,safe(),out)==c::Error::invalid_state);CHECK(object_bytes(out)==before);
    CHECK(c::capture_external(external,ext.identity.implementation,{},out)==c::Error::unsafe_boundary);CHECK(object_bytes(out)==before);
    const auto eb=object_bytes(external);CHECK(c::stage_external(s,expected(s),external)==c::Error::unknown_profile);CHECK(object_bytes(external)==eb);
    CHECK(c::stage_native(ext,expected(ext),native)==c::Error::unknown_profile);CHECK(object_bytes(native)==nb);
}
// Independent virtual-big-endian host storage. Numeric values are assembled
// from BE memory and serialized into LE; no production endian helper is used.
struct VirtualBE {
    c::Bytes b{};std::size_t pos=0;
    void integer(std::uint64_t value,unsigned width){
        std::array<std::uint8_t,8> memory{};
        for(unsigned n=0;n<width;++n)memory[width-1-n]=static_cast<std::uint8_t>(value>>(8u*n));
        for(unsigned n=0;n<width;++n)b[pos++]=memory[width-1-n];
    }
    template<std::size_t N>void bytes(const std::array<std::uint8_t,N>& x){for(auto v:x)b[pos++]=v;}
    std::uint64_t read(std::size_t at,unsigned width)const{
        std::array<std::uint8_t,8> memory{};
        for(unsigned n=0;n<width;++n)memory[width-1-n]=b[at+n];
        std::uint64_t value=0;for(unsigned n=0;n<width;++n)value=value*256u+memory[n];return value;
    }
};
static void virtual_big_endian(){
    const auto s=terminal(true);VirtualBE v{};
    v.bytes(std::array<std::uint8_t,8>{{'S','R','W','3','S','A','V',0}});
    v.integer(1,2);v.integer(32,2);v.integer(c::wire_size,4);v.integer(3,4);v.integer(3,4);v.integer(4,2);v.integer(1,2);v.integer(0,4);
    auto record=[&](unsigned tag,unsigned length){v.integer(tag,4);v.integer(1,2);v.integer(16,2);v.integer(length,4);v.integer(0,4);};
    record(1,160);v.bytes(s.identity.source);v.bytes(s.identity.rules);v.bytes(s.identity.mapping);v.bytes(s.identity.cleanup_trace);v.bytes(s.identity.implementation);
    record(2,160);v.bytes(std::array<std::uint8_t,8>{{'S','R','W','3','R','N','G',0}});
    v.integer(1,2);v.integer(32,2);v.integer(160,4);v.integer(1,4);v.integer(s.rng.byte_pointer,4);v.integer(0,8);for(auto word:s.rng.words)v.integer(word,2);
    record(3,48);v.integer(2,4);v.integer(2,4);v.integer(0,8);v.integer(s.last_epoch,8);v.integer(s.last_owned_ticket,8);v.integer(s.owned_completed,4);v.integer(15,4);v.integer(0,8);
    record(4,160);const auto& t=s.retired.token;v.integer(1,4);v.integer(3,4);v.integer(t.epoch,8);v.integer(t.owned_ticket,8);v.integer(1,4);v.integer(0,4);
    for(const auto& a:t.battle.actors){v.integer(a.slot,4);v.integer(a.row,4);v.integer(a.robot,4);v.integer(a.pilot,4);}
    v.integer(t.battle.entry_sp,4);v.integer(t.battle.caller_ra,4);v.bytes(t.battle.raw_identity);v.bytes(t.admitted_snapshot);
    for(auto root:s.retired.roots)v.integer(root,4);
    v.integer(s.retired.unit,4);v.integer(s.retired.robot,4);v.integer(s.retired.pilot,4);
    CHECK(v.pos==c::wire_size);CHECK(v.b==encoded(s));
    CHECK(v.read(416,8)==s.last_epoch);CHECK(v.read(424,8)==s.last_owned_ticket);CHECK(v.read(528,4)==t.battle.entry_sp);
    for(std::size_t i=0;i<64;++i)CHECK(v.read(256+2*i,2)==s.rng.words[i]);
    c::State out{};CHECK(c::decode(v.b.data(),v.b.size(),expected(s),out)==c::Error::none);CHECK(c::equal(s,out));
    // 64-bit high/low non-palindromic sentinel independent of small fixtures.
    const auto ext=base(c::Profile::external_prepared_idle_v1);auto high=ext;high.external_ticket=0x0123456789abcdefull;
    auto b=encoded(high);CHECK(b[408]==0xef&&b[415]==0x01);v.b=b;CHECK(v.read(408,8)==high.external_ticket);
    // Byte swapping a wire is NOT a supported big-endian file format.
    std::swap(b[8],b[9]);badwire(b,expected(high),c::Error::unsupported_schema);
}
static m::Battle battle(bool owned){
    m::Battle b{};b.actors=owned?m::fixed_actors:std::array<m::ActorKey,2>{{{10,12,30,40},{11,13,31,41}}};
    b.occupied_rows_verified=b.ordinary_dispatch_verified=true;b.entry_sp=0x80100000;b.caller_ra=0x80093528;b.raw_identity=digest(10);return b;
}
static m::Source source(){
    m::Source s{};s.verified_source=digest(1);s.attributes={0x40,0x120};s.values.tile={100,100};
    for(unsigned i=0;i<2;++i){auto& a=s.values.actors[i];a.selected=fixed_exchange::selections[i];a.grown.pilot={i==0?20u:12u,0,0,i==0?59u:54u,0};
        a.unit={5,i==0?115u:105u};a.weapon={20,i==0?153u:145u};a.joint_percent=a.weapon_percent=a.size_percent=100;}
    return s;
}
static m::CleanupWitness witness(const m::State& s){m::CleanupWitness w{};w.token=s.active;w.reviewed_trace=s.binding.cleanup_trace;
    w.subdispatcher_restored=w.vm_class6_dispatched=w.title_extension_returned=w.normal_script_resumed=true;return w;}
static void lifecycle(){
    m::State original{};r::RngState zero_rng{};CHECK(m::initialize(original,m::Policy::explicit_experimental_mixed_reference,binding(),zero_rng)==m::Error::none);
    const auto src=source();m::LiveCapture live{};live.capture_epoch=1;live.hp=live.maximum_hp={800,900};live.morale={100,100};live.en={91,80};
    live.linked_target={255,255};live.gm_ammo=8;live.fixed_fields_verified=true;live.raw_snapshot=digest(11);m::Token token{};
    CHECK(m::begin(original,battle(true),&src,&live,token)==m::Error::none);
    for(unsigned direction=0;direction<2;++direction){CHECK(m::evasion(original,token)==m::Error::none);CHECK(m::barrier(original,token)==m::Error::none);
        p::Packet packet{};CHECK(m::publish(original,token,direction,packet)==m::Error::none);}
    const l::ResultRecords records{original.contract.commit_flags,{original.contract.generated[0].arithmetic.damage_result,original.contract.generated[1].arithmetic.damage_result}};
    CHECK(m::commit_enter(original,token,records,original.live.hp)==m::Error::none);
    CHECK(m::commit_finish(original,token,records,original.contract.final_hp,{token.battle.entry_sp,token.battle.caller_ra,token.battle.caller_ra,0x6001,true})==m::Error::none);
    CHECK(m::complete_cleanup(original,token,witness(original))==m::Error::none);
    c::State snapshot{};CHECK(c::capture_native(original,{},digest(5),safe(),snapshot)==c::Error::none);
    CHECK(snapshot.owned_completed==1&&snapshot.last_epoch==1&&snapshot.rng.byte_pointer==8);roundtrip(snapshot);
    const auto b=encoded(snapshot);c::State decoded{};CHECK(c::decode(b.data(),b.size(),expected(snapshot),decoded)==c::Error::none);
    c::NativeStage restored{};CHECK(c::stage_native(decoded,expected(snapshot),restored)==c::Error::none);
    m::Token a{},z{};CHECK(m::begin(original,battle(false),nullptr,nullptr,a)==m::Error::none);
    CHECK(m::begin(restored.model,battle(false),nullptr,nullptr,z)==m::Error::none);CHECK(m::equal(a,z));
    for(auto* s:{&original,&restored.model}){
        CHECK(m::commit_enter(*s,s->active,{},{{100,200}})==m::Error::none);
        CHECK(m::commit_finish(*s,s->active,{},{{99,199}},{s->active.battle.entry_sp,s->active.battle.caller_ra,s->active.battle.caller_ra,0x6001,true})==m::Error::none);
        CHECK(m::complete_cleanup(*s,s->active,witness(*s))==m::Error::none);
    }
    c::State after_a{},after_z{};CHECK(c::capture_native(original,{},digest(5),safe(),after_a)==c::Error::none);
    CHECK(c::capture_native(restored.model,restored.retired,digest(5),safe(),after_z)==c::Error::none);CHECK(c::equal(after_a,after_z));
    // Restored terminal preserves one-use reference permission; model-only proof.
    auto terminal_state=terminal();c::NativeStage stage{};CHECK(c::stage_native(terminal_state,expected(terminal_state),stage)==c::Error::none);
    m::Token post{};CHECK(m::begin(stage.model,battle(false),nullptr,nullptr,post)==m::Error::none);CHECK(post.post_death_reference);
    CHECK(m::commit_enter(stage.model,post,{},{{100,200}})==m::Error::none);
    CHECK(m::commit_finish(stage.model,post,{},{{99,199}},{post.battle.entry_sp,post.battle.caller_ra,post.battle.caller_ra,0x6001,true})==m::Error::none);
    auto w=witness(stage.model);w.retired_enemy_preserved=true;w.fixed_pair_alive=false;
    CHECK(m::complete_cleanup(stage.model,post,w)==m::Error::none);
    c::State completed{};CHECK(c::capture_native(stage.model,stage.retired,digest(5),safe(),completed)==c::Error::none);CHECK(completed.post_death_reference_completed);roundtrip(completed);
    const auto stage_before=object_bytes(stage.model);CHECK(m::begin(stage.model,battle(false),nullptr,nullptr,post)!=m::Error::none);CHECK(object_bytes(stage.model)==stage_before);
}
int main(){positives();wire_negatives();bounds_and_mutations();state_negatives();captures_and_stages();virtual_big_endian();lifecycle();
    std::printf("sfc-save-codec: %llu checks passed; synthetic wire fingerprint %016llx\n",static_cast<unsigned long long>(checks),static_cast<unsigned long long>(fingerprint));}

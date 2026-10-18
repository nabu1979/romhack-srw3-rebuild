#include "reusable_owner.hpp"
// Reuse the unchanged, historically licensed self-authored fixture and regression
// tests. No ROM/BOOT bytes are copied into this test source.
#define main frozen_legacy_main
#include "../sfc-owned-trial/test_owned_trial.cpp"
#undef main
#include <filesystem>
#include <fstream>
#include <tuple>
#include <type_traits>
#include <fcntl.h>
#include <unistd.h>

namespace test_reusable {
namespace u=srw3::reusable_owner;
namespace b=srw3::card_rng;
namespace r=srw3::sfc_resolution;
unsigned long count=0;
#define VERIFY(x) do{++count;if(!(x))throw std::runtime_error(std::string("line ")+std::to_string(__LINE__)+": "+#x);}while(0)
bool eq(const r::RngState& a,const r::RngState& z){return std::tie(a.words,a.byte_pointer)==std::tie(z.words,z.byte_pointer);}
bool eq(const srw3::sfc_owned_packet::Packet& a,const srw3::sfc_owned_packet::Packet& z){
    const auto& p=a.arithmetic;const auto& q=z.arithmetic;
    return owner::equal(owner::Packet{owner::PacketKind::resolved_ordinary,{},a.resolution},owner::Packet{owner::PacketKind::resolved_ordinary,{},z.resolution})&&
      std::tie(p.after_defend,p.hit_stages_present,p.after_double,p.before_hp_cap,p.damage_result,p.lethal,p.sfc_reference_flags,a.ps1_flags)==
      std::tie(q.after_defend,q.hit_stages_present,q.after_double,q.before_hp_cap,q.damage_result,q.lethal,q.sfc_reference_flags,z.ps1_flags);
}
bool eq(const State& a,const State& z){
    if(!owner::equal(a.owner,z.owner)||a.raw.count!=z.raw.count||!eq(a.packets[0],z.packets[0])||!eq(a.packets[1],z.packets[1])||a.packet_seal!=z.packet_seal||a.stage!=z.stage)return false;
    for(std::size_t i=0;i<a.raw.fields.size();++i){const auto& p=a.raw.fields[i];const auto& q=z.raw.fields[i];if(std::tie(p.address,p.value,p.width)!=std::tie(q.address,q.value,q.width))return false;}
    const auto& p=a.commit;const auto& q=z.commit;
    return owner::equal(p.identity,q.identity)&&eq(p.rng,q.rng)&&
      std::tie(p.active,p.entry_sp,p.return_pc,p.outer_return,p.operand,p.saved,p.roots,p.units,p.robots,p.pilots,p.results,p.descriptors)==
      std::tie(q.active,q.entry_sp,q.return_pc,q.outer_return,q.operand,q.saved,q.roots,q.units,q.robots,q.pilots,q.results,q.descriptors);
}
bool eq(const u::View& a,const u::View& z){
    return std::tie(a.started,a.boot_generation,a.epoch,a.progress_generation,a.serial,a.phase,a.card)==std::tie(z.started,z.boot_generation,z.epoch,z.progress_generation,z.serial,z.phase,z.card)&&eq(a.rng,z.rng)&&u::equal(a.active,z.active)&&eq(a.card_before,z.card_before)&&eq(a.transaction,z.transaction);
}
bool eq(const Publication& a,const Publication& z){return std::tie(a.result_address,a.flags,a.damage,a.direction)==std::tie(z.result_address,z.flags,z.damage,z.direction);}
std::vector<std::uint8_t> read(const std::string& path){std::ifstream f(path,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
struct Dir {
    std::string path;int fd=-1;
    Dir(){char n[]=".build/owner-test-XXXXXX";auto p=::mkdtemp(n);VERIFY(p);path=p;fd=::open(path.c_str(),O_RDONLY|O_DIRECTORY|O_CLOEXEC);VERIFY(fd>=0);}
    ~Dir(){if(fd>=0)::close(fd);std::filesystem::remove_all(path);}
};
struct Entropy {
    unsigned calls=0;std::uint16_t value=0;
    static bool provide(void* p,std::uint16_t& out){auto& e=*static_cast<Entropy*>(p);++e.calls;out=e.value;return true;}
    b::StorageHooks hooks(){return {this,nullptr,provide};}
};
Fixture fixture(const std::vector<std::uint8_t>& boot){
    Fixture f;
    constexpr unsigned spans[]={0x21458,0x664,0x27e6c,0x644,0x2bd58,0x14d0,
      0x253dc,58,0x2b3b9,31,0x308e0,17,0x25096,62,0x29fe7,49,0x30627,17,
      0x11de2c,4,0x122770,8,0x11e4f,2,0x11eee,2};
    for(unsigned i=0;i<sizeof(spans)/sizeof(spans[0]);i+=2){const unsigned p=spans[i],n=spans[i+1],off=p-0x10000u+0x800u;VERIFY(off+n<=boot.size());std::copy_n(boot.data()+off,n,f.ram.data()+p);}
    return f;
}
template<class F>void reject(u::Owner& o,Fixture& f,F fn){
    const auto before=o.view();const auto ram=f.ram;const auto g=f.g;
    VERIFY(!fn());VERIFY(eq(o.view(),before));VERIFY(f.ram==ram&&f.g==g);
}
void stores(Fixture& f,const Publication& p){f.put(p.result_address,p.flags,2);f.put(p.result_address+2,p.damage,2);f.put(p.result_address+4,p.damage,2);}
void to_publication(u::Owner& o,Fixture& f,const u::Ticket& t,unsigned dir){
    f.at_e(dir);auto bad=f;bad.ram[0x21460]^=1;
    reject(o,bad,[&]{return o.evasion(t,bad.memory(),bad.g.data());});
    VERIFY(o.evasion(t,f.memory(),f.g.data()));
    f.at_b(dir);bad=f;bad.ram[0x21460]^=1;
    reject(o,bad,[&]{return o.barrier(t,bad.memory(),bad.g.data());});
    VERIFY(o.barrier(t,f.memory(),f.g.data()));f.at_p(dir);
}
void finish_exchange(u::Owner& o,Fixture& f,const u::Ticket& t){
    f.at_commit();auto bad=f;bad.ram[0x21460]^=1;
    reject(o,bad,[&]{return o.commit_enter(t,bad.memory(),bad.g.data());});
    VERIFY(o.commit_enter(t,f.memory(),f.g.data()));
    reject(o,f,[&]{return o.commit_finish(t,f.memory(),f.g.data(),ra);});
    VERIFY(o.view().phase==u::Phase::exchange);
    // This only models already-reviewed guest tail effects in synthetic RAM.
    f.state=o.view().transaction;f.model_commit_tail();const auto before=o.session().rng();
    auto invalid=f;invalid.g[2]^=1;reject(o,invalid,[&]{return o.commit_finish(t,invalid.memory(),invalid.g.data(),ra);});
    invalid=f;invalid.ram[0x21460]^=1;reject(o,invalid,[&]{return o.commit_finish(t,invalid.memory(),invalid.g.data(),ra);});
    VERIFY(o.commit_finish(t,f.memory(),f.g.data(),ra));VERIFY(o.view().phase==u::Phase::idle);
    VERIFY(eq(o.view().transaction,State{}));VERIFY(eq(o.session().rng(),before));
    reject(o,f,[&]{return o.commit_finish(t,f.memory(),f.g.data(),ra);});
}
u::Ticket exchange(u::Owner& o,Fixture& f,bool negatives,const u::Ticket& stale={}){
    u::Ticket t{};const auto initial=o.session().rng();const auto before_ram=f.ram;const auto before_g=f.g;
    VERIFY(o.prepare(f.memory(),f.g.data(),t));VERIFY(f.ram==before_ram&&f.g==before_g&&eq(o.session().rng(),initial));
    const auto prepared=o.view();const auto candidate=prepared.transaction.owner.transaction.after;
    // Independent oracle through the same frozen verified fixed-profile model,
    // supplied current Session RNG rather than a reset fixture.
    State reference{};VERIFY(initialize(reference,initial)==Error::none);VERIFY(admit(f.memory(),f.g.data(),f.source,reference)==Error::none);
    VERIFY(eq(reference,prepared.transaction));
    if(negatives){
        u::Ticket keep=t;reject(o,f,[&]{return o.prepare(f.memory(),f.g.data(),keep);});VERIFY(u::equal(keep,t));
        reject(o,f,[&]{return o.cancel_idle();});
        for(auto op:{b::CardOperation::save,b::CardOperation::load,b::CardOperation::cancel,b::CardOperation::import,b::CardOperation::rebind,b::CardOperation::new_campaign}){keep=t;reject(o,f,[&]{return o.begin_card(op,keep);});VERIFY(u::equal(keep,t));}
        reject(o,f,[&]{return o.evasion(stale,f.memory(),f.g.data());});
    }
    for(unsigned i=0;i<2;++i){
        to_publication(o,f,t,i);Publication out{11,22,33,44};const auto sentinel=out;
        if(negatives){
            auto bad=f;bad.g[21]^=1;reject(o,bad,[&]{return o.publish(t,bad.memory(),bad.g.data(),out);});VERIFY(eq(out,sentinel));
            bad=f;bad.put(0x80040000u+30*22+22,799,2);reject(o,bad,[&]{return o.publish(t,bad.memory(),bad.g.data(),out);});VERIFY(eq(out,sentinel));
            bad=f;bad.put(c+0x1d0+0x16,1,2);reject(o,bad,[&]{return o.publish(t,bad.memory(),bad.g.data(),out);});VERIFY(eq(out,sentinel));
            bad=f;bad.ram[0x21460]^=1;reject(o,bad,[&]{return o.publish(t,bad.memory(),bad.g.data(),out);});VERIFY(eq(out,sentinel));
            reject(o,f,[&]{return o.publish(stale,f.memory(),f.g.data(),out);});VERIFY(eq(out,sentinel));
        }
        const auto before=o.session().rng();VERIFY(o.publish(t,f.memory(),f.g.data(),out));
        VERIFY(out.direction==i&&eq(o.session().rng(),candidate));if(i)VERIFY(eq(before,o.session().rng()));
        stores(f,out);if(negatives)reject(o,f,[&]{return o.publish(t,f.memory(),f.g.data(),out);});
    }
    if(negatives){
        reject(o,f,[&]{return o.commit_finish(t,f.memory(),f.g.data(),ra);});
        f.at_commit();auto bad=f;bad.g[31]+=4;reject(o,bad,[&]{return o.commit_enter(t,bad.memory(),bad.g.data());});
    }
    finish_exchange(o,f,t);return t;
}
void run(const u::VerifiedProfile& profile,const std::vector<std::uint8_t>& boot){
    static_assert(!std::is_copy_constructible<u::Owner>::value&&!std::is_copy_assignable<u::Owner>::value);
    static_assert(!std::is_move_constructible<u::Owner>::value&&!std::is_move_assignable<u::Owner>::value);
    static_assert(std::is_same<decltype(std::declval<u::Owner&>().session()),const b::Session&>::value);
    for(unsigned seed:{0u,1u,32767u,65535u}){
        Dir dir;Entropy entropy{};entropy.value=static_cast<std::uint16_t>(seed);u::Owner o(profile);auto f=fixture(boot);u::Ticket ticket{};
        reject(o,f,[&]{return o.prepare(f.memory(),f.g.data(),ticket);});VERIFY(o.start_boot(dir.fd,entropy.hooks()));VERIFY(entropy.calls==1);
        const auto record=read(dir.path+"/"+b::record_name);const auto bootgen=o.session().generation();
        const auto first=exchange(o,f,true);const auto first_ring=o.session().rng();
        // Fresh outer transaction must not relax fixed HP/caller/source guards.
        f.g[29]=entry;f.g[31]=ra;reject(o,f,[&]{return o.prepare(f.memory(),f.g.data(),ticket);});VERIFY(eq(o.session().rng(),first_ring));
        auto second_fixture=fixture(boot);const auto second=exchange(o,second_fixture,true,first);
        VERIFY(first.epoch()==1&&second.epoch()==2&&second.serial()>first.serial());VERIFY(o.session().generation()==bootgen&&entropy.calls==1);
        VERIFY(o.view().epoch==2&&o.view().phase==u::Phase::idle);VERIFY(o.cancel_idle());
        const auto ring=o.session().rng();
        // Card lease starts before progress changes, blocks admissions and cancel.
        u::Ticket previous_card{};
        for(auto op:{b::CardOperation::save,b::CardOperation::load,b::CardOperation::cancel,b::CardOperation::import,b::CardOperation::rebind,b::CardOperation::new_campaign})for(bool success:{false,true}){
            auto clean=fixture(boot);const auto before=o.view();u::Ticket card{};VERIFY(o.begin_card(op,card));
            reject(o,clean,[&]{return o.finish_card(previous_card,success);});
            reject(o,clean,[&]{return o.prepare(clean.memory(),clean.g.data(),ticket);});reject(o,clean,[&]{return o.cancel_idle();});
            reject(o,clean,[&]{return o.finish_card(second,success);});
            VERIFY(o.finish_card(card,success));const bool change=success&&(op==b::CardOperation::load||op==b::CardOperation::import||op==b::CardOperation::rebind||op==b::CardOperation::new_campaign);
            VERIFY(o.view().progress_generation==before.progress_generation+(change?1u:0u));VERIFY(eq(o.session().rng(),ring));
            reject(o,clean,[&]{return o.finish_card(card,success);});VERIFY(o.view().epoch==2&&o.session().generation()==bootgen);previous_card=card;
        }
        auto third_fixture=fixture(boot);const auto third=exchange(o,third_fixture,false);
        VERIFY(third.epoch()==3&&third.progress_generation()>second.progress_generation());
        VERIFY(read(dir.path+"/"+b::record_name)==record&&entropy.calls==1);
        reject(o,third_fixture,[&]{return o.start_boot(dir.fd,entropy.hooks());});
        // Owner identity prevents cross-object capabilities even with same boot gen.
        Dir other_dir;u::Owner other(profile);Entropy other_entropy{};VERIFY(other.start_boot(other_dir.fd,other_entropy.hooks()));auto other_fixture=fixture(boot);u::Ticket other_ticket{};VERIFY(other.prepare(other_fixture.memory(),other_fixture.g.data(),other_ticket));other_fixture.at_e(0);
        VERIFY(first.epoch()==other_ticket.epoch()&&first.progress_generation()==other_ticket.progress_generation()&&first.serial()==other_ticket.serial());
        VERIFY(other.session().generation()==bootgen);
        reject(other,other_fixture,[&]{return other.evasion(first,other_fixture.memory(),other_fixture.g.data());});
        VERIFY(other.evasion(other_ticket,other_fixture.memory(),other_fixture.g.data()));
        auto bad=fixture(boot);bad.g[31]=0x800974d8;reject(o,bad,[&]{return o.prepare(bad.memory(),bad.g.data(),ticket);});
        bad=fixture(boot);bad.put(0x8013bffcu,61);reject(o,bad,[&]{return o.prepare(bad.memory(),bad.g.data(),ticket);});
        bad=fixture(boot);bad.ram[0x21460]^=1;reject(o,bad,[&]{return o.prepare(bad.memory(),bad.g.data(),ticket);});
        reject(o,bad,[&]{return o.begin_card(b::CardOperation(99),ticket);});
    }
    std::uint64_t out=7;VERIFY(u::detail::increment(std::numeric_limits<std::uint64_t>::max(),out)==u::Error::exhausted&&out==7);
    for(std::uint64_t n:std::array<std::uint64_t,5>{{0,1,2,1000000,std::numeric_limits<std::uint64_t>::max()-1}}){VERIFY(u::detail::increment(n,out)==u::Error::none&&out==n+1);}
}
}
int main(int argc,char** argv){try{
    using namespace test_reusable;VERIFY(argc==3);VERIFY(frozen_legacy_main()==0);
    const auto rom=read(argv[1]),boot=read(argv[2]);u::VerifiedProfile profile{};
    VERIFY(u::authenticate_profile(rom,boot,profile));VERIFY(profile.verified());
    auto wrong=rom;wrong[0]^=1;VERIFY(!u::authenticate_profile(wrong,boot,profile));VERIFY(profile.verified());
    auto wrong_boot=boot;wrong_boot[0]^=1;VERIFY(!u::authenticate_profile(rom,wrong_boot,profile));VERIFY(profile.verified());
    {u::Owner unverified(u::VerifiedProfile{});Dir dir;Entropy entropy{};auto f=fixture(boot);u::Ticket ticket{};
      reject(unverified,f,[&]{return unverified.start_boot(dir.fd,entropy.hooks());});
      reject(unverified,f,[&]{return unverified.prepare(f.memory(),f.g.data(),ticket);});
      VERIFY(entropy.calls==0&&!std::filesystem::exists(dir.path+"/"+b::record_name));}
    run(profile,boot);std::cout<<"PASS "<<count<<" reusable-owner semantic checks; no runtime/game execution\n";return 0;
}catch(const std::exception& e){std::cerr<<"FAIL reusable owner: "<<e.what()<<'\n';return 1;}}

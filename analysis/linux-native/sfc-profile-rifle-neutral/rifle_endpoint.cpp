#include "rifle_endpoint.hpp"
#include "contract_pins.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <cstring>
#include <stdexcept>
#include <utility>
namespace srw3::profile_rifle_neutral {
namespace r=reader;namespace m=model;namespace l=lifetime;namespace a=adapter;
const unsigned extra_native_ranges[]={
 0x957a8,0x9f8,0x69aac,0x2b4,0x69de0,0x60,0x69f18,0x38,
 0x8b718,0x44,0x8c2d8,0xf8,0x6b608,0x1d0,
 // Original selected-actor/action cleanup helpers bracketed by VM receipts.
 0x88168,0x44,0x88524,0x260,0x8ff00,0x44,
 0x93444,0xa8,0x7bed8,0xf8,0x7c064,0x9c,
 // Original post-scan path preserves the selected pair's action headers.
 0x883f8,0x90,0x6a5cc,0x44,0x6a610,0x11c,0x89098,0x44,
 0x97a74,8,0x97b5c,8,0x8a308,8,0x8a3d8,8,0x6a21c,0x20,
};
constexpr unsigned static_spans[]={
 0x10000,0x10000, // complete original fixed script area, including wait/start
 0x21458,0x664,0x27e6c,0x644,0x2bd58,0x14d0, // relative table roots/entries
 // Selected unit/pilot records through the next distinct record, and all
 // mounted weapon records used by the original preparation of this pair.
 0x21af2,0x46,0x253dc,0x3a,0x2a1b8,0x3d,0x2b3b9,0x1f,
 0x2d228,0x55,0x308e0,0x22,
 0x52818,16,0x11de2c,4,0x122770,12,0x11e000,0x2000,
 0x11de10,4,0x11de28,4,0x1225a0,4,0x12273c,8,0x525fc,4,
 0x11de1c,4,0x11dd4c,4,0x11dc4c,4,0x122598,4,
 0x12278c,4,0x122794,4,0x122640,4,0x12264c,4,
};
const unsigned extra_native_range_count=sizeof(extra_native_ranges)/sizeof(extra_native_ranges[0])/2;
namespace {
void require(bool v,const char* why){if(!v)throw std::runtime_error(why);}
const char* error_name(r::Error e)noexcept{
 switch(e){
 case r::Error::none:return "none";case r::Error::memory:return "memory";
 case r::Error::source:return "source";case r::Error::fixture:return "fixture";
 case r::Error::frame:return "frame";case r::Error::script:return "script";
 case r::Error::identity:return "identity";case r::Error::neutral:return "neutral";
 case r::Error::graph:return "graph";case r::Error::alias:return "alias";
 case r::Error::sequence:return "sequence";case r::Error::prepared:return "prepared";
 case r::Error::model:return "model";case r::Error::cleanup:return "cleanup";
 }return "unknown";
}
void check(r::Error e,const char* why){
 if(e!=r::Error::none)throw std::runtime_error(std::string(why)+"/"+error_name(e));
}
const char* lifetime_error_name(l::Error e)noexcept{
 switch(e){case l::Error::none:return "none";case l::Error::bootstrap:return "bootstrap";
 case l::Error::rng:return "rng";case l::Error::phase:return "phase";case l::Error::profile:return "profile";
 case l::Error::token:return "token";case l::Error::exhausted:return "exhausted";
 case l::Error::publication:return "publication";case l::Error::operation:return "operation";}return "unknown";
}
void check(a::Status s,const char* why){
 if(s)return;
 if(s.error==a::Error::reader){check(s.reader_error,why);return;}
 if(s.error==a::Error::lifecycle)throw std::runtime_error(std::string(why)+"/lifetime-"+lifetime_error_name(s.lifetime_error));
 throw std::runtime_error(std::string(why)+(s.error==a::Error::pending?"/pending":"/adapter-state"));
}
r::Digest from_hex(const char* hex){
 require(hex&&std::strlen(hex)==64,"digest encoding");r::Digest d{};
 auto nib=[](char c)->unsigned{if(c>='0'&&c<='9')return unsigned(c-'0');if(c>='a'&&c<='f')return unsigned(c-'a'+10);throw std::runtime_error("digest encoding");};
 for(unsigned i=0;i<32;++i)d[i]=static_cast<unsigned char>((nib(hex[2*i])<<4)|nib(hex[2*i+1]));
 return d;
}
}
void Endpoint::prepare_source(const std::vector<std::uint8_t>& rom,const std::vector<std::uint8_t>& boot){
 require(!source_ready_&&!lifetime_.started(),"rifle true-boot source setup");
 r::SourceProof proof;require(r::verify_source_proof(rom,boot,r::request(),proof),"authenticated rifle source proof");
 const m::Binding binding{from_hex(r::pins::rules),from_hex(r::pins::native),from_hex(r::pins::cleanup)};
 r::FixtureGate fixture;require(fixture.configure(from_hex("21dd4ed2717dbd5fd57b753d870f24a49be46cbcb71a82df229d2bcde0d69fe7")),"rifle fixture configuration");
 auto copied_rom=rom,copied_boot=boot;
 proof_=proof;binding_=binding;fixture_=fixture;rom_=std::move(copied_rom);boot_=std::move(copied_boot);source_ready_=true;
}
bool Endpoint::waiting()const noexcept{const auto p=phase();return p==m::Phase::committed||p==m::Phase::removal_returned||p==m::Phase::inner_returned;}
void Endpoint::verify_static(Memory mem)const{
 require(source_ready_&&mem.bytes&&mem.size==0x200000u,"rifle source/RAM geometry");
 for(unsigned i=0;i<sizeof(static_spans)/sizeof(static_spans[0]);i+=2){const unsigned p=static_spans[i],n=static_spans[i+1];const std::size_t f=p-0x10000u+0x800u;require(p<=mem.size&&n<=mem.size-p&&f<=boot_.size()&&n<=boot_.size()-f,"static bounds");require(std::memcmp(mem.bytes+p,boot_.data()+f,n)==0,"static source binding");}
 require(std::memcmp(mem.bytes+0x15dd00,boot_.data()+0x12cbcc,0xf4)==0,"copied scope code");
}
reader::Authority Endpoint::authority(std::uint64_t tick)const noexcept{return {fixture_.generation(),tick,fixture_.starting(),true};}
void Endpoint::buffer_applied(const unsigned char*b,std::size_t n){r::Digest d{};if(b&&n==1440063)d=from_hex(fixed_exchange::sha256(std::vector<unsigned char>(b,b+n)).c_str());fixture_.buffer_applied(d);}
void Endpoint::restore_commit(Memory mem){if(fixture_.phase()!=r::FixturePhase::applied){fixture_.restore_abort();return;}fixture_.restore_commit(r::confirmation_checkpoint(mem));}
void Endpoint::original_decision(Memory mem,const unsigned*g,unsigned ret){
 if(fixture_.phase()!=r::FixturePhase::waiting&&fixture_.phase()!=r::FixturePhase::starting)return;
 require(g,"rifle decision CPU");const bool owner=ret==0x8006b63cu&&g[31]==ret&&r::confirmation_checkpoint(mem);fixture_.original_decision(owner,g[2]);
}
void Endpoint::admit(Memory mem,const unsigned*g,std::uint64_t tick){
 require(source_ready_&&fixture_.starting(),"exact successful rifle restore and one Circle required");
 check(adapter_.admit(mem,g,authority(tick),proof_,rom_,boot_,binding_),"current source-qualified admission");
 require(fixture_.consume(adapter_.inspection().generation),"fixture generation consume");
}
void Endpoint::invalidate_progress(){check(adapter_.invalidate_progress(),"rifle cache invalidation");fixture_.reset();}
#define RIFLE_STEP(name) void Endpoint::name(Memory mem,const unsigned*g,std::uint64_t tick){check(adapter_.name(mem,g,authority(tick)),#name);}
RIFLE_STEP(evasion) RIFLE_STEP(barrier) RIFLE_STEP(commit_enter) RIFLE_STEP(scan_enter) RIFLE_STEP(pop_enter) RIFLE_STEP(vm_decoded)
#undef RIFLE_STEP
#define RIFLE_RETURN(name) void Endpoint::name(Memory mem,const unsigned*g,unsigned ret,std::uint64_t tick){check(adapter_.name(mem,g,ret,authority(tick)),#name);}
RIFLE_RETURN(producer_finish) RIFLE_RETURN(commit_finish) RIFLE_RETURN(scan_finish) RIFLE_RETURN(pop_finish)
#undef RIFLE_RETURN
void Endpoint::prepare_publication(Memory mem,const unsigned*g,std::uint64_t tick,PendingPublication& p)const{check(adapter_.prepare_publication(mem,g,authority(tick),p),"rifle publication");}
void Endpoint::check_pending(const PendingPublication&p)const{check(adapter_.check_pending(p),"rifle pending");}
void Endpoint::accept_publication(const PendingPublication&p){check(adapter_.accept_publication(p),"rifle publication acceptance");}
}

// Private prototype additions; no new license grant. Explicit namespace copy.
#include "card_owner_bridge.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <algorithm>
#include <cstring>
#include <initializer_list>
#include <limits>
#include <tuple>
#include <utility>
namespace srw3::production_card_bridge {
namespace {
constexpr const char* boot_sha="2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";
struct Span {std::uint32_t address,size;};
// BOOT scripts and immutable dispatch/handler spans. No saved-game bytes.
constexpr Span spans[]={{0x80010000,0x8000},{0x80069aac,0x4a4},{0x8006a21c,0x34},
 {0x8006a5cc,0x900},{0x8006b608,0x670},{0x8006bc78,0x2068},
 {0x8006e3cc,0x48},{0x80057850,0x1d8},{0x80057f20,0x80},{0x8011dc08,0x4fc}};
bool rng_equal(const sfc_resolution::RngState&a,const sfc_resolution::RngState&b)noexcept{return a.words==b.words&&a.byte_pointer==b.byte_pointer;}
std::uint32_t le(const std::uint8_t* p,unsigned n)noexcept{std::uint32_t v=0;for(unsigned i=0;i<n;++i)v|=std::uint32_t(p[i])<<(8*i);return v;}
bool at(Memory m,std::uint32_t a,unsigned n,std::uint32_t& v)noexcept{
 if(a<0x80000000u||a>0x801fffffu)return false;
 const auto o=std::size_t(a-0x80000000u);if(!m.bytes||m.size!=0x200000u||n>m.size-o)return false;
 v=le(m.bytes+o,n);return true;
}
struct Frame {std::uint32_t script=0,operand=0,opcode=0,depth=0,logical=0,sp=0;std::array<std::uint32_t,32> stack{};};
Error frame(Memory m,const std::uint32_t*g,bool pre,Frame& f)noexcept{
 if(!g||g[0]!=0||g[28]!=0x8013bcf0u||g[16]!=0x80010490u||g[17]!=0x8011dc08u||(g[29]&3u)||g[29]<0x80000000u||g[29]>0x801fffe0u)return Error::frame;
 if(!at(m,0x8013bf78,4,f.operand)||!at(m,0x8013bf7c,4,f.opcode)||!at(m,0x8013bf98,4,f.depth)||!at(m,0x8013c0fd,1,f.logical))return Error::memory;
 if(f.depth>32||f.opcode>255)return Error::frame;
 for(std::uint32_t i=0;i<f.depth;++i)if(!at(m,0x80150d08u+4*i,4,f.stack[i]))return Error::memory;
 f.sp=g[29];
 if(pre){std::uint32_t op=0;if(f.operand==0||!at(m,f.operand-1,1,op)||op!=f.opcode)return Error::frame;f.script=f.operand-1;}
 return Error::none;
}
bool prefix(const View&s,const Frame&f)noexcept{return f.depth>=s.depth&&std::equal(s.prefix.begin(),s.prefix.begin()+s.depth,f.stack.begin());}
bool level(const View&s,const Frame&f,std::initializer_list<std::uint32_t> returns)noexcept{
 if(!prefix(s,f)||f.depth!=s.depth+returns.size())return false;
 std::size_t i=s.depth;for(auto a:returns)if(f.stack[i++]!=a)return false;return true;
}
Receipt receipt(const View&s,Event e,std::uint64_t progress)noexcept{return {e,s.operation,progress,s.replacement_possible,s.progress_replaced,s.bookkeeping_possible,s.stage==Stage::idle};}
bool pending_equal(const Pending&a,const Pending&b)noexcept{return std::tie(a.active,a.script,a.operand,a.sp,a.depth,a.stack)==std::tie(b.active,b.script,b.operand,b.sp,b.depth,b.stack);}
}
bool equal(const Receipt&a,const Receipt&b)noexcept{return std::tie(a.event,a.operation,a.progress_generation,a.replacement_possible,a.progress_replaced,a.bookkeeping_possible,a.caches_usable)==std::tie(b.event,b.operation,b.progress_generation,b.replacement_possible,b.progress_replaced,b.bookkeeping_possible,b.caches_usable);}
bool equal(const View&a,const View&b)noexcept{
 return std::tie(a.stage,a.cancel,a.save,a.operation,a.boot,a.progress,a.owner_serial,a.depth,a.prefix,a.read_valid,a.replacement_possible,a.progress_replaced,a.bookkeeping_possible,a.cache_invalidated)==std::tie(b.stage,b.cancel,b.save,b.operation,b.boot,b.progress,b.owner_serial,b.depth,b.prefix,b.read_valid,b.replacement_possible,b.progress_replaced,b.bookkeeping_possible,b.cache_invalidated)&&life::equal(a.ticket,b.ticket)&&rng_equal(a.ring,b.ring)&&pending_equal(a.pending,b.pending);
}
Error authenticate(const std::vector<std::uint8_t>&b,Source&out)noexcept{
 try{if(b.size()<0x800||fixed_exchange::sha256(b)!=boot_sha||le(b.data()+0x18,4)!=0x80010000u)return Error::source;
 Source next;next.boot_=b;next.verified_=true;out=std::move(next);return Error::none;}catch(...){return Error::source;}
}
bool Bridge::source_matches(Memory m)const noexcept{
 if(!source_.verified_||!m.bytes||m.size!=0x200000)return false;
 for(const auto&s:spans){const auto o=std::size_t(s.address-0x80000000u),f=std::size_t(s.address-0x8000f800u);
  if(o>m.size||s.size>m.size-o||f>source_.boot_.size()||s.size>source_.boot_.size()-f||std::memcmp(m.bytes+o,source_.boot_.data()+f,s.size))return false;}
 return true;
}
bool Bridge::lifetime_matches()const noexcept{return life_.started()&&life_.phase()==life::Phase::card&&life_.boot_generation()==state_.boot&&life_.progress_generation()==state_.progress&&life_.operation_serial()==state_.owner_serial&&rng_equal(life_.rng(),state_.ring);}
Error Bridge::guard_battle_entry()const noexcept{return !active()&&life_.phase()==life::Phase::idle?Error::none:Error::lifetime;}
Error Bridge::acknowledge_cache_invalidation(std::uint64_t operation)noexcept{
 if(!active()||(!state_.progress_replaced&&!state_.bookkeeping_possible)||state_.pending.active||operation!=state_.operation||state_.cache_invalidated)return Error::cache;
 if(state_.stage==Stage::saving&&state_.save!=Save::written&&state_.save!=Save::zero_written&&state_.save!=Save::returned)return Error::cache;
 if(!lifetime_matches())return Error::lifetime;
   state_.cache_invalidated=true;return Error::none;
}
Error Bridge::before(Memory m,const std::uint32_t*g,std::uint32_t pc,Receipt&out)noexcept{
 if(pc!=before_pc)return Error::frame;
 Frame f;auto err=frame(m,g,true,f);if(err!=Error::none)return err;
 // Any ordinary/numbered progress apply must be leased. Unknown numbered routes
 // are not silently accepted merely because an old boolean says success.
 std::uint32_t sub=0;if(f.opcode==0x0du&&!at(m,f.operand,1,sub))return Error::memory;
 if(!active()&&f.script!=0x80016db0u&&f.script!=0x80010ff1u){
  if(f.opcode==0x0du&&(sub==0x13u||sub==0x19u||sub==0x14u||sub==8u||sub==0x16u))return Error::unsupported;
  out=receipt(state_,Event::none,life_.progress_generation());return Error::none;
 }
 if(!source_matches(m)||f.script<0x80010000u||f.script>=0x80018000u)return Error::source;
 if(state_.pending.active)return Error::sequence;
 View next=state_;Event event=Event::none;
 if(!active()){
  const bool save=f.script==0x80010ff1u;
  if(f.opcode!=(save?6u:5u)||f.depth>29||!life_.started()||life_.phase()!=life::Phase::idle)return Error::lifetime;
  if(state_.operation==std::numeric_limits<std::uint64_t>::max())return Error::exhausted;
  next={};next.stage=save?Stage::saving:Stage::reading;next.save=save?Save::entered:Save::none;next.operation=state_.operation+1;next.boot=life_.boot_generation();next.progress=life_.progress_generation();next.depth=f.depth;next.prefix=f.stack;next.ring=life_.rng();
  // All fallible input validation precedes reservation. Fixed-size commits follow.
  if(life_.begin_card(save?card_rng::CardOperation::save:card_rng::CardOperation::load,next.ticket)!=life::Error::none)return Error::lifetime;
  next.owner_serial=life_.operation_serial();
  event=save?Event::save_started:Event::load_started;
 }else{
  if(!lifetime_matches())return Error::lifetime;
  if(!prefix(state_,f))return Error::lineage;
  if((f.opcode==5||f.opcode==6||f.opcode==7)&&f.depth==32)return Error::lineage;
  if(f.opcode==8&&f.depth<=next.depth)return Error::lineage;
  if(next.read_valid&&f.script!=0x80016a16u)return Error::sequence;
  if(f.opcode==0x0d&&sub==7&&f.script!=(next.stage==Stage::saving?0x80016eceu:0x80016a0fu))return Error::unsupported;
  if(f.opcode==0x0d&&sub==5&&f.script!=(next.stage==Stage::saving?0x80016eadu:0x800169feu))return Error::unsupported;
  if(f.opcode==0x89||f.script==0x80016db0u||f.script==0x80016d7cu||f.script==0x800169c6u||f.script==0x800169ccu||f.script==0x80016e70u)return Error::unsupported;
  if(next.stage==Stage::saving){
   if(f.opcode==0x0d&&sub!=4&&sub!=5&&sub!=7&&sub!=8&&sub!=0x11&&sub!=0x12&&sub!=0x14&&sub!=0x16&&sub!=0x25)return Error::unsupported;
   if(f.opcode==0x0d&&((sub==8&&f.script!=0x80016eeau)||(sub==0x14&&f.script!=0x80016ee0u)||(sub==0x16&&f.script!=0x80016ed5u)))return Error::unsupported;
  }else if(f.opcode==0x0d&&sub!=4&&sub!=5&&sub!=7&&sub!=0x11&&sub!=0x12&&sub!=0x13)return Error::unsupported;
  if(f.opcode==0x0d&&sub==0x13&&f.script!=0x80016a16u)return Error::unsupported;
  switch(f.script){
  case 0x80016ece:
   if(next.stage!=Stage::saving||next.save!=Save::entered||!level(next,f,{0x80010ff6}))return Error::sequence;
   break;
  case 0x80016ed5:
   if(next.stage!=Stage::saving||next.save!=Save::read||!level(next,f,{0x80010ff6}))return Error::sequence;
   next.save=Save::merge_entered;next.bookkeeping_possible=true;break;
  case 0x80016ee0:
   if(next.stage!=Stage::saving||next.save!=Save::merged||!level(next,f,{0x80010ff6}))return Error::sequence;
   next.save=Save::serialize_entered;break;
  case 0x80016eea:
   if(next.stage!=Stage::saving||next.save!=Save::serialized||!level(next,f,{0x80010ff6}))return Error::sequence;
   next.save=Save::write_entered;break;
  case 0x80016ef1:
   if(next.stage!=Stage::saving||next.save!=Save::written||!level(next,f,{0x80010ff6}))return Error::sequence;
   next.save=Save::zero_written;break;
  case 0x80016ef3:
   if(next.stage!=Stage::saving||next.save!=Save::zero_written||f.logical!=0||!level(next,f,{0x80010ff6}))return Error::sequence;
   next.save=Save::returned;break;
  case 0x80010ff6:
   if(next.stage!=Stage::saving||next.save!=Save::returned||f.logical!=0||!level(next,f,{}))return Error::sequence;
   if(!next.cache_invalidated)return Error::cache;
   if(life_.finish_card(next.ticket,true)!=life::Error::none)return Error::lifetime;
   {auto result=receipt(next,Event::save_completed,life_.progress_generation());result.caches_usable=true;const auto sequence=next.operation;next={};next.operation=sequence;state_=next;out=result;return Error::none;}
  case 0x80016a0f:
   if(next.stage!=Stage::reading||next.replacement_possible||!level(next,f,{0x80016db3}))return Error::sequence;
   next.read_valid=false;break;
  case 0x80016a16:
   if(next.stage!=Stage::reading||!next.read_valid||next.replacement_possible||!level(next,f,{0x80016db3}))return Error::sequence;
   next.read_valid=false;next.replacement_possible=true;event=Event::apply_entered;break;
  case 0x80016a23:
   if(next.replacement_possible||next.read_valid||!level(next,f,{0x80016db3}))return Error::sequence;
   next.cancel=Cancel::error_call;break;
  case 0x80016bd2:
   if(next.cancel!=Cancel::error_call||next.replacement_possible||!level(next,f,{0x80016db3,0x80016a26}))return Error::sequence;
   break;
  case 0x80016be4:
   if(next.cancel!=Cancel::prompt_confirm||!level(next,f,{0x80016db3,0x80016a26}))return Error::sequence;
   break;
  case 0x80016bfb:
   if(next.cancel!=Cancel::declined||!level(next,f,{0x80016db3,0x80016a26}))return Error::sequence;
   next.cancel=Cancel::zero_written;break;
  case 0x80016c00:
   if(next.cancel!=Cancel::zero_written||f.logical!=0||!level(next,f,{0x80016db3,0x80016a26}))return Error::sequence;
   next.cancel=Cancel::dialog_return;break;
  case 0x80016a26:
   if(next.cancel!=Cancel::dialog_return||f.logical!=0||!level(next,f,{0x80016db3}))return Error::sequence;
   next.cancel=Cancel::error_return;break;
  case 0x800169c3:
   if(next.cancel!=Cancel::error_return||f.logical!=0||!level(next,f,{0x80016db3}))return Error::sequence;
   next.cancel=Cancel::callee_zero;break;
  case 0x800169c5:
   if(next.cancel!=Cancel::callee_zero||f.logical!=0||!level(next,f,{0x80016db3}))return Error::sequence;
   next.cancel=Cancel::callee_return;break;
  case 0x80016db3:
   if(!level(next,f,{}))return Error::lineage;
   if(f.logical==0){
    if(next.cancel!=Cancel::callee_return||next.replacement_possible||next.progress_replaced)return Error::sequence;
    if(life_.finish_card(next.ticket,false)!=life::Error::none)return Error::lifetime;
    const auto sequence=next.operation;next={};next.operation=sequence;state_=next;out=receipt(next,Event::load_cancelled,life_.progress_generation());return Error::none;
   }
   if(f.logical!=1||next.stage!=Stage::applied||!next.progress_replaced)return Error::sequence;
   next.stage=Stage::outer_return;break;
  case 0x80016dbd:
   if(next.stage!=Stage::outer_return||!level(next,f,{}))return Error::sequence;
   next.stage=Stage::first_helper;break;
  case 0x80016dc2:
   if(next.stage!=Stage::first_helper||!level(next,f,{}))return Error::sequence;
   next.stage=Stage::first_return;break;
  case 0x80016dc5:
   if(next.stage!=Stage::first_return||!level(next,f,{}))return Error::sequence;
   next.stage=Stage::second_helper;break;
  case 0x80016dc8:
   if(next.stage!=Stage::second_helper||!level(next,f,{}))return Error::sequence;
   next.stage=Stage::second_return;break;
  case 0x80010b8d:
   if(next.stage!=Stage::second_return||!level(next,f,{}))return Error::sequence;
   next.stage=Stage::map_entry;break;
  case 0x80010bb9:
   if(next.stage!=Stage::map_entry||f.logical!=1||!level(next,f,{}))return Error::sequence;
   next.stage=Stage::map_branch;break;
  case 0x80010cf9:
   if(next.stage!=Stage::map_branch||!level(next,f,{}))return Error::sequence;
   next.stage=Stage::map_helper;break;
  case 0x80010cfc:
   if(next.stage!=Stage::map_helper||!level(next,f,{}))return Error::sequence;
   next.stage=Stage::map_return;break;
  case 0x80010d04:
   if(next.stage!=Stage::map_return||!next.progress_replaced||!level(next,f,{}))return Error::sequence;
   if(!next.cache_invalidated)return Error::cache;
   if(life_.finish_card(next.ticket,true)!=life::Error::none)return Error::lifetime;
   {auto result=receipt(next,Event::load_completed,life_.progress_generation());result.caches_usable=true;const auto sequence=next.operation;next={};next.operation=sequence;state_=next;out=result;return Error::none;}
  default:break;
  }
 }
 next.pending={true,f.script,f.operand,f.sp,f.depth,f.stack};state_=next;out=receipt(next,event,life_.progress_generation());return Error::none;
}
Error Bridge::after(Memory m,const std::uint32_t*g,std::uint32_t pc,Receipt&out)noexcept{
 if(pc!=after_pc)return Error::frame;
 if(!active()){out=receipt(state_,Event::none,life_.progress_generation());return Error::none;}
 if(!state_.pending.active)return Error::sequence;
 if(!source_matches(m))return Error::source;
 if(!lifetime_matches())return Error::lifetime;
 Frame f;auto err=frame(m,g,false,f);if(err!=Error::none)return err;
 if(g[31]!=after_pc||f.sp!=state_.pending.sp)return Error::frame;
 auto next=state_;Event event=Event::none;const auto script=next.pending.script;
 if(script==0x80016a0f||script==0x80016a16||script==0x80016bd2||script==0x80016be4||script==0x80016ece||script==0x80016ed5||script==0x80016ee0||script==0x80016eea){
  if(f.operand!=next.pending.operand||f.depth!=next.pending.depth||!std::equal(f.stack.begin(),f.stack.begin()+f.depth,next.pending.stack.begin()))return Error::lineage;
 }
 // Validate actual relative-call/return effects, including nested helpers.
 std::uint32_t opcode=0;if(!at(m,script,1,opcode))return Error::memory;
 if(opcode==3||opcode==4||opcode==5||opcode==6){
  const unsigned width=(opcode==4||opcode==6)?4u:2u;std::uint32_t displacement=0;
  if(!at(m,next.pending.operand,width,displacement))return Error::memory;
  if(width==2&&(displacement&0x8000u))displacement|=0xffff0000u;
  const auto target=next.pending.operand+displacement;
  const bool call=opcode==5||opcode==6;
  if(g[2]!=0xf000||f.operand!=target||f.depth!=next.pending.depth+(call?1u:0u)||f.depth>32)return Error::lineage;
  if(!std::equal(next.pending.stack.begin(),next.pending.stack.begin()+next.pending.depth,f.stack.begin()))return Error::lineage;
  if(call&&f.stack[next.pending.depth]!=next.pending.operand+width)return Error::lineage;
 }else if(opcode==7){
  std::uint32_t table=0,index=0,offset=0;
  if(!at(m,0x80010614,4,table)||table!=0x80010618u||!at(m,next.pending.operand,1,index)||!at(m,table+4*index,4,offset))return Error::source;
  if(g[2]!=0xf000||f.operand!=table+4*index+offset||f.depth!=next.pending.depth+1||f.depth>32)return Error::lineage;
  if(!std::equal(next.pending.stack.begin(),next.pending.stack.begin()+next.pending.depth,f.stack.begin())||f.stack[next.pending.depth]!=next.pending.operand+1)return Error::lineage;
 }else if(opcode==8){
  if(next.pending.depth==0||g[2]!=0xf000||f.depth!=next.pending.depth-1||f.operand!=next.pending.stack[f.depth]||!std::equal(f.stack.begin(),f.stack.begin()+f.depth,next.pending.stack.begin()))return Error::lineage;
 }
 if(script==0x80016ece){
  if(g[2]!=0x6006)return Error::unsupported;
   next.save=Save::read;
 }else if(script==0x80016ed5){
  if(g[2]!=0x6005&&g[2]!=0x5001)return Error::unsupported;
   next.save=Save::merged;
 }else if(script==0x80016ee0){
  if(g[2]!=0x6002)return Error::unsupported;
   next.save=Save::serialized;
 }else if(script==0x80016eea){
  if(g[2]!=0x6006)return Error::unsupported;
   next.save=Save::written;
 }else if(script==0x80016a0f){
  if(g[2]!=0x6006&&g[2]!=0x5002&&g[2]!=0x5004)return Error::unsupported;
  next.read_valid=g[2]==0x6006;
 }else if(script==0x80016a16){
  if(g[2]==0x6004){next.progress_replaced=true;next.stage=Stage::applied;event=Event::progress_replaced;}
  else if(g[2]==0x5002){next.replacement_possible=false;next.read_valid=false;}
  else return Error::unsupported; // apply may already have written: keep pending lease
 }else if(script==0x80016bd2){
  if(g[2]==0x5004)next.cancel=Cancel::declined;
  else if(g[2]==0x5002)next.cancel=Cancel::prompt_confirm;
  // Other prompt outcomes are not a cancellation certificate.
 }else if(script==0x80016be4){
  if(g[2]!=0x5003)return Error::unsupported;
   next.cancel=Cancel::declined;
 }
 next.pending={};state_=next;out=receipt(next,event,life_.progress_generation());return Error::none;
}
} // namespace srw3::production_card_bridge

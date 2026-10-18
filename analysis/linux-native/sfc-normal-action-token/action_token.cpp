// Private prototype additions; no new license grant.
#include "action_token.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <algorithm>
#include <cstring>
#include <limits>
#include <tuple>
#include <utility>

namespace srw3::normal_action_token {
namespace {
constexpr const char* boot_sha="2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";
struct Span {std::uint32_t begin,size;};
constexpr Span spans[]={{0x80010000,0x8000},{0x80069aac,0x2120},{0x80086d70,0x700},
 {0x80088168,0x1f00},{0x8008b718,0x8000},{0x800934f4,0x800},{0x800994d0,0x2e8},
 {0x800c02a8,0x850},{0x800dcce8,0x200},{0x8011dc08,0x4fc},{0x801224ec,0x200},{0x80123544,0x20}};
bool range(Memory m,std::uint32_t a,std::uint32_t n)noexcept{
 return m.bytes&&m.size==0x200000u&&n&&n<=m.size&&a>=0x80000000u&&a<=0x80200000u-n;
}
bool read(Memory m,std::uint32_t a,unsigned n,std::uint32_t&v)noexcept{
 if((n!=1&&n!=2&&n!=4)||!range(m,a,n))return false;
 v=0;for(unsigned i=0;i<n;++i)v|=std::uint32_t(m.bytes[a-0x80000000u+i])<<(8*i);return true;
}
bool overlap(std::uint32_t a,std::uint32_t n,std::uint32_t b,std::uint32_t z)noexcept{return a<b+z&&b<a+n;}
struct Frame {std::uint32_t script=0,operand=0,opcode=0,depth=0,logical=0,sp=0;std::array<std::uint32_t,32> stack{};};
Error frame(Memory m,const std::uint32_t*g,bool pre,Frame&f)noexcept{
 if(!g||g[0]||g[28]!=0x8013bcf0u||g[16]!=0x80010490u||g[17]!=0x8011dc08u||
    (g[29]&3u)||g[29]<0x80002000u||g[29]>0x801fffe0u)return Error::frame;
 if(!read(m,0x8013bf78,4,f.operand)||!read(m,0x8013bf7c,4,f.opcode)||!read(m,0x8013bf98,4,f.depth)||!read(m,0x8013c0fd,1,f.logical))return Error::memory;
 if(f.depth>32||f.opcode>255)return Error::frame;
 for(unsigned i=0;i<f.depth;++i)if(!read(m,0x80150d08+4*i,4,f.stack[i]))return Error::memory;
 f.sp=g[29];
 if(pre){std::uint32_t op=0;if(!f.operand||!read(m,f.operand-1,1,op)||op!=f.opcode)return Error::frame;f.script=f.operand-1;}
 return Error::none;
}
bool stack_equal(const Frame&f,const View&s)noexcept{return f.depth==s.depth&&std::equal(f.stack.begin(),f.stack.begin()+f.depth,s.stack.begin());}
Receipt result(const View&s,Event e,Reason r=Reason::none)noexcept{return {e,r,s.serial};}
void clear(View&s)noexcept{const auto serial=s.serial;s={};s.serial=serial;}
// Conservative candidate geometry only, not complete native context closure.
bool roots(Memory m,const Frame&f,View&v)noexcept{
 if(!read(m,0x8013bd28,4,v.metadata)||!read(m,0x80152a38,4,v.map))return false;
 constexpr std::uint32_t records=74*16,map_size=64*64;
 for(const auto x:{Span{v.metadata,records},Span{v.map,map_size}}){
  if((x.begin&3u)||x.begin<0x8013c800u||!range(m,x.begin,x.size)||
     overlap(x.begin,x.size,0x80150000u,0x10000u)||overlap(x.begin,x.size,f.sp-0x2000u,0x2020u))return false;
 }
 return !overlap(v.metadata,records,v.map,map_size);
}
bool capture(Memory m,const Frame&f,View&v)noexcept{
 if(!roots(m,f,v))return false;
 std::uint32_t cx=0,cy=0,sx=0,sy=0;
 if(!read(m,0x801503ec,1,cx)||!read(m,0x801503ed,1,cy)||!read(m,0x801503de,1,sx)||!read(m,0x801503df,1,sy))return false;
 const int x=int(cx)+(sx<128?int(sx):int(sx)-256),y=int(cy)+(sy<128?int(sy):int(sy)-256);
 if(x<0||x>=64||y<0||y>=64||!read(m,v.map+64*unsigned(y)+unsigned(x),1,v.actor)||v.actor>=74)return false;
 v.x=unsigned(x);v.y=unsigned(y);
 std::memcpy(v.record.data(),m.bytes+(v.metadata-0x80000000u)+16*v.actor,16);
 return v.record[0]==v.x&&v.record[1]==v.y;
}
bool actor_matches(Memory m,const Frame&f,const View&s,bool selected=true)noexcept{
 View check;if(!roots(m,f,check)||check.metadata!=s.metadata||check.map!=s.map)return false;
 std::uint32_t value=0;
 if(selected&&(!read(m,0x8013c13c,1,value)||value!=s.actor))return false;
 if(!read(m,s.map+64*s.y+s.x,1,value)||value!=s.actor)return false;
 if(std::memcmp(s.record.data(),m.bytes+(s.metadata-0x80000000u)+16*s.actor,16))return false;
 return !s.primary_bound||(read(m,0x8013bffc,1,value)&&value==s.actor);
}
enum class Kind {fixed,branch_context,branch_menu,probe,menu_input,input_bits,call,ret,jump,logical,menu_logical,menu_build,wait};
struct Node {std::uint32_t pc,next,raw;Kind kind=Kind::fixed;};
constexpr Node nodes[]={
 {0x80010d9e,0x80010da1,0x6002},{0x80010da1,0x80010da3,0x6001},
 {0x80010da3,0x80011155,0x5003,Kind::branch_context},
 {0x80011155,0x80011158,0x6002},{0x80011158,0x8001115b,0x6002},
 {0x8001115b,0x8001119c,0x5001,Kind::branch_context},
 {0x8001119c,0x8001119f,0x6002},{0x8001119f,0x800111a2,0x6002},
 {0x800111a2,0x800111a5,0x6002},{0x800111a5,0x800111a8,0x6002},
 {0x800111a8,0x80016f85,0xf000,Kind::call},{0x80016f85,0x80016f88,0x6002},
 {0x80016f88,0x80016f96,0x600d,Kind::probe},{0x80016f96,0x80016fa4,0x600d,Kind::probe},
 {0x80016fa4,0x80016fb2,0x600d,Kind::probe},{0x80016fb2,0x80016fc0,0x600d,Kind::probe},
 {0x80016fc0,0x800111ad,0xf000,Kind::ret},{0x800111ad,0x800117c3,0xf000,Kind::call},
 {0x800117c3,0x800117c6,0x6002},{0x800117c6,0x800117c9,0x6002},
 {0x800117c9,0x800117cc,0x6002},{0x800117cc,0x800117cf,0x6002},
 {0x800117cf,0x800117d2,0x6002},{0x800117d2,0x800117d6,0x6001,Kind::menu_build},
 {0x800117d6,0x800117da,0x6003},{0x800117da,0x800117dd,0xd002},
 {0x800117dd,0x800117e0,0xd002,Kind::wait},{0x800117e0,0,0,Kind::menu_input},
 {0x800117fe,0,0,Kind::input_bits},{0x8001180c,0x8001180f,0x6002},
 {0x8001180f,0x80011812,0x6002},{0x80011812,0x800117dd,0xf000,Kind::jump},
 {0x800117e9,0x800117ec,0x6002},{0x800117ec,0x800117ef,0x6002},
 {0x800117ef,0x800117f1,0x6001,Kind::menu_logical},
 {0x800117f1,0x800111b0,0xf000,Kind::ret},{0x800111b0,0x8001136a,0x5004,Kind::branch_menu},
 {0x8001136a,0x8001136d,0xd002},{0x8001136d,0x80011370,0x6002},
 {0x80011370,0x80011372,0x6001,Kind::logical},{0x80011372,0x80011ba5,0xf000,Kind::call}};
const Node* node(std::uint32_t pc)noexcept{for(const auto&n:nodes)if(n.pc==pc)return &n;return nullptr;}
}
bool equal(const Receipt&a,const Receipt&b)noexcept{return std::tie(a.event,a.reason,a.serial)==std::tie(b.event,b.reason,b.serial);}
bool equal(const View&a,const View&b)noexcept{
 const auto p=[](const Pending&x){return std::tie(x.active,x.script,x.operand,x.sp,x.depth,x.logical,x.stack);};
 return std::tie(a.stage,a.serial,a.boot,a.progress,a.operation,a.epoch,a.next_script,a.depth,a.vm_sp,a.metadata,a.map,a.actor,a.x,a.y,a.stack,a.record,a.primary_bound)==
        std::tie(b.stage,b.serial,b.boot,b.progress,b.operation,b.epoch,b.next_script,b.depth,b.vm_sp,b.metadata,b.map,b.actor,b.x,b.y,b.stack,b.record,b.primary_bound)&&p(a.pending)==p(b.pending);
}
Error authenticate(const std::vector<std::uint8_t>&boot,Source&out)noexcept{
 try{if(boot.size()!=1232896||fixed_exchange::sha256(boot)!=boot_sha)return Error::source;
  Source s;s.boot_=boot;s.verified_=true;out=std::move(s);return Error::none;
 }catch(...){return Error::source;}
}
bool Recognizer::source_matches(Memory m)const noexcept{
 if(!source_.verified_)return false;
 for(const auto&s:spans){const auto off=std::size_t(s.begin-0x8000f800u);
  if(!range(m,s.begin,s.size)||off>source_.boot_.size()||s.size>source_.boot_.size()-off||
     std::memcmp(m.bytes+(s.begin-0x80000000u),source_.boot_.data()+off,s.size))return false;
 }return true;
}
bool Recognizer::same_lifetime()const noexcept{
 return life_.started()&&life_.phase()==life::Phase::idle&&life_.boot_generation()==state_.boot&&
 life_.progress_generation()==state_.progress&&life_.operation_serial()==state_.operation&&life_.encounter_epoch()==state_.epoch;
}
void Recognizer::invalidate(Reason reason,Receipt&out)noexcept{
 const bool active=state_.stage!=Stage::idle;clear(state_);out=result(state_,active?Event::discarded:Event::none,reason);
}
Error Recognizer::before(Memory m,const std::uint32_t*g,std::uint32_t pc,Receipt&out)noexcept{
 if(pc!=before_pc)return Error::frame;
 Frame f;auto err=frame(m,g,true,f);if(err!=Error::none)return err;
 if(state_.pending.active)return Error::sequence;
 const bool begin=f.script==0x80010d9eu;
 if(state_.stage==Stage::idle&&!begin){out=result(state_,Event::none);return Error::none;}
 if(!source_matches(m))return Error::source;
 View next=state_;
 if(begin){
  if(!life_.started()||life_.phase()!=life::Phase::idle||f.depth){clear(next);state_=next;out=result(next,Event::discarded,Reason::changed_lifetime);return Error::none;}
  if(state_.serial==std::numeric_limits<std::uint64_t>::max())return Error::exhausted;
  clear(next);next.serial=state_.serial+1;next.stage=Stage::selecting;next.next_script=f.script;next.vm_sp=f.sp;
  next.boot=life_.boot_generation();next.progress=life_.progress_generation();next.operation=life_.operation_serial();next.epoch=life_.encounter_epoch();
  if(!capture(m,f,next))return Error::memory;
 }else if(!same_lifetime()){
  clear(next);state_=next;out=result(next,Event::discarded,Reason::changed_lifetime);return Error::none;
 }else if(!actor_matches(m,f,next)){
  clear(next);state_=next;out=result(next,Event::discarded,Reason::changed_actor);return Error::none;
 }
 if(f.sp!=next.vm_sp||!stack_equal(f,next))return Error::lineage;
 if(next.stage==Stage::attack_selection_pending||f.script!=next.next_script||!node(f.script)){
  clear(next);state_=next;out=result(next,Event::discarded,Reason::unsupported_path);return Error::none;
 }
 std::uint32_t v=0;
 if(f.script==0x800117d2u&&(!read(m,0x8015c648,4,v)||v!=0x800994d0u))return Error::source;
 if(f.script==0x800117efu){
  std::uint32_t menu=0,row=0,value=0;
  if(!read(m,0x8013c12c,1,menu)||menu>=100||!read(m,0x80156168+menu,1,row)||row>=100||!read(m,0x80152660+row,1,value))return Error::memory;
  if(value!=1){clear(next);state_=next;out=result(next,Event::discarded,Reason::unsupported_path);return Error::none;}
 }
 next.pending={true,f.script,f.operand,f.sp,f.depth,f.logical,f.stack};state_=next;out=result(next,Event::none);return Error::none;
}
Error Recognizer::after(Memory m,const std::uint32_t*g,std::uint32_t pc,Receipt&out)noexcept{
 if(pc!=after_pc)return Error::frame;
 if(!state_.pending.active){if(state_.stage!=Stage::idle)return Error::sequence;out=result(state_,Event::none);return Error::none;}
 if(!source_matches(m))return Error::source;
 Frame f;auto err=frame(m,g,false,f);if(err!=Error::none)return err;
 if(g[31]!=after_pc||f.sp!=state_.pending.sp)return Error::frame;
 View next=state_;const auto&pre=state_.pending;const auto*n=node(pre.script);if(!n)return Error::sequence;
 if(!same_lifetime()){clear(next);state_=next;out=result(next,Event::discarded,Reason::changed_lifetime);return Error::none;}
 if(!actor_matches(m,f,next)){clear(next);state_=next;out=result(next,Event::discarded,Reason::changed_actor);return Error::none;}
 std::uint32_t expected=n->next,raw=g[2];bool discard=false;Reason why=Reason::unsupported_path;
 if(n->kind==Kind::branch_context&&raw!=n->raw){if((raw&0xfffffff8u)!=0x5000u)return Error::result;discard=true;}
 else if(n->kind==Kind::probe&&raw==0x6003){discard=true;}
 else if(n->kind==Kind::branch_menu){if(raw!=(0x5000u|(f.logical<<1)))return Error::result;if(f.logical!=2)discard=true;}
 else if(n->kind==Kind::menu_input){if(raw==0x5002)expected=0x800117e9;else if(raw==0x5006)expected=0x800117fe;else if(raw==0x5004){discard=true;why=Reason::cancelled;}else return Error::result;}
 else if(n->kind==Kind::input_bits){if(raw<0x5003||raw>0x500b||!(raw&1))return Error::result;expected=(raw==0x5007||raw==0x5009)?0x8001180c:0x800117dd;}
 else if(n->kind==Kind::wait&&raw==0){expected=pre.script;}
 else if(raw!=n->raw)return Error::result;
 if(f.opcode!=std::uint32_t(m.bytes[pre.script-0x80000000u]))return Error::lineage;
 const bool call=n->kind==Kind::call,ret=n->kind==Kind::ret,jump=n->kind==Kind::jump;
 if(call||ret||jump){
  const unsigned width=(pre.script==0x800111a8u)?4u:2u;
  if(raw!=0xf000)return Error::result;
  if(call){if(pre.depth>=32||f.depth!=pre.depth+1||f.stack[pre.depth]!=pre.operand+width)return Error::lineage;}
  else if(ret){if(!pre.depth||f.depth!=pre.depth-1||pre.stack[pre.depth-1]!=expected)return Error::lineage;}
  else if(f.depth!=pre.depth)return Error::lineage;
  const auto kept=ret?f.depth:pre.depth;
  if(!std::equal(f.stack.begin(),f.stack.begin()+kept,pre.stack.begin())||f.operand!=expected)return Error::lineage;
  if(!ret){std::uint32_t displacement=0;if(!read(m,pre.operand,width,displacement))return Error::memory;
   if(width==2&&displacement&0x8000)displacement|=0xffff0000u;
   if(pre.operand+displacement!=expected)return Error::lineage;}
 }else{
  if(f.depth!=pre.depth||!std::equal(f.stack.begin(),f.stack.begin()+f.depth,pre.stack.begin()))return Error::lineage;
  const auto delta=n->kind==Kind::menu_build?2u:0u;
  if(f.operand!=pre.operand+delta||f.opcode!=std::uint32_t(m.bytes[pre.script-0x80000000u]))return Error::lineage;
  if(!discard){
   std::uint32_t actual=0;
   if(raw==0)actual=pre.script;
   else if((raw>>12)==5){std::uint32_t disp=0;const auto field=f.operand+(raw&0xfff);if(!read(m,field,2,disp))return Error::memory;if(disp&0x8000)disp|=0xffff0000u;actual=field+disp;}
   else if((raw>>12)==6||(raw>>12)==13)actual=f.operand+(raw&0xfff);
   else return Error::result;
   if(actual!=expected)return Error::lineage;
  }
 }
 if(n->kind==Kind::menu_logical&&f.logical!=2)return Error::result;
 if(n->kind==Kind::logical&&f.logical!=0)return Error::result;
 if(pre.script==0x800117c9u){std::uint32_t actor=0;if(!read(m,0x8013bffc,1,actor)||actor!=next.actor)return Error::result;next.primary_bound=true;}
 if(discard){clear(next);state_=next;out=result(next,Event::discarded,why);return Error::none;}
 next.next_script=expected;next.depth=f.depth;next.stack=f.stack;next.pending={};
 Event event=pre.script==0x80010d9eu?Event::created:Event::advanced;
 if(expected==0x80011ba5u){next.stage=Stage::attack_selection_pending;event=Event::attack_selection_pending;}
 state_=next;out=result(next,event);return Error::none;
}
}

// Private prototype additions; no new license grant.
#include "action_token.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <algorithm>
#include <cstring>
#include <limits>
#include <tuple>
#include <utility>

namespace srw3::normal_attack_token_v7 {
namespace {
namespace mv=normal_move_lease_v2;
constexpr const char* boot_sha="2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";
struct Span {std::uint32_t begin,size;};
constexpr Span spans[]={{0x800813b8,0x3a0},{0x800799e0,0x15c},{0x80010000,0x8000},{0x80069aac,0x2120},{0x80086d70,0x700},
 {0x80088168,0x1f00},{0x8008b718,0x8000},{0x800934f4,0xd78},{0x80098f54,0x2818},
 {0x800697bc,0x90},{0x8006fd3c,0x1bc0},{0x8011e110,0x40},{0x8005f2b4,0x83b8},{0x80076940,0x254},{0x8007b17c,0x2850},{0x800a44a4,0x17ac},
 {0x800b21e4,0x8500},{0x800dbd50,0x32e0},{0x80123434,0x284},
 {0x800c02a8,0x850},{0x800dcce8,0x200},{0x8011dc08,0x4fc},{0x801224ec,0x800},{0x80123544,0x20}};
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
bool same_record(Memory m,std::uint32_t metadata,std::uint32_t actor,const std::array<std::uint8_t,16>&record)noexcept{
 return range(m,metadata+actor*16,16)&&!std::memcmp(record.data(),m.bytes+(metadata-0x80000000u)+actor*16,16);
}
bool stack_equal(const Frame&f,const View&s)noexcept{return f.depth==s.depth&&std::equal(f.stack.begin(),f.stack.begin()+f.depth,s.stack.begin());}
Receipt result(const View&s,Event e,Reason r=Reason::none)noexcept{return {e,r,s.serial};}
void clear(View&s)noexcept{const auto serial=s.serial;s={};s.serial=serial;}
// Conservative candidate geometry only, not complete native context closure.
bool roots(Memory m,const Frame&f,View&v)noexcept{
 if(!read(m,0x8013bd28,4,v.metadata)||!read(m,0x80152a38,4,v.map))return false;
 constexpr std::uint32_t records=74*16,map_size=64*64;
 for(const auto x:{Span{v.metadata,records},Span{v.map,map_size}}){
  if((x.begin&3u)||x.begin<0x8013c800u||!range(m,x.begin,x.size)||x.begin+x.size>0x801c0000u||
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
 v.x=unsigned(x);v.y=unsigned(y);v.selected=v.actor;
 std::memcpy(v.record.data(),m.bytes+(v.metadata-0x80000000u)+16*v.actor,16);
 return v.record[0]==v.x&&v.record[1]==v.y;
}
bool actor_matches(Memory m,const Frame&f,const View&s,bool selected=true)noexcept{
 View check;if(!roots(m,f,check)||check.metadata!=s.metadata||check.map!=s.map)return false;
 std::uint32_t value=0;
 if(selected&&(!read(m,0x8013c13c,1,value)||value!=s.selected))return false;
 if(!(s.move_route&&s.movement.view().origin_removed&&!s.movement.view().movement_completed)&&
    (!read(m,s.map+64*s.y+s.x,1,value)||value!=s.actor))return false;
 if(std::memcmp(s.record.data(),m.bytes+(s.metadata-0x80000000u)+16*s.actor,16))return false;
 if(s.primary_bound&&(!read(m,0x8013bffc,1,value)||value!=s.actor))return false;
 if(s.target_bound){
  if(!read(m,0x8013bffd,1,value)||value!=s.target||!same_record(m,s.metadata,s.target,s.target_record)||
     !read(m,s.map+64*s.ty+s.tx,1,value)||value!=s.target)return false;
 }
 if(s.mount_bound&&(!read(m,0x8013c0ac,1,value)||value!=s.mount))return false;
 if(s.response_bound&&(!read(m,0x8013c0ad,1,value)||value!=s.response_mount||!read(m,0x8013c07c,1,value)||value!=s.response_action))return false;
 return true;
}
enum class Kind {fixed,branch_context,branch_menu,probe,menu_input,input_bits,call,ret,jump,logical,menu_logical,menu_build,wait,branch,input_branch,logical_value,menu_constructor,speed,effect_branch,target_role,weapon_input,viewport,operand_advance,move};
struct Node {std::uint32_t pc,next,raw;Kind kind=Kind::fixed;};
constexpr Node nodes[]={
 {0x80010d9e,0x80010da1,0x6002},{0x80010da1,0x80010da3,0x6001},
 {0x80010da3,0x80011155,0x5003,Kind::branch_context},
 {0x80011155,0x80011158,0x6002},{0x80011158,0x8001115b,0x6002},
 {0x8001115b,0x8001119c,0x5001,Kind::branch_context},
 {0x8001119c,0x8001119f,0x6002},{0x8001119f,0x800111a2,0x6002},
 {0x800111a2,0x800111a5,0x6002},{0x800111a5,0x800111a8,0x6001,Kind::operand_advance},
 {0x800111a8,0x80016f85,0xf000,Kind::call},{0x80016f85,0x80016f88,0x6002},
 {0x80016f88,0x80016f96,0x600d,Kind::probe},{0x80016f96,0x80016fa4,0x600d,Kind::probe},
 {0x80016fa4,0x80016fb2,0x600d,Kind::probe},{0x80016fb2,0x80016fc0,0x600d,Kind::probe},
 {0x80016fc0,0x800111ad,0xf000,Kind::ret},{0x800111ad,0x800117c3,0xf000,Kind::call},
 {0x800117c3,0x800117c6,0x6002},{0x800117c6,0x800117c9,0x6002},
 {0x800117c9,0x800117cc,0x6002},{0x800117cc,0x800117cf,0x6002},
 {0x800117cf,0x800117d2,0x6001,Kind::operand_advance},{0x800117d2,0x800117d6,0x6001,Kind::menu_build},
 {0x800117d6,0x800117da,0x6003},{0x800117da,0x800117dd,0xd002},
 {0x800117dd,0x800117e0,0xd002,Kind::wait},{0x800117e0,0,0,Kind::menu_input},
 {0x800117fe,0,0,Kind::input_bits},{0x8001180c,0x8001180f,0x6002},
 {0x8001180f,0x80011812,0x6002},{0x80011812,0x800117dd,0xf000,Kind::jump},
 {0x800117e9,0x800117ec,0x6002},{0x800117ec,0x800117ef,0x6002},
 {0x800117ef,0x800117f1,0x6001,Kind::menu_logical},
 {0x800117f1,0x800111b0,0xf000,Kind::ret},{0x800111b0,0x8001136a,0x5004,Kind::branch_menu},
 {0x8001136a,0x8001136d,0xd002},{0x8001136d,0x80011370,0x6001,Kind::operand_advance},
 {0x80011370,0x80011372,0x6001,Kind::logical},{0x80011372,0x80011ba5,0xf000,Kind::call},
#include "attack_nodes.inc"
};
const Node* node(std::uint32_t pc)noexcept{for(const auto&n:nodes)if(n.pc==pc)return &n;return nullptr;}
struct MoveCase {std::uint32_t pc,raw;std::int32_t delta;std::uint32_t next;};
constexpr MoveCase move_cases[]={
#include "move_cases.inc"
};
const MoveCase* move_case(std::uint32_t pc,std::uint32_t raw)noexcept{for(const auto&c:move_cases)if(c.pc==pc&&c.raw==raw)return &c;return nullptr;}
bool move_node(std::uint32_t pc)noexcept{for(const auto&c:move_cases)if(c.pc==pc)return true;return false;}
bool known_node(std::uint32_t pc,bool moving)noexcept{return node(pc)||(moving&&move_node(pc));}
bool mark_context(Memory m,const Frame&f,const View&v,std::uint32_t&root,std::uint32_t&mode)noexcept{
 if(!read(m,0x8013bd3c,4,root)||!range(m,root,0xa1))return false;
 const auto byte=root+0xa0;
 if(overlap(byte,1,v.metadata,74*16)||overlap(byte,1,f.sp-0x2000u,0x2020u))return false;
 return read(m,byte,1,mode);
}
bool movement_snapshot(Memory m,const Frame&f,View&v,mv::Snapshot&in,bool bind=false)noexcept{
 std::uint32_t work=0,roster=0;if(!read(m,0x8013bd2c,4,work)||!read(m,0x8013bd34,4,roster))return false;
 const std::uint32_t entry=roster+30u*v.record[2];
 if(entry<roster)return false;
 const Span mutable_roots[]={{v.metadata,74*16},{v.map,4096},{work,432},{entry,30}};
 for(unsigned i=0;i<4;++i){const auto&a=mutable_roots[i];
  if(a.begin<0x8013c400u||!range(m,a.begin,a.size)||a.begin+a.size>0x801c0000u||
     overlap(a.begin,a.size,0x80150000u,0x10000u)||overlap(a.begin,a.size,0x80168618u,0x2000u)||
     overlap(a.begin,a.size,0x80171f58u,74*32u)||overlap(a.begin,a.size,f.sp-0x2000u,0x2020u))return false;
  for(unsigned j=0;j<i;++j)if(overlap(a.begin,a.size,mutable_roots[j].begin,mutable_roots[j].size))return false;
 }
 if((work&3u)||(roster&1u))return false;
 if(bind){v.move_work=work;v.move_roster=roster;}else if(work!=v.move_work||roster!=v.move_roster)return false;
 in.actor=v.actor;
 if(!read(m,0x8013c13c,1,in.selected)||!read(m,0x8013bfa4,1,in.origin_x)||!read(m,0x8013bfa5,1,in.origin_y)||
    !read(m,0x8013bf90,1,in.dest_x)||!read(m,0x8013bf91,1,in.dest_y)||!read(m,0x8013bf00,4,in.cursor)||
    !read(m,0x8013bf04,1,in.dx)||!read(m,0x8013bf05,1,in.dy)||
    !read(m,0x801503f0,2,in.interpolation_x)||!read(m,0x801503f4,2,in.interpolation_y)||
    !read(m,work+24,2,in.work_en)||!read(m,entry+24,2,in.roster_en))return false;
 std::copy_n(m.bytes+(v.metadata-0x80000000u)+16*v.actor,16,in.record.begin());
 std::copy_n(m.bytes+(v.map-0x80000000u),4096,in.occupancy.begin());
 std::copy_n(m.bytes+0x168618,4096,in.path.begin());
 if(in.dest_x<64&&in.dest_y<64){if(!read(m,0x80169618+64*in.dest_y+in.dest_x,1,in.cost))return false;}
 return true;
}

}
bool equal(const Receipt&a,const Receipt&b)noexcept{return std::tie(a.event,a.reason,a.serial)==std::tie(b.event,b.reason,b.serial);}
bool equal(const View&a,const View&b)noexcept{
 const auto p=[](const Pending&x){return std::tie(x.active,x.script,x.operand,x.sp,x.depth,x.logical,x.selected,x.mount,x.stack,x.hover,x.hover_flags,x.root_or_02000000,x.menu_value,x.move_x,x.move_y,x.mark_root,x.mark_mode);};
 return std::tie(a.stage,a.serial,a.boot,a.progress,a.operation,a.epoch,a.next_script,a.depth,a.vm_sp,a.metadata,a.map,a.actor,a.x,a.y,a.stack,a.record,a.primary_bound,a.target_bound,a.mount_bound,a.response_bound,a.resource_active,a.selected,a.target,a.tx,a.ty,a.mount,a.response_mount,a.response_action,a.target_record)==
        std::tie(b.stage,b.serial,b.boot,b.progress,b.operation,b.epoch,b.next_script,b.depth,b.vm_sp,b.metadata,b.map,b.actor,b.x,b.y,b.stack,b.record,b.primary_bound,b.target_bound,b.mount_bound,b.response_bound,b.resource_active,b.selected,b.target,b.tx,b.ty,b.mount,b.response_mount,b.response_action,b.target_record)&&p(a.pending)==p(b.pending)&&std::tie(a.move_route,a.move_work,a.move_roster)==std::tie(b.move_route,b.move_work,b.move_roster)&&mv::equal(a.movement.view(),b.movement.view());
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
 }
 // Authenticated BOOT carrier copied by the existing main-VM scope loader.
 constexpr std::uint32_t scope=0x8015dd00u;constexpr std::size_t carrier=0x12cbccu,size=244u;
 return range(m,scope,size)&&source_.boot_.size()>=carrier+size&&
  !std::memcmp(m.bytes+(scope-0x80000000u),source_.boot_.data()+carrier,size);
}
bool Recognizer::asset_matches(Memory m)const noexcept{
 if(!range(m,0x801c0000,53889))return false;
 try{return fixed_exchange::sha256(std::vector<std::uint8_t>(m.bytes+0x1c0000,m.bytes+0x1c0000+53889))=="77adaac8dac57fc89dd36d74dfbdb856a16b45acbc9f7dde3545402d281106b2";}catch(...){return false;}
}
bool Recognizer::same_lifetime()const noexcept{
 return life_.started()&&life_.phase()==life::Phase::idle&&life_.boot_generation()==state_.boot&&
 life_.progress_generation()==state_.progress&&life_.operation_serial()==state_.operation&&life_.encounter_epoch()==state_.epoch;
}
void Recognizer::invalidate(Reason reason,Receipt&out)noexcept{
 const bool active=state_.stage!=Stage::idle;clear(state_);out=result(state_,active?Event::discarded:Event::none,reason);
}
Error movement_failure(mv::Error e,std::uint32_t script) noexcept {
 if(e==mv::Error::record){
  switch(script){
  case 0x80011a8e:return Error::move_record_origin;
  case 0x80011aa2:return Error::move_record_destination;
  case 0x80011aa5:return Error::move_record_eligibility;
  case 0x80011ad0:return Error::move_record_planned;
  case 0x80011ae6:return Error::move_record_next;
  case 0x80011afa:case 0x80011b08:return Error::move_record_tick;
  case 0x80011233:return Error::move_record_cancel;
  case 0x800111f9:return Error::move_record_post_mark;
  case 0x80011a91:case 0x80011ab8:case 0x80011ac0:return Error::move_record_cursor_refresh;
  case 0x80011aca:case 0x80011ac3:return Error::move_record_viewport;
  default:return Error::move_record_control;
  }
 }
 switch(e){case mv::Error::sequence:return Error::move_sequence;case mv::Error::identity:return Error::move_identity;case mv::Error::geometry:return Error::move_geometry;case mv::Error::record:return Error::move_record;case mv::Error::occupancy:return Error::move_occupancy;case mv::Error::path:return Error::move_path;case mv::Error::energy:return Error::move_energy;case mv::Error::result:case mv::Error::none:return Error::move_result;}return Error::move_result;
}
Error Recognizer::before(Memory m,const std::uint32_t*g,std::uint32_t pc,Receipt&out)noexcept{
 if(pc!=before_pc)return Error::frame;
 Frame f;auto err=frame(m,g,true,f);if(err!=Error::none)return err;
 if(state_.pending.active)return Error::sequence;
 const bool begin=f.script==0x80010d9eu;
 if(state_.stage==Stage::idle&&!begin){out=result(state_,Event::none);return Error::none;}
 if(!source_matches(m)||(state_.resource_active&&!asset_matches(m)))return Error::source;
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
 if(next.stage==Stage::battle_confirmation_pending||f.script!=next.next_script||!known_node(f.script,next.move_route)){
  clear(next);state_=next;out=result(next,Event::discarded,Reason::unsupported_path);return Error::none;
 }
 std::uint32_t v=0;
 if((f.script==0x800117d2u||f.script==0x80011824u)&&(!read(m,0x8015c648,4,v)||v!=0x800994d0u))return Error::source;
 std::uint32_t menu_value=0;
 if(f.script==0x800117efu||f.script==0x80011841u){
  std::uint32_t menu=0,row=0,value=0;
  if(!read(m,0x8013c12c,1,menu)||menu>=100||!read(m,0x80156168+menu,1,row)||row>=100||!read(m,0x80152660+row,1,value))return Error::memory;
  menu_value=value;
  if(value!=1&&!(f.script==0x800117efu&&value==0)){clear(next);state_=next;out=result(next,Event::discarded,Reason::unsupported_path);return Error::none;}
 }

 // Only the source-qualified menu constructor entries are acceptable.
 if(f.script==0x80011b35u&&(!read(m,0x8015c654,4,v)||v!=0x8009a518u))return Error::source;
 if(f.script==0x80011d16u&&(!read(m,0x8015c668,4,v)||v!=0x8009b248u))return Error::source;
 if(f.script==0x80011b4bu||f.script==0x80011bccu){
  std::uint32_t config=0,list=0,index=0,page=0,row=0,w=0,h=0,count=0,mount=0;
  if(!read(m,0x8013c0b8,4,config)||!range(m,config,6)||!read(m,0x8013bd74,4,list)||
     !range(m,list,257)||!read(m,0x8013c12c,1,index)||index>=100||
     !read(m,config+4,1,w)||!read(m,config+5,1,h)||!w||!h||w*h>128||
     !read(m,0x801575a0+index,1,page)||!page||!read(m,0x80156168+index,1,row)||
     !read(m,list+256,1,count)||!count||count>128)return Error::memory;
  const auto entry=(page-1)*w*h+row;
  if(entry>=count||!read(m,list+2*entry,2,mount))return Error::memory;
  mount=(mount>>1)&255u;
  if(f.script==0x80011bccu&&mount!=next.mount){clear(next);state_=next;out=result(next,Event::discarded,Reason::unsupported_path);return Error::none;}
  next.mount=mount;
 }
 if(f.script==0x80011cd0u){
  View target;if(!capture(m,f,target))return Error::memory;
  if(target.actor==next.actor){clear(next);state_=next;out=result(next,Event::discarded,Reason::unsupported_path);return Error::none;}
  next.target=target.actor;next.tx=target.x;next.ty=target.y;next.target_record=target.record;next.target_bound=true;
 }
 if(f.script==0x80011cd8u){
  if(!read(m,0x8013c0e6,2,v))return Error::memory;
  if(v||(next.record[4]&4u)){clear(next);state_=next;out=result(next,Event::discarded,Reason::unsupported_path);return Error::none;}
  std::uint32_t cache=0;if(!read(m,0x8013bd78,4,cache)||!range(m,cache,2072)||
   cache<0x80160000u||cache+2072>0x801c0000u||overlap(cache,2072,next.metadata,74*16)||overlap(cache,2072,next.map,4096))return Error::memory;
 }
 
 if(next.move_route){
  mv::Snapshot in;
  if(f.script==0x80011a8eu){
   if(!movement_snapshot(m,f,next,in,true))return Error::memory;
   if(next.movement.begin(in)!=mv::Error::none)return Error::move_begin;
  }else if(next.movement.view().phase!=mv::Phase::idle){
   if(!movement_snapshot(m,f,next,in))return Error::memory;
   if(next.movement.unchanged(in)!=mv::Error::none){clear(next);state_=next;out=result(next,Event::discarded,Reason::changed_actor);return Error::none;}
  }
 }
 next.pending={true,f.script,f.operand,f.sp,f.depth,f.logical,next.selected,next.mount,f.stack};
 next.pending.menu_value=menu_value;
 if(f.script==0x800111f9u){
  if(!next.move_route||next.movement.view().phase!=mv::Phase::completed||
     next.movement.view().post_marked)return Error::move_mark_context;
  if(!mark_context(m,f,next,next.pending.mark_root,next.pending.mark_mode))return Error::memory;
 }
 if(f.script==0x80011aa2u){
  std::uint32_t cx,cy,sx,sy;if(!read(m,0x801503ec,1,cx)||!read(m,0x801503ed,1,cy)||!read(m,0x801503de,1,sx)||!read(m,0x801503df,1,sy))return Error::memory;
  next.pending.move_x=(cx+sx)&255u;next.pending.move_y=(cy+sy)&255u;
 }

 if(f.script==0x800111a5u){
  if(!read(m,0x80152a3e,1,next.pending.hover)||!read(m,0x80152a3c,4,next.pending.hover_flags))return Error::memory;
  if(next.pending.hover!=255&&next.pending.hover!=next.actor){
   clear(next);state_=next;out=result(next,Event::discarded,Reason::unsupported_path);return Error::none;
  }
  next.pending.root_or_02000000=next.pending.hover==next.actor;
 }
 state_=next;out=result(next,Event::none);return Error::none;
}
Error Recognizer::after(Memory m,const std::uint32_t*g,std::uint32_t pc,Receipt&out)noexcept{
 if(pc!=after_pc)return Error::frame;
 if(!state_.pending.active){if(state_.stage!=Stage::idle)return Error::sequence;out=result(state_,Event::none);return Error::none;}
 if(!source_matches(m)||(state_.resource_active&&!asset_matches(m)))return Error::source;
 Frame f;auto err=frame(m,g,false,f);if(err!=Error::none)return err;
 if(g[31]!=after_pc||f.sp!=state_.pending.sp)return Error::frame;
 View next=state_;const auto&pre=state_.pending;const auto*n=node(pre.script);
 const auto*mc=next.move_route?move_case(pre.script,g[2]):nullptr;
 Node routed{};
 if(next.move_route&&move_node(pre.script)){
  if(!mc)return Error::move_return;
  const auto op=m.bytes[pre.script-0x80000000u];
  const auto kind=op==5||op==6?Kind::call:op==3||op==4?Kind::jump:op==8?Kind::ret:op==0x11?Kind::logical_value:Kind::move;
  routed={pre.script,mc->next,mc->raw,kind};n=&routed;
 }
 if(!n)return Error::sequence;
 if(!same_lifetime()){clear(next);state_=next;out=result(next,Event::discarded,Reason::changed_lifetime);return Error::none;}
 if(pre.script==0x80011ce9u)next.selected=next.target;
 if(pre.script==0x80011cd3u||pre.script==0x80011d26u)next.selected=next.actor;
 if(pre.script==0x800111a5u){
  std::uint32_t hover=0,flags=0;
  if(!read(m,0x80152a3e,1,hover)||!read(m,0x80152a3c,4,flags))return Error::memory;
  if(hover!=pre.hover||flags!=(pre.hover_flags&~2u))return Error::result;
  if(pre.root_or_02000000)next.record[3]|=2u;
 }
 if(next.move_route&&next.movement.view().phase!=mv::Phase::idle){
  mv::Snapshot in;if(!movement_snapshot(m,f,next,in))return Error::memory;
  mv::Error move_error=mv::Error::none;
  switch(pre.script){
  case 0x80011a8e:move_error=next.movement.origin_saved(in);break;
  case 0x80011aa2:
   if(in.dest_x!=pre.move_x||in.dest_y!=pre.move_y)return Error::move_destination;
   move_error=next.movement.destination(in);break;
  case 0x80011aa5:move_error=next.movement.eligibility(g[2],in);break;
  case 0x80011ad0:move_error=next.movement.planned(in);break;
  case 0x80011ae6:move_error=next.movement.next(g[2],in);break;
  case 0x80011afa:case 0x80011b08:move_error=next.movement.tick(g[2],in);break;
  case 0x80011233:move_error=next.movement.cancel(in);break;
  case 0x800111f9:{
   std::uint32_t root=0,mode=0;
   if(!mark_context(m,f,next,root,mode))return Error::memory;
   if(root!=pre.mark_root||mode!=pre.mark_mode)return Error::move_mark_context;
   move_error=next.movement.post_move_mark((pre.mark_mode&8u)!=0,in);break;
  }
  default:move_error=next.movement.unchanged(in);break;
  }
  if(move_error!=mv::Error::none)return movement_failure(move_error,pre.script);
  next.record=next.movement.view().record;next.x=next.record[0];next.y=next.record[1];
 }
 if(!actor_matches(m,f,next)){clear(next);state_=next;out=result(next,Event::discarded,Reason::changed_actor);return Error::none;}
 std::uint32_t expected=n->next,raw=g[2];
 if(pre.script==0x80016fc0u&&next.move_route&&pre.depth)expected=pre.stack[pre.depth-1];
 if(n->kind==Kind::ret&&expected==0&&pre.depth)expected=pre.stack[pre.depth-1];
 bool discard=false;Reason why=Reason::unsupported_path;
 if(n->kind==Kind::branch_context&&raw!=n->raw){if((raw&0xfffffff8u)!=0x5000u)return Error::result;discard=true;}
 else if(n->kind==Kind::probe&&raw==0x6003){discard=true;}
 else if(n->kind==Kind::branch_menu){if(raw!=(0x5000u|(f.logical<<1)))return Error::result;if(f.logical==1){expected=0x800111eb;next.move_route=true;}else if(f.logical!=2)discard=true;}
 else if(n->kind==Kind::menu_input){if(raw==0)expected=pre.script;else if(raw==0x5002)expected=0x800117e9;else if(raw==0x5006)expected=0x800117fe;else if(raw==0x5004){discard=true;why=Reason::cancelled;}else return Error::result;}
 else if(n->kind==Kind::weapon_input){if(raw==0)expected=pre.script;else if(raw==0x5002)expected=0x80011b4b;else if(raw==0x5006)expected=0x80011b76;else if(raw==0x5004){discard=true;why=Reason::cancelled;}else return Error::result;}
 else if(n->kind==Kind::input_bits){if(raw<0x5003||raw>0x500b||!(raw&1))return Error::result;expected=(raw==0x5007||raw==0x5009)?0x8001180c:0x800117dd;}
 else if(n->kind==Kind::branch&&raw!=n->raw){if((raw>>12)!=5)return Error::result;discard=true;}
 else if(n->kind==Kind::viewport){if(raw==0x5001)expected=0x801c033a;else if(raw==0x5003)expected=0x801c0341;else return Error::result;}
 else if(n->kind==Kind::effect_branch){if(raw!=0x500d&&raw!=0x500f)return Error::result;}
 else if(n->kind==Kind::target_role){if(raw!=0x5001&&raw!=0x5005&&raw!=0x5007){if(raw!=0x5003)return Error::result;discard=true;}}
 else if(n->kind==Kind::input_branch){
  if(raw<0x5003||raw>n->raw||!(raw&1))return Error::result;
  std::uint32_t d=0;const auto field=f.operand+(raw&0xfff);if(!read(m,field,2,d))return Error::memory;if(d&0x8000)d|=0xffff0000u;expected=field+d;
  if(!known_node(expected,next.move_route)){discard=true;why=Reason::cancelled;}
 }
 else if(n->kind==Kind::wait&&raw==0){expected=pre.script;}
 else if(raw!=n->raw)return Error::result;
 if(f.opcode!=std::uint32_t(m.bytes[pre.script-0x80000000u]))return Error::lineage;
 const bool call=n->kind==Kind::call,ret=n->kind==Kind::ret,jump=n->kind==Kind::jump;
 if(call||ret||jump){
  const unsigned width=(m.bytes[pre.script-0x80000000u]==6u||m.bytes[pre.script-0x80000000u]==4u)?4u:2u;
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
  if(n->kind==Kind::effect_branch){
   if(pre.depth>=32||f.depth!=pre.depth+1||f.stack[pre.depth]!=0x801c02ceu||!std::equal(f.stack.begin(),f.stack.begin()+pre.depth,pre.stack.begin()))return Error::lineage;
  }else if(f.depth!=pre.depth||!std::equal(f.stack.begin(),f.stack.begin()+f.depth,pre.stack.begin()))return Error::lineage;
  const auto delta=mc?std::uint32_t(mc->delta):n->kind==Kind::menu_build?2u:(n->kind==Kind::menu_constructor||n->kind==Kind::speed||n->kind==Kind::operand_advance||pre.script==0x80011c2cu)?1u:0u;
  if(f.operand!=pre.operand+delta||f.opcode!=std::uint32_t(m.bytes[pre.script-0x80000000u]))return Error::lineage;
  if(!discard){
   std::uint32_t actual=0;
   if(raw==0)actual=pre.script;
   else if((raw>>12)==5){std::uint32_t disp=0;const auto field=f.operand+(raw&0xfff);if(!read(m,field,2,disp))return Error::memory;if(disp&0x8000)disp|=0xffff0000u;actual=field+disp;}
   else if((raw>>12)==6||(raw>>12)==13||(raw>>12)==8)actual=f.operand+(raw&0xfff);
   else return Error::result;
   if(actual!=expected)return Error::lineage;
  }
 }
 if(n->kind==Kind::menu_logical&&f.logical!=pre.menu_value+1)return Error::result;
 if(n->kind==Kind::logical&&f.logical!=0)return Error::result;
 if(n->kind==Kind::logical_value&&f.logical!=m.bytes[pre.script-0x80000000u+1])return Error::result;
 if(pre.script==0x800117c9u||pre.script==0x8001181bu){std::uint32_t actor=0;if(!read(m,0x8013bffc,1,actor)||actor!=next.actor)return Error::result;next.primary_bound=true;}

 if(pre.script==0x80011b4bu){std::uint32_t value=0;if(!read(m,0x8013c0ae,1,value)||value!=pre.mount)return Error::result;}
 if(pre.script==0x80011bccu){std::uint32_t value=0;if(!read(m,0x8013c0ac,1,value)||value!=pre.mount)return Error::result;next.mount_bound=true;}
 if(pre.script==0x80011cd8u){
  std::uint32_t count=0,actor=0,effect=0,arg=0;
  if(!read(m,0x8013c0e6,2,count)||count!=1||!read(m,0x80156a74,2,actor)||actor!=next.actor||
     !read(m,0x80156a76,2,effect)||effect!=3||!read(m,0x80156a70,4,arg)||arg)return Error::result;
 }
 if(pre.script==0x80010b76u){if(!asset_matches(m))return Error::source;next.resource_active=true;}
 if(pre.script==0x801c002bu){std::uint32_t actor=0,effect=0,count=0;
  if(!read(m,0x80156a6c,2,actor)||actor!=next.actor||!read(m,0x80156a6e,2,effect)||effect!=3||!read(m,0x8013c0e6,2,count)||count!=1)return Error::result;
 }
 if(pre.script==0x801c0030u){std::uint32_t count=0;if(!read(m,0x8013c0e6,2,count)||count)return Error::result;}
 if(pre.script==0x801c0333u)next.resource_active=false;
 if(pre.script==0x80011d14u){
  if(!read(m,0x8013c0ad,1,next.response_mount)||!read(m,0x8013c07c,1,next.response_action))return Error::memory;
  if(next.response_mount!=0xfbu||next.response_action!=1){clear(next);state_=next;out=result(next,Event::discarded,Reason::unsupported_path);return Error::none;}
  next.response_bound=true;
 }
 if(next.move_route){
  if(m.bytes[pre.script-0x80000000u]==0x12&&raw!=(0x5000u+2u*f.logical))return Error::move_logical;
  if(pre.script==0x80011841u&&f.logical!=pre.menu_value+1)return Error::move_logical;
  if(pre.script==0x80011ad2u){std::uint32_t kind=0;if(!read(m,0x8013c048,1,kind)||kind>7||raw!=(0x5001u|kind*2u))return Error::move_kind;}
  if(pre.script==0x80011a99u&&f.logical==0){discard=true;why=Reason::cancelled;}
  if(pre.script==0x80011233u){discard=true;why=Reason::cancelled;}
  if(!discard&&!known_node(expected,true)&&expected!=0x80011dca){discard=true;why=Reason::unsupported_path;}
  if(pre.script==0x8001128au){if(!next.movement.view().movement_completed)return Error::move_completion;next.move_route=false;}
 }
 if(discard){clear(next);state_=next;out=result(next,Event::discarded,why);return Error::none;}
 next.next_script=expected;next.depth=f.depth;next.stack=f.stack;next.pending={};
 Event event=pre.script==0x80010d9eu?Event::created:Event::advanced;
 if(expected==0x80011ba5u)next.stage=Stage::attack_selection_pending;
 if(expected==0x80011dcau){next.stage=Stage::battle_confirmation_pending;event=Event::battle_confirmation_pending;}
 state_=next;out=result(next,event);return Error::none;
}
}

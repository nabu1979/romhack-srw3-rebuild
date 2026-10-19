// Private authored prototype; no new license grant.
#include "producer_receipt.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <algorithm>
#include <cstring>
#include <limits>
#include <tuple>
#include <utility>
namespace srw3::ordinary_saber_producer_v3 {
namespace {
struct Span {std::uint32_t begin,size;};
constexpr Span spans[]={{0x80011b31,0x420},{0x80017350,0xd9},{0x80069aac,0x2120},
 {0x80087300,0x200},{0x800934f4,0xd78},{0x8009b248,0x714},
 {0x8011dc08,0x4fc},{0x801225c8,0x1e0},{0x80122760,0x3c},{0x80012779,0x18},{0x8001700a,0x10},
 {0x800c02a8,0x3bc},{0x800c1f00,0x300},{0x800c1a58,0x110},
 {0x80089000,0x1500},{0x80122c80,0x80},{0x800697bc,0x54},{0x800dcce8,0x370},{0x800b9e28,0x120},{0x800be3e8,0x1740},
 {0x800c06ac,0x1e0},{0x800c1d34,0x38},{0x800c8c9c,0x2e4},
 {0x800b4b78,0x54},{0x800b48d8,0x9c},{0x80122c64,0x8}};
constexpr const char* boot_sha="2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319";
bool range(Memory m,std::uint32_t a,std::uint32_t n)noexcept{return m.bytes&&m.size==0x200000&&n&&n<=m.size&&a>=0x80000000&&a<=0x80200000-n;}
bool read(Memory m,std::uint32_t a,unsigned n,std::uint32_t&v)noexcept{
 if((n!=1&&n!=2&&n!=4)||!range(m,a,n)||(n>1&&a%n))return false;
 v=0;for(unsigned i=0;i<n;++i)v|=std::uint32_t(m.bytes[a-0x80000000+i])<<(8*i);return true;
}
bool overlaps(Span a,Span b)noexcept{return a.begin<b.begin+b.size&&b.begin<a.begin+a.size;}
bool add(Memory m,Snapshot&s,std::uint32_t a,unsigned n)noexcept{
 if(s.count>=s.fields.size())return false;
 Field f{a,0,n};
 if(!read(m,a,n,f.value))return false;
 s.fields[s.count++]=f;return true;
}
bool capture(Memory m,std::uint32_t sp,Snapshot&s)noexcept{
 std::array<std::uint32_t,5> roots{};
 const std::uint32_t at[]={0x8013bd28,0x8013bd34,0x8013bd38,0x80152a38,0x80150cf0};
 const std::uint32_t sizes[]={74*16,23*30,23*12,4096,8192};
 for(unsigned i=0;i<5;++i){
  if(!read(m,at[i],4,roots[i])||!add(m,s,at[i],4))return false;
  const Span p{roots[i],sizes[i]};
  if((p.begin&3)||p.begin<0x8013c800||!range(m,p.begin,p.size)||p.begin+p.size>0x801c0000||
     overlaps(p,{0x8019141c,10880})||overlaps(p,{0x80150000,0x10000})||overlaps(p,{sp-0x2000,0x2020}))return false;
  for(unsigned j=0;j<i;++j)if(overlaps(p,{roots[j],sizes[j]}))return false;
 }
 constexpr unsigned slots[]={62,7},rows[]={22,9},robots[]={224,211},pilots[]={322,170},max_en[]={100,80};
 std::uint32_t value=0;
 for(unsigned i=0;i<2;++i){
  if(!read(m,0x8013bffc+i,1,value)||value!=slots[i]||!add(m,s,0x8013bffc+i,1))return false;
  const auto u=roots[0]+slots[i]*16,r=roots[1]+rows[i]*30,p=roots[2]+rows[i]*12;
  s.units[i]=u;s.robots[i]=r;s.pilots[i]=p;
  if(!read(m,u,1,s.x[i])||!read(m,u+1,1,s.y[i])||s.x[i]>=64||s.y[i]>=64||
     !read(m,u+2,1,value)||value!=rows[i]||!read(m,r,2,value)||value!=robots[i]||
     !read(m,r+16,1,value)||value!=rows[i]||!read(m,p,2,value)||value!=pilots[i]||
     !read(m,r+24,2,s.en[i])||s.en[i]>max_en[i]||
     !read(m,roots[3]+s.y[i]*64+s.x[i],1,value)||value!=slots[i])return false;
  for(auto pair:{Span{u,16},Span{r,30},Span{p,12}})for(unsigned j=0;j<pair.size;++j)if(!add(m,s,pair.begin+j,1))return false;
  if(!add(m,s,roots[3]+s.y[i]*64+s.x[i],1)||!add(m,s,roots[4]+s.y[i]*64+s.x[i],1))return false;
 }
 const auto dx=s.x[0]>s.x[1]?s.x[0]-s.x[1]:s.x[1]-s.x[0];
 const auto dy=s.y[0]>s.y[1]?s.y[0]-s.y[1]:s.y[1]-s.y[0];
 if(dx+dy!=1||!read(m,0x8013c0ac,1,value)||value!=1||!add(m,s,0x8013c0ac,1)||
    !read(m,0x80150391,1,value)||(value&15)!=9||!add(m,s,0x80150391,1))return false;
 std::uint32_t mode=0,event_base=0;
 if(!read(m,0x8013bd3c,4,mode)||!range(m,mode,0x13)||mode<0x8013c800||mode+0x13>0x801c0000||
    overlaps({mode,0x13},{0x8019141c,10880})||overlaps({mode,0x13},{0x80150000,0x10000})||
    overlaps({mode,0x13},{sp-0x2000,0x2020}))return false;
 for(unsigned i=0;i<5;++i)if(overlaps({mode,0x13},{roots[i],sizes[i]}))return false;
 if(!read(m,mode+0x12,1,value)||value!=1||!read(m,0x8013bd40,4,event_base)||event_base!=0x8019141c||
    !add(m,s,0x8013bd3c,4)||!add(m,s,mode+0x12,1)||!add(m,s,0x8013bd40,4))return false;
 return true;
}
bool unchanged(Memory m,const Snapshot&s)noexcept{
 if(s.count>s.fields.size())return false;
 for(unsigned i=0;i<s.count;++i){const auto&f=s.fields[i];std::uint32_t v=0;if(!read(m,f.address,f.width,v)||v!=f.value)return false;}return true;
}
struct Frame {std::uint32_t operand=0,opcode=0,sp=0,depth=0;std::array<std::uint32_t,8> stack{};};
Error frame(Memory m,const std::uint32_t*g,bool pre,Frame&f)noexcept{
 if(!g||g[0]||g[28]!=0x8013bcf0||g[16]!=0x80010490||g[17]!=0x8011dc08||
    (g[29]&3)||g[29]<0x80002000||g[29]>0x801fffe0)return Error::frame;
 std::uint32_t d=0,v=0;
 if(!read(m,0x8013bf78,4,f.operand)||!read(m,0x8013bf7c,4,f.opcode)||!read(m,0x8013bf98,4,d))return Error::memory;
 if(d<6||d>8||f.opcode>255)return Error::lineage;
 for(unsigned i=0;i<d;++i)if(!read(m,0x80150d08+4*i,4,f.stack[i])||!range(m,f.stack[i],1))return Error::memory;
 if(f.stack[5]!=0x800173b1)return Error::lineage;
 f.sp=g[29];f.depth=d;
 if(pre&&(!f.operand||!read(m,f.operand-1,1,v)||v!=f.opcode))return Error::frame;
 if(!pre&&g[31]!=after_pc)return Error::frame;
 return Error::none;
}
void clear(View&s)noexcept{auto serial=s.serial;s={};s.serial=serial;}
struct Node {std::uint32_t pc,next,raw;int delta;};
constexpr Node nodes[]={
 {0x80011d89,0x80011d8c,0x6002,0},{0x80011d8c,0x80011d80,0xf000,-13},
 {0x80011d80,0x80011d83,0x6001,1},{0x80011d83,0x80011d86,0xd002,0},
 {0x80011d86,0x80011d45,0xf000,-66},{0x80011d45,0x80011d48,0x6001,1},
 {0x80011d48,0x80011d4b,0x6001,1},{0x80011d4b,0x80011d4e,0xd002,0},
 {0x80011d4e,0x80011d52,0x6003,0},{0x80011d52,0x80011d55,0xd002,0},
 {0x80011d55,0x80011d5e,0x5002,0},{0x80011d5e,0x80011dfb,0x5001,0},
 {0x80011dfb,0x80011dfe,0x6002,0},{0x80011dfe,0x80011e01,0x6002,0},
 {0x80011e01,0x80011e04,0x6001,1},{0x80011e04,0x80011e07,0xd002,0},
 {0x80011e07,0x80011e0a,0xd002,0},{0x80011e0a,0x80011e31,0xf000,38},
 {0x80011e31,0x80012779,0xf000,2375},{0x80012779,0x80012790,0x5001,0},
 {0x80012790,0x80011e34,0xf000,-2397},{0x80011e34,0x8001700a,0xf000,20949},
 {0x8001700a,0x8001700c,0x6001,0},{0x8001700c,0x8001700f,0x6002,0},
 {0x8001700f,0x80192844,0xf000,1554484},
 {0x80192844,0x8019284a,0x6005,0},{0x8019284a,0x8019284e,0x6002,1},
 {0x8019284e,0x80192854,0x6005,0},{0x80192854,0x80192858,0x6002,1},
 {0x80192858,0x8019285e,0x6005,0},{0x8019285e,0x80192862,0x6002,1},
 {0x80192862,0x80017012,0xf000,-1554513},
 {0x80017012,0x80017015,0x6001,1},{0x80017015,0x80017017,0x6001,0},
 {0x80017017,0x80017019,0x6001,0},{0x80017019,0x80011e39,0xf000,-20961},
 {0x80011e39,0x80011e3d,0x6003,0},{0x80011e3d,0x80011e41,0x6002,1},
 {0x80011e41,0x80011e48,0x5004,0},{0x80011e48,0x80011e4f,0x5004,0}};
bool scene_command(std::uint32_t p)noexcept{return p>=0x80192844&&p<=0x80192862;}
bool scene_compare(std::uint32_t p)noexcept{return p==0x80192844||p==0x8019284e||p==0x80192858;}
const Node* node(std::uint32_t p)noexcept{for(const auto&n:nodes)if(n.pc==p)return &n;return nullptr;}
bool menu_value(Memory m,std::uint32_t&v)noexcept{
 std::uint32_t index=0,row=0;
 return read(m,0x8013c12c,1,index)&&index<100&&read(m,0x80156168+index,1,row)&&row<100&&read(m,0x80152660+row,1,v);
}
bool chosen_weapon(Memory m,std::uint32_t&slot)noexcept{
 std::uint32_t config=0,list=0,index=0,page=0,row=0,w=0,h=0,count=0,word=0;
 if(!read(m,0x8013c0b8,4,config)||!range(m,config,6)||!read(m,0x8013bd74,4,list)||!range(m,list,257)||
    !read(m,0x8013c12c,1,index)||index>=100||!read(m,config+4,1,w)||!read(m,config+5,1,h)||
    !w||!h||w*h>128||!read(m,0x801575a0+index,1,page)||!page||
    !read(m,0x80156168+index,1,row)||!read(m,list+256,1,count)||!count||count>128)return false;
 const auto entry=(page-1)*w*h+row;if(entry>=count||!read(m,list+entry*2,2,word))return false;
 slot=(word>>1)&255;return true;
}
}
bool equal(const Snapshot&a,const Snapshot&b)noexcept{
 if(a.count!=b.count||a.x!=b.x||a.y!=b.y||a.en!=b.en||a.units!=b.units||a.robots!=b.robots||a.pilots!=b.pilots)return false;
 for(unsigned i=0;i<a.fields.size();++i)if(std::tie(a.fields[i].address,a.fields[i].value,a.fields[i].width)!=std::tie(b.fields[i].address,b.fields[i].value,b.fields[i].width))return false;
 return true;
}
bool equal(const ProducerReceipt&a,const ProducerReceipt&b)noexcept{return std::tie(a.owner_,a.serial_,a.boot_,a.progress_,a.operation_,a.epoch_)==std::tie(b.owner_,b.serial_,b.boot_,b.progress_,b.operation_,b.epoch_);}
bool equal(const View&a,const View&b)noexcept{return std::tie(a.stage,a.serial,a.boot,a.progress,a.operation,a.epoch,a.next,a.sp,a.depth,a.event_flags,a.stack,a.pending,a.script,a.operand,a.opcode,a.menu)==std::tie(b.stage,b.serial,b.boot,b.progress,b.operation,b.epoch,b.next,b.sp,b.depth,b.event_flags,b.stack,b.pending,b.script,b.operand,b.opcode,b.menu)&&equal(a.snapshot,b.snapshot);}
Error authenticate(const std::vector<std::uint8_t>&boot,Source&out)noexcept{
 try{if(boot.size()!=1232896||fixed_exchange::sha256(boot)!=boot_sha)return Error::source;Source next;next.boot_=boot;next.verified_=true;out=std::move(next);return Error::none;}catch(...){return Error::source;}
}
bool Gate::source_matches(Memory m)const noexcept{
 if(!source_.verified_)return false;
 for(auto s:spans){if(!range(m,s.begin,s.size))return false;const auto off=s.begin-0x8000f800;
  if(off>source_.boot_.size()||s.size>source_.boot_.size()-off||std::memcmp(m.bytes+s.begin-0x80000000,source_.boot_.data()+off,s.size))return false;}
 try{
  constexpr std::uint32_t base=0x8019141c,size=10880;
  if(!range(m,base,size))return false;
  const auto*p=m.bytes+base-0x80000000;
  return fixed_exchange::sha256(std::vector<std::uint8_t>(p,p+size))=="2b816a321e8b20a5a2bd9d6a74d3c4b0ac62f6a140e4a42e6a65641c48d84ece";
 }catch(...){return false;}
}
bool Gate::same_lifetime()const noexcept{return life_.started()&&life_.phase()==life::Phase::idle&&life_.boot_generation()==state_.boot&&life_.progress_generation()==state_.progress&&life_.operation_serial()==state_.operation&&life_.encounter_epoch()==state_.epoch;}
void Gate::invalidate(Notice&out)noexcept{const bool had=state_.stage!=Stage::idle;clear(state_);out={had?Event::discarded:Event::none,state_.serial};}
void Gate::discard(Notice&out,DiscardReason reason)noexcept{invalidate(out);out.reason=reason;}
Error Gate::before(Memory m,const std::uint32_t*g,std::uint32_t pc,Notice&out)noexcept{
 if(pc!=before_pc)return Error::frame;
 std::uint32_t operand=0;if(!read(m,0x8013bf78,4,operand))return Error::memory;
 const bool begin=operand==0x80011d8a;
 if(state_.stage==Stage::idle&&!begin){out={Event::none,state_.serial};return Error::none;}
 if(state_.pending)return Error::sequence;
 if(!source_matches(m))return Error::source;
 Frame f;auto e=frame(m,g,true,f);if(e!=Error::none)return e;
 View next=state_;
 if(begin){
  if(f.depth!=6)return Error::lineage;
  if(!life_.started()||life_.phase()!=life::Phase::idle){discard(out,DiscardReason::lifecycle_snapshot);return Error::none;}
  if(state_.serial==std::numeric_limits<std::uint64_t>::max())return Error::exhausted;
  clear(next);next.serial=state_.serial+1;next.boot=life_.boot_generation();next.progress=life_.progress_generation();next.operation=life_.operation_serial();next.epoch=life_.encounter_epoch();next.sp=f.sp;next.stack=f.stack;next.depth=f.depth;
  std::uint32_t slot=0;if(!chosen_weapon(m,slot))return Error::memory;
  if(slot!=1){clear(next);state_=next;out={Event::discarded,next.serial,DiscardReason::weapon_selection};return Error::none;}
  if(!capture(m,f.sp,next.snapshot))return Error::memory;
  next.stage=Stage::writer_pending;next.next=f.operand-1;
 }else{
  if(!same_lifetime()||!unchanged(m,next.snapshot)){discard(out,DiscardReason::lifecycle_snapshot);return Error::none;}
  std::uint32_t response=0;if(!read(m,0x8013c0ad,1,response))return Error::memory;
  if(response!=1){discard(out,DiscardReason::response_changed);return Error::none;}
  if(f.sp!=next.sp||f.stack!=next.stack||f.depth!=next.depth)return Error::lineage;
 }
 const auto script=f.operand-1;
 if(next.stage==Stage::producer_pending&&script==0x80011e4f){out={Event::none,next.serial};return Error::none;}
 if(script!=next.next||!node(script)){discard(out,DiscardReason::unexpected_path);return Error::none;}
 std::uint32_t value=0;
 if((script==0x80011d80&&(!read(m,0x8015c668,4,value)||value!=0x8009b248))||
    (script==0x80011d48&&(!read(m,0x8015c66c,4,value)||value!=0x8009b76c)))return Error::source;
 if(script==0x80011d5e){if(!menu_value(m,value))return Error::memory;if(value!=0){discard(out,DiscardReason::start_choice);return Error::none;}}
 if(script==0x80012779&&(!read(m,0x8013c048,1,value)||value>7||value==2)){discard(out,DiscardReason::action_kind);return Error::none;}
 if(!read(m,0x801564ac,4,next.event_flags))return Error::memory;
 if((script==0x8001700f||scene_command(script))&&
    (!read(m,0x80156488,4,value)||value!=0x80192844))return Error::source;
 if(script==0x80011e3d&&!(next.event_flags&0x100)){discard(out,DiscardReason::event_condition);return Error::none;}
 next.pending=true;next.script=script;next.operand=f.operand;next.opcode=f.opcode;next.menu=value;
 state_=next;out={Event::none,next.serial};return Error::none;
}
Error Gate::after(Memory m,const std::uint32_t*g,std::uint32_t pc,Notice&out)noexcept{
 if(pc!=after_pc)return Error::frame;
 if(!state_.pending){if(state_.stage==Stage::idle){out={Event::none,state_.serial};return Error::none;}return Error::sequence;}
 if(!source_matches(m))return Error::source;
 Frame f;auto e=frame(m,g,false,f);if(e!=Error::none)return e;
 if(!same_lifetime())return Error::sequence;
 auto expected_stack=state_.stack;auto expected_depth=state_.depth;
 const auto push=[&](std::uint32_t ret){if(expected_depth>=expected_stack.size())return false;expected_stack[expected_depth++]=ret;return true;};
 const auto pop=[&](){if(expected_depth<=6)return false;expected_stack[--expected_depth]=0;return true;};
 if((state_.script==0x80011e31&&!push(0x80011e34))||
    (state_.script==0x80011e34&&!push(0x80011e39))||
    (state_.script==0x8001700f&&!push(0x80017012))||
    ((state_.script==0x80012790||state_.script==0x80192862||state_.script==0x80017019)&&!pop()))return Error::lineage;
 if(f.sp!=state_.sp||f.stack!=expected_stack||f.depth!=expected_depth||f.opcode!=state_.opcode)return Error::lineage;
 std::uint32_t event_pointer=0,flags=0;
 if(expected_depth<state_.depth&&(!read(m,0x80150d08+4*expected_depth,4,flags)||flags!=0))return Error::lineage;
 // Authenticate the actual original comparisons and their non-dialogue route.
 // Never synthesize a pilot-pair decision from the two selected rows.
 if((state_.script==0x8001700c||state_.script==0x8001700f||scene_command(state_.script))&&
    (!read(m,0x80156488,4,event_pointer)||event_pointer!=(state_.script==0x80192862?0x80192863:0x80192844)))return Error::result;
 if(state_.script==0x8001700f||scene_command(state_.script)){
  const auto expected=state_.script==0x8001700f?state_.event_flags&~0xf00u:
      (scene_compare(state_.script)||state_.script==0x80192862)?state_.event_flags|0x100u:state_.event_flags;
  if(!read(m,0x801564ac,4,flags)||flags!=expected||
     (scene_command(state_.script)&&!(flags&0x100u)))return Error::result;
 }
 if(!unchanged(m,state_.snapshot))return Error::receipt;
 std::uint32_t slot=0;if(!read(m,0x8013c0ad,1,slot)||slot!=1)return Error::result;
 const auto*n=node(state_.script);if(!n)return Error::sequence;
 const auto raw=g[2];const bool wait=(n->pc==0x80011d52||n->pc==0x80011d55)&&raw==0;
 const auto expected_raw=n->pc==0x80012779?(0x5001u|(state_.menu<<1)):n->raw;
 if(raw!=expected_raw&&!wait){
  if(n->pc==0x80011d55&&(raw==0x5004||raw==0x5006)){discard(out,DiscardReason::menu_cancel);return Error::none;}
  return Error::result;
 }
 if(f.operand!=std::uint32_t(std::int64_t(state_.operand)+(wait?0:n->delta)))return Error::lineage;
 View next=state_;next.stack=expected_stack;next.depth=expected_depth;next.pending=false;next.next=wait?n->pc:n->next;Event event=Event::advanced;
 if(n->pc==0x80011d89){next.stage=Stage::selected;event=Event::selected;}
 if(n->pc==0x80011d5e){next.stage=Stage::start_pending;event=Event::start_pending;}
 if(n->pc==0x80011e48){next.stage=Stage::producer_pending;event=Event::producer_pending;}
 state_=next;out={event,next.serial};return Error::none;
}
Error Gate::prepare_producer(ProducerReceipt&out)const noexcept{
 if(state_.stage!=Stage::producer_pending||state_.pending||!same_lifetime())return Error::receipt;
 ProducerReceipt next;next.owner_=this;next.serial_=state_.serial;next.boot_=state_.boot;next.progress_=state_.progress;next.operation_=state_.operation;next.epoch_=state_.epoch;out=next;return Error::none;
}
Error Gate::check_producer(Memory m,const std::uint32_t*g,const ProducerReceipt&r,Snapshot&out)const noexcept{
 if(!g||g[0]||g[28]!=0x8013bcf0||g[29]+0x18!=state_.sp||g[31]!=0x80093528)return Error::frame;
 if(!source_matches(m)||!unchanged(m,state_.snapshot))return Error::source;
 std::uint32_t v=0;
 if(!read(m,g[29]+0x10,4,v)||v!=after_pc||!read(m,0x8013bf78,4,v)||v!=0x80011e50||
    !read(m,0x8013bf7c,4,v)||v!=0x89||!read(m,0x8013bf98,4,v)||v!=6||
    !read(m,0x8013c0ad,1,v)||v!=1)return Error::lineage;
 for(unsigned i=0;i<6;++i)if(!read(m,0x80150d08+4*i,4,v)||v!=state_.stack[i])return Error::lineage;
 ProducerReceipt expected;const auto e=prepare_producer(expected);if(e!=Error::none||!equal(r,expected))return Error::receipt;out=state_.snapshot;return Error::none;
}
}

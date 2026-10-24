// Reused authored synthetic Fixture only; no game data embedded.
#include "native_binding.h"
#include "native_notifications.h"
#include "sha256.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iterator>
#include <vector>
using namespace srw3::native_binding;
namespace {
unsigned checks;
void check(bool yes,const char* why){++checks;if(!yes){std::fprintf(stderr,"FAIL: %s\n",why);std::exit(1);}}
struct Fixture {
 Binding owner;std::vector<unsigned char> ram=std::vector<unsigned char>(0x200000);
 std::array<std::uint32_t,32> g{};std::array<std::uint32_t,9> original_saved{};
 std::uint64_t epoch=1;Proof proof{true,true,true,true,Failure::none,LiveScript::pinned};bool player;unsigned base;bool opaque{},bad_current_body{},bad_last_body{},bad_opaque_body{};
 static constexpr unsigned sp=0x801ff000u;
 explicit Fixture(bool p,unsigned caller=0x80011375u):player(p),base(p?1:6){
  g[28]=0x8013bcf0;g[29]=sp;g[31]=0x80069af4;
  put(0x8013c12c,p?10:11,1);put(0x8013bf98,base);
  for(unsigned i=0;i<base;++i)put(0x80150d08+4*i,p?caller:(i==5?0x800173b1:0x80011100+4*i));
  put(0x80011d55,0x51,1);put(0x80011d56,1,1);put(0x80011d57,0,1);
  put(0x80011d5e,0x51,1);put(0x80011d5f,2,1);
  put(0x80011dca,0x52,1);put(0x80011dcb,0,1);put(0x80011dcc,0,1);put(0x80011dcd,0x10,1);
  put(0x80011dce,0x2d,2);put(0x80011dd0,4,2);put(0x80011dd2,0xfff5,2);
  put(0x80011dc7,0xa,1);put(0x80011dc8,1,2);
  put(0x8011e028,0x8006a72c);put(0x8011e02c,0x8006ae90);put(0x8011e054,0x8006b64c);
  table(0x51,0x8006a5cc);table(0x52,0x8006b608);table(0xa,0x80069fe4);
  table(0x89,0x800934f4);table(0xd0,0x800b9e28);table(0xf0,0x800c1a58);
  table(4,0x80069d98);table(0xee,0x800be3e8);table(0x11,0x8006a21c);table(0xe7,0x800c1f00);put(0x80122ca8,0x800c21a4);table(0xe8,0x800c02a8);table(6,0x80069e40);table(5,0x80069de0);table(8,0x80069f18);table(0x61,0x800dcce8);
  put(0x80122770,0x8009426c);put(0x80122774,0x800957a8);put(0x80122788,0x80097a58);put(0x80122b68,0x800b9ed4);
  for(unsigned i=0;i<16;++i)put(0x80156010+2*i,0xffffu^(1u<<i),2);
 }
 void table(unsigned op,unsigned target){put(0x8011dc08+4*op,target);}
 void put(unsigned a,unsigned x,unsigned n=4){for(unsigned i=0;i<n;++i)ram.at(a-0x80000000+i)=static_cast<unsigned char>(x>>(8*i));}
 unsigned read(unsigned a,unsigned n=4){unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(ram.at(a-0x80000000+i))<<(8*i);return v;}
 Frame f(){
  auto p=proof;
  if(opaque){
   auto classify=[](unsigned a){return a>=0x80010000u&&a<0x80054800u?LiveScript::pinned:a>0x80000000u&&a<0x80200000u?LiveScript::external:LiveScript::invalid;};
   auto merge=[](LiveScript a,LiveScript b){return a==LiveScript::invalid||b==LiveScript::invalid?LiveScript::invalid:a==LiveScript::external||b==LiveScript::external?LiveScript::external:LiveScript::pinned;};
   const auto a=read(0x8013bf78);p.components=true;p.return_count=read(0x8013bf98);p.current=bad_current_body?LiveScript::invalid:merge(classify(a-1),classify(a));p.live=p.current;
   for(unsigned i=0;i<p.return_count&&i<32;++i){p.returns[i]=classify(read(0x80150d08+4*i));if((bad_last_body&&i==5)||(bad_opaque_body&&i==3))p.returns[i]=LiveScript::invalid;p.live=merge(p.live,p.returns[i]);}
   if(p.live!=LiveScript::pinned)p.failure=p.live==LiveScript::external?Failure::source_dynamic_script:Failure::source_stack_script;
  }
  return {g.data(),{ram.data(),ram.size()},epoch,p};
 }
 template<class F> auto immutable(F fn){const auto a=g;const auto b=ram;auto r=fn();check(g==a&&ram==b,"binding never writes CPU or RAM");return r;}
 void note(unsigned e,unsigned a=0,unsigned b=0){immutable([&]{owner.note(f(),e,a,b);return 0;});}
 void dispatch(unsigned a,unsigned op,unsigned sub){
  put(a-1,op,1);put(a,sub,1);put(0x8013bf78,a);put(0x8013bf7c,op);
  g[29]=sp;g[31]=0x80069af4;g[2]=read(0x8011dc08+4*op);
  for(unsigned i=0;i<8;++i)original_saved[i]=g[16+i];
  original_saved[8]=g[30];note(SRW_VISUAL_VM_DISPATCH,g[2]);
 }
 void ret(unsigned v){g[29]=sp;g[31]=0x80069af4;g[2]=v;for(unsigned i=0;i<8;++i)g[16+i]=original_saved[i];g[30]=original_saved[8];put(sp-8,0x80069af4);note(SRW_VISUAL_VM_RETURN,v);}
 void packet(unsigned held,unsigned edge,bool valid=true){
  const auto old=g;g[29]=0x801fd000;g[31]=0x80055000;note(SRW_VISUAL_INPUT_BEGIN);g[29]-=24;
  for(unsigned port=0;port<2;++port){
   g[15]=port;g[12]=0x80156440+port*0x22;g[10]=0x801557e0+port*8;
   note(SRW_VISUAL_INPUT_PORT_BEGIN,port);note(SRW_VISUAL_INPUT_HEADER,valid?0:0xff,0x41);
   if(valid){note(SRW_VISUAL_INPUT_VALID_BRANCH,port);note(SRW_VISUAL_INPUT_WORD,(~held)&0xffff,port);}
   if(port==0){put(0x801557e2,edge,2);put(0x801557e4,held,2);put(0x801557e6,0,2);put(0x801557f2,edge,2);put(0x801557f4,held,2);put(0x801557f6,0,2);}
   note(SRW_VISUAL_INPUT_PUBLISH,port);
  }
  g=old;
 }
 void prompt(){dispatch(player?0x80011dcb:0x80011d56,player?0x52:0x51,player?0:1);}
 void callback(){
  put(sp-8,0x80069af4);g[29]=sp-24;
  if(player){g[31]=0x8006b63c;g[4]=read(0x801557f4,2);g[5]=0;}
  else{g[31]=0x8006a600;note(SRW_VISUAL_CONFIRM_ENTER);g[29]=sp-64;put(sp-32,0x8006a600);g[19]=read(0x801557f2,2);g[16]=g[19];g[2]=0;}
 }
 bool allow(){return immutable([&]{return owner.confirm(f(),0,player);});}
 void release(){prompt();packet(0,0);callback();check(!allow(),"release only arms");ret(player?0x5007:0);if(player){dispatch(0x80011dc8,0xa,1);ret(0xd002);}}
 bool press(){prompt();packet(0x80,0x80);callback();return allow();}
 void confirm_input(){const auto count=owner.counters()[confirmed];ret(player?0x5003:0x5002);if(!player){dispatch(0x80011d5f,0x51,2);ret(0x5001);}check(owner.counters()[confirmed]==count+1,"confirmed receipt reaches binding");}
 void calculate(){dispatch(0x80011dfc,0x61,4);ret(0x6002);dispatch(0x80011e50,0x89,4);for(unsigned i=0;i<16;++i)put(0x8013c108+i,17+i,1);ret(0x6001);}
 void predicate(){put(0x80011e53,1,2);dispatch(0x80011e52,0xd0,2);g[29]=sp-48;g[31]=0x800b9ef8;g[2]=0;put(sp-32,0x800b9e5c);put(sp-8,0x80069af4);}
 bool choose(){return immutable([&]{return owner.branch(f());});}
 void join(bool scope=true){ret(0x6003);dispatch(0x80011e56,0xf0,0);put(0x8013bf78,0x80011e64);ret(0xf000);dispatch(0x80011e65,0x89,0xa);ret(0x6001);if(scope)shared();}
 void shared_open(){
  dispatch(0x80011e6a,6,0xbc);put(0x8013bf98,base+1);put(0x80150d08+4*base,0x80011e6e);put(0x8013bf78,0x80017026);ret(0xf000);
  dispatch(0x80017027,0xee,0x17);ret(0x6001);
  put(0x8001702a,0xff,1);dispatch(0x80017029,0xe8,0x0c);put(0x80156488,0x801928cb);ret(0x6002);
 }
 void shared_push(){
  put(0x8001702d,0xff,1);dispatch(0x8001702c,0xe8,0xf6);
  put(0x80150d08+4*(base+1),0x8001702e);put(0x8013bf98,base+2);put(0x8013bf78,0x801928cb);
  proof.live=LiveScript::external;proof.failure=Failure::source_dynamic_script;ret(0xf000);
 }
 void shared_close(){
  dispatch(0x80193162,0xe7,3);put(0x8013bf98,base+1);put(0x8013bf78,0x8001702e);put(0x80150d08+4*(base+1),0);put(0x80156488,0x80193162);
  proof.live=LiveScript::pinned;proof.failure=Failure::none;ret(0xf000);
  dispatch(0x8001702f,0xee,0x18);ret(0x6001);dispatch(0x80017031,0x11,0);ret(0x6001);
  dispatch(0x80017033,8,0);put(0x8013bf98,base);put(0x8013bf78,0x80011e6e);ret(0xf000);
 }
 void ordinary_d0(unsigned a,unsigned flag,unsigned masked){
  put(a+1,flag,2);dispatch(a,0xd0,2);g[29]=sp-48;g[31]=0x800b9ef8;g[2]=masked;put(sp-32,0x800b9e5c);put(sp-8,0x80069af4);
  const auto before=owner.counters();check(!choose(),"ordinary D0 keeps the original predicate");
  check(owner.counters()[sequence_reject]==before[sequence_reject]&&owner.counters()[branch_accept]==before[branch_accept]&&owner.token_failure()==Failure::none,"ordinary D0 is not a repeated skip decision");ret(0x6003);
 }
 void shared(){shared_open();shared_push();ordinary_d0(0x80192900,0x14c,0);ordinary_d0(0x80192911,0x112,0x40);shared_close();}
 void outer_exit(){
  dispatch(0x80011f51,8,0);put(0x8013bf98,base);put(0x8013bf78,0x80011e8a);ret(0xf000);
  put(0x80011e92,0x11,1);put(0x80011e93,1,1);put(0x8013c0fd,1,1);
  dispatch(0x80011e95,8,0);put(0x8013bf98,base-1);put(0x8013bf78,read(0x80150d08+4*(base-1)));ret(0xf000);
 }
 void commit(){
  dispatch(0x80011e88,5,0);put(0x80150d08+base*4,0x80011e8a);put(0x8013bf98,base+1);put(0x8013bf78,0x80011eee);ret(0xf000);
  if(owner.branch_status().original_decision){
   put(0x80011eee,0x89,1);put(0x80011eef,5,1);put(0x8013bf78,0x80011eef);put(0x8013bf7c,0x89);g[2]=0x800934f4;g[31]=0x80069af4;g[29]=sp;
   check(!owner.presentation_ready(f()),"original decision cannot start renderer at canonical boundary");
  }
  dispatch(0x80011eef,0x89,5);g[29]=sp-24;g[31]=0x80093528;put(sp-8,0x80069af4);note(SRW_VISUAL_COMMIT_ENTER);
  g[2]=0x6001;note(SRW_VISUAL_COMMIT_TAIL,0x80093528);ret(0x6001);
 }
};
}

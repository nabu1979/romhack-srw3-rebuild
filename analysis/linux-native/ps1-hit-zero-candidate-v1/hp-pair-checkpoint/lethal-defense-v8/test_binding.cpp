#include "native_binding.h"
#include "native_source.h"
#include "b9_source_pins.h"
#include "native_notifications.h"
#include "sha256.h"
#include "cpu_state.h"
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
std::vector<unsigned char> runtime_ram(0x200000);
bool native_ok=true,registered=true;unsigned dirty_lo,dirty_hi;std::uint64_t runtime_epoch=1;
struct Fixture {
 Binding owner;std::vector<unsigned char> ram=std::vector<unsigned char>(0x200000);
 std::array<std::uint32_t,32> g{};std::array<std::uint32_t,9> original_saved{};
 std::uint64_t epoch=1;Proof proof{true,true,true,true,Failure::none,LiveScript::pinned};bool player;unsigned base;bool opaque{},bad_current_body{},bad_last_body{},bad_opaque_body{};
 static constexpr unsigned sp=0x801ff000u;
 explicit Fixture(bool p):player(p),base(p?1:6){
  g[28]=0x8013bcf0;g[29]=sp;g[31]=0x80069af4;
  put(0x8013c12c,p?10:11,1);put(0x8013bf98,base);
  for(unsigned i=0;i<base;++i)put(0x80150d08+4*i,p?0x80011375:(i==5?0x800173b1:0x80011100+4*i));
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
void positive(bool player){Fixture f(player);f.release();check(f.press(),"fresh input accepted");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"calculated original branch selected once");f.join();f.commit();check(f.owner.counters()[commit_complete]==1,"original commit full normal return observed");check(f.owner.branch_status().phase==srw3::native_no_animation::Phase::commit_completed,"commit machine terminal");check(f.owner.input_status().locked,"commit is not outer completion/rearm");
 f.dispatch(0x80011f51,8,0);f.put(0x8013bf98,f.base);f.put(0x8013bf78,0x80011e8a);f.ret(0xf000);check(f.owner.input_status().locked,"original nested return does not rearm");
}
void fallback_binding_tests(){
 for(bool player:{false,true})for(unsigned original:{0u,0x40u}){
  Fixture f(player);f.release();check(f.press(),"fallback input accepted");f.confirm_input();f.calculate();f.predicate();f.g[2]=original;
  check(!f.immutable([&]{return f.owner.branch(f.f(),false);}),"fallback preserves original predicate");
  check(f.owner.branch_status().original_decision,"original decision explicitly owned");
  f.ret(0x6003);f.dispatch(0x80011e56,0xf0,0);
  if(original){f.put(0x8013bf78,0x80011e64);f.ret(0xf000);}
  else{
   f.put(0x8013bf78,0x80011e57);f.ret(0x6002);
   check(f.owner.branch_status().phase==srw3::native_no_animation::Phase::passive_animation,"original animated arm becomes passive");
   f.proof.live=LiveScript::external;f.proof.failure=Failure::source_dynamic_script;
   f.dispatch(0x80192845,0x61,4);f.put(0x8013c10c,123);f.ret(0x6002);
   check(f.owner.token_failure()==Failure::none,"passive animation tolerates mutable original publication");
   f.proof.live=LiveScript::pinned;f.proof.failure=Failure::none;
  }
  f.dispatch(0x80011e65,0x89,0xa);f.ret(0x6001);f.shared();f.commit();f.outer_exit();
  check(f.owner.counters()[commit_complete]==1&&f.owner.counters()[completed]==1,"fallback single commit and outer exit");
  f.put(0x8013bf98,f.base);f.release();check(f.press(),"next fresh Square accepted after original animation");
  f.confirm_input();f.calculate();f.predicate();check(f.choose(),"next supported branch still works");f.join();f.commit();f.outer_exit();
  check(f.owner.counters()[commit_complete]==2&&f.owner.token_failure()==Failure::none,"fallback then supported sequence");
 }
}
void finite_e8_tests(){
 for(unsigned fault=0;fault<6;++fault){
  Fixture f(true);f.release();check(f.press(),"finite E8 setup");f.confirm_input();
  f.dispatch(0x80011e35,6,0);f.put(0x80150d0c,0x80011e39);f.put(0x8013bf98,2);f.put(0x8013bf78,0x8001700a);f.ret(0xf000);
  f.put(0x80156488,0x80192844);f.put(0x80017011,fault==2?0xfe:0xff,1);
  f.dispatch(fault==1?0x80017020:0x80017010,0xe8,0xf5);
  f.put(0x80150d10,fault==3?0x80017014:(fault==1?0x80017022:0x80017012));
  f.put(0x8013bf98,3);f.put(0x8013bf78,fault==4?0x80192845:0x80192844);
  if(fault==5){f.proof.live=LiveScript::invalid;f.proof.failure=Failure::source_current_script;}
  else if(!fault){f.proof.live=LiveScript::external;f.proof.failure=Failure::source_dynamic_script;}
  f.ret(0xf000);
  if(fault){check(f.owner.token_failure()!=Failure::none,"unknown E8 frame or unproven dynamic source rejects");}
  else{
   check(f.owner.token_failure()==Failure::none,"source-proven exact battle E8 push is ordinary ownership");
   f.dispatch(0x80192863,0xe7,3);f.put(0x8013bf98,2);f.put(0x8013bf78,0x80017012);f.put(0x80150d10,0);f.put(0x80156488,0x80192863);f.ret(0xf000);
   f.dispatch(0x80017013,8,0);f.put(0x8013bf98,1);f.put(0x8013bf78,0x80011e39);f.ret(0xf000);
   f.proof.live=LiveScript::pinned;f.proof.failure=Failure::none;f.calculate();check(f.owner.counters()[calculation]==1,"finite E8 push/pop preserves later calculation owner");
  }
 }
 Fixture f(true);f.release();check(f.press(),"first token failure setup");f.confirm_input();
 f.proof.fixed_scripts=false;f.proof.failure=Failure::source_current_script;f.note(SRW_VISUAL_INPUT_BEGIN);
 check(f.owner.token_failure()==Failure::source_current_script,"first token loss reason retained");
 f.proof={true,true,true,true,Failure::none,LiveScript::pinned};f.ret(0x6001);
 check(f.owner.token_failure()==Failure::source_current_script,"later sequence error does not overwrite first token loss");
}
void finite_e7_tests(){
 const Failure expected[]={Failure::none,Failure::return_pop_depth,Failure::return_pop_operand,
  Failure::return_value,Failure::return_pop_clear,Failure::return_e7_resume,
  Failure::return_preserved_prefix,Failure::return_base_prefix,Failure::return_depth,
  Failure::return_depth,Failure::return_depth,Failure::return_base_depth};
 for(unsigned fault=0;fault<12;++fault){
  Fixture f(true);f.release();check(f.press(),"finite E7 setup");f.confirm_input();
  f.dispatch(0x80011e35,6,0);f.put(0x80150d0c,0x80011e39);f.put(0x8013bf98,2);f.put(0x8013bf78,0x8001700a);f.ret(0xf000);
  if(fault==10){
   // Same apparent top slot without the exact E8 normal-return receipt.
   f.dispatch(0x80017010,5,0);f.put(0x80150d10,0x80017012);f.put(0x8013bf98,3);f.put(0x8013bf78,0x80192844);f.ret(0xf000);
  }else{
   f.put(0x80156488,0x80192844);f.put(0x80017011,0xff,1);f.dispatch(0x80017010,0xe8,0xf5);
   f.put(0x80150d10,0x80017012);f.put(0x8013bf98,3);f.put(0x8013bf78,0x80192844);f.ret(0xf000);
  }
  f.proof.live=LiveScript::external;f.proof.failure=Failure::source_dynamic_script;
  if(fault==9)f.put(0x80122ca8,0x800c21a8);
  f.dispatch(0x80192863,0xe7,fault==8?2:3);
  f.put(0x8013bf98,fault==1?3:fault==11?0:2);
  f.put(0x8013bf78,fault==2?0x80017013:0x80017012);
  f.put(0x80150d10,fault==4?0x80017012:0);f.put(0x80156488,fault==5?0x80192864:0x80192863);
  if(fault==6)f.put(0x80150d0c,0x80011e3a);
  if(fault==7)f.put(0x80150d08,0x80011376);
  f.ret(fault==3?0x6001:0xf000);
  check(f.owner.token_failure()==expected[fault],"E7 first failure has fixed precise classification");
  if(!fault){
   f.proof.live=LiveScript::pinned;f.proof.failure=Failure::none;
   f.dispatch(0x8001701a,8,0);f.put(0x8013bf98,1);f.put(0x8013bf78,0x80011e39);f.ret(0xf000);
   f.calculate();f.predicate();check(f.choose(),"actual E8/E7 prelude admits original calculated branch");f.join();f.commit();f.outer_exit();
   check(f.owner.counters()[commit_complete]==1&&f.owner.counters()[completed]==1,"actual E8/E7 route retains commit and outer exit ownership");
  }else{
   f.proof.live=LiveScript::pinned;f.proof.failure=Failure::none;f.calculate();
   check(f.owner.token_failure()==expected[fault]&&f.owner.counters()[calculation]==0,"E7 failure stays first and cannot reach branch owner");
  }
 }
}
void prelude_boundary_tests(){
 {Fixture f(true);f.proof.live=LiveScript::external;f.proof.failure=Failure::source_dynamic_script;f.prompt();
  check(f.owner.counters()[source_reject]==1&&f.owner.input_status().phase!=srw3::ps1_input::Phase::prompt,"external script without pending or exit receipt rejects");}

 for(unsigned fault=0;fault<6;++fault){
  Fixture f(true);f.release();check(f.press(),"prelude boundary setup");f.confirm_input();
  f.proof.live=LiveScript::external;f.proof.failure=Failure::source_dynamic_script;
  if(fault==1)f.proof.fixed_tables=false;
  if(fault==2)f.proof.fixed_scripts=false;
  if(fault==3)f.put(0x80150d08,0x80011376);
  f.dispatch(0x80192845,fault==4?0x52:0x61,4);f.ret(0x6002);
  if(fault==0){f.proof.live=LiveScript::pinned;f.proof.failure=Failure::none;}
  f.calculate();
  check(f.owner.counters()[calculation]==(fault==0?1u:0u),"only intact transparent prelude returning to pinned calc can start branch machine");
 }
}
void rearm_tests(){
 for(bool player:{false,true}){
  Fixture f(player);f.release();check(f.press(),"rearm first press");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"rearm first branch");f.join();f.commit();
  check(f.owner.input_status().locked,"commit still holds input lock");f.outer_exit();
  check(f.owner.counters()[completed]==1,"separate original outer pop completed");
  check(f.owner.input_status().phase==srw3::ps1_input::Phase::await_next_prompt&&f.owner.input_status().locked,"exit alone remains locked");
  f.proof.live=LiveScript::external;f.proof.failure=Failure::source_dynamic_script;
  f.dispatch(0x80192845,0x61,4);f.ret(0x6002);
  check(f.owner.input_status().phase==srw3::ps1_input::Phase::await_next_prompt,"unmodified unrelated VM after exit does not pretend to be prompt");
  if(!player){
   f.put(0x8013bf98,f.base);f.put(0x80150d08,0x80192844);f.prompt();
   check(f.owner.input_status().phase==srw3::ps1_input::Phase::await_next_prompt&&f.owner.input_status().locked,"external-prefix enemy prompt cannot consume verified exit receipt");
   f.ret(0);f.put(0x80150d08,0x80011100);
  }
  f.proof.live=LiveScript::pinned;f.proof.failure=Failure::none;f.put(0x8013bf98,f.base);
  check(!f.press(),"next prompt cannot reuse held Square");f.ret(player?0x5007:0);if(player){f.dispatch(0x80011dc8,0xa,1);f.ret(0xd002);}
  f.release();check(f.press(),"independent next prompt needs fresh release press");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"second battle branch admitted");f.join();f.commit();f.outer_exit();
  check(f.owner.counters()[commit_complete]==2&&f.owner.counters()[completed]==2,"two independent full original battles");
 }
}
void shared_scope_tests(){
 for(unsigned fault=0;fault<10;++fault){
  Fixture f(true);f.release();check(f.press(),"shared scope setup");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"shared scope branch chosen");f.join(false);
  if(fault==1){f.proof.live=LiveScript::external;f.proof.failure=Failure::source_dynamic_script;f.dispatch(0x801928cc,0x61,4);}
  else if(fault==2){f.commit();}
  else{
   f.shared_open();
   if(fault==3)f.put(0x80150d0c,0x80011e6f);
   if(fault==4){f.dispatch(0x8001702c,0xe8,0xf5);}
   else{
    f.shared_push();
    if(fault==5)f.put(0x80150d10,0x8001702f);
    if(fault==6)f.proof.fixed_tables=false;
    if(fault==7){f.dispatch(0x801928cc,0x89,4);}
    else if(fault==8){f.dispatch(0x801928cc,0x52,0);}
    else{
     f.dispatch(0x801928cc,0x61,4);f.ret(0x6002);
     // Ordinary shared effects are not reclassified as a second calculation.
     if(!fault)f.put(0x8013c108,0xaa,1);
     if(fault==9){f.dispatch(0x80193162,0xe7,3);f.put(0x8013bf98,2);f.put(0x8013bf78,0x8001702f);f.put(0x80150d10,0);f.put(0x80156488,0x80193162);f.proof.live=LiveScript::pinned;f.ret(0xf000);}
     else f.shared_close();
    }
   }
  }
  if(!fault){f.commit();f.outer_exit();check(f.owner.counters()[commit_complete]==1&&f.owner.counters()[completed]==1&&f.owner.token_failure()==Failure::none,"bounded original shared effects preserve commit ownership");}
  else check(f.owner.token_failure()!=Failure::none&&f.owner.counters()[commit_complete]==0,"external shared scope escape or bad frame rejects before commit");
 }
}
void hook_routing_tests(){
 {Fixture f(true);const auto before=f.owner.counters();check(!f.choose(),"unowned D0 does not select a branch");f.note(SRW_VISUAL_CONFIRM_ENTER);check(!f.allow(),"unowned confirmation does not add input");f.note(SRW_VISUAL_COMMIT_ENTER);f.note(SRW_VISUAL_COMMIT_TAIL);
  check(f.owner.counters()[sequence_reject]==before[sequence_reject]&&f.owner.counters()[input_accept]==0&&f.owner.counters()[branch_accept]==0,"unowned hooks leave normal execution alone");}
 for(unsigned fault=0;fault<3;++fault){
  Fixture f(true);f.release();check(f.press(),"owned hook setup");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"owned branch selected once");
  if(fault==0){check(!f.choose()&&f.owner.token_failure()==Failure::branch_decision,"same owned predicate duplicate still rejects");continue;}
  f.join();
  if(fault==1){f.note(SRW_VISUAL_COMMIT_ENTER);check(f.owner.token_failure()==Failure::commit_frame,"unexpected commit hook during an owned battle is not silenced");}
  else{f.commit();const auto before=f.owner.counters()[sequence_reject];f.note(SRW_VISUAL_COMMIT_ENTER);f.note(SRW_VISUAL_COMMIT_TAIL);
   check(f.owner.counters()[sequence_reject]==before&&f.owner.counters()[commit_complete]==1,"completed commit hooks cannot create a second completion");f.outer_exit();check(f.owner.counters()[completed]==1,"transparent completed hooks retain actual outer exit proof");}
 }
}
void opaque_prefix_tests(){
 for(unsigned fault=0;fault<9;++fault){
  Fixture f(false);f.opaque=true;f.put(0x80150d14,0x801c03c0);
  if(fault==1)f.put(0x80150d14,0);
  if(fault==2)f.put(0x80150d14,0x80200000);
  if(fault==3)f.bad_current_body=true;
  if(fault==4)f.bad_last_body=true;
  if(fault==5)f.bad_opaque_body=true;
  f.release();const bool accepted=f.press();
  if(fault>=1&&fault<=4){check(!accepted,"invalid opaque address or required body proof rejects before local Square");continue;}
  check(accepted,"valid opaque ancestors do not need executable body provenance");
  if(fault==6)f.put(0x80150d14,0x801c03c1);
  if(fault==6){f.ret(0x5002);f.dispatch(0x80011d5f,0x51,2);f.ret(0x5001);}
  else f.confirm_input();
  if(fault==6){check(f.owner.counters()[calculation]==0&&f.owner.counters()[confirmed]==0,"changed opaque identity cannot confirm input");continue;}
  f.calculate();f.predicate();
  if(fault==7)f.put(0x8013bf78,0x801c03c0);
  if(fault==8)++f.epoch;
  if(fault>=7){check(!f.choose(),"opaque ancestor becoming current or crossing epoch cannot retain old branch authority");continue;}
  check(f.choose(),"enemy opaque identity reaches pinned calc and branch");f.join();f.commit();f.outer_exit();
  check(f.owner.counters()[commit_complete]==1&&f.owner.counters()[completed]==1&&f.owner.token_failure()==Failure::none,"opaque prefix retained through exact depth6 to5 exit");
  if(!fault){
   f.dispatch(0x801c03c1,0x61,4);f.ret(0x6002);
   check(f.owner.input_status().phase==srw3::ps1_input::Phase::await_next_prompt&&f.owner.input_status().locked,"post-exit external current remains ordinary unowned execution");
   f.put(0x8013bf98,6);f.put(0x80150d14,0x801d0200);
   check(!f.press(),"new opaque prompt cannot reuse held Square");f.ret(0);
   f.release();check(f.press(),"new independent prompt captures new opaque prefix after release");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"second enemy battle with new opaque prefix admitted");f.join();f.commit();f.outer_exit();
   check(f.owner.counters()[completed]==2,"two separate opaque enemy identities complete");
  }else if(fault==5){
   const auto before=f.owner.counters()[source_reject];f.dispatch(0x800173b2,0x61,4);
   check(f.owner.counters()[source_reject]==before+1&&f.owner.input_status().locked,"after exit an invalid BOOT ancestor body returns to ordinary fail-closed classification");
  }
 }
 // A source fact split is mandatory; an aggregate external bool alone cannot
 // imply that only unexecuted ancestors were external.
 {Fixture f(false);f.proof.live=LiveScript::external;f.prompt();check(!f.owner.input_status().armed,"legacy aggregate external is not relabelled pinned");}
}
void post_commit_tests(){
 for(bool player:{true,false})for(unsigned fault=0;fault<6;++fault){
  Fixture f(player);if(!player){f.opaque=true;f.put(0x80150d14,0x801c03c0);}
  f.release();check(f.press(),"postcommit setup");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"postcommit selected");f.join();f.commit();
  check(f.owner.counters()[commit_complete]==1&&f.owner.counters()[completed]==0&&f.owner.input_status().locked,"commit ends action but retains exit lock");
  f.dispatch(0x80010b7a,4,0x86);f.put(0x8013bf78,0x801c0000);f.proof.live=LiveScript::external;f.proof.failure=Failure::source_dynamic_script;f.ret(0xf000);
  if(fault==1)f.put(0x80150d08,f.read(0x80150d08)+1);
  if(fault==2)f.proof.native=false;
  if(fault==3)++f.epoch;
  f.dispatch(0x801c0001,0x61,4);f.ret(0x6002);
  if(fault>=1&&fault<=3){check(f.owner.counters()[completed]==0&&f.owner.counters()[calculation]==1,"postcommit lost context does not certify exit or recalculate");continue;}
  // This is an ordinary original postlude call, not another skip request.
  f.dispatch(0x801c0011,0x51,2);check(!f.allow(),"postcommit confirmation hook cannot consume held input");f.ret(0x5001);
  f.dispatch(0x801c0021,5,0);f.put(0x80150d08+4*(f.base+1),0x801c0023);f.put(0x8013bf98,f.base+2);f.put(0x8013bf78,0x801c0100);f.ret(0xf000);
  f.dispatch(0x801c0101,8,0);f.put(0x8013bf98,f.base+1);f.put(0x8013bf78,0x801c0023);f.ret(0xf000);
  check(f.owner.counters()[confirmed]==1&&f.owner.counters()[calculation]==1&&f.owner.counters()[branch_accept]==1&&f.owner.counters()[commit_complete]==1&&f.owner.token_failure()==Failure::none,"postlude never reimports committed token");
  if(fault==4){
   f.dispatch(0x801c0031,8,0);f.put(0x8013bf98,f.base-1);f.put(0x8013bf78,f.read(0x80150d08+4*(f.base-1)));f.proof.live=LiveScript::pinned;f.proof.failure=Failure::none;f.ret(0xf000);
   check(f.owner.token_failure()==Failure::exit_watch_context&&f.owner.counters()[completed]==0,"nonterminal below-base pop cannot unlock");continue;
  }
  f.proof.live=LiveScript::pinned;f.proof.failure=Failure::none;
  if(fault==5){
   f.dispatch(0x80011f51,8,0);f.put(0x8013bf98,f.base);f.put(0x8013bf78,0x80011e8a);f.ret(0xf000);
   f.put(0x80011e92,0x11,1);f.put(0x80011e93,1,1);f.put(0x8013c0fd,0,1);f.dispatch(0x80011e95,8,0);
   check(f.owner.token_failure()==Failure::exit_watch_context&&f.owner.counters()[completed]==0,"invalid fixed terminal flag cannot unlock");continue;
  }
  f.outer_exit();check(f.owner.counters()[completed]==1&&f.owner.input_status().locked,"postlude ends only at actual original outer exit");
  f.put(0x8013bf98,f.base);check(!f.press(),"next battle cannot inherit held Square");f.ret(player?0x5007:0);if(player){f.dispatch(0x80011dc8,0xa,1);f.ret(0xd002);}
  f.release();check(f.press(),"fresh independent prompt after postlude can arm");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"next battle has its own branch decision");f.join();f.commit();f.outer_exit();
  check(f.owner.counters()[completed]==2&&f.owner.counters()[calculation]==2,"postlude and next battle ownership remain separate");
 }
}
void post_terminal_negative_tests(){
 for(unsigned fault=0;fault<3;++fault){
  Fixture f(true);f.release();check(f.press(),"terminal negative setup");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"terminal negative selected");f.join();f.commit();
  f.dispatch(0x80011f51,8,0);f.put(0x8013bf98,f.base);f.put(0x8013bf78,0x80011e8a);f.ret(0xf000);
  f.put(0x80011e92,0x11,1);f.put(0x80011e93,1,1);f.put(0x8013c0fd,1,1);
  if(fault==0){
   f.proof.live=LiveScript::external;f.proof.failure=Failure::source_dynamic_script;
   f.dispatch(0x80011e95,8,0);
   check(f.owner.token_failure()==Failure::exit_watch_context&&f.owner.counters()[completed]==0&&f.owner.input_status().locked,"terminal cannot use still-external active provenance");continue;
  }
  f.dispatch(0x80011e95,8,0);f.put(0x8013bf98,0);f.put(0x8013bf78,fault==1?0x80011376:0x80011375);f.ret(0xf000);
  if(fault==1){check(f.owner.token_failure()==Failure::exit_watch_context&&f.owner.counters()[completed]==0&&f.owner.input_status().locked,"malformed terminal return cannot emit exit receipt");continue;}
  check(f.owner.counters()[completed]==1,"valid terminal before duplicate");const auto rejects=f.owner.counters()[sequence_reject];f.ret(0xf000);
  check(f.owner.counters()[completed]==1&&f.owner.counters()[sequence_reject]==rejects+1&&f.owner.input_status().locked,"duplicate terminal return cannot complete twice or release lock");
 }
}
void source_tests(const char* boot){
 check(hash_equal(nullptr,0,"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),"SHA256 empty");
 const auto* abc=reinterpret_cast<const unsigned char*>("abc");check(hash_equal(abc,3,"ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),"SHA256 abc");
 std::vector<unsigned char> million(1000000,'a');check(hash_equal(million.data(),million.size(),"cdc76e5c9914fb9281a1c7e284d73e67f1809a48a497200e046d39ccc7112cd0"),"SHA256 multiblock");
 Sources bad;check(!bad.check({runtime_ram.data(),runtime_ram.size()},1,0,false).native,"unproven synthetic code refuses source");
 if(!boot)return;
 std::ifstream in(boot,std::ios::binary);std::vector<unsigned char> bytes((std::istreambuf_iterator<char>(in)),{});
 check(bytes.size()==0x12d000,"private source BOOT length");std::copy(bytes.begin()+0x800,bytes.end(),runtime_ram.begin()+0x10000);
 auto put_runtime=[](unsigned a,unsigned v){for(unsigned i=0;i<4;++i)runtime_ram[a-0x80000000+i]=static_cast<unsigned char>(v>>(8*i));};
 put_runtime(0x8013bf78,0x80011dcb);put_runtime(0x8013bf7c,0x52);put_runtime(0x8013bf98,1);put_runtime(0x80150d08,0x80011375);
 check(bad.check({runtime_ram.data(),runtime_ram.size()},1,0x80069aec,true).native,"unproven boot notifications do not poison later authentic prompt");
 put_runtime(0x8013bf78,0x80192844);
 const auto external=bad.check({runtime_ram.data(),runtime_ram.size()},1,0x80069af4,false);
 check(external.native&&external.fixed_scripts&&external.fixed_tables&&external.live==LiveScript::external,"fixed anchor identity remains separate from unknown live provenance");
 check(bad.check({runtime_ram.data(),runtime_ram.size()},1,0x80069af4,false).failure==Failure::source_dynamic_script,"original dynamic E8 target has explicitly unproven external provenance");
 check(external.components&&external.current==LiveScript::external&&external.returns[0]==LiveScript::pinned,"source keeps current and return-body facts separate");
 put_runtime(0x8013bf78,0x80011d56);put_runtime(0x8013bf7c,0x51);put_runtime(0x8013bf98,6);
 for(unsigned i=0;i<6;++i)put_runtime(0x80150d08+4*i,i==5?0x800173b1:i==3?0x801c03c0:0x80011100+4*i);
 auto opaque_source=bad.check({runtime_ram.data(),runtime_ram.size()},1,0x80069aec,false);
 check(opaque_source.live==LiveScript::external&&opaque_source.current==LiveScript::pinned&&opaque_source.returns[3]==LiveScript::external&&opaque_source.returns[5]==LiveScript::pinned,"raw external ancestor provenance is never upgraded to pinned");
 put_runtime(0x8013bf78,0x801c03c0);opaque_source=bad.check({runtime_ram.data(),runtime_ram.size()},1,0x80069af4,false);
 check(opaque_source.current==LiveScript::external,"ancestor used as current receives normal external current proof");
 put_runtime(0x8013bf78,0x80192844);put_runtime(0x8013bf7c,0x52);put_runtime(0x8013bf98,1);put_runtime(0x80150d08,0x80011375);
 runtime_ram[0x122770]^=1;
 auto mismatch=bad.check({runtime_ram.data(),runtime_ram.size()},1,0x80069af4,false);
 check(!mismatch.fixed_tables&&mismatch.failure==Failure::source_small_table,"external live provenance does not hide a fixed table failure");runtime_ram[0x122770]^=1;
 put_runtime(0x8013bf78,0x80011dcb);
 Sources s;auto p=s.check({runtime_ram.data(),runtime_ram.size()},1,0x80069aec,true);check(p.native&&p.fixed_scripts&&p.fixed_tables&&p.live==LiveScript::pinned,"static pinned BOOT passes source without execution");
 runtime_ram[0x122770]^=1;p=s.check({runtime_ram.data(),runtime_ram.size()},1,0,false);check(!p.fixed_tables,"mutated result subtable rejects");runtime_ram[0x122770]^=1;
 runtime_ram[0x122ca8]^=1;p=s.check({runtime_ram.data(),runtime_ram.size()},1,0,false);check(!p.fixed_tables,"mutated E7 subhandler identity rejects");runtime_ram[0x122ca8]^=1;
 runtime_ram[0x122c20]^=1;p=s.check({runtime_ram.data(),runtime_ram.size()},1,0,false);check(!p.fixed_tables,"mutated EE17/18 identity rejects");runtime_ram[0x122c20]^=1;
 runtime_ram[0x11e50]^=1;p=s.check({runtime_ram.data(),runtime_ram.size()},1,0,false);check(!p.fixed_scripts,"mutated route rejects");runtime_ram[0x11e50]^=1;
 runtime_ram[0x9426c]^=1;p=s.check({runtime_ram.data(),runtime_ram.size()},1,0,true);check(!p.native,"fixed action-boundary hash rejects even if mutable-reference native stub says yes");runtime_ram[0x9426c]^=1;
 check(!s.check({runtime_ram.data(),runtime_ram.size()},1,0,true).native,"source failure sticky in epoch");check(s.check({runtime_ram.data(),runtime_ram.size()},2,0x80069aec,true).native,"new epoch reauthenticates source");
 const auto original=runtime_ram;
 const unsigned patch_addresses[]={0x8010a61c,0x8010be28,0x8010bea0};
 const unsigned patch_branches[]={0x10000009,0x1000000b,0x10000007};
 for(unsigned combination=0;combination<8;++combination){
  runtime_ram=original;
  for(unsigned i=0;i<3;++i)if(combination&(1u<<i)){put_runtime(patch_addresses[i],0);put_runtime(patch_addresses[i]+4,0);put_runtime(patch_addresses[i]+8,patch_branches[i]);put_runtime(patch_addresses[i]+12,0);}
  Sources variant;check(variant.check({runtime_ram.data(),runtime_ram.size()},1,0x80069aec,true).native,"only source-derived original/OpenBIOS variant combinations allowed");
  runtime_ram[patch_addresses[0]-0x80000000]^=1;
  check(!variant.check({runtime_ram.data(),runtime_ram.size()},1,0,false).native,"unknown patch-window mismatch rejects without a broad exclusion");
 }
 runtime_ram=original;
 native_ok=false;check(!s.check({runtime_ram.data(),runtime_ram.size()},2,0,false).native,"native capability failure rejects");native_ok=true;
}
}
extern "C" {
 void gr_vram_transfer_out(int,int,int,int,std::uint16_t*){}
 int g_psx_precise_slice=0;
 unsigned char* memory_get_ram_ptr(){return runtime_ram.data();}
 unsigned memory_get_ram_bytes(){return static_cast<unsigned>(runtime_ram.size());}
 int dirty_ram_text_image_registered(){return registered;}
 int dirty_ram_text_native_ok_ranges(const unsigned*,unsigned){return native_ok;}
 void dirty_ram_span_get(unsigned* lo,unsigned* hi){*lo=dirty_lo;*hi=dirty_hi;}
 std::uint64_t srw_visual_skip_host_timeline_serial(){return runtime_epoch;}
}
void presentation_boundary_test(){
 Fixture f(false);f.release();check(f.press(),"presentation input");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"presentation branch");f.join();
 f.dispatch(0x80011e88,5,0);f.put(0x80150d08+f.base*4,0x80011e8a);f.put(0x8013bf98,f.base+1);f.put(0x8013bf78,0x80011eee);f.ret(0xf000);
 f.put(0x80011eee,0x89,1);f.put(0x80011eef,5,1);f.put(0x8013bf78,0x80011eef);f.put(0x8013bf7c,0x89);f.g[2]=0x800934f4;f.g[31]=0x80069af4;f.g[29]=f.sp;
 check(f.owner.presentation_ready(f.f()),"presentation exact +1 nested boundary");
 f.put(0x8013bf98,f.base);check(!f.owner.presentation_ready(f.f()),"presentation rejects base depth");f.put(0x8013bf98,f.base+1);
 f.put(0x80150d08+f.base*4,0x80011e8b);check(!f.owner.presentation_ready(f.f()),"presentation rejects other continuation");
}

void b9_tests(const char* path,unsigned site_index){
 check(path,"B9 private RAM fixture supplied");std::ifstream in(path,std::ios::binary);std::vector<unsigned char> src((std::istreambuf_iterator<char>(in)),{});check(src.size()==0x200000,"B9 fixture size");
 constexpr unsigned ranges[][2]={{0x80192a1d,10},{0x801929e1,10},{0x80192a35,8},{0x80122e38,4},{0x800cacdc,0x44},{0x800cad98,0x278},{0x800b2130,0x68},{0x800697bc,0x1c},{0x800162cc,4},{0x80016358,4},{0x8001637c,3},{0x800162e0,4},{0x800163b3,0x23},{0x80192a3d,2},{0x80016503,0x28},{0x8011dd50,4},{0x8011e054,4},{0x8006b608,0x1d0}};
 constexpr unsigned sites[]={0x80192a36,0x801929e2,0x80192a1e};
 check(site_index<3,"exact site index");
 const unsigned site=sites[site_index],aret=site-1,bret=site+7,join=site+8,param=site+3,badnext=site+1,badjoin=site+10,afterjoin=site+11;
 for(auto& p:ranges){
  Fixture f(false);for(auto& q:ranges)std::memcpy(f.ram.data()+q[0]-0x80000000,src.data()+q[0]-0x80000000,q[1]);
  check(b9_callback_sources({f.ram.data(),f.ram.size()}),"all B9 pins match");f.ram[p[0]-0x80000000]^=1;
  check(!b9_callback_sources({f.ram.data(),f.ram.size()}),"each B9 source pin rejects mutation");
 }



 for(unsigned stage=0;stage<3;++stage){
  Fixture f(false);for(auto& q:ranges)std::memcpy(f.ram.data()+q[0]-0x80000000,src.data()+q[0]-0x80000000,q[1]);f.table(0xb9,0x800cacdc);
  f.release();check(f.press(),"negative dialogue stage input");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"negative dialogue stage branch");f.join(false);f.shared_open();f.shared_push();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"no completed proof before callbacks");
  if(stage!=2){f.dispatch(site,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,aret);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);}
  if(stage==1){f.dispatch(0x8001637f,8,0);f.put(0x8013bf98,8);f.put(0x8013bf78,aret);f.ret(0xf000);}
  f.put(0x8013bf98,10);f.put(0x80150d08+32,stage==0?aret:bret);f.put(0x80150d08+36,0x800163c5);f.dispatch(0x80016519,0x52,0);
  check(f.owner.token_failure()!=Failure::none&&f.owner.counters()[commit_complete]==0,"exact dialogue site cannot escape A-active/replay/no-lease states");
 }
 for(unsigned fault=0;fault<20;++fault){
  Fixture f(false);for(auto& q:ranges)std::memcpy(f.ram.data()+q[0]-0x80000000,src.data()+q[0]-0x80000000,q[1]);f.table(0xb9,0x800cacdc);
  f.release();check(f.press(),"dialogue input");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"dialogue branch");f.join(false);f.shared_open();f.shared_push();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"no completed proof before callbacks");
  f.dispatch(site,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,aret);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  f.dispatch(0x8001637f,8,0);f.put(0x8013bf98,8);f.put(0x8013bf78,aret);f.ret(0xf000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  f.dispatch(site,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,bret);f.put(0x8013bf78,0x800163b3);f.ret(0x6000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  f.dispatch(0x800163c3,5,0x40);f.put(0x8013bf98,10);f.put(0x80150d08+36,0x800163c5);f.put(0x8013bf78,0x80016503);f.ret(0xf000);
  if(fault==1)f.put(0x80150d08+36,0x800163c6);
  if(fault==2)f.put(0x8001651b,0x17,1);
  if(fault==3)f.put(0x8013bf98,9);
  if(fault==4)f.put(0x8011e054,0);
  if(fault==5)f.put(0x8001651e,0,2);
  f.dispatch(fault==6?0x8001650f:0x80016519,0x52,fault==7?1:0);
  if(fault>=1&&fault<=7){check(f.owner.token_failure()!=Failure::none,"scoped dialogue bad dispatch rejected");continue;}
  const auto before=f.owner.counters();const auto token=f.owner.input_status().token.serial;
  if(!fault){
   f.packet(0x80,0x80);f.g[29]=f.sp-24;f.g[31]=0x8006b63c;f.g[4]=f.read(0x801557f2,2);f.g[5]=1;
   check(!f.immutable([&]{return f.owner.confirm(f.f(),0,true);}),"dialogue cannot reinterpret Square as battle confirmation");
   check(f.owner.input_status().locked&&f.owner.input_status().token.serial==token&&f.owner.counters()[input_accept]==before[input_accept]&&f.owner.counters()[confirmed]==before[confirmed],"dialogue packet preserves one-shot receipt");
  }
  if(fault==8)f.put(0x8013bf78,0x8001651a);
  if(fault==9)f.put(0x8013bf98,9);
  if(fault==10)f.put(0x80150d08+36,0);
  if(fault==11)++f.epoch;
  if(fault==12)f.put(0x8006b7cc,0);
  const unsigned invalid[]={0x5001,0x5011,0x5002,0x5004,0x15003,0xf000,0};
  f.ret(fault>=13?invalid[fault-13]:0x500f);
  if(fault){check(f.owner.token_failure()!=Failure::none||f.owner.counters()[cancelled]>before[cancelled],"scoped dialogue bad return rejected");check(f.owner.counters()[commit_complete]==0,"dialogue fault cannot commit");continue;}
  check(f.owner.token_failure()==Failure::none,"original no-input dialogue return");
  for(unsigned v=0x5003;v<=0x500f;v+=2){f.dispatch(0x80016519,0x52,0);f.ret(v);check(f.owner.token_failure()==Failure::none,"all source-derived dialogue returns accepted");}
  f.dispatch(0x8001652b,8,0x11);f.put(0x8013bf98,9);f.put(0x8013bf78,0x800163c5);f.ret(0xf000);
  f.dispatch(0x800163d5,8,0x7a);f.put(0x8013bf98,8);f.put(0x8013bf78,bret);f.ret(0xf000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  f.dispatch(join,0xf0,0);f.put(0x8013bf78,afterjoin);f.ret(0xf000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  f.shared_close();{const auto proof=f.owner.completed_withdrawal({f.ram.data(),f.ram.size()});check(proof.valid&&proof.site_operand==site&&proof.timeline_epoch==f.epoch&&proof.token_serial==f.owner.input_status().token.serial&&proof.confirmed_count==f.owner.counters()[confirmed]&&proof.calculation_count==f.owner.counters()[calculation],"completed B chain proof exact receipt");check(!f.owner.completed_withdrawal({}).valid,"proof source required");const auto byte=f.ram[site-1-0x80000000];f.ram[site-1-0x80000000]^=1;check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"proof pin mutation rejects");f.ram[site-1-0x80000000]=byte;}f.commit();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"commit clears proof");f.outer_exit();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"outer exit clears proof");check(f.owner.counters()[commit_complete]==1&&f.owner.counters()[completed]==1,"dialogue returns to original commit/exit");
 }
 for(unsigned fault=0;fault<14;++fault){
  Fixture f(false);for(auto& q:ranges)std::memcpy(f.ram.data()+q[0]-0x80000000,src.data()+q[0]-0x80000000,q[1]);f.table(0xb9,0x800cacdc);
  f.release();check(f.press(),"B-stage input");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"B-stage branch");f.join(false);f.shared_open();f.shared_push();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"no completed proof before callbacks");
  f.dispatch(site,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,aret);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  f.dispatch(0x8001637f,8,0);f.put(0x8013bf98,8);f.put(0x8013bf78,aret);f.ret(0xf000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  f.dispatch(site,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,fault==1?aret:bret);f.put(0x8013bf78,fault==2?0x8001637c:0x800163b3);f.ret(fault==3?0x6007:0x6000);
  if(fault>=1&&fault<=3){check(f.owner.token_failure()!=Failure::none,"B-stage wrong push rejected");continue;}
  check(f.owner.token_failure()==Failure::none,"B-stage push accepted");
  if(!fault){
   f.dispatch(0x800163b4,5,0x2a);f.put(0x8013bf98,10);f.put(0x80150d08+36,0x800163b6);f.put(0x8013bf78,0x80017acf);f.ret(0xf000);
   check(f.owner.token_failure()==Failure::none,"B-stage permits authenticated ordinary nested05");
   f.dispatch(0x80017b01,8,0);f.put(0x8013bf98,9);f.put(0x8013bf78,0x800163b6);f.ret(0xf000);
   check(f.owner.token_failure()==Failure::none&&f.read(0x80150d08+32)==bret,"B-stage nested08 retains owned bottom slot");
  }
  if(fault==4){f.shared_close();}
  else {
   f.dispatch(fault==5?0x8001637f:0x800163d5,8,fault==5?0:0x7a);f.put(0x8013bf98,8);f.put(0x8013bf78,fault==6?aret:bret);f.ret(fault==7?0:0xf000);
   if(fault>=5&&fault<=7){check(f.owner.token_failure()!=Failure::none,"B-stage wrong pop rejected");continue;}
   check(f.owner.token_failure()==Failure::none,"B-stage terminal pop accepted");
   if(fault==8)f.shared_close();
   else {
    f.dispatch(fault==9?badjoin:join,fault==10?0x61:0xf0,0);f.put(0x8013bf78,afterjoin);f.ret(0xf000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
    if(fault==9||fault==10){check(f.owner.token_failure()!=Failure::none,"B-stage wrong join rejected");continue;}
    if(fault==11){f.dispatch(site,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,bret);f.put(0x8013bf78,0x800163b3);f.ret(0x6000);}
    else if(fault==12){f.put(0x800162e0,0);f.note(SRW_VISUAL_INPUT_BEGIN);}
    else if(fault==13){f.shared_close();check(f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"proof before cancel");f.owner.cancel();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"cancel invalidates completed proof");continue;}
    else{f.shared_close();{const auto proof=f.owner.completed_withdrawal({f.ram.data(),f.ram.size()});check(proof.valid&&proof.site_operand==site&&proof.timeline_epoch==f.epoch&&proof.token_serial==f.owner.input_status().token.serial&&proof.confirmed_count==f.owner.counters()[confirmed]&&proof.calculation_count==f.owner.counters()[calculation],"completed B chain proof exact receipt");check(!f.owner.completed_withdrawal({}).valid,"proof source required");const auto byte=f.ram[site-1-0x80000000];f.ram[site-1-0x80000000]^=1;check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"proof pin mutation rejects");f.ram[site-1-0x80000000]=byte;}f.commit();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"commit clears proof");f.outer_exit();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"outer exit clears proof");check(f.owner.counters()[commit_complete]==1&&f.owner.counters()[completed]==1&&f.owner.token_failure()==Failure::none,"two callbacks join and commit");continue;}
   }
  }
  check(f.owner.token_failure()!=Failure::none&&f.owner.counters()[commit_complete]==0,"B-stage lifecycle fails closed");
 }
 for(unsigned fault=0;fault<25;++fault){
  Fixture f(false);for(auto& p:ranges)std::memcpy(f.ram.data()+p[0]-0x80000000,src.data()+p[0]-0x80000000,p[1]);f.table(0xb9,0x800cacdc);
  f.release();check(f.press(),"B9 input");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"B9 branch");f.join(false);f.shared_open();f.shared_push();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"no completed proof before callbacks");
  if(fault==1)f.put(param,f.read(param,1)^1,1);
  if(fault==2)f.put(0x80122e38,0);
  if(fault==3)f.put(0x80150d08+28,0);
  f.dispatch(site,0xb9,2);
  f.put(0x8013bf98,fault==4?10:9);f.put(0x80150d08+32,fault==5?0:aret);f.put(0x8013bf78,fault==6?0x8001637d:0x8001637c);
  if(fault==7)f.put(0x80150d08+24,0);
  f.ret(fault==8?0x6007:0x6000);
  if(fault>=1&&fault<=8){check(f.owner.token_failure()!=Failure::none,"bad B9 push rejected");continue;}
  check(f.owner.token_failure()==Failure::none,"B9 push accepted");
  if(fault==9){f.shared_close();}
  else if(fault==10){f.put(0x800b2130,0);f.note(SRW_VISUAL_INPUT_BEGIN);}
  else {
   f.dispatch(fault==11?0x80016380:0x8001637f,8,0);
   f.put(0x8013bf98,fault==12?7:8);f.put(0x8013bf78,fault==13?site:aret);
   f.ret(fault==14?0:0xf000);
   if(fault>=11&&fault<=14){check(f.owner.token_failure()!=Failure::none,"bad callback pop rejected");continue;}
   check(f.owner.token_failure()==Failure::none,"B9 callback pop accepted");
   if(fault==15)f.shared_close();
   else {
    f.dispatch(fault==16?badjoin:site,fault==17?0x61:0xb9,fault==18?3:2);
    if(fault==19)f.put(0x8013bf98,9);
    if(fault==20)f.put(0x8013bf78,badnext);
    if(fault==21)f.put(0x80150d08+28,0);
    f.ret(fault==22?0x6000:0x6007);
    if(fault>=16&&fault<=22){check(f.owner.token_failure()!=Failure::none,"bad replay rejected");continue;}
    check(f.owner.token_failure()==Failure::none,"B9 replay accepted");
    if(fault==23){f.dispatch(site,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,aret);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);}
    else if(fault==24){f.put(0x80016358,0);f.note(SRW_VISUAL_INPUT_BEGIN);}
    else {f.shared_close();f.commit();f.outer_exit();check(f.owner.counters()[commit_complete]==1&&f.owner.counters()[completed]==1&&f.owner.token_failure()==Failure::none,"B9 full callback/replay/commit completes");continue;}
   }
  }
  check(f.owner.token_failure()!=Failure::none&&f.owner.counters()[commit_complete]==0,"B9 lifecycle fault fails closed");
 }
 // All ordered pairs of the three fixed sites must remain non-substitutable.
 for(unsigned other_index=0;other_index<3;++other_index){
 if(other_index==site_index)continue;
 const unsigned other=sites[other_index],oa=other-1,ob=other+7,oj=other+8;
 for(unsigned fault=0;fault<9;++fault){
  Fixture f(false);for(auto& q:ranges)std::memcpy(f.ram.data()+q[0]-0x80000000,src.data()+q[0]-0x80000000,q[1]);f.table(0xb9,0x800cacdc);
  f.release();check(f.press(),"cross-site input");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"cross-site branch");f.join(false);f.shared_open();f.shared_push();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"no completed proof before callbacks");
  f.dispatch(fault==8?0x80192a80:site,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,fault==0?oa:aret);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  if(fault==0||fault==8){check(f.owner.token_failure()!=Failure::none,"foreign first A slot or no-site rejected");continue;}
  f.dispatch(0x8001637f,8,0);f.put(0x8013bf98,8);f.put(0x8013bf78,fault==3?oa:aret);f.ret(0xf000);
  if(fault==3){check(f.owner.token_failure()!=Failure::none,"foreign A pop rejected");continue;}
  f.dispatch(fault==1?other:site,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,fault==2?ob:bret);f.put(0x8013bf78,0x800163b3);f.ret(0x6000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  if(fault==1||fault==2){check(f.owner.token_failure()!=Failure::none,"foreign replay or B slot rejected");continue;}
  if(fault==6){f.put(0x8013bf98,10);f.put(0x80150d08+32,ob);f.put(0x80150d08+36,0x800163c5);f.dispatch(0x80016519,0x52,0);check(f.owner.token_failure()!=Failure::none,"foreign dialogue lease rejected");continue;}
  f.dispatch(0x800163d5,8,0x7a);f.put(0x8013bf98,8);f.put(0x8013bf78,fault==4?ob:bret);f.ret(0xf000);
  if(fault==4){check(f.owner.token_failure()!=Failure::none,"foreign B pop rejected");continue;}
  f.dispatch(fault==5?oj:join,0xf0,0);f.ret(0xf000);
  if(fault==5){check(f.owner.token_failure()!=Failure::none,"foreign F0 rejected");continue;}
  f.dispatch(other,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,oa);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
  check(f.owner.token_failure()!=Failure::none&&f.owner.counters()[commit_complete]==0,"third push cannot change source identity");
 }
 // Completed token may select the other exact site, without retaining its lease.
 {
  Fixture f(false);for(auto& q:ranges)std::memcpy(f.ram.data()+q[0]-0x80000000,src.data()+q[0]-0x80000000,q[1]);f.table(0xb9,0x800cacdc);
  for(unsigned cycle=0;cycle<2;++cycle){
   const auto cs=cycle?other:site,ca=cycle?oa:aret;
   f.put(0x8013bf98,f.base); // original next enemy prompt restores its authenticated base depth
   f.release();check(f.press(),"next-token site input");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"next-token site branch");f.join(false);f.shared_open();f.shared_push();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"no completed proof before callbacks");
   f.dispatch(cs,0xb9,2);f.put(0x8013bf98,9);f.put(0x80150d08+32,ca);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);
  check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"partial callback/join is not completed shared proof");
   f.dispatch(0x8001637f,8,0);f.put(0x8013bf98,8);f.put(0x8013bf78,ca);f.ret(0xf000);
   f.dispatch(cs,0xb9,2);f.ret(0x6007);f.shared_close();f.commit();f.outer_exit();
   check(f.owner.token_failure()==Failure::none&&f.owner.counters()[completed]==cycle+1,"completed lease resets for next token site");
  }
 }
 } // other site
}

int main(int argc,char** argv){
 for(unsigned site=0;site<3;++site)b9_tests(argc>2?argv[2]:nullptr,site);
 fallback_binding_tests();
 presentation_boundary_test();
 positive(true);positive(false);finite_e8_tests();finite_e7_tests();prelude_boundary_tests();rearm_tests();shared_scope_tests();hook_routing_tests();opaque_prefix_tests();post_commit_tests();post_terminal_negative_tests();
 {Fixture f(true);f.proof={};f.note(SRW_VISUAL_INPUT_BEGIN);f.proof={true,true,true,true,Failure::none,LiveScript::pinned};f.release();check(f.press(),"binding recovers from unproven cold-boot notification at a later authentic prompt");}
 for(bool player:{false,true}){
  {Fixture f(player);check(!f.press(),"held Square cannot arm binding");}
  {Fixture f(player);f.release();f.packet(0,0,false);check(!f.press(),"invalid completed packet disarms binding");}
  {Fixture f(player);f.release();check(f.press(),"setup confirmed cancel");++f.epoch;f.ret(player?0x5003:0x5002);check(f.owner.counters()[calculation]==0,"restore cannot carry old receipt");}
  for(unsigned mode=0;mode<10;++mode){Fixture f(player);f.release();check(f.press(),"fault setup fresh press");f.confirm_input();f.calculate();f.predicate();
   switch(mode){case 0:f.proof.native=false;break;case 1:f.proof.fixed_scripts=false;break;case 2:f.proof.fixed_tables=false;break;case 3:f.proof.serialized=false;break;case 4:f.g[29]-=4;break;case 5:f.g[31]^=4;break;case 6:f.put(Fixture::sp-8,0);break;case 7:f.put(0x8013c108,0,1);break;case 8:f.put(0x80011e53,2,2);break;case 9:f.put(0x80150d08,0);break;}
   check(!f.choose(),"branch ownership fault rejects");check(f.owner.input_status().locked,"rejected branch cannot rearm consumed input");
  }
  {Fixture f(player);f.release();check(f.press(),"duplicate setup");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"first choice accepted");check(!f.choose(),"same call cannot choose twice");}
 }
 source_tests(argc>1?argv[1]:nullptr);
 CPUState cpu{};const auto before=runtime_ram;check(!srw_native_skip_confirm(&cpu,0)&&!srw_native_skip_player_confirm(&cpu)&&!srw_native_skip_branch(&cpu),"C ABI null-owner default reject");srw_native_skip_note(&cpu,99,0,0);check(before==runtime_ram,"C ABI never writes RAM");
 std::printf("PASS %u checks; synthetic host tests and static-source reads only\n",checks);
}

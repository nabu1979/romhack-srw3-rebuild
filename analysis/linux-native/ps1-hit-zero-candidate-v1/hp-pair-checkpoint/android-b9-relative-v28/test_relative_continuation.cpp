// Focused synthetic lifecycle test. Private input supplies only original code pins.
#include "native_binding.h"
#include "binding_fixture.h"
static void setup(Fixture& f,const std::vector<unsigned char>& src,unsigned site){
 constexpr unsigned ranges[][2]={{0x80122e38,4},{0x800cacdc,0x44},{0x800cad98,0x278},{0x800b2130,0x68},{0x800697bc,0x1c},{0x800162cc,4},{0x80016358,4},{0x8001637c,3},{0x800162e0,4},{0x800163b3,0x23},{0x80016503,0x28},{0x8011dd50,4},{0x8011e054,4},{0x8006b608,0x1d0}};
 for(auto& q:ranges)std::memcpy(f.ram.data()+q[0]-0x80000000,src.data()+q[0]-0x80000000,q[1]);
 // Authored synthetic B9 args; caller address is not a source-byte identity claim.
 for(unsigned i=0;i<8;++i)f.put(site-1+i,0,1);
 if(site==0x80192a36u||site==0x801929e2u||site==0x80192a1eu)
  std::memcpy(f.ram.data()+site-1-0x80000000u,src.data()+site-1-0x80000000u,8);
 f.put(site-1,0xb9,1);f.put(site,2,1);
 f.table(0xb9,0x800cacdc);f.release();check(f.press(),"input");f.confirm_input();f.calculate();f.predicate();check(f.choose(),"branch");f.join(false);f.shared_open();f.shared_push();
}
static void apush(Fixture& f,unsigned site){f.dispatch(site,0xb9,2);f.put(0x8013bf98,f.base+3);f.put(0x80150d08+4*(f.base+2),site-1);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);}
static void apop(Fixture& f,unsigned site){f.dispatch(0x8001637f,8,0);f.put(0x8013bf98,f.base+2);f.put(0x8013bf78,site-1);f.ret(0xf000);}
static void bpush(Fixture& f,unsigned site){f.dispatch(site,0xb9,2);f.put(0x8013bf98,f.base+3);f.put(0x80150d08+4*(f.base+2),site+7);f.put(0x8013bf78,0x800163b3);f.ret(0x6000);}
static void bpop(Fixture& f,unsigned site){f.dispatch(0x800163d5,8,0x7a);f.put(0x8013bf98,f.base+2);f.put(0x8013bf78,site+7);f.ret(0xf000);}
int main(int argc,char**argv){
 check(argc==2,"private pin input");std::ifstream in(argv[1],std::ios::binary);std::vector<unsigned char>src((std::istreambuf_iterator<char>(in)),{});check(src.size()==0x200000,"source length");
 for(bool player:{true,false}) {
 for(unsigned site:{0x8019298eu,0x80193010u}){
  Fixture f(player);setup(f,src,site);apush(f,site);check(f.owner.token_failure()==Failure::none,"A push");apop(f,site);bpush(f,site);
  // Existing nested call plus exact dialogue role remains constrained.
  f.dispatch(0x800163c3,5,0x40);f.put(0x8013bf98,f.base+4);f.put(0x80150d08+4*(f.base+3),0x800163c5);f.put(0x8013bf78,0x80016503);f.ret(0xf000);
  f.dispatch(0x80016519,0x52,0);f.ret(0x500f);check(f.owner.token_failure()==Failure::none,"exact dialogue");
  f.dispatch(0x8001652b,8,0x11);f.put(0x8013bf98,f.base+3);f.put(0x8013bf78,0x800163c5);f.ret(0xf000);bpop(f,site);
  // Non-F0 next opcode 0A proves join no longer depends on fixture F0.
  f.dispatch(site+8,0x0a,1);f.ret(0x6001);check(f.owner.token_failure()==Failure::none,"non-F0 next instruction");
  f.shared_close();auto p=f.owner.completed_withdrawal({f.ram.data(),f.ram.size()});check(p.valid&&p.site_operand==site,"dynamic receipt");f.commit();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"commit clears");f.outer_exit();check(f.owner.counters()[completed]==1,"normal complete");
 }
 const unsigned site=0x80193010u;
 for(unsigned fault=0;fault<12;++fault){Fixture f(player);setup(f,src,site);
  if(fault==0){f.dispatch(site,0xb9,2);f.put(site+3,1,1);f.put(0x8013bf98,f.base+3);f.put(0x80150d08+4*(f.base+2),site-1);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);}
  else if(fault==1){f.dispatch(site,0xb9,2);f.put(0x8013bf98,f.base+3);f.put(0x80150d08+4*(f.base+2),site);f.put(0x8013bf78,0x8001637c);f.ret(0x6000);}
  else if(fault==2){f.dispatch(site,0xb9,2);f.ret(0x6001);}
  else {apush(f,site);
   if(fault==3){f.put(site+4,1,1);apop(f,site);}
   else if(fault==4){++f.epoch;apop(f,site);}
   else {apop(f,site);
    if(fault==5){bpush(f,site+0x20);}
    else {bpush(f,site);
     if(fault==6){f.dispatch(0x800163d5,8,0x7a);f.put(0x8013bf98,f.base+2);f.put(0x8013bf78,site+8);f.ret(0xf000);}
     else {bpop(f,site);
      if(fault==7)f.dispatch(site+9,0x0a,1);
      if(fault==8)f.dispatch(site+8,0x52,0);
      if(fault==9)f.dispatch(site+8,0x89,4);
      if(fault==10)f.dispatch(site+8,0x89,5);
      if(fault==11){f.put(0x80150d08+4*(f.base+1),0x8001702f);f.dispatch(site+8,0x0a,1);}
     }
    }
   }
  }
  check(f.owner.token_failure()!=Failure::none,"lifecycle mutation rejected");check(f.owner.counters()[commit_complete]==0,"bad lease cannot commit");
 }
 for(unsigned fault=0;fault<3;++fault){Fixture f(player);setup(f,src,site);
  if(fault==0)f.put(0x8013bf98,f.base+3); // wrong initial depth
  if(fault==1)f.put(0x80150d08+4*f.base,0x80011e6f); // shared frame identity
  if(fault==2)f.put(0x80150d08,0x80011376); // original owner prefix
  f.dispatch(site,0xb9,2);check(f.owner.token_failure()!=Failure::none,"wrong depth/prefix rejected");
  check(f.owner.input_status().locked,"failure preserves issued lock");
 }
 // Valid no-callback leaves no stale tentative lease; later different caller works.
 {Fixture f(player);setup(f,src,site);f.dispatch(site,0xb9,2);f.ret(0x6007);check(f.owner.token_failure()==Failure::none,"no callback");apush(f,site+0x20);check(f.owner.token_failure()==Failure::none,"fresh caller after no callback");f.owner.cancel();check(!f.owner.completed_withdrawal({f.ram.data(),f.ram.size()}).valid,"cancel clears");}
 {Fixture f(player);setup(f,src,site);f.dispatch(site,0xb9,2);f.put(0x8013bf78,site+1);f.ret(0x6007);check(f.owner.token_failure()!=Failure::none,"no-push wrong operand rejected");check(f.owner.counters()[commit_complete]==0,"no-push cannot escape receipt");}
 {Fixture f(player);setup(f,src,site);f.put(site-1,0xb8,1);f.put(0x8013bf78,site);f.put(0x8013bf7c,0xb9);f.g[29]=f.sp;f.g[31]=0x80069af4;f.g[2]=0x800cacdc;f.note(SRW_VISUAL_VM_DISPATCH,f.g[2]);check(f.owner.token_failure()!=Failure::none,"initial span opcode mismatch rejects before lease");check(f.owner.counters()[commit_complete]==0,"invalid initial opcode cannot commit");}
 }
 std::printf("PASS %u focused base-relative continuation assertions; synthetic host only\n",checks);
}

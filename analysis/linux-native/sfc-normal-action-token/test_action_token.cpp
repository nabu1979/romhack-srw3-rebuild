// Private prototype additions; no new license grant.
#include "action_token.hpp"
#include "../sfc-profile-boot-posix/boot_runtime.hpp"
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <type_traits>
#include <fcntl.h>
#include <sys/stat.h>
#include <unistd.h>
namespace a=srw3::normal_action_token;namespace b=srw3::profile_boot_posix;
namespace l=srw3::profile_session_production;namespace c=srw3::card_rng;
unsigned checks=0;
#define CHECK(x) do{++checks;if(!(x))throw std::runtime_error(std::to_string(__LINE__)+": " #x);}while(0)
std::vector<std::uint8_t> readfile(const std::string& name){std::ifstream f(name,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
struct Temp {
 std::string path;int fd=-1;
 Temp(){char name[]=".build/token-XXXXXX";auto p=::mkdtemp(name);CHECK(p);path=p;fd=::open(path.c_str(),O_RDONLY|O_DIRECTORY);CHECK(fd>=0);}
 ~Temp(){if(fd>=0)::close(fd);std::filesystem::remove_all(path);}
};
bool entropy(void* p,std::uint16_t&word)noexcept{++*static_cast<unsigned*>(p);word=0x1234;return true;}
struct Fixture {
 std::vector<std::uint8_t> ram;std::array<std::uint32_t,32>g{};
 explicit Fixture(const std::vector<std::uint8_t>&boot):ram(0x200000){
  std::copy(boot.begin()+0x800,boot.end(),ram.begin()+0x10000);
  g[16]=0x80010490;g[17]=0x8011dc08;g[28]=0x8013bcf0;g[29]=0x801ff000;g[31]=a::after_pc;
  put(0x8013bd28,0x80180000,4);put(0x80152a38,0x80181000,4);
  put(0x801503ec,6);put(0x801503ed,7);put(0x801503de,0);put(0x801503df,0);
  put(0x80181000+7*64+6,10);put(0x80180000+10*16,6);put(0x80180000+10*16+1,7);put(0x80180000+10*16+2,9);
  put(0x8013c13c,255);put(0x8013bf98,0,4);put(0x8013c0fd,0);
  put(0x8015c648,0x800994d0,4);put(0x8013c12c,2);put(0x80156168+2,0);put(0x80152660,1);
 }
 void put(std::uint32_t p,std::uint32_t v,unsigned n=1){CHECK(p>=0x80000000&&p<=0x80200000-n);for(unsigned i=0;i<n;++i)ram[p-0x80000000+i]=std::uint8_t(v>>(8*i));}
 std::uint32_t get(std::uint32_t p,unsigned n=1)const{std::uint32_t v=0;for(unsigned i=0;i<n;++i)v|=std::uint32_t(ram.at(p-0x80000000+i))<<(8*i);return v;}
 a::Memory memory()const{return {ram.data(),ram.size()};}
 void before(std::uint32_t script){put(0x8013bf78,script+1,4);put(0x8013bf7c,get(script),4);}
 // Synthetic outcomes from separately verified handler contracts; no guest CPU.
 void outcome(std::uint32_t script,std::uint32_t raw){
  const auto op=get(script),operand=script+1;const auto depth=get(0x8013bf98,4);
  if(op==3||op==5||op==6){const unsigned w=op==6?4:2;auto d=get(operand,w);if(w==2&&d&0x8000)d|=0xffff0000u;
   if(op!=3){put(0x80150d08+depth*4,operand+w,4);put(0x8013bf98,depth+1,4);}put(0x8013bf78,operand+d,4);
  }else if(op==8){CHECK(depth);put(0x8013bf98,depth-1,4);put(0x8013bf78,get(0x80150d08+(depth-1)*4,4),4);}
  if(script==0x80010d9e)put(0x8013c13c,10);
  if(script==0x800117c9)put(0x8013bffc,10);
  if(script==0x800117d2)put(0x8013bf78,operand+2,4);
  if(script==0x800117ef)put(0x8013c0fd,2);
  if(script==0x80011370)put(0x8013c0fd,0);
  g[2]=raw;g[31]=a::after_pc;
 }
 a::Receipt step(a::Recognizer&token,std::uint32_t script,std::uint32_t raw){
  a::Receipt out;before(script);CHECK(token.before(memory(),g.data(),a::before_pc,out)==a::Error::none);
  outcome(script,raw);CHECK(token.after(memory(),g.data(),a::after_pc,out)==a::Error::none);return out;
 }
};
const std::pair<std::uint32_t,std::uint32_t> path[]={
 {0x80010d9e,0x6002},{0x80010da1,0x6001},{0x80010da3,0x5003},{0x80011155,0x6002},{0x80011158,0x6002},{0x8001115b,0x5001},
 {0x8001119c,0x6002},{0x8001119f,0x6002},{0x800111a2,0x6002},{0x800111a5,0x6002},{0x800111a8,0xf000},
 {0x80016f85,0x6002},{0x80016f88,0x600d},{0x80016f96,0x600d},{0x80016fa4,0x600d},{0x80016fb2,0x600d},{0x80016fc0,0xf000},
 {0x800111ad,0xf000},{0x800117c3,0x6002},{0x800117c6,0x6002},{0x800117c9,0x6002},{0x800117cc,0x6002},{0x800117cf,0x6002},
 {0x800117d2,0x6001},{0x800117d6,0x6003},{0x800117da,0xd002},{0x800117dd,0xd002},{0x800117e0,0x5002},
 {0x800117e9,0x6002},{0x800117ec,0x6002},{0x800117ef,0x6001},{0x800117f1,0xf000},{0x800111b0,0x5004},
 {0x8001136a,0xd002},{0x8001136d,0x6002},{0x80011370,0x6001},{0x80011372,0xf000}};
void prefix(Fixture&f,a::Recognizer&t,std::uint32_t stop){for(auto p:path){if(p.first==stop)return;f.step(t,p.first,p.second);}throw std::runtime_error("missing stop");}
void preserved(Fixture&f,a::Recognizer&t,bool after,a::Error error){
 const auto before=t.view();a::Receipt out{a::Event::created,a::Reason::movement,999},old=out;
 const auto e=after?t.after(f.memory(),f.g.data(),a::after_pc,out):t.before(f.memory(),f.g.data(),a::before_pc,out);
 CHECK(e==error);CHECK(a::equal(before,t.view()));CHECK(a::equal(old,out));
}
void run(l::Lifetime&life,const a::Source&source,const std::vector<std::uint8_t>&boot){
 const auto ring=life.rng();const auto initial=life.progress_generation();
 {a::Recognizer t(life,source);Fixture f(boot);for(auto p:path)f.step(t,p.first,p.second);
  CHECK(t.view().stage==a::Stage::attack_selection_pending);CHECK(t.view().next_script==0x80011ba5&&t.view().depth==1&&t.view().stack[0]==0x80011375);
  CHECK(t.view().actor==10&&t.view().x==6&&t.view().y==7&&t.view().primary_bound);
  a::Receipt out;f.before(0x80011ba5);CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);CHECK(out.event==a::Event::discarded&&t.view().stage==a::Stage::idle);
 }
 for(auto direction:{0x5003u,0x5005u,0x5007u,0x5009u,0x500bu}){
  a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x800117dd);
  f.step(t,0x800117dd,0);CHECK(t.view().next_script==0x800117dd);f.step(t,0x800117dd,0xd002);f.step(t,0x800117e0,0x5006);f.step(t,0x800117fe,direction);
  if(direction==0x5007||direction==0x5009){f.step(t,0x8001180c,0x6002);f.step(t,0x8001180f,0x6002);f.step(t,0x80011812,0xf000);}
  CHECK(t.view().next_script==0x800117dd);
  f.step(t,0x800117dd,0xd002);const auto out=f.step(t,0x800117e0,0x5004);CHECK(out.event==a::Event::discarded&&out.reason==a::Reason::cancelled);
 }
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x80016f88);auto out=f.step(t,0x80016f88,0x6003);CHECK(out.event==a::Event::discarded);}
 for(auto reason:{a::Reason::card_operation,a::Reason::progress_replaced,a::Reason::movement,a::Reason::reset_or_restore}){
  a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x80011155);a::Receipt out;t.invalidate(reason,out);CHECK(out.event==a::Event::discarded&&t.view().stage==a::Stage::idle);
 }
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x80011155);f.put(0x80180000+10*16,5);f.before(0x80011155);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);CHECK(out.reason==a::Reason::changed_actor);}
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x80011155);f.before(0x800900e0);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);CHECK(out.reason==a::Reason::unsupported_path);}
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x800117d2);f.before(0x800117d2);f.put(0x8015c648,0x80098f54,4);preserved(f,t,false,a::Error::source);}
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x800117ef);f.put(0x80152660,3);f.before(0x800117ef);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);CHECK(out.event==a::Event::discarded);}
 {a::Recognizer t(life,source);Fixture f(boot);f.before(0x80010d9e);f.put(0x80010d9f,9);preserved(f,t,false,a::Error::source);}
 {a::Recognizer t(life,source);Fixture f(boot);f.before(0x80010d9e);f.put(0x8013bd28,0x8015c000,4);preserved(f,t,false,a::Error::memory);}
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x800111a8);f.before(0x800111a8);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x800111a8,0xf000);f.put(0x80150d08,0x800111ae,4);preserved(f,t,true,a::Error::lineage);}
 {a::Recognizer t(life,source);Fixture f(boot);f.before(0x80010d9e);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);preserved(f,t,false,a::Error::sequence);f.outcome(0x80010d9e,0x6003);preserved(f,t,true,a::Error::result);f.g[31]=0;preserved(f,t,true,a::Error::frame);}
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x80011155);l::CardTicket ticket;CHECK(life.begin_card(c::CardOperation::load,ticket)==l::Error::none);f.before(0x80011155);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);CHECK(out.reason==a::Reason::changed_lifetime);CHECK(life.finish_card(ticket,true)==l::Error::none);CHECK(life.progress_generation()==initial+1);}

 for(auto op:{c::CardOperation::save,c::CardOperation::load})for(bool success:{false,true}){
  a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x80011155);l::CardTicket ticket;
  const auto before_generation=life.progress_generation();CHECK(life.begin_card(op,ticket)==l::Error::none);
  CHECK(life.finish_card(ticket,success)==l::Error::none);f.before(0x80011155);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);CHECK(out.reason==a::Reason::changed_lifetime);
  CHECK(life.progress_generation()==before_generation+(op==c::CardOperation::load&&success));CHECK(l::same_rng(ring,life.rng()));
 }
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x80011155);f.g[29]-=4;f.before(0x80011155);preserved(f,t,false,a::Error::lineage);}
 {a::Recognizer t(life,source);Fixture f(boot);f.before(0x80010d9e);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x80010d9e,0x6002);f.put(0x8013bf7c,0x85,4);preserved(f,t,true,a::Error::lineage);}
 {a::Recognizer t(life,source);Fixture f(boot);f.before(0x80010d9e);f.put(0x80181000+7*64+6,74);preserved(f,t,false,a::Error::memory);}
 {a::Recognizer t(life,source);Fixture f(boot);f.put(0x801503ec,7);f.put(0x801503de,255);auto out=f.step(t,0x80010d9e,0x6002);CHECK(out.event==a::Event::created&&t.view().x==6);}
 {a::Source missing;a::Recognizer t(life,missing);Fixture f(boot);f.before(0x80010d9e);preserved(f,t,false,a::Error::source);}
 CHECK(l::same_rng(ring,life.rng()));CHECK(life.publications()==0&&life.completed_battles()==0);
}
int main(int argc,char**argv){try{
 CHECK(argc==3);static_assert(!std::is_copy_constructible<a::Recognizer>::value);static_assert(!a::native_ready);
 const auto rom=readfile(argv[1]),boot=readfile(argv[2]);a::Source source;CHECK(a::authenticate(boot,source)==a::Error::none);auto corrupt=boot;corrupt[0]^=1;CHECK(a::authenticate(corrupt,source)==a::Error::source&&source.verified());
 c::Source rng_source;CHECK(c::authenticate_source(rom,rng_source)==c::Error::none);Temp temp;b::Runtime runtime;unsigned calls=0;
 CHECK(runtime.start_once(temp.fd,rng_source,c::Policy::reserve_warmup_plus_one_v1,{&calls,nullptr,entropy}));CHECK(calls==1);
 run(runtime.session(),source,boot);
 std::cout<<"PASS "<<checks<<" normal-action candidate checks; synthetic source-derived menu path; no battle capability; native_ready=false\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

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
namespace a=srw3::normal_attack_token_v7;namespace b=srw3::profile_boot_posix;
namespace l=srw3::profile_session_production;namespace c=srw3::card_rng;
unsigned checks=0;std::vector<std::uint8_t> asset;
struct SourceCase {std::uint32_t script,raw,delta;};std::vector<SourceCase> source_cases;
const SourceCase* source_case(std::uint32_t script,std::uint32_t raw){for(const auto&x:source_cases)if(x.script==script&&x.raw==raw)return &x;return nullptr;}
std::uint32_t input_u32(){std::uint32_t v=0;for(unsigned i=0;i<4;++i){const int ch=std::cin.get();if(ch<0)throw std::runtime_error("source case framing");v|=std::uint32_t(ch)<<(8*i);}return v;}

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
  std::copy_n(boot.begin()+0x12cbcc,244,ram.begin()+0x15dd00);
  CHECK(asset.size()==53889);std::copy(asset.begin(),asset.end(),ram.begin()+0x1c0000);
  g[16]=0x80010490;g[17]=0x8011dc08;g[28]=0x8013bcf0;g[29]=0x801ff000;g[31]=a::after_pc;
  put(0x8013bd28,0x80180000,4);put(0x80152a38,0x80181000,4);
  put(0x801503ec,6);put(0x801503ed,7);put(0x801503de,0);put(0x801503df,0);
  put(0x80181000+7*64+6,10);put(0x80180000+10*16,6);put(0x80180000+10*16+1,7);put(0x80180000+10*16+2,9);
  put(0x8013bd3c,0x80187000,4);put(0x801870a0,0);
  put(0x80152a3e,255);put(0x80152a3c,0,2);
  put(0x8013c13c,255);put(0x8013bf98,0,4);put(0x8013c0fd,0);
  put(0x8015c648,0x800994d0,4);put(0x8013c12c,2);put(0x80156168+2,0);put(0x80152660,1);
  put(0x8015c654,0x8009a518,4);put(0x8015c668,0x8009b248,4);
  put(0x8013c0e6,0,2);put(0x8013c0b8,0x80184000,4);put(0x80184004,1);put(0x80184005,8);
  put(0x8013bd74,0x80183000,4);put(0x80183100,8);put(0x80183004,4,2);
  put(0x801575a0,1);put(0x8013bd78,0x80190000,4);
  put(0x80180000+62*16,7);put(0x80180000+62*16+1,7);put(0x80181000+7*64+7,62);
 }
 void put(std::uint32_t p,std::uint32_t v,unsigned n=1){CHECK(p>=0x80000000&&p<=0x80200000-n);for(unsigned i=0;i<n;++i)ram[p-0x80000000+i]=std::uint8_t(v>>(8*i));}
 std::uint32_t get(std::uint32_t p,unsigned n=1)const{std::uint32_t v=0;for(unsigned i=0;i<n;++i)v|=std::uint32_t(ram.at(p-0x80000000+i))<<(8*i);return v;}
 a::Memory memory()const{return {ram.data(),ram.size()};}
 void before(std::uint32_t script){put(0x8013bf78,script+1,4);put(0x8013bf7c,get(script),4);}
 // Synthetic outcomes from separately verified handler contracts; no guest CPU.
 void outcome(std::uint32_t script,std::uint32_t raw){
  const auto op=get(script),operand=script+1;const auto depth=get(0x8013bf98,4);
  if(op==3||op==4||op==5||op==6){const unsigned w=(op==6||op==4)?4:2;auto d=get(operand,w);if(w==2&&d&0x8000)d|=0xffff0000u;
   if(op==5||op==6){put(0x80150d08+depth*4,operand+w,4);put(0x8013bf98,depth+1,4);}put(0x8013bf78,operand+d,4);
  }else if(op==8){CHECK(depth);put(0x8013bf98,depth-1,4);put(0x8013bf78,get(0x80150d08+(depth-1)*4,4),4);}
  if(script==0x80010d9e)put(0x8013c13c,10);
  if(script==0x800117c9||script==0x8001181b)put(0x8013bffc,10);
  if(op==0x82&&get(operand)==1)put(0x8013bf78,operand+1,4);
  if(script==0x800111a5){
   put(0x8013bf78,operand+1,4);put(0x80152a3c,get(0x80152a3c,4)&~2u,4);
   const auto hover=get(0x80152a3e);if(hover!=255)put(get(0x8013bd28,4)+hover*16+3,get(get(0x8013bd28,4)+hover*16+3)|2u);
  }
  if(script==0x800117d2)put(0x8013bf78,operand+2,4);
  if(script==0x800117ef||script==0x80011841)put(0x8013c0fd,get(0x80152660+get(0x80156168+get(0x8013c12c)))+1);
  if(script==0x80011370)put(0x8013c0fd,0);
  if(op==0x11)put(0x8013c0fd,get(operand));
  if(script==0x80011b35){put(0x8013bf78,operand+1,4);put(0x8013c12c,0);put(0x80156168,2);}
  if(script==0x80011d16||script==0x80013a1f||script==0x80011c2c)put(0x8013bf78,operand+1,4);
  if(script==0x80011b4b)put(0x8013c0ae,2);
  if(script==0x80011bcc)put(0x8013c0ac,2);
  if(script==0x80011a44)put(0x801503ec,7);
  if(script==0x80011cd0)put(0x8013bffd,62);
  if(script==0x80011ce9)put(0x8013c13c,62);
  if(script==0x80011cd3||script==0x80011d26)put(0x8013c13c,10);
  if(script==0x80011cd8){put(0x8013c0e6,1,2);put(0x80156a70,0,4);put(0x80156a74,10,2);put(0x80156a76,3,2);}
  if(script==0x801c002b){put(0x80156a68,0,4);put(0x80156a6c,10,2);put(0x80156a6e,3,2);}
  if(script==0x801c0030){put(0x8013c0e6,0,2);put(0x80150d08+depth*4,0x801c02ce,4);put(0x8013bf98,depth+1,4);}
  if(script==0x80011d14){put(0x8013c0ad,0xfb);put(0x8013c07c,1);}
  // Synthetic exact source effects for the finite ordinary movement route.
  if(script==0x80011a8e){put(0x8013bfa4,get(0x801800a0));put(0x8013bfa5,get(0x801800a1));}
  if(script==0x80011aa2){put(0x8013bf90,(get(0x801503ec)+get(0x801503de))&255);put(0x8013bf91,(get(0x801503ed)+get(0x801503df))&255);}
  if(script==0x80011ad0){put(0x8013bf00,0x80168618,4);put(0x80168618,2);put(0x80168619,255);put(0x80169618+8*64+6,3);}
  if(script==0x80011ae6){
   const auto cursor=get(0x8013bf00,4);if(cursor==0x80168618)put(0x80181000+get(0x8013bfa5)*64+get(0x8013bfa4),255);
   put(0x8013bf04,0);put(0x8013bf05,0);
   if(raw==0x5003){put(0x8013bf05,1);put(0x8013bf00,cursor+1,4);put(0x801503f4,16,2);}
   else if(raw==0x5001){put(0x801800a0,get(0x8013bf90));put(0x801800a1,get(0x8013bf91));put(0x80181000+get(0x8013bf91)*64+get(0x8013bf90),10);put(0x80185018,get(0x80185018,2)-3,2);put(0x80186000+9*30+24,get(0x80186000+9*30+24,2)-3,2);}
  }
  if((script==0x80011afa||script==0x80011b08)&&raw==0x6001){put(0x801503f0,0,2);put(0x801503f4,0,2);put(0x801800a1,get(0x801800a1)+1);}
  if(script==0x800111f9&&!(get(get(0x8013bd3c,4)+0xa0)&8)){put(0x801800a7,get(0x801800a7)|8);put(0x801800a3,get(0x801800a3)&~4u);}
  if(script==0x80011233){put(0x80181000+8*64+6,255);put(0x80181000+7*64+6,10);put(0x801800a0,6);put(0x801800a1,7);put(0x801800a3,get(0x801800a3)|4);put(0x80185018,get(0x80185018,2)+3,2);put(0x80186000+9*30+24,get(0x80186000+9*30+24,2)+3,2);}
  // Operand delta comes from the independent original-instruction evaluation.
  if(const auto*derived=source_case(script,raw);derived&&op!=8)put(0x8013bf78,operand+derived->delta,4);
  g[2]=raw;g[31]=a::after_pc;
 }
 a::Receipt step(a::Recognizer&token,std::uint32_t script,std::uint32_t raw){
  CHECK(source_case(script,raw));a::Receipt out;before(script);CHECK(token.before(memory(),g.data(),a::before_pc,out)==a::Error::none);
  outcome(script,raw);const auto err=token.after(memory(),g.data(),a::after_pc,out);if(err!=a::Error::none)throw std::runtime_error("synthetic after script "+std::to_string(script)+" error "+std::to_string(unsigned(err)));return out;
 }
};
const std::pair<std::uint32_t,std::uint32_t> path[]={
 {0x80010d9e,0x6002},{0x80010da1,0x6001},{0x80010da3,0x5003},{0x80011155,0x6002},{0x80011158,0x6002},{0x8001115b,0x5001},
 {0x8001119c,0x6002},{0x8001119f,0x6002},{0x800111a2,0x6002},{0x800111a5,0x6001},{0x800111a8,0xf000},
 {0x80016f85,0x6002},{0x80016f88,0x600d},{0x80016f96,0x600d},{0x80016fa4,0x600d},{0x80016fb2,0x600d},{0x80016fc0,0xf000},
 {0x800111ad,0xf000},{0x800117c3,0x6002},{0x800117c6,0x6002},{0x800117c9,0x6002},{0x800117cc,0x6002},{0x800117cf,0x6001},
 {0x800117d2,0x6001},{0x800117d6,0x6003},{0x800117da,0xd002},{0x800117dd,0xd002},{0x800117e0,0x5002},
 {0x800117e9,0x6002},{0x800117ec,0x6002},{0x800117ef,0x6001},{0x800117f1,0xf000},{0x800111b0,0x5004},
 {0x8001136a,0xd002},{0x8001136d,0x6001},{0x80011370,0x6001},{0x80011372,0xf000}};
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
  a::Receipt out;f.before(0x80011ba5);CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);CHECK(out.event==a::Event::none&&t.view().pending.active);
 }
 for(bool wrong_raw:{false,true}){
  a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x800111a5);f.before(0x800111a5);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x800111a5,wrong_raw?0x6002:0x6001);
  if(!wrong_raw)f.put(0x8013bf78,0x800111a6,4);
  preserved(f,t,true,wrong_raw?a::Error::result:a::Error::lineage);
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

const std::pair<std::uint32_t,std::uint32_t> attack_path[]={
 {0x80011ba5,0x5000},
 {0x80011bac,0x6002},
 {0x80011baf,0x6002},
 {0x80011bb2,0x6002},
 {0x80011bb5,0x6002},
 {0x80011bb8,0x6002},
 {0x80011bbb,0x6001},
 {0x80011bbe,0xf000},
 {0x80011b31,0x6001},
 {0x80011b33,0x6001},
 {0x80011b35,0x6001},
 {0x80011b38,0x6003},
 {0x80011b3c,0xd002},
 {0x80011b3f,0xd002},
 {0x80011b42,0x5002},
 {0x80011b4b,0x6002},
 {0x80011b4e,0x5004},
 {0x80011b5e,0x6002},
 {0x80011b61,0x6002},
 {0x80011b64,0x6001},
 {0x80011b66,0xf000},
 {0x80011b72,0xd002},
 {0x80011b75,0xf000},
 {0x80011bc1,0x5002},
 {0x80011bcc,0x6002},
 {0x80011bcf,0x6001},
 {0x80011bd2,0x5002},
 {0x80011bfa,0x6002},
 {0x80011bfd,0x6001},
 {0x80011bff,0xf000},
 {0x800119c0,0x5002},
 {0x800119c5,0x5002},
 {0x800119f2,0xd002},
 {0x800119f5,0x6001},
 {0x800119f7,0x5003},
 {0x80011a15,0x5005},
 {0x80011a37,0xf000},
 {0x80013a15,0x5003},
 {0x80013a1f,0x6002},
 {0x80013a23,0xf000},
 {0x80011a3a,0x5007},
 {0x80011a44,0x6003},
 {0x80011a48,0xf000},
 {0x80011a87,0x6001},
 {0x80011a89,0xf000},
 {0x800119c0,0x5002},
 {0x800119c5,0x5002},
 {0x800119f2,0xd002},
 {0x800119f5,0x6001},
 {0x800119f7,0x500b},
 {0x80011a7b,0x6001},
 {0x80011a7d,0xf000},
 {0x80011c02,0x5002},
 {0x80011c29,0x6002},
 {0x80011c2c,0x5003},
 {0x80011c3c,0x6002},
 {0x80011c3f,0x6003},
 {0x80011c43,0xd002},
 {0x80011c46,0xd002},
 {0x80011c49,0x6002},
 {0x80011c4c,0x6002},
 {0x80011c4f,0x5002},
 {0x80011ccd,0x6001},
 {0x80011cd0,0x6002},
 {0x80011cd3,0x6002},
 {0x80011cd6,0x6001},
 {0x80011cd8,0x6004},
 {0x80011cdd,0x6001},
 {0x80011cdf,0x6001},
 {0x80011ce1,0xf000},
 {0x80010b6c,0x6001},
 {0x80010b6e,0xf000},
 {0x80010b76,0xd002},
 {0x80010b79,0xf000},
 {0x801c0000,0x5000},
 {0x801c0005,0x6001},
 {0x801c0007,0x5004},
 {0x801c000e,0xd002},
 {0x801c0011,0xd007},
 {0x801c0019,0x6001},
 {0x801c001b,0x6001},
 {0x801c001d,0x6003},
 {0x801c0021,0x6001},
 {0x801c0024,0x5004},
 {0x801c002b,0x6001},
 {0x801c002d,0xf000},
 {0x801c0334,0x5001},
 {0x801c033a,0x6003},
 {0x801c033e,0xd002},
 {0x801c0341,0x6002},
 {0x801c0344,0xd002},
 {0x801c0347,0xf000},
 {0x801c0030,0x500d},
 {0x801c03bb,0xf000},
 {0x801c141a,0xd007},
 {0x801c1422,0xd007},
 {0x801c142a,0x600b},
 {0x801c1436,0x6001},
 {0x801c1438,0xd002},
 {0x801c143b,0xf000},
 {0x801c03c0,0xf000},
 {0x801c02ce,0x5000},
 {0x801c0304,0x6001},
 {0x801c0306,0xd001},
 {0x801c0308,0x5000},
 {0x801c0317,0x6002},
 {0x801c031a,0xf000},
 {0x801c0320,0x6001},
 {0x801c0322,0xd002},
 {0x801c0325,0xd002},
 {0x801c0328,0x6002},
 {0x801c032b,0x6001},
 {0x801c032e,0x6002},
 {0x801c0331,0x6001},
 {0x801c0333,0xf000},
 {0x80011ce6,0x6001},
 {0x80011ce9,0x6002},
 {0x80011cec,0x6001},
 {0x80011cee,0x6002},
 {0x80011cf1,0xd002},
 {0x80011cf4,0x8000},
 {0x80011cf5,0xf000},
 {0x80011d0b,0x6002},
 {0x80011d0e,0x6002},
 {0x80011d11,0x6002},
 {0x80011d14,0x6001},
 {0x80011d16,0x6001},
 {0x80011d19,0xd002},
 {0x80011d1c,0x5005},
 {0x80011d26,0x6002},
 {0x80011d29,0x5003},
 {0x80011d33,0xf000},
 {0x80011dc7,0xd002},
};
void attack_prefix(Fixture&f,a::Recognizer&t,std::uint32_t stop){
 for(auto p:path)f.step(t,p.first,p.second);
 for(auto p:attack_path){if(p.first==stop)return;f.step(t,p.first,p.second);}
 throw std::runtime_error("missing attack stop");
}
void run_attack(l::Lifetime&life,const a::Source&source,const std::vector<std::uint8_t>&boot){
 const auto ring=life.rng();
 {a::Recognizer t(life,source);Fixture f(boot);for(auto p:path)f.step(t,p.first,p.second);
  for(auto p:attack_path){
   const auto receipt=f.step(t,p.first,p.second);if(t.view().stage==a::Stage::idle)throw std::runtime_error("synthetic discard script "+std::to_string(p.first)+" reason "+std::to_string(unsigned(receipt.reason)));
   if(p.first==0x801c0333){CHECK(!t.view().resource_active);std::fill(f.ram.begin()+0x1c0000,f.ram.begin()+0x1c0000+53889,0xa5);}
  }
  CHECK(t.view().stage==a::Stage::battle_confirmation_pending);CHECK(t.view().next_script==0x80011dca);
  CHECK(t.view().actor==10&&t.view().selected==10&&t.view().target==62&&t.view().mount==2);
  CHECK(t.view().response_bound&&t.view().response_mount==0xfb&&t.view().response_action==1);
  CHECK(t.view().depth==1&&t.view().stack[0]==0x80011375);
  a::Receipt out;f.before(0x80011dca);CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);CHECK(out.event==a::Event::discarded);
 }
 for(bool already_set:{false,true}){a::Recognizer t(life,source);Fixture f(boot);if(already_set)f.put(0x80180000+10*16+3,2);prefix(f,t,0x800111a5);
  f.put(0x80152a3e,10);f.put(0x80152a3c,3,2);f.step(t,0x800111a5,0x6001);CHECK(t.view().stage==a::Stage::selecting&&t.view().record[3]==2);}
 for(auto bit:{1u,4u,128u}){a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x800111a5);f.put(0x80152a3e,10);f.before(0x800111a5);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x800111a5,0x6001);f.put(0x80180000+10*16+3,2|bit);
  CHECK(t.after(f.memory(),f.g.data(),a::after_pc,out)==a::Error::none&&out.reason==a::Reason::changed_actor&&t.view().stage==a::Stage::idle);}
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x800111a5);f.put(0x80152a3e,62);f.before(0x800111a5);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none&&out.reason==a::Reason::unsupported_path);}
 {a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,0x800111a5);f.put(0x80152a3e,10);f.before(0x800111a5);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x800111a5,0x6001);f.put(0x80152a3c,2,2);preserved(f,t,true,a::Error::result);}
 for(auto pc:{0x800117cfu,0x8001136du})for(bool wrong_raw:{false,true}){
  a::Recognizer t(life,source);Fixture f(boot);prefix(f,t,pc);f.before(pc);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);
  f.outcome(pc,wrong_raw?0x6002:0x6001);if(!wrong_raw)f.put(0x8013bf78,pc+1,4);preserved(f,t,true,wrong_raw?a::Error::result:a::Error::lineage);
 }
 for(auto pc:{0x80011c3fu,0x801c000eu,0x801c0306u}){
  a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,pc);f.before(pc);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);
  f.outcome(pc,pc==0x80011c3f?0xd003:pc==0x801c000e?0x6002:0x6001);preserved(f,t,true,a::Error::result);
 }
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x801c0011);f.step(t,0x801c0011,0xd007);CHECK(t.view().next_script==0x801c0019);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x801c0011);f.before(0x801c0011);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x801c0011,0x6007);preserved(f,t,true,a::Error::result);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x801c032e);f.before(0x801c032e);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x801c032e,0xdfff);preserved(f,t,true,a::Error::result);}
 for(auto pc:{0x800117e0u,0x80011b42u,0x80011cddu,0x80011cdfu}){
  a::Recognizer t(life,source);Fixture f(boot);
  if(pc==0x800117e0u)prefix(f,t,pc);else attack_prefix(f,t,pc);
  const auto before=t.view();
  for(unsigned n=0;n<3;++n){const auto out=f.step(t,pc,0);CHECK(out.event==a::Event::advanced&&t.view().next_script==pc);CHECK(t.view().serial==before.serial&&t.view().record==before.record&&t.view().depth==before.depth);}
  f.before(pc);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(pc,0xdfff);preserved(f,t,true,a::Error::result);
 }
 for(auto address:{0x80123434u,0x80123584u,0x8012362cu,0x8015dd00u,0x8015ddf3u}){
  a::Recognizer t(life,source);Fixture f(boot);f.before(0x80010d9e);f.put(address,f.get(address)^1u);preserved(f,t,false,a::Error::source);
 }
 // Dynamic constructor identity and exact source corruption fail before host mutation.
 for(auto pair:{std::pair<std::uint32_t,std::uint32_t>{0x80011b35,0x8015c654},{0x80011d16,0x8015c668}}){
  a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,pair.first);f.before(pair.first);f.put(pair.second,0x800994d0,4);preserved(f,t,false,a::Error::source);
 }
 for(auto pc:{0x80011b4bu,0x80011bccu}){
  a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,pc);f.before(pc);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);
  f.outcome(pc,0x6002);f.put(pc==0x80011b4b?0x8013c0ae:0x8013c0ac,3);preserved(f,t,true,a::Error::result);
 }
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x80011bcc);f.put(0x80183004,6,2);f.before(0x80011bcc);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none&&out.event==a::Event::discarded);}
 for(auto bad:{0u,129u}){a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x80011b4b);f.put(0x80183100,bad);f.before(0x80011b4b);preserved(f,t,false,a::Error::memory);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x80011cd0);f.put(0x80181000+7*64+7,74);f.before(0x80011cd0);preserved(f,t,false,a::Error::memory);}
 for(auto pc:{0x80011cd3u,0x80011d16u}){a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,pc);f.put(0x80180000+62*16+2,99);f.before(pc);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none&&out.reason==a::Reason::changed_actor);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x80011cd8);f.put(0x8013c0e6,1,2);f.before(0x80011cd8);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none&&out.event==a::Event::discarded);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x80011cd8);f.put(0x8013bd78,0x80180000,4);f.before(0x80011cd8);preserved(f,t,false,a::Error::memory);}
 for(auto pc:{0x80011cd8u,0x801c002bu,0x801c0030u}){a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,pc);f.before(pc);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(pc,pc==0x80011cd8?0x6004:pc==0x801c002b?0x6001:0x500d);f.put(0x8013c0e6,3,2);preserved(f,t,true,a::Error::result);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x801c0030);f.before(0x801c0030);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);
  f.outcome(0x801c0030,0x500f);f.put(0x80150d08+(f.get(0x8013bf98,4)-1)*4,0x801c0024,4);preserved(f,t,true,a::Error::lineage);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x80010b76);f.before(0x80010b76);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);
  f.outcome(0x80010b76,0xd002);f.put(0x801c0000,0);preserved(f,t,true,a::Error::source);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x801c1436);f.put(0x801c143c,0);f.before(0x801c1436);preserved(f,t,false,a::Error::source);}
 for(auto pc:{0x80011b3fu,0x800119f2u,0x801c1436u}){a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,pc);const auto out=f.step(t,pc,0);
  CHECK(out.event==a::Event::advanced&&t.view().next_script==pc&&t.view().stage!=a::Stage::battle_confirmation_pending);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x80011b42);const auto out=f.step(t,0x80011b42,0x5004);CHECK(out.reason==a::Reason::cancelled);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x800119f7);const auto out=f.step(t,0x800119f7,0x500d);CHECK(out.reason==a::Reason::cancelled);}
 for(auto value:{0u,1u,0xfcu,0xffu}){a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x80011d14);f.before(0x80011d14);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x80011d14,0x6001);f.put(0x8013c0ad,value);
  CHECK(t.after(f.memory(),f.g.data(),a::after_pc,out)==a::Error::none&&out.event==a::Event::discarded);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x80011d1c);const auto out=f.step(t,0x80011d1c,0x5003);CHECK(out.reason==a::Reason::unsupported_path);}
 {a::Recognizer t(life,source);Fixture f(boot);attack_prefix(f,t,0x801c1436);l::CardTicket ticket;CHECK(life.begin_card(c::CardOperation::load,ticket)==l::Error::none);
  f.before(0x801c1436);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none&&out.reason==a::Reason::changed_lifetime);
  CHECK(life.finish_card(ticket,false)==l::Error::none);}
 CHECK(l::same_rng(ring,life.rng()));CHECK(life.publications()==0&&life.completed_battles()==0);
}

const std::pair<std::uint32_t,std::uint32_t> move_path[]={
 {0x800111eb,0xd002},{0x800111ee,0x6001},{0x800111f1,0xf000},
 {0x80011a8c,0x6001},{0x80011a8e,0x6001},{0x80011a91,0x6002},{0x80011a94,0x6001},{0x80011a96,0xf000},
 {0x800119c0,0x5000},{0x800119f2,0},{0x800119f2,0xd002},{0x800119f5,0x6001},{0x800119f7,0x500b},
 {0x80011a7b,0x6001},{0x80011a7d,0xf000},{0x80011a99,0x5002},{0x80011aa2,0x6002},{0x80011aa5,0x5003},
 {0x80011ab5,0x6001},{0x80011ab8,0x6002},{0x80011abb,0xf000},{0x80011aca,0x6002},{0x80011acd,0},{0x80011acd,0xd002},
 {0x80011ad0,0x6001},{0x80011ad2,0x5001},{0x80011ae6,0x5003},{0x80011aec,0x5001},
 {0x80011b08,0},{0x80011b08,0},{0x80011b08,0x6001},{0x80011b0a,0xf000},{0x80011ae6,0x5001},
 {0x80011b2d,0},{0x80011b2d,0xd002},{0x80011b30,0xf000},{0x80011abe,0x6001},{0x80011ac0,0x6002},{0x80011ac3,0x6002},
 {0x80011ac6,0},{0x80011ac6,0xd002},{0x80011ac9,0xf000},{0x800111f4,0x5002},{0x800111f9,0x6002},{0x800111fc,0xf000},
 {0x80016f85,0x6002},{0x80016f88,0x600d},{0x80016f96,0x600d},{0x80016fa4,0x600d},{0x80016fb2,0x600d},{0x80016fc0,0xf000},
 {0x80011201,0xf000},{0x80011815,0x6002},{0x80011818,0x6002},{0x8001181b,0x6002},{0x8001181e,0x6002},{0x80011821,0x6001},
 {0x80011824,0x6001},{0x80011828,0x6003},{0x8001182c,0xd002},{0x8001182f,0},{0x8001182f,0xd002},{0x80011832,0}};
void prepare_move(Fixture&f,a::Recognizer&t){
 for(auto p:path){if(p.first==0x800117ef)break;f.step(t,p.first,p.second);}
 f.put(0x80152660,0);f.step(t,0x800117ef,0x6001);f.step(t,0x800117f1,0xf000);f.step(t,0x800111b0,0x5002);
 f.put(0x8013bd2c,0x80185000,4);f.put(0x8013bd34,0x80186000,4);f.put(0x80185018,150,2);f.put(0x80186000+9*30+24,150,2);
 f.put(0x80181000+8*64+6,255);f.put(0x8013c048,0);
}
void move_prefix(Fixture&f,a::Recognizer&t,std::uint32_t stop=0){
 prepare_move(f,t);
 for(auto p:move_path){if(p.first==stop)return;if(p.first==0x80011aa2)f.put(0x801503ed,8);f.step(t,p.first,p.second);}
 if(stop)throw std::runtime_error("move stop absent");
}
void run_move(l::Lifetime&life,const a::Source&source,const std::vector<std::uint8_t>&boot){
 const auto ring=life.rng();
 {a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t);CHECK(t.view().movement.view().movement_completed);CHECK(t.view().x==6&&t.view().y==8);
  f.step(t,0x80011832,0);f.step(t,0x80011832,0x5002);f.step(t,0x8001183b,0x6002);f.step(t,0x8001183e,0x6002);f.put(0x80152660,1);
  f.step(t,0x80011841,0x6001);f.step(t,0x80011843,0x6001);f.step(t,0x80011846,0xf000);f.step(t,0x80011204,0x5004);
  f.step(t,0x80011282,0xd002);f.step(t,0x80011285,0x6001);f.step(t,0x80011288,0x6001);f.step(t,0x8001128a,0xf000);
  CHECK(!t.view().move_route&&t.view().stage==a::Stage::attack_selection_pending&&t.view().stack[0]==0x8001128d);
  f.step(t,0x80011ba5,0x5000);CHECK(t.view().next_script==0x80011bac);
 }
 {a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t);
  f.step(t,0x80011832,0x5004);f.step(t,0x80011847,0x6002);f.step(t,0x8001184a,0x6002);f.step(t,0x8001184d,0x6001);f.step(t,0x8001184f,0x6001);f.step(t,0x80011852,0xf000);
  f.step(t,0x80011204,0x5000);f.step(t,0x8001122d,0xd002);f.step(t,0x80011230,0x6001);const auto out=f.step(t,0x80011233,0x6001);
  CHECK(out.event==a::Event::discarded&&out.reason==a::Reason::cancelled&&t.view().stage==a::Stage::idle);
  CHECK(f.get(0x801800a1)==7&&f.get(0x80185018,2)==150);
 }
 {a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t,0x80011ae6);f.before(0x80011ae6);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x80011ae6,0x5003);f.put(0x80181000+7*64+6,10);preserved(f,t,true,a::Error::move_occupancy);}
 {a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t,0x80011a8e);f.before(0x80011a8e);f.put(0x8013bd2c,0x80168618,4);preserved(f,t,false,a::Error::memory);}
 {a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t,0x80011ad2);f.step(t,0x80011ad2,0x5001);f.step(t,0x80011ae6,0x5003);
  const auto out=f.step(t,0x80011aec,0x5007);CHECK(out.event==a::Event::discarded&&out.reason==a::Reason::unsupported_path);}
 {a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t,0x800119f7);f.step(t,0x800119f7,0x500d);f.step(t,0x80011a7e,0x6001);f.step(t,0x80011a80,0xf000);const auto out=f.step(t,0x80011a99,0x5000);CHECK(out.reason==a::Reason::cancelled&&t.view().stage==a::Stage::idle);}
 for(auto helper:{0x800813b8u,0x800799e0u}){a::Recognizer t(life,source);Fixture f(boot);f.before(0x80010d9e);f.put(helper,0);preserved(f,t,false,a::Error::source);}
 {a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t,0x80011ad0);f.before(0x80011ad0);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x80011ad0,0x6001);f.put(0x80168618,3);preserved(f,t,true,a::Error::move_path);}
 {a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t,0x80011ad0);l::CardTicket ticket;CHECK(life.begin_card(c::CardOperation::load,ticket)==l::Error::none);
  f.before(0x80011ad0);a::Receipt out;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none&&out.reason==a::Reason::changed_lifetime);CHECK(life.finish_card(ticket,false)==l::Error::none);}
 for(unsigned mode:{0,8,247,255}){
  a::Recognizer t(life,source);Fixture f(boot);f.put(0x801870a0,mode);f.put(0x801800a3,4);f.put(0x801800a7,0xa0);
  const auto other=std::vector<std::uint8_t>(f.ram.begin()+0x1803e0,f.ram.begin()+0x1803f0);
  move_prefix(f,t);CHECK(t.view().movement.view().post_marked);
  CHECK(t.view().record==t.view().movement.view().record);
  CHECK(t.view().record[3]==(mode&8?4:0));CHECK(t.view().record[7]==(mode&8?0xa0:0xa8));
  CHECK(std::equal(other.begin(),other.end(),f.ram.begin()+0x1803e0));
 }
 for(unsigned fault=0;fault<5;++fault){
  a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t,0x800111f9);f.before(0x800111f9);a::Receipt out;
  if(fault==0){f.put(0x8013bd3c,0xffffffff,4);preserved(f,t,false,a::Error::memory);continue;}
  if(fault==1){f.put(0x8013bd3c,0x80180000,4);preserved(f,t,false,a::Error::memory);continue;}
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);f.outcome(0x800111f9,0x6002);
  if(fault==2){f.put(0x801870a0,8);preserved(f,t,true,a::Error::move_mark_context);}
  if(fault==3){f.put(0x8013bd3c,0x80188000,4);preserved(f,t,true,a::Error::move_mark_context);}
  if(fault==4){f.put(0x801800a7,f.get(0x801800a7)^1);preserved(f,t,true,a::Error::move_record_post_mark);}
 }
 for(const auto&item:{std::pair<std::uint32_t,a::Error>{0x80011a8e,a::Error::move_record_origin},{0x80011aa2,a::Error::move_record_destination},{0x80011aa5,a::Error::move_record_eligibility},{0x80011ad0,a::Error::move_record_planned},{0x80011ae6,a::Error::move_record_next},{0x80011b08,a::Error::move_record_tick},{0x80011ab8,a::Error::move_record_cursor_refresh},{0x80011aca,a::Error::move_record_viewport},{0x80011a7b,a::Error::move_record_control}}){
  a::Recognizer t(life,source);Fixture f(boot);move_prefix(f,t,item.first);if(item.first==0x80011aa2)f.put(0x801503ed,8);f.before(item.first);a::Receipt out;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,out)==a::Error::none);
  std::uint32_t raw=0;
  for(const auto&p:move_path)if(p.first==item.first){raw=p.second;break;}
  f.outcome(item.first,raw);f.put(0x801800af,f.get(0x801800af)^1);preserved(f,t,true,item.second);
 }
 CHECK(l::same_rng(ring,life.rng()));CHECK(life.publications()==0);
}

int main(int argc,char**argv){try{
 CHECK(argc==3);static_assert(!std::is_copy_constructible<a::Recognizer>::value);static_assert(!a::native_ready);
 asset.resize(53889);std::cin.read(reinterpret_cast<char*>(asset.data()),asset.size());CHECK(std::cin.gcount()==53889);const auto count=input_u32();CHECK(count>=199&&count<5000);for(unsigned i=0;i<count;++i)source_cases.push_back({input_u32(),input_u32(),input_u32()});CHECK(std::cin.get()==std::char_traits<char>::eof());const auto rom=readfile(argv[1]),boot=readfile(argv[2]);a::Source source;CHECK(a::authenticate(boot,source)==a::Error::none);auto corrupt=boot;corrupt[0]^=1;CHECK(a::authenticate(corrupt,source)==a::Error::source&&source.verified());
 c::Source rng_source;CHECK(c::authenticate_source(rom,rng_source)==c::Error::none);Temp temp;b::Runtime runtime;unsigned calls=0;
 CHECK(runtime.start_once(temp.fd,rng_source,c::Policy::reserve_warmup_plus_one_v1,{&calls,nullptr,entropy}));CHECK(calls==1);
 run(runtime.session(),source,boot);
 run_attack(runtime.session(),source,boot);
 run_move(runtime.session(),source,boot);
 std::cout<<"PASS "<<checks<<" normal-action candidate checks; synthetic source-derived menu path; no battle capability; native_ready=false\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

// Private authored synthetic regression; no new license grant.
#include "producer_receipt.hpp"
#include "../sfc-profile-boot-posix/boot_runtime.hpp"
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <type_traits>
#include <fcntl.h>
#include <unistd.h>
namespace a=srw3::ordinary_saber_producer_v3;
namespace b=srw3::profile_boot_posix;namespace l=srw3::profile_session_production;namespace c=srw3::card_rng;
unsigned checks=0;std::vector<std::uint8_t>scene;
#define CHECK(x) do{++checks;if(!(x))throw std::runtime_error(std::to_string(__LINE__)+": " #x);}while(0)
struct Case{std::uint32_t pc,raw,delta;};std::vector<Case>cases;
std::uint32_t input(){std::uint32_t v=0;for(unsigned i=0;i<4;++i){int ch=std::cin.get();CHECK(ch>=0);v|=std::uint32_t(ch)<<(8*i);}return v;}
const Case&source_case(std::uint32_t p,std::uint32_t r){for(const auto&x:cases)if(x.pc==p&&x.raw==r)return x;throw std::runtime_error("missing original source case");}
std::vector<std::uint8_t>readfile(const char*p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
struct Temp{std::string path;int fd=-1;Temp(){char p[]="/tmp/srw-selection-test.XXXXXX";auto q=mkdtemp(p);CHECK(q);path=q;fd=open(q,O_RDONLY|O_DIRECTORY);CHECK(fd>=0);}~Temp(){if(fd>=0)close(fd);std::filesystem::remove_all(path);}};
bool entropy(void*p,std::uint16_t&w)noexcept{++*static_cast<unsigned*>(p);w=0x1234;return true;}
struct Fixture{
 std::vector<std::uint8_t>ram;std::array<std::uint32_t,32>g{};
 Fixture(const std::vector<std::uint8_t>&boot,unsigned x=12,unsigned y=23,unsigned direction=0,unsigned en0=37,unsigned en1=51):ram(0x200000){
  std::copy(boot.begin()+0x800,boot.end(),ram.begin()+0x10000);
  CHECK(scene.size()==10880);std::copy(scene.begin(),scene.end(),ram.begin()+0x19141c);
  g[16]=0x80010490;g[17]=0x8011dc08;g[28]=0x8013bcf0;g[29]=0x801ff000;g[31]=a::after_pc;
  put(0x8013bd28,0x80180000,4);put(0x8013bd34,0x80181000,4);put(0x8013bd38,0x80182000,4);
  put(0x80152a38,0x80183000,4);put(0x80150cf0,0x80185000,4);
  const unsigned dx[]={1,0,unsigned(-1),0},dy[]={0,1,0,unsigned(-1)};
  for(unsigned i=0;i<2;++i){unsigned slot=i?7:62,row=i?9:22,ux=x+(i?dx[direction]:0),uy=y+(i?dy[direction]:0);
   const auto u=0x80180000+slot*16,r=0x80181000+row*30,p=0x80182000+row*12;
   put(0x8013bffc+i,slot);put(u,ux);put(u+1,uy);put(u+2,row);put(u+3,i?15:43);
   put(r,i?211:224,2);put(r+16,row);put(r+24,i?en1:en0,2);put(p,i?170:322,2);
   put(0x80183000+uy*64+ux,slot);put(0x80185000+uy*64+ux,24);
  }
  put(0x8013bd3c,0x8018a000,4);put(0x8018a012,1);put(0x8013bd40,0x8019141c,4);put(0x8013c048,0);put(0x801564ac,0x35,4);
  put(0x8013c0ac,1);put(0x8013c0ad,255);put(0x80150391,9);put(0x8013bf98,6,4);
  for(unsigned i=0;i<6;++i)put(0x80150d08+4*i,i==5?0x800173b1:0x80017000+4*i,4);
  put(0x8013c0b8,0x80188000,4);put(0x80188004,2);put(0x80188005,4);
  put(0x8013bd74,0x80189000,4);put(0x80189100,16);put(0x80189016,3,2);
  put(0x8013c12c,2);put(0x801575a2,2);put(0x8015616a,3);put(0x80152663,0);
  put(0x8015c668,0x8009b248,4);put(0x8015c66c,0x8009b76c,4);
 }
 void put(std::uint32_t p,std::uint32_t v,unsigned n=1){CHECK(p>=0x80000000&&p<=0x80200000-n);for(unsigned i=0;i<n;++i)ram[p-0x80000000+i]=std::uint8_t(v>>(8*i));}
 unsigned get(std::uint32_t p,unsigned n=1)const{unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(ram.at(p-0x80000000+i))<<(8*i);return v;}
 a::Memory memory()const{return {ram.data(),ram.size()};}
 void pre(std::uint32_t p){g[29]=0x801ff000;g[31]=a::after_pc;put(0x8013bf78,p+1,4);put(0x8013bf7c,get(p),4);}
 void post(std::uint32_t p,std::uint32_t raw){put(0x8013bf78,p+1+source_case(p,raw).delta,4);if(p==0x80011d89)put(0x8013c0ad,1);
  auto depth=get(0x8013bf98,4);
  if(p==0x80011e31||p==0x80011e34||p==0x8001700f){put(0x80150d08+4*depth,p==0x80011e31?0x80011e34:p==0x80011e34?0x80011e39:0x80017012,4);put(0x8013bf98,depth+1,4);}
  if(p==0x80012790||p==0x80192862||p==0x80017019){put(0x80150d08+4*(depth-1),0,4);put(0x8013bf98,depth-1,4);}
  if(p==0x8001700c)put(0x80156488,0x80192844,4);
  if(p==0x8001700f)put(0x801564ac,get(0x801564ac,4)&~0xf00u,4);
  if(p==0x80192844||p==0x8019284e||p==0x80192858)put(0x801564ac,get(0x801564ac,4)|0x100u,4);
  if(p==0x80192862){put(0x80156488,0x80192863,4);put(0x801564ac,get(0x801564ac,4)|0x100u,4);}
  g[2]=raw;g[31]=a::after_pc;}
 a::Error check(a::Gate&t,const a::ProducerReceipt&r,a::Snapshot&out){pre(0x80011e4f);g[29]-=0x18;g[31]=0x80093528;put(g[29]+0x10,a::after_pc,4);return t.check_producer(memory(),g.data(),r,out);}
 a::Notice step(a::Gate&t,std::uint32_t p,std::uint32_t raw){pre(p);a::Notice out;const auto old=ram;
  CHECK(t.before(memory(),g.data(),a::before_pc,out)==a::Error::none);CHECK(ram==old);
  post(p,raw);const auto after=ram;const auto e=t.after(memory(),g.data(),a::after_pc,out);if(e!=a::Error::none)throw std::runtime_error("synthetic source boundary "+std::to_string(p)+" error "+std::to_string(unsigned(e)));CHECK(ram==after);return out;}
};
void path(Fixture&f,a::Gate&t,std::uint32_t stop=0){for(const auto&x:cases){if(x.raw==0||(x.pc==0x80012779&&x.raw!=0x5001))continue;if(x.pc==stop)return;f.step(t,x.pc,x.raw);}CHECK(!stop);}
void preserved(Fixture&f,a::Gate&t,bool after,a::Error error){const auto view=t.view();a::Notice out{a::Event::start_pending,999,a::DiscardReason::weapon_selection};const auto ram=f.ram;
 const auto e=after?t.after(f.memory(),f.g.data(),a::after_pc,out):t.before(f.memory(),f.g.data(),a::before_pc,out);
 if(e!=error)throw std::runtime_error("synthetic reject actual "+std::to_string(unsigned(e))+" expected "+std::to_string(unsigned(error))+" script "+std::to_string(t.view().script));
 CHECK(a::equal(view,t.view()));CHECK(out.event==a::Event::start_pending&&out.serial==999&&out.reason==a::DiscardReason::weapon_selection);CHECK(f.ram==ram);}
int main(int argc,char**argv){try{
 CHECK(argc==3);scene.resize(10880);std::cin.read(reinterpret_cast<char*>(scene.data()),scene.size());CHECK(std::cin.gcount()==10880);const auto count=input();CHECK(count==48);for(unsigned i=0;i<count;++i)cases.push_back({input(),input(),input()});CHECK(std::cin.get()==std::char_traits<char>::eof());
 const auto rom=readfile(argv[1]),boot=readfile(argv[2]);a::Source source;CHECK(a::authenticate(boot,source)==a::Error::none);
 auto bad=boot;bad[42]^=1;CHECK(a::authenticate(bad,source)==a::Error::source&&source.verified());
 c::Source rng_source;CHECK(c::authenticate_source(rom,rng_source)==c::Error::none);Temp temp;b::Runtime runtime;unsigned calls=0;
 CHECK(runtime.start_once(temp.fd,rng_source,c::Policy::reserve_warmup_plus_one_v1,{&calls,nullptr,entropy}));CHECK(calls==1);
 auto&life=runtime.session();const auto ring=life.rng();const auto epoch=life.encounter_epoch();
 static_assert(!std::is_copy_constructible<a::Gate>::value,"unique gate");
 {a::Gate t(life,source);l::Lifetime foreign;CHECK(t.belongs_to(life)&&!t.belongs_to(foreign));}
 for(unsigned direction=0;direction<4;++direction)for(auto en0:{0u,100u})for(auto en1:{0u,80u}){
  Fixture f(boot,12,23,direction,en0,en1);a::Gate t(life,source);path(f,t);
  CHECK(t.view().stage==a::Stage::producer_pending&&t.view().snapshot.en[0]==en0&&t.view().snapshot.en[1]==en1);
  a::ProducerReceipt receipt;CHECK(t.prepare_producer(receipt)==a::Error::none);a::Snapshot out;CHECK(f.check(t,receipt,out)==a::Error::none&&a::equal(out,t.view().snapshot));
  a::Gate foreign(life,source);auto sentinel=out;CHECK(f.check(foreign,receipt,out)!=a::Error::none&&a::equal(out,sentinel));
  a::Notice notice;t.invalidate(notice);CHECK(notice.event==a::Event::discarded);CHECK(f.check(t,receipt,out)!=a::Error::none&&a::equal(out,sentinel));
  path(f,t);a::ProducerReceipt next;CHECK(t.prepare_producer(next)==a::Error::none&&!a::equal(next,receipt));CHECK(f.check(t,receipt,out)!=a::Error::none);
 }
 for(auto waitpc:{0x80011d52u,0x80011d55u}){Fixture f(boot);a::Gate t(life,source);path(f,t,waitpc);f.step(t,waitpc,0);f.step(t,waitpc,0);CHECK(t.view().next==waitpc);f.step(t,waitpc,waitpc==0x80011d52?0xd002:0x5002);}
 {Fixture f(boot);a::Gate t(life,source);f.pre(0x80011d5e);a::Notice n;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,n)==a::Error::none);a::ProducerReceipt r;CHECK(t.prepare_producer(r)==a::Error::receipt);}
 for(auto address:{0x80011d89u,0x80093bc4u,0x80122768u,0x8009b76cu}){Fixture f(boot);a::Gate t(life,source);f.pre(0x80011d89);f.put(address,f.get(address)^1);preserved(f,t,false,a::Error::source);}
 for(auto address:{0x8015c668u,0x8015c66cu}){Fixture f(boot);a::Gate t(life,source);const auto pc=address==0x8015c668?0x80011d80u:0x80011d48u;path(f,t,pc);f.pre(pc);f.put(address,0x8009b774,4);preserved(f,t,false,a::Error::source);}
 for(unsigned mode=0;mode<6;++mode){Fixture f(boot);a::Gate t(life,source);f.pre(0x80011d89);
  if(mode==0)f.put(0x8013bffd,8);
  if(mode==1)f.put(0x80181000+22*30+24,101,2);
  if(mode==2)f.put(0x8013bd38,0x80181000,4);
  if(mode==3)f.put(0x80183000+23*64+12,255);
  if(mode==4)f.put(0x80152a38,0x8015c000,4);
  if(mode==5)f.put(0x8013c0ac,2);
  preserved(f,t,false,a::Error::memory);
 }
 for(auto slot:{0u,2u,252u,253u}){Fixture f(boot);a::Gate t(life,source);f.put(0x80189016,slot*2,2);f.pre(0x80011d89);a::Notice n;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,n)==a::Error::none&&n.event==a::Event::discarded);CHECK(t.view().stage==a::Stage::idle&&n.reason==a::DiscardReason::weapon_selection);}
 for(unsigned choice=1;choice<4;++choice){Fixture f(boot);a::Gate t(life,source);path(f,t,0x80011d5e);f.put(0x80152663,choice);f.pre(0x80011d5e);a::Notice n;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,n)==a::Error::none&&n.event==a::Event::discarded);}
 {Fixture f(boot);a::Gate t(life,source);f.pre(0x80011d89);a::Notice n;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,n)==a::Error::none);f.post(0x80011d89,0x6002);f.g[2]=0x6001;preserved(f,t,true,a::Error::result);f.g[2]=0x6002;f.put(0x8013bf78,0x80011d8b,4);preserved(f,t,true,a::Error::lineage);f.put(0x8013bf78,0x80011d8a,4);f.put(0x80181000+22*30+24,30,2);preserved(f,t,true,a::Error::receipt);}
 // The original seven no-helper choices preserve exact response/records and
 // share one return, while 2 and all out-of-range bytes revoke unchanged RAM.
 for(unsigned kind=0;kind<256;++kind){Fixture f(boot);a::Gate t(life,source);path(f,t,0x80012779);f.put(0x8013c048,kind);f.pre(0x80012779);
  const auto ram=f.ram;const auto before_ring=life.rng();a::Notice n;
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,n)==a::Error::none);CHECK(ram==f.ram&&l::same_rng(before_ring,life.rng()));
  if(kind>7||kind==2){CHECK(n.event==a::Event::discarded&&n.reason==a::DiscardReason::action_kind&&t.view().stage==a::Stage::idle);continue;}
  CHECK(n.event==a::Event::none&&n.reason==a::DiscardReason::none&&t.view().menu==kind);
  const auto raw=0x5001u|(kind<<1);f.post(0x80012779,raw);f.g[2]=raw^2;preserved(f,t,true,a::Error::result);
  f.g[2]=raw;f.put(0x8013bf78,0x8001277b,4);preserved(f,t,true,a::Error::lineage);f.put(0x8013bf78,0x8001277a,4);
  CHECK(t.after(f.memory(),f.g.data(),a::after_pc,n)==a::Error::none&&n.reason==a::DiscardReason::none&&t.view().next==0x80012790);
  bool tail=false;for(const auto&x:cases){if(x.pc==0x80012790)tail=true;if(tail&&x.raw)f.step(t,x.pc,x.raw);}
  CHECK(t.view().stage==a::Stage::producer_pending);a::ProducerReceipt r;CHECK(t.prepare_producer(r)==a::Error::none);a::Snapshot out;CHECK(f.check(t,r,out)==a::Error::none);
 }
 for(unsigned reason=0;reason<6;++reason){Fixture f(boot);a::Gate t(life,source);a::DiscardReason expected=a::DiscardReason::none;
  unsigned stop=0x80011d8c;
  if(reason==3)stop=0x80011d5e;
  if(reason==4)stop=0x80011e3d;
  if(reason==5)stop=0x80011d55;
  path(f,t,stop);f.pre(stop);a::Notice n;
  if(reason==0){f.put(0x80180000+7*16+3,f.get(0x80180000+7*16+3)^1);expected=a::DiscardReason::lifecycle_snapshot;}
  if(reason==1){f.put(0x8013c0ad,2);expected=a::DiscardReason::response_changed;}
  if(reason==2){f.pre(0x80011d45);expected=a::DiscardReason::unexpected_path;}
  if(reason==3){f.put(0x80152663,1);expected=a::DiscardReason::start_choice;}
  if(reason==4){f.put(0x801564ac,0,4);expected=a::DiscardReason::event_condition;}
  const auto ram=f.ram;const auto before_ring=life.rng();
  CHECK(t.before(f.memory(),f.g.data(),a::before_pc,n)==a::Error::none);
  if(reason==5){f.post(stop,0x5002);f.g[2]=0x5004;CHECK(t.after(f.memory(),f.g.data(),a::after_pc,n)==a::Error::none);expected=a::DiscardReason::menu_cancel;}
  CHECK(n.event==a::Event::discarded&&n.reason==expected&&t.view().stage==a::Stage::idle);CHECK(ram==f.ram&&l::same_rng(before_ring,life.rng()));
 }
 // Card operations do not reseed; operation serial invalidates old receipt even
 // on no-apply cancellation. Successful load also advances progress generation.
 for(bool success:{false,true}){Fixture f(boot);a::Gate t(life,source);path(f,t);a::ProducerReceipt r;CHECK(t.prepare_producer(r)==a::Error::none);
  l::CardTicket card;CHECK(life.begin_card(c::CardOperation::load,card)==l::Error::none);a::Snapshot out;CHECK(f.check(t,r,out)!=a::Error::none);
  CHECK(life.finish_card(card,success)==l::Error::none);CHECK(f.check(t,r,out)!=a::Error::none);a::Notice n;t.invalidate(n);
  CHECK(l::same_rng(ring,life.rng()));}
 CHECK(l::same_rng(ring,life.rng())&&life.encounter_epoch()==epoch&&life.publications()==0&&life.completed_battles()==0);
 // The actual first event resume address, wrong mode/body/root and incorrect
 // stack pop cannot be substituted for the authenticated first E7/03 entry.
 {Fixture f(boot);
  for(auto move:std::array<std::array<unsigned,4>,4>{{{{0x8013bd28,0x80180000,0x8019a218,74*16}},{{0x8013bd34,0x80181000,0x8019ac28,23*30}},{{0x8013bd38,0x80182000,0x8019a6b8,23*12}},{{0x8013bd3c,0x8018a000,0x8019b9c0,0x13}}}}){
   std::copy_n(f.ram.begin()+move[1]-0x80000000,move[3],f.ram.begin()+move[2]-0x80000000);f.put(move[0],move[2],4);
  }
  a::Gate t(life,source);path(f,t);a::ProducerReceipt r;a::Snapshot out;CHECK(t.prepare_producer(r)==a::Error::none&&f.check(t,r,out)==a::Error::none);
 }
 for(unsigned mode=0;mode<4;++mode){Fixture f(boot);a::Gate t(life,source);f.pre(0x80011d89);
  if(mode==0)f.put(0x80192862,f.get(0x80192862)^1);
  if(mode==1)f.put(0x8013bd40,0x80191420,4);
  if(mode==2)f.put(0x8018a012,9);
  if(mode==3)f.put(0x8013bd3c,0x8019141c,4);
  preserved(f,t,false,mode==0?a::Error::source:a::Error::memory);
 }
 for(auto pc:{0x8001700fu,0x80192862u}){Fixture f(boot);a::Gate t(life,source);path(f,t,pc);f.pre(pc);f.put(0x80156488,0x80192863,4);preserved(f,t,false,a::Error::source);}
 {Fixture f(boot);a::Gate t(life,source);path(f,t,0x80192862);f.pre(0x80192862);a::Notice n;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,n)==a::Error::none);f.post(0x80192862,0xf000);f.put(0x8013bf98,8,4);preserved(f,t,true,a::Error::memory);f.put(0x8013bf98,7,4);f.put(0x80150d24,0x80017012,4);preserved(f,t,true,a::Error::lineage);}
 for(auto pc:{0x80192844u,0x8019284eu,0x80192858u}){Fixture f(boot);a::Gate t(life,source);path(f,t,pc);f.pre(pc);a::Notice n;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,n)==a::Error::none);f.post(pc,0x6005);f.put(0x801564ac,f.get(0x801564ac,4)&~0x100u,4);preserved(f,t,true,a::Error::result);}
 for(auto pc:{0x8019284au,0x80192854u,0x8019285eu}){Fixture f(boot);a::Gate t(life,source);path(f,t,pc);f.pre(pc);a::Notice n;CHECK(t.before(f.memory(),f.g.data(),a::before_pc,n)==a::Error::none);f.post(pc,0x6002);f.g[2]=0xf000;preserved(f,t,true,a::Error::result);}
 std::cout<<"PASS "<<checks<<" synthetic selection checks; original instruction-derived outcomes; no battle authority\n";return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

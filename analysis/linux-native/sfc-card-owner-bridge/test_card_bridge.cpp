#include "card_owner_bridge.hpp"
#include <algorithm>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <tuple>
#include <type_traits>
using namespace srw3;
namespace c=card_bridge;namespace l=profile_session;
unsigned checks=0;
#define CHECK(x) do{++checks;if(!(x))throw std::runtime_error(std::to_string(__LINE__)+": " #x);}while(0)
std::vector<std::uint8_t> read(const char* path){std::ifstream f(path,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
struct LifeView {
 l::Phase phase;std::uint64_t boot,progress,epoch,serial,publications,completed;l::RngState rng;
 explicit LifeView(const l::Lifetime& x):phase(x.phase()),boot(x.boot_generation()),progress(x.progress_generation()),epoch(x.encounter_epoch()),serial(x.operation_serial()),publications(x.publications()),completed(x.completed_battles()),rng(x.rng()){}
 bool operator==(const LifeView&x)const{return std::tie(phase,boot,progress,epoch,serial,publications,completed)==std::tie(x.phase,x.boot,x.progress,x.epoch,x.serial,x.publications,x.completed)&&l::same_rng(rng,x.rng);}
};
struct Fixture {
 std::vector<std::uint8_t> ram=std::vector<std::uint8_t>(0x200000);std::array<std::uint32_t,32> g{};std::vector<std::uint32_t> stack;
 explicit Fixture(const std::vector<std::uint8_t>&b,unsigned depth=0){
  CHECK(b.size()>=0x800&&b.size()-0x800<=ram.size()-0x10000);std::copy(b.begin()+0x800,b.end(),ram.begin()+0x10000);
  g[16]=0x80010490;g[17]=0x8011dc08;g[28]=0x8013bcf0;g[29]=0x801ffe00;
  for(unsigned i=0;i<depth;++i)stack.push_back(0x80015000+4*i);
 }
 void put(std::uint32_t a,std::uint32_t v,unsigned n=4){const auto o=std::size_t(a-0x80000000u);CHECK(o+n<=ram.size());for(unsigned i=0;i<n;++i)ram[o+i]=static_cast<std::uint8_t>(v>>(8*i));}
 std::uint32_t get(std::uint32_t a,unsigned n=4)const{std::uint32_t v=0;const auto o=std::size_t(a-0x80000000u);for(unsigned i=0;i<n;++i)v|=std::uint32_t(ram[o+i])<<(8*i);return v;}
 void prepare(std::uint32_t pc){put(0x8013bf78,pc+1);put(0x8013bf7c,get(pc,1));sync();}
 void sync(){put(0x8013bf98,static_cast<std::uint32_t>(stack.size()));for(std::size_t i=0;i<stack.size();++i)put(0x80150d08+4*static_cast<std::uint32_t>(i),stack[i]);}
 c::Memory memory()const{return {ram.data(),ram.size()};}
 // This models only the source-proven VM call/return effects and selected return
 // values. It is a synthetic host seam test, never a game interpreter or run.
 void model_return(std::uint32_t pc,std::uint32_t result){
  const auto op=get(pc,1),operand=pc+1;
  if(op>=3&&op<=6){const unsigned width=(op==4||op==6)?4u:2u;auto offset=get(operand,width);if(width==2&&(offset&0x8000u))offset|=0xffff0000u;if(op==5||op==6)stack.push_back(operand+width);put(0x8013bf78,operand+offset);result=0xf000;}
  else if(op==7){const auto table=get(0x80010614);const auto field=table+4*get(operand,1);stack.push_back(operand+1);put(0x8013bf78,field+get(field));result=0xf000;}
  else if(op==8){CHECK(!stack.empty());put(0x8013bf78,stack.back());stack.pop_back();result=0xf000;}
  else if(op==0x53){put(0x8013bf78,operand+1);result=0x6003;}
  else if(op==0x11)put(0x8013c0fd,get(operand,1),1);
  sync();g[2]=result;g[31]=c::after_pc;
 }
 c::Receipt step(c::Bridge&b,std::uint32_t pc,std::uint32_t result=0x6001){
  c::Receipt out;prepare(pc);CHECK(b.before(memory(),g.data(),c::before_pc,out)==c::Error::none);
  model_return(pc,result);CHECK(b.after(memory(),g.data(),c::after_pc,out)==c::Error::none);return out;
 }
};
template<class F>void reject(c::Bridge& b,l::Lifetime&life,Fixture&f,F fn){
 const auto state=b.view();const LifeView before(life);const auto ram=f.ram;const auto g=f.g;c::Receipt out{c::Event::load_completed,91,92,true,true,true,false},sentinel=out;
 CHECK(fn(out)!=c::Error::none);CHECK(c::equal(state,b.view()));CHECK(LifeView(life)==before);CHECK(f.ram==ram&&f.g==g);CHECK(c::equal(out,sentinel));
}
l::RngState ring(unsigned seed){l::RngState r;for(unsigned i=0;i<64;++i)r.words[i]=static_cast<std::uint16_t>(seed+i*97u);r.byte_pointer=static_cast<std::uint16_t>((seed%64u)*2u);return r;}
void initialize(l::Lifetime&life,unsigned seed){CHECK(life.initialize_test_once(l::TestBootstrap::explicit_ring_once_v1,ring(seed))==l::Error::none);}
void battle(l::Lifetime&life){const auto before=life.rng();auto after=before;after.words[0]^=0x1234;after.byte_pointer=static_cast<std::uint16_t>((after.byte_pointer+4u)%128u);l::BattleTicket t;CHECK(life.begin_battle(l::Profile::rifle_fixture_v3,before,t)==l::Error::none);CHECK(life.publish_battle(t,before,after)==l::Error::none);CHECK(life.complete_battle(t,after)==l::Error::none);}
void applied(c::Bridge&b,l::Lifetime&life,Fixture&f){
 f.step(b,0x80016db0);CHECK(b.active()&&!b.caches_usable());const auto initial=life.rng();
 f.step(b,0x80016a0f,0x6006);const auto receipt=f.step(b,0x80016a16,0x6004);CHECK(receipt.event==c::Event::progress_replaced&&receipt.progress_replaced&&receipt.replacement_possible);
 CHECK(l::same_rng(initial,life.rng()));CHECK(b.guard_battle_entry()!=c::Error::none);
 l::BattleTicket t;CHECK(life.begin_battle(l::Profile::rifle_fixture_v3,initial,t)!=l::Error::none);
 f.step(b,0x80016a1b);f.step(b,0x80016a1d);f.step(b,0x80016db3,0x5002);
}
void rebuild(c::Bridge&b,Fixture&f){
 f.step(b,0x80016dbd);f.step(b,0x80016e09); // known immediate-return opcode models helper return only
 f.step(b,0x80016dc2);f.step(b,0x80016dc5);f.step(b,0x80016e09);f.step(b,0x80016dc8);
 f.step(b,0x80010b8d);f.step(b,0x80010bb9,0x5002);f.step(b,0x80010cf9);f.step(b,0x80016e09);f.step(b,0x80010cfc);
}
void save(c::Bridge&b,l::Lifetime&life,Fixture&f){
 const auto initial=life.rng();const auto progress=life.progress_generation();f.step(b,0x80010ff1);
 f.step(b,0x80016ece,0x6006);f.step(b,0x80016ed5,0x5001);CHECK(b.acknowledge_cache_invalidation(b.view().operation)!=c::Error::none);f.step(b,0x80016edb,0x6003);f.step(b,0x80016ee0,0x6002);f.step(b,0x80016eea,0x6006);
 CHECK(b.view().bookkeeping_possible&&!b.view().progress_replaced);CHECK(b.acknowledge_cache_invalidation(b.view().operation)==c::Error::none);
 f.step(b,0x80016ef1);f.step(b,0x80016ef3);f.prepare(0x80010ff6);c::Receipt out;CHECK(b.before(f.memory(),f.g.data(),c::before_pc,out)==c::Error::none);
 CHECK(out.event==c::Event::save_completed&&out.bookkeeping_possible&&!out.progress_replaced&&out.caches_usable);CHECK(l::same_rng(initial,life.rng())&&life.progress_generation()==progress);
}
void success(const c::Source&source,const std::vector<std::uint8_t>&boot){
 for(unsigned seed:{0u,1u,65535u})for(unsigned depth:{0u,2u,29u}){
  l::Lifetime life;initialize(life,seed);c::Bridge b(life,source);Fixture f(boot,depth);battle(life);const auto current=life.rng();const auto boot_generation=life.boot_generation();
  save(b,life,f);CHECK(life.publications()==1);
  // Game title navigation has no boot/seed method in Bridge. Same object persists.
  f.step(b,0x8001100b);f.step(b,0x8001062c);CHECK(l::same_rng(current,life.rng()));
  for(unsigned iteration=0;iteration<2;++iteration){
   const auto prior=life.progress_generation();applied(b,life,f);rebuild(b,f);
   f.prepare(0x80010d04);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
   CHECK(b.acknowledge_cache_invalidation(b.view().operation+1)!=c::Error::none);CHECK(b.acknowledge_cache_invalidation(b.view().operation)==c::Error::none);
   c::Receipt out;CHECK(b.before(f.memory(),f.g.data(),c::before_pc,out)==c::Error::none);CHECK(out.event==c::Event::load_completed&&out.progress_replaced&&out.caches_usable);
   CHECK(life.progress_generation()==prior+1&&l::same_rng(current,life.rng()));CHECK(b.guard_battle_entry()==c::Error::none);
  }
  CHECK(life.boot_generation()==boot_generation&&life.publications()==1&&life.completed_battles()==1);
  CHECK(life.initialize_test_once(l::TestBootstrap::explicit_ring_once_v1,ring(seed))!=l::Error::none);
 }
}
void cancelled(const c::Source&s,const std::vector<std::uint8_t>&boot,bool semantic){
 l::Lifetime life;initialize(life,7);c::Bridge b(life,s);Fixture f(boot,2);const auto before=life.rng();
 f.step(b,0x80016db0);f.step(b,0x80016a0f,0x5002);f.step(b,0x80016a23);f.step(b,0x80016bd2,semantic?0x5002u:0x5004u);
 if(semantic)f.step(b,0x80016be4,0x5003);
 f.step(b,0x80016bfb);f.step(b,0x80016c00);f.step(b,0x80016a26);f.step(b,0x800169c3);f.step(b,0x800169c5);
 f.prepare(0x80016db3);c::Receipt out;CHECK(b.before(f.memory(),f.g.data(),c::before_pc,out)==c::Error::none);CHECK(out.event==c::Event::load_cancelled&&life.progress_generation()==1&&l::same_rng(before,life.rng()));CHECK(!b.active());
}
void negatives(const c::Source&s,const std::vector<std::uint8_t>&boot){
 l::Lifetime life;initialize(life,8);c::Bridge b(life,s);Fixture f(boot,2);
 f.prepare(0x80016a16);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
 f.prepare(0x80016db0);for(unsigned reg:{0u,16u,17u,28u,29u}){f.g[reg]^=1;reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});f.g[reg]^=1;}
 for(auto a:{0x10000u,0x69aacu,0x6c5a4u,0x11dc08u}){f.ram[a]^=1;reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});f.ram[a]^=1;}
 c::Receipt out;CHECK(b.before(f.memory(),f.g.data(),c::before_pc,out)==c::Error::none);
 reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});f.model_return(0x80016db0,0xf000);
 f.g[31]^=4;reject(b,life,f,[&](c::Receipt&o){return b.after(f.memory(),f.g.data(),c::after_pc,o);});f.g[31]^=4;CHECK(b.after(f.memory(),f.g.data(),c::after_pc,out)==c::Error::none);
 f.prepare(0x80016a16);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
 f.step(b,0x80016a0f,0x6006);f.prepare(0x80016a16);CHECK(b.before(f.memory(),f.g.data(),c::before_pc,out)==c::Error::none);f.model_return(0x80016a16,0xdead);
 reject(b,life,f,[&](c::Receipt&o){return b.after(f.memory(),f.g.data(),c::after_pc,o);});CHECK(b.active()&&b.view().replacement_possible&&!b.view().progress_replaced);
 f.g[2]=0x6004;CHECK(b.after(f.memory(),f.g.data(),c::after_pc,out)==c::Error::none);
 f.stack.resize(2);f.put(0x8013c0fd,0,1);f.prepare(0x80016db3);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});CHECK(b.view().progress_replaced);
 f.prepare(0x80010d04);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
 f.prepare(0x800169cc);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
 f.prepare(0x80016dbd);f.stack[0]^=4;f.sync();reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
}
void staged_and_stack(const c::Source&s,const std::vector<std::uint8_t>&boot){
 l::Lifetime life;initialize(life,9);c::Bridge b(life,s);Fixture f(boot,2);f.step(b,0x80016db0);
 f.stack.resize(32,0x80015000);f.prepare(0x80016dba);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
 f.stack.resize(2);f.prepare(0x80016e09);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
 f.stack.push_back(0x80016db3);f.step(b,0x80016a0f,0x6006);
 f.prepare(0x8001682c);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
 f.prepare(0x800169fe);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
 f.prepare(0x80016a16);c::Receipt out;CHECK(b.before(f.memory(),f.g.data(),c::before_pc,out)==c::Error::none);
}
void indexed_call_primitive(const c::Source&s,const std::vector<std::uint8_t>&boot){
 l::Lifetime life;initialize(life,9);c::Bridge b(life,s);Fixture f(boot);f.step(b,0x80016db0);
 // Synthetic VM-frame primitive, not a claim that this byte is reached by the
 // ordinary load script. It directly exercises original indexed-call semantics.
 const auto found=std::find(f.ram.begin()+0x10000,f.ram.begin()+0x18000,std::uint8_t(7));CHECK(found!=f.ram.begin()+0x18000);
 const auto pc=0x80000000u+static_cast<std::uint32_t>(found-f.ram.begin());f.prepare(pc);c::Receipt out;
 CHECK(b.before(f.memory(),f.g.data(),c::before_pc,out)==c::Error::none);f.model_return(pc,0xf000);
 const auto target=f.get(0x8013bf78);f.put(0x8013bf78,target+1);reject(b,life,f,[&](c::Receipt&o){return b.after(f.memory(),f.g.data(),c::after_pc,o);});f.put(0x8013bf78,target);
 f.stack.back()^=1;f.sync();reject(b,life,f,[&](c::Receipt&o){return b.after(f.memory(),f.g.data(),c::after_pc,o);});f.stack.back()^=1;f.sync();
 CHECK(b.after(f.memory(),f.g.data(),c::after_pc,out)==c::Error::none);f.step(b,0x80016e09);
 CHECK(b.active()&&life.phase()==l::Phase::card);
}
void stale_lease(const c::Source&s,const std::vector<std::uint8_t>&boot){
 l::Lifetime life;initialize(life,9);c::Bridge b(life,s);Fixture f(boot);f.step(b,0x80016db0);f.step(b,0x80016a0f,0x6006);
 CHECK(life.finish_card(b.view().ticket,false)==l::Error::none);l::CardTicket other;CHECK(life.begin_card(card_rng::CardOperation::save,other)==l::Error::none);
 f.prepare(0x80016a16);reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
 CHECK(b.acknowledge_cache_invalidation(b.view().operation)!=c::Error::none);
}
void unleased_merge(const c::Source&s,const std::vector<std::uint8_t>&boot){
 l::Lifetime life;initialize(life,9);c::Bridge b(life,s);Fixture f(boot);f.prepare(0x80016ed5);
 reject(b,life,f,[&](c::Receipt&o){return b.before(f.memory(),f.g.data(),c::before_pc,o);});
}
int main(int argc,char**argv){try{
 CHECK(argc==2);const auto boot=read(argv[1]);c::Source source;CHECK(c::authenticate(boot,source)==c::Error::none&&source.verified());auto changed=boot;changed[0]^=1;CHECK(c::authenticate(changed,source)!=c::Error::none&&source.verified());
 static_assert(!std::is_copy_constructible<c::Bridge>::value&&!std::is_move_constructible<c::Bridge>::value);
 success(source,boot);cancelled(source,boot,false);cancelled(source,boot,true);negatives(source,boot);staged_and_stack(source,boot);indexed_call_primitive(source,boot);stale_lease(source,boot);unleased_merge(source,boot);
 std::cout<<"PASS "<<checks<<" synthetic card bridge checks; no guest execution or card I/O\n";
 return 0;
}catch(const std::exception&e){std::cerr<<"FAIL "<<e.what()<<'\n';return 1;}}

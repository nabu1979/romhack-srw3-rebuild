// Private authored regression; no new license grant.
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wreturn-type"
// The included original main relies on the C++ main-only implicit return.
// It is renamed and never called here; only its frozen fixture helpers are reused.
#define main frozen_v7_regression_main
#include "../sfc-normal-attack-token-v7/test_action_token.cpp"
#undef main
#pragma GCC diagnostic pop
int main(int argc,char**argv){try{
 CHECK(argc==3);asset.resize(53889);std::cin.read(reinterpret_cast<char*>(asset.data()),asset.size());CHECK(std::cin.gcount()==53889);
 const auto count=input_u32();CHECK(count>=199&&count<5000);for(unsigned i=0;i<count;++i)source_cases.push_back({input_u32(),input_u32(),input_u32()});CHECK(std::cin.get()==std::char_traits<char>::eof());
 const auto rom=readfile(argv[1]),boot=readfile(argv[2]);a::Source source;CHECK(a::authenticate(boot,source)==a::Error::none);
 c::Source rng_source;CHECK(c::authenticate_source(rom,rng_source)==c::Error::none);Temp temp;b::Runtime runtime;unsigned calls=0;
 CHECK(runtime.start_once(temp.fd,rng_source,c::Policy::reserve_warmup_plus_one_v1,{&calls,nullptr,entropy}));CHECK(calls==1);
 auto& life=runtime.session();const auto rng=life.rng();const auto operation=life.operation_serial(),generation=life.progress_generation();
 // The actual frozen v7 implementation already relinquishes an unsupported
 // menu action before the original handler. Wait is mapped menu value 18.
 for(unsigned mark_mode:{0u,8u}){
  a::Recognizer token(life,source);Fixture f(boot);f.put(0x801870a0,mark_mode);move_prefix(f,token);
  f.step(token,0x80011832,0x5002);f.step(token,0x8001183b,0x6002);f.step(token,0x8001183e,0x6002);
  f.put(0x80152660,18);f.before(0x80011841);const auto before=f.ram;a::Receipt result;
  CHECK(token.view().move_route&&token.view().stage!=a::Stage::idle);
  CHECK(token.before(f.memory(),f.g.data(),a::before_pc,result)==a::Error::none);
  CHECK(result.event==a::Event::discarded&&result.reason==a::Reason::unsupported_path);
  CHECK(token.view().stage==a::Stage::idle&&!token.view().pending.active&&!token.view().move_route);
  CHECK(f.ram==before);CHECK(l::same_rng(rng,life.rng()));
  // Run the separately source-checked logical write in the synthetic fixture.
  f.outcome(0x80011841,0x6001);CHECK(f.get(0x8013c0fd)==19);
  CHECK(token.after(f.memory(),f.g.data(),a::after_pc,result)==a::Error::none&&result.event==a::Event::none);
  CHECK(token.view().stage==a::Stage::idle);
  // Unrelated Wait/turn/AI script cannot restore the discarded capability.
  for(auto pc:{0x80011263u,0x8001714eu,0x800173acu,0x80011e4fu}){
   f.before(pc);const auto unchanged=f.ram;
   CHECK(token.before(f.memory(),f.g.data(),a::before_pc,result)==a::Error::none);
   CHECK(token.view().stage==a::Stage::idle&&!token.view().pending.active&&result.event==a::Event::none);
   CHECK(f.ram==unchanged);CHECK(l::same_rng(rng,life.rng()));
  }
 }
 CHECK(life.operation_serial()==operation&&life.progress_generation()==generation);
 CHECK(life.phase()==l::Phase::idle&&life.publications()==0&&life.completed_battles()==0);
 std::cout<<"PASS "<<checks<<" synthetic Wait-revocation checks; unchanged frozen v7; no battle authority\n";
 return 0;
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

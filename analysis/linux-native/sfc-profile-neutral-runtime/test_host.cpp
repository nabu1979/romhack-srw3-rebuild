#include "host_contract.hpp"
#include <iostream>
#include <stdexcept>
#include <thread>
namespace n=srw3::profile_neutral;namespace l=srw3::profile_session;
unsigned checks=0;
#define CHECK(x) do{if(!(x))throw std::runtime_error("host check failed: " #x);++checks;}while(false)
template<class F>void reject(F f){bool caught=false;try{f();}catch(const std::exception&){caught=true;}CHECK(caught);}
int main(){try{
 l::RngState rng{};for(unsigned i=0;i<64;++i)rng.words[i]=static_cast<std::uint16_t>(i*7+11);
 const auto identity=n::digest_from_hex("e72ae7e3ab9b0c746ff791d1a32dc4546488262620af38ee3fd4c1a6fb632421");
 for(auto selection:{n::Selection::rifle_fixture_v3,n::Selection::gm_saber_initial_nonlethal_v1}){
  n::Host h;CHECK(!h.restore_allowed()&&!h.saber_begin());CHECK(!h.initialize_test_once(n::Selection::none,rng));
  CHECK(h.initialize_test_once(selection,rng));CHECK(h.restore_allowed());CHECK(!h.initialize_test_once(selection,rng));CHECK(l::same_rng(rng,h.lifetime().rng()));
  if(selection==n::Selection::rifle_fixture_v3){CHECK(!h.saber_request());}
  else{
   CHECK(!h.saber_admission_ready());CHECK(!h.saber_commit());CHECK(h.saber_request());CHECK(h.saber_begin());
   for(unsigned i=0;i<32;++i){auto bad=identity;bad[i]^=1;CHECK(!h.saber_applied(bad));CHECK(!h.saber_admission_ready());CHECK(h.saber_request());CHECK(h.saber_begin());}
   CHECK(h.saber_applied(identity));CHECK(!h.saber_admission_ready());CHECK(h.saber_commit());CHECK(h.saber_admission_ready());
  }
  CHECK(!h.mark_admitted());l::BattleTicket ticket;
  CHECK(h.lifetime().begin_battle(selection==n::Selection::rifle_fixture_v3?l::Profile::rifle_fixture_v3:l::Profile::gm_saber_initial_nonlethal_v1,rng,ticket)==l::Error::none);
  CHECK(h.mark_admitted());CHECK(!h.restore_allowed()&&!h.mark_admitted());l::CardTicket card;
  CHECK(h.lifetime().begin_card(srw3::card_rng::CardOperation::load,card)!=l::Error::none);
  auto next=rng;next.byte_pointer=2;CHECK(h.lifetime().publish_battle(ticket,rng,next)==l::Error::none);
  CHECK(h.lifetime().complete_battle(ticket,next)==l::Error::none);CHECK(!h.restore_allowed());
  for(auto operation:{srw3::card_rng::CardOperation::save,srw3::card_rng::CardOperation::load,srw3::card_rng::CardOperation::cancel}){
   const auto progress=h.lifetime().progress_generation();CHECK(h.lifetime().begin_card(operation,card)==l::Error::none);
   CHECK(!h.invalidation_already_acknowledged());CHECK(h.mark_invalidated());CHECK(h.invalidation_already_acknowledged());CHECK(h.mark_invalidated());
   const bool success=operation!=srw3::card_rng::CardOperation::cancel;
   CHECK(h.lifetime().finish_card(card,success)==l::Error::none);CHECK(l::same_rng(next,h.lifetime().rng()));CHECK(h.lifetime().boot_generation()==1&&h.lifetime().publications()==1&&h.lifetime().completed_battles()==1);
   CHECK(h.lifetime().progress_generation()==progress+(operation==srw3::card_rng::CardOperation::load?1u:0u));CHECK(!h.restore_allowed());
  }
 }
 // Even a pre-admission ordinary card operation makes these initial receipts
 // ineligible. It never starts a second Session or changes the ring.
 for(auto op:{srw3::card_rng::CardOperation::save,srw3::card_rng::CardOperation::load,srw3::card_rng::CardOperation::cancel}){
  n::Host h;CHECK(h.initialize_test_once(n::Selection::gm_saber_initial_nonlethal_v1,rng));CHECK(h.saber_request());CHECK(h.saber_begin());CHECK(h.saber_applied(identity));CHECK(h.saber_commit());
  l::CardTicket card;CHECK(h.lifetime().begin_card(op,card)==l::Error::none);CHECK(!h.saber_admission_ready());CHECK(h.mark_invalidated());CHECK(h.lifetime().finish_card(card,false)==l::Error::none);CHECK(!h.restore_allowed()&&!h.saber_admission_ready()&&l::same_rng(rng,h.lifetime().rng()));
 }
 CHECK(!n::CallbackScope::held_here());{
  n::CallbackScope a;CHECK(n::CallbackScope::held_here());reject([]{n::CallbackScope nested;});
  {n::InternalScope nested;CHECK(n::CallbackScope::held_here());}
  bool other_rejected=false;std::thread t([&]{try{n::InternalScope other;}catch(...){other_rejected=true;}});t.join();CHECK(other_rejected);
 }CHECK(!n::CallbackScope::held_here());{n::InternalScope a;CHECK(n::CallbackScope::held_here());}CHECK(!n::CallbackScope::held_here());
 reject([]{n::digest_from_hex("bad");});std::cout<<"PASS "<<checks<<" synthetic host/receipt/exclusion checks; no game or input files\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

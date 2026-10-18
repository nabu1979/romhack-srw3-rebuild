#include "profile_session.hpp"
#include <iostream>
#include <stdexcept>
#include <type_traits>
using namespace srw3::profile_session;
using srw3::card_rng::CardOperation;
static unsigned checks=0;
void check(bool x){if(!x)throw std::runtime_error("check "+std::to_string(checks));++checks;}
struct Before {
 Phase phase;RngState ring;std::uint64_t boot,progress,epoch,serial,published,completed;
 explicit Before(const Lifetime& l):phase(l.phase()),ring(l.rng()),boot(l.boot_generation()),progress(l.progress_generation()),epoch(l.encounter_epoch()),serial(l.operation_serial()),published(l.publications()),completed(l.completed_battles()){}
 bool same(const Lifetime& l)const{return phase==l.phase()&&same_rng(ring,l.rng())&&boot==l.boot_generation()&&progress==l.progress_generation()&&epoch==l.encounter_epoch()&&serial==l.operation_serial()&&published==l.publications()&&completed==l.completed_battles();}
};
int main(){try{
 static_assert(!std::is_copy_constructible<Lifetime>::value&&!std::is_move_constructible<Lifetime>::value);
 RngState ring{};for(unsigned i=0;i<64;++i)ring.words[i]=static_cast<std::uint16_t>(777+13*i);
 Lifetime life,other;CardTicket card;BattleTicket battle;Before untouched(life);
 check(life.begin_card(CardOperation::load,card)==Error::phase);check(life.begin_battle(Profile::rifle_fixture_v3,ring,battle)==Error::phase);check(untouched.same(life));
 auto bad=ring;bad.byte_pointer=1;check(life.initialize_test_once(TestBootstrap::explicit_ring_once_v1,bad)==Error::rng);check(untouched.same(life));
 check(life.initialize_test_once(TestBootstrap::explicit_ring_once_v1,ring)==Error::none);check(other.initialize_test_once(TestBootstrap::explicit_ring_once_v1,ring)==Error::none);
 Before boot(life);check(life.initialize_test_once(TestBootstrap::explicit_ring_once_v1,ring)==Error::bootstrap);check(boot.same(life));
 check(life.begin_battle(Profile::unknown,ring,battle)==Error::profile);check(boot.same(life));
 BattleTicket previous;CardTicket previous_card;
 for(unsigned n=0;n<128;++n){
  const auto before=life.rng();const Before idle(life);BattleTicket out=previous;
  auto wrong=before;wrong.words[33]^=1;check(life.begin_battle(Profile::rifle_fixture_v3,wrong,out)==Error::rng);check(equal(out,previous)&&idle.same(life));
  check(life.begin_battle(Profile::rifle_fixture_v3,before,battle)==Error::none);const Before admitted(life);
  check(life.begin_card(CardOperation::load,card)==Error::phase);check(life.begin_battle(Profile::rifle_fixture_v3,before,out)==Error::phase);
  check(life.check_battle(previous,before,false)!=Error::none);check(other.check_battle(battle,before,false)!=Error::none);check(life.complete_battle(battle,before)==Error::publication);check(admitted.same(life));
  auto candidate=before;candidate.words[n%64]^=0x1234;candidate.byte_pointer=(candidate.byte_pointer+2)&126;
  auto invalid=candidate;invalid.byte_pointer=127;check(life.publish_battle(battle,before,invalid)==Error::rng);check(admitted.same(life));
  check(life.publish_battle(battle,before,candidate)==Error::none);const Before published(life);
  check(life.publish_battle(battle,before,candidate)==Error::publication);check(life.complete_battle(battle,before)==Error::rng);check(published.same(life));
  check(life.complete_battle(battle,candidate)==Error::none);check(life.phase()==Phase::idle);check(life.publications()==n+1&&life.completed_battles()==n+1);previous=battle;
  const auto saved=life.rng();const auto generation=life.progress_generation();
  check(life.begin_card(CardOperation::load,card)==Error::none);const Before leased(life);auto keep=card;
  check(life.begin_card(CardOperation::save,card)==Error::phase);check(equal(card,keep));check(life.begin_battle(Profile::rifle_fixture_v3,saved,out)==Error::phase);
  check(life.finish_card(previous_card,true)==Error::token);check(other.finish_card(card,true)!=Error::none);check(leased.same(life));
  check(life.finish_card(card,n%2==0)==Error::none);check(same_rng(saved,life.rng()));check(life.progress_generation()==generation+(n%2==0?1:0));previous_card=card;
 }
 for(auto op:{CardOperation::save,CardOperation::cancel,CardOperation::load,CardOperation::import,CardOperation::rebind,CardOperation::new_campaign})for(bool success:{false,true}){
  auto r=life.rng();auto g=life.progress_generation();check(life.begin_card(op,card)==Error::none);check(life.finish_card(card,success)==Error::none);
  check(same_rng(r,life.rng()));check(life.progress_generation()==g+(success&&op!=CardOperation::save&&op!=CardOperation::cancel?1:0));
 }
 Before final(life);check(life.begin_card(static_cast<CardOperation>(999),card)==Error::operation);check(final.same(life));
 std::cout<<"checks="<<checks<<" pure_shared_lifetime=true guest_execution=false\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

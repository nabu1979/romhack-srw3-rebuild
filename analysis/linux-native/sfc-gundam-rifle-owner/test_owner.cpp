#include "test_support.hpp"
#include <iostream>
namespace owner_test {extern int synthetic_outcome;}
using namespace owner_test;
template<class F> void rejects(const o::Owner& original,F f){auto copy=original;const auto phase=copy.phase();const auto rng=copy.rng();check(f(copy)!=o::Error::none);check(copy.phase()==phase&&same_rng(copy.rng(),rng));}
int main(){try{
    for(const int outcome:{0,1})for(const unsigned ammo:{1u,10u}){
        synthetic_outcome=outcome;Fixture f;f.facts.current_ammo=ammo;f.admission.at.raw.ammo[0][0]=static_cast<std::uint8_t>(ammo);
        const auto old=f.owner.rng();check(f.begin()==o::Error::none);check(same_rng(old,f.owner.rng()));
        rejects(f.owner,[&](auto&x){return x.barrier(f.token,f.barrier());});
        for(unsigned i=0;i<9;++i){auto e=f.ev(0);switch(i){case 0:e.direction=1;break;case 1:e.other=0;break;case 2:++e.frame.sp;break;case 3:++e.frame.ra;break;case 4:++e.saved_caller_ra;break;case 5:++e.robot_argument;break;case 6:e.at.moment.generation++;break;case 7:e.at.moment.capture=f.moment.capture;break;default:e.at.raw.ammo[0][0]++;}
            rejects(f.owner,[&](auto&x){return x.evasion(f.token,e);});}
        f.to_publication();check(f.published.result_address==0x8013c110u&&f.published.s2_damage==(outcome?725u:0u));
        check(!same_rng(old,f.owner.rng()));
        rejects(f.owner,[&](auto&x){return x.barrier(f.token,f.barrier());}); // B1 forbidden
        {o::Owner next{};o::Publication out{1,2,3};check(f.owner.prepare_publication(f.token,f.pub(),next,out)!=o::Error::none);check(next.phase()==o::Phase::absent&&out.result_address==1&&out.flags==2&&out.s2_damage==3);}
        check(f.owner.evasion(f.token,f.ev(1))==o::Error::none);
        for(unsigned i=0;i<8;++i){auto p=f.producer();switch(i){case 0:p.records.secondary_flags=2;break;case 1:p.records.secondary_damage=1;break;case 2:p.records.secondary_display=1;break;case 3:p.costs.en1a[2]=1;break;case 4:p.frame.saved[8]++;break;case 5:p.vm.depth=6;break;case 6:p.records.primary_damage++;break;default:p.at.native_contract_verified=false;}
            rejects(f.owner,[&](auto&x){return x.producer_finish(f.token,p);});}
        check(f.owner.producer_finish(f.token,f.producer())==o::Error::none);
        for(unsigned i=0;i<7;++i){auto c=f.entry();switch(i){case 0:c.vm.depth=7;break;case 1:c.vm.stack[1]=0x800173b1;break;case 2:c.records.primary_display=1;break;case 3:c.records.secondary_flags=1;break;case 4:c.costs.en16[0]=1;break;case 5:c.at.raw.hp[1]--;break;default:c.table_base++;}
            rejects(f.owner,[&](auto&x){return x.commit_enter(f.token,c);});}
        check(f.owner.commit_enter(f.token,f.entry())==o::Error::none);
        rejects(f.owner,[&](auto&x){return x.commit_enter(f.token,f.entry());});
        for(unsigned i=0;i<12;++i){auto t=f.tail();switch(i){case 0:t.at.raw.hp[0]--;break;case 1:t.at.raw.hp[1]++;break;case 2:t.at.raw.en[0]--;break;case 3:t.at.raw.en[1]--;break;case 4:t.at.raw.ammo[0][0]++;break;case 5:t.at.raw.ammo[0][17]--;break;case 6:t.at.raw.ammo[1][0]--;break;case 7:t.at.raw.morale[0]++;break;case 8:t.at.raw.morale[1]++;break;case 9:t.at.raw.map_flags[1]&=~0x20000000u;break;case 10:t.frame.v0=0;break;default:t.records.secondary_damage=1;}
            rejects(f.owner,[&](auto&x){return x.commit_finish(f.token,t);});}
        check(f.owner.commit_finish(f.token,f.tail())==o::Error::none);
        rejects(f.owner,[&](auto&x){return x.commit_finish(f.token,f.tail());});
        rejects(f.owner,[&](auto&x){return x.cleanup(f.token,f.cleanup(2));});
        for(unsigned n=0;n<3;++n){auto c=f.cleanup(n);auto bad=c;bad.fixed_pair_identity_and_alive_verified=false;
            rejects(f.owner,[&](auto&x){return x.cleanup(f.token,bad);});check(f.owner.cleanup(f.token,c)==o::Error::none);}
        check(f.owner.phase()==o::Phase::terminal&&!f.owner.runtime_ready());check(f.begin()!=o::Error::none);
    }
    synthetic_outcome=2;{Fixture f;const auto old=f.owner.rng();check(f.begin()==o::Error::lethal);check(f.owner.phase()==o::Phase::idle&&same_rng(old,f.owner.rng()));}
    synthetic_outcome=1;
    for(unsigned i=0;i<13;++i){Fixture f;switch(i){case 0:f.admission.vm.depth=6;break;case 1:f.admission.vm.stack[0]=0x800173b1;break;case 2:f.admission.retained.primary_flags=0x8000;break;case 3:f.admission.retained.secondary_flags=0x8000;break;case 4:f.admission.direct_single_pilot_graph_closed=false;break;case 5:f.admission.neutral_modifiers_and_response_verified=false;break;case 6:f.admission.at.raw.map_flags[0]|=4;break;case 7:f.admission.at.raw.map_flags[1]|=0x10000000;break;case 8:f.admission.at.raw.hp[1]--;break;case 9:f.admission.at.moment.generation++;break;case 10:f.admission.frame.sp=0xffffffff;break;case 11:f.admission.frame.v0=0;break;default:f.admission.at.immutable_identity={};}
        const auto old=f.owner.rng();check(f.begin()!=o::Error::none);check(f.owner.phase()==o::Phase::idle&&same_rng(old,f.owner.rng()));}
    {Fixture f;f.admission.at.raw.map_flags={0x20000010,0x20000008};check(f.begin()==o::Error::none);f.to_publication();f.to_commit();f.finish();}
    {Fixture f;check(f.begin()==o::Error::none);auto e=f.ev(0);o::Token empty;rejects(f.owner,[&](auto&x){return x.evasion(empty,e);});f.owner.invalidate();check(f.owner.evasion(f.token,e)!=o::Error::none);check(f.owner.phase()==o::Phase::invalidated);}
    // Publication rejects preserve both caller outputs and original authority.
    {Fixture f;check(f.begin()==o::Error::none);check(f.owner.evasion(f.token,f.ev(0))==o::Error::none);check(f.owner.barrier(f.token,f.barrier())==o::Error::none);
     for(unsigned i=0;i<8;++i){auto p=f.pub();switch(i){case 0:p.direction=1;break;case 1:p.other=0;break;case 2:p.result=0x8013c108;break;case 3:p.prefix_flags=1;break;case 4:p.costs.special1b[2]=1;break;case 5:p.support_word=0;break;case 6:p.saved_ra++;break;default:p.at.source_prepared_consistent=false;}
        o::Owner next{};o::Publication out{4,5,6};check(f.owner.prepare_publication(f.token,p,next,out)!=o::Error::none);check(next.phase()==o::Phase::absent&&out.result_address==4&&out.flags==5&&out.s2_damage==6&&f.owner.phase()==o::Phase::barrier0);}}
    std::cout<<"synthetic_checks="<<checks<<" runtime_ready=false fake_arithmetic=true\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

#include "test_support.hpp"
#include "../sfc-fixed-exchange/sha256.hpp"
#include <fstream>
#include <iterator>
#include <iostream>
using namespace owner_test;
std::vector<std::uint8_t> read(const char* p){std::ifstream f(p,std::ios::binary);if(!f)throw std::runtime_error("input");return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){if(argc!=3)return 2;try{
    const auto rom=read(argv[1]),boot=read(argv[2]);const auto rh=fixed_exchange::sha256(rom),bh=fixed_exchange::sha256(boot);
    check(rh=="1edfef0c416d3b9a104bef28a9dd68448401808e933542b4634e7c8946c69b34");
    check(bh=="2c8fb04e5229702a09d02b81001faf8eea4740c92dd006723672187bda3a6319");
    unsigned accepted=0;
    for(unsigned seed=0;seed<8;++seed){
        Fixture f(seed);const auto initial=f.owner.rng();auto expected_rng=initial;o::arithmetic::Output expected{};
        check(o::arithmetic::evaluate_declared(rom,boot,f.request,f.facts,f.moment,f.declarations,expected_rng,expected)==o::arithmetic::Error::none);
        check(expected.core.damage_core==725&&expected.core.hit_core==124);
        const auto result=f.begin(rom,boot);check(same_rng(f.owner.rng(),initial));
        if(expected.packet.primary.arithmetic.lethal){check(result==o::Error::lethal&&f.owner.phase()==o::Phase::idle);continue;}
        ++accepted;check(result==o::Error::none);f.to_publication();
        check(f.published.flags==expected.packet.primary.ps1_flags&&f.published.s2_damage==expected.packet.primary.arithmetic.damage_result);
        check(same_rng(f.owner.rng(),expected_rng));f.to_commit();f.finish();
        check(same_rng(f.owner.rng(),expected_rng));
    }
    check(accepted>0);
    {Fixture f;auto bad=boot;bad[0]^=1;const auto old=f.owner.rng();check(f.begin(rom,bad)==o::Error::source);check(f.owner.phase()==o::Phase::idle&&same_rng(f.owner.rng(),old));}
    {Fixture f;f.declarations={};check(f.begin(rom,boot)==o::Error::source&&f.owner.phase()==o::Phase::idle);}
    check(fixed_exchange::sha256(rom)==rh&&fixed_exchange::sha256(boot)==bh);
    check(fixed_exchange::sha256(read(argv[1]))==rh&&fixed_exchange::sha256(read(argv[2]))==bh);
    std::cout<<"private_checks="<<checks<<" inputs_unchanged=true runtime_ready=false declared_host_facts_only=true\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

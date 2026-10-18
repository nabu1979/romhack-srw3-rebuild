#include "gundam_rifle_arithmetic.hpp"
#include "../sfc-gundam-rifle-source/test_support.hpp"
#include <fstream>
#include <iterator>
#include <iostream>
#include <stdexcept>
namespace g=srw3::gundam_rifle_arithmetic;
namespace t=test_support;
unsigned checks=0;
void check(bool v){++checks;if(!v)throw std::runtime_error("check failed");}
std::vector<std::uint8_t> read(const char* p){std::ifstream f(p,std::ios::binary);if(!f)throw std::runtime_error("input");return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){if(argc!=3)return 2;try{
 const auto rom=read(argv[1]),boot=read(argv[2]);const auto req=t::request();const auto facts=t::facts();const auto moment=t::moment();const g::ResolutionDeclarations declarations{true,true};
 for(unsigned seed=0;seed<8;++seed){srw3::sfc_resolution::RngState rng{};for(unsigned i=0;i<64;++i)rng.words[i]=static_cast<std::uint16_t>(seed*991+i*17);const auto old=rng;g::Output o{};
 check(g::evaluate_declared(rom,boot,req,facts,moment,declarations,rng,o)==g::Error::none);
 if(seed==0)std::cout<<"declared_core_damage="<<o.core.damage_core<<" declared_core_hit="<<o.core.hit_core<<"\n";
 check(!o.runtime_ready&&!o.packet.runtime_ready&&o.packet.secondary_draws==0&&o.packet.secondary_damage==0&&o.packet.secondary_ps1_flags==0);
 check(o.packet.primary.arithmetic.damage_result<=facts.enemy.hp&&o.packet.primary.resolution.draw_count>=1&&o.packet.primary.resolution.draw_count<=2);
 auto expected=old;for(unsigned i=0;i<o.packet.primary.resolution.draw_count;++i){srw3::sfc_resolution::RngDraw d{};check(srw3::sfc_resolution::step_rng(expected,d)==srw3::sfc_resolution::Error::none);}
 check(rng.words==expected.words&&rng.byte_pointer==expected.byte_pointer);
 const auto saved=rng;const auto result=o.packet.primary.ps1_flags;
 for(const auto missing:{g::ResolutionDeclarations{},g::ResolutionDeclarations{true,false},g::ResolutionDeclarations{false,true}}){
 check(g::evaluate_declared(rom,boot,req,facts,moment,missing,rng,o)==g::Error::unresolved_modifier);
 check(rng.words==saved.words&&rng.byte_pointer==saved.byte_pointer&&o.packet.primary.ps1_flags==result);
 }auto bad=facts;bad.enemy_role_continuity=g::source::RoleContinuity::changed;
 check(g::evaluate_declared(rom,boot,req,bad,moment,declarations,rng,o)==g::Error::qualification);
 check(rng.words==saved.words&&rng.byte_pointer==saved.byte_pointer&&o.packet.primary.ps1_flags==result);
 }
 std::cout<<"checks="<<checks<<" runtime_ready=false\n";
}catch(const std::exception&e){std::cerr<<e.what()<<'\n';return 1;}}

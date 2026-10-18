// SPDX-License-Identifier: MIT
// Read-only pilot3 verification at documented offsets. ROM is never embedded.
#include "sfc_growth_input.hpp"
#include <fstream>
#include <iterator>
#include <vector>
#include <iostream>
#include <array>
using namespace srw3;
int main(int argc,char**argv){
 if(argc!=2)return 2;
 std::ifstream f(argv[1],std::ios::binary);std::vector<unsigned char>b((std::istreambuf_iterator<char>(f)),{});
 if(b.size()!=1572864)return 3;
 auto u16=[&](size_t o){return unsigned(b.at(o))|(unsigned(b.at(o+1))<<8);};
 size_t p=0x20000+(u16(0x20006)&0x7fff);
 if(p!=0x20182 || u16(p+0xb)!=0x3289)return 4;
 auto stream=[&](unsigned group,unsigned pattern){size_t o=0x20000+(u16(0x22ab7+2*(group*8+pattern))&0x7fff);if(o+50>b.size())throw 1;return sfc_growth_input::PackedGrowthSpan{b.data()+o,50};};
 sfc_growth_input::NeutralGrowthInput in{};in.profile=sfc_growth_input::Profile::observed_neutral_sfc_growth;
 in.raw_pilot={b[p+0xf],b[p+0xd],b[p+0xe],b[p+0x10],b[p+0xa]};in.raw_sp=b[p+0x11];
 in.growth={stream(2,2),stream(0,3),stream(1,1),stream(3,1),stream(4,1)};
 const std::array<unsigned,3> levels{1,2,8};const std::array<std::array<unsigned,6>,3> expected{{{{18,36,59,62,200,72}},{{21,38,61,63,200,74}},{{34,47,77,73,200,86}}}};
 unsigned checks=0;
 for(unsigned k=0;k<levels.size();++k){in.displayed_level=levels[k];sfc_growth_input::GrownPilotValues out{};
  if(sfc_growth_input::build_grown_pilot(in,out)!=sfc_growth_input::GrowthError::none)return 5;
  std::array<unsigned,6> got{out.pilot.attack,out.pilot.piloting,out.pilot.accuracy,out.pilot.reaction,out.pilot.intuition,out.sp};
  if(got!=expected[k])return 6;
  ++checks;
  std::cout<<"level="<<levels[k]<<" attack="<<got[0]<<" piloting="<<got[1]<<" accuracy="<<got[2]<<" reaction="<<got[3]<<" intuition="<<got[4]<<" sp="<<got[5]<<"\n";
 }
 std::cout<<"PASS "<<checks<<" documented original-ROM pilot3 growth vectors; no game integration\n";
}

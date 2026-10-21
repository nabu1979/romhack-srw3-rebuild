// Private authored prototype. No new third-party license grant.
#include "hit_metadata_lease.h"
#include <fstream>
#include <vector>
#include <iterator>
#include <cstdio>
#include <cstdlib>
using srw3::map_presentation::HitMetadataLease;
static void ck(bool v){if(!v)std::abort();}
static std::vector<unsigned char> read(const char* p){
 std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};
}
int main(int argc,char**argv){
 ck(argc==4);auto ram=read(argv[1]),cache=read(argv[2]),pixels=read(argv[3]);const auto original=ram;
 auto begin=[&](HitMetadataLease& l){return l.begin(ram.data(),ram.size(),cache.data(),cache.size(),pixels.data(),pixels.size());};
 HitMetadataLease l;ck(begin(l)&&l.active()&&l.unchanged());ck(!begin(l));
 ck(l.restore()&&!l.active()&&ram==original);
 for(unsigned p:{0u,159u,160u,671u,672u,1183u,1184u,1695u}){
  pixels[p]^=1;HitMetadataLease bad;ck(!begin(bad)&&ram==original);pixels[p]^=1;
 }
 for(unsigned i=0;i<56;++i){cache[0x740e + i]^=1;HitMetadataLease bad;ck(!begin(bad)&&ram==original);cache[0x740e + i]^=1;}
 ck(begin(l));ram[0x18e42a]^=1;ck(!l.unchanged()&&!l.restore());ram[0x18e42a]^=1;ck(l.restore()&&ram==original);
 std::puts("PASS hit metadata lease; exact 4 rectangles, refusal and whole-RAM restoration");
}

// Synthetic host lease test using private authenticated source fixtures.
#include "combined_metadata_lease.h"
#include <fstream>
#include <iterator>
#include <vector>
#include <cstdio>
#include <cstdlib>
static void ck(bool v){if(!v)std::abort();}
static std::vector<unsigned char> read(const char*p){std::ifstream f(p,std::ios::binary);return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){
 ck(argc==5);auto ram=read(argv[1]),cache=read(argv[2]),glyph=read(argv[3]),hit=read(argv[4]);const auto original=ram;
 using srw3::map_presentation::CombinedMetadataLease;
 auto begin=[&](CombinedMetadataLease&l,bool h){return l.begin(ram.data(),ram.size(),cache.data(),cache.size(),glyph.data(),glyph.size(),h,hit.data(),hit.size());};
 for(bool h:{false,true}){CombinedMetadataLease l;ck(begin(l,h)&&l.active()&&l.unchanged());ck(!begin(l,h));ck(l.restore()&&!l.active()&&ram==original);}
 for(unsigned i:{0u,159u,160u,671u,672u,1183u,1184u,1695u}){hit[i]^=1;CombinedMetadataLease l;ck(!begin(l,true)&&!l.active()&&ram==original);hit[i]^=1;}
 cache[0x740e]^=1;{CombinedMetadataLease l;ck(!begin(l,true)&&!l.active()&&ram==original);ck(begin(l,false));ck(l.restore()&&ram==original);}cache[0x740e]^=1;
 for(unsigned a:{0x18e42au,0x18ee02u,0x18d4dcu}){CombinedMetadataLease l;ck(begin(l,true));ram[a]^=1;const auto changed=ram;ck(!l.unchanged()&&!l.restore()&&ram==changed);ram[a]^=1;ck(l.restore()&&ram==original);}
 std::puts("PASS combined palette/digit/hit lease: rollback, atomic corruption refusal, exact RAM restoration");
}

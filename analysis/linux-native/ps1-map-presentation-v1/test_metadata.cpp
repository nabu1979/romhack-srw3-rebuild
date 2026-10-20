// Private authored tests. No new third-party license grant.
#include "metadata_lease.h"
#include <vector>
#include <fstream>
#include <cassert>
#include <cstdio>
std::vector<unsigned char> load(const char* p){std::ifstream f(p,std::ios::binary);assert(f);return {std::istreambuf_iterator<char>(f),{}};}
int main(int argc,char**argv){assert(argc==4);auto ram=load(argv[1]),cache=load(argv[2]),pixels=load(argv[3]);const auto original=ram;
 using srw3::map_presentation::MetadataLease;
 MetadataLease l;assert(l.begin(ram.data(),ram.size(),cache.data(),cache.size(),pixels.data(),pixels.size()));assert(l.unchanged());
 assert(!l.begin(ram.data(),ram.size(),cache.data(),cache.size(),pixels.data(),pixels.size()));
 ram[0x18ee02]^=1;assert(!l.unchanged());assert(!l.restore());ram[0x18ee02]^=1;
 assert(l.restore());assert(ram==original);assert(!l.restore());
 for(unsigned kind=0;kind<5;++kind){auto r=ram,c=cache,p=pixels;switch(kind){case 0:c[0x7de6]^=1;break;case 1:c[0x64c0]^=1;break;case 2:p[0]^=1;break;case 3:r[0x153430]^=1;break;case 4:r[0x155801]|=0x20;break;}const auto before=r;MetadataLease reject;assert(!reject.begin(r.data(),r.size(),c.data(),c.size(),p.data(),p.size()));assert(r==before);}
 puts("PASS metadata lease admission, corruption refusal, exact RAM restore; private fixture only");
}

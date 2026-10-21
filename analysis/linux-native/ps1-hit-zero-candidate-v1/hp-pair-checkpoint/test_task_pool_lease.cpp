#include "task_pool_lease.h"
#include <vector>
#include <cstdio>
#include <cstdlib>
using namespace srw3::map_presentation;
void ck(bool b,const char*s){if(!b){std::fprintf(stderr,"FAIL %s\n",s);std::exit(1);}}
// Independent instruction-ordered translation of original EE90 stores/masks.
TaskPoolLease::Row original(TaskPoolLease::Row r){
 auto put=[&](unsigned a,unsigned v,unsigned n){for(unsigned i=0;i<n;++i)r[a+i]=v>>(8*i);};
 unsigned f=0;for(unsigned i=0;i<4;++i)f|=unsigned(r[i])<<(8*i);
 put(29,0,1);put(31,0,1);put(4,0,2);put(6,0,2);put(16,0,4);put(20,0,4);
 for(unsigned i: {24,25,27})put(i,0,1);
 for(unsigned i:{32,34,36,38})put(i,0,2);
 put(26,0,1);put(8,0,2);put(10,0,2);
 for(unsigned mask:{0xfffffffeu,0xfffffffdu,0xfffffffbu,0xfffffff7u,0xffffffefu,0xffffffdfu,0xffffff3fu,0xfffffeffu,0xfffffbffu,0xffff07ffu})f&=mask;
 put(0,f,4);unsigned low=r[0]|unsigned(r[1])<<8;put(12,256,2);put(14,256,2);put(0,low,4);return r;
}
int main(){
 for(unsigned pattern=0;pattern<256;++pattern){TaskPoolLease::Row r;for(unsigned i=0;i<40;++i)r[i]=pattern+i*37;ck(TaskPoolLease::reset(r)==original(r),"all-byte-pattern reset equivalence");}
 for(unsigned f=0;f<65536;++f){TaskPoolLease::Row r;r.fill(117);r[0]=f;r[1]=f>>8;r[2]=f^0xa5;r[3]=(f>>8)^0x5a;auto a=TaskPoolLease::reset(r);ck(a==original(r),"all-flags reset equivalence");ck(a[28]==117&&a[30]==117&&a[31]==0,"preserved fields and clip reset");}
 for(unsigned value=0;value<256;++value){TaskPoolLease::Row r{};r=original(r);r[25]=value;ck(TaskPoolLease::retired(r)==(value<=1),"exact FF retirement byte25 domain");}
 for(unsigned j=0;j<40;++j){if(j==1||j==25||j==28||j==30)continue;TaskPoolLease::Row r{};r=original(r);r[25]=1;r[j]^=8;ck(!TaskPoolLease::retired(r),"FF other-byte corruption rejected");}
 constexpr auto off=TaskPoolLease::address-0x80000000;std::vector<unsigned char> base(0x200000,0xa4);
 for(unsigned i=0;i<64;++i)base[off+40*i]&=~1u;
 {auto r=base;TaskPoolLease l;ck(l.begin(r.data(),r.size(),1),"begin");ck(r[off-1]==base[off-1]&&r[off+2560]==base[off+2560],"outside canaries");for(unsigned i=0;i<64;++i)ck(l.observe(i,false),"reset stable");ck(l.restore(r.data(),r.size(),1)&&r==base,"exact full restoration");}
 for(unsigned byte=0;byte<40;++byte){auto r=base;TaskPoolLease l;ck(l.begin(r.data(),r.size(),1),"mutation begin");r[off+byte]^=2;auto changed=r;ck(!l.observe(0,false)&&!l.restore(r.data(),r.size(),1)&&r==changed,"foreign inactive mutation no restore");}
 {auto r=base;TaskPoolLease l;ck(l.begin(r.data(),r.size(),1),"owner begin");r[off]|=1;ck(l.observe(0,true),"owned active");ck(!l.restore(r.data(),r.size(),1),"live no restore");TaskPoolLease::Row row;std::memcpy(row.data(),r.data()+off,40);row=original(row);row[25]=1;std::memcpy(r.data()+off,row.data(),40);ck(l.observe(0,false),"retirement freeze");ck(l.restore(r.data(),r.size(),1)&&r==base,"owned restored");}
 {auto r=base;TaskPoolLease l;ck(l.begin(r.data(),r.size(),1),"epoch begin");auto changed=r;ck(!l.restore(r.data(),r.size(),2)&&r==changed,"epoch no restore");auto other=r;ck(!l.restore(other.data(),other.size(),1)&&other==changed,"owner no restore");}
 {auto r=base;r[off]|=1;auto old=r;TaskPoolLease l;ck(!l.begin(r.data(),r.size(),1)&&r==old,"foreign active admission no writes");}
 {auto r=base;TaskPoolLease l;ck(l.begin(r.data(),r.size(),1),"unused25 begin");r[off+25]=1;auto changed=r;ck(!l.observe(0,false)&&!l.restore(r.data(),r.size(),1)&&r==changed,"unowned zero-to-one25 rejected");}
 for(unsigned value:{0u,2u}){auto r=base;TaskPoolLease l;ck(l.begin(r.data(),r.size(),1),"frozen25 begin");r[off]|=1;ck(l.observe(0,true),"frozen25 own");TaskPoolLease::Row row;std::memcpy(row.data(),r.data()+off,40);row=original(row);row[25]=1;std::memcpy(r.data()+off,row.data(),40);ck(l.observe(0,false),"freezeFF25");r[off+25]=value;auto changed=r;ck(!l.observe(0,false)&&!l.restore(r.data(),r.size(),1)&&r==changed,"frozen25 transition rejected");}
 ck(TaskPoolLease::overlaps(TaskPoolLease::address,1)&&TaskPoolLease::overlaps(TaskPoolLease::address-1,2)&&!TaskPoolLease::overlaps(TaskPoolLease::address-1,1)&&!TaskPoolLease::overlaps(TaskPoolLease::address+2560,1),"alias edges");
 std::puts("task pool exact reset65536 flags +256 patterns, ownership/restoration tests OK");
}

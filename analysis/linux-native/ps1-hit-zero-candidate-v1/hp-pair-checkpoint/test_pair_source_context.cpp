#include "pair_source_context.h"
#include <vector>
#include <fstream>
#include <iterator>
#include <cstdio>
#include <cstdlib>
using namespace srw3::map_presentation;
static void ck(bool v,const char* why){if(!v){std::fprintf(stderr,"FAIL %s\n",why);std::abort();}}
static void put(std::vector<unsigned char>&r,unsigned a,unsigned v,unsigned n=4){for(unsigned i=0;i<n;++i)r[a-0x80000000+i]=v>>(8*i);}
int main(int argc,char**argv){
 ck(argc==2,"private original-calculated input required");std::ifstream f(argv[1],std::ios::binary);std::vector<unsigned char> base((std::istreambuf_iterator<char>(f)),{});ck(base.size()==0x200000,"RAMsize");
 auto r=base;PairSourceContext c;
 ck(c.capture(r.data(),r.size(),7,9,11),"actual zero input accepted");ck(c.admit(false).profile==Profile::unsupported,"zero requires readiness");ck(c.admit(true).zero_mask==1&&c.admit(true).sides==2,"zero profile");ck(c.matches(r.data(),r.size(),7,9,11),"captured same identity");ck(r==base,"capture read only");
 ck(!c.matches(r.data(),r.size(),8,9,11)&&!c.matches(r.data(),r.size(),7,10,11)&&!c.matches(r.data(),r.size(),7,9,12),"all identity counters bound");
 auto copied=r;ck(!c.matches(copied.data(),copied.size(),7,9,11),"different RAM owner");
 ck(!c.capture(nullptr,r.size(),7,9,11)&&!c.active(),"null invalidates");
 for(unsigned which=0;which<3;++which){ck(!c.capture(r.data(),r.size(),which==0?0:7,which==1?0:9,which==2?0:11),"empty receipt");}
 ck(!c.capture(r.data(),r.size()-1,7,9,11),"bad RAM length");
 r=base;put(r,0x8013c112,1,2);put(r,0x8019af4a,11,2);ck(c.capture(r.data(),r.size(),7,9,11)&&c.admit(false).profile==Profile::pair&&c.admit(false).zero_mask==0,"positive control");
 unsigned rejected=0;
 auto reject=[&](unsigned a,unsigned value,unsigned n=1){r=base;put(r,a,value,n);auto before=r;ck(!c.capture(r.data(),r.size(),7,9,11),"perturbed input rejected");ck(r==before&&!c.active(),"rejection no writes or stale context");++rejected;};
 // Every byte of all new source pins must reject before and during the lease.
 const unsigned spans[][2]={{0x80021458,4},{0x80021804,4},{0x80021684,4},{0x80025654,66},{0x80023df4,62},{0x8002bd58,4},{0x8002cae8,4},{0x8002c5a4,4},{0x80030baa,17},{0x8002f549,17}};
 for(auto&s:spans)for(unsigned i=0;i<s[1];++i){r=base;ck(c.capture(r.data(),r.size(),7,9,11),"capture before pin corruption");r[s[0]+i-0x80000000]^=1;ck(!c.matches(r.data(),r.size(),7,9,11),"source change during lease");reject(s[0]+i,base[s[0]+i-0x80000000]^1);}
 for(unsigned a:{0x8013c110u,0x8013c108u})for(unsigned flag=0;flag<512;++flag)if(flag!=3)reject(a,flag,2);
 for(unsigned a:{0x8013c0acu,0x8013c0adu})for(unsigned slot=0;slot<256;++slot)if(slot!=(a==0x8013c0ac?1u:0u))reject(a,slot);
 for(unsigned ptr:{0u,0x7fffffffu,0x8019a219u,0x801fffffu,0xffffffffu})reject(0x8013bd28,ptr,4);
 for(unsigned ptr:{0u,0x8019ac29u,0xffffffffu})reject(0x8013bd34,ptr,4);
 reject(0x8013bffc,58);reject(0x8013bffd,1);reject(0x8013bffc,74);reject(0x8013bffd,255);
 // Actual source has actors1/58, raw indices3/26. Reverse direction is not this pair.
 r=base;put(r,0x8013bffc,58,1);put(r,0x8013bffd,1,1);ck(!c.capture(r.data(),r.size(),7,9,11),"reversed pair rejected");
 reject(0x8019a228+2,26);reject(0x8019a5b8+2,3);reject(0x8019a228+2,74);
 reject(0x8019a228+8,0);reject(0x8019a5b8+8,0);reject(0x8019a228+4,4,4);reject(0x8019a5b8+4,4,4);
 reject(0x8019ac82,235,2);reject(0x8019af34,139,2);
 reject(0x8019af4a,0,2);reject(0x8019ac98,0,2);
 reject(0x8013c112,10,2);reject(0x8013c112,65535,2);reject(0x8013c10a,0,2);reject(0x8013c10a,1500,2);reject(0x8013c10a,65535,2);
 // Snapshot checks do not normalize away results, actor flags, raw HP, or other row bytes.
 for(auto s:std::vector<std::array<unsigned,2>>{{0x8019a228,16},{0x8019a5b8,16},{0x8019ac82,30},{0x8019af34,30},{0x8013c108,16}})for(unsigned i=0;i<s[1];++i){r=base;ck(c.capture(r.data(),r.size(),7,9,11),"capture snapshot");r[s[0]+i-0x80000000]^=1;ck(!c.matches(r.data(),r.size(),7,9,11),"snapshot modification detected");}
 // A captured new profile cannot turn into an old profile before display.
 r=base;ck(c.capture(r.data(),r.size(),7,9,11),"capture before old-profile swap");
 put(r,0x8013c0ad,2,1);put(r,0x8013c108,2,2);put(r,0x8013c112,1,2);
 ck(!c.matches(r.data(),r.size(),7,9,11),"old-profile-shaped change rejects before display");
 ResultProfile old{{1,2},{3,2},{1,448},{10,1500}};ck(admit_profile(old).profile==Profile::pair,"old profile alone would accept; context guard mandatory");
 c.reset();ck(!c.active()&&c.admit(true).profile==Profile::unsupported,"reset cannot authorize");
 std::printf("PASS source identity pair: %u capture rejects, all pins/snapshots/identity invariants; zero and positive controls\n",rejected);
}

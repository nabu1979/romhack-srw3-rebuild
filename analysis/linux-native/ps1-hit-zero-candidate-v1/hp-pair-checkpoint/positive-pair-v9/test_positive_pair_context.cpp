#include "positive_pair_source_context.h"
#include <vector>
#include <fstream>
#include <iterator>
#include <cstdio>
#include <cstdlib>
using namespace srw3::map_presentation;
static unsigned checks;
static void ck(bool v,const char*s){++checks;if(!v){std::fprintf(stderr,"FAIL %s\n",s);std::abort();}}
static void put(std::vector<unsigned char>&r,unsigned a,unsigned v,unsigned n=4){for(unsigned i=0;i<n;++i)r[a-0x80000000+i]=v>>(8*i);}
int main(int argc,char**argv){
 ck(argc==2,"private original-calculated RAM required");std::ifstream in(argv[1],std::ios::binary);std::vector<unsigned char> base((std::istreambuf_iterator<char>(in)),{});ck(base.size()==0x200000,"RAM length");auto r=base;
 OrdinaryPositivePairSourceContext c;auto cap=[&]{return c.capture(r.data(),r.size(),7,9,11);};
 ck(cap()&&c.active(),"actual positive pair admitted");ck(c.admit().profile==Profile::pair&&c.admit().sides==2&&c.admit().zero_mask==0,"positive numeric two sides only");ck(c.matches(r.data(),r.size(),7,9,11)&&r==base,"capture readonly");
 auto other=r;ck(!c.matches(other.data(),other.size(),7,9,11),"RAM owner");
 ck(!c.capture(nullptr,r.size(),7,9,11),"null");ck(!c.capture(r.data(),r.size()-1,7,9,11),"length");
 for(unsigned k=0;k<3;++k){ck(cap(),"before receipt change");ck(!c.matches(r.data(),r.size(),k==0?8:7,k==1?10:9,k==2?12:11),"identity mismatch");ck(!c.capture(r.data(),r.size(),k==0?0:7,k==1?0:9,k==2?0:11)&&!c.active(),"zero identity");}
 const unsigned ar[]={0x8019a218+63*16,0x8019a218+8*16},rr[]={0x8019ac28+21*30,0x8019ac28+10*30};
 auto reject=[&](unsigned a,unsigned v,unsigned n=1){r=base;put(r,a,v,n);auto before=r;ck(!cap()&&!c.active(),"rejected capture");ck(r==before,"reject readonly");};
 for(unsigned side=0;side<2;++side){
  r=base;const unsigned f=side?0x8013c108:0x8013c110;
  for(unsigned v=0;v<65536;++v){put(r,f,v,2);ck(cap()==(v==3),"exact flag set");}put(r,f,3,2);ck(r==base,"flags restored");
  for(unsigned v=0;v<256;++v)if(v!=1)reject(0x8013c0ac+side,v);
  reject(ar[side],255);reject(ar[side]+2,74);reject(ar[side]+2,255);reject(ar[side]+8,0);reject(ar[side]+4,4,4);reject(ar[side]+4,0x10000000,4);reject(rr[side],999,2);reject(rr[side]+22,0,2);
  const unsigned damage=side?0x8013c10a:0x8013c112,hp=rr[1-side]+22;
  for(unsigned v:{0u,65535u})reject(damage,v,2);
  r=base;put(r,damage,1,2);put(r,hp,2,2);ck(cap(),"minimal positive nonfatal");put(r,hp,1,2);ck(!cap(),"equal HP lethal excluded");put(r,hp,0,2);ck(!cap(),"zero HP excluded");
  r=base;put(r,hp,65535,2);put(r,damage,65534,2);ck(cap(),"upper nonfatal boundary");put(r,damage,65535,2);ck(!cap(),"upper fatal boundary");
  for(unsigned a=0;a<256;++a){r=base;put(r,0x8013bffc+side,a,1);const unsigned otheractor=side?63:8;
   if(a<74&&a!=otheractor){std::memcpy(r.data()+0x19a218+16*a,base.data()+ar[side]-0x80000000,16);if(a!=(side?8u:63u))put(r,ar[side],255,1);ck(cap(),"bounded actor relocation host only");}else ck(!cap(),"actor bounds or alias");}
  for(unsigned raw=0;raw<256;++raw){r=base;put(r,ar[side]+2,raw,1);const unsigned otherraw=side?21:10;
   if(raw<74&&raw!=otherraw){std::memcpy(r.data()+0x19ac28+30*raw,base.data()+rr[side]-0x80000000,30);for(unsigned a=0;a<74;++a)if(a!=63&&a!=8&&r[0x19a218+16*a+2]==raw)put(r,0x8019a218+16*a,255,1);ck(cap(),"bounded raw relocation host only");}else ck(!cap(),"raw bounds or alias");}
 }
 for(unsigned selected:{21u,10u}){r=base;ck(cap(),"before foreign alias");put(r,0x8019a218+65*16+2,selected,1);ck(!c.matches(r.data(),r.size(),7,9,11)&&!cap(),"third-party raw alias entry and active reject");put(r,0x8019a218+65*16+4,0x10000000,4);ck(!cap(),"withdrawn alias still rejects");put(r,0x8019a218+65*16,255,1);ck(cap(),"absent row ignored");}
 r=base;ck(cap(),"before unrelated mutation");r[0x19a218+65*16+3]^=2;ck(c.matches(r.data(),r.size(),7,9,11),"unrelated row not frozen");
 const unsigned spans[][2]={{0x80021458,4},{0x800217dc,4},{0x800217a8,4},{0x800253dc,58},{0x80025096,62},{0x8002bd58,4},{0x8002ca40,4},{0x800308e0,17},{0x8002c998,4},{0x80030616,17}};
 for(auto&s:spans)for(unsigned i=0;i<s[1];++i){r=base;ck(cap(),"before source mutation");r[s[0]+i-0x80000000]^=1;ck(!c.matches(r.data(),r.size(),7,9,11)&&!cap(),"source changes reject");}
 for(auto s:std::vector<std::array<unsigned,2>>{{ar[0],16},{ar[1],16},{rr[0],30},{rr[1],30},{0x8013c108,16}})for(unsigned i=0;i<s[1];++i){r=base;ck(cap(),"before selected snapshot mutation");r[s[0]+i-0x80000000]^=1;ck(!c.matches(r.data(),r.size(),7,9,11),"all selected bytes protected");}
 r=base;ck(cap(),"before legacy profile swap");put(r,0x8013c0ad,2,1);put(r,0x8013c108,2,2);ck(!c.matches(r.data(),r.size(),7,9,11),"legacy profile cannot bypass active context");
 const SlotSourceSpec spec{211,1,0x0b0f,783,0x800217a8,0x80025096,62,0x8002c998,0x80030616,17,"e6acf48be2619831e06f5f0f869f539006190ca5e618bece2301b824d2f21a41","6fc716f72c527760f146c916d0dcca2e6283930c197e35fd8146823156f09acb"};
 r=base;ck(bounded_slot_source(r.data(),r.size(),211,1,spec),"resolver exact source");ck(!bounded_slot_source(r.data(),r.size(),224,1,spec)&&!bounded_slot_source(r.data(),r.size(),211,2,spec),"no arbitrary unit or slot");
 for(unsigned k=0;k<10;++k){auto bad=spec;switch(k){case 0:bad.unit_entry=0;break;case 1:bad.unit_record=0x801fffff;break;case 2:bad.unit_bytes=0;break;case 3:bad.weapon_entry=0xffffffff;break;case 4:bad.weapon_record=0x7fffffff;break;case 5:bad.weapon_bytes=0;break;case 6:bad.slot=0xffffffff;break;case 7:bad.encoded^=0x800;break;case 8:bad.weapon=784;break;case 9:bad.unit_sha=nullptr;break;}ck(!bounded_slot_source(r.data(),r.size(),211,bad.slot,bad),"malformed rule closed");}
 ck(!bounded_slot_source(nullptr,r.size(),211,1,spec),"resolver null");c.reset();ck(!c.active()&&c.admit().profile==Profile::unsupported,"reset closed");r=base;ck(cap()&&r==base,"final RAM unchanged");
 std::printf("PASS ordinary positive pair context %u checks; original calculated input, finite resolver, no guest writes\n",checks);
}

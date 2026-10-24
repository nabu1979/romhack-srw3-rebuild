#include "lethal_defense_source_context.h"
#include <vector>
#include <fstream>
#include <iterator>
#include <cstdio>
#include <cstdlib>
using namespace srw3::map_presentation;
static unsigned checks;
static void ck(bool v,const char* s){++checks;if(!v){std::fprintf(stderr,"FAIL %s\n",s);std::abort();}}
static void put(std::vector<unsigned char>&r,unsigned a,unsigned v,unsigned n=4){for(unsigned i=0;i<n;++i)r[a-0x80000000+i]=v>>(8*i);}
int main(int argc,char**argv){
 ck(argc==4,"actual calculated private RAM required");std::ifstream f(argv[1],std::ios::binary);std::vector<unsigned char>base((std::istreambuf_iterator<char>(f)),{});ck(base.size()==0x200000,"RAM size");
 std::ifstream f2(argv[2],std::ios::binary);std::vector<unsigned char> second((std::istreambuf_iterator<char>(f2)),{});ck(second.size()==0x200000,"second actual RAM size");
 auto r=base;WithdrawalBoundLethalDefenseContext c;
 auto cap=[&](){return c.capture(r.data(),r.size(),7,9,11,13,15);};
 ck(cap(),"actual lethal defense input accepted");ck(c.active()&&c.admit().profile==Profile::lethal&&c.admit().sides==1&&!c.admit().zero_mask,"single lethal no zero");ck(c.matches(r.data(),r.size(),7,9,11),"matches");ck(r==base,"capture has no writes");
 auto copy=r;ck(!c.matches(copy.data(),copy.size(),7,9,11),"owner mismatch");
 for(unsigned k=0;k<3;++k){ck(!c.matches(r.data(),r.size(),k==0?8:7,k==1?10:9,k==2?12:11),"identity mismatch");ck(!c.capture(r.data(),r.size(),k==0?0:7,k==1?0:9,k==2?0:11,13,15)&&!c.active(),"zero receipt");}
 ck(!c.capture(nullptr,r.size(),7,9,11,13,15)&&!c.active(),"null");ck(!c.capture(r.data(),r.size()-1,7,9,11,13,15),"RAM length");
 auto reject=[&](unsigned a,unsigned v,unsigned n=1){r=base;put(r,a,v,n);auto b=r;ck(!cap()&&!c.active(),"wrong capture rejected");ck(r==b,"reject read only");};
 const unsigned pins[][2]={{0x80192a1d,10},{0x80192a35,10},{0x80021458,4},{0x800217dc,4},{0x800217a8,4},{0x800253dc,58},{0x80025096,62},{0x8002bd58,4},{0x8002ca40,4},{0x800308e0,17}};
 for(auto&s:pins)for(unsigned i=0;i<s[1];++i){r=base;ck(cap(),"capture before pin mutation");r[s[0]+i-0x80000000]^=1;ck(!c.matches(r.data(),r.size(),7,9,11),"pin mutation during lease");reject(s[0]+i,base[s[0]+i-0x80000000]^1);}
 // In-place finite flag sweep; no repeated 2MiB copies.
 r=base;
 for(unsigned fl=0;fl<65536;++fl){put(r,0x8013c110,fl,2);ck(cap()==(fl==0x2b),"exact primary flags");put(r,0x8013c110,0x2b,2);put(r,0x8013c108,fl,2);ck(cap()==(fl==0),"exact counter flags");put(r,0x8013c108,0,2);}
 ck(r==base,"flag sweep restored");
 for(unsigned a=0;a<256;++a){if(a!=1)reject(0x8013c0ac,a);if(a!=0xfc)reject(0x8013c0ad,a);if(a>=74||a==7)reject(0x8013bffc,a);if(a!=7&&a!=8)reject(0x8013bffd,a);}
 for(unsigned p:{0u,0x7fffffffu,0x8019a219u,0x801fffffu,0xffffffffu})reject(0x8013bd28,p,4);
 for(unsigned p:{0u,0x8019ac29u,0xffffffffu})reject(0x8013bd34,p,4);
 const unsigned a0=0x8019a218+16*63,a1=0x8019a218+16*7,r0=0x8019ac28+30*21,r1=0x8019ac28+30*9;
 reject(a0+2,9);reject(a1+2,21);reject(a0+2,74);reject(a1+2,255);reject(a0+8,0);reject(a1+8,0);
 for(unsigned a:{a0,a1}){reject(a+4,4,4);reject(a+4,0x10000000,4);reject(a,0xff);}
 reject(r0,225,2);reject(r1,212,2);reject(r0+22,0,2);reject(r1+22,0,2);reject(r1+22,13,2);reject(r1+22,11,2);
 for(unsigned d:{0u,1u,11u,13u,65535u})reject(0x8013c112,d,2);
 for(unsigned d:{1u,12u,65535u})reject(0x8013c10a,d,2);
 // Host-only positive boundary proves equality predicate, not actual game outcomes.
 for(unsigned hp:{1u,65535u}){r=base;put(r,r1+22,hp,2);put(r,0x8013c112,hp,2);ck(cap()&&c.admit().sides==1,"nonzero exact HP boundary");}
 for(auto s:std::vector<std::array<unsigned,2>>{{a0,16},{a1,16},{r0,30},{r1,30},{0x8013c108,16}})for(unsigned i=0;i<s[1];++i){r=base;ck(cap(),"capture before snapshot mutation");r[s[0]+i-0x80000000]^=1;ck(!c.matches(r.data(),r.size(),7,9,11),"all snapshot bytes fixed");}
 r=base;ck(cap(),"capture before old-profile swap");put(r,0x8013c110,0x23,2);put(r,0x8013c112,1,2);ck(!c.matches(r.data(),r.size(),7,9,11),"old profile swap cannot bypass context");
 ResultProfile old{{1,0xfc},{0x23,0},{1,0},{12,800}};ck(admit_profile(old).profile==Profile::guard,"old guard preserved");old.flags[0]=0x2b;old.damage[0]=12;ck(admit_profile(old).profile==Profile::unsupported,"global classifier remains closed");
 // Actual alternate attacker input; same victim/source/semantic outcome.
 r=second;ck(cap(),"actual actor62 source accepted");ck(c.matches(r.data(),r.size(),7,9,11),"second matches");ck(r==second,"second capture readonly");
 // Both selected raw mappings must remain unique even after capture.
 for(unsigned selected:{21u,9u}){
  r=base;put(r,0x8019a218+16*65+2,selected,1);ck(!cap()&&!c.active(),"third-party alias at capture");
  r=base;ck(cap(),"before third-party alias");put(r,0x8019a218+16*65+2,selected,1);ck(!c.matches(r.data(),r.size(),7,9,11),"third-party alias during lease");
  put(r,0x8019a218+16*65+4,0x10000000,4);ck(!c.matches(r.data(),r.size(),7,9,11),"withdrawn third-party alias still rejected");
  put(r,0x8019a218+16*65,0xff,1);ck(c.matches(r.data(),r.size(),7,9,11),"absent third-party ignored");
  put(r,0x8019a218+16*65,3,1);ck(!c.matches(r.data(),r.size(),7,9,11),"absent to present alias rejected");
 }
 r=base;ck(cap(),"before unrelated mutation");r[0x19a218+16*65+3]^=2;ck(c.matches(r.data(),r.size(),7,9,11),"unrelated row bytes not frozen");
 r=base;ck(cap(),"before unrelated alias");put(r,0x8019a218+16*65+2,20,1);ck(c.matches(r.data(),r.size(),7,9,11),"unrelated rows alias not globally forbidden");
 // Host-only actor relocation tests the bounded index, not runtime coverage.
 for(unsigned a=0;a<256;++a){r=base;put(r,0x8013bffc,a,1);
  if(a<74&&a!=7){std::memcpy(r.data()+0x19a218+16*a,base.data()+a0-0x80000000,16);if(a!=63)put(r,a0,0xff,1);ck(cap(),"bounded actor relocation");}
  else ck(!cap()&&!c.active(),"actor out of bounded range or victim alias");
 }
 for(unsigned raw=0;raw<256;++raw){r=base;put(r,a0+2,raw,1);
  if(raw<74&&raw!=9){std::memcpy(r.data()+0x19ac28+30*raw,base.data()+r0-0x80000000,30);
   for(unsigned a=0;a<74;++a)if(a!=63&&a!=7&&r[0x19a218+16*a+2]==raw)put(r,0x8019a218+16*a,0xff,1);
   ck(cap(),"bounded raw relocation");
  }else ck(!cap()&&!c.active(),"raw out of bound or victim alias");
 }
 // Proof is scoped to the same observed finite tuple and owner receipt.
 r=base;ck(cap(),"before withdrawal proof tests");
 srw3::native_binding::CompletedWithdrawal good{true,0x80192a1e,7,13,15,9,11};
 ck(c.matches_withdrawal(good),"matching completed withdrawal proof");
 for(unsigned field=0;field<7;++field){auto bad=good;switch(field){case 0:bad.valid=false;break;case 1:bad.site_operand=0x80192a36;break;case 2:++bad.timeline_epoch;break;case 3:++bad.timeline_root;break;case 4:++bad.token_serial;break;case 5:++bad.confirmed_count;break;case 6:++bad.calculation_count;break;}ck(!c.matches_withdrawal(bad),"wrong withdrawal field rejected");}
 auto getter=good;getter.site_operand=0x801929e2;ck(!c.matches_withdrawal(getter),"getter outside numeric tuples");
 for(unsigned j=0;j<12;++j){r=base;ck(cap(),"before pilot mutation");r[0x19a6b8+9*12+j]^=1;ck(!c.matches(r.data(),r.size(),7,9,11),"selected pilot snapshot immutable");}
 // Distinct raw rows still cannot alias the selected victim's pilot.
 for(unsigned mode=0;mode<2;++mode){r=base;ck(cap(),"before pilot alias");
  if(mode==0)put(r,0x8019ac28+30*19+16,9,1);else put(r,0x8019a6b8+12*19,170,2);
  ck(!c.matches(r.data(),r.size(),7,9,11),"pilot alias during lease rejects");ck(!cap()&&!c.active(),"pilot alias at capture rejects");
 }
 reject(0x8013bd38,0,4);reject(r1+16,10);reject(0x8019a6b8+9*12,164,2);
 r=base;ck(!c.capture(r.data(),r.size(),7,9,11,0,15),"zero root rejected");ck(!c.capture(r.data(),r.size(),7,9,11,13,0),"zero token rejected");
 std::ifstream f3(argv[3],std::ios::binary);std::vector<unsigned char> gm((std::istreambuf_iterator<char>(f3)),{});ck(gm.size()==0x200000,"GM actual RAM size");r=gm;ck(cap(),"actual second victim tuple");auto gmproof=good;gmproof.site_operand=0x80192a36;ck(c.matches_withdrawal(gmproof)&&!c.matches_withdrawal(good),"GM proof cannot use Hayato receipt");ck(r==gm,"GM read only");
 c.reset();ck(!c.matches_withdrawal(gmproof),"reset invalidates proof consumption");ck(!c.active()&&c.admit().profile==Profile::unsupported,"reset closed");r=base;ck(cap(),"reusable after reset");ck(r==base,"whole RAM unchanged");
 std::printf("PASS withdrawal-bound lethal defense context %u checks: actual input, source pins, exact identity, fail closed, read only\n",checks);
}

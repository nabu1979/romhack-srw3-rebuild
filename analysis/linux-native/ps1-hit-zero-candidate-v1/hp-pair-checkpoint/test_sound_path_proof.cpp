#include "sound_path_proof.h"
#include <vector>
#include <array>
#include <fstream>
#include <cstdio>
#include <cstdlib>
using srw3::map_presentation::SoundPathProof;
static void ck(bool x){if(!x)std::abort();}
static void put(std::vector<unsigned char>&r,unsigned a,unsigned v,unsigned n=4){for(unsigned i=0;i<n;++i)r[a-0x80000000+i]=v>>(8*i);}
struct Trial{
 std::vector<unsigned char> r;SoundPathProof p;std::array<std::uint32_t,32>g{};
 Trial(const std::vector<unsigned char>&src):r(src){
  put(r,0x80156a14,0,2);put(r,0x80156a10,57,1);put(r,0x8015664c,0x801ac4e8);put(r,0x80156a2c,0,2);
  for(unsigned i=0;i<4;++i){put(r,0x80156a1c+2*i,i?0xffff:1,2);put(r,0x80156a24+2*i,i?4+i:1,2);}
  put(r,0x8015ce5c,0x8015be28);put(r,0x8015be3c,1,1);
  g[29]=0x801fffc0;g[31]=0x80069af4;g[18]=0;g[19]=g[20]=g[16]=0x801564b0;g[21]=15;g[22]=0xffff;g[23]=60;g[30]=124;
  put(r,g[29]+60,0x80069af4);put(r,g[29]+16,124,2);
 }
 bool start(){return p.begin(r.data(),r.size(),3,1,1,g[29]+64);}
 bool at(unsigned pc){return p.observe(r.data(),r.size(),3,1,1,g.data(),pc);}
 void query(unsigned result){ck(at(0x80056e98));g[31]=0x80056ea4;g[2]=result;put(r,0x8015be3c,result,1);ck(at(0x80056ea4));}
 void cleanup(){ck(at(0x80056e40));g[31]=0x80056e50;ck(at(0x80056e50));g[31]=0x80056e5c;ck(at(0x80056e5c));put(r,0x8015ce5c,0);g[31]=0x80056e68;ck(at(0x80056e68));put(r,0x80156a1c,0xffff,2);}
 void select(unsigned i){g[3]=g[17]=i;g[16]=0x801564b0+2*i;ck(at(0x80056ec8));g[16]=i;ck(at(0x80056f0c));}
 bool finish(unsigned i){put(r,0x80156a1c+2*i,15,2);put(r,0x80156a24+2*i,9,2);return p.complete(r.data(),r.size(),3,1,1,0x80200000,1);}
};
int main(int argc,char**argv){ck(argc==2);std::ifstream f(argv[1],std::ios::binary);std::vector<unsigned char> src((std::istreambuf_iterator<char>(f)),{});ck(src.size()==0x200000);
 for(unsigned ended:{0u,1u}){Trial t(src);ck(SoundPathProof::ready(t.r.data(),t.r.size()));auto b=t.r;ck(t.start()&&t.r==b);ck(!t.start());t.query(ended?0:1);if(ended)t.cleanup();t.select(ended?0:1);ck(t.finish(ended?0:1));ck(!t.finish(ended?0:1));}
 unsigned failures=0;
 for(unsigned reg:{16u,17u,18u,19u,20u,21u,22u,23u,29u,30u,31u}){Trial t(src);ck(t.start());t.g[reg]^=1;ck(!t.at(0x80056e98));++failures;}
 for(unsigned pc:{0x80056ea4u,0x80056e40u,0x80056e50u,0x80056e5cu,0x80056e68u,0x80056ec8u,0x80056ed4u,0x80056f0cu,0u}){Trial t(src);ck(t.start());ck(!t.at(pc));++failures;}
 for(unsigned pc:{0x80056e98u,0x80056ea4u,0x80056e40u,0x80056e50u,0x80056e5cu,0x80056e68u,0x80056ec8u,0x80056ed4u,0x80056f0cu}){Trial t(src);ck(t.start());t.g[29]-=64;ck(!t.at(pc));++failures;}
 for(unsigned a:{0x80056db8u,0x800f1e2cu,0x80156a10u,0x80156a14u,0x8015664cu,0x80156a1cu,0x80156a1eu,0x80156a24u,0x80156a2cu,0x8015ce5cu}){Trial t(src);t.r[a-0x80000000]^=1;ck(!SoundPathProof::ready(t.r.data(),t.r.size()));ck(!t.start());++failures;}
 for(unsigned which=0;which<4;++which){Trial t(src);ck(t.start());ck(!t.p.observe(t.r.data(),t.r.size(),which==0?4:3,which==1?2:1,which==2?2:1,t.g.data(),0x80056ed4));++failures;}
 {Trial t(src);ck(t.start());auto copy=t.r;ck(!t.p.observe(copy.data(),copy.size(),3,1,1,t.g.data(),0x80056e98));}
 {Trial t(src);ck(t.start());ck(t.at(0x80056e98));ck(!t.at(0x80056e98));} // actual duplicated execution, not budget yield
 {Trial t(src);ck(t.start());t.query(0);put(t.r,0x8015be3c,1,1);ck(!t.at(0x80056e40));}
 {Trial t(src);ck(t.start());t.query(0);ck(t.at(0x80056e40));put(t.r,0x8015be3c,1,1);t.g[31]=0x80056e50;ck(!t.at(0x80056e50));}
 {Trial t(src);ck(t.start());t.query(1);ck(!t.at(0x80056e40));}
 for(unsigned i:{2u,3u,4u}){Trial t(src);ck(t.start());t.query(1);t.g[17]=t.g[3]=i;t.g[16]=0x801564b0+2*i;ck(!t.at(0x80056ec8));}
 for(unsigned a:{0x80156a1cu,0x80156a20u,0x80156a24u,0x80156a28u,0x80156a2eu}){Trial t(src);ck(t.start());t.query(1);t.select(1);t.r[a-0x80000000]^=1;ck(!t.finish(1));}
 {Trial t(src);ck(t.start());t.query(1);t.select(1);put(t.r,0x8015be3c,0,1);ck(t.finish(1));} // natural completion is allowed
 for(unsigned pc:{0x80056ea4u,0x80056e40u,0x80056e50u,0x80056e5cu,0x80056e68u,0x80056ec8u,0x80056f0cu}){
  for(unsigned reg:{16u,17u,18u,19u,20u,21u,22u,23u,29u,30u,31u}){
   Trial t(src);ck(t.start());
   if(pc==0x80056ea4){ck(t.at(0x80056e98));t.g[31]=pc;t.g[2]=0;put(t.r,0x8015be3c,0,1);}
   else {
    t.query(0);
    if(pc!=0x80056e40){ck(t.at(0x80056e40));t.g[31]=0x80056e50;}
    if(pc!=0x80056e40&&pc!=0x80056e50){ck(t.at(0x80056e50));t.g[31]=0x80056e5c;}
    if(pc==0x80056e68||pc==0x80056ec8||pc==0x80056f0c){ck(t.at(0x80056e5c));t.g[31]=0x80056e68;}
    if(pc==0x80056ec8||pc==0x80056f0c){ck(t.at(0x80056e68));put(t.r,0x80156a1c,0xffff,2);t.g[3]=0;}
    if(pc==0x80056f0c){ck(t.at(0x80056ec8));t.g[16]=0;}
   }
   t.g[reg]^=1;ck(!t.at(pc));++failures;
  }
 }
 for(unsigned a=0x80056db8;a<0x80056fc4;++a){Trial t(src);ck(t.start());t.r[a-0x80000000]^=1;ck(!t.at(0x80056e98));++failures;}
 for(unsigned a=0x800f1e2c;a<0x800f1e6c;++a){Trial t(src);ck(t.start());t.r[a-0x80000000]^=1;ck(!t.at(0x80056e98));++failures;}
 {Trial t(src);ck(t.start());ck(!t.p.observe(t.r.data(),t.r.size(),4,1,1,t.g.data(),0x80056e98));}
 {Trial t(src);ck(t.start());ck(!t.p.observe(t.r.data(),t.r.size(),3,2,1,t.g.data(),0x80056e98));}
 {Trial t(src);ck(t.start());ck(!t.p.observe(t.r.data(),t.r.size(),3,1,2,t.g.data(),0x80056e98));}
 std::printf("PASS sound allocator scoped path, natural completion and %u rejection groups; no guest writes by proof\n",failures);
}

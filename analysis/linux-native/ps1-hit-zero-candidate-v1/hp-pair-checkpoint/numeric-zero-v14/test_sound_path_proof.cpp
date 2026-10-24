#include "sound_path_proof.h"
#include <vector>
#include <fstream>
#include <cstdio>
#include <cstdlib>
using srw3::map_presentation::SoundPathProof;
static unsigned checks;
#define CK(x) do {++checks;if(!(x)){std::fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#x);std::abort();}}while(0)
static void put(std::vector<unsigned char>&r,unsigned a,unsigned v,unsigned n=4){for(unsigned i=0;i<n;++i)r[a-0x80000000+i]=v>>(8*i);}
struct Trial {
 std::vector<unsigned char> r;SoundPathProof p;std::array<std::uint32_t,32>g{};unsigned bitmap=0xffffffe0u;
 Trial(const std::vector<unsigned char>&src,unsigned occupied=2):r(src){
  put(r,0x80156a14,0,2);put(r,0x80156a10,57,1);put(r,0x8015664c,0x801ac4e8);put(r,0x80156a2c,0,2);
  put(r,0x8015d6d8,5,2);put(r,0x8015d724,1,2);
  for(unsigned h=0;h<5;++h){put(r,0x8015ce58+4*h,0x8015bd78+0xb0*h);put(r,0x8015bd8c+0xb0*h,1,1);}
  for(unsigned i=0;i<4;++i){put(r,0x80156a1c+2*i,i<occupied?(i?15:1):0xffff,2);put(r,0x80156a24+2*i,i,2);if(i<occupied)bitmap|=1u<<i;}
  put(r,0x801576a0,bitmap);g[29]=0x801fffc0;g[31]=0x80069af4;g[19]=g[20]=g[16]=0x801564b0;g[21]=15;g[22]=0xffff;g[23]=60;g[30]=124;put(r,g[29]+60,g[31]);put(r,g[29]+16,124,2);
 }
 bool start(){auto before=r;bool ok=p.begin(r.data(),r.size(),3,1,1,0x80200000);CK(before==r);return ok;}
 bool at(unsigned pc){auto before=r;bool ok=p.observe(r.data(),r.size(),3,1,1,g.data(),pc);CK(before==r);return ok;}
 void index(unsigned i){g[17]=i;g[16]=0x801564b0+2*i;g[3]=i;}
 void query(unsigned i,unsigned result){index(i);CK(at(0x80056e98));g[31]=0x80056ea4;g[2]=result;put(r,0x8015bd8c+0xb0*i,result,1);CK(at(0x80056ea4));}
 void cleanup(unsigned i){CK(at(0x80056e40));g[31]=0x80056e50;CK(at(0x80056e50));g[31]=0x80056e5c;CK(at(0x80056e5c));bitmap&=~(1u<<i);put(r,0x801576a0,bitmap);g[31]=0x80056e68;CK(at(0x80056e68));put(r,0x80156a1c+2*i,0xffff,2);}
 void select(unsigned i){index(i);CK(at(0x80056ec8));g[16]=i;CK(at(0x80056f0c));}
 bool finish(unsigned i,unsigned h){put(r,0x80156a1c+2*i,15,2);put(r,0x80156a24+2*i,h,2);bitmap|=1u<<h;put(r,0x801576a0,bitmap);auto before=r;bool ok=p.complete(r.data(),r.size(),3,1,1,0x80200000,1);CK(before==r);return ok;}
};
int main(int argc,char**argv){CK(argc==2);std::ifstream f(argv[1],std::ios::binary);std::vector<unsigned char>src((std::istreambuf_iterator<char>(f)),{});CK(src.size()==0x200000);
 // Every first-free index including active SE1 + SE15 -> free2.
 for(unsigned count=0;count<4;++count){Trial t(src,count);CK(SoundPathProof::ready(t.r.data(),t.r.size()));CK(t.start());for(unsigned i=0;i<count;++i)t.query(i,1);t.select(count);CK(t.finish(count,count));CK(t.p.selected()==count);CK(!t.p.active());}
 // Natural cleanup at each reachable occupied index, then original rescan from0.
 for(unsigned dead=0;dead<3;++dead){Trial t(src,3);CK(t.start());for(unsigned i=0;i<dead;++i)t.query(i,1);t.query(dead,0);t.cleanup(dead);for(unsigned i=0;i<dead;++i)t.query(i,1);t.select(dead);CK(t.finish(dead,dead));}
 {Trial t(src,4);CK(!SoundPathProof::ready(t.r.data(),t.r.size()));CK(!t.start());}
 {Trial t(src);CK(t.start());CK(!t.at(0x80056ed4));}
 {Trial t(src);CK(t.start());t.query(0,1);t.index(2);CK(!t.at(0x80056ec8));CK(!t.at(0x80056e98));}
 {Trial t(src);CK(t.start());t.query(0,0);put(t.r,0x8015bd8c,1,1);CK(!t.at(0x80056e40));}
 {Trial t(src);CK(t.start());t.query(0,0);CK(t.at(0x80056e40));put(t.r,0x8015bd8c,1,1);t.g[31]=0x80056e50;CK(!t.at(0x80056e50));}
 {Trial t(src);CK(t.start());t.g[29]-=64;CK(!t.at(0x80056e98));}
 {Trial t(src);CK(t.start());auto copy=t.r;CK(!t.p.observe(copy.data(),copy.size(),3,1,1,t.g.data(),0x80056e98));}
 for(unsigned which=0;which<3;++which){Trial t(src);CK(t.start());CK(!t.p.observe(t.r.data(),t.r.size(),which==0?4:3,which==1?2:1,which==2?2:1,t.g.data(),0x80056e98));}
 for(unsigned a:{0x8015ce58u,0x8015ce68u,0x8015d6d8u,0x8015d724u,0x801576a0u,0x800f1e6cu,0x8005511cu}){Trial t(src);t.r[a-0x80000000]^=1;CK(!t.start());}
 {Trial t(src);put(t.r,0x80156a26,0,2);CK(!t.start());} //duplicate handle
 {Trial t(src);put(t.r,0x80156a24,5,2);CK(!t.start());}
 {Trial t(src);put(t.r,0x8015bd8c,2,1);CK(!t.start());}
 {Trial t(src);CK(t.start());t.query(0,1);t.query(1,1);t.select(2);CK(!t.finish(2,0));} // steals live handle
 {Trial t(src);CK(t.start());t.query(0,1);t.query(1,1);t.select(2);put(t.r,0x80156a1c,2,2);CK(!t.finish(2,2));}
 {Trial t(src);CK(t.start());t.query(0,1);t.query(1,1);t.select(2);put(t.r,0x80156a2e,1,2);CK(!t.finish(2,2));}
 {Trial t(src);CK(t.start());t.query(0,0);t.cleanup(0);put(t.r,0x8015bd8c,255,1);t.select(0);put(t.r,0x8015bd8c,1,1);CK(t.finish(0,0));} // no closed-pointee read
 {Trial t(src,3);t.bitmap|=8;put(t.r,0x801576a0,t.bitmap);CK(t.start());for(unsigned i=0;i<3;++i)t.query(i,1);t.select(3);CK(t.finish(3,4));} // fifth handle; unrelated allocation preserved
 {Trial t(src,3);CK(t.start());t.query(0,1);t.query(1,1);t.query(2,0);t.cleanup(2);t.query(0,0);t.cleanup(0);t.select(0);CK(t.finish(0,0));} // monotonic multiple retirements, no repeat slot cleanup
 std::printf("PASS finite four-slot original sound path: %u checks; all proof calls read-only\n",checks);
}

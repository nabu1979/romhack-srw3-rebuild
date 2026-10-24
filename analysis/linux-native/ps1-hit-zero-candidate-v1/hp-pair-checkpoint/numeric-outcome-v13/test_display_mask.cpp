// Private authored tests; no original asset bytes embedded.
#include "presentation.h"
#include <vector>
#include <fstream>
#include <iterator>
#include <cstdio>
#include <cstdlib>
#include <algorithm>
using namespace srw3::map_presentation;
void ck(bool b,const char*s){if(!b){std::fprintf(stderr,"FAIL %s\n",s);std::exit(1);}}
struct Fixture{
 std::vector<unsigned char> r;
 std::array<Side,2>s{{{1,100,1000,0x80181000},{2,200,2000,0x80181100}}};
 explicit Fixture(const char*path){std::ifstream f(path,std::ios::binary);r.assign(std::istreambuf_iterator<char>(f),{});ck(r.size()==0x200000,"fixture size");
 put(0x80153360,0x8018661c);put(0x80153352,64,2);put(0x80155800,0);put(0x80153758,0,1);
 for(unsigned i=0;i<32;++i)put(0x80153558+16*i+1,0xff,1);
 for(unsigned i=0;i<64*40;++i)put(0x8018661c+i,0,1);
 put(0x8013bd28,0x80182000);put(0x8013bd34,0x80181000);
 for(auto x:s)put(x.raw+0x16,x.hp,2);
 put(0x80153554,6);
 }
 void put(unsigned a,unsigned v,unsigned n=4){for(unsigned i=0;i<n;++i)r.at(a-0x80000000+i)=v>>(8*i);}
 unsigned get(unsigned a,unsigned n=4){unsigned v=0;for(unsigned i=0;i<n;++i)v|=unsigned(r.at(a-0x80000000+i))<<(8*i);return v;}
 Step start(Display&d){return d.start(r.data(),r.size(),1,s);}Step tick(Display&d){return d.tick(r.data(),r.size(),1);}
 void consume(){put(0x80153558+1,0xff,1);put(0x80153758,0,1);}
 void node(unsigned i,unsigned pc){auto a=0x8018661c+40*i;put(a,pc?1:0);put(a+16,pc);put(a+20,0);if(!pc){TaskPoolLease::Row row;std::copy_n(r.data()+a-0x80000000,40,row.data());row=TaskPoolLease::reset(row);row[25]=1;std::copy(row.begin(),row.end(),r.data()+a-0x80000000);}}
 void side(Display&d){
  consume();node(0,0x801c160e);put(0x80153554,2);ck(tick(d)==Step::palette_prepare,"gauge readiness");
  ck(d.palette_done(false),"pre palette");ck(tick(d)==Step::wait,"number enqueued");
  consume();node(1,0x801c133d);put(0x80153554,5);ck(tick(d)==Step::palette_restore,"number signal");
  ck(d.palette_done(true),"post palette");
  for(unsigned i=0;i<12;++i)ck(tick(d)==Step::wait,"signal not completion while children live");
  node(0,0);node(1,0);
 }
};
int main(int argc,char**argv){ck(argc==2,"source fixture required");
 {Fixture f(argv[1]);Display d;f.s[0].damage=0;auto before=f.r;ck(d.start(f.r.data(),f.r.size(),1,f.s,2,2)==Step::wait,"counter-only admit");ck(d.side()==1,"original side1 retained");ck(f.get(0x80156a6c,2)==f.s[1].actor,"recipient side1");ck(f.get(0x80156a68)==0u-f.s[1].damage,"damage side1");f.side(d);ck(f.tick(d)==Step::done,"only counter retires");for(auto x:f.s)ck(f.get(x.raw+0x16,2)==x.hp,"no HP writes");ck(std::equal(before.begin()+0x18661c,before.begin()+0x18701c,f.r.begin()+0x18661c),"whole pool restore");}
 {Fixture f(argv[1]);Display d;f.s[1].damage=0;ck(d.start(f.r.data(),f.r.size(),1,f.s,2,1)==Step::wait,"primary only");f.side(d);ck(f.tick(d)==Step::done,"no synthetic zero counter");}
 {Fixture f(argv[1]);Display d;auto before=f.r;ck(d.start(f.r.data(),f.r.size(),1,f.s,2,0)==Step::reject&&f.r==before,"zero mask no writes");ck(d.start(f.r.data(),f.r.size(),1,f.s,2,2)==Step::reject&&f.r==before,"hidden positive damage rejects");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"legacy default both");f.side(d);ck(f.tick(d)==Step::wait&&d.side()==1,"legacy second");f.side(d);ck(f.tick(d)==Step::done,"legacy both retire");}
 std::puts("PASS four focused renderer mask scenarios");
}

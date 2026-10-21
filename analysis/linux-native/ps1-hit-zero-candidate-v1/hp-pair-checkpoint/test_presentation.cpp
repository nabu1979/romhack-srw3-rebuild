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
 {Fixture f(argv[1]);Display d;auto before=f.r;ck(f.start(d)==Step::wait,"admit");f.side(d);ck(f.tick(d)==Step::wait,"second side");f.side(d);ck(f.tick(d)==Step::done,"retired both");ck(f.get(0x80153554)==6,"restore prior signal lease");for(auto x:f.s)ck(f.get(x.raw+0x16,2)==x.hp,"HP unchanged");ck(f.r[0x156a68]==before[0x156a68],"entry restored");ck(!f.get(0x8015bd3c)&&!(f.get(0x80153350)&1),"renderer registration released");}
 {Fixture f(argv[1]);Display d;f.put(0x80155800,4);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"unsafe allocator rejected no writes");}
 {Fixture f(argv[1]);Display d;f.put(0x801c133a,f.get(0x801c133a,1)^1,1);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"changed closure rejected");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"admit changed HP test");f.put(f.s[0].raw+0x16,999,2);ck(f.tick(d)==Step::fatal,"HP mutation fail closed");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"admit epoch test");auto before=f.r;ck(d.tick(f.r.data(),f.r.size(),2)==Step::fatal&&f.r==before,"new epoch no old restore");}
 {Fixture f(argv[1]);Display d;f.node(3,0x801c070c);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"other MAP owner admission rejected");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"admit source change");f.put(0x801c1652,f.get(0x801c1652,1)^1,1);ck(f.tick(d)==Step::fatal,"last operand change rejected");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"admit foreign owner test");f.node(3,0x801c070c);ck(f.tick(d)==Step::fatal,"foreign MAP owner rejected");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"admit allocator change");f.put(0x80155800,4);ck(f.tick(d)==Step::fatal,"allocator mode change rejected");}
 {Fixture f(argv[1]);Display d;f.put(0x8015bd3c,0x80054e30);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"existing renderer not replaced");}
 {Fixture f(argv[1]);Display d;f.put(0x80153350,f.get(0x80153350)|1);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"existing enable lease not replaced");}
 {Fixture f(argv[1]);Display d;f.put(0x80155800,0x20);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"paused renderer not unpaused");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"renderer registration admitted");ck(f.get(0x8015bd3c)==0x8005be78&&(f.get(0x80153350)&1),"original renderer registered");f.put(0x8015bd3c,0);ck(f.tick(d)==Step::fatal,"renderer ownership loss fails");}
 {Fixture f(argv[1]);Display d;f.put(f.get(0x8013bd3c)+0xa0,4,1);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"debug renderer mode rejected");}
 {Fixture f(argv[1]);Display d;f.put(0x80156cb8,0);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"disabled drawing rejected");}
 {Fixture f(argv[1]);Display d;f.node(4,0x80020000);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"inactive foreign task not resumed");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"admit nonMAP owner test");f.node(4,0x80020000);ck(f.tick(d)==Step::fatal,"new foreign active task fails");}
 {Fixture f(argv[1]);Display d;f.s[0].damage=f.s[0].hp;f.s[1].damage=0;ck(d.start(f.r.data(),f.r.size(),1,f.s,1)==Step::wait,"single lethal admitted");f.side(d);ck(f.tick(d)==Step::done,"single lethal retires without phantom counter");for(auto x:f.s)ck(f.get(x.raw+0x16,2)==x.hp,"single lethal never commits HP");}
 {Fixture f(argv[1]);Display d;auto before=f.r;ck(d.start(f.r.data(),f.r.size(),1,f.s,1)==Step::reject&&f.r==before,"single side with nonzero counter rejected");}
 {Fixture f(argv[1]);Display d;f.s[1].damage=0;ck(d.start(f.r.data(),f.r.size(),1,f.s,1)==Step::wait,"single nonlethal no-counter admitted");f.side(d);ck(f.tick(d)==Step::done,"single nonlethal retires without phantom counter");for(auto x:f.s)ck(f.get(x.raw+0x16,2)==x.hp,"single nonlethal never commits HP");}

 {Fixture f(argv[1]);Display d;f.s[0].damage=0;f.s[1].damage=0;ck(d.start(f.r.data(),f.r.size(),1,f.s,1)==Step::wait,"single zero admitted");ck(f.get(0x80153558+4)==0x801c16bf,"pure hit root only");f.consume();f.node(0,0x801c16c2);ck(f.tick(d)==Step::wait,"zero root live");f.put(0x80153554,1);ck(f.tick(d)==Step::wait,"zero signal not retirement");for(int i=0;i<12;++i)ck(f.tick(d)==Step::wait,"zero owned tree still live");f.node(0,0);ck(f.tick(d)==Step::done,"zero full retirement");for(auto x:f.s)ck(f.get(x.raw+0x16,2)==x.hp,"zero HP unchanged");}
 {Fixture f(argv[1]);Display d;f.s[0].damage=0;ck(f.start(d)==Step::wait,"zero then positive admitted");f.consume();f.node(0,0x801c16c2);f.put(0x80153554,1);ck(f.tick(d)==Step::wait,"zero observed");f.node(0,0);ck(f.tick(d)==Step::wait,"positive side queued");f.side(d);ck(f.tick(d)==Step::done,"mixed sides complete");}
 {Fixture f(argv[1]);Display d;f.s[0].damage=0;f.put(0x801c16bf,f.get(0x801c16bf,1)^1,1);auto before=f.r;ck(f.start(d)==Step::reject&&before==f.r,"zero source mismatch no writes");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"positive owner");f.consume();f.node(0,0x801c16c2);ck(f.tick(d)==Step::fatal,"zero root foreign to positive side");}
 {Fixture f(argv[1]);Display d;f.s[0].damage=0;ck(f.start(d)==Step::wait,"zero owner");f.consume();f.node(0,0x801c160e);ck(f.tick(d)==Step::fatal,"gauge foreign to zero side");}
 {Fixture f(argv[1]);Display d;f.put(0x80153360,0x80180000);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"different pool rejected no writes");}
 {Fixture f(argv[1]);Display d;f.put(0x80153352,63,2);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"different count rejected no writes");}
 {Fixture f(argv[1]);Display d;f.s[0].raw=TaskPoolLease::address;f.put(f.s[0].raw+0x16,f.s[0].hp,2);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"raw alias rejected no writes");}
 {Fixture f(argv[1]);Display d;f.put(0x8005ee90,f.get(0x8005ee90,1)^1,1);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"reset source rejected no writes");}
 {Fixture f(argv[1]);Display d;f.put(TaskPoolLease::address+31,117,1);auto before=f.r;ck(f.start(d)==Step::wait&&f.get(TaskPoolLease::address+31,1)==0,"residual clip117 reset");f.side(d);ck(f.tick(d)==Step::wait,"clip secondside");f.side(d);ck(f.tick(d)==Step::done,"clip done");ck(std::equal(before.begin()+0x18661c,before.begin()+0x18701c,f.r.begin()+0x18661c),"full original pool restored including residualclip");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"inactive mutation start");f.put(TaskPoolLease::address+40*63+31,8,1);auto before=f.r;ck(f.tick(d)==Step::fatal&&f.r==before,"inactive foreign mutation no overwrite");}
 {Fixture f(argv[1]);Display d;ck(f.start(d)==Step::wait,"movedpool start");f.put(0x80153360,0x80180000);auto before=f.r;ck(f.tick(d)==Step::fatal&&f.r==before,"pool pointer mutation no restore");}
 for(unsigned pin: {0x80061c0cu,0x8011d358u}){Fixture f(argv[1]);Display d;f.put(pin,f.get(pin,1)^1,1);auto before=f.r;ck(f.start(d)==Step::reject&&f.r==before,"FF source/table mismatch no writes");}
 std::puts("map presentation and hit-zero ownership tests OK");
}

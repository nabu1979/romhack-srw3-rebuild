#include <array>
#include <cstdio>
#include <cstring>
#include <cstdlib>
#include "old_core.hpp"
#include "drain_core.hpp"
using View=srw_drain_v1::View;
static unsigned checks;
#define CHECK(x) do{++checks;if(!(x)){std::fprintf(stderr,"failed line %d\n",__LINE__);std::exit(1);}}while(0)
static View fixture(unsigned side){
 View v{};v.epoch=1;v.battle=7;v.p=side?6:4;v.scene=0x400;v.sp=0x801ff000;v.gp=0x8013bcf0;v.s0=0x80150000;v.s1=5;v.saved_ra=0x80068b14;v.saved_s0=0x8015bd44;v.queue={{static_cast<unsigned short>(side?268:244),0,0}};v.done={{255,255,255}};v.counts={{1,1}};v.flags={{3,2}};v.amount={{325,357}};v.remainder={{0,static_cast<unsigned short>(side?0:357)}};v.hp={{static_cast<unsigned short>(side?711:800),static_cast<unsigned short>(side?575:819)}};v.max_hp={{800,900}};v.en={{91,80}};v.supported=v.task_retired=true;return v;
}
static srw_drain_old::View oldview(const View&v){
 srw_drain_old::View o{};
 #define COPY(x) o.x=v.x
 COPY(epoch);COPY(battle);COPY(p);COPY(scene);COPY(sp);COPY(gp);COPY(s0);COPY(s1);COPY(saved_ra);COPY(saved_s0);COPY(queue);COPY(done);COPY(counts);COPY(flags);COPY(amount);COPY(remainder);COPY(hp);COPY(max_hp);COPY(en);COPY(pending_en);COPY(receiving_en);COPY(supported);COPY(task_retired);
 #undef COPY
 return o;
}
static unsigned total(const srw_drain_v1::Core&c){unsigned n=0;for(auto x:c.classifications())n+=x;return n;}
static int step(srw_drain_old::Core&o,srw_drain_v1::Core&n,const View&v){const auto before=v;const auto a=o.completed_return(oldview(v));const auto b=n.completed_return(v);CHECK(static_cast<int>(a)==static_cast<int>(b));CHECK(o.armed()==n.armed()&&o.added()==n.added()&&o.completed_sides()==n.completed_sides());CHECK(srw_drain_v1::same(before,v));CHECK(total(n)<=2);return static_cast<int>(b);}
static void consume(View&v){auto d=v.queue[0]>>2;if(!d)d=1;v.queue[0]-=d;v.hp[(v.p&2)?0:1]-=d;}
int main(){
 {srw_drain_old::Core o;srw_drain_v1::Core n;for(unsigned side=0;side<2;++side){auto v=fixture(side);while(step(o,n,v)==1)consume(v);}CHECK(n.added()==40&&n.completed_sides()==2&&total(n)==0);n.reset();o.reset();CHECK(total(n)==0);}
 // Zero queues never count; a later first nonzero call still gets one category.
 {srw_drain_old::Core o;srw_drain_v1::Core n;for(unsigned side=0;side<2;++side){auto v=fixture(side);v.queue[0]=0;for(unsigned k=0;k<100;++k)step(o,n,v);}CHECK(total(n)==0);auto v=fixture(0);step(o,n,v);CHECK(total(n)==0);}
 // One mutation at every declared scalar/array field, before and after replay.
 for(unsigned side=0;side<2;++side)for(unsigned field=0;field<41;++field)for(bool armed:{false,true}){
  srw_drain_old::Core o;srw_drain_v1::Core n;auto v=fixture(side);if(armed){CHECK(step(o,n,v)==1);consume(v);}
  unsigned i=field;
  if(i==0)v.epoch^=1;else if(i==1)v.battle^=1;else if(i==2)v.p^=8;else if(i==3)v.scene^=0x400;else if(i==4)v.sp^=1;else if(i==5)v.gp^=1;else if(i==6)v.s0^=1;else if(i==7)v.s1^=1;else if(i==8)v.saved_ra^=1;else if(i==9)v.saved_s0^=1;else if(i<13)v.queue[i-10]^=1;else if(i<16)v.done[i-13]^=1;else if(i<18)v.counts[i-16]^=1;else if(i<20)v.flags[i-18]^=1;else if(i<22)v.amount[i-20]^=1;else if(i<24)v.remainder[i-22]^=1;else if(i<26)v.hp[i-24]^=1;else if(i<28)v.max_hp[i-26]^=1;else if(i<30)v.en[i-28]^=1;else if(i<32)v.pending_en[i-30]^=1;else if(i<34)v.receiving_en[i-32]^=1;else if(i==34)v.supported=false;else if(i==35)v.task_retired=false;else if(i==36)v.epoch=0;else if(i==37)v.battle=0;else if(i==38)v.sp=0;else if(i==39)v.scene|=0x100000;else v.p^=2;
  for(unsigned k=0;k<10;++k)step(o,n,v);CHECK(total(n)<=1);
 }
 // Context-only first-failure groups. Later groups are deliberately invalid too.
 for(unsigned reason=0;reason<5;++reason){srw_drain_old::Core o;srw_drain_v1::Core n;for(unsigned side=0;side<2;++side){auto v=fixture(side);v.hp[0]^=1;v.queue[1]=1;v.saved_ra=0;if(reason<4)v.scene|=0x100000;if(reason<3)v.epoch=0;if(reason<2)v.task_retired=false;if(reason<1)v.supported=false;for(unsigned k=0;k<100;++k)CHECK(step(o,n,v)==0);}CHECK(n.classifications()[reason]==2&&total(n)==2);}
 // A non-context failure consumes its opportunity without leaking later fields.
 {srw_drain_old::Core o;srw_drain_v1::Core n;auto v=fixture(0);v.queue[1]=1;CHECK(step(o,n,v)==0);v.supported=false;CHECK(step(o,n,v)==0);CHECK(total(n)==0);n.reset();o.reset();CHECK(step(o,n,v)==0);CHECK(n.classifications()[0]==1);}
 std::printf("PASS identical original decisions/state and bounded category order, %u checks\n",checks);
}
